"""self_improvement_governance_probe 只读探针回归测试（2026-12-03 十文献阅鉴借鉴）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import self_improvement_governance_probe as sig


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = sig.selfcheck()
    assert r["flag"] == "SIG_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = sig.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "descendant_aggregate", "current_performance_as_potential",
        "new_variant_only", "overwrite_top",
        "cross_round_feedback", "no_cross_round_feedback",
        "extrapolation_beats_baseline", "in_sample_only",
        "heldout_extrapolation", "interpolation_as_extrapolation",
        "self_eval_nonfinal", "self_eval_as_truth",
        "scorable_metric_declared", "metric_undeclared",
    }
    assert want <= set(sig._A)


@pytest.mark.parametrize("key", [k for k in sig._A if k != "invalid"])
def test_every_code_has_message(key):
    code, msg = sig._A[key]
    assert code.startswith("SIG.")
    assert isinstance(msg, str) and msg


def test_audit_boundary_fields():
    r = sig.audit("s")
    assert r["flag"] == "SIG_SCORED"
    assert r["ok"] is True
    for k, v in BOUNDARY.items():
        assert r[k] is v


def test_audit_detects_each_gap():
    cases = {
        "uses_descendant_aggregate": False,
        "preserves_existing": False,
        "fed_back": False,
        "extrapolation_scope": "no",
        "heldout_locked": False,
        "declared_nonfinal": False,
        "metric_declared": False,
    }
    for kw, val in cases.items():
        r = sig.audit("gap", **{kw: val})
        assert r["ok"] is False and r["gaps"], kw


def test_literal_enum_rejected():
    for bad in ("maybe", "partial", "", 1, True, None):
        assert sig.check_extrapolation_beats_baseline("s", True, bad).sig_code == "SIG.INVALID_INPUT"


@pytest.mark.parametrize("fn,args", [
    (sig.check_descendant_aggregate, ("s", 1, True)),
    (sig.check_new_variant_only, ("s", "yes", True)),
    (sig.check_cross_round_feedback, ("s", True, 0)),
    (sig.check_heldout_extrapolation, ("s", True, "yes")),
    (sig.check_self_eval_nonfinal, ("s", True, 1)),
    (sig.check_scorable_metric, ("s", 1.0, True)),
])
def test_int_and_str_as_bool_rejected(fn, args):
    assert fn(*args).sig_code == "SIG.INVALID_INPUT"


def test_invalid_short_circuits_audit():
    r = sig.audit("s", extrapolation_scope="partial", metric_declared=False)
    assert r["ok"] is False
    assert r["checks"]["V4_extrapolation_baseline"]["sig_code"] == "SIG.INVALID_INPUT"


def test_no_all_passed_key():
    r = sig.selfcheck()
    assert "all_passed" not in r and "all_passed" not in sig.audit("s")
