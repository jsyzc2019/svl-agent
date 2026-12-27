#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S820 兼容入口：自进化调度守护已并入统一调度器（tools/unified_scheduler.py）。

历史沿革：
  - §4S816 新增本脚本（每 15 分钟醒一次的守护，职责 = 夜间窗口内按配额跑真实动作）；
  - §4S820 现场勘察发现：平台已有「心跳看门狗（每 3 小时）」与「夜间巩固轨道（每天 03:00）」两条定时任务，
    云端 circadian_beat.yml 也已在夜间窗口跑同一动作 —— 三者职责重叠，属于定时任务泛滥；
  - 故统一为**一个**入口 `tools/unified_scheduler.py`（一份角色注册表、一条幂等台账、串行互斥），
    本脚本保留为薄兼容层：既有引用与调用方式继续可用，实际执行转交统一调度器。

本脚本不做任何调度决策；唯一例外是 `--ledger`（隔离台账，仅测试用），
它直接走 heartbeat_evolution 的隔离路径，不经统一调度器，以避免在生产语义里引入路径魔法。
"""
import argparse
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import unified_scheduler as US  # noqa: E402


def run_once(now=None, *, ledger_path: str | None = None, force: bool = False) -> dict:
    if ledger_path:
        from tools import heartbeat_evolution as HB
        slot = HB.night_slot(now)
        if not slot["in_night"] and not force:
            return {"schema": "self-evolution-scheduler/v1", "checked_at": slot["utc_iso"],
                    "night_key": slot["night_key"], "in_night": False, "action_kind": None,
                    "status": "SKIP_NOT_NIGHT", "quota_consumed": False,
                    "note": "隔离台账路径（--ledger）：绕过统一调度器，仅测试用"}
        rec = HB.run_beat_evolution(now, ledger_path=ledger_path, force=force)
        ev = rec.get("evidence") or {}
        return {"schema": "self-evolution-scheduler/v1", "checked_at": slot["utc_iso"],
                "night_key": slot["night_key"], "in_night": True,
                "action_kind": rec.get("action_kind"), "status": rec.get("status"),
                "trigger_source": rec.get("trigger_source"),
                "quota_consumed": bool(rec.get("quota_consumed")),
                "rsi_meta": ((ev.get("heuristic_infra") or {}).get("rsi_meta")),
                "evo_adopted": bool((ev.get("self_evolution") or {}).get("adopted")),
                "evo_delta": (ev.get("self_evolution") or {}).get("improvement_delta"),
                "note": "隔离台账路径（--ledger）"}
    out = US.run_once(roles=["self_evolution"], force=force, now=now)
    r = out["roles"]["self_evolution"]
    return {"schema": "self-evolution-scheduler/v1",
            "checked_at": out["checked_at_bj"], "night_key": out["night_key"],
            "in_night": out["in_night_window"], "action_kind": r.get("period_key"),
            "status": r.get("status"), "quota_consumed": False,
            "note": "已并入统一调度器（tools/unified_scheduler.py）",
            "unified": r}


def daemon(interval_sec: int, *, ledger_path: str | None = None, max_cycles: int = 0) -> list:
    """守护循环：按固定间隔检查夜间窗口（不 sleep 忙等，有上限时退出）。"""
    history = []
    cycles = 0
    while True:
        try:
            out = run_once(ledger_path=ledger_path)
        except Exception as e:  # 守护不得因单次异常退出
            out = {"schema": "self-evolution-scheduler/v1", "status": "ERROR",
                   "error": type(e).__name__ + ":" + str(e)[:160]}
        history.append(out)
        cycles += 1
        if max_cycles and cycles >= max_cycles:
            return history
        time.sleep(interval_sec)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="（兼容层）自进化调度守护 → 已并入 tools/unified_scheduler.py")
    ap.add_argument("--once", action="store_true", help="跑一次（转交统一调度器 self_evolution 角色）")
    ap.add_argument("--daemon", action="store_true", help="守护模式（转交统一调度器）")
    ap.add_argument("--interval", type=int, default=600, help="守护模式检查间隔秒")
    ap.add_argument("--max-cycles", type=int, default=0, help="守护模式最大循环数（0=不限）")
    ap.add_argument("--force", action="store_true", help="忽略窗口（MANUAL，不占配额）")
    ap.add_argument("--ledger", default=None, help="可选隔离台账路径（仅测试用）")
    args = ap.parse_args(argv)
    if args.daemon:
        hist = daemon(args.interval, ledger_path=args.ledger, max_cycles=args.max_cycles)
        print(json.dumps({"cycles": len(hist), "last": hist[-1] if hist else None},
                         ensure_ascii=False, indent=2))
        return 0
    out = run_once(force=args.force, ledger_path=args.ledger)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
