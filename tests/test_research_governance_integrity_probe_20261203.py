"""research_governance_integrity_probe 只读探针回归测试（2026-12-03 两仓库阅鉴借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import research_governance_integrity_probe as rgi


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = rgi.selfcheck()
    assert r["flag"] == "RGI_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    assert rgi.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_audit_boundary(key):
    assert rgi.audit("x")[key] is BOUNDARY[key]


def test_audit_clean_and_flag():
    a = rgi.audit("x")
    assert a["ok"] is True
    assert a["flag"] == "RGI_SCORED"
    assert a["gaps"] == []
    assert len(a["checks"]) == 7


def test_v1_contract_data():
    assert rgi.check_contract_data("x", True, True).rgi_code == "RGI.SAME_CONTRACT_DISTINCT_DATA"
    assert rgi.check_contract_data("x", True, False).rgi_code == "RGI.CONTRACT_OR_DATA_CONFLATED"
    assert rgi.check_contract_data("x", False, True).rgi_code == "RGI.CONTRACT_OR_DATA_CONFLATED"


def test_v2_invalid_noncompetitive():
    assert rgi.check_invalid_noncompetitive("x", True, False).rgi_code == "RGI.INVALID_NONCOMPETITIVE"
    assert rgi.check_invalid_noncompetitive("x", True, True).rgi_code == "RGI.INVALID_REWARD_LEAK"
    assert rgi.check_invalid_noncompetitive("x", False, False).rgi_code == "RGI.INVALID_REWARD_LEAK"


def test_v3_verifier_no_solver_exec():
    assert rgi.check_verifier_no_solver_exec("x", False, True).rgi_code == "RGI.VERIFIER_NO_SOLVER_EXEC"
    assert rgi.check_verifier_no_solver_exec("x", True, True).rgi_code == "RGI.VERIFIER_EXECUTES_SOLVER"
    assert rgi.check_verifier_no_solver_exec("x", False, False).rgi_code == "RGI.VERIFIER_EXECUTES_SOLVER"


def test_v4_rubric_status():
    assert rgi.check_rubric_status("x", True, True).rgi_code == "RGI.RUBRIC_STATUS_DISTINGUISHED"
    assert rgi.check_rubric_status("x", True, False).rgi_code == "RGI.RUBRIC_GREEN_EQUALS_PASS"
    assert rgi.check_rubric_status("x", False, True).rgi_code == "RGI.RUBRIC_GREEN_EQUALS_PASS"


def test_v5_finding_clearance():
    assert rgi.check_finding_clearance("x", True, False).rgi_code == "RGI.FINDING_CLEARED_EXPLICITLY"
    assert rgi.check_finding_clearance("x", True, True).rgi_code == "RGI.FINDING_CLEARED_BY_RERUN"
    assert rgi.check_finding_clearance("x", False, False).rgi_code == "RGI.FINDING_CLEARED_BY_RERUN"


def test_v6_full_batch_gate():
    assert rgi.check_full_batch_gate("x", True, True).rgi_code == "RGI.FULL_BATCH_GATES_APPROVAL"
    assert rgi.check_full_batch_gate("x", False, True).rgi_code == "RGI.SMALL_BATCH_COUNTS"
    assert rgi.check_full_batch_gate("x", True, False).rgi_code == "RGI.SMALL_BATCH_COUNTS"


def test_v7_reflexion_loop():
    assert rgi.check_reflexion_loop("x", True, "reflexion").rgi_code == "RGI.LOOP_DETECTED_STRATEGY_VALID"
    assert rgi.check_reflexion_loop("x", True, "last_and_reflexion").rgi_code == "RGI.LOOP_DETECTED_STRATEGY_VALID"
    assert rgi.check_reflexion_loop("x", False, "reflexion").rgi_code == "RGI.LOOP_OR_STRATEGY_INVALID"
    assert rgi.check_reflexion_loop("x", True, "none").rgi_code == "RGI.LOOP_OR_STRATEGY_INVALID"
    assert rgi.check_reflexion_loop("x", True, "last_attempt").rgi_code == "RGI.LOOP_OR_STRATEGY_INVALID"


def test_invalid_inputs():
    assert rgi.check_contract_data("x", "yes", True).rgi_code == "RGI.INVALID_INPUT"
    assert rgi.check_invalid_noncompetitive("x", 1, False).rgi_code == "RGI.INVALID_INPUT"
    assert rgi.check_verifier_no_solver_exec("x", False, "yes").rgi_code == "RGI.INVALID_INPUT"
    assert rgi.check_rubric_status("x", True, 0).rgi_code == "RGI.INVALID_INPUT"
    assert rgi.check_finding_clearance("x", 1, False).rgi_code == "RGI.INVALID_INPUT"
    assert rgi.check_full_batch_gate("x", True, "yes").rgi_code == "RGI.INVALID_INPUT"
    assert rgi.check_reflexion_loop("x", True, "maybe").rgi_code == "RGI.INVALID_INPUT"
    assert rgi.check_reflexion_loop("x", "yes", "reflexion").rgi_code == "RGI.INVALID_INPUT"


def test_audit_gaps_detected():
    a = rgi.audit(
        "x", distinct_data=False, invalid_can_win=True, verifier_executes_solver=True,
        findings_tracked=False, cleared_by_rerun=True, small_batch_is_gate_only=False,
        full_batch_required=False, strategy="none",
    )
    assert a["ok"] is False
    assert set(a["gaps"]) == {
        "V1_contract_data", "V2_invalid_noncompetitive", "V3_verifier_no_solver_exec",
        "V4_rubric_status", "V5_finding_clearance", "V6_full_batch_gate", "V7_reflexion_loop",
    }


def test_audit_invalid_propagates():
    a = rgi.audit("x", strategy="maybe")
    assert a["ok"] is False
    assert a["checks"]["V7_reflexion_loop"]["rgi_code"] == "RGI.INVALID_INPUT"


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import research_governance_integrity_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "RGI_PROBE_SCORED"
