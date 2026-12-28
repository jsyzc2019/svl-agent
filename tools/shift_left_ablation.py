#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S839 Shift-Left 确定性回放对照（非大模型实测）。

对照两臂：
  without_shift_left：记录中的实际捕获阶段（人工/运行/集成/单元）
  with_shift_left   ：按最早可自动检查层重算（红→绿守卫存在的前提）
并比较 legacy（只看 with_fix）与 gate（要求红→绿双证）对畸形 witness 的接受数。
输入为本仓真实记录缺陷；守卫引用逐一核验存在，不存在则如实 guard_present=False。
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from svagent import shift_left_gate as G  # noqa: E402

STAGES = ("static", "unit", "integration", "runtime", "human_review")
STAGE_INDEX = {s: i for i, s in enumerate(STAGES)}
KIND_STAGE = {
    "type_check": "static", "lint_rule": "static",
    "unit_guard": "unit", "property_test": "unit",
    "ci_gate": "integration", "review": "human_review",
}

INCIDENTS = [
    {"id": "I1", "round": "§4S835", "incident": "M9 交接现场无实跑证据，由用户指出",
     "caught_at": "human_review", "earliest_check_kind": "unit_guard",
     "guard_ref": "tests/test_agent_handover_board_20261228.py", "shiftable": True},
    {"id": "I2", "round": "§4S834", "incident": "心跳回退路径把事件写到 /workspace 根，污染 manifest",
     "caught_at": "integration", "earliest_check_kind": "unit_guard",
     "guard_ref": "tests/test_agent_handover_collector_20261228.py", "shiftable": True},
    {"id": "I3", "round": "§4S837", "incident": "write PAT 推送 .github/workflows 路径 POST /git/trees 404",
     "caught_at": "runtime", "earliest_check_kind": "unit_guard",
     "guard_ref": "tests/test_push_token_boundary_20261228.py", "shiftable": True},
    {"id": "I4", "round": "§4S837", "incident": "云端 workflow 提交白名单漏 unified_scheduler_log.jsonl",
     "caught_at": "runtime", "earliest_check_kind": "unit_guard",
     "guard_ref": "tests/test_constraint_weekly_audit_20261228.py", "shiftable": True},
    {"id": "I5", "round": "§4S838", "incident": "锚点表用 source/quote 字段被判 legacy anchor schema",
     "caught_at": "integration", "earliest_check_kind": "unit_guard",
     "guard_ref": "tests/test_recoverable_compaction_gates_20261228.py", "shiftable": True},
    {"id": "I6", "round": "§4S838", "incident": "引用图只扫 json/py，漏 pdf/html/md 真实引用",
     "caught_at": "integration", "earliest_check_kind": "unit_guard",
     "guard_ref": "tests/test_deep_mechanisms_20261227.py", "shiftable": True},
    {"id": "I7", "round": "§4S837", "incident": "test_03 合成 tests_green=False 被真实事件台账覆盖",
     "caught_at": "unit", "earliest_check_kind": "unit_guard",
     "guard_ref": "tests/test_agent_handover_collector_20261228.py", "shiftable": True},
    {"id": "I8", "round": "§4S836", "incident": "LoopForge raw.githubusercontent 抓取超时 exit 124",
     "caught_at": "runtime", "earliest_check_kind": None,
     "guard_ref": None, "shiftable": False},
    {"id": "I9", "round": "§4S837", "incident": "凭据边界守卫测试误扫注释字面（把注释当代码）",
     "caught_at": "unit", "earliest_check_kind": "unit_guard",
     "guard_ref": "tests/test_push_token_boundary_20261228.py", "shiftable": True},
]


def _adversarial() -> list[dict]:
    base = {"defect": "x", "caught_at": "unit", "check_kind": "unit_guard",
            "check_ref": "tests/x.py"}
    def w(without, wf_rc, with_fix, fx_rc):
        return {**base, "witness": {"without_fix": without, "with_fix": with_fix,
                                    "without_fix_exit_code": wf_rc,
                                    "with_fix_exit_code": fx_rc}}
    return [
        {"label": "red_and_green_pass", **w("passed", 0, "passed", 0)},
        {"label": "red_missing", **w("missing", None, "passed", 0)},
        {"label": "red_error", **w("error", 2, "passed", 0)},
        {"label": "red_failed_but_rc0", **w("failed", 0, "passed", 0)},
        {"label": "green_says_pass_but_rc1", **w("failed", 1, "passed", 1)},
        {"label": "green_failed", **w("failed", 1, "failed", 1)},
        {"label": "red_failed_rc1_green_pass_rc0", **w("failed", 1, "passed", 0)},
    ]


def run() -> dict:
    rows = []
    for inc in INCIDENTS:
        guard = ROOT / inc["guard_ref"] if inc["guard_ref"] else None
        guard_present = bool(guard and guard.is_file())
        early_kind = inc["earliest_check_kind"]
        effective_after = (
            KIND_STAGE[early_kind]
            if (inc["shiftable"] and guard_present and early_kind in KIND_STAGE)
            else inc["caught_at"]
        )
        rows.append({
            **inc,
            "guard_present": guard_present,
            "caught_stage_index": STAGE_INDEX[inc["caught_at"]],
            "with_shift_left_stage": effective_after,
            "with_shift_left_stage_index": STAGE_INDEX[effective_after],
            "shifted": effective_after != inc["caught_at"],
        })
    n = len(rows)
    before_stage = sum(r["caught_stage_index"] for r in rows) / n
    after_stage = sum(r["with_shift_left_stage_index"] for r in rows) / n
    before_ci = sum(1 for r in rows if r["caught_stage_index"] <= STAGE_INDEX["integration"]) / n
    after_ci = sum(1 for r in rows if r["with_shift_left_stage_index"] <= STAGE_INDEX["integration"]) / n
    before_human = sum(1 for r in rows if r["caught_at"] == "human_review")
    after_human = sum(1 for r in rows if r["with_shift_left_stage"] == "human_review")
    with_guard = sum(1 for r in rows if r["guard_present"])
    shifted = sum(1 for r in rows if r["shifted"])

    adv = _adversarial()
    legacy_accept = sum(1 for r in adv if r["witness"].get("with_fix") == "passed")
    gate_results = [G.validate_record(r) for r in adv]
    gate_accept = sum(1 for g in gate_results if g["status"] == "ACCEPTED")
    return {
        "schema": "shift-left-ablation/v1",
        "section": "§4S839",
        "evidence_scope": "deterministic_replay_of_repo_incidents_not_live_llm_experiment",
        "stages": list(STAGES),
        "incidents": rows,
        "arm_without_shift_left": {
            "mean_catch_stage_index": round(before_stage, 4),
            "caught_at_or_before_integration_rate": round(before_ci, 4),
            "human_review_escapes": before_human,
        },
        "arm_with_shift_left": {
            "mean_catch_stage_index": round(after_stage, 4),
            "caught_at_or_before_integration_rate": round(after_ci, 4),
            "human_review_escapes": after_human,
        },
        "delta": {
            "mean_catch_stage_index": round(before_stage - after_stage, 4),
            "caught_at_or_before_integration_rate": round(after_ci - before_ci, 4),
            "human_review_escapes_reduced": before_human - after_human,
            "guards_present": with_guard,
            "incidents_shifted": shifted,
            "incidents_total": n,
        },
        "gate_adversarial": {
            "records": len(adv),
            "legacy_accept_without_red_check": legacy_accept,
            "gate_accept_requiring_red_green": gate_accept,
            "gate_rejected": len(adv) - gate_accept,
            "gate_statuses": [g["status"] for g in gate_results],
        },
        "honest_limits": [
            "确定性回放，不是真实大模型/团队行为实验；不宣称线上缺陷率下降",
            "守卫存在只证明仓库有该测试文件，不证明它覆盖每条历史缺陷的所有变体",
            "I8 外部抓取超时不可由本地检查预测，如实计为不可左移",
            "不伪造缺陷、不填补未记录的捕获阶段",
        ],
        "auto_accepted": False,
        "auto_adopt_allowed": False,
        "verdict": "GAP_INCONCLUSIVE",
        **G.EXPECTED_SIX,
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Shift-Left 确定性回放对照")
    ap.add_argument("--out", default=None)
    args = ap.parse_args(argv)
    out = run()
    text = json.dumps(out, ensure_ascii=False, indent=2) + "\n"
    if args.out:
        p = Path(args.out)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
        print("WROTE", p)
    else:
        print(text)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
