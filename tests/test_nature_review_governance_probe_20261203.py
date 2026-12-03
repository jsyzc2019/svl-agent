"""nature_review_governance_probe 只读探针回归测试（2026-12-03 nature-review-studio 阅鉴借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import nature_review_governance_probe as nrg


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = nrg.selfcheck()
    assert r["flag"] == "NRG_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    assert nrg.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_audit_boundary(key):
    assert nrg.audit("x")[key] is BOUNDARY[key]


def test_audit_clean_and_flag():
    a = nrg.audit("x")
    assert a["ok"] is True
    assert a["flag"] == "NRG_SCORED"
    assert a["gaps"] == []
    assert len(a["checks"]) == 7


def test_n1_dual_output():
    assert nrg.check_dual_output("x", True, True, False).nrg_code == "NRG.DUAL_OUTPUT_ATOMIC"
    assert nrg.check_dual_output("x", True, False, False).nrg_code == "NRG.OUTPUT_CONTRACT_BROKEN"
    assert nrg.check_dual_output("x", True, True, True).nrg_code == "NRG.OUTPUT_CONTRACT_BROKEN"
    assert nrg.check_dual_output("x", False, True, False).nrg_code == "NRG.OUTPUT_CONTRACT_BROKEN"


def test_n2_revision_band():
    assert nrg.check_revision_band("x", "Major revision", True, False).nrg_code == "NRG.BAND_BOUNDED"
    assert nrg.check_revision_band("x", "cannot be assessed", True, False).nrg_code == "NRG.BAND_BOUNDED"
    assert nrg.check_revision_band("x", "Major revision", False, False).nrg_code == "NRG.BAND_UNBOUNDED"
    assert nrg.check_revision_band("x", "Major revision", True, True).nrg_code == "NRG.BAND_UNBOUNDED"
    assert nrg.check_revision_band("x", "maybe", True, False).nrg_code == "NRG.INVALID_INPUT"


def test_n3_done_calibration():
    assert nrg.check_done_calibration("x", True, True).nrg_code == "NRG.DONE_CALIBRATED"
    assert nrg.check_done_calibration("x", False, False).nrg_code == "NRG.DONE_CALIBRATED"
    assert nrg.check_done_calibration("x", False, True).nrg_code == "NRG.STATUS_INFLATED"


def test_n4_silent_qa():
    assert nrg.check_silent_qa("x", True, False).nrg_code == "NRG.QA_SILENT"
    assert nrg.check_silent_qa("x", True, True).nrg_code == "NRG.QA_LEAKED"
    assert nrg.check_silent_qa("x", False, False).nrg_code == "NRG.QA_LEAKED"


def test_n5_consensus_gate():
    assert nrg.check_consensus_gate("x", 2, True, False).nrg_code == "NRG.CONSENSUS_THRESHOLD"
    assert nrg.check_consensus_gate("x", 1, False, False).nrg_code == "NRG.CONSENSUS_THRESHOLD"
    assert nrg.check_consensus_gate("x", 1, True, False).nrg_code == "NRG.CONSENSUS_GATE_BROKEN"
    assert nrg.check_consensus_gate("x", 2, True, True).nrg_code == "NRG.CONSENSUS_GATE_BROKEN"


def test_n6_snapshot_gate():
    assert nrg.check_snapshot_gate("x", True, True, True, True).nrg_code == "NRG.SNAPSHOT_FAIL_CLOSED"
    assert nrg.check_snapshot_gate("x", True, True, False, False).nrg_code == "NRG.SNAPSHOT_FAIL_CLOSED"
    assert nrg.check_snapshot_gate("x", True, True, False, True).nrg_code == "NRG.SNAPSHOT_OVERWRITE"
    assert nrg.check_snapshot_gate("x", False, True, True, True).nrg_code == "NRG.SNAPSHOT_OVERWRITE"


def test_n7_evidence_integrity():
    assert nrg.check_evidence_integrity("x", True, True, True).nrg_code == "NRG.EVIDENCE_INTEGRITY"
    assert nrg.check_evidence_integrity("x", True, False, True).nrg_code == "NRG.FABRICATED_EVIDENCE"
    assert nrg.check_evidence_integrity("x", False, True, True).nrg_code == "NRG.FABRICATED_EVIDENCE"


def test_invalid_inputs():
    assert nrg.check_dual_output("x", "yes", True, False).nrg_code == "NRG.INVALID_INPUT"
    assert nrg.check_revision_band("x", 1, True, False).nrg_code == "NRG.INVALID_INPUT"
    assert nrg.check_done_calibration("x", 1, True).nrg_code == "NRG.INVALID_INPUT"
    assert nrg.check_silent_qa("x", True, "yes").nrg_code == "NRG.INVALID_INPUT"
    assert nrg.check_consensus_gate("x", -1, True, False).nrg_code == "NRG.INVALID_INPUT"
    assert nrg.check_consensus_gate("x", True, True, False).nrg_code == "NRG.INVALID_INPUT"
    assert nrg.check_snapshot_gate("x", True, True, "yes", True).nrg_code == "NRG.INVALID_INPUT"
    assert nrg.check_evidence_integrity("x", True, True, 0).nrg_code == "NRG.INVALID_INPUT"


def test_audit_gaps_detected():
    a = nrg.audit(
        "x", extra_files_emitted=True, decision_predicted=True, done_labeled=True,
        revised_ms_supplied=False, qa_emitted_to_file=True,
        raised_by_count=1, in_consensus_block=True,
        adversarial_passed=False, promoted=True, stats_from_pipeline=False,
    )
    assert a["ok"] is False
    assert set(a["gaps"]) == {
        "N1_dual_output", "N2_revision_band", "N3_done_calibration",
        "N4_silent_qa", "N5_consensus_gate", "N6_snapshot_gate",
        "N7_evidence_integrity",
    }


def test_audit_invalid_propagates():
    a = nrg.audit("x", band="maybe")
    assert a["ok"] is False
    assert a["checks"]["N2_revision_band"]["nrg_code"] == "NRG.INVALID_INPUT"


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import nature_review_governance_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "NRG_PROBE_SCORED"
