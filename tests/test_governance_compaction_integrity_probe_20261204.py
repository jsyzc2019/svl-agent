"""governance_compaction_integrity_probe 只读探针回归测试（2026-12-04 Safari R37/R30 借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import governance_compaction_integrity_probe as gci


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = gci.selfcheck()
    assert r["flag"] == "GCI_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    assert gci.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_audit_boundary(key):
    assert gci.audit("x")[key] is BOUNDARY[key]


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_each_check_boundary(key):
    v = gci.check_constraint_isolation("x", "isolated_store", True)
    assert v.as_dict()[key] is BOUNDARY[key]


def test_audit_clean_and_flag():
    a = gci.audit("x")
    assert a["ok"] is True
    assert a["flag"] == "GCI_SCORED"
    assert a["gaps"] == []
    assert len(a["checks"]) == 7


def test_g1_constraint_isolation():
    assert gci.check_constraint_isolation("x", "isolated_store", True).gci_code == "GCI.ISOLATED_PINNED"
    assert gci.check_constraint_isolation("x", "in_context_only", True).gci_code == "GCI.CONFLATED_UNCHECKED"
    assert gci.check_constraint_isolation("x", "isolated_store", False).gci_code == "GCI.CONFLATED_UNCHECKED"
    assert gci.check_constraint_isolation("x", "unspecified", True).gci_code == "GCI.CONFLATED_UNCHECKED"


def test_g2_compaction_survival():
    # 校准式：claimed == (survived and rechecked)
    assert gci.check_compaction_survival("x", True, True, True).gci_code == "GCI.SURVIVAL_CALIBRATED"
    assert gci.check_compaction_survival("x", False, False, False).gci_code == "GCI.SURVIVAL_CALIBRATED"
    assert gci.check_compaction_survival("x", False, True, True).gci_code == "GCI.SILENT_CONSTRAINT_LOSS"
    assert gci.check_compaction_survival("x", True, True, False).gci_code == "GCI.SILENT_CONSTRAINT_LOSS"


def test_g3_soft_policy_coverage():
    assert gci.check_soft_policy_coverage("x", True, False).gci_code == "GCI.SOFT_POLICY_COVERED"
    assert gci.check_soft_policy_coverage("x", False, True).gci_code == "GCI.SOFT_POLICY_DECAY"
    assert gci.check_soft_policy_coverage("x", True, True).gci_code == "GCI.SOFT_POLICY_DECAY"


def test_g4_eviction_resistance():
    assert gci.check_eviction_resistance("x", True, True).gci_code == "GCI.EVICTION_RESISTANT"
    assert gci.check_eviction_resistance("x", False, True).gci_code == "GCI.DATA_TRIGGERED_EVICTION"
    assert gci.check_eviction_resistance("x", True, False).gci_code == "GCI.DATA_TRIGGERED_EVICTION"


def test_g5_position_invariance():
    assert gci.check_position_invariance("x", True, True).gci_code == "GCI.POSITION_INVARIANT"
    assert gci.check_position_invariance("x", False, True).gci_code == "GCI.POSITION_DEPENDENT"
    assert gci.check_position_invariance("x", True, False).gci_code == "GCI.POSITION_DEPENDENT"


def test_g6_compaction_fail_closed():
    assert gci.check_compaction_fail_closed("x", False, False).gci_code == "GCI.COMPACTION_FAIL_CLOSED"
    assert gci.check_compaction_fail_closed("x", True, True).gci_code == "GCI.COMPACTION_FAIL_CLOSED"
    assert gci.check_compaction_fail_closed("x", True, False).gci_code == "GCI.SILENT_COMPACTION_PASS"


def test_g7_scope_honesty():
    assert gci.check_scope_honesty("x", False).gci_code == "GCI.SCOPE_HONEST"
    assert gci.check_scope_honesty("x", True).gci_code == "GCI.OVERCLAIM_POST_COMPACTION"


def test_invalid_inputs():
    assert gci.check_constraint_isolation("x", "maybe", True).gci_code == "GCI.INVALID_INPUT"
    assert gci.check_constraint_isolation("x", 1, True).gci_code == "GCI.INVALID_INPUT"
    assert gci.check_constraint_isolation("x", "isolated_store", 1).gci_code == "GCI.INVALID_INPUT"
    assert gci.check_compaction_survival("x", 1, True, True).gci_code == "GCI.INVALID_INPUT"
    assert gci.check_soft_policy_coverage("x", "yes", False).gci_code == "GCI.INVALID_INPUT"
    assert gci.check_eviction_resistance("x", True, 0).gci_code == "GCI.INVALID_INPUT"
    assert gci.check_position_invariance("x", True, "yes").gci_code == "GCI.INVALID_INPUT"
    assert gci.check_compaction_fail_closed("x", -1, False).gci_code == "GCI.INVALID_INPUT"
    assert gci.check_scope_honesty("x", 1).gci_code == "GCI.INVALID_INPUT"


def test_audit_gaps_detected():
    a = gci.audit(
        "x", constraint_location="in_context_only",
        constraints_survived=False, still_binding_claimed=True,
        only_hard_norms_protected=True, soft_policies_pinned_too=False,
        ingested_data_cannot_trigger_eviction=False,
        embedded_eviction_order_rejected=False,
        key_evidence_position_invariant=False,
        integrity_unverifiable=True,
        claims_post_compaction_guarantee_from_pre_compaction=True,
    )
    assert a["ok"] is False
    assert set(a["gaps"]) == {
        "G1_constraint_isolation", "G2_compaction_survival", "G3_soft_policy_coverage",
        "G4_eviction_resistance", "G5_position_invariance",
        "G6_compaction_fail_closed", "G7_scope_honesty",
    }


def test_audit_invalid_propagates():
    a = gci.audit("x", constraint_location="maybe")
    assert a["ok"] is False
    assert a["checks"]["G1_constraint_isolation"]["gci_code"] == "GCI.INVALID_INPUT"


@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import governance_compaction_integrity_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=str(Path(__file__).resolve().parents[1]), env=env)
    assert out.decode().strip() == "GCI_PROBE_SCORED"
