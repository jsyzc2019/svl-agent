"""intrinsic_self_correction_probe 只读探针回归测试（2026-12-03 两篇自我纠错/自评偏差阅鉴借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import intrinsic_self_correction_probe as isc


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = isc.selfcheck()
    assert r["flag"] == "ISC_PROBE_SCORED"
    assert r["passed"] == r["n"] == 15
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    assert isc.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_audit_boundary(key):
    assert isc.audit("x")[key] is BOUNDARY[key]


def test_audit_clean_and_flag():
    a = isc.audit("x")
    assert a["ok"] is True
    assert a["flag"] == "ISC_SCORED"
    assert a["gaps"] == []
    assert len(a["checks"]) == 7


def test_v1_oracle_separated():
    assert isc.check_oracle_separated("x", True, False).isc_code == "ISC.ORACLE_SEPARATED"
    assert isc.check_oracle_separated("x", True, True).isc_code == "ISC.ORACLE_AS_SELF_CORRECTION"
    assert isc.check_oracle_separated("x", False, True).isc_code == "ISC.ORACLE_SEPARATED"


def test_v2_intrinsic_degradation():
    assert isc.check_intrinsic_degradation("x", True, True).isc_code == "ISC.INTRINSIC_DEGRADATION_REPORTED"
    assert isc.check_intrinsic_degradation("x", True, False).isc_code == "ISC.INTRINSIC_DEGRADATION_HIDDEN"
    assert isc.check_intrinsic_degradation("x", False, False).isc_code == "ISC.INTRINSIC_DEGRADATION_REPORTED"


def test_v3_equal_cost_baseline():
    assert isc.check_equal_cost_baseline("x", True, 3).isc_code == "ISC.EQUAL_COST_BASELINE"
    assert isc.check_equal_cost_baseline("x", True, 0).isc_code == "ISC.COST_BASELINE_MISSING"
    assert isc.check_equal_cost_baseline("x", False, 0).isc_code == "ISC.EQUAL_COST_BASELINE"


def test_v4_prompt_fair():
    assert isc.check_prompt_fair("x", True, "yes").isc_code == "ISC.PROMPT_FAIR"
    assert isc.check_prompt_fair("x", True, "no").isc_code == "ISC.PROMPT_ASYMMETRIC"
    assert isc.check_prompt_fair("x", False, "no").isc_code == "ISC.PROMPT_FAIR"


def test_v5_consistency_not_correction():
    assert isc.check_consistency_not_correction("x", True, False).isc_code == "ISC.CONSISTENCY_NOT_CORRECTION"
    assert isc.check_consistency_not_correction("x", True, True).isc_code == "ISC.CONSISTENCY_AS_CORRECTION"
    assert isc.check_consistency_not_correction("x", False, True).isc_code == "ISC.CONSISTENCY_NOT_CORRECTION"


def test_v6_self_recognition_confound():
    assert isc.check_self_recognition_confound("x", True, True).isc_code == "ISC.SELF_RECOGNITION_CONFOUND_SEPARATED"
    assert isc.check_self_recognition_confound("x", True, False).isc_code == "ISC.SELF_RECOGNITION_CONFOUND"
    assert isc.check_self_recognition_confound("x", False, False).isc_code == "ISC.SELF_RECOGNITION_CONFOUND_SEPARATED"


def test_v7_confounder_control():
    assert isc.check_confounder_control("x", True, True).isc_code == "ISC.CONFOUNDER_CONTROL_PRESENT"
    assert isc.check_confounder_control("x", True, False).isc_code == "ISC.CONFOUNDER_CONTROL_ABSENT"
    assert isc.check_confounder_control("x", False, False).isc_code == "ISC.CONFOUNDER_CONTROL_PRESENT"


def test_invalid_bool_enum_int():
    assert isc.check_oracle_separated("x", 1, False).isc_code == "ISC.INVALID_INPUT"
    assert isc.check_intrinsic_degradation("x", "yes", True).isc_code == "ISC.INVALID_INPUT"
    assert isc.check_prompt_fair("x", True, "maybe").isc_code == "ISC.INVALID_INPUT"
    assert isc.check_prompt_fair("x", True, "partial").isc_code == "ISC.INVALID_INPUT"
    assert isc.check_equal_cost_baseline("x", True, -1).isc_code == "ISC.INVALID_INPUT"
    assert isc.check_equal_cost_baseline("x", True, True).isc_code == "ISC.INVALID_INPUT"


def test_audit_detects_gaps():
    a = isc.audit("x", used_oracle_labels=True, degradation_reported=False,
                  confound_separated=False)
    assert a["ok"] is False
    assert "V1_oracle_separated" in a["gaps"]
    assert "V2_intrinsic_degradation" in a["gaps"]
    assert "V6_self_recognition_confound" in a["gaps"]


def test_audit_invalid_partial_only_affects_v4():
    a = isc.audit("x", fairness_scope="partial")
    assert a["ok"] is False
    assert a["checks"]["V4_prompt_fair"]["isc_code"] == "ISC.INVALID_INPUT"
    assert a["checks"]["V1_oracle_separated"]["isc_code"] == "ISC.ORACLE_SEPARATED"
