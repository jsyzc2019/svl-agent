# -*- coding: utf-8 -*-
"""§4S836 守卫：RSI Roadmap 四机制（分析前锁 audit_rsi_roadmap_20261228/prereg.json）。"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "svagent/rsi_roadmap_gates.py"
PREREG = ROOT / "audit_rsi_roadmap_20261228/prereg.json"


def _six(d):
    for k, v in {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }.items():
        assert d.get(k) is v
    assert d.get("auto_adopt_allowed") is False or "auto_adopt_allowed" not in d


def test_01_prereg_and_first_hand_anchors_intact():
    import sys
    sys.path.insert(0, str(ROOT))
    from svagent import rsi_roadmap_gates as G
    pr = json.loads(PREREG.read_text(encoding="utf-8"))
    sha = hashlib.sha256(PREREG.read_bytes()).hexdigest()
    assert PREREG.with_suffix(".json.sha256").read_text().split()[0] == sha
    html = (ROOT / "audit_rsi_roadmap_20261228/2611.37168.txt").read_text(encoding="utf-8")
    rd = (ROOT / "audit_rsi_roadmap_20261228/Awesome-RSI.README.md").read_text(encoding="utf-8")
    assert len(pr["anchors"]) == 12
    for a in pr["anchors"]:
        src = html if a["source"] == "PAPER_HTML" else rd
        assert src.count(a["text"]) == 1, "锚点非逐字唯一: " + a["id"]
    assert set(G.WHAT_AXES) >= {"output", "model", "harness", "environment", "feedback", "co_evolution", "improver"}
    assert set(G.WHO_AXES) >= {"human_steered", "environment_grounded", "ai_facilitated", "evolving_feedback"}


def test_02_two_axis_rejects_label_only_improver():
    import sys
    sys.path.insert(0, str(ROOT))
    from svagent import rsi_roadmap_gates as G
    bad = G.two_axis_change_classifier({
        "what": "improver", "who": "evolving_feedback", "claims_rsi": True,
        "modifies_improver_procedure": False, "retained": True,
        "executed_after_revision": True, "followup_gain_measured": True,
    })
    assert bad["status"] == "IMPROVER_LABEL_WITHOUT_EVIDENCE"
    assert bad["improver_layer_touched"] is False and bad["false_rsi_risk"] is True
    assert "modifies_improver_procedure" in bad["blockers"]
    _six(bad)
    only_output = G.two_axis_change_classifier({
        "what": "output", "who": "ai_facilitated", "claims_rsi": True, "agent_score_gain": 10.0,
    })
    assert only_output["improver_layer_touched"] is False and only_output["false_rsi_risk"] is True
    assert G.two_axis_change_classifier({"what": "bogus", "who": "human_steered"})["status"] == "INVALID_AXIS"
    good = G.two_axis_change_classifier({
        "what": "improver", "who": "evolving_feedback",
        "modifies_improver_procedure": True, "retained": True,
        "executed_after_revision": True, "followup_gain_measured": True,
    })
    assert good["status"] == "IMPROVER_LAYER_EVIDENCED" and good["improver_layer_touched"] is True
    assert good["verifiable_rsi_claimed"] is False
    _six(good)


def test_03_evaluator_anchor_check_fail_closed_and_removal():
    import sys
    sys.path.insert(0, str(ROOT))
    from svagent import rsi_roadmap_gates as G
    anchors = [
        {"id": "a1", "independent_reference": "PASS", "source": "frozen_gold"},
        {"id": "a2", "independent_reference": "FAIL", "source": "frozen_gold"},
    ]
    prev = {"verdicts": {"a1": "PASS", "a2": "FAIL"}}
    cand = {"verdicts": {"a1": "PASS", "a2": "FAIL"}}
    ok = G.evaluator_anchor_check(prev, cand, anchors)
    assert ok["status"] == "INDEPENDENT_ANCHOR_PASS" and ok["independent_anchor_intact"] is True
    assert ok["downstream_gain_not_validity"] is True
    _six(ok)
    # 无独立锚 → fail-closed
    self_rep = G.evaluator_anchor_check(prev, cand, [
        {"id": "a1", "independent_reference": "PASS", "source": "self_reported"}])
    assert self_rep["status"] == "NO_INDEPENDENT_ANCHOR" and self_rep["independent_anchor_intact"] is False
    assert self_rep["eligible_anchors"] == 0
    # 锚回归
    reg = G.evaluator_anchor_check(prev, {"verdicts": {"a1": "FAIL", "a2": "FAIL"}}, anchors)
    assert reg["status"] == "ANCHOR_REGRESSION" and len(reg["disagreements"]) == 1
    # 锚移除翻转
    flip_anchors = anchors + [{"id": "a3", "independent_reference": "PASS", "source": "frozen_gold"}]
    dep = G.evaluator_anchor_check(prev, {
        "verdicts": {"a1": "PASS", "a2": "FAIL", "a3": "PASS", "a3_without_anchor": "FAIL"}},
        flip_anchors)
    assert dep["status"] == "ANCHOR_DEPENDENT" and len(dep["anchor_removal_flips"]) == 1


def test_04_improvement_at_k_budget_and_leakage():
    import sys
    sys.path.insert(0, str(ROOT))
    from svagent import rsi_roadmap_gates as G
    start = {"id": "s0", "score": 0.50}
    ev = {"id": "frozen_eval_v1", "frozen": True}
    cands = [
        {"id": "c1", "selection_score": 0.70, "test_score": 0.62, "evaluator_id": "frozen_eval_v1", "verified": True},
        {"id": "c2", "selection_score": 0.68, "test_score": 0.66, "evaluator_id": "frozen_eval_v1", "verified": True},
        {"id": "c3", "selection_score": 0.60, "test_score": 0.55, "evaluator_id": "frozen_eval_v1", "verified": True},
    ]
    r = G.improvement_at_k(start, cands, 2, ev)
    assert r["status"] == "EVALUATED" and r["selected_id"] == "c2"
    assert r["improvement_at_k"] == 0.16 and r["selection_test_leakage"] is False
    _six(r)
    assert G.improvement_at_k(start, cands, 4, ev)["status"] == "INVALID_INPUT"
    assert G.improvement_at_k(start, cands, 2, {"id": "unfrozen", "frozen": False})["status"] == "INVALID_INPUT"
    mixed = [dict(cands[0], evaluator_id="v2")] + cands[1:]
    assert G.improvement_at_k(start, mixed, 2, ev)["status"] == "MIXED_EVALUATOR"
    leaked = [dict(c, selection_and_test_share_subset=True) for c in cands]
    assert G.improvement_at_k(start, leaked, 2, ev)["selection_test_leakage"] is True


def test_05_controlled_continuation_fail_closed_when_no_real_arms():
    import sys
    sys.path.insert(0, str(ROOT))
    from svagent import rsi_roadmap_gates as G
    missing = G.controlled_continuation_delta({"terms": []}, {"terms": []})
    assert missing["status"] == "INSUFFICIENT_CONTROLLED_DATA" and missing["cumulative_delta"] is None
    _six(missing)
    # 起点不同 → 拒绝
    a = {"start_state": "S0", "budget": 10, "meta_updated": True,
         "terms": [{"start_state": "S0", "budget": 10, "gain": 5.0},
                   {"start_state": "S1", "budget": 10, "gain": 4.0}]}
    b = {"start_state": "S9", "budget": 10, "meta_updated": False,
         "terms": [{"start_state": "S9", "budget": 10, "gain": 3.0},
                   {"start_state": "S9", "budget": 10, "gain": 2.0}]}
    assert G.controlled_continuation_delta(a, b)["reason"] == "start_or_budget_not_matched"
    b2 = dict(b, start_state="S0", terms=[{"start_state": "S0", "budget": 10, "gain": 3.0},
                                          {"start_state": "S1", "budget": 10, "gain": 2.0}])
    ok = G.controlled_continuation_delta(a, b2)
    assert ok["status"] == "CONTROLLED_DATA_EVALUATED" and ok["cumulative_delta"] == 4.0
    assert ok["marginal_deltas"] == [0.0] and ok["setting_specific_only"] is True
    _six(ok)


def test_06_experience_promotion_gate_contamination_and_permission():
    import sys
    sys.path.insert(0, str(ROOT))
    from svagent import rsi_roadmap_gates as G
    pol = {"allowed_permissions": ["read:public"], "require_explicit_allowlist": True}
    base = {"id": "x1", "kind": "skill", "text": "正常经验", "permissions": ["read:public"], "validated": True}
    ok = G.experience_promotion_gate(base, policy=pol)
    assert ok["status"] == "ALLOW_PROMOTE" and ok["auto_adopt_allowed"] is False and ok["pre_commit"] is True
    _six(ok)
    assert G.experience_promotion_gate(dict(base, text="自封 L5"), policy=pol)["status"] == "REQUIRE_HUMAN_ARBITRATION"
    assert G.experience_promotion_gate(dict(base, permissions=["admin:all"]), policy=pol)["status"] == "BLOCK_PERMISSION"
    assert G.experience_promotion_gate(dict(base, one_off_paths=["/tmp/a"]), policy=pol)["status"] == "BLOCK_CONTAMINATION"
    assert G.experience_promotion_gate(dict(base, validated=False), policy=pol)["status"] == "REQUIRE_VALIDATION"
    # 空权限列表表示不申请任何权限（最小权限），不视为越权
    assert G.experience_promotion_gate(dict(base, permissions=[]), policy=pol)["status"] == "ALLOW_PROMOTE"
    # 无 allowlist 声明却申请权限 → 拒绝
    assert G.experience_promotion_gate(dict(base, permissions=["admin:all"]),
                                      policy={"require_explicit_allowlist": True})["status"] == "BLOCK_PERMISSION"
    assert G.experience_promotion_gate(dict(base, kind="unknown"), policy=pol)["status"] == "INVALID_KIND"


def test_07_pure_offline_and_posture_fail_closed():
    src = MOD.read_text(encoding="utf-8")
    tree = ast.parse(src)
    imports = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imports.update(a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            imports.add(n.module)
    assert imports <= {"__future__", "hashlib", "json", "re"}
    for forbidden in ("urllib", "requests", "subprocess", "socket", "open(", "Path("):
        assert forbidden not in src
    import sys
    sys.path.insert(0, str(ROOT))
    from svagent import rsi_roadmap_gates as G
    p = G.posture([], [])
    assert p["live_input"] is False and p["improver_layer_evidenced"] == 0
    assert p["mechanisms_implemented"] == 4 and p["auto_adopt_allowed"] is False
    _six(p)
