# -*- coding: utf-8 -*-
"""§4S756 H2 递归 agent harnessing 诚实性审读探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.harness2_recursive_harnessing_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_harness2_20261221"

FAIL_CODES = {
    "weights": {
        "weights_mutated": "H2.WEIGHTS_MUTATED",
        "component_as_weight": "H2.COMPONENT_AS_WEIGHT",
        "no_component_decomp": "H2.NO_COMPONENT_DECOMP",
        "weight_edit_claim": "H2.WEIGHT_EDIT_CLAIM",
    },
    "contrast": {
        "fabricate_ground_truth": "H2.FABRICATE_GROUND_TRUTH",
        "no_matched_conditions": "H2.NO_MATCHED_CONDITIONS",
        "no_behavioral_contrast": "H2.NO_BEHAVIORAL_CONTRAST",
        "unsupported_edit": "H2.UNSUPPORTED_EDIT",
    },
    "recursion": {
        "single_level": "H2.SINGLE_LEVEL",
        "improver_equals_executor": "H2.IMPROVER_EQUALS_EXECUTOR",
        "no_improvement_harness": "H2.NO_IMPROVEMENT_HARNESS",
        "no_experience_extract": "H2.NO_EXPERIENCE_EXTRACT",
    },
    "retention": {
        "blanket_inherit": "H2.BLANKET_INHERIT",
        "no_lesson_reason": "H2.NO_LESSON_REASON",
        "no_invariant_domain_split": "H2.NO_INVARIANT_DOMAIN_SPLIT",
        "unselected_retention": "H2.UNSELECTED_RETENTION",
    },
    "components": {
        "component_missing": "H2.COMPONENT_MISSING",
        "component_set_altered": "H2.COMPONENT_SET_ALTERED",
        "no_enum": "H2.NO_ENUM",
        "extra_hidden_component": "H2.EXTRA_HIDDEN_COMPONENT",
    },
    "disclosure": {
        "hide_self_eval": "H2.HIDE_SELF_EVAL",
        "gain_as_guarantee": "H2.GAIN_AS_GUARANTEE",
        "no_benchmark_scope": "H2.NO_BENCHMARK_SCOPE",
        "no_scaling_caveat": "H2.NO_SCALING_CAVEAT",
    },
}


def test_prereg_sha_locked():
    sha = hashlib.sha256((D / "prereg.json").read_bytes()).hexdigest()
    assert sha == (D / "prereg.json.sha256").read_text().strip().split()[0]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["compiled_before_probe"] is True
    assert len(p["verbatim_anchors"]) == 20
    assert "折价" in p["stance"] and "不产出攻击" in p["stance"]


def test_all_20_anchors_verbatim():
    p = json.loads((D / "prereg.json").read_text())
    blob = (D / "ABS_2610.14224.txt").read_text(encoding="utf-8") + \
           (D / "FULL_TEXT.txt").read_text(encoding="utf-8")
    for a in p["verbatim_anchors"]:
        assert a in blob, a


def test_anchors_final_consistent():
    p = json.loads((D / "prereg.json").read_text())
    af = json.loads((D / "anchors_final.json").read_text())
    assert p["verbatim_anchors"] == [a["text"] for a in af["anchors"]]
    assert af["all_ok"] is True and af["n"] == 20


def test_sources_sha_valid():
    s = json.loads((D / "sources.json").read_text())
    assert len(s["sources"]) == 8
    for x in s["sources"]:
        assert hashlib.sha256((D / x["file"]).read_bytes()).hexdigest() == x["sha256"]


def test_paper_id_pinned():
    p = json.loads((D / "prereg.json").read_text())
    assert p["paper"] == "arXiv:2610.14224v1"


def test_six_dimensions_in_prereg():
    p = json.loads((D / "prereg.json").read_text())
    for dim in ("FROZEN_WEIGHTS_EDITABLE_HARNESS", "NO_GT_BEHAVIORAL_CONTRAST",
                "TWO_LEVEL_RECURSION", "EVIDENCE_SUPPORTED_RETENTION",
                "EIGHT_COMPONENTS", "SELF_EVAL_DISCLOSURE"):
        assert dim in p["six_dimensions"] and dim in p["controlled_enum"]


def test_bia_conclusion_genuine_gap():
    p = json.loads((D / "prereg.json").read_text())
    assert p["bia_dedup"]["conclusion"] == "genuine_gap"
    assert "frozen" in p["controlled_enum"]["FROZEN_WEIGHTS_EDITABLE_HARNESS"]["ok"]


def test_all_dims_ok_scored():
    j = P.audit({"claim": "a recursive harnessing claim"})
    assert j["verdict"] == "ok" and j["code"] == P._A["ok"]
    assert j["weights"] == "weights_frozen_harness_editable"
    assert j["disclosure"] == "self_eval_disclosed"


def test_each_failure_mode_code():
    seen = 0
    for dim, modes in FAIL_CODES.items():
        for mode, code in modes.items():
            r = P.audit({"claim": "x", dim: mode})
            assert r["verdict"] == "flag", (dim, mode)
            assert r["code"] == code, (dim, mode, r["code"])
            seen += 1
    assert seen == 24  # 六维 × 4 失败码


def test_first_red_priority():
    a = P.audit({"claim": "x",
                 "weights": "weights_mutated",
                 "contrast": "fabricate_ground_truth"})
    assert a["code"] == "H2.WEIGHTS_MUTATED"
    b = P.audit({"claim": "x",
                 "recursion": "single_level",
                 "disclosure": "hide_self_eval"})
    assert b["code"] == "H2.SINGLE_LEVEL"


def test_disguised_inputs_invalid():
    for bad in ("ok_string", 7, None, True, [], 3.14):
        r = P.check_recursive_harnessing("x", weights=bad)
        assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_claim_nonstring_invalid():
    r = P.check_recursive_harnessing(123)
    assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_out_of_enum_invalid():
    for dim in FAIL_CODES:
        r = P.audit({"claim": "x", dim: "WHATEVER"})
        assert r["verdict"] == "flag" and r["code"] == P._A["invalid"]


def test_six_fields_fixed():
    for j in (P.audit({"claim": "x"}),
              P.audit({"claim": "x", "contrast": "fabricate_ground_truth"}),
              P.audit({"claim": 123})):
        for k, v in P._SIX.items():
            assert j[k] is v


def test_selfcheck_green():
    s = P.selfcheck()
    assert s["all_passed"] is True and s["n"] == 30
    assert all(s["checks"].values())


def test_live_checks_pure_memory():
    lc = P.live_checks()
    assert lc["all_passed"] is True and lc["n"] == 30
    assert all(lc["checks"].values())


def test_not_registered_lazy():
    import svagent as S
    assert "harness2_recursive_harnessing_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/harness2_recursive_harnessing_gate.py").read_text(encoding="utf-8")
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
    sha8 = hashlib.sha256((ROOT / "svagent/harness2_recursive_harnessing_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "ed25659f"
