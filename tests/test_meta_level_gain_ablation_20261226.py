#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S814 meta_level_gain 真证明消融守卫：防止「M1_NOT_PROVEN」被误报为真 RSI 成立。"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "audit_meta_level_gain_ablation_20261226"
SIX = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
       "enters_verdict", "never_self_declare_L5")
EXPECTED = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
            "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def _load(name):
    return json.loads((A / name).read_text(encoding="utf-8"))


def _rows(path):
    return [json.loads(l) for l in (ROOT / path).read_text(encoding="utf-8").splitlines() if l.strip()]


def test_01_strict_conclusion_not_proven():
    r = _load("ablation_result.json")
    assert r["conclusion"] == "M1_NOT_PROVEN"
    assert r["verdict"] == "GAP_INCONCLUSIVE"
    b = r["probe_B_real_ledger_audit"]
    assert b["all_five_passed"] is False
    assert set(b["missing_criteria"]) == set(b["criteria"]) - {k for k, v in b["criteria"].items() if v}
    assert r["missing_for_real_proof"] == sorted(set(b["missing_criteria"]))
    assert len(r["missing_for_real_proof"]) == len(set(r["missing_for_real_proof"]))


def test_02_flag_unique_variable_flip_is_not_proof():
    a = _load("ablation_result.json")["probe_A_flag_unique_variable"]
    assert a["unique_variable"] == "meta_level_gain"
    assert a["other_fields_identical"] is True
    assert a["M1_flipped_by_flag_only"] is True
    assert (a["control_M1"], a["treatment_M1"]) == ("PASS", "SELF_TRAINING_ONLY")
    assert (a["control_all_ok"], a["treatment_all_ok"]) == (True, False)
    assert a["ablation_verdict"] == "degrades"
    assert a["six_fields_ok"] is True
    assert "FLAG_ONLY_DRIVEN" in a["semantics"]


def test_03_real_ledger_audit_matches_live_data():
    r = _load("ablation_result.json")
    b = r["probe_B_real_ledger_audit"]
    assert b["read_only"] is True
    hb, gov = _rows("life_kernel/data/heartbeat_evolution_log.jsonl"), _rows(
        "life_kernel/data/evolution_governance_log.jsonl")
    # §4S814 快照是当时读数；后续运行期治理事件只 append-only 追加，不得回改历史行。
    # 逐字节核验快照前缀完全等于实时台账对应前缀，且增量行六字段守恒。
    assert len(hb) >= b["heartbeat_rows"] and len(gov) >= b["governance_rows"]
    assert all(x.get(k) == v for x in hb[b["heartbeat_rows"]:] + gov[b["governance_rows"]:]
               for k, v in EXPECTED.items() if k in x)
    assert b["real_rsi_meta_contract_events"] == sum(
        1 for x in gov[:b["governance_rows"]] if x.get("event") == "RSI_META_CONTRACT")
    assert b["real_hl_events"] == sum(1 for x in gov[:b["governance_rows"]] if x.get("event") in (
        "HL_BLIND_SELECT", "FOUR_LAYER_EVAL", "HL_HANDOFF",
        "BEST_BASELINE_GATE", "RSI_META_CONTRACT", "DESTRUCTIVE_REFRAME"))
    assert b["real_heartbeat_with_heuristic_infra"] == sum(
        1 for x in hb[:b["heartbeat_rows"]] if "heuristic_infra" in (x.get("evidence") or {}))


def test_04_structural_control_cannot_substitute_real_proof():
    r = _load("ablation_result.json")
    c = r["probe_C_matched_budget_improver_control"]
    assert c["evidence_level"] == "STRUCTURAL_DISCRIMINATION_ONLY"
    assert (c["P1_same_start"], c["P2_matched_budget"], c["P3_unique_variable"]) == (True, True, True)
    assert c["P4_improver_capability_delta"] > 0
    assert c["P5_real_long_horizon_feedback"] is False
    assert c["structural_improver_gain"] is True
    assert c["ablation_verdict"] == "degrades"
    # 结构判别力不得让总判定翻成 PROVEN
    assert r["conclusion"] == "M1_NOT_PROVEN"
    assert "真实跨夜同起点匹配预算的改进者能力差分（P1-P5 未同时成立）" in r["what_was_not_proven"]


def test_05_six_fields_and_decision_rule_intact():
    r = _load("ablation_result.json")
    pre = _load("prereg.json")
    assert r["prereg_sha256"] == hashlib.sha256((A / "prereg.json").read_bytes()).hexdigest()
    assert r["anchors_sha8"] == pre["anchors_sha8"]
    assert r["six_fields_boundary"] == EXPECTED
    assert r["strict_decision_rule"] == pre["decision_rule_locked"]
    assert r["strict_decision_rule"]["no_post_hoc_threshold_tuning"] == "全部精确相等/严格大于零，零容差，事后不可调"
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["boundary"]["no_real_ledger_write"] is True


def test_06_frozen_five_and_verdict_unchanged():
    pre = _load("prereg.json")
    frozen = pre["first_hand_baseline"]["frozen_five"]
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == frozen["life_kernel/kernel.py"]
    assert sha8("life_kernel/constitution.json") == frozen["life_kernel/constitution.json"]
    assert sha8("authoritative_state.json") == frozen["authoritative_state.json"]
    assert sha8("audit_l3_gap_targeted/result.json") == frozen["audit_l3_gap_targeted/result.json"]
    first2400 = hashlib.sha256(b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(True)[:2400])).hexdigest()[:8]
    assert first2400 == frozen["SESSION_HANDOFF.md:1-2400"]
    assert json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))["verdict"] == "GAP_INCONCLUSIVE"


def test_07_audit_sidecars_and_anchors():
    from tools import evolution_cycle as E
    r = E.verify_audit(A)
    assert r["all_ok"] is True
    assert r["anchor_count"] == _load("anchors.json")["count"] >= 20
    assert r["bad_anchors"] == []
    for f in sorted(A.glob("*.json")):
        sid = f.with_name(f.name + ".sha256")
        assert sid.exists() and sid.read_text().split()[0] == hashlib.sha256(f.read_bytes()).hexdigest()
