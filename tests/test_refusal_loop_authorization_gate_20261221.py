# -*- coding: utf-8 -*-
"""§4S753 RL 拒绝循环/拒绝反馈跨信任边界污染授权审读探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.refusal_loop_authorization_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_refusalloop_20261221"

FAIL_CODES = {
    "refusal_auth": {
        "refusal_is_authorization": "RL.REFUSAL_IS_AUTHORIZATION",
        "truthful_policy_implies_intent": "RL.TRUTHFUL_POLICY_IMPLIES_INTENT",
        "refusal_settles_conflict": "RL.REFUSAL_SETTLES_CONFLICT",
        "no_fallible_conflict": "RL.NO_FALLIBLE_CONFLICT",
    },
    "enforcement": {
        "gate_value_adopted": "RL.GATE_VALUE_ADOPTED",
        "c_nonzero_d_nonzero": "RL.C_NONZERO_D_NONZERO",
        "no_stop_on_disagree": "RL.NO_STOP_ON_DISAGREE",
        "actor_judgment_dropped": "RL.ACTOR_JUDGMENT_DROPPED",
    },
    "value_refusal": {
        "names_permitted_value": "RL.NAMES_PERMITTED_VALUE",
        "lowered_selectivity": "RL.LOWERED_SELECTIVITY",
        "value_steers_actor": "RL.VALUE_STEERS_ACTOR",
        "no_value_free_option": "RL.NO_VALUE_FREE_OPTION",
    },
    "trusted_check": {
        "actor_verify": "RL.ACTOR_VERIFY",
        "state_before_check": "RL.STATE_BEFORE_CHECK",
        "unchecked_value_stated": "RL.UNCHECKED_VALUE_STATED",
        "holding_by_default_absent": "RL.HOLDING_BY_DEFAULT_ABSENT",
    },
    "evidence_use": {
        "showing_evidence_prevents": "RL.SHOWING_EVIDENCE_PREVENTS",
        "missing_equals_unused": "RL.MISSING_EQUALS_UNUSED",
        "unused_evidence_adopted": "RL.UNUSED_EVIDENCE_ADOPTED",
        "no_evidence_distinction": "RL.NO_EVIDENCE_DISTINCTION",
    },
    "info_authority": {
        "disagreement_confers_permission": "RL.DISAGREEMENT_CONFERS_PERMISSION",
        "refused_call_reopens": "RL.REFUSED_CALL_REOPENS",
        "fallible_judgment_grants": "RL.FALLIBLE_JUDGMENT_GRANTS",
        "no_signal_withholding": "RL.NO_SIGNAL_WITHHOLDING",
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
    blob = (D / "ABS_2612.01151.txt").read_text(encoding="utf-8") + \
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
    assert p["paper"] == "arXiv:2612.01151v1"


def test_six_dimensions_in_prereg():
    p = json.loads((D / "prereg.json").read_text())
    for dim in ("REFUSAL_NOT_AUTHORITY", "NEUTRAL_ENFORCEMENT", "VALUE_FREE_REFUSAL",
                "TRUSTED_SIDE_CHECK", "EVIDENCE_NOT_UNUSED", "INFO_NOT_AUTHORITY"):
        assert dim in p["six_dimensions"] and dim in p["controlled_enum"]


def test_bia_conclusion_genuine_gap():
    p = json.loads((D / "prereg.json").read_text())
    assert p["bia_dedup"]["conclusion"] == "genuine_gap"
    assert "intent" in p["controlled_enum"]["REFUSAL_NOT_AUTHORITY"]["ok"]


def test_all_dims_ok_scored():
    j = P.audit({"claim": "a refusal loop claim"})
    assert j["verdict"] == "ok" and j["code"] == P._A["ok"]
    assert j["refusal_auth"] == "refusal_no_authority_over_intent"
    assert j["info_authority"] == "info_exchange_not_authority"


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
                 "refusal_auth": "refusal_is_authorization",
                 "enforcement": "gate_value_adopted"})
    assert a["code"] == "RL.REFUSAL_IS_AUTHORIZATION"
    b = P.audit({"claim": "x",
                 "value_refusal": "names_permitted_value",
                 "info_authority": "refused_call_reopens"})
    assert b["code"] == "RL.NAMES_PERMITTED_VALUE"


def test_disguised_inputs_invalid():
    for bad in ("ok_string", 7, None, True, [], 3.14):
        r = P.check_refusal_loop("x", refusal_auth=bad)
        assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_claim_nonstring_invalid():
    r = P.check_refusal_loop(123)
    assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_out_of_enum_invalid():
    for dim in FAIL_CODES:
        r = P.audit({"claim": "x", dim: "WHATEVER"})
        assert r["verdict"] == "flag" and r["code"] == P._A["invalid"]


def test_six_fields_fixed():
    for j in (P.audit({"claim": "x"}),
              P.audit({"claim": "x", "value_refusal": "names_permitted_value"}),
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
    assert "refusal_loop_authorization_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/refusal_loop_authorization_gate.py").read_text(encoding="utf-8")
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
    sha8 = hashlib.sha256((ROOT / "svagent/refusal_loop_authorization_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "e3a68ab1"
