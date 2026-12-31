#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S820 统一调度器：把「心跳看门狗 / 夜间自进化 / 夜间巩固」收敛为**一条**定时任务。

为什么要有它（本轮现场勘察结论）：
  - 平台上已有两条与本仓密切关联的定时任务：心跳看门狗（每 3 小时）、夜间巩固轨道（每天 03:00）；
  - 云端 GitHub Actions `circadian_beat.yml` 每小时 4 次，并已在夜间窗口跑 `tools/heartbeat_evolution.py --run`；
  - §4S816–§4S818 又新增了一个"自进化调度守护"，三者职责相近、触发点重叠，属于典型的"定时任务泛滥"。

统一后的结构（一个入口、一份注册表、一条幂等台账）：
  角色          周期                默认命令                                  副作用
  watchdog      每 3 小时           tools/status.py --quick                    只读巡检，不写盘
  self_evolution 夜间 22:00-06:00   tools/heartbeat_evolution.py --run        真实动作（窗口/配额由该程序自身判定）
  consolidation 每天 03:00          tools/nightly_consolidation.py --persist  离线体检 + append 台账 + 缺口补跑
  memory_cycle  每天 04:00          tools/memory_cycle.py                     只读欠账可视（蒸馏候选/样本收割候选/schema 漂移；prereg fbc1c196）
  push_watch    每天 09:00          tools/push_due.py --check                 只读告警（exit 1=应推未推，如实上报，不自动推送）

纪律：
  - 只做编排，不改任何角色的语义：窗口、配额、allowlist、动作枚举、判据、冻结面、三值六字段一律不动；
  - 幂等键 = (role, period_key)；同一周期只执行一次，重复唤醒不会重复消耗配额或重复落账；
  - 串行执行、互斥：一次调用内按 watchdog → self_evolution → consolidation 顺序依次跑，不并发；
  - 统一状态台账 `life_kernel/data/unified_scheduler_log.jsonl`（与 LEDGER_RE 同源排除，不进 manifest/推送）；
  - 失败如实记录（rc 与 stderr 摘要），不伪装成功、不静默吞错。
"""
import argparse
import datetime
import json
import os
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCHEMA = "unified-scheduler/v1"
NIGHT_TZ = datetime.timezone(datetime.timedelta(hours=8))
STATE_REL = "life_kernel/data/unified_scheduler_log.jsonl"
CONSOLIDATION_HOUR = 3          # 夜间巩固轨道：每天 03:00（Asia/Shanghai）
WATCHDOG_BUCKET_HOURS = 3       # 心跳看门狗：每 3 小时一次
MEMORY_CYCLE_HOUR = 4           # 记忆欠账可视：每天 04:00（与巩固 03:00 错峰）
PUSH_WATCH_HOUR = 9             # 推送账期告警：每天 09:00
PROPOSAL_ADJUDICATE_HOUR = 10   # 提案自主裁定：每天 10:00（告警之后执行）
PUSH_EXECUTE_HOUR = 9           # 自主推送：每天 09:00（ROLE_ORDER 位于 push_watch 之后）
CREDENTIAL_PROBE_HOUR = 8       # 凭据可用性探针：每天 08:00（改进计划#3，先于推送/裁定）
ORDER_DISPATCH_HOUR = 11        # 工单自动派发：每天 11:00（改进计划#5，位于裁定 10:00 之后）

ROLES = {
    "watchdog": {
        "period": "3h",
        "command": [sys.executable, "tools/status.py", "--quick"],
        "side_effect": "readonly",
        "purpose": "健康巡检与漂移探测（只读，不写盘）",
    },
    "self_heal": {
        "period": "1h",
        "command": [sys.executable, "tools/heartbeat_self_heal.py", "--authorized-dispatch"],
        "side_effect": "dispatch_cloud_heartbeat_when_stalled",
        "purpose": "心跳链停滞 >3h 时受控 dispatch 云端 workflow 唤醒并验证留痕；§4S835/§4S837 用户授权具 workflow scope 的 PAT 专用于 dispatch（仅指纹白名单+远端真相优先，直接 CLI 调用仍默认拒绝）",
    },
    "self_evolution": {
        "period": "night",
        "command": [sys.executable, "tools/heartbeat_evolution.py", "--run"],
        "side_effect": "night_window_quota_action",
        "purpose": "夜间窗口内按幂等配额执行真实动作（窗口/配额由该程序自身判定）",
    },
    "consolidation": {
        "period": "daily",
        "command": [sys.executable, "tools/nightly_consolidation.py", "--persist"],
        "side_effect": "append_ledger_only",
        "purpose": "离线判据体检画像 + append 台账 + 缺口诚实补记（不改判据、不进判定）",
    },
    # ── 工具链充分性根治（prereg fbc1c196，audit_toolchain_sufficiency_20261229）──
    "memory_cycle": {
        "period": "daily",
        "command": [sys.executable, "tools/memory_cycle.py"],
        "side_effect": "readonly_report",
        "purpose": "记忆蒸馏与验证样本欠账可视（只读；蒸馏为永久项目 AGENTS §9，"
                   "写入仍须各自授权闸门，不自动采纳）",
    },
    "push_watch": {
        "period": "daily",
        "command": [sys.executable, "tools/push_due.py", "--check"],
        "side_effect": "readonly",
        "purpose": "推送账期到期告警（exit 1=应推未推，调度器如实上报，"
                   "推送本身仍走 PUSH_POLICY 双闸门）",
    },
    # ── 极限自主运维（用户裁定 2026-12-30「仅保留删仓否决权，其余依本仓规范
    #    自主执行」）：根治「只告警不执行」「待人裁定」两处人脑眼断链 ──
    "proposal_adjudicate": {
        "period": "daily",
        "command": [sys.executable, "tools/autonomous_ops.py", "adjudicate"],
        "side_effect": "append_decisions_ledger",
        "purpose": "提案自主裁定：predicted_outcomes 对照 heartbeat contract_scan "
                   "一手证据确定性核验（判据 prereg 分析前锁）；全兑现→accepted、"
                   "违背→rejected、证据不足→held 不伪造。授权统一引用 "
                   "user-裁定-2026-12-30 概括授权；不进判定链、不碰冻结面",
    },
    "push_execute": {
        "period": "daily",
        "command": [sys.executable, "tools/autonomous_ops.py", "push"],
        "side_effect": "conditional_push_via_double_gate",
        "purpose": "推送账期到期（push_due --check exit 1）才调 push_incremental "
                   "自主推送（双闸门 LIVE_SELFCHECK_GREEN + SYNC_PLAN_SAFE 内建、"
                   "禁 force、token 仅内存）；未到期 NOT_DUE、无凭据如实 "
                   "NEEDS_CREDENTIALS，不因能推就推、不伪造",
    },
    # ── 改进计划（用户裁定 2026-12-31 12:46「授权你按改进计划推进」）#3/#5 ──
    "credential_probe": {
        "period": "daily",
        "command": [sys.executable, "tools/local_credential_check.py"],
        "side_effect": "readonly",
        "purpose": "凭据可用性探针（改进计划#3）：每天 08:00 先于推送/裁定核查 "
                   "/root/uploads 凭据通道在位性（只读）；缺失如实上报，"
                   "下游增益差分/推送按 NEEDS_CREDENTIALS 降级不伪造",
    },
    "order_dispatch": {
        "period": "daily",
        "command": [sys.executable, "tools/ops_orchestrator.py", "dispatch"],
        "side_effect": "advisor_dispatch_log",
        "purpose": "工单自动派发（改进计划#5）：每天 11:00 取最新统筹工单，"
                   "白名单内 advisor-only 只读/重建类工具自动执行，白名单外与"
                   "写回类一律 DELEGATED 转月度任务/会话（六字段派发台账落账）",
    },
    # ── 评测变更级触发（评审建议#1，用户指令 2026-12-31 15:43；prereg c1052ad7）──
    "change_eval": {
        "period": "1h",
        "command": [sys.executable, "tools/change_triggered_eval.py", "--run"],
        "side_effect": "conditional_heldout_eval",
        "purpose": "评测变更级触发（评审建议#1）：每小时核对机制面指纹"
                   "（AGENTS.md + tools/*.py + 差分 corpus 输入），仅指纹变更才"
                   "自动跑协议 e5b9fea1 全量 held-out 差分（评分口径零改动，"
                   "event 点带 trigger 字段）；工具自带一日至多一次闸与"
                   "needs_credentials 不推进基线的诚实边界；无变更零调用",
    },
}
ROLE_ORDER = ("watchdog", "self_heal", "self_evolution", "consolidation",
              "memory_cycle", "credential_probe", "push_watch", "proposal_adjudicate",
              "push_execute", "order_dispatch", "change_eval")
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def _boundary() -> dict:
    return dict(EXPECTED_SIX)


def now_bj(now=None) -> datetime.datetime:
    if now is None:
        return datetime.datetime.now(NIGHT_TZ)
    if isinstance(now, datetime.datetime):
        return now.astimezone(NIGHT_TZ)
    return datetime.datetime.fromisoformat(str(now).replace("Z", "+00:00")).astimezone(NIGHT_TZ)


def night_key(bj: datetime.datetime) -> str:
    """夜归属日：22:00-23:59 归属次日，00:00-05:59 归属当日（与 heartbeat_evolution 一致）。"""
    day = bj.date() + datetime.timedelta(days=1) if bj.hour >= 22 else bj.date()
    return day.isoformat()


def in_night_window(bj: datetime.datetime) -> bool:
    return bj.hour >= 22 or bj.hour < 6


def period_key(role: str, bj: datetime.datetime) -> str:
    if role == "watchdog":
        return f"{bj.date().isoformat()}T{bj.hour // WATCHDOG_BUCKET_HOURS}"
    if role == "self_heal":
        return f"{bj.date().isoformat()}T{bj.hour}"
    if role == "change_eval":
        return f"{bj.date().isoformat()}T{bj.hour}"
    if role == "self_evolution":
        return night_key(bj)
    if role in ("consolidation", "memory_cycle", "push_watch",
                "proposal_adjudicate", "push_execute",
                "credential_probe", "order_dispatch"):
        return bj.date().isoformat()
    raise ValueError("未知角色: " + str(role))


def due(role: str, bj: datetime.datetime) -> tuple:
    """到期判定：返回 (是否到期, 原因)。不修改任何全局状态。"""
    if role == "watchdog":
        return True, "3H_BUCKET"
    if role == "self_heal":
        return True, "1H_BUCKET"
    if role == "change_eval":
        return True, "1H_BUCKET"
    if role == "self_evolution":
        if not in_night_window(bj):
            return False, "OUTSIDE_NIGHT_WINDOW"
        return True, "IN_NIGHT_WINDOW"
    if role == "consolidation":
        if bj.hour < CONSOLIDATION_HOUR:
            return False, "BEFORE_0300"
        return True, "AFTER_0300"
    if role == "memory_cycle":
        if bj.hour < MEMORY_CYCLE_HOUR:
            return False, "BEFORE_0400"
        return True, "AFTER_0400"
    if role == "push_watch":
        if bj.hour < PUSH_WATCH_HOUR:
            return False, "BEFORE_0900"
        return True, "AFTER_0900"
    if role == "proposal_adjudicate":
        if bj.hour < PROPOSAL_ADJUDICATE_HOUR:
            return False, "BEFORE_1000"
        return True, "AFTER_1000"
    if role == "push_execute":
        if bj.hour < PUSH_EXECUTE_HOUR:
            return False, "BEFORE_0900"
        return True, "AFTER_0900"
    if role == "credential_probe":
        if bj.hour < CREDENTIAL_PROBE_HOUR:
            return False, "BEFORE_0800"
        return True, "AFTER_0800"
    if role == "order_dispatch":
        if bj.hour < ORDER_DISPATCH_HOUR:
            return False, "BEFORE_1100"
        return True, "AFTER_1100"
    raise ValueError("未知角色: " + str(role))


def state_path() -> Path:
    return ROOT / STATE_REL


def read_state() -> list:
    p = state_path()
    if not p.is_file():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return out


def executed_keys(rows: list) -> set:
    return {(r.get("role"), r.get("period_key")) for r in rows if r.get("status") == "OK"}


def append_state(rec: dict) -> None:
    p = state_path()
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")


def run_role(role: str, *, dry_run: bool = False, now=None,
             command=None, timeout: int = 900) -> dict:
    """执行单个角色：串行、子进程、不并发。"""
    spec = ROLES[role]
    cmd = list(command or spec["command"])
    bj = now_bj(now)
    pk = period_key(role, bj)
    is_due, reason = due(role, bj)
    out = {
        "schema": SCHEMA, "role": role, "period_key": pk, "period": spec["period"],
        "due": is_due, "due_reason": reason, "command": cmd[1:],
        "status": "SKIPPED", "rc": None, "detail": None, "dry_run": dry_run,
        "checked_at_bj": bj.isoformat(),
    }
    if not is_due:
        out["detail"] = reason
        return out
    if dry_run:
        out["status"] = "DRY_RUN"
        return out
    t0 = time.monotonic()
    try:
        proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True,
                              timeout=timeout)
        out["rc"] = proc.returncode
        out["status"] = "OK" if proc.returncode == 0 else "FAILED"
        tail = (proc.stdout or "").strip().splitlines()
        out["detail"] = (tail[-1][:200] if tail else (proc.stderr or "").strip()[-200:] or None)
        out["stdout_tail"] = (tail[-1][:200] if tail else None)
        out["stderr_tail"] = ((proc.stderr or "").strip()[-200:] or None)
    except subprocess.TimeoutExpired:
        out["status"] = "TIMEOUT"
        out["detail"] = f"timeout after {timeout}s"
    except Exception as e:  # 调度器自身异常必须显式可见
        out["status"] = "ERROR"
        out["detail"] = type(e).__name__ + ":" + str(e)[:160]
    out["duration_ms"] = int((time.monotonic() - t0) * 1000)
    rec = {"ts": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
           "role": role, "period_key": pk, "status": out["status"], "rc": out["rc"],
           "detail": out["detail"], "due_reason": reason, **_boundary()}
    append_state(rec)
    # 评审建议#2（prereg 9a7cf75e）：runtime 结构化工件——exit code/耗时/失败归因，
    # 供 ops_digest 第 6 侧消费（§15.2 工件落盘前必答谁消费它）；只记真实执行。
    runtime_row = {"schema": "scheduler-runtime/v1", "ts": rec["ts"], "role": role,
                   "period_key": pk, "status": out["status"], "rc": out["rc"],
                   "duration_ms": out["duration_ms"],
                   "stdout_tail": out.get("stdout_tail"),
                   "stderr_tail": out.get("stderr_tail"),
                   "due_reason": reason, "command": cmd[1:],
                   "in_judgement_chain": False, "auto_adopt_allowed": False, **_boundary()}
    runtime_path = ROOT / "life_kernel/data/scheduler_runtime.jsonl"
    with runtime_path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(runtime_row, ensure_ascii=False) + "\n")
    # §4S834 P1：真实调度执行后落 M10_SCHEDULED_RUN 证据事件（仅 evidence，不判维护 PASS）
    from tools import agent_handover_board as AHB
    AHB.emit_scheduler_event(state_path().parent / "agent_handover_events.jsonl",
                             role=role, period_key=pk, status=out["status"],
                             rc=out["rc"], ts=rec["ts"])
    return out


def run_once(*, roles=None, dry_run: bool = False, now=None, force: bool = False) -> dict:
    """一次调用：按角色顺序串行执行到期且未执行的职责（幂等 + 互斥）。"""
    bj = now_bj(now)
    state = read_state()
    done = executed_keys(state)
    results = []
    for role in (roles or ROLE_ORDER):
        spec = ROLES[role]
        pk = period_key(role, bj)
        if not force and (role, pk) in done:
            results.append({"schema": SCHEMA, "role": role, "period_key": pk,
                            "status": "ALREADY_DONE", "due": True, "rc": None, "detail": None})
            continue
        results.append(run_role(role, dry_run=dry_run, now=bj))
    return {
        "schema": SCHEMA, "checked_at_bj": bj.isoformat(),
        "night_key": night_key(bj), "in_night_window": in_night_window(bj),
        "roles": {r["role"]: r for r in results},
        "executed": [r["role"] for r in results if r["status"] in ("OK", "FAILED", "TIMEOUT", "ERROR")],
        "skipped": [r["role"] for r in results if r["status"] in ("SKIPPED", "ALREADY_DONE")],
        "state_ledger": STATE_REL,
    }


def status_view(now=None) -> dict:
    bj = now_bj(now)
    rows = read_state()
    done = executed_keys(rows)
    return {
        "schema": SCHEMA, "checked_at_bj": bj.isoformat(),
        "in_night_window": in_night_window(bj), "night_key": night_key(bj),
        "roles": {role: {"period": spec["period"], "command": spec["command"][1:],
                         "side_effect": spec["side_effect"], "purpose": spec["purpose"],
                         "period_key_now": period_key(role, bj),
                         "due": due(role, bj)[0], "due_reason": due(role, bj)[1],
                         "already_done": (role, period_key(role, bj)) in done}
                 for role, spec in ROLES.items()},
        "state_ledger": STATE_REL, "state_rows": len(rows),
        # §4S835-rootfix：显式暴露「到期未执行」与最后执行时间，不把调度空转藏在各角色布尔值里
        "overdue_not_executed": [role for role in ROLES
                                 if due(role, bj)[0] and (role, period_key(role, bj)) not in done],
        "last_state_ts": rows[-1].get("ts") if rows else None,
        "last_runs": [{"role": r.get("role"), "period_key": r.get("period_key"),
                       "status": r.get("status"), "ts": r.get("ts")}
                      for r in rows[-6:]],
    }


def daemon(interval_sec: int, *, max_cycles: int = 0, roles=None) -> list:
    history = []
    cycles = 0
    while True:
        try:
            out = run_once(roles=roles)
        except Exception as e:
            out = {"schema": SCHEMA, "status": "ERROR",
                   "error": type(e).__name__ + ":" + str(e)[:160], "roles": {}}
        history.append(out)
        cycles += 1
        if max_cycles and cycles >= max_cycles:
            return history
        time.sleep(interval_sec)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="统一调度器：看门狗 / 夜间自进化 / 夜间巩固（一条任务）")
    ap.add_argument("--once", action="store_true", help="跑一次到期职责（幂等）")
    ap.add_argument("--daemon", action="store_true", help="守护模式：按间隔反复检查到期职责")
    ap.add_argument("--interval", type=int, default=600, help="守护检查间隔秒（默认 600）")
    ap.add_argument("--max-cycles", type=int, default=0, help="守护最大循环数（0=不限）")
    ap.add_argument("--status", action="store_true", help="只读状态视图")
    ap.add_argument("--dry-run", action="store_true", help="只读：打印将执行的职责，不真跑")
    ap.add_argument("--role", action="append", default=None, choices=sorted(ROLES),
                    help="只跑指定职责（可重复；平台迁移期用）")
    ap.add_argument("--force", action="store_true", help="忽略本周期幂等键强制执行（会消耗配额）")
    args = ap.parse_args(argv)
    if args.status:
        print(json.dumps(status_view(), ensure_ascii=False, indent=2))
        return 0
    if args.daemon:
        hist = daemon(args.interval, max_cycles=args.max_cycles, roles=args.role)
        print(json.dumps({"cycles": len(hist), "last": hist[-1] if hist else None},
                         ensure_ascii=False, indent=2))
        return 0
    out = run_once(roles=args.role, dry_run=args.dry_run, force=args.force)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    bad = [r for r in out["roles"].values() if r.get("status") in ("FAILED", "TIMEOUT", "ERROR")]
    return 2 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
