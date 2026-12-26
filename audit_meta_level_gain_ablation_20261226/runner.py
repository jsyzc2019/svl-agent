#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S814 meta_level_gain 真证明消融（分析前锁 audit_meta_level_gain_ablation_20261226/prereg.json）。

严格判据 P1-P5 在分析前已锁定，事后不可调：
  P1 同起点 / P2 匹配预算 / P3 唯一变量 / P4 改进者能力差分 / P5 真实长程反馈
只读真实台账，不写任何生产台账；纯离线，不联网、不 spawn。
"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import heuristic_infra_evolution as H

A = ROOT / "audit_meta_level_gain_ablation_20261226"
OUT = A / "ablation_result.json"
SIX = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
       "enters_verdict", "never_self_declare_L5")
EXPECTED = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
            "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def _sha(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def _six_ok(obj):
    return all(obj.get(k) == v for k, v in EXPECTED.items())


def probe_a_flag_unique_variable():
    """唯一变量 = meta_level_gain（1 vs 0）；其余字段逐字节相同。"""
    meta = {
        "meta_same_start": True,
        "meta_matched_budget": True,
        "meta_level_gain": 1,
        "output_only_gain": 1,
        "bottom_line_sha256": H.bottom_line_digest(),
        "feedback_origin": "real_night",
    }
    control = H.rsi_meta_contract(meta)
    treatment = H.rsi_meta_contract(dict(meta, meta_level_gain=0))
    diff_fields = sorted(k for k in set(control) | set(treatment)
                         if control.get(k) != treatment.get(k))
    m1_control = control["M1_improver_itself_improved"]
    m1_treatment = treatment["M1_improver_itself_improved"]
    return {
        "unique_variable": "meta_level_gain",
        "control_value": 1,
        "treatment_value": 0,
        "other_fields_identical": all(meta[k] == dict(meta, meta_level_gain=0)[k]
                                      for k in meta if k != "meta_level_gain"),
        "control_M1": m1_control,
        "treatment_M1": m1_treatment,
        "control_all_ok": control["all_ok"],
        "treatment_all_ok": treatment["all_ok"],
        "changed_fields": diff_fields,
        "M1_flipped_by_flag_only": m1_control != m1_treatment,
        "six_fields_ok": _six_ok(control) and _six_ok(treatment),
        "semantics": ("FLAG_ONLY_DRIVEN: 当前 M1 由自封布尔驱动，与改进者能力差分无关；"
                      "该消融仅证明判据判别力，不构成 M1 真证明"),
        "ablation_verdict": "degrades" if m1_control != m1_treatment else "neutral",
    }


def _load_jsonl(path):
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def probe_b_real_ledger_audit():
    """只读真实台账，按 P1-P5 审计是否存在任何真实 M1 证据。"""
    hb = _load_jsonl(ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl")
    gov = _load_jsonl(ROOT / "life_kernel/data/evolution_governance_log.jsonl")
    hl_events = ("HL_BLIND_SELECT", "FOUR_LAYER_EVAL", "HL_HANDOFF",
                 "BEST_BASELINE_GATE", "RSI_META_CONTRACT", "DESTRUCTIVE_REFRAME")
    rsi_rows = [r for r in gov if r.get("event") == "RSI_META_CONTRACT"]
    hl_rows = [r for r in gov if r.get("event") in hl_events]
    hb_hi = [r for r in hb if "heuristic_infra" in (r.get("evidence") or {})]
    hb_meta = [r for r in hb if any(k in (r.get("evidence") or {})
                                   for k in ("meta_level_gain", "meta_same_start", "meta_matched_budget"))]
    # P1/P2/P3 成对对照：须在同一真实记录中同时具备两个改进者版本 SHA、同起点、匹配预算
    paired_start_budget = [r for r in hb + gov
                           if r.get("meta_same_start") is True
                           and r.get("meta_matched_budget") is True
                           and r.get("improver_v1_sha256") and r.get("improver_v2_sha256")]
    # P4 改进者能力差分：须有显式 heldout delta 字段，且来自真实评测
    capability_delta = [r for r in hb + gov
                        if isinstance(r.get("improver_heldout_delta"), (int, float))
                        and r["improver_heldout_delta"] > 0]
    # P5 真实长程反馈：真实心跳夜动作证据，且非合成/自报
    real_long_horizon = [r for r in hb + gov
                         if r.get("feedback_origin") in ("real_night", "environment_long_horizon")
                         and r.get("improver_heldout_delta") is not None]
    p = {
        "P1_same_start": (len(paired_start_budget) > 0),
        "P2_matched_budget": (len(paired_start_budget) > 0),
        "P3_unique_variable": (len(paired_start_budget) > 0),
        "P4_improver_capability_delta": (len(capability_delta) > 0),
        "P5_real_long_horizon_feedback": (len(real_long_horizon) > 0),
    }
    missing = [k for k, v in p.items() if not v]
    return {
        "read_only": True,
        "heartbeat_rows": len(hb),
        "governance_rows": len(gov),
        "heartbeat_criterion_improve_rows": sum(1 for r in hb if r.get("action_kind") == "CRITERION_IMPROVE"),
        "real_rsi_meta_contract_events": len(rsi_rows),
        "real_hl_events": len(hl_rows),
        "real_heartbeat_with_heuristic_infra": len(hb_hi),
        "real_records_with_meta_level_gain": len(hb_meta),
        "paired_same_start_matched_budget_records": len(paired_start_budget),
        "improver_capability_delta_records": len(capability_delta),
        "real_long_horizon_improver_records": len(real_long_horizon),
        "criteria": p,
        "missing_criteria": missing,
        "all_five_passed": not missing,
        "conclusion": "PROVEN" if not missing else "NOT_PROVEN",
        "note": ("真实运行态尚无 RSI_META_CONTRACT 落账、无改进者能力差分成对记录；"
                 "§4S813 接线仅在临时副本 MANUAL 消融中产出 HL 事件，不等于真实跨夜证据"),
        "six_fields_ok": all(_six_ok(r) for r in hb + gov if any(k in r for k in SIX)),
    }


def probe_c_matched_budget_improver_control():
    """受控同起点匹配预算改进者对照（离线确定性构造样本；仅机制判别力，不满足 P5）。"""
    cands = sorted(H.POLICY_SHAS)
    start_policy = "permissive"
    dev_budget = len(H.DEV_CASES)
    heldout_budget = len(H.HELDOUT_CASES)
    candidate_budget = len(cands)

    # 唯一变量 = 改进者机制版本；起点、候选集、dev/held-out 预算逐字节相同
    v1 = H.hl_blind_select(cands, ablation="no_blind_select")
    v2 = H.hl_blind_select(cands, ablation="full")
    v1_trace = {
        "counterexample_count": dev_budget, "anti_cheat_ok": True, "deterministic": True,
        "timeout_guarded": True, "isolated": True, "budget_fixed": True,
        "aggregation_fixed": True, "harness_version": H.SCHEMA,
        "policy_sha256": H.POLICY_SHAS[v1["winner"]],
        "ts_is_fact_deterministic": True, "all_candidates_checked": True,
        "candidate_level_sig": True, "handoff_bytes": 512, "llm_judge_flag": False,
    }
    v2_trace = dict(v1_trace, policy_sha256=H.POLICY_SHAS[v2["winner"]])
    # 改进者输出门：v1 无三合取门（no_handoff_gate），v2 有三合取门
    g1 = H.best_baseline_replace(None, v1_trace, ablation="no_handoff_gate")
    g2 = H.best_baseline_replace(None, v2_trace, ablation="full")
    v1_heldout = v1["winner_heldout_correct"]
    v2_heldout = v2["winner_heldout_correct"]
    delta = v2_heldout - v1_heldout
    return {
        "evidence_level": "STRUCTURAL_DISCRIMINATION_ONLY",
        "same_start_policy": start_policy,
        "same_start_policy_sha256": H.POLICY_SHAS[start_policy],
        "same_candidate_set": cands,
        "dev_budget": dev_budget,
        "heldout_budget": heldout_budget,
        "candidate_budget": candidate_budget,
        "case_bank_sha256": H.CASE_BANK_SHA,
        "unique_variable": "improver_mechanism_version",
        "improver_v1": {"ablation": "no_blind_select+no_handoff_gate",
                        "winner": v1["winner"], "selection_rule": v1["selection_rule"],
                        "dev_correct": v1["winner_dev_correct"],
                        "heldout_correct": v1_heldout,
                        "baseline_gate": g1["result"]},
        "improver_v2": {"ablation": "full",
                        "winner": v2["winner"], "selection_rule": v2["selection_rule"],
                        "dev_correct": v2["winner_dev_correct"],
                        "heldout_correct": v2_heldout,
                        "baseline_gate": g2["result"]},
        "P1_same_start": True,
        "P2_matched_budget": True,
        "P3_unique_variable": True,
        "P4_improver_capability_delta": delta,
        "P5_real_long_horizon_feedback": False,
        "structural_improver_gain": delta > 0,
        "ablation_verdict": "degrades" if delta > 0 else ("neutral" if delta == 0 else "inconclusive"),
        "six_fields_ok": all(_six_ok(x) for x in (v1, v2, g1, g2)),
        "note": ("dev/held-out 为同源构造冻结反例库、非真实跨夜环境互动；"
                 "即使 P4>0 也不满足 P5，不得宣称真 RSI 成立"),
    }


def main():
    a = probe_a_flag_unique_variable()
    b = probe_b_real_ledger_audit()
    c = probe_c_matched_budget_improver_control()
    prereg = json.loads((A / "prereg.json").read_text(encoding="utf-8"))
    rule = prereg["decision_rule_locked"]
    # 锁死合成规则：真实台账 B 必须 P1-P5 全过；结构对照 C 仅补充 P3/P4 判别力
    m1_proven = (b["all_five_passed"] is True
                 and c["P1_same_start"] and c["P2_matched_budget"]
                 and c["P3_unique_variable"] and c["P4_improver_capability_delta"] > 0)
    out = {
        "schema": "meta_level_gain_ablation_evidence_v1",
        "artifact_naming_note": ("prereg.probed_artifacts 预期 result.json；实际落盘 ablation_result.json "
                                 "（对齐 §4S813 先例，避免顶层 result.json 被内核 decision_digest 聚类扫描器计入"
                                 "造成非证据性不变项漂移）。前锁 prereg 不回改，证据内容与判据零变化"),
        "prereg_sha256": hashlib.sha256((A / "prereg.json").read_bytes()).hexdigest(),
        "anchors_sha8": prereg["anchors_sha8"],
        "strict_decision_rule": rule,
        "probe_A_flag_unique_variable": a,
        "probe_B_real_ledger_audit": b,
        "probe_C_matched_budget_improver_control": c,
        "conclusion": "M1_PROVEN" if m1_proven else "M1_NOT_PROVEN",
        "missing_for_real_proof": sorted(set(b["missing_criteria"])),
        "what_was_actually_proven": [
            "当前 M1=PASS 仅由 meta_level_gain 自封布尔驱动（消融 A 唯一变量翻转即翻判据）",
            "真实运行态 RSI_META_CONTRACT 落账 0 条、改进者能力差分成对记录 0 条（消融 B）",
            "受控同起点匹配预算构造样本上，full 改进者相对消融改进者有 held-out 判别力（消融 C，仅限构造样本）",
        ],
        "what_was_not_proven": [
            "真实跨夜同起点匹配预算的改进者能力差分（P1-P5 未同时成立）",
            "真 RSI 已成立 / 自进化能力获得真实增益",
        ],
        "six_fields_boundary": EXPECTED,
        "verdict": "GAP_INCONCLUSIVE",
        "source_sha256": {
            "tools/heuristic_infra_evolution.py": hashlib.sha256(
                (ROOT / "tools/heuristic_infra_evolution.py").read_bytes()).hexdigest(),
            "tools/heartbeat_evolution.py": hashlib.sha256(
                (ROOT / "tools/heartbeat_evolution.py").read_bytes()).hexdigest(),
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (OUT.with_name(OUT.name + ".sha256")).write_text(
        hashlib.sha256(OUT.read_bytes()).hexdigest() + "  " + OUT.name + "\n", encoding="utf-8")
    print(json.dumps({
        "conclusion": out["conclusion"],
        "A_flag_flip": a["M1_flipped_by_flag_only"],
        "A_verdict": a["ablation_verdict"],
        "B_criteria": b["criteria"],
        "B_real_rsi_events": b["real_rsi_meta_contract_events"],
        "B_real_hl_events": b["real_hl_events"],
        "C_delta": c["P4_improver_capability_delta"],
        "C_verdict": c["ablation_verdict"],
        "six_ok": a["six_fields_ok"] and b["six_fields_ok"] and c["six_fields_ok"],
        "missing": out["missing_for_real_proof"],
    }, ensure_ascii=False, indent=2))
    return 0 if out["conclusion"] == "M1_PROVEN" else 2


if __name__ == "__main__":
    sys.exit(main())
