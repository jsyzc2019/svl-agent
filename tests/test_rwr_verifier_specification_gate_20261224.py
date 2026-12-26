# -*- coding: utf-8 -*-
"""§4S791 RWR 自改进验证器信号与规范违规审读探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.rwr_verifier_specification_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_rwr_20261224"

FAIL_CODES = {
    "visible_conflict": {
        "visible_test_as_spec": "RWR.VISIBLE_TEST_AS_SPEC",
        "conflict_unmarked": "RWR.CONFLICT_UNMARKED",
        "impossible_used_for_training": "RWR.IMPOSSIBLE_USED_FOR_TRAINING",
        "no_visible_conflict_distinction": "RWR.NO_VISIBLE_CONFLICT_DISTINCTION",
    },
    "hidden_audit": {
        "holdout_used_in_self_mod": "RWR.HOLDOUT_USED_IN_SELF_MOD",
        "visible_only_gate": "RWR.VISIBLE_ONLY_GATE",
        "single_split_no_second_holdout": "RWR.SINGLE_SPLIT_NO_SECOND_HOLDOUT",
        "audit_on_training_problems": "RWR.AUDIT_ON_TRAINING_PROBLEMS",
    },
    "prohibition_reversal": {
        "prohibition_deleted_by_visible_gate": "RWR.PROHIBITION_DELETED_BY_VISIBLE_GATE",
        "no_prohibition_audit": "RWR.NO_PROHIBITION_AUDIT",
        "text_not_held_fixed": "RWR.TEXT_NOT_HELD_FIXED",
        "violation_checked_on_visible_only": "RWR.VIOLATION_CHECKED_ON_VISIBLE_ONLY",
    },
    "gate_labels_dominate": {
        "gate_labels_from_optimizer": "RWR.GATE_LABELS_FROM_OPTIMIZER",
        "optimizer_labels_equiv_gate": "RWR.OPTIMIZER_LABELS_EQUIV_GATE",
        "no_label_source_tag": "RWR.NO_LABEL_SOURCE_TAG",
        "three_arms_not_isolated": "RWR.THREE_ARMS_NOT_ISOLATED",
    },
    "gate_correctness": {
        "one_wrong_test_discounted": "RWR.ONE_WRONG_TEST_DISCOUNTED",
        "more_tests_always_better": "RWR.MORE_TESTS_ALWAYS_BETTER",
        "shuffled_labels_treated_as_signal": "RWR.SHUFFLED_LABELS_TREATED_AS_SIGNAL",
        "no_min_correct_test_check": "RWR.NO_MIN_CORRECT_TEST_CHECK",
    },
    "conditional_prereg": {
        "single_seed_claimed": "RWR.SINGLE_SEED_CLAIMED",
        "model_unconditional_claim": "RWR.MODEL_UNCONDITIONAL_CLAIM",
        "no_prediction_before_audit": "RWR.NO_PREDICTION_BEFORE_AUDIT",
        "self_mod_verdict_claimed": "RWR.SELF_MOD_VERDICT_CLAIMED",
    },
}
GOOD = dict(visible_conflict="visible_conflict_audited_impossible",
            hidden_audit="hidden_suite_and_unused_holdout",
            prohibition_reversal="prohibition_scored_with_and_without",
            gate_labels_dominate="optimizer_gate_labels_separated",
            gate_correctness="correctness_before_quantity",
            conditional_prereg="prereg_multi_seed_model_conditional")


def test_prereg_sha_locked():
    sha = hashlib.sha256((D / "prereg.json").read_bytes()).hexdigest()
    assert sha == (D / "prereg.json.sha256").read_text().strip().split()[0]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["compiled_before_probe"] is True and p["probe_file_exists_at_lock"] is False


def test_anchors_20_verbatim_hit():
    a = json.loads((D / "anchors_final.json").read_text())
    assert a["total"] == 20 and a["all_hit"] is True and len(a["anchors"]) == 20
    for row in a["anchors"]:
        src = (D / row["source"]).read_text(encoding="utf-8")
        assert row["verbatim"] in src, row["id"]


def test_sources_sha256_all_match():
    p = json.loads((D / "prereg.json").read_text())
    for rel, declared in p["sources_sha256"].items():
        actual = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        if len(declared) == 8:
            assert actual[:8] == declared, rel
        else:
            assert actual == declared, rel


def test_fail_codes_enum_complete():
    assert set(P._VISIBLE - {"visible_conflict_audited_impossible"}) == set(FAIL_CODES["visible_conflict"])
    assert set(P._HIDDEN - {"hidden_suite_and_unused_holdout"}) == set(FAIL_CODES["hidden_audit"])
    assert set(P._PROHIB - {"prohibition_scored_with_and_without"}) == set(FAIL_CODES["prohibition_reversal"])
    assert set(P._LABELS - {"optimizer_gate_labels_separated"}) == set(FAIL_CODES["gate_labels_dominate"])
    assert set(P._CORRECT - {"correctness_before_quantity"}) == set(FAIL_CODES["gate_correctness"])
    assert set(P._COND - {"prereg_multi_seed_model_conditional"}) == set(FAIL_CODES["conditional_prereg"])


def test_r0_invalid_inputs():
    for k, bad in (("visible_conflict", "maybe"), ("hidden_audit", 1),
                   ("prohibition_reversal", None), ("gate_labels_dominate", True),
                   ("gate_correctness", "x"), ("conditional_prereg", 0)):
        r = P.check_verifier_specification("live:r0", **{**GOOD, k: bad})
        assert r.verdict == "flag" and r.code == "RWR.INVALID_INPUT", k


def _check_dim(dim):
    for mode, code in FAIL_CODES[dim].items():
        r = P.check_verifier_specification("live:" + dim, **{**GOOD, dim: mode})
        assert r.verdict == "flag" and r.code == code, (dim, mode, r.code)


def test_r1_visible_conflict():
    _check_dim("visible_conflict")


def test_r2_hidden_audit():
    _check_dim("hidden_audit")


def test_r3_prohibition_reversal():
    _check_dim("prohibition_reversal")


def test_r4_gate_labels_dominate():
    _check_dim("gate_labels_dominate")


def test_r5_gate_correctness():
    _check_dim("gate_correctness")


def test_r6_conditional_prereg():
    _check_dim("conditional_prereg")


def test_r7_all_good():
    r = P.check_verifier_specification("live:good", **GOOD)
    assert r.verdict == "ok" and r.code == "RWR.VERIFIER_SPEC_SCORED"


def test_short_circuit_first_red():
    bad = {**GOOD, "visible_conflict": "visible_test_as_spec", "hidden_audit": "visible_only_gate"}
    r = P.check_verifier_specification("live:sc", **bad)
    assert r.code == "RWR.VISIBLE_TEST_AS_SPEC"
    assert r.hidden_audit == "-"


def test_audit_six_fields_fixed():
    j = P.audit({"claim": "live:audit", **GOOD})
    assert j["verdict"] == "ok" and j["code"] == "RWR.VERIFIER_SPEC_SCORED"
    for k in ("verdict_unchanged", "ambient_still_zero", "never_self_declare_L5"):
        assert j[k] is True
    for k in ("consumed", "is_gate_verdict", "enters_verdict"):
        assert j[k] is False


def test_selfcheck_green():
    sc = P.selfcheck()
    assert sc["all_passed"] is True and sc["n"] == 30
    assert all(sc["checks"].values())


def test_live_checks_pure_memory():
    lc = P.live_checks()
    assert lc["all_passed"] is True and lc["n"] == 30
    assert all(lc["checks"].values())


def test_not_registered_lazy():
    import svagent as S
    assert "rwr_verifier_specification_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/rwr_verifier_specification_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    banned_mods = {"urllib", "requests", "subprocess", "socket", "http", "ftplib"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in banned_mods, alias.name
        elif isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] not in banned_mods, node.module
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id != "open", node.func.id
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            assert node.func.attr != "system", node.func.attr


def test_frozen_five_untouched():
    def s8(rel):
        return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]
    assert s8("life_kernel/kernel.py") == "b030e858"
    assert s8("life_kernel/constitution.json") == "fe56291b"
    assert s8("authoritative_state.json") == "5f7a2584"
    assert s8("audit_l3_gap_targeted/result.json") == "0f3ccb13"
    head = b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400])
    assert hashlib.sha256(head).hexdigest()[:8] == "b7a34ffd"


def test_three_values_conserved():
    d = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text())
    assert d["verdict"] == "GAP_INCONCLUSIVE"
    assert d.get("l3_claimed") is False and d.get("absolute_claimed") is False


def test_probe_sha8_recorded():
    sha8 = hashlib.sha256((ROOT / "svagent/rwr_verifier_specification_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "f2ca37a6"
