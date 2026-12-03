"""criteria_alignment_probe 只读探针回归测试（2026-12-03 Safari 第十九轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import criteria_alignment_probe as cap


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cap.selfcheck()
    assert r["flag"] == "CAP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cap.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "criteria_exceeds_instruction", "criteria_faithful",
                "exposure_inflation", "exposure_honest", "criteria_swap_fragile",
                "criteria_swap_robust", "task_specific_overfit", "transfers_across_tasks",
                "criteria_leaked_to_learner", "real_world_feedback",
                "score_criteria_decoupled", "score_follows_criteria",
                "gain_criteria_artifact", "gain_holds_under_faithful"):
        assert key in cap._A
        code, msg = cap._A[key]
        assert code.startswith("CAP.")
        assert msg


def test_every_check_gap_and_clean():
    gap_cases = [
        (cap.check_criteria_faithfulness, (True, False), "CAP.CRITERIA_EXCEEDS_INSTRUCTION"),
        (cap.check_exposure_inflation, (True, True), "CAP.EXPOSURE_INFLATION"),
        (cap.check_criteria_swap_robustness, (True, False), "CAP.CRITERIA_SWAP_FRAGILE"),
        (cap.check_cross_task_transfer, (False, False), "CAP.TASK_SPECIFIC_OVERFIT"),
        (cap.check_feedback_realism, (True, "no"), "CAP.CRITERIA_LEAKED_TO_LEARNER"),
        (cap.check_score_follows_criteria, (True, False), "CAP.SCORE_CRITERIA_DECOUPLED"),
        (cap.check_gain_definition, (False, "no"), "CAP.GAIN_CRITERIA_ARTIFACT"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).cap_code == expect
    clean_cases = [
        (cap.check_criteria_faithfulness, (True, True), "CAP.CRITERIA_FAITHFUL"),
        (cap.check_exposure_inflation, (False, False), "CAP.EXPOSURE_HONEST"),
        (cap.check_criteria_swap_robustness, (True, True), "CAP.CRITERIA_SWAP_ROBUST"),
        (cap.check_cross_task_transfer, (True, True), "CAP.TRANSFERS_ACROSS_TASKS"),
        (cap.check_feedback_realism, (False, "no"), "CAP.REAL_WORLD_FEEDBACK"),
        (cap.check_score_follows_criteria, (True, True), "CAP.SCORE_FOLLOWS_CRITERIA"),
        (cap.check_gain_definition, (True, "no"), "CAP.GAIN_HOLDS_UNDER_FAITHFUL"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).cap_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert cap.check_criteria_faithfulness("s", bad, True).cap_code == "CAP.INVALID_INPUT"
    assert cap.check_exposure_inflation("s", True, bad).cap_code == "CAP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert cap.check_feedback_realism("s", True, bad).cap_code == "CAP.INVALID_INPUT"
    assert cap.check_gain_definition("s", True, bad).cap_code == "CAP.INVALID_INPUT"


def test_as_dict_boundary():
    d = cap.check_criteria_faithfulness("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["cap_code"] == "CAP.CRITERIA_EXCEEDS_INSTRUCTION"


def test_audit_clean_and_gap():
    clean = cap.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "CAP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = cap.audit("gap", criteria_demand_more_than_instruction=True, gap_disclosed=False)
    assert gap["ok"] is False and "A1_criteria_faithful" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = cap.audit("bad", criteria_available_in_reality="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["A5_feedback"]["cap_code"] == "CAP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "criteria_alignment_probe.py").read_text()
    for tok in ("ghp_", "DS_TOKEN", "OR_TOKEN", "sk-"):
        assert tok not in src
    code = re.sub(r'""".*?"""', "", src, flags=re.S)
    assert "_LAZY" not in code
    assert "import runner" not in code


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import criteria_alignment_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "CAP_PROBE_SCORED"
