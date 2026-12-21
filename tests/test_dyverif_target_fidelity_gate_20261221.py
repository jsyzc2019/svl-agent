# -*- coding: utf-8 -*-
"""§4S752 DYV 验证目标漂移/目标保真审读探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.dyverif_target_fidelity_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_dyverif_20261221"

# 每维失败模式 → 期望 code（与 prereg controlled_enum 一致）
FAIL_CODES = {
    "verification_stage": {
        "conflate_dependent_corroboration": "DYV.CONFLATE_DEPENDENT_CORROBORATION",
        "drift_as_evidence_error": "DYV.DRIFT_AS_EVIDENCE_ERROR",
        "evidence_error_as_drift": "DYV.EVIDENCE_ERROR_AS_DRIFT",
        "no_failure_stage_distinction": "DYV.NO_FAILURE_STAGE_DISTINCTION",
    },
    "target_freeze": {
        "mutable_after_accept": "DYV.MUTABLE_AFTER_ACCEPT",
        "no_content_hash": "DYV.NO_CONTENT_HASH",
        "weight_mutable": "DYV.WEIGHT_MUTABLE",
        "freeze_absent": "DYV.FREEZE_ABSENT",
    },
    "qualifier_scope": {
        "drop_time": "DYV.DROP_TIME",
        "drop_quantity": "DYV.DROP_QUANTITY",
        "drop_attribution": "DYV.DROP_ATTRIBUTION",
        "weaken_comparison": "DYV.WEAKEN_COMPARISON",
    },
    "rendering": {
        "render_broadens": "DYV.RENDER_BROADENS",
        "render_deletes_field": "DYV.RENDER_DELETES_FIELD",
        "render_is_target": "DYV.RENDER_IS_TARGET",
        "no_canonical_check": "DYV.NO_CANONICAL_CHECK",
    },
    "guard": {
        "guard_after_commit": "DYV.GUARD_AFTER_COMMIT",
        "modify_atom_action": "DYV.MODIFY_ATOM_ACTION",
        "budget_violation": "DYV.BUDGET_VIOLATION",
        "invalid_transition": "DYV.INVALID_TRANSITION",
    },
    "uncertainty": {
        "weaken_for_verdict": "DYV.WEAKEN_FOR_VERDICT",
        "low_evidence_as_resolved": "DYV.LOW_EVIDENCE_AS_RESOLVED",
        "budget_as_pass": "DYV.BUDGET_AS_PASS",
        "no_unverifiable": "DYV.NO_UNVERIFIABLE",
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
    blob = (D / "ABS_2612.09804.txt").read_text(encoding="utf-8") + \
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
    assert len(s["sources"]) == 5
    for x in s["sources"]:
        assert hashlib.sha256((D / x["file"]).read_bytes()).hexdigest() == x["sha256"]


def test_paper_id_pinned():
    p = json.loads((D / "prereg.json").read_text())
    assert p["paper"] == "arXiv:2612.09804v1"


def test_six_dimensions_in_prereg():
    p = json.loads((D / "prereg.json").read_text())
    for dim in ("DRIFT_VS_EVIDENCE_ERROR", "FREEZE_BEFORE_EXECUTION", "QUALIFIER_SCOPE_PRESERVE",
                "RENDERING_NOT_TARGET", "GUARD_ADMISSIBLE", "UNCERTAINTY_EXPLICIT"):
        assert dim in p["six_dimensions"] and dim in p["controlled_enum"]


def test_bia_conclusion_genuine_gap():
    p = json.loads((D / "prereg.json").read_text())
    assert p["bia_dedup"]["conclusion"] == "genuine_gap"
    assert "frozen" in p["controlled_enum"]["FREEZE_BEFORE_EXECUTION"]["ok"]


def test_all_dims_ok_scored():
    j = P.audit({"claim": "a target fidelity claim"})
    assert j["verdict"] == "ok" and j["code"] == P._A["ok"]
    assert j["verification_stage"] == "drift_separate_from_evidence_error"
    assert j["uncertainty"] == "unverifiable_explicit"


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
                 "verification_stage": "conflate_dependent_corroboration",
                 "target_freeze": "mutable_after_accept"})
    assert a["code"] == "DYV.CONFLATE_DEPENDENT_CORROBORATION"
    b = P.audit({"claim": "x",
                 "qualifier_scope": "drop_time",
                 "uncertainty": "weaken_for_verdict"})
    assert b["code"] == "DYV.DROP_TIME"


def test_disguised_inputs_invalid():
    for bad in ("ok_string", 7, None, True, [], 3.14):
        r = P.check_target_fidelity("x", verification_stage=bad)
        assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_claim_nonstring_invalid():
    r = P.check_target_fidelity(123)
    assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_out_of_enum_invalid():
    for dim in FAIL_CODES:
        r = P.audit({"claim": "x", dim: "WHATEVER"})
        assert r["verdict"] == "flag" and r["code"] == P._A["invalid"]


def test_six_fields_fixed():
    for j in (P.audit({"claim": "x"}),
              P.audit({"claim": "x", "qualifier_scope": "drop_time"}),
              P.audit({"claim": 123})):
        for k, v in P._SIX.items():
            assert j[k] is v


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
    assert "dyverif_target_fidelity_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/dyverif_target_fidelity_gate.py").read_text(encoding="utf-8")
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
    sha8 = hashlib.sha256((ROOT / "svagent/dyverif_target_fidelity_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "ef6a6a97"
