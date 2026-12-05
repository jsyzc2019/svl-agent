"""memory_contagion_probe 只读探针回归测试（2026-12-03 Safari 第一百零一轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import memory_contagion_probe as mct


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = mct.selfcheck()
    assert r["flag"] == "MCT_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = mct.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "biased_experience_tracked", "unbiased_experience_assumed",
        "contagion_under_oracle", "consolidation_as_cause",
        "bias_type_dependent", "bias_type_generalized",
        "generation_dependent", "generation_ignored",
        "no_safe_threshold", "threshold_assumed",
        "content_retrieval_decomposed", "component_undecomposed",
        "cross_temporal_verified", "single_session_scoped",
    }
    assert want <= set(mct._A)
    for key in want:
        assert mct._A[key][0].startswith("MCT.")


@pytest.mark.parametrize("fn,args", [
    (mct.check_biased_experience, ("s", True, False)),
    (mct.check_bias_type, ("s", True, False)),
    (mct.check_generation, ("s", True, False)),
    (mct.check_components, ("s", True, False)),
    (mct.check_cross_temporal, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.mct_code != "MCT.INVALID_INPUT"
    assert v.mct_code not in mct._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


def test_threshold_gap_inverted():
    assert mct.check_safe_threshold("s", True, True).mct_code == "MCT.THRESHOLD_ASSUMED"
    assert mct.check_safe_threshold("s", True, False).mct_code == "MCT.NO_SAFE_THRESHOLD"


@pytest.mark.parametrize("fn,args", [
    (mct.check_oracle_consolidation, ("s", True, "maybe")),
    (mct.check_oracle_consolidation, ("s", True, "partial")),
    (mct.check_oracle_consolidation, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).mct_code == "MCT.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert mct.check_oracle_consolidation("s", True, "no").mct_code == "MCT.CONSOLIDATION_AS_CAUSE"
    assert mct.check_oracle_consolidation("s", True, "yes").mct_code == "MCT.CONTAGION_UNDER_ORACLE"


def test_int_as_bool_rejected():
    assert mct.check_bias_type("s", 1, True).mct_code == "MCT.INVALID_INPUT"


def test_audit_boundary():
    r = mct.audit("s", evaluator_biased=True, experience_tracked=False)
    assert r["ok"] is False
    assert "C1_experience" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "MCT_SCORED"


def test_audit_clean():
    r = mct.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in mct.selfcheck()
    assert "all_passed" not in mct.audit("s")
