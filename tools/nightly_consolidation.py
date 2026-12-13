#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""夜间巩固轨道 CLI —— 让人脑睡眠清理机制借鉴"真跑起来"的可执行入口。

用法：
    python3.11 tools/nightly_consolidation.py            # 打印画像报告到 stdout
    python3.11 tools/nightly_consolidation.py --json     # 机器可读 JSON
    python3.11 tools/nightly_consolidation.py --max N    # 限定真跑候选数（默认 12）
    python3.11 tools/nightly_consolidation.py --persist  # 常态运行：真跑体检 + append 台账（转正入口）
    python3.11 tools/nightly_consolidation.py --catchup  # 补跑：检测台账日期缺口并诚实补记（幂等）
    python3.11 tools/nightly_consolidation.py --plan     # 只规划缺口/幂等，不写盘（只读）
    python3.11 status.py --consolidate                   # 只读旁路：真跑体检不落盘（不改 do_quick 判定）

这是什么：一条**离线只读体检轨道**。它调 svagent.sleep_consolidation_gate.live_sweep()
现场 AST 冲刷全 svagent/*.py + 硬超时真跑候选判据 selfcheck，产出"僵尸分级画像"。

它不是什么：不是在线判定、不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不注册 _LAZY、
不联网、不 spawn、不写工作区、不改任何探针文件。分级只标记不删除；DORMANT 非废弃。
是否把某个候选转正/归档，终裁权在用户。

为什么它自己不是"新僵尸"：它有真实可执行的 main()，任何人可随时真跑、产出报告、可复核；
它的可运行性由本仓守卫测试守护。它不是躺着的判据，而是一条被真实调用的轨道。
但——它仍是候选机制（§9c），不因"能跑"就被采用进判定路径。selfcheck 全绿≠系统更健康（KB-R07）。
"""
from __future__ import annotations

import argparse
import json
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def render_text(sweep: dict) -> str:
    lines = []
    lines.append("=" * 68)
    lines.append("  夜间巩固轨道 · 离线判据体检画像（Sleep Consolidation）")
    lines.append("=" * 68)
    lines.append(f"  扫描 py 模块        : {sweep['all_py_modules']}")
    lines.append(f"  含判据入口模块      : {sweep['scanned_modules']}")
    lines.append(f"  硬超时真跑候选      : {sweep['n_real_run']}")
    lines.append(f"  副作用检查          : {sweep['side_effect']}")
    lines.append("  --- 稳态分级（SHY，只标记不删除）---")
    lines.append(f"    AWAKE（清醒/clean绿）: {sweep['n_awake']}")
    lines.append(f"    SCORED_ONLY（评分型）: {sweep['n_scored']}")
    lines.append(f"    NO_CONTRACT（无契约）: {sweep['n_no_contract']}")
    lines.append(f"    DORMANT（沉睡/未跑） : {sweep['n_dormant']}")
    lines.append("  --- 画像明细（前 20 条）---")
    for p in sweep["portraits"][:20]:
        el = f"{p['elapsed_ms']}ms" if p.get("elapsed_ms") is not None else "-"
        lines.append(f"    [{p['grade']:12s}] {p['module']:38s} {p['replay_outcome']:14s} {el}")
    if len(sweep["portraits"]) > 20:
        lines.append(f"    ... 其余 {len(sweep['portraits']) - 20} 条（--json 查看全部）")
    lines.append("-" * 68)
    lines.append("  边界：verdict=GAP_INCONCLUSIVE / 不进门禁 / 不翻三值 / 不自封 GREEN")
    lines.append("        分级只标记不删除；DORMANT 非废弃，转正/归档由用户裁定。")
    lines.append("=" * 68)
    return "\n".join(lines)


LEDGER_REL = "life_kernel/data/consolidation_log.jsonl"

# 夜间轨道归属时区：与平台 cron(Asia/Shanghai) 及台账 ts 的 +08:00 一致。
# 用标准库 zoneinfo，缺失 tzdata 时降级为固定 UTC+8（中国无夏令时，等价）。
try:
    from zoneinfo import ZoneInfo as _ZoneInfo
    NIGHT_TZ = _ZoneInfo("Asia/Shanghai")
except Exception:  # pragma: no cover - 仅在无 tzdata 的极简环境触发
    import datetime as _dt
    NIGHT_TZ = _dt.timezone(_dt.timedelta(hours=8))


def ledger_date(ts: str) -> str:
    """从 ISO 时间戳提取归属日（YYYY-MM-DD，Asia/Shanghai）。

    纯函数：便于单测，且不依赖真实时钟。任何无法解析的 ts 抛 ValueError，
    由调用方决定如何处置（不静默吞掉异常）。
    """
    import datetime as _dt
    d = _dt.datetime.fromisoformat(ts)
    if d.tzinfo is None:
        d = d.replace(tzinfo=NIGHT_TZ)
    return d.astimezone(NIGHT_TZ).date().isoformat()


def _record_date(rec: dict) -> str:
    """记录归属日：优先显式 cover_date，否则从 ts 提取（向后兼容旧记录）。"""
    cd = rec.get("cover_date")
    if isinstance(cd, str) and len(cd) == 10:
        return cd
    return ledger_date(rec["ts"])


def plan_backfill(records: list, today: str, *, horizon_days: int = 7) -> dict:
    """规划补跑：纯函数，给定已有记录与今天日期，算出应补哪些日期。

    规则（ honesty-first ）：
      - 已有归属日集合 = 每条记录 cover_date/ts 提取的日期；
      - 窗口 = [today-(horizon_days-1), today]，只补最近 horizon_days 天，
        避免一次补跑把历史空档无限回填（补太远等于用今日快照冒充旧夜体检）；
      - 若窗口内某日无任何记录 → 列入 missing；
      - 幂等：窗口内全部有记录 → missing=[]，append_needed=False；
      - 窗口早于首条记录日期的部分不算缺口（台账建立前的日子无从谈起）。

    返回 dict：today / window / covered / missing / append_needed / first_date。
    """
    import datetime as _dt
    t = _dt.date.fromisoformat(today)
    covered = set()
    first = None
    for r in records:
        try:
            d = _record_date(r)
        except (KeyError, ValueError, TypeError):
            continue
        covered.add(d)
        if first is None or d < first:
            first = d
    window = [(t - _dt.timedelta(days=k)).isoformat() for k in range(horizon_days - 1, -1, -1)]
    if first is None:
        # 台账尚无任何有效记录：只补今天，不凭空造历史
        missing = [today]
    else:
        missing = [d for d in window if d < first or d not in covered]
        missing = [d for d in missing if d >= first]
    return {
        "today": today,
        "window": window,
        "covered": sorted(covered),
        "missing": missing,
        "append_needed": bool(missing),
        "first_date": first,
    }


def _read_ledger_records(ledger_path: str) -> list:
    """读台账非空行；容忍个别坏行（跳过），不静默改判据。"""
    out = []
    if not os.path.exists(ledger_path):
        return out
    with open(ledger_path, "r", encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def _append_ledger(sweep: dict, sc: dict, *, cover_date: str = None,
                   replay_mode: str = "LIVE", backfilled_for: list = None,
                   now_iso: str = None) -> dict:
    """常态运行落盘：append 一条体检记录到被 LEDGER_RE 同源排除的台账。

    只写 life_kernel/data/*.jsonl（与 sync_via_api / release_manifest 的 LEDGER_RE 同源，
    不进 manifest、不进推送、不碰冻结面、不碰判定 result）。append-only 不覆盖历史。
    每条记录内嵌六字段 sidecar + verdict=GAP_INCONCLUSIVE，供 OCP 探针现场核验。
    """
    import datetime
    ledger = os.path.join(ROOT, LEDGER_REL)
    ts = now_iso or datetime.datetime.now().astimezone().isoformat()
    rec = {
        "ts": ts,
        "cover_date": cover_date or ledger_date(ts),
        "schema": "consolidation-ledger/v1",
        "probe": "nightly_consolidation.persist",
        "scanned_modules": sweep["scanned_modules"],
        "all_py_modules": sweep["all_py_modules"],
        "n_real_run": sweep["n_real_run"],
        "n_awake": sweep["n_awake"], "n_scored": sweep["n_scored"],
        "n_no_contract": sweep["n_no_contract"], "n_dormant": sweep["n_dormant"],
        "side_effect": sweep["side_effect"],
        "selfcheck_flag": sc["flag"],
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
        # 补跑元数据：LIVE 为当晚真跑；BACKFILL 为事后用当前快照补记缺口日，
        # 明确标注 backfilled_for，绝不伪造当晚时间戳冒充当场体检。
        "replay_mode": replay_mode,
        "backfilled_for": backfilled_for or [],
    }
    os.makedirs(os.path.dirname(ledger), exist_ok=True)
    with open(ledger, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def run_catchup(sweep: dict, sc: dict, *, now_iso: str = None,
                horizon_days: int = 7, write: bool = True) -> dict:
    """常态运行/补跑统一入口：幂等落账 + 缺口检测 + 诚实补记。

    - write=False（--plan）：只规划不写盘，返回 plan。
    - write=True（--persist/--catchup）：对 plan.missing 每个缺口日 append 一条
      replay_mode=BACKFILL 记录；对今天若已有记录则不重复（幂等）。
    - 每条补记仍内嵌六字段 sidecar + verdict=GAP_INCONCLUSIVE，不进判定。
    """
    ledger = os.path.join(ROOT, LEDGER_REL)
    ts = now_iso or __import__("datetime").datetime.now().astimezone().isoformat()
    today = ledger_date(ts)
    records = _read_ledger_records(ledger)
    plan = plan_backfill(records, today, horizon_days=horizon_days)
    appended = []
    if write:
        for missing_day in plan["missing"]:
            is_today = missing_day == today
            rec = _append_ledger(
                sweep, sc,
                cover_date=missing_day,
                replay_mode="LIVE" if is_today else "BACKFILL",
                backfilled_for=[] if is_today else [missing_day],
                now_iso=ts,
            )
            appended.append(rec)
    return {
        "ts": ts,
        "today": today,
        "horizon_days": horizon_days,
        "plan": plan,
        "appended": appended,
        "appended_count": len(appended),
        "idempotent_hit": write and len(appended) == 0 and not plan["append_needed"],
    }


def main(argv=None):
    ap = argparse.ArgumentParser(description="夜间巩固轨道：离线判据体检画像（只读）")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    ap.add_argument("--max", type=int, default=12, help="限定真跑候选数（默认 12）")
    ap.add_argument("--persist", action="store_true",
                    help="常态运行：真跑体检 + 幂等落账 + 缺口补跑（不进判定/门禁）")
    ap.add_argument("--catchup", action="store_true",
                    help="补跑模式：检测台账日期缺口并诚实补记（与 --persist 同一入口，强调补跑语义）")
    ap.add_argument("--plan", action="store_true", help="只读：只算幂等/缺口规划，不写盘")
    ap.add_argument("--now", default=None, help="注入 'now' ISO 时间戳（测试/可证伪用，默认真实时钟）")
    ap.add_argument("--horizon", type=int, default=7, help="补跑窗口天数（默认 7，只补最近 N 天）")
    args = ap.parse_args(argv)

    from svagent.sleep_consolidation_gate import live_sweep, selfcheck
    sc = selfcheck()
    sweep = live_sweep(max_replay=max(0, args.max))

    if args.json:
        print(json.dumps({"selfcheck": sc, "sweep": sweep}, ensure_ascii=False, indent=2, default=str))
    elif args.plan:
        ts = args.now or __import__("datetime").datetime.now().astimezone().isoformat()
        plan = plan_backfill(_read_ledger_records(os.path.join(ROOT, LEDGER_REL)),
                             ledger_date(ts), horizon_days=args.horizon)
        print(json.dumps({"ts": ts, "plan": plan}, ensure_ascii=False, indent=2))
    else:
        print(render_text(sweep))
        print(f"\n[selfcheck] {sc['flag']}  shots={sc['shots']}  clean={sc['clean']}")

    if args.persist or args.catchup:
        result = run_catchup(sweep, sc, now_iso=args.now,
                             horizon_days=args.horizon, write=True)
        plan = result["plan"]
        print(f"\n[persist] 台账: {LEDGER_REL}  verdict=GAP_INCONCLUSIVE  "
              f"分级 AWAKE/SCORED/NO_CONTRACT/DORMANT="
              f"{sweep['n_awake']}/{sweep['n_scored']}/{sweep['n_no_contract']}/{sweep['n_dormant']}")
        print(f"[catchup] today={result['today']} window={len(plan['window'])}d "
              f"missing={plan['missing']} appended={result['appended_count']} "
              f"idempotent_hit={result['idempotent_hit']}")
        for rec in result["appended"]:
            tag = "LIVE" if rec["replay_mode"] == "LIVE" else f"BACKFILL<-{rec['backfilled_for']}"
            print(f"  + cover_date={rec['cover_date']} replay={tag}")
    # 退出码：仅当 selfcheck 未净或出现副作用时非零（真实体检信号，非判定）
    return 0 if (sc["clean"] and sweep["side_effect"] == "ZERO") else 2


if __name__ == "__main__":
    raise SystemExit(main())
