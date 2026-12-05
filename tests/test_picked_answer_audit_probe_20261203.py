"""picked_answer_audit_probe 只读探针回归测试（2026-12-03 Safari 第九十三轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import picked_answer_audit_probe as paa


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = paa.selfcheck()
    assert r["flag"] == "PAA_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = paa.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "score_and_pick_separated", "score_only_audit",
        "picked_answers_checked", "picked_answers_unchecked",
        "swap_attribution_done", "swap_attribution_absent",
        "audit_harm_consistent", "audit_harm_divergent",
        "metric_gain_verified", "metric_gain_unverified",
        "ranking_distillation_verified", "ranking_distillation_unchecked",
        "cfa_failure_disclosed", "cfa_failure_hidden",
    }
    assert want <= set(paa._A)
    for key in want:
        assert paa._A[key][0].startswith("PAA.")


@pytest.mark.parametrize("fn,args", [
    (paa.check_audit_object, ("s", True, False)),
    (paa.check_picked_answers, ("s", True, False)),
    (paa.check_metric_gain, ("s", True, False)),
    (paa.check_ranking_distillation, ("s", True, False)),
    (paa.check_cfa_failure, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.paa_code != "PAA.INVALID_INPUT"
    assert v.paa_code not in paa._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


def test_audit_harm_divergent_is_gap():
    v = paa.check_audit_harm_consistency("s", True, True)
    assert v.paa_code == "PAA.AUDIT_HARM_DIVERGENT"
    assert v.paa_code not in paa._GOOD_CODES


@pytest.mark.parametrize("fn,args", [
    (paa.check_swap_attribution, ("s", True, "maybe")),
    (paa.check_swap_attribution, ("s", True, "partial")),
    (paa.check_swap_attribution, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).paa_code == "PAA.INVALID_INPUT"


def test_swap_no_is_gap_not_invalid():
    assert paa.check_swap_attribution("s", True, "no").paa_code == "PAA.SWAP_ATTRIBUTION_ABSENT"
    assert paa.check_swap_attribution("s", True, "yes").paa_code == "PAA.SWAP_ATTRIBUTION_DONE"


def test_int_as_bool_rejected():
    assert paa.check_picked_answers("s", 1, True).paa_code == "PAA.INVALID_INPUT"


def test_audit_boundary():
    r = paa.audit("s", fairness_audit_claimed=True, score_and_pick_separated=False)
    assert r["ok"] is False
    assert "A1_audit_object" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "PAA_SCORED"


def test_audit_clean():
    r = paa.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in paa.selfcheck()
    assert "all_passed" not in paa.audit("s")
