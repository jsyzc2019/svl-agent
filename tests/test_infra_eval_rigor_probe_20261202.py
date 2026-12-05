"""infra_eval_rigor_probe 独立测试（arXiv:2611.19061 LLM for AI Infra 综述借鉴，2026-12-02）。
验证四维 GAP 检出 + 字面串拒绝 + 干净放行 + 边界四值 + 不自封 L5。
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from svagent import infra_eval_rigor_probe as ierp

BASE = dict(subject="sc", eval_passed=True, conditions_disclosed=True,
            claimed_general_correctness=False, eval_env="same_conditions",
            metric_mode="native_preserved", baseline_kept=True,
            optimized_against_evaluator=False, evaluator_changed=False,
            deployment_checked=True, optimization_performed=True,
            cost_basis="consistent_disclosed")


def test_conditional_as_unconditional():
    r = ierp.check_conditional_verdict("s", True, False, True)
    assert r["ierp_gap"] is True and r["ierp_detail"] == "CONDITIONAL_AS_UNCONDITIONAL"
    assert r["code"] == ierp._A["gap"]


def test_conditional_with_disclosure_ok():
    r = ierp.check_conditional_verdict("s", True, True, True)
    assert r["ierp_gap"] is False


def test_cross_study_diff_env():
    r = ierp.check_cross_study_comparability("s", "different_conditions",
                                             "native_preserved", True)
    assert r["ierp_gap"] is True and r["ierp_detail"] == "INCOMPARABLE_AGGREGATION"


def test_cross_study_collapsed_score():
    r = ierp.check_cross_study_comparability("s", "same_conditions",
                                             "collapsed_single_score", True)
    assert r["ierp_gap"] is True


def test_cross_study_no_baseline():
    r = ierp.check_cross_study_comparability("s", "same_conditions",
                                             "native_preserved", False)
    assert r["ierp_gap"] is True


def test_cross_study_clean():
    r = ierp.check_cross_study_comparability("s", "different_conditions",
                                             "declared_none", True)
    assert r["ierp_gap"] is False


def test_evaluator_overfit():
    r = ierp.check_evaluator_overfit("s", True, False, False)
    assert r["ierp_gap"] is True and r["ierp_detail"] == "EVALUATOR_OVERFIT_UNCHECKED"


def test_evaluator_changed_ok():
    r = ierp.check_evaluator_overfit("s", True, True, False)
    assert r["ierp_gap"] is False


def test_cost_undisclosed():
    r = ierp.check_cost_disclosure("s", True, "undisclosed")
    assert r["ierp_gap"] is True and r["ierp_detail"] == "OPT_COST_UNDISCLOSED"


def test_cost_inconsistent():
    r = ierp.check_cost_disclosure("s", True, "inconsistent")
    assert r["ierp_gap"] is True


def test_no_optimization_cost_ok():
    r = ierp.check_cost_disclosure("s", False, "undisclosed")
    assert r["ierp_gap"] is False


def test_audit_clean_baseline():
    r = ierp.audit(BASE)
    assert r["code"] == ierp._A["clean"] and r["ierp_gaps"] == []
    assert len(r["ierp_dimensions"]) == 4


def test_audit_multi_gap():
    r = ierp.audit(dict(BASE, conditions_disclosed=False,
                        claimed_general_correctness=True,
                        metric_mode="collapsed_single_score",
                        cost_basis="inconsistent"))
    assert r["code"] == ierp._A["gap"] and len(r["ierp_gaps"]) == 3


def test_literal_string_rejected():
    for field in ("eval_passed", "conditions_disclosed", "claimed_general_correctness",
                  "baseline_kept", "deployment_checked", "optimization_performed"):
        r = ierp.audit(dict(BASE, **{field: "yes"}))
        assert r["code"] == ierp._A["invalid"], field
        assert r["ok"] is False


def test_integer_not_accepted_as_bool():
    r = ierp.audit(dict(BASE, eval_passed=1))
    assert r["code"] == ierp._A["invalid"]


def test_bad_enum_rejected():
    r = ierp.audit(dict(BASE, eval_env="whatever"))
    assert r["code"] == ierp._A["invalid"]
    r = ierp.audit(dict(BASE, cost_basis="maybe"))
    assert r["code"] == ierp._A["invalid"]


def test_non_dict_claim_rejected():
    assert ierp.audit("not a dict")["code"] == ierp._A["invalid"]


def test_boundary_fields_fixed():
    for claim in (BASE, dict(BASE, metric_mode="collapsed_single_score")):
        r = ierp.audit(claim)
        for k, v in ierp._boundary_fields().items():
            assert r[k] == v
        assert r["consumed"] is False and r["is_gate_verdict"] is False


def test_selfcheck():
    r = ierp.selfcheck()
    assert r["passed"] == r["total"] == 15
    assert r["flag"] == ierp._A["selfcheck_ok"]


def test_no_selfseal_l5_in_selfcheck():
    r = ierp.selfcheck()
    assert r["consumed"] is False and r["is_gate_verdict"] is False
    assert r["ambient_still_zero"] is True


def test_no_network_no_key_no_write(monkeypatch):
    import socket
    def deny(*a, **k):
        raise AssertionError("network call blocked")
    monkeypatch.setattr(socket, "socket", deny)
    r = ierp.audit(BASE)
    assert r["code"] == ierp._A["clean"]
