"""retention_quantification_probe 只读探针回归测试（2026-12-04 前沿共同短板探索）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import retention_quantification_probe as ret

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_pass():
    r = ret.selfcheck()
    assert r["flag"] == "RET_PROBE_SCORED"
    assert all(r["details"].values())


@pytest.mark.parametrize("name", [
    "check_retention_definition", "check_frozen_holdout", "check_forgetting_curve",
    "check_rollback_guard", "check_state_hashchain", "check_horizon",
    "check_execution_basis",
])
def test_boundary_fields_fixed_everywhere(name):
    b = getattr(ret, name)("t", **({
        "check_retention_definition": {"has_baseline": True, "has_retention_numerator": True},
        "check_frozen_holdout": {"frozen_eval_set": True, "sessions_compared": 2},
        "check_forgetting_curve": {"checkpoints": 3, "has_half_life_or_ci": True},
        "check_rollback_guard": {"explicit_rollback_count": 0,
                                 "implicit_overwrite_counted": True,
                                 "regression_threshold_defined": True},
        "check_state_hashchain": {"before_fp": "a" * 64, "after_fp": "a" * 64,
                                  "load_fp": "a" * 64, "full_state_hashed": True},
        "check_horizon": {"rounds": 20, "n_min": 20, "has_variance_or_ci": True},
        "check_execution_basis": {"from_engine_trace": True,
                                  "source_string_matched": False, "golden_preloaded": False},
    }[name]))
    assert all(b.as_dict()[k] == v for k, v in BOUNDARY.items())


def test_audit_boundary_fields():
    a = ret.audit("t")
    assert all(a[k] == v for k, v in BOUNDARY.items())


def test_retention_definition_needs_both_sides():
    assert ret.check_retention_definition("t", has_baseline=False,
           has_retention_numerator=True).ret_code == "RET.UNDEFINED_RETENTION"
    assert ret.check_retention_definition("t", has_baseline=True,
           has_retention_numerator=True).ret_code == "RET.RETENTION_DEFINED"


def test_frozen_holdout_requires_two_sessions():
    assert ret.check_frozen_holdout("t", frozen_eval_set=True,
           sessions_compared=1).ret_code == "RET.MOVING_TARGET"
    assert ret.check_frozen_holdout("t", frozen_eval_set=True,
           sessions_compared=2).ret_code == "RET.FROZEN_HOLDOUT"


def test_forgetting_curve_needs_three_checkpoints_and_stat():
    assert ret.check_forgetting_curve("t", checkpoints=2,
           has_half_life_or_ci=True).ret_code == "RET.POINT_ONLY"
    assert ret.check_forgetting_curve("t", checkpoints=3,
           has_half_life_or_ci=False).ret_code == "RET.POINT_ONLY"
    assert ret.check_forgetting_curve("t", checkpoints=3,
           has_half_life_or_ci=True).ret_code == "RET.FORGETTING_CURVE"


def test_rollback_counts_implicit_overwrite():
    # 只统计显式 rollback 不算 guarded（DS Q3 加固）
    assert ret.check_rollback_guard("t", explicit_rollback_count=5,
           implicit_overwrite_counted=False,
           regression_threshold_defined=True).ret_code == "RET.ROLLBACK_UNGUARDED"
    assert ret.check_rollback_guard("t", explicit_rollback_count=0,
           implicit_overwrite_counted=True,
           regression_threshold_defined=True).ret_code == "RET.ROLLBACK_GUARDED"


def test_state_hashchain_detects_broken_chain():
    fp = ret.fingerprint({"predicates": ["a", "b"], "version": 3})
    other = ret.fingerprint({"predicates": ["a"], "version": 3})
    assert ret.check_state_hashchain("t", before_fp=fp, after_fp=fp,
           load_fp=fp, full_state_hashed=True).ret_code == "RET.STATE_HASHCHAIN"
    assert ret.check_state_hashchain("t", before_fp=fp, after_fp=other,
           load_fp=other, full_state_hashed=True).ret_code == "RET.HASHCHAIN_BROKEN"
    assert ret.check_state_hashchain("t", before_fp=fp, after_fp=fp,
           load_fp=fp, full_state_hashed=False).ret_code == "RET.HASHCHAIN_BROKEN"


def test_fingerprint_deterministic_and_order_insensitive():
    assert ret.fingerprint({"a": 1, "b": 2}) == ret.fingerprint({"b": 2, "a": 1})
    assert ret.fingerprint({"a": 1}) != ret.fingerprint({"a": 2})


def test_horizon_needs_min_rounds_and_variance():
    assert ret.check_horizon("t", rounds=2, n_min=20,
           has_variance_or_ci=True).ret_code == "RET.SHORT_HORIZON"
    assert ret.check_horizon("t", rounds=24, n_min=20,
           has_variance_or_ci=False).ret_code == "RET.SHORT_HORIZON"
    assert ret.check_horizon("t", rounds=24, n_min=20,
           has_variance_or_ci=True).ret_code == "RET.SUFFICIENT_HORIZON"


def test_execution_basis_rejects_string_match_and_golden():
    assert ret.check_execution_basis("t", from_engine_trace=False,
           source_string_matched=False, golden_preloaded=False).ret_code == "RET.STRING_MATCH_ONLY"
    assert ret.check_execution_basis("t", from_engine_trace=True,
           source_string_matched=True, golden_preloaded=False).ret_code == "RET.STRING_MATCH_ONLY"
    assert ret.check_execution_basis("t", from_engine_trace=True,
           source_string_matched=False, golden_preloaded=True).ret_code == "RET.STRING_MATCH_ONLY"
    assert ret.check_execution_basis("t", from_engine_trace=True,
           source_string_matched=False, golden_preloaded=False).ret_code == "RET.REAL_EXECUTION"


def test_literal_bool_and_negative_int_rejected():
    assert ret.check_retention_definition("t", has_baseline="true",
           has_retention_numerator=True).ret_code == "RET.INVALID_INPUT"
    assert ret.check_frozen_holdout("t", frozen_eval_set=1,
           sessions_compared=2).ret_code == "RET.INVALID_INPUT"
    assert ret.check_frozen_holdout("t", frozen_eval_set=True,
           sessions_compared=-1).ret_code == "RET.INVALID_INPUT"


def test_audit_shortcircuit_on_invalid():
    r = ret.audit("t", rounds=-1)
    assert r["flag"] == "RET.INVALID_INPUT"
    assert r["ok"] is False
    assert r["n_invalid"] >= 1


def test_audit_clean_and_gap():
    fp = ret.fingerprint({"x": 1})
    assert ret.audit("t", before_fp=fp, after_fp=fp, load_fp=fp)["flag"] == "RET_SCORED"
    assert ret.audit("t", before_fp=fp, after_fp=fp, load_fp=fp,
                     frozen_eval_set=False)["flag"] == "RET_GAP"


@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import retention_quantification_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code],
          cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "RET_PROBE_SCORED"
