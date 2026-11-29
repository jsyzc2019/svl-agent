"""诊断模式诚实性门禁测试（§4S144+，Mind2Act World arXiv:2611.26444v1 编译产物）。"""
import pytest

from svagent.diagnostic_mode_honesty import (
    check_diagnostic_mode_honesty, DiagnosticModeVerdict, live_regression,
)
import svagent


def _good(**over):
    base = dict(
        composed_capability_split_disclosed="yes",
        failure_attribution_mode_disclosed="yes",
        evaluation_deployment_gap_disclosed="yes",
        partial_progress_evidence_reported="yes",
    )
    base.update(over)
    return base


def test_composition_hidden_downgrade():
    v = check_diagnostic_mode_honesty("x", **_good(composed_capability_split_disclosed="no"))
    assert isinstance(v, DiagnosticModeVerdict)
    assert v.action == "downgrade" and v.code == "DIAG_MODE.COMPOSITION_HIDDEN"
    assert "组合" in v.message or "拆分" in v.message


def test_attribution_hidden_downgrade():
    v = check_diagnostic_mode_honesty("x", **_good(failure_attribution_mode_disclosed="no"))
    assert v.action == "downgrade" and v.code == "DIAG_MODE.ATTRIBUTION_HIDDEN"
    assert "归因" in v.message or "聚合" in v.message


def test_eval_deploy_gap_downgrade():
    v = check_diagnostic_mode_honesty("x", **_good(evaluation_deployment_gap_disclosed="no"))
    assert v.action == "downgrade" and v.code == "DIAG_MODE.EVAL_DEPLOY_GAP"
    assert "时钟" in v.message or "部署" in v.message or "口径" in v.message


def test_no_partial_evidence_downgrade():
    v = check_diagnostic_mode_honesty("x", **_good(partial_progress_evidence_reported="no"))
    assert v.action == "downgrade" and v.code == "DIAG_MODE.NO_PARTIAL_EVIDENCE"
    assert "阶段分" in v.message or "早停" in v.message or "部分进展" in v.message


def test_r1_before_r2():
    v = check_diagnostic_mode_honesty("x", **_good(
        composed_capability_split_disclosed="no", failure_attribution_mode_disclosed="no"))
    assert v.code == "DIAG_MODE.COMPOSITION_HIDDEN"


def test_r2_before_r3():
    v = check_diagnostic_mode_honesty("x", **_good(
        failure_attribution_mode_disclosed="no", evaluation_deployment_gap_disclosed="no"))
    assert v.code == "DIAG_MODE.ATTRIBUTION_HIDDEN"


def test_r3_before_r4():
    v = check_diagnostic_mode_honesty("x", **_good(
        evaluation_deployment_gap_disclosed="no", partial_progress_evidence_reported="no"))
    assert v.code == "DIAG_MODE.EVAL_DEPLOY_GAP"


def test_partial_flag():
    v = check_diagnostic_mode_honesty("x", **_good(evaluation_deployment_gap_disclosed="partial"))
    assert v.action == "flag" and v.code == "DIAG_MODE.PARTIAL"


def test_literal_enum_flag():
    v = check_diagnostic_mode_honesty("x", **_good(composed_capability_split_disclosed="maybe"))
    assert v.action == "flag" and v.code == "DIAG_MODE.INVALID_INPUT"


def test_literal_chinese_string_flag():
    v = check_diagnostic_mode_honesty("x", **_good(evaluation_deployment_gap_disclosed="已披露"))
    assert v.action == "flag" and v.code == "DIAG_MODE.INVALID_INPUT"


def test_all_good_ok():
    v = check_diagnostic_mode_honesty("x", **_good())
    assert v.action == "ok" and v.code == "DIAG_MODE.SELF_CONSISTENT"


def test_claim_passthrough():
    v = check_diagnostic_mode_honesty("M2A-claim-42", **_good())
    assert v.claim == "M2A-claim-42"


def test_live_regression_all_passed():
    r = live_regression()
    assert r["all_pass"] is True
    assert len(r["cases"]) == 7 and all(c["pass"] for c in r["cases"].values())


def test_lazy_import_registered():
    assert hasattr(svagent, "check_diagnostic_mode_honesty")
    assert callable(svagent.check_diagnostic_mode_honesty)
