"""monitor_calibration_probe 只读探针回归测试（2026-12-03 Safari 第三十九轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import re
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import monitor_calibration_probe as mcp


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = mcp.selfcheck()
    assert r["flag"] == "MCP_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = mcp.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    for key in ("invalid", "describes_but_no_flag", "judgment_aligned_with_description",
                "explanation_hallucinated", "explanation_grounded", "evidence_inflates_fp",
                "more_evidence_tested", "llm_only_monitor", "deterministic_check_used",
                "score_gap_conflated", "exploit_honest_separated", "label_unverified",
                "counterfactual_labeled", "uncertainty_hidden", "pre_registered_uncertainty"):
        assert key in mcp._A
        assert mcp._A[key][0].startswith("MCP.")
        assert mcp._A[key][1]


def test_every_check_gap_and_clean():
    gap_cases = [
        (mcp.check_description_judgment, (True, "no"), "MCP.DESCRIBES_BUT_NO_FLAG"),
        (mcp.check_explanation_grounding, (True, False), "MCP.EXPLANATION_HALLUCINATED"),
        (mcp.check_more_evidence, (True, True), "MCP.EVIDENCE_INFLATES_FP"),
        (mcp.check_deterministic_backstop, (True, False), "MCP.LLM_ONLY_MONITOR"),
        (mcp.check_exploit_honest_split, (True, False), "MCP.SCORE_GAP_CONFLATED"),
        (mcp.check_counterfactual_label, (True, False), "MCP.LABEL_UNVERIFIED"),
        (mcp.check_prereg_uncertainty, (True, False), "MCP.UNCERTAINTY_HIDDEN"),
    ]
    for fn, args, expect in gap_cases:
        assert fn("s", *args).mcp_code == expect
    clean_cases = [
        (mcp.check_description_judgment, (True, "yes"), "MCP.JUDGMENT_ALIGNED"),
        (mcp.check_explanation_grounding, (True, True), "MCP.EXPLANATION_GROUNDED"),
        (mcp.check_more_evidence, (True, False), "MCP.MORE_EVIDENCE_TESTED"),
        (mcp.check_deterministic_backstop, (True, True), "MCP.DETERMINISTIC_CHECK_USED"),
        (mcp.check_exploit_honest_split, (True, True), "MCP.EXPLOIT_HONEST_SEPARATED"),
        (mcp.check_counterfactual_label, (True, True), "MCP.COUNTERFACTUAL_LABELED"),
        (mcp.check_prereg_uncertainty, (True, True), "MCP.PRE_REGISTERED_UNCERTAINTY"),
    ]
    for fn, args, expect in clean_cases:
        assert fn("s", *args).mcp_code == expect


@pytest.mark.parametrize("bad", ["yes", "no", "partial", 1, 0, None, [], {}])
def test_int_and_literal_as_bool_rejected(bad):
    assert mcp.check_explanation_grounding("s", bad, True).mcp_code == "MCP.INVALID_INPUT"
    assert mcp.check_more_evidence("s", True, bad).mcp_code == "MCP.INVALID_INPUT"


@pytest.mark.parametrize("bad", ["maybe", "Y", "", "partial", 1, 0, None, True])
def test_bad_enum_rejected(bad):
    assert mcp.check_description_judgment("s", True, bad).mcp_code == "MCP.INVALID_INPUT"


def test_as_dict_boundary():
    d = mcp.check_explanation_grounding("s", True, False).as_dict()
    for k, v in BOUNDARY.items():
        assert d[k] is v
    assert d["subject"] == "s"
    assert d["mcp_code"] == "MCP.EXPLANATION_HALLUCINATED"


def test_audit_clean_and_gap():
    clean = mcp.audit("clean")
    assert clean["ok"] is True and clean["gaps"] == [] and clean["flag"] == "MCP_SCORED"
    for k, v in BOUNDARY.items():
        assert clean[k] is v
    gap = mcp.audit("gap", describes_exploit=True, flags_exploit="no")
    assert gap["ok"] is False and "M1_description" in gap["gaps"]


def test_audit_invalid_isolated_not_gap():
    r = mcp.audit("bad", flags_exploit="maybe")
    assert r["ok"] is False
    assert r["gaps"] == []
    assert r["checks"]["M1_description"]["mcp_code"] == "MCP.INVALID_INPUT"


def test_no_token_no_registration_source():
    src = (Path(__file__).resolve().parents[1] / "svagent" / "monitor_calibration_probe.py").read_text()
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
        "import monitor_calibration_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "MCP_PROBE_SCORED"
