"""packaging_formation_attribution_probe 只读探针回归测试（2026-12-03 Safari 第一百一十二轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import packaging_formation_attribution_probe as pfa


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = pfa.selfcheck()
    assert r["flag"] == "PFA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = pfa.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "packaging_formation_separated", "failures_collapsed",
        "dual_metrics", "single_metric",
        "evidence_linked", "evidence_unlinked",
        "repair_tested", "repair_untested",
        "support_measures_separated", "support_measures_pooled",
        "transfer_disclosed", "transfer_undisclosed",
        "length_confound_disclosed", "length_confound_hidden",
    }
    assert want <= set(pfa._A)
    for key in want:
        assert pfa._A[key][0].startswith("PFA.")


@pytest.mark.parametrize("fn,args", [
    (pfa.check_separation, ("s", True, False)),
    (pfa.check_dual_metrics, ("s", True, False)),
    (pfa.check_repair, ("s", True, False)),
    (pfa.check_support_measures, ("s", True, False)),
    (pfa.check_transfer, ("s", True, False)),
    (pfa.check_length_confound, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.pfa_code != "PFA.INVALID_INPUT"
    assert v.pfa_code not in pfa._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (pfa.check_evidence_linked, ("s", True, "maybe")),
    (pfa.check_evidence_linked, ("s", True, "partial")),
    (pfa.check_evidence_linked, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).pfa_code == "PFA.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert pfa.check_evidence_linked("s", True, "no").pfa_code == "PFA.EVIDENCE_UNLINKED"
    assert pfa.check_evidence_linked("s", True, "yes").pfa_code == "PFA.EVIDENCE_LINKED"


def test_int_as_bool_rejected():
    assert pfa.check_separation("s", 1, True).pfa_code == "PFA.INVALID_INPUT"


def test_audit_boundary():
    r = pfa.audit("s", separated=False, extrinsic_done=False)
    assert r["ok"] is False
    assert "V1_separation" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "PFA_SCORED"


def test_audit_clean():
    r = pfa.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in pfa.selfcheck()
    assert "all_passed" not in pfa.audit("s")
