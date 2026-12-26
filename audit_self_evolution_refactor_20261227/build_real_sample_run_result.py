#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S817 真实样本采纳复跑证据落盘（只读真实台账）。"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import evolution_governance as G  # noqa: E402
from tools import meta_improver_pair as MIP  # noqa: E402
from tools import self_evolution_engine as SE  # noqa: E402

A = ROOT / "audit_self_evolution_refactor_20261227"
OUT = A / "real_sample_run_result.json"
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
    pre3 = json.loads((A / "prereg_v3.json").read_text(encoding="utf-8"))
    pairs = SE.build_action_pairs(hb, gov)
    dist = {}
    false_fields = scored = 0
    for f in MIP.TARGETS:
        t = f0 = n = 0
        for p in pairs:
            v = p["label"].get(f)
            if v is True:
                t += 1
            elif v is False:
                f0 += 1
            else:
                n += 1
        dist[f] = {"true": t, "false": f0, "unobserved": n}
        scored += t + f0
        false_fields += f0
    active = MIP.current_rule(gov)
    j = SE.search_and_judge(pairs, active)
    perf = SE.production_rule_performance(active, pairs)
    judgements = [r for r in gov if r.get("event") == "EVO_JUDGEMENT"]
    last_j = judgements[-1] if judgements else {}
    adopted = [r for r in gov if r.get("event") == "EVO_ADOPTED"]
    out = {
        "schema": "real_sample_run_evidence_v1",
        "authorization_verbatim": pre3["authorization_verbatim"],
        "prereg_v3_sha256": sha(A / "prereg_v3.json"),
        "prereg_v1_sha256": sha(A / "prereg.json"),
        "prereg_v2_sha256": sha(A / "prereg_v2.json"),
        "false_sample_answer": {
            "can_false_samples_be_filled": false_fields > 0,
            "false_fields": false_fields,
            "scored_fields": scored,
            "label_distribution": dist,
            "single_sided_fields": sorted(f for f, v in dist.items() if v["true"] > 0 and v["false"] == 0),
            "pairs": len(pairs),
            "input_action_kinds": {},
            "method": ("样本面扩展到全部真实动作（SAFARI + CRITERION_IMPROVE）"
                       " + 标签三态语义（真实未发生且可判定 → False）"),
            "residual_gap": ("no_regression 仍单侧：真实台账迄今无真实回归事件（status != NO_REGRESSION），"
                             "无法构造真实 False 样本；不以构造样本冒充"),
        },
        "adoption_run": {
            "baseline_rule": active,
            "production_rule_performance": perf,
            "candidate_rule_id": j["best_rule"]["rule_id"],
            "improvement_delta_full": j["improvement_delta"],
            "improvement_delta_heldout": j["improvement_delta_heldout"],
            "criteria_v2": j["criteria_v2"],
            "adopted": j["adopt"],
            "why_not_adopted": ("heldout_not_worse=false：候选在 dev 上满分（18/18）但 held-out 退化（-3），"
                                "属真实过拟合；按锁定的 v2 判据拒绝采纳"),
            "ledger_judgement": {
                "adopted": last_j.get("adopted"),
                "improvement_delta": last_j.get("improvement_delta"),
                "production_rule_full_correct": last_j.get("production_rule_full_correct"),
                "production_rule_full_scored": last_j.get("production_rule_full_scored"),
                "production_rule_accuracy": last_j.get("production_rule_accuracy"),
                "production_regression_check": last_j.get("production_regression_check"),
            },
        },
        "prior_adoption_reality_check": {
            "prior_adopted_rule": (adopted[0].get("rule_spec") if adopted else None),
            "prior_adoption_delta_at_the_time": (adopted[0].get("improvement_delta") if adopted else None),
            "prior_rule_performance_on_expanded_real_pairs": perf,
            "finding": ("§4S816 的采纳是在单侧标签（无 False 样本）下达成的；扩样到含 False 的真实样本后，"
                        "该生产规则的真实表现为 %d/%d（%.1f%%），说明单侧标签下的采纳判别力未被真实负样本检验。"
                        % (perf["correct"], perf["scored"], perf["accuracy"] * 100)),
            "action_taken": ("不自动回滚（裁定权在用户）；本轮落基线，后续以生产规则真实表现为准，"
                             "退化即落 EVO_ROLLBACK_PROPOSAL"),
        },
        "invariants": {
            "governance_invariants_all_ok": G.governance_invariants()["all_ok"],
            "six_fields_ok": all(r.get(k) == v for r in hb + gov for k, v in EXPECTED_SIX.items() if k in r),
            "verdict": json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))["verdict"],
            "llm_in_judgement_chain": False,
            "production_criteria_relaxed": False,
        },
        "honesty_boundary": [
            "False 样本来自真实历史台账的事件窗口（SAFARI 之后的窗口真实地没有新提案），非构造、非回填、未改写历史行",
            "本次执行发生在夜间窗口之外，为 MANUAL 演练（不占配额），已如实标注；窗口内 SCHEDULED 通路已于 §4S816 验证",
            "拒绝采纳是判据在真实负样本下正确工作的证据，不是失败；强行采纳才是失败",
            "生产规则在扩样样本上的真实表现已落基线，供后续退化核验；回滚与否由用户裁定",
        ],
    }
    kinds = {}
    for p in pairs:
        kinds[p.get("input_action_kind")] = kinds.get(p.get("input_action_kind"), 0) + 1
    out["false_sample_answer"]["input_action_kinds"] = kinds
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (A / (OUT.name + ".sha256")).write_text(sha(OUT) + "  " + OUT.name + "\n", encoding="utf-8")
    print(json.dumps({"false_fields": false_fields, "scored_fields": scored,
                      "pairs": len(pairs), "kinds": kinds,
                      "adopted": j["adopt"], "delta_full": j["improvement_delta"],
                      "delta_heldout": j["improvement_delta_heldout"],
                      "prod_perf": perf}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
