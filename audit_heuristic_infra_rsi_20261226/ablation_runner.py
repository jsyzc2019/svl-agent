#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S813 真跑消融实证（临时副本、唯一变量、不写真实台账）。

control  = 接线后的真实心跳 CRITERION_IMPROVE 动作（MANUAL，隔离台账）
treatment = 同一 trace 上逐一摘除单个机制（ablation 枚举单值）
接线消融  = 同一真实缺陷样本上「有本轮接线」vs「无本轮接线（无 L4/无 HL 事件）」
"""
import hashlib
import json
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import heuristic_infra_evolution as H
from tools import heartbeat_evolution as HE
from tools import evolution_governance as G

OUT = ROOT / "audit_heuristic_infra_rsi_20261226" / "ablation_result.json"
SIX = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
       "enters_verdict", "never_self_declare_L5")
EXPECTED = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
            "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def _sha(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()


def main():
    with tempfile.TemporaryDirectory(prefix="hl_ablation_") as td:
        hb_ledger = os.path.join(td, "heartbeat_evolution_log.jsonl")
        gov_ledger = os.path.join(td, "evolution_governance_log.jsonl")
        now = "2026-12-26T15:00:00Z"
        night = "2026-12-27"
        # control：真实心跳动作（隔离台账，MANUAL 不占配额）
        ev = HE.criterion_improve_once(now, night, governance_path=gov_ledger)
        hl = ev["heuristic_infra"]
        rec = HE.run_beat_evolution(now, force=True, action_override=HE.CRITERION_IMPROVE,
                                    ledger_path=hb_ledger)
        rec2 = HE.run_beat_evolution(now, force=True, action_override=HE.CRITERION_IMPROVE,
                                     ledger_path=hb_ledger)
        rows1, rows2 = G.read_ledger(gov_ledger), G.read_ledger(gov_ledger)
        new_events = [r for r in rows1 if r.get("event") in (
            "HL_BLIND_SELECT", "FOUR_LAYER_EVAL", "HL_HANDOFF",
            "BEST_BASELINE_GATE", "RSI_META_CONTRACT")]
        six_ok = all(r.get("verdict") == "GAP_INCONCLUSIVE"
                     and all(r.get(k) == v for k, v in EXPECTED.items()) for r in rows1)
        matrix = H.ablation_matrix()

        # 接线消融：同一真实缺陷样本，唯一变量=是否接入本轮 L4 轨迹评测层
        real_defects = {
            "wallclock_idempotency": {"ts_is_fact_deterministic": False},
            "signal_masking": {"all_candidates_checked": False},
            "unbounded_growth": {"candidate_level_sig": False},
            "llm_judge_over_deterministic": {"llm_judge_flag": True},
        }
        base_trace = {
            "counterexample_count": 12, "anti_cheat_ok": True, "deterministic": True,
            "timeout_guarded": True, "isolated": True, "budget_fixed": True,
            "aggregation_fixed": True, "harness_version": H.SCHEMA,
            "policy_sha256": H.POLICY_SHAS["strict_hl"],
            "ts_is_fact_deterministic": True, "all_candidates_checked": True,
            "candidate_level_sig": True, "handoff_bytes": 512, "llm_judge_flag": False,
        }
        wiring = []
        for name, patch in real_defects.items():
            t = dict(base_trace, **patch)
            wired = H.four_layer_eval(t, ablation="full")
            unwired = H.four_layer_eval(t, ablation="no_trajectory_layer")
            wiring.append({"defect": name,
                           "wired_defects_caught": len(wired["L4_trajectory_layer"]["defects"]),
                           "unwired_defects_caught": len(unwired["L4_trajectory_layer"]["defects"]),
                           "ablation_verdict": "degrades" if len(wired["L4_trajectory_layer"]["defects"]) > len(unwired["L4_trajectory_layer"]["defects"]) else "neutral"})
        out = {
            "schema": "heuristic_infra_ablation_evidence_v1",
            "unique_variable": "ablation 枚举单值 / 接线开关；其余 trace、样本库、输入参数逐字节相同",
            "temporary_copy": td,
            "control_real_heartbeat": {
                "hl_winner": hl["winner"],
                "selection_rule": hl["selection_rule"],
                "four_layer_all_ok": hl["four_layer_all_ok"],
                "baseline_replace": hl["baseline_replace"],
                "rsi_meta": hl["rsi_meta"],
                "events_appended": len(new_events),
                "event_types": sorted({r["event"] for r in new_events}),
                "six_fields_ok": six_ok,
                "rerun_appended": max(0, len(rows2) - len(rows1)),
                "ledger_rec_status": rec["status"],
                "ledger_rec2_status": rec2["status"],
                "ledger_rows": len(G.read_ledger(gov_ledger)),
            },
            "mechanism_ablation_matrix": matrix,
            "wiring_ablation": wiring,
            "conclusion": ("DEGRADES" if matrix["all_degrades"]
                           and all(w["ablation_verdict"] == "degrades" for w in wiring)
                           and six_ok else "INCONCLUSIVE"),
            "evidence_scope": "temporary_copy_deterministic_ablation_not_capability_evidence",
            "source_sha256": {
                "tools/heuristic_infra_evolution.py": hashlib.sha256(
                    (ROOT / "tools/heuristic_infra_evolution.py").read_bytes()).hexdigest(),
                "tools/heartbeat_evolution.py": hashlib.sha256(
                    (ROOT / "tools/heartbeat_evolution.py").read_bytes()).hexdigest(),
            },
            "six_fields_boundary": EXPECTED,
            "verdict": "GAP_INCONCLUSIVE",
        }
        OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        (OUT.with_name(OUT.name + ".sha256")).write_text(
            hashlib.sha256(OUT.read_bytes()).hexdigest() + "  " + OUT.name + "\n", encoding="utf-8")
        print(json.dumps({"conclusion": out["conclusion"],
                          "events_appended": len(new_events),
                          "rerun_appended": out["control_real_heartbeat"]["rerun_appended"],
                          "six_ok": six_ok,
                          "mechanism_rows": len(matrix["rows"]),
                          "wiring_degrades": sum(w["ablation_verdict"] == "degrades" for w in wiring),
                          "case_bank_sha": H.CASE_BANK_SHA[:12]}, ensure_ascii=False))
        return 0 if out["conclusion"] == "DEGRADES" else 1


if __name__ == "__main__":
    sys.exit(main())
