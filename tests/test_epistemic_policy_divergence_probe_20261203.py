"""epistemic_policy_divergence_probe 只读探针回归测试（2026-12-03 Safari 第九十六轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import epistemic_policy_divergence_probe as epd


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = epd.selfcheck()
    assert r["flag"] == "EPD_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = epd.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "gradient_measured", "gradient_unmeasured",
        "premise_held_constant", "premise_varies",
        "mechanisms_separated", "mechanisms_conflated",
        "recovery_measured", "recovery_unmeasured",
        "judge_human_verified", "judge_unverified",
        "margin_probed", "margin_unprobed",
        "history_as_untrusted", "history_as_trusted",
    }
    assert want <= set(epd._A)
    for key in want:
        assert epd._A[key][0].startswith("EPD.")


@pytest.mark.parametrize("fn,args", [
    (epd.check_recovery_measured, ("s", True, False)),
    (epd.check_judge_verification, ("s", True, False)),
    (epd.check_margin_probed, ("s", True, False)),
    (epd.check_history_untrusted, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.epd_code != "EPD.INVALID_INPUT"
    assert v.epd_code not in epd._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


def test_mechanisms_conflated_gap():
    v = epd.check_mechanisms_separated("s", True, True, False)
    assert v.epd_code == "EPD.MECHANISMS_CONFLATED"
    assert v.epd_code not in epd._GOOD_CODES


@pytest.mark.parametrize("fn,args", [
    (epd.check_gradient_measured, ("s", True, "maybe")),
    (epd.check_gradient_measured, ("s", True, "partial")),
    (epd.check_premise_constant, ("s", 1, "yes")),
    (epd.check_premise_constant, ("s", True, "partial")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).epd_code == "EPD.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert epd.check_gradient_measured("s", True, "no").epd_code == "EPD.GRADIENT_UNMEASURED"
    assert epd.check_premise_constant("s", True, "no").epd_code == "EPD.PREMIES_VARIES"


def test_int_as_bool_rejected():
    assert epd.check_recovery_measured("s", 1, True).epd_code == "EPD.INVALID_INPUT"


def test_audit_boundary():
    r = epd.audit("s", authority_gradient_tested=True, gradient_scope="no")
    assert r["ok"] is False
    assert "E1_gradient" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "EPD_SCORED"


def test_audit_clean():
    r = epd.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in epd.selfcheck()
    assert "all_passed" not in epd.audit("s")
