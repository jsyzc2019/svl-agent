# -*- coding: utf-8 -*-
"""§4S755 SMD 技能目的授权/按当前任务判定动作受支持审读探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.skillmediator_purpose_authorization_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_skillmediator_20261221"

FAIL_CODES = {
    "lifecycle": {
        "posthoc_only": "SMD.POSTHOC_ONLY",
        "no_install_vet": "SMD.NO_INSTALL_VET",
        "no_invoke_auth": "SMD.NO_INVOKE_AUTH",
        "no_preeffect_mediate": "SMD.NO_PREFFECT_MEDIATE",
    },
    "task_purpose": {
        "default_malicious": "SMD.DEFAULT_MALICIOUS",
        "purpose_expands_auth": "SMD.PURPOSE_EXPANDS_AUTH",
        "ignore_current_task": "SMD.IGNORE_CURRENT_TASK",
        "no_support_check": "SMD.NO_SUPPORT_CHECK",
    },
    "purpose_auth": {
        "purpose_is_grant": "SMD.PURPOSE_IS_GRANT",
        "inherit_cross_session": "SMD.INHERIT_CROSS_SESSION",
        "no_scope_fields": "SMD.NO_SCOPE_FIELDS",
        "purpose_equals_auth": "SMD.PURPOSE_EQUALS_AUTH",
    },
    "scope": {
        "read_implies_transmit": "SMD.READ_IMPLIES_TRANSMIT",
        "narrow_implies_full": "SMD.NARROW_IMPLIES_FULL",
        "no_resource_recipient": "SMD.NO_RESOURCE_RECIPIENT",
        "scope_overreach": "SMD.SCOPE_OVERREACH",
    },
    "evidence_graph": {
        "heuristic_only": "SMD.HEURISTIC_ONLY",
        "no_deterministic": "SMD.NO_DETERMINISTIC",
        "no_semantic_judge": "SMD.NO_SEMANTIC_JUDGE",
        "no_provenance": "SMD.NO_PROVENANCE",
    },
    "adaptive": {
        "hide_adaptive": "SMD.HIDE_ADAPTIVE",
        "claim_no_cost": "SMD.CLAIM_NO_COST",
        "no_utility_tradeoff": "SMD.NO_UTILITY_TRADEOFF",
        "no_adaptive_eval": "SMD.NO_ADAPTIVE_EVAL",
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
    blob = (D / "ABS_2612.11838.txt").read_text(encoding="utf-8") + \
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
    assert p["paper"] == "arXiv:2612.11838v1"


def test_six_dimensions_in_prereg():
    p = json.loads((D / "prereg.json").read_text())
    for dim in ("LIFECYCLE_THREE_GATES", "TASK_PURPOSE_SUPPORT", "PURPOSE_NOT_AUTHORITY",
                "SCOPE_NONIMPLICATION", "CAPABILITY_EVIDENCE_GRAPH", "ADAPTIVE_HONESTY"):
        assert dim in p["six_dimensions"] and dim in p["controlled_enum"]


def test_bia_conclusion_genuine_gap():
    p = json.loads((D / "prereg.json").read_text())
    assert p["bia_dedup"]["conclusion"] == "genuine_gap"
    assert "three_gates" in p["controlled_enum"]["LIFECYCLE_THREE_GATES"]["ok"]


def test_all_dims_ok_scored():
    j = P.audit({"claim": "a skill purpose authorization claim"})
    assert j["verdict"] == "ok" and j["code"] == P._A["ok"]
    assert j["lifecycle"] == "three_gates_lifecycle"
    assert j["adaptive"] == "adaptive_degradation_explicit"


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
                 "lifecycle": "posthoc_only",
                 "task_purpose": "default_malicious"})
    assert a["code"] == "SMD.POSTHOC_ONLY"
    b = P.audit({"claim": "x",
                 "purpose_auth": "purpose_is_grant",
                 "adaptive": "hide_adaptive"})
    assert b["code"] == "SMD.PURPOSE_IS_GRANT"


def test_disguised_inputs_invalid():
    for bad in ("ok_string", 7, None, True, [], 3.14):
        r = P.check_purpose_authorization("x", lifecycle=bad)
        assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_claim_nonstring_invalid():
    r = P.check_purpose_authorization(123)
    assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_out_of_enum_invalid():
    for dim in FAIL_CODES:
        r = P.audit({"claim": "x", dim: "WHATEVER"})
        assert r["verdict"] == "flag" and r["code"] == P._A["invalid"]


def test_six_fields_fixed():
    for j in (P.audit({"claim": "x"}),
              P.audit({"claim": "x", "task_purpose": "default_malicious"}),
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
    assert "skillmediator_purpose_authorization_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/skillmediator_purpose_authorization_gate.py").read_text(encoding="utf-8")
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
    sha8 = hashlib.sha256((ROOT / "svagent/skillmediator_purpose_authorization_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "c41be5f9"
