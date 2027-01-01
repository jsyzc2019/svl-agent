#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""真实台账漂移预警只读演练入口（§4S894 原型 v0，advisor-only）。

把三个 append-only 台账映射为「检查结果事件流」，跑 DEW 漂移预警与 FUF 首个
不可恢复失败步两个纯函数探针，输出 JSON 报告。只读：不写任何台账/权威态。

映射表（封闭枚举，负面断言覆盖律：未识别状态显式 skip 并计数，不臆断 ok 值）：
  agent_handover_events.jsonl：
    ok=True  ← payload.ok is True，或 payload.reason_codes 以 READY_FOR_PR 开头
    ok=False ← payload.ok is False
    其余（无 payload.ok 且 reason_codes 不匹配）→ skip
  autonomous_ops_log.jsonl：
    ok=True  ← status ∈ {PASS, QUEUE_CLOSED, ACCEPTED, NOT_DUE, WITNESS_PROVEN}
    ok=False ← status ∈ {REFUSED_BY_GATE, FAILED}
    其余（NEEDS_CREDENTIALS / HELD_NEEDS_EVIDENCE 等诚实挂起态）→ skip（非失败非成功）
  shift_left_log.jsonl：
    ok=True  ← status == ACCEPTED
    ok=False ← status == REJECTED
    其余 → skip
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from svagent.drift_early_warning_probe import evaluate_drift  # noqa: E402
from svagent.first_unrecovered_failure_gate import first_unrecovered_failure  # noqa: E402

SCHEMA = "drift-warning-live-probe/v0"

DEFAULT_EVENTS = [
    "life_kernel/data/agent_handover_events.jsonl",
    "life_kernel/data/autonomous_ops_log.jsonl",
    "life_kernel/data/shift_left_log.jsonl",
]

OPS_OK = {"PASS", "QUEUE_CLOSED", "ACCEPTED", "NOT_DUE", "WITNESS_PROVEN", "SUCCEEDED"}
OPS_FAIL = {"REFUSED_BY_GATE", "FAILED"}


def _read_jsonl(path: Path) -> list:
    if not path.is_file():
        return []
    out = []
    for line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError:
            out.append(None)  # 异型行计数，不臆断
    return out


def map_handover(rows: list) -> tuple:
    events, skipped = [], 0
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            skipped += 1
            continue
        payload = row.get("payload") or {}
        if not isinstance(payload, dict):
            skipped += 1
            continue
        ok = payload.get("ok")
        rc = str(payload.get("reason_codes") or "")
        if ok is True or rc.startswith("READY_FOR_PR"):
            ok_val = True
        elif ok is False:
            ok_val = False
        else:
            skipped += 1
            continue
        events.append({
            "check_id": str(row.get("event") or row.get("gate") or "UNKNOWN"),
            "ok": ok_val,
            "obj": str(row.get("dedup_key") or ""),
            "ts": str(row.get("ts") or ""),
            "step": i,
        })
    return events, skipped


def map_ops(rows: list) -> tuple:
    events, skipped = [], 0
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            skipped += 1
            continue
        status = str(row.get("status") or "")
        if status in OPS_OK:
            ok_val = True
        elif status in OPS_FAIL:
            ok_val = False
        else:
            skipped += 1
            continue
        events.append({
            # PUSH_RECEIPT 在语义上关闭被其 supersedes_* 指向的原推送尝试，
            # 故映射回原检查项 "ops:PUSH"，使修复证据能匹配失败步（§4S895 闭环）。
            "check_id": ("ops:PUSH" if row.get("action") == "PUSH_RECEIPT"
                         else "ops:" + str(row.get("action") or "UNKNOWN")),
            "ok": ok_val,
            "obj": (str(row.get("supersedes_digest") or row.get("supersedes_ts"))
                    if row.get("action") == "PUSH_RECEIPT"
                    else str(row.get("digest") or row.get("queue") or status)),
            "ts": str(row.get("ts") or ""),
            "step": i,
        })
    return events, skipped


def map_shift_left(rows: list) -> tuple:
    events, skipped = [], 0
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            skipped += 1
            continue
        status = str(row.get("status") or "")
        if status == "ACCEPTED":
            ok_val = True
        elif status == "REJECTED":
            ok_val = False
        else:
            skipped += 1
            continue
        record = row.get("record") or {}
        check = str(row.get("check") or (record.get("check") if isinstance(record, dict) else "") or "UNKNOWN")
        events.append({
            "check_id": "shiftleft:" + check,
            "ok": ok_val,
            "obj": str((record or {}).get("defect", ""))[:80],
            "ts": str(row.get("ts") or ""),
            "step": i,
        })
    return events, skipped


def main() -> int:
    ap = argparse.ArgumentParser(description="只读台账漂移预警演练（advisor-only）")
    ap.add_argument("--events", nargs="*", default=DEFAULT_EVENTS, help="jsonl 台账路径（仓库相对）")
    ap.add_argument("--window", type=int, default=5)
    ap.add_argument("--delta", type=float, default=0.2)
    ap.add_argument("--repeat-threshold", type=int, default=2)
    ap.add_argument("--out", default=None, help="结果 JSON 落盘路径（仅审计目录）")
    args = ap.parse_args()

    all_events: list = []
    mapping = {}
    mappers = {"agent_handover_events.jsonl": map_handover,
               "autonomous_ops_log.jsonl": map_ops,
               "shift_left_log.jsonl": map_shift_left}
    for rel in args.events:
        path = Path(rel) if Path(rel).is_absolute() else ROOT / rel
        rows = _read_jsonl(path)
        mapper = next((m for k, m in mappers.items() if k in path.name), None)
        if mapper is None:
            mapping[path.name] = {"error": "no mapper for this ledger; 未知台账不映射不臆断"}
            continue
        ev, skipped = mapper(rows)
        mapping[path.name] = {"rows": len(rows), "mapped": len(ev), "skipped": skipped}
        all_events.extend(ev)

    dew = evaluate_drift(all_events, window=args.window, delta=args.delta,
                         repeat_threshold=args.repeat_threshold)
    fuf = first_unrecovered_failure(all_events)
    report = {
        "schema": SCHEMA,
        "generated_from": [str(p) for p in args.events],
        "mapping": mapping,
        "dew": dew,
        "fuf": fuf,
        "boundary": "advisor-only 只读演练；不进判定链、不自动采纳；检出与否如实上报",
    }
    text = json.dumps(report, ensure_ascii=False, indent=2)
    if args.out:
        out_path = Path(args.out) if Path(args.out).is_absolute() else ROOT / args.out
        out_path.write_text(text + "\n", encoding="utf-8")
    print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
