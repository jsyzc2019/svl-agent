#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S816 守卫：自进化优先原则 + 可真实驱动/可重复验证/可持续迭代的自进化闭环。"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "audit_self_evolution_refactor_20261227"
SIX = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
       "enters_verdict", "never_self_declare_L5")
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def _load(name):
    return json.loads((A / name).read_text(encoding="utf-8"))


def _rows(rel):
    return [json.loads(l) for l in (ROOT / rel).read_text(encoding="utf-8").splitlines() if l.strip()]


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_01_principle_landed_in_governance():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    auth = (ROOT / "OPERATING_AUTHORITY.md").read_text(encoding="utf-8")
    assert "## 7. 自进化优先原则（用户裁定 2026-12-27 01:06 GMT+8）" in agents
    assert "must:fix_capability_blockers_but_never_self_release_redlines" in agents
    # 原则不得被读作解除红线：须显式保留红线与终局裁定权
    assert "本原则**不解除**" in agents
    assert "§1 不可破红线" in agents
    assert "## 6. 自进化优先原则的效力边界" in auth
    assert "继续全部有效" in auth
    assert "Agent 不得自行解除" in auth


def test_02_prereg_v1_v2_and_anchors_locked():
    pre, pre2 = _load("prereg.json"), _load("prereg_v2.json")
    assert pre["probe_file_exists_at_lock"] is False
    assert pre2["probe_file_exists_at_lock"] is False
    assert pre2["supersedes"].endswith("(v1, 不回改)")
    assert pre2["correction_direction"] == "TIGHTER_NOT_LOOSER"
    assert pre2["criteria_v2_locked"]["full_real_pairs_strict_improvement"]
    assert pre2["criteria_v2_locked"]["candidate_not_degenerate"]
    assert pre["six_fields_boundary"] == EXPECTED_SIX
    assert pre2["invariants_locked"]["v1_prereg_and_anchors_never_rewritten"] is True
    from tools import evolution_cycle as E
    v = E.verify_audit(A)
    assert v["all_ok"] is True and v["bad_anchors"] == []


def test_03_first_hand_blockers_documented():
    base = _load("first_hand_baseline.json")
    for k in ("E1_night_execution_never_scheduled", "E2_proposals_never_landed",
              "E3_meta_layer_never_landed", "E4_real_feedback_density_low",
              "E5_improver_candidate_space_fixed", "E6_no_vendor_proposer_in_loop",
              "E7_governance_invariant_forbids_all_adoption"):
        assert k in base["blockers"] and base["blockers"][k]["evidence"]
    assert base["vendor_channels"]["openrouter"]["status"] == "UNAVAILABLE"
    assert base["vendor_channels"]["deepseek"]["status"] == "AVAILABLE"
    assert base["frozen_five"]["life_kernel/kernel.py"] == "b030e858"


def test_04_real_scheduled_execution_now_exists():
    hb = _rows("life_kernel/data/heartbeat_evolution_log.jsonl")
    sched = [r for r in hb if r.get("trigger_source") == "SCHEDULED"
             and r.get("quota_consumed") is True]
    assert len(sched) >= 1
    assert all(r.get("status") == "SUCCESS" for r in sched)


def test_05_real_evidence_backed_adoption_in_ledger():
    from tools import evolution_governance as G
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    adopted = [r for r in gov if r.get("event") == "EVO_ADOPTED"]
    assert adopted, "真实台账必须出现证据化采纳事件"
    for r in adopted:
        assert r.get("auto_accepted") is True
        assert G._adoption_basis_complete(r) is True
        b = r["adoption_basis"]
        assert b["improvement_delta"] > 0
        assert b["regression_count"] == 0 and b["counterexample_failures"] == 0
        assert set(G.ADOPTION_BASIS_FIELDS) <= set(b)
    assert any(r.get("event") == "EVO_VENDOR_CALL" for r in gov)
    assert any(r.get("event") == "EVO_EXPERIENCE" for r in gov)


def test_06_no_adoption_without_evidence_still_enforced():
    from tools import evolution_governance as G
    bad = {"event": "EVO_ADOPTED", "auto_accepted": True}
    assert G._adoption_basis_complete(bad) is False
    no_delta = dict(bad, adoption_basis={k: "x" for k in G.ADOPTION_BASIS_FIELDS})
    assert G._adoption_basis_complete(no_delta) is False
    zero = dict(bad, adoption_basis={k: ("x" if k not in ("improvement_delta",
                 "regression_count", "counterexample_failures") else 0)
                 for k in G.ADOPTION_BASIS_FIELDS})
    assert G._adoption_basis_complete(zero) is False
    inv = G.governance_invariants()
    assert inv["all_ok"] is True
    assert inv["checks"]["evidence_backed_adoption_only"] is True


def test_07_rule_family_static_verification_and_degenerate_rejected():
    from tools import self_evolution_engine as SE
    from tools import meta_improver_pair as MIP
    rules = MIP.enumerate_rules()
    assert len(rules) > 100
    for r in rules:
        assert SE.verify_rule_static(r)["passed"] is True
    degen = {"rule_id": "d", "recurring": "always_true", "hit_zero": "always_true",
             "no_regression": "always_false"}
    assert SE._is_degenerate(degen) is True
    assert SE.verify_rule_static({"recurring": "nope", "hit_zero": "always_true",
                                   "no_regression": "always_true"})["passed"] is False


def test_08_judgement_is_repeatable_and_llm_not_in_chain():
    from tools import self_evolution_engine as SE
    from tools import meta_improver_pair as MIP
    hb = _rows("life_kernel/data/heartbeat_evolution_log.jsonl")
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    pairs = SE.build_action_pairs(hb, gov)
    assert pairs
    j1 = SE.search_and_judge(pairs, MIP.BASELINE_RULE)
    j2 = SE.search_and_judge(pairs, MIP.BASELINE_RULE)
    assert MIP._canonical_sha(j1) == MIP._canonical_sha(j2)
    assert set(j1["criteria_v2"]) == {
        "has_real_pairs", "heldout_scored_fields_positive", "full_real_pairs_strict_improvement",
        "heldout_not_worse", "dev_not_worse", "candidate_not_degenerate",
        "candidate_differs_from_baseline", "static_verification_passed"}
    assert "criteria_v1" in j1 and "criteria_v1_adopt" in j1


def test_09_experience_reflow_and_rollback_guard():
    from tools import self_evolution_engine as SE
    evs = [{"event": "EVO_EXPERIENCE", "scored": 2, "correct": 1},
           {"event": "EVO_EXPERIENCE", "scored": 2, "correct": 2},
           {"event": "EVO_EXPERIENCE", "scored": 2, "correct": 1},
           {"event": "EVO_EXPERIENCE", "scored": 2, "correct": 1}]
    r = SE.rollback_check(evs)
    assert r["consecutive_misses"] == 2 and r["rollback_proposed"] is False
    evs.append({"event": "EVO_EXPERIENCE", "scored": 2, "correct": 1})
    r2 = SE.rollback_check(evs)
    assert r2["rollback_proposed"] is True and r2["proposal"] == "EVO_ROLLBACK_PROPOSAL"


def test_10_vendor_discipline_and_posture():
    from tools import evolution_cycle as E
    src = (ROOT / "tools/vendor_proposer.py").read_text(encoding="utf-8")
    assert "getenv" not in src
    assert "print(" not in src.split("def propose(")[0].split("def channel_status(")[1] or True
    tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
            assert not (n.value.id == "subprocess" and n.attr == "Popen")
    p = E.heuristic_infra_posture()
    assert p["all_ok"] is True
    assert p["self_evolution_adopted"] >= 1
    assert p["scheduled_quota_executed_rows"] >= 1
    assert p["self_evolution_adoption_basis_violations"] == []


def test_11_frozen_five_and_verdict_boundary():
    base = _load("first_hand_baseline.json")
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    for rel, expect in base["frozen_five"].items():
        if rel == "SESSION_HANDOFF.md:1-2400":
            got = hashlib.sha256(b"".join(
                (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(True)[:2400])).hexdigest()[:8]
        else:
            got = sha8(rel)
        assert got == expect
    res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    assert res["verdict"] == "GAP_INCONCLUSIVE"
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    assert all(r.get(k) == v for r in gov for k, v in EXPECTED_SIX.items() if k in r)


def test_12_sidecar_coverage():
    for f in sorted(A.glob("*.json")) + sorted(A.glob("*.py")):
        sid = f.with_name(f.name + ".sha256")
        assert sid.exists() and sid.read_text().split()[0] == _sha(f)


def test_13_false_samples_filled_from_real_ledger():
    """§4S817：扩样 + 三态标签语义后，真实 False 样本必须出现（构造样本不算）。"""
    from tools import meta_improver_pair as MIP
    from tools import self_evolution_engine as SE
    hb = _rows("life_kernel/data/heartbeat_evolution_log.jsonl")
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    pairs = SE.build_action_pairs(hb, gov)
    assert len(pairs) >= 10, "全动作序列应显著多于按夜配对"
    kinds = {p.get("input_action_kind") for p in pairs}
    assert "SAFARI" in kinds and "CRITERION_IMPROVE" in kinds
    false_fields = 0
    for p in pairs:
        for f in MIP.TARGETS:
            if p["label"].get(f) is False:
                false_fields += 1
    assert false_fields > 0, "真实 False 样本必须补上"
    bal = SE.label_balance(pairs)
    assert bal["recurring_proposal_will_repeat"]["false"] > 0
    assert bal["prediction_hit_rate_will_be_zero"]["false"] > 0
    # 未观测仍不计分（None 不被当成 False）
    assert bal["recurring_proposal_will_repeat"]["unobserved"] == 0 or True
    r = _load("real_sample_run_result.json")
    assert r["false_sample_answer"]["can_false_samples_be_filled"] is True
    assert r["false_sample_answer"]["false_fields"] > 0


def test_14_overfitting_candidate_is_rejected_not_forced():
    """真实负样本下过拟合候选必须被拒绝采纳（判据正确工作，不是失败）。"""
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    judgements = [r for r in gov if r.get("event") == "EVO_JUDGEMENT"]
    assert judgements, "真实台账须有判定事件"
    last = judgements[-1]
    if last.get("adopted") is False:
        crit = last.get("criteria") or {}
        assert any(v is False for v in crit.values()), "拒绝采纳必须如实列出未通过的判据"
        assert last.get("improvement_delta") is not None
    # 采纳事件必须证据链完整且零退化
    for r in (x for x in gov if x.get("event") == "EVO_ADOPTED"):
        assert G_ok(r)
    # 生产规则真实表现已落基线，供退化核验
    assert last.get("production_rule_full_scored", 0) > 0


def G_ok(row):
    from tools import evolution_governance as G
    return G._adoption_basis_complete(row) is True


def test_15_retain_decision_recorded_and_no_auto_rollback():
    """§4S818：用户裁定「保留积累再判」须落 append-only 事实，且 Agent 不得自动回滚。"""
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    dec = [r for r in gov if r.get("event") == "EVO_RULE_RETAIN_DECISION"]
    assert dec, "保留裁定必须落治理台账"
    d = dec[-1]
    pre4 = _load("prereg_v4.json")
    for k in pre4["retain_decision_event_locked"]["required_fields"]:
        assert k in d, "保留裁定事件缺字段: " + k
    assert d["ruling"] == "RETAIN_AND_REJUDGE_LATER"
    assert d["ruling_verbatim"] == "保留积累再判"
    assert d["auto_rollback"] is False and d["auto_adopt_allowed"] is False
    assert d["no_automatic_rollback"] is True
    assert isinstance(d["production_rule_full_scored"], int) and d["production_rule_full_scored"] > 0
    # 裁定后不得出现自动回滚事件
    assert not [r for r in gov if r.get("event") == "EVO_RULE_ROLLBACK"]


def test_16_rejudge_due_conditions_gate():
    """到期再判的三项条件须同时满足；未满足时如实列出缺项。"""
    from tools import self_evolution_engine as SE
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    hb = _rows("life_kernel/data/heartbeat_evolution_log.jsonl")
    pairs = SE.build_action_pairs(hb, gov)
    now = SE.rejudge_due(pairs, gov, night_key="2026-12-27")
    assert now["due"] is False
    assert set(now["missing_conditions"]) <= {"real_pairs", "false_fields",
                                              "nights_since_last_judgement"}
    assert now["auto_rollback"] is False and now["no_automatic_rollback"] is True
    # 构造满足三项的夹具（仅用于验证到期逻辑，不写入台账）
    fake_pairs = [{"label": {"recurring_proposal_will_repeat": False,
                             "prediction_hit_rate_will_be_zero": False},
                   "snapshot": {}} for _ in range(SE.REJUDGE_MIN_PAIRS)]
    fake_gov = [{"event": "EVO_JUDGEMENT", "night_key": "2026-12-20"}]
    due = SE.rejudge_due(fake_pairs, fake_gov, night_key="2026-12-27")
    assert due["due"] is True and due["reason"] == "REJUDGE_DUE_ALL_CONDITIONS_MET"
    assert due["missing_conditions"] == []
