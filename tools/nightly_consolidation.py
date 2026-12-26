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
    lines.append(f"  评分型契约识别      : {sweep.get('n_scored_contract_recognized', 0)}")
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


def build_history(records: list) -> dict:
    """从台账历史重建动态名单反馈输入（§4S638，纯函数）。

    每条含 roster_decision 的记录（本次新落账写入）给出 per-module 的上次 outcome 与
    归属日；逐条按 cover_date 升序扫描，后写覆盖先写，得到每个 module 最新的
    last_outcome / last_seen。旧记录（§4S637 及更早，只有聚合数字）无 roster_decision，
    自然跳过——不被当成"从未跑过"而误判饥饿，历史缺失就是缺失，不伪造。

    返回 {"candidates": [{"module","replay_outcome"},...],
          "last_seen": {module: cover_date}, "n_hist_records": int}。
    """
    candidates = {}
    last_seen = {}
    n_hist = 0
    for r in records:
        rd = r.get("roster_decision")
        if not isinstance(rd, dict) or not isinstance(rd.get("modules"), list):
            continue
        n_hist += 1
        day = r.get("cover_date") or (ledger_date(r["ts"]) if isinstance(r.get("ts"), str) else None)
        for m in rd["modules"]:
            if not isinstance(m, dict) or not isinstance(m.get("module"), str):
                continue
            mod = m["module"]
            oc = m.get("replay_outcome", "NOT_RUN")
            candidates[mod] = {"module": mod, "replay_outcome": oc}
            if isinstance(day, str) and len(day) == 10:
                last_seen[mod] = day
    return {
        "candidates": [candidates[k] for k in sorted(candidates)],
        "last_seen": last_seen,
        "n_hist_records": n_hist,
    }


def plan_roster_from_history(records: list, *, today: str, policy: str = "IMPORTANCE_WEIGHTED",
                             max_replay: int = 12, seed_portraits: list = None) -> dict:
    """反馈闭环入口：历史台账 → 动态 roster 决策（纯函数，不写盘）。

    seed_portraits（§4S668 冷启动自举）：历史候选为空时，允许传入当夜 live_sweep 真跑
    得到的 portrait 作为首值种子，打破"首夜无 roster_decision→候选空→名单空→落账仍空"
    的永久死锁。诚实约束（FCB C1/C4）：
      - 只接受 real_run=True 且 replay_outcome 受控的 portrait，其余静默丢弃；
      - 仅补候选空的冷启动，历史非空时忽略（热态行为完全不变、不覆盖历史反馈）；
      - 不作为机制已确认证据：cold_start_seeded 只标注名单来自当夜种子，饥饿/异常/
        稳定绿是否真生效仍需多夜 last_seen 差异积累，不自封 GREEN（KB-R07）。
    """
    from svagent.sleep_consolidation_gate import plan_dynamic_roster
    hist = build_history(records)
    cands = hist["candidates"]
    seeded = False
    if not cands and seed_portraits:
        _OUTCOMES = frozenset({"CLEAN_GREEN", "SCORED", "NO_CLEAN_FIELD", "ERROR", "TIMEOUT"})
        seen = set()
        for p in seed_portraits:
            if not isinstance(p, dict) or p.get("real_run") is not True:
                continue
            mod = p.get("module")
            oc = p.get("replay_outcome")
            if not isinstance(mod, str) or not mod or mod in seen or oc not in _OUTCOMES:
                continue
            seen.add(mod)
            cands.append({"module": mod, "replay_outcome": oc,
                          "flag": p.get("flag"), "elapsed_ms": p.get("elapsed_ms")})
        seeded = bool(cands)
    rd = plan_dynamic_roster(
        cands, hist["last_seen"],
        policy=policy, max_replay=max_replay, today=today,
    )
    rd["candidates_built"] = len(cands)
    rd["cold_start"] = len(cands) == 0
    rd["cold_start_seeded"] = seeded
    return rd


def _append_ledger(sweep: dict, sc: dict, *, cover_date: str = None,
                   replay_mode: str = "LIVE", backfilled_for: list = None,
                   now_iso: str = None, roster_decision: dict = None) -> dict:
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
        # 动态名单决策留痕（§4S638）：per-module 画像 + policy + score/starve/reason，
        # 供下一夜 build_history 重建反馈；只记录决策不改判据、不进 verdict。
        "roster_decision": roster_decision if isinstance(roster_decision, dict) else {
            "policy": "NONE", "modules": [], "note": "no dynamic roster (legacy or plan mode)",
        },
    }
    os.makedirs(os.path.dirname(ledger), exist_ok=True)
    with open(ledger, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec


def run_catchup(sweep: dict, sc: dict, *, now_iso: str = None,
                horizon_days: int = 7, write: bool = True,
                roster_decision: dict = None) -> dict:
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
                roster_decision=roster_decision,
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
    ap.add_argument("--roster-policy", default="IMPORTANCE_WEIGHTED",
                    choices=["IMPORTANCE_WEIGHTED", "ALPHABETICAL_LEGACY"],
                    help="动态名单策略（§4S638）：默认画像反馈加权；LEGACY 为字母序对照组（只读自证）")
    args = ap.parse_args(argv)

    from svagent.sleep_consolidation_gate import live_sweep, selfcheck
    sc = selfcheck()
    # 动态名单（§4S638）：常态运行/persist/catchup 时，先用历史台账反馈算 roster_plan，
    # 再按该顺序真跑。--json/--plan/默认文本路径保持 legacy 行为向后兼容 §4S637。
    ledger_path = os.path.join(ROOT, LEDGER_REL)
    roster_decision = None
    roster_plan = None
    coldstart_seeded = False
    if args.persist or args.catchup:
        ts_now = args.now or __import__("datetime").datetime.now().astimezone().isoformat()
        records = _read_ledger_records(ledger_path)
        rd = plan_roster_from_history(records,
                                      today=ledger_date(ts_now),
                                      policy=args.roster_policy,
                                      max_replay=max(0, args.max))
        # §4S668 冷启动自举：历史候选空 → 用当夜无名单真跑的真实 portrait 作首值种子，
        # 打破"名单靠画像排、画像靠名单跑"的循环。不用种子伪造机制确认（FCB C1/C4）。
        if rd.get("cold_start"):
            seed_sweep = live_sweep(max_replay=max(0, args.max), roster_plan=None)
            seed_portraits = [p for p in seed_sweep["portraits"] if p.get("real_run") is True]
            if seed_portraits:
                rd = plan_roster_from_history(records,
                                              today=ledger_date(ts_now),
                                              policy=args.roster_policy,
                                              max_replay=max(0, args.max),
                                              seed_portraits=seed_portraits)
            coldstart_seeded = rd.get("cold_start_seeded") is True
        roster_plan = [m["module"] for m in rd["roster"]]
        roster_decision = {
            "policy": rd["policy"],
            "today": rd["today"],
            "modules": [{"module": m["module"], "replay_outcome": m["replay_outcome"],
                         "score": m["score"], "starve_days": m["starve_days"],
                         "starve_tier": m["starve_tier"], "reason": m["reason"],
                         "whitelist_forced": m["whitelist_forced"]}
                        for m in rd["roster"]],
            "forced_in_roster": rd["forced_in_roster"],
            "n_candidates": rd["n_candidates"],
            "quota_conserved": rd["quota_conserved"],
            # 冷启动诚实标记（§4S668 / FCB C3）：历史缺失是退化，用当夜种子补救也如实标注；
            # degraded_signal=explicit 表示退化已显式披露，不静默当作反馈已生效。
            "cold_start": rd.get("cold_start") is True,
            "cold_start_seeded": coldstart_seeded,
            "degraded_signal": "explicit" if coldstart_seeded else "none",
        }
    sweep = live_sweep(max_replay=max(0, args.max), roster_plan=roster_plan,
                       coldstart_seeded=coldstart_seeded)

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
                             horizon_days=args.horizon, write=True,
                             roster_decision=roster_decision)
        plan = result["plan"]
        print(f"\n[persist] 台账: {LEDGER_REL}  verdict=GAP_INCONCLUSIVE  "
              f"分级 AWAKE/SCORED/NO_CONTRACT/DORMANT="
              f"{sweep['n_awake']}/{sweep['n_scored']}/{sweep['n_no_contract']}/{sweep['n_dormant']}")
        print(f"[roster] policy={roster_decision['policy']} mode={sweep['roster_mode']} "
              f"candidates={roster_decision['n_candidates']} selected={len(roster_plan)} "
              f"quota_ok={roster_decision['quota_conserved']} "
              f"forced={roster_decision['forced_in_roster']} "
              f"coldstart_seeded={roster_decision['cold_start_seeded']} "
              f"degraded={roster_decision['degraded_signal']}")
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
