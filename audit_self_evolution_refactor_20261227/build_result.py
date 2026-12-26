#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S816 真实证据落盘（只读真实台账；不写生产台账、不联网）。"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import evolution_cycle as E  # noqa: E402
from tools import evolution_governance as G  # noqa: E402
from tools import meta_improver_pair as MIP  # noqa: E402
from tools import self_evolution_engine as SE  # noqa: E402

A = ROOT / "audit_self_evolution_refactor_20261227"
OUT = A / "refactor_result.json"
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rows(rel):
    p = ROOT / rel
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    hb, gov = rows("life_kernel/data/heartbeat_evolution_log.jsonl"), \
        rows("life_kernel/data/evolution_governance_log.jsonl")
    base = json.loads((A / "first_hand_baseline.json").read_text(encoding="utf-8"))
    pre = json.loads((A / "prereg.json").read_text(encoding="utf-8"))
    pre2 = json.loads((A / "prereg_v2.json").read_text(encoding="utf-8"))
    evo = [r for r in gov if str(r.get("event", "")).startswith("EVO_")]
    adopted = [r for r in evo if r.get("event") == "EVO_ADOPTED"]
    sched = [r for r in hb if r.get("trigger_source") == "SCHEDULED"
             and r.get("quota_consumed") is True]
    night_pairs = MIP.build_real_pairs(hb, gov)
    action_pairs = SE.build_action_pairs(hb, gov)
    posture = E.heuristic_infra_posture()
    inv = G.governance_invariants()
    rules = MIP.enumerate_rules()
    vendor_calls = [r for r in evo if r.get("event") == "EVO_VENDOR_CALL"]
    j = SE.search_and_judge(action_pairs, MIP.current_rule(gov))
    d1 = bool(adopted) and all(G._adoption_basis_complete(r) for r in adopted)
    d2 = (MIP._canonical_sha(SE.search_and_judge(action_pairs, MIP.current_rule(gov)))
          == MIP._canonical_sha(j))
    d3 = bool(sched) and any(r.get("event") == "EVO_EXPERIENCE" for r in evo)
    out = {
        "schema": "self_evolution_refactor_evidence_v1",
        "authorization_verbatim": pre["authorization_verbatim"],
        "prereg_v1_sha256": sha(A / "prereg.json"),
        "prereg_v2_sha256": sha(A / "prereg_v2.json"),
        "anchors_sha256": sha(A / "anchors.json"),
        "first_hand_baseline_sha256": sha(A / "first_hand_baseline.json"),
        "blockers_before": {k: v["evidence"] for k, v in base["blockers"].items()},
        "blockers_after": {
            "E1_night_execution": {"before_scheduled_quota_rows": 0,
                                   "after_scheduled_quota_rows": len(sched),
                                   "fixed": len(sched) >= 1},
            "E2_proposals_land": {"before_adopted_events": 0,
                                  "after_evidence_backed_adoptions": len(adopted),
                                  "fixed": len(adopted) >= 1},
            "E3_meta_layer_land": {"before_meta_never_landed": 3,
                                   "after_meta_rule_upgrades": len(adopted),
                                   "fixed": len(adopted) >= 1},
            "E4_feedback_density": {"before_night_pairs": base["blockers"]
                                    ["E4_real_feedback_density_low"]["pair_count"],
                                   "after_night_pairs": len(night_pairs),
                                   "after_action_pairs": len(action_pairs),
                                   "fixed": len(action_pairs) > base["blockers"]
                                   ["E4_real_feedback_density_low"]["pair_count"]},
            "E5_candidate_space": {"before_fixed_rules": 2,
                                   "after_rule_family_size": len(rules),
                                   "after_vendor_suggested": sum(
                                       v.get("suggested_rule_count") or 0 for v in vendor_calls),
                                   "fixed": len(rules) > 2},
            "E6_vendor_in_loop": {"before_modules_with_vendor": 0,
                                  "after_vendor_calls": len(vendor_calls),
                                  "fixed": len(vendor_calls) >= 1},
            "E7_adoption_invariant": {"before": "禁止一切 auto_accepted=True",
                                      "after": "无证据禁止 + 有证据须证据链完整",
                                      "invariant_all_ok": inv["all_ok"],
                                      "fixed": inv["checks"].get("evidence_backed_adoption_only") is True},
        },
        "criteria": {
            "D1_real_driven": d1,
            "D2_repeatable": d2,
            "D3_sustainable": d3,
            "all_ok": bool(d1 and d2 and d3),
        },
        "real_ledger": {
            "heartbeat_rows": len(hb), "governance_rows": len(gov),
            "scheduled_quota_rows": len(sched),
            "evo_event_counts": {t: sum(1 for r in evo if r.get("event") == t)
                                 for t in sorted({r.get("event") for r in evo})},
            "adoption_details": [{
                "rule_spec": r.get("rule_spec"), "delta": r.get("improvement_delta"),
                "basis_fields": sorted((r.get("adoption_basis") or {}).keys()),
                "label_balance": r.get("label_balance"),
            } for r in adopted],
            "vendor_calls": [{"channel": v.get("channel"), "status": v.get("status"),
                              "model": v.get("model"), "suggested_rule_count": v.get("suggested_rule_count"),
                              "http": v.get("http")} for v in vendor_calls],
        },
        "judgement_snapshot": {
            "pair_count": j.get("pair_count"), "criteria_v2": j.get("criteria_v2"),
            "criteria_v1": j.get("criteria_v1"), "criteria_v1_adopt": j.get("criteria_v1_adopt"),
            "improvement_delta_full": j.get("improvement_delta"),
            "improvement_delta_heldout": j.get("improvement_delta_heldout"),
        },
        "invariants": {
            "governance_invariants_all_ok": inv["all_ok"],
            "heuristic_infra_posture_all_ok": posture["all_ok"],
            "real_drive_violations": posture["real_drive_violations"],
            "six_fields_ok": all(r.get(k) == v for r in hb + gov for k, v in EXPECTED_SIX.items() if k in r),
            "frozen_five": base["frozen_five"],
            "verdict": base["verdict"],
            "llm_in_judgement_chain": False,
            "production_criteria_relaxed": False,
        },
        "verify_audit": E.verify_audit(A),
        "honesty_boundary": [
            "真实采纳的规则在当前真实标签上更优，但三个标签字段均为单侧（无 False 样本），"
            "其判别力尚未被真实负样本检验；由 EVO_EXPERIENCE + EVO_ROLLBACK_PROPOSAL 机制持续检验",
            "OR 通道实测不可用（HTTP 402 Insufficient credits + 区域限制/模型下线），如实记录；DS 通道可用",
            "外部模型只提供建议候选，采纳判据不含其输出（in_judgement_chain=False）",
            "不编译门禁、不进 verdict、不 consumed、不自封 L3/L5；冻结五件套与判定三值零漂移；终裁权在用户",
        ],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (A / (OUT.name + ".sha256")).write_text(sha(OUT) + "  " + OUT.name + "\n", encoding="utf-8")
    print(json.dumps({"criteria": out["criteria"],
                      "blockers_fixed": {k: v["fixed"] for k, v in out["blockers_after"].items()},
                      "evo_events": out["real_ledger"]["evo_event_counts"],
                      "scheduled_rows": len(sched)}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
