"""evaluation_rigor_probe 单元测试（Kaggle RSNA 2026 前五名评估纪律机制化）。
来源：2nd place MURAD writeup §3（clues not proof / ±0.02 噪声 / 24-34 split）+
5th place RB 队 writeup §8（site shortcut 代理涨权威不涨）。
纪律：不进判定、不注册_LAZY、不读 key、不发网络、不写外部。
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from svagent import evaluation_rigor_probe as erp  # noqa: E402


BASE = dict(subject="t", tuned_on_eval_set=False, has_frozen_holdout=True,
            claimed_as_proof=False, sample_size=58, observed_delta=0.005,
            noise_floor=0.02, claimed_gain=False,
            proxy_gain=False, authority_gain=False, extrapolated_to_authority=False)


def test_selfcheck_all_pass():
    r = erp.selfcheck()
    assert r["flag"] == "EVALUATION_RIGOR_PROBE_SCORED"
    assert r["passed"] == r["total"] == 12
    assert all(r["cases"].values())


def test_boundary_fields_fixed_everywhere():
    b = erp._boundary_fields()
    assert b["verdict_unchanged"] is True
    assert b["consumed"] is False
    assert b["is_gate_verdict"] is False
    assert b["ambient_still_zero"] is True
    for r in (erp.audit(BASE), erp.selfcheck(), erp.check_eval_set_reuse("t", True, False, True)):
        for k, v in b.items():
            assert r[k] == v


def test_clean_claim_passes():
    r = erp.audit(BASE)
    assert r["code"] == "EVALUATION_RIGOR_CLEAN"
    assert r["erp_gaps"] == []


def test_eval_set_reuse_clue_not_proof():
    # 2nd place: later rules 用了全部 58 → clues not proof
    r = erp.check_eval_set_reuse("pf_floor", True, False, True)
    assert r["code"] == "EVALUATION_RIGOR_GAP_DETECTED"
    assert r["erp_detail"] == "CLUE_NOT_PROOF"
    assert r["erp_gap"] is True


def test_eval_set_reuse_frozen_holdout_clean():
    # 2nd place 正确做法: tune on 24 / keep 34 frozen
    r = erp.check_eval_set_reuse("frozen", True, True, True)
    assert r["code"] == "EVALUATION_RIGOR_CLEAN"
    assert r["erp_detail"] == "EVAL_SET_SEPARATED"


def test_eval_set_reuse_no_proof_claim_clean():
    r = erp.check_eval_set_reuse("honest", True, False, False)
    assert r["code"] == "EVALUATION_RIGOR_CLEAN"


def test_delta_below_noise_is_gap():
    # 2nd place: 58 例上 ±0.02 波动; +0.005 落在噪声内不能声称 gain
    r = erp.check_delta_vs_noise("small_gain", 58, 0.005, 0.02, True)
    assert r["code"] == "EVALUATION_RIGOR_GAP_DETECTED"
    assert r["erp_detail"] == "DELTA_BELOW_NOISE_FLOOR"


def test_delta_above_noise_clean():
    r = erp.check_delta_vs_noise("real_gain", 58, 0.05, 0.02, True)
    assert r["code"] == "EVALUATION_RIGOR_CLEAN"
    assert r["erp_detail"] == "DELTA_ABOVE_NOISE_FLOOR"


def test_no_gain_claim_below_noise_clean():
    r = erp.check_delta_vs_noise("honest", 58, 0.005, 0.02, False)
    assert r["code"] == "EVALUATION_RIGOR_CLEAN"


def test_proxy_authority_divergence_is_gap():
    # 5th place: site seen → report-label +0.019 但 58 expert 没涨
    r = erp.check_proxy_authority_divergence("site_shortcut", True, False, True)
    assert r["code"] == "EVALUATION_RIGOR_GAP_DETECTED"
    assert r["erp_detail"] == "PROXY_AUTHORITY_DIVERGENCE"


def test_proxy_authority_aligned_clean():
    r = erp.check_proxy_authority_divergence("aligned", True, True, True)
    assert r["code"] == "EVALUATION_RIGOR_CLEAN"
    assert r["erp_detail"] == "AUTHORITY_ALIGNED"


def test_proxy_reported_without_extrap_clean():
    r = erp.check_proxy_authority_divergence("honest_proxy", True, False, False)
    assert r["code"] == "EVALUATION_RIGOR_CLEAN"


def test_audit_collects_three_gaps():
    r = erp.audit(dict(BASE, tuned_on_eval_set=True, has_frozen_holdout=False,
                       claimed_as_proof=True, observed_delta=0.005, claimed_gain=True,
                       proxy_gain=True, authority_gain=False, extrapolated_to_authority=True))
    assert r["code"] == "EVALUATION_RIGOR_GAP_DETECTED"
    assert r["erp_gaps"] == ["CLUE_NOT_PROOF", "DELTA_BELOW_NOISE_FLOOR",
                             "PROXY_AUTHORITY_DIVERGENCE"]
    assert len(r["erp_dimensions"]) == 3


def test_literal_bool_string_rejected():
    assert erp.check_eval_set_reuse("t", "yes", False, True)["code"] == "erp_.INVALID_INPUT"
    assert erp.check_delta_vs_noise("t", 58, 0.1, 0.02, "True")["code"] == "erp_.INVALID_INPUT"
    assert erp.check_proxy_authority_divergence("t", True, False, "no")["code"] == "erp_.INVALID_INPUT"


def test_numeric_string_rejected():
    assert erp.check_delta_vs_noise("t", 58, "0.1", 0.02, True)["code"] == "erp_.INVALID_INPUT"
    assert erp.check_delta_vs_noise("t", "58", 0.1, 0.02, True)["code"] == "erp_.INVALID_INPUT"
    assert erp.check_delta_vs_noise("t", 58, 0.1, "0.02", True)["code"] == "erp_.INVALID_INPUT"


def test_bad_sample_size_rejected():
    for n in (0, -1, True, 1.5):
        assert erp.check_delta_vs_noise("t", n, 0.1, 0.02, True)["code"] == "erp_.INVALID_INPUT"


def test_nan_inf_rejected():
    for v in (float("nan"), float("inf"), float("-inf")):
        assert erp.check_delta_vs_noise("t", 58, v, 0.02, True)["code"] == "erp_.INVALID_INPUT"


def test_audit_any_invalid_field_rejects_all():
    bad = dict(BASE, claimed_gain="yes")
    r = erp.audit(bad)
    assert r["code"] == "erp_.INVALID_INPUT"
    assert r["ok"] is False


def test_one_page_honest_wording():
    assert "GAP_INCONCLUSIVE" in erp.check_delta_vs_noise("t", 58, 0.005, 0.02, True)["one_page"]
    assert "clue" in erp.check_eval_set_reuse("t", True, False, True)["one_page"]


def test_no_external_side_effect_imports():
    import inspect
    src = inspect.getsource(erp)
    for banned in ("requests", "urllib", "socket", "open(", "subprocess"):
        assert banned not in src
