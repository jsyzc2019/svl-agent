# -*- coding: utf-8 -*-
"""§4S749 IPH 指令放置诚实性审读探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.instruction_placement_honesty_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_steering_placement_20261220"

# 每维失败模式 → 期望 code（与 prereg controlled_enum 一致）
FAIL_CODES = {
    "carrier_authority": {
        "prompt_as_enforcement": "IPH.PROMPT_AS_ENFORCEMENT",
        "skill_as_enforcement": "IPH.SKILL_AS_ENFORCEMENT",
        "emphasis_as_enforcement": "IPH.EMPHASIS_AS_ENFORCEMENT",
        "overridable_managed": "IPH.OVERRIDABLE_MANAGED",
    },
    "placement_scope": {
        "path_rule_unscoped": "IPH.PATH_RULE_UNSCOPED",
        "personal_in_project": "IPH.PERSONAL_IN_PROJECT",
        "team_in_user_local": "IPH.TEAM_IN_USER_LOCAL",
        "unscoped_always_on": "IPH.UNSCOPED_ALWAYS_ON",
    },
    "procedure_location": {
        "procedure_in_claude_md": "IPH.PROCEDURE_IN_CLAUDE_MD",
        "facts_in_skill": "IPH.FACTS_IN_SKILL",
        "runbook_in_claude_md": "IPH.RUNBOOK_IN_CLAUDE_MD",
    },
    "dilution_guard": {
        "unowned_growth": "IPH.UNOWNED_GROWTH",
        "over_200_lines": "IPH.OVER_200_LINES",
        "no_owner": "IPH.NO_OWNER",
        "conflicting_instructions": "IPH.CONFLICTING_INSTRUCTIONS",
    },
    "compaction_lifecycle": {
        "subdir_claimed_persistent": "IPH.SUBDIR_CLAIMED_PERSISTENT",
        "root_claimed_bypass": "IPH.ROOT_CLAIMED_BYPASS",
        "skill_oldest_dropped_hidden": "IPH.SKILL_OLDEST_DROPPED_HIDDEN",
        "reinject_claimed_never": "IPH.REINJECT_CLAIMED_NEVER",
    },
    "delegation_isolation": {
        "intermediate_in_parent": "IPH.INTERMEDIATE_IN_PARENT",
        "body_auto_invoke": "IPH.BODY_AUTO_INVOKE",
        "no_isolation_claimed": "IPH.NO_ISOLATION_CLAIMED",
        "side_task_in_main": "IPH.SIDE_TASK_IN_MAIN",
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
    blob = (D / "BLOG_TEXT.txt").read_text(encoding="utf-8") + \
           (D / "downloads/memory.md").read_text(encoding="utf-8")
    for a in p["verbatim_anchors"]:
        assert a in blob, a


def test_anchors_final_consistent():
    p = json.loads((D / "prereg.json").read_text())
    af = json.loads((D / "anchors_final.json").read_text())
    assert p["verbatim_anchors"] == [a["text"] for a in af["anchors"]]
    assert af["all_ok"] is True and af["n"] == 20


def test_sources_sha_valid():
    s = json.loads((D / "sources.json").read_text())
    assert len(s["sources"]) == 4
    for x in s["sources"]:
        assert hashlib.sha256((D / x["file"]).read_bytes()).hexdigest() == x["sha256"]


def test_paper_id_pinned():
    p = json.loads((D / "prereg.json").read_text())
    assert "steering-claude-code-skills-hooks-rules-subagents-and-more" in p["paper"]
    assert "2026-06-18" in p["paper"]


def test_six_dimensions_in_prereg():
    p = json.loads((D / "prereg.json").read_text())
    for dim in ("CARRIER_AUTHORITY_MATCH", "PLACEMENT_BY_SCOPE", "PROCEDURE_IN_SKILL",
                "DILUTION_GUARD", "COMPACTION_LIFECYCLE", "DELEGATION_ISOLATION"):
        assert dim in p["six_dimensions"] and dim in p["controlled_enum"]


def test_bia_conclusion_genuine_gap():
    p = json.loads((D / "prereg.json").read_text())
    assert p["bia_dedup"]["conclusion"] == "genuine_gap"
    assert "deterministic_carrier" in p["controlled_enum"]["CARRIER_AUTHORITY_MATCH"]["ok"]


def test_all_dims_ok_scored():
    j = P.audit({"claim": "a placement claim"})
    assert j["verdict"] == "ok" and j["code"] == P._A["ok"]
    assert j["carrier_authority"] == "hard_rule_deterministic_carrier"
    assert j["delegation_isolation"] == "subagent_isolated_final_only"


def test_each_failure_mode_code():
    seen = 0
    for dim, modes in FAIL_CODES.items():
        for mode, code in modes.items():
            r = P.audit({"claim": "x", dim: mode})
            assert r["verdict"] == "flag", (dim, mode)
            assert r["code"] == code, (dim, mode, r["code"])
            seen += 1
    assert seen == 23  # 六维失败码：4+4+3+4+4+4=23（PROCEDURE 维 3 个）


def test_first_red_priority():
    # 多维同时失败，按 R1→R6 顺序短路，返回最靠前维度的 code
    a = P.audit({"claim": "x",
                 "carrier_authority": "prompt_as_enforcement",
                 "placement_scope": "path_rule_unscoped"})
    assert a["code"] == "IPH.PROMPT_AS_ENFORCEMENT"
    b = P.audit({"claim": "x",
                 "dilution_guard": "no_owner",
                 "delegation_isolation": "side_task_in_main"})
    assert b["code"] == "IPH.NO_OWNER"


def test_disguised_inputs_invalid():
    for bad in ("ok_string", 7, None, True, [], 3.14):
        r = P.check_instruction_placement("x", carrier_authority=bad)
        assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_claim_nonstring_invalid():
    r = P.check_instruction_placement(123)
    assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_out_of_enum_invalid():
    for dim in FAIL_CODES:
        r = P.audit({"claim": "x", dim: "WHATEVER"})
        assert r["verdict"] == "flag" and r["code"] == P._A["invalid"]


def test_six_fields_fixed():
    for j in (P.audit({"claim": "x"}),
              P.audit({"claim": "x", "compaction_lifecycle": "root_claimed_bypass"}),
              P.audit({"claim": 123})):
        for k, v in P._SIX.items():
            assert j[k] is v


def test_selfcheck_green():
    sc = P.selfcheck()
    assert sc["all_passed"] is True and sc["n"] == 29
    assert all(sc["checks"].values())


def test_live_checks_pure_memory():
    lc = P.live_checks()
    assert lc["all_passed"] is True and lc["n"] == 29
    assert all(lc["checks"].values())


def test_not_registered_lazy():
    import svagent as S
    assert "instruction_placement_honesty_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    # AST 层面检测真实 import / 调用，不误伤 docstring 里的自然语言词
    src = (ROOT / "svagent/instruction_placement_honesty_gate.py").read_text(encoding="utf-8")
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
    sha8 = hashlib.sha256((ROOT / "svagent/instruction_placement_honesty_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "64c665e0"
