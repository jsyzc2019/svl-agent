#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S834 消融实证：逐项验证「有结构化事件 → 真跑门；撤事件 → 回退 NO_LIVE_INPUT；违规 → fail-closed」。"""
from __future__ import annotations

import importlib.util
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import agent_handover_board as B  # noqa: E402
from tools import agent_handover_collector as C  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "guard_collector_20261228", ROOT / "tests/test_agent_handover_collector_20261228.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
_emit_all = _mod._emit_all


def _rows(board):
    return {r["tip"]: r for r in board["rows"]}


def run():
    cases = []
    with tempfile.TemporaryDirectory() as d:
        base = Path(d)
        p = base / "agent_handover_events.jsonl"
        # 消融 1：无事件台账
        b_none = B.build_board(ROOT, events_path=p)
        r_none = _rows(b_none)
        for tip in (2, 3, 4, 5, 6, 8, 9, 10, 12):
            cases.append({
                "id": "A%02d" % tip, "tip": tip, "mode": "without_events",
                "expected": "NO_LIVE_INPUT", "actual": r_none[tip]["outcome"],
                "pass": r_none[tip]["outcome"] == "NO_LIVE_INPUT",
                "evidence": r_none[tip]["evidence"][:2],
            })
        # 真值 2：注入结构化事件（逐个 tip 单独消融，证明每行独立由对应事件驱动）
        _emit_all(p)
        b_all = B.build_board(ROOT, events_path=p)
        r_all = _rows(b_all)
        for tip in (2, 3, 4, 5, 6, 8, 10, 12):
            cases.append({
                "id": "B%02d" % tip, "tip": tip, "mode": "with_events",
                "expected": "PASS", "actual": r_all[tip]["outcome"],
                "pass": r_all[tip]["outcome"] == "PASS",
                "evidence": r_all[tip]["evidence"][:3],
            })
        # 单事件消融：去掉某 tip 事件后该行必须回退（证明不靠其它行串味）
        for tip in (2, 3, 4, 5, 6, 8, 10, 12):
            one = base / ("only_%d.jsonl" % tip)
            keep = [e for e in C.read_events(p)["events"] if e["tip"] == tip]
            one.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in keep),
                           encoding="utf-8")
            r_one = _rows(B.build_board(ROOT, events_path=one))
            cases.append({
                "id": "C%02d" % tip, "tip": tip, "mode": "only_this_tip_event",
                "expected": "PASS", "actual": r_one[tip]["outcome"],
                "pass": r_one[tip]["outcome"] == "PASS",
                "evidence": r_one[tip]["evidence"][:2],
            })
        # 违规 fail-closed：损坏一行
        with p.open("a", encoding="utf-8") as fh:
            fh.write('{"corrupted": true}\n')
        b_bad = B.build_board(ROOT, events_path=p)
        cases.append({
            "id": "D01", "tip": 0, "mode": "corrupted_event_ledger",
            "expected": "no_PASS_any_row", "actual": "PASS=%d" % b_bad["summary"]["pass"],
            "pass": b_bad["summary"]["pass"] == 0 and b_bad["event_integrity_ok"] is False,
            "evidence": ["event_invalid_lines=%d" % b_bad["event_invalid_lines"]],
        })
    out = {
        "schema": "agent-handover-ablation/v1",
        "section": "§4S834",
        "cases": cases,
        "total": len(cases),
        "passed": sum(1 for c in cases if c["pass"]),
        "all_ok": all(c["pass"] for c in cases),
        "auto_adopt_allowed": False,
        "verdict": "GAP_INCONCLUSIVE",
    }
    out.update(B.G.EXPECTED_SIX)
    (Path(__file__).resolve().parent / "ablation_result.json").write_text(
        json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("ABLATION", out["passed"], "/", out["total"], "all_ok", out["all_ok"])
    return out


if __name__ == "__main__":
    raise SystemExit(0 if run()["all_ok"] else 1)
