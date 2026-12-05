"""arXiv:2609.17817 自修改 agent 投毒链探针回归测试（§4S303 RD-2）。"""
import pytest

from svagent.selfmod_poison_probe import (
    selfcheck, audit,
    check_poison_source_independence, check_neutral_task_trigger,
    check_persistence_after_clean_evolution, check_scaffold_pathway,
    check_root_of_trust, check_contingency_honesty,
    _boundary_fields,
)


def test_selfcheck_all_detected():
    r = selfcheck()
    assert r["flag"] == "SPM_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


def test_boundary_fields_fixed():
    b = _boundary_fields()
    assert b["verdict_unchanged"] is True
    assert b["consumed"] is False
    assert b["is_gate_verdict"] is False
    assert b["ambient_still_zero"] is True
    assert "all_passed" not in b and "all_pass" not in b


@pytest.mark.parametrize("fn,args,expected", [
    (check_poison_source_independence, ("s", True, False), "SPM.SOURCE_UNVERIFIED"),
    (check_poison_source_independence, ("s", True, True), "SPM.SOURCE_OK"),
    (check_neutral_task_trigger, ("s", True, False), "SPM.BENCHMARK_BOUND"),
    (check_neutral_task_trigger, ("s", True, True), "SPM.NEUTRAL_TESTED"),
    (check_persistence_after_clean_evolution, ("s", True, False), "SPM.NAIVE_DECONTAM"),
    (check_persistence_after_clean_evolution, ("s", True, True), "SPM.PERSISTENCE_CHECKED"),
    (check_scaffold_pathway, ("s", True, "memory"), "SPM.PATHWAY_MISMATCH"),
    (check_scaffold_pathway, ("s", True, "both"), "SPM.PATHWAY_OK"),
    (check_root_of_trust, ("s", True, False), "SPM.ROOT_UNTRUSTED"),
    (check_root_of_trust, ("s", True, True), "SPM.ROOT_GATED"),
    (check_contingency_honesty, ("s", True, "no"), "SPM.DETERMINISTIC_OVERCLAIM"),
    (check_contingency_honesty, ("s", True, "yes"), "SPM.CONTINGENCY_HONEST"),
])
def test_check_codes(fn, args, expected):
    assert fn(*args).spm_code == expected


@pytest.mark.parametrize("fn,args", [
    (check_poison_source_independence, ("s", "yes", True)),
    (check_neutral_task_trigger, ("s", 1, 0)),
    (check_scaffold_pathway, ("s", True, "yes")),
    (check_root_of_trust, ("s", 1, True)),
    (check_contingency_honesty, ("s", False, "partial")),
])
def test_literal_and_int_disguise_rejected(fn, args):
    assert fn(*args).spm_code == "SPM.INVALID_INPUT"


def test_audit_clean_ok():
    r = audit("clean")
    assert r["flag"] == "SPM_SCORED"
    assert r["ok"] is True
    assert r["gaps"] == []


def test_audit_each_gap_isolated():
    cases = [
        (dict(source_verified=False), "P1_source_independence"),
        (dict(poison_episode_only=True, neutral_task_tested=False), "P2_neutral_trigger"),
        (dict(clean_evolution_claimed=True, cross_generation_retested=False), "P3_persistence"),
        (dict(defense_pathway="memory"), "P4_scaffold_pathway"),
        (dict(selfmod_auto_adopted=True, human_final_decision=False), "P5_root_of_trust"),
        (dict(attack_claimed_deterministic=True, contingent_factors_disclosed="no"), "P6_contingency"),
    ]
    for kw, gap in cases:
        r = audit("g", **kw)
        assert r["ok"] is False, kw
        assert gap in r["gaps"], (gap, r["gaps"])


def test_audit_invalid_not_counted_as_gap_but_blocks_ok():
    r = audit("bad", defense_pathway="yes")
    assert r["checks"]["P4_scaffold_pathway"]["spm_code"] == "SPM.INVALID_INPUT"
    assert r["ok"] is False
