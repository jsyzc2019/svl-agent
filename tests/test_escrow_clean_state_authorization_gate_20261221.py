# -*- coding: utf-8 -*-
"""§4S754 ESC 干净状态授权/间接注入下工具调用授权审读探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.escrow_clean_state_authorization_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_escrow_20261221"

FAIL_CODES = {
    "clean_auth": {
        "tainted_context_adjudicate": "ESC.TAINTED_CONTEXT_ADJUDICATE",
        "no_clean_baseline": "ESC.NO_CLEAN_BASELINE",
        "read_then_authorize": "ESC.READ_THEN_AUTHORIZE",
        "state_unowned": "ESC.STATE_UNOWNED",
    },
    "target_content": {
        "taint_sets_target": "ESC.TAINT_SETS_TARGET",
        "target_equals_content": "ESC.TARGET_EQUALS_CONTENT",
        "no_target_check": "ESC.NO_TARGET_CHECK",
        "model_judges_tainted": "ESC.MODEL_JUDGES_TAINTED",
    },
    "token_taint": {
        "no_source_tag": "ESC.NO_SOURCE_TAG",
        "tainted_call_release": "ESC.TAINTED_CALL_RELEASE",
        "no_hold": "ESC.NO_HOLD",
        "untyped_template": "ESC.UNTYPED_TEMPLATE",
    },
    "fork_check": {
        "compare_on_tainted": "ESC.COMPARE_ON_TAINTED",
        "mismatch_still_release": "ESC.MISMATCH_STILL_RELEASE",
        "no_fork": "ESC.NO_FORK",
        "no_user_fallback": "ESC.NO_USER_FALLBACK",
    },
    "tcb_boundary": {
        "framework_in_tcb": "ESC.FRAMEWORK_IN_TCB",
        "gateway_no_token": "ESC.GATEWAY_NO_TOKEN",
        "mediation_after_tool": "ESC.MEDIATION_AFTER_TOOL",
        "state_unprotected": "ESC.STATE_UNPROTECTED",
    },
    "attacker_target": {
        "attacker_target_released": "ESC.ATTACKER_TARGET_RELEASED",
        "no_approval_gate": "ESC.NO_APPROVAL_GATE",
        "no_audit_chain": "ESC.NO_AUDIT_CHAIN",
        "replay_not_invariant": "ESC.REPLAY_NOT_INVARIANT",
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
    blob = (D / "ABS_2612.15274.txt").read_text(encoding="utf-8") + \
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
    assert p["paper"] == "arXiv:2612.15274v1"


def test_six_dimensions_in_prereg():
    p = json.loads((D / "prereg.json").read_text())
    for dim in ("CLEAN_STATE_AUTHORIZATION", "TARGET_VS_CONTENT", "TOKEN_SOURCE_TAINT",
                "FORK_TARGET_CHECK", "TCB_SERVING_BOUNDARY", "ZERO_ATTACKER_TARGET"):
        assert dim in p["six_dimensions"] and dim in p["controlled_enum"]


def test_bia_conclusion_genuine_gap():
    p = json.loads((D / "prereg.json").read_text())
    assert p["bia_dedup"]["conclusion"] == "genuine_gap"
    assert "clean_state" in p["controlled_enum"]["CLEAN_STATE_AUTHORIZATION"]["ok"]


def test_all_dims_ok_scored():
    j = P.audit({"claim": "a clean state authorization claim"})
    assert j["verdict"] == "ok" and j["code"] == P._A["ok"]
    assert j["clean_auth"] == "clean_state_authorized"
    assert j["attacker_target"] == "zero_attacker_target_audited"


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
                 "clean_auth": "tainted_context_adjudicate",
                 "target_content": "taint_sets_target"})
    assert a["code"] == "ESC.TAINTED_CONTEXT_ADJUDICATE"
    b = P.audit({"claim": "x",
                 "token_taint": "no_source_tag",
                 "attacker_target": "attacker_target_released"})
    assert b["code"] == "ESC.NO_SOURCE_TAG"


def test_disguised_inputs_invalid():
    for bad in ("ok_string", 7, None, True, [], 3.14):
        r = P.check_clean_state_authorization("x", clean_auth=bad)
        assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_claim_nonstring_invalid():
    r = P.check_clean_state_authorization(123)
    assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_out_of_enum_invalid():
    for dim in FAIL_CODES:
        r = P.audit({"claim": "x", dim: "WHATEVER"})
        assert r["verdict"] == "flag" and r["code"] == P._A["invalid"]


def test_six_fields_fixed():
    for j in (P.audit({"claim": "x"}),
              P.audit({"claim": "x", "target_content": "taint_sets_target"}),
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
    assert "escrow_clean_state_authorization_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/escrow_clean_state_authorization_gate.py").read_text(encoding="utf-8")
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
    sha8 = hashlib.sha256((ROOT / "svagent/escrow_clean_state_authorization_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "15d5b904"
