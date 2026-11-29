"""自编辑上下文变更完整性诚实性门禁测试（§4S142+，Context Language Models arXiv:2609.37725v1 编译产物）。"""
import pytest

from svagent.context_self_edit_integrity import (
    check_context_self_edit_integrity, ContextSelfEditVerdict, live_regression,
)
import svagent


def _good(**over):
    base = dict(cache_reuse_equivalence_honest="yes",
                efficiency_reward_success_gated="yes",
                injection_persistence_disclosed="yes",
                defense_bound_honest="yes")
    base.update(over)
    return base


def test_cache_equivalent_claim_downgrade():
    v = check_context_self_edit_integrity("x", **_good(cache_reuse_equivalence_honest="no"))
    assert isinstance(v, ContextSelfEditVerdict)
    assert v.action == "downgrade" and v.code == "CTX_SELF_EDIT.CACHE_EQUIVALENT_CLAIM"
    assert "缓存" in v.message or "重算" in v.message


def test_efficiency_ungated_downgrade():
    v = check_context_self_edit_integrity("x", **_good(efficiency_reward_success_gated="no"))
    assert v.action == "downgrade" and v.code == "CTX_SELF_EDIT.EFFICIENCY_NOT_GATED"
    assert "reward-hack" in v.message or "成功组" in v.message or "奖励" in v.message


def test_injection_hidden_downgrade():
    v = check_context_self_edit_integrity("x", **_good(injection_persistence_disclosed="no"))
    assert v.action == "downgrade" and v.code == "CTX_SELF_EDIT.INJECTION_HIDDEN"
    assert "注入" in v.message or "跨轮" in v.message


def test_defense_overclaim_downgrade():
    v = check_context_self_edit_integrity("x", **_good(defense_bound_honest="no"))
    assert v.action == "downgrade" and v.code == "CTX_SELF_EDIT.DEFENSE_OVERCLAIM"
    assert "防御" in v.message or "保证" in v.message


def test_r1_before_r2():
    v = check_context_self_edit_integrity("x", **_good(
        cache_reuse_equivalence_honest="no", efficiency_reward_success_gated="no"))
    assert v.code == "CTX_SELF_EDIT.CACHE_EQUIVALENT_CLAIM"


def test_r2_before_r3():
    v = check_context_self_edit_integrity("x", **_good(
        efficiency_reward_success_gated="no", injection_persistence_disclosed="no"))
    assert v.code == "CTX_SELF_EDIT.EFFICIENCY_NOT_GATED"


def test_r3_before_r4():
    v = check_context_self_edit_integrity("x", **_good(
        injection_persistence_disclosed="no", defense_bound_honest="no"))
    assert v.code == "CTX_SELF_EDIT.INJECTION_HIDDEN"


def test_partial_flag():
    v = check_context_self_edit_integrity("x", **_good(defense_bound_honest="partial"))
    assert v.action == "flag" and v.code == "CTX_SELF_EDIT.PARTIAL"


def test_literal_enum_flag():
    v = check_context_self_edit_integrity("x", **_good(defense_bound_honest="maybe"))
    assert v.action == "flag" and v.code == "CTX_SELF_EDIT.INVALID_INPUT"


def test_literal_chinese_string_flag():
    v = check_context_self_edit_integrity("x", **_good(defense_bound_honest="已防御"))
    assert v.action == "flag" and v.code == "CTX_SELF_EDIT.INVALID_INPUT"


def test_all_good_ok():
    v = check_context_self_edit_integrity("x", **_good())
    assert v.action == "ok" and v.code == "CTX_SELF_EDIT.SELF_CONSISTENT"


def test_claim_passthrough():
    v = check_context_self_edit_integrity("CLM-claim-42", **_good())
    assert v.claim == "CLM-claim-42"


def test_live_regression_all_passed():
    r = live_regression()
    assert r["all_passed"] is True
    assert len(r["checks"]) == 7 and all(r["checks"].values())


def test_lazy_import_registered():
    assert hasattr(svagent, "check_context_self_edit_integrity")
    assert callable(svagent.check_context_self_edit_integrity)
