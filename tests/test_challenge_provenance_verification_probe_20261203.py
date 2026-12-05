"""challenge_provenance_verification_probe 只读探针回归测试（2026-12-03 Safari 第一百一十五轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import challenge_provenance_verification_probe as cpv


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = cpv.selfcheck()
    assert r["flag"] == "CPV_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = cpv.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "paths_categorized", "binary_success",
        "first_appearance_located", "first_appearance_hidden",
        "behavior_supported", "support_unverified",
        "shortcut_separated", "shortcut_pooled",
        "signature_aggregated", "signature_absent",
        "dual_judge_lens", "single_judge_lens",
        "two_scoring_reported", "single_scoring",
    }
    assert want <= set(cpv._A)
    for key in want:
        assert cpv._A[key][0].startswith("CPV.")


@pytest.mark.parametrize("fn,args", [
    (cpv.check_paths, ("s", True, False)),
    (cpv.check_first_appearance, ("s", True, False)),
    (cpv.check_shortcut, ("s", True, False)),
    (cpv.check_signature, ("s", True, False)),
    (cpv.check_dual_lens, ("s", True, False)),
    (cpv.check_two_scoring, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.cpv_code != "CPV.INVALID_INPUT"
    assert v.cpv_code not in cpv._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (cpv.check_behavior_support, ("s", True, "maybe")),
    (cpv.check_behavior_support, ("s", True, "partial")),
    (cpv.check_behavior_support, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).cpv_code == "CPV.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert cpv.check_behavior_support("s", True, "no").cpv_code == "CPV.SUPPORT_UNVERIFIED"
    assert cpv.check_behavior_support("s", True, "yes").cpv_code == "CPV.BEHAVIOR_SUPPORTED"


def test_int_as_bool_rejected():
    assert cpv.check_paths("s", 1, True).cpv_code == "CPV.INVALID_INPUT"


def test_audit_boundary():
    r = cpv.audit("s", paths_categorized=False, profile_scope="no")
    assert r["ok"] is False
    assert "V1_paths" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "CPV_SCORED"


def test_audit_clean():
    r = cpv.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in cpv.selfcheck()
    assert "all_passed" not in cpv.audit("s")
