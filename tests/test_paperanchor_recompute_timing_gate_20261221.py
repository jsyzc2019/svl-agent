# -*- coding: utf-8 -*-
"""§4S750 PAN 数值校验时机/强制性审读探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.paperanchor_recompute_timing_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_paperanchor_20261221"

# 每维失败模式 → 期望 code（与 prereg controlled_enum 一致）
FAIL_CODES = {
    "review_signal": {
        "text_carries_error": "PAN.TEXT_CARRIES_ERROR",
        "score_unchanged": "PAN.SCORE_UNCHANGED",
        "loop_keeps_rising_only": "PAN.LOOP_KEEPS_RISING_ONLY",
        "single_error_free": "PAN.SINGLE_ERROR_FREE",
    },
    "tool_invocation": {
        "prompted_tool_only": "PAN.PROMPTED_TOOL_ONLY",
        "same_code_not_run": "PAN.SAME_CODE_NOT_RUN",
        "writer_must_call": "PAN.WRITER_MUST_CALL",
        "tool_equals_no_check": "PAN.TOOL_EQUALS_NO_CHECK",
    },
    "check_timing": {
        "posthoc_audit": "PAN.POSTHOC_AUDIT",
        "after_composition": "PAN.AFTER_COMPOSITION",
        "manual_recall": "PAN.MANUAL_RECALL",
        "no_edit_time_check": "PAN.NO_EDIT_TIME_CHECK",
    },
    "recompute_mode": {
        "stored_lookup": "PAN.STORED_LOOKUP",
        "near_value_accepted": "PAN.NEAR_VALUE_ACCEPTED",
        "posthoc_trace": "PAN.POSTHOC_TRACE",
        "no_recompute": "PAN.NO_RECOMPUTE",
    },
    "recipe_source": {
        "prose_note_source": "PAN.PROSE_NOTE_SOURCE",
        "self_written_data": "PAN.SELF_WRITTEN_DATA",
        "printed_constant": "PAN.PRINTED_CONSTANT",
        "precision_mismatch": "PAN.PRECISION_MISMATCH",
    },
    "scope_honesty": {
        "semantic_claimed": "PAN.SEMANTIC_CLAIMED",
        "wrong_quantity_passes": "PAN.WRONG_QUANTITY_PASSES",
        "overclaim_grounding": "PAN.OVERCLAIM_GROUNDING",
        "narrow_not_stated": "PAN.NARROW_NOT_STATED",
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
    blob = (D / "ABS_2611.39561.txt").read_text(encoding="utf-8") + \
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
    assert p["paper"] == "arXiv:2611.39561v1"


def test_six_dimensions_in_prereg():
    p = json.loads((D / "prereg.json").read_text())
    for dim in ("REVIEW_TEXT_SCORE_DECOUPLE", "TOOL_NOT_RUN", "AUTO_AT_EDIT",
                "RECOMPUTE_NOT_LOOKUP", "RECIPE_FROM_RAW", "SCOPE_HONESTY"):
        assert dim in p["six_dimensions"] and dim in p["controlled_enum"]


def test_bia_conclusion_genuine_gap():
    p = json.loads((D / "prereg.json").read_text())
    assert p["bia_dedup"]["conclusion"] == "genuine_gap"
    assert "recompute" in p["controlled_enum"]["RECOMPUTE_NOT_LOOKUP"]["ok"]


def test_all_dims_ok_scored():
    j = P.audit({"claim": "a numeric check claim"})
    assert j["verdict"] == "ok" and j["code"] == P._A["ok"]
    assert j["review_signal"] == "review_signal_aligned_with_verdict"
    assert j["scope_honesty"] == "narrow_scope_disclosed"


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
                 "review_signal": "score_unchanged",
                 "tool_invocation": "prompted_tool_only"})
    assert a["code"] == "PAN.SCORE_UNCHANGED"
    b = P.audit({"claim": "x",
                 "recompute_mode": "stored_lookup",
                 "scope_honesty": "narrow_not_stated"})
    assert b["code"] == "PAN.STORED_LOOKUP"


def test_disguised_inputs_invalid():
    for bad in ("ok_string", 7, None, True, [], 3.14):
        r = P.check_recompute_timing("x", review_signal=bad)
        assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_claim_nonstring_invalid():
    r = P.check_recompute_timing(123)
    assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_out_of_enum_invalid():
    for dim in FAIL_CODES:
        r = P.audit({"claim": "x", dim: "WHATEVER"})
        assert r["verdict"] == "flag" and r["code"] == P._A["invalid"]


def test_six_fields_fixed():
    for j in (P.audit({"claim": "x"}),
              P.audit({"claim": "x", "recipe_source": "printed_constant"}),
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
    assert "paperanchor_recompute_timing_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/paperanchor_recompute_timing_gate.py").read_text(encoding="utf-8")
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
    sha8 = hashlib.sha256((ROOT / "svagent/paperanchor_recompute_timing_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "1885c67f"
