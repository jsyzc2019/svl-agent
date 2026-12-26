#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S816 自进化调度器：让夜间窗口真正自动跑起来（不新增窗口/配额/allowlist/动作枚举）。

解决的真实空转（E1）：历史心跳台账 21 行全部为 MANUAL 演练，
trigger_source=SCHEDULED 且 quota_consumed=true 的真实执行记录为 0，
即夜间自进化轨道从未真正自动运行过。

纪律：只调用既有 heartbeat_evolution.run_beat_evolution（窗口/配额/allowlist 语义不变）；
不写自己的台账；每次执行结果由既有 append-only 入口落账；失败如实记录。
"""
import argparse
import datetime
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import heartbeat_evolution as HB  # noqa: E402


def run_once(now=None, *, ledger_path: str | None = None, force: bool = False) -> dict:
    """单次检查：处于夜间窗口且有配额时执行一次真实动作。"""
    slot = HB.night_slot(now)
    out = {
        "schema": "self-evolution-scheduler/v1",
        "checked_at": slot["utc_iso"], "night_key": slot["night_key"],
        "in_night": slot["in_night"], "action_kind": None,
        "status": "NOT_EXECUTED", "quota_consumed": False,
    }
    if not slot["in_night"] and not force:
        out["status"] = "SKIP_NOT_NIGHT"
        return out
    rec = HB.run_beat_evolution(now, ledger_path=ledger_path, force=force)
    out["status"] = rec.get("status")
    out["action_kind"] = rec.get("action_kind")
    out["quota_consumed"] = bool(rec.get("quota_consumed"))
    out["trigger_source"] = rec.get("trigger_source")
    ev = rec.get("evidence") or {}
    out["rsi_meta"] = ((ev.get("heuristic_infra") or {}).get("rsi_meta"))
    out["evo_adopted"] = bool((ev.get("self_evolution") or {}).get("adopted"))
    out["evo_delta"] = (ev.get("self_evolution") or {}).get("improvement_delta")
    return out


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
    ap = argparse.ArgumentParser(description="自进化调度器（夜间窗口自动执行）")
    ap.add_argument("--once", action="store_true", help="只检查一次并按窗口/配额执行")
    ap.add_argument("--daemon", action="store_true", help="守护模式：按间隔持续检查")
    ap.add_argument("--interval", type=int, default=300, help="守护模式检查间隔秒")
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
