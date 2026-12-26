#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S815 一手现场取证（只读）：锁真实台账、真实跨夜观测、真实缺陷现场与冻结面。

只读真实台账与源码，不写任何生产文件、不联网、不 spawn。
输出 first_hand_baseline.json 及其 .sha256 旁车，作为分析前锁的证据基。
"""
import collections
import datetime
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import heuristic_infra_evolution as H  # noqa: E402

A = ROOT / "audit_meta_level_gain_real_drive_20261227"
OUT = A / "first_hand_baseline.json"
SIX = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
       "enters_verdict", "never_self_declare_L5")
EXPECTED = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
            "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sha8(path: Path) -> str:
    return sha256(path)[:8]


def rows(path: Path) -> list:
    return [json.loads(l) for l in path.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    hb_path = ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"
    gov_path = ROOT / "life_kernel/data/evolution_governance_log.jsonl"
    hb, gov = rows(hb_path), rows(gov_path)
    hl_events = ("HL_BLIND_SELECT", "FOUR_LAYER_EVAL", "HL_HANDOFF",
                 "BEST_BASELINE_GATE", "RSI_META_CONTRACT", "DESTRUCTIVE_REFRAME")
    pair_keys = ("initial_policy_sha256", "improver_v1_sha256", "improver_v2_sha256",
                 "budget_json", "improver_heldout_delta", "meta_same_start",
                 "meta_matched_budget", "meta_level_gain")
    crit = []
    for r in hb:
        if r.get("action_kind") != "CRITERION_IMPROVE":
            continue
        ev = r.get("evidence") or {}
        scan = ev.get("contract_scan") or {}
        g2 = ev.get("g2_replay") or {}
        pw = ((ev.get("governance") or {}).get("pairwise") or {})
        crit.append({
            "ts": r.get("ts"),
            "night_key": r.get("night_key"),
            "trigger_source": r.get("trigger_source"),
            "quota_consumed": r.get("quota_consumed"),
            "scanned_candidates": scan.get("scanned_candidates"),
            "error_modules_count": len(scan.get("error_modules") or []),
            "no_contract_modules_count": len(scan.get("no_contract_modules") or []),
            "g2_passed": g2.get("passed"),
            "g2_n": g2.get("n"),
            "self_bite": ev.get("self_bite"),
            "pairwise_status": pw.get("status"),
            "proposal_kinds": [p.get("kind") for p in (ev.get("improvement_proposals") or [])],
            "has_heuristic_infra": "heuristic_infra" in ev,
            "top_level_pair_fields": {k: r.get(k) for k in pair_keys if k in r},
        })
    proposals = [r for r in gov if r.get("event") == "PROPOSAL"]
    metas = [r for r in gov if r.get("event") == "META_PROPOSAL"]
    first2400 = hashlib.sha256(
        b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(True)[:2400])
    ).hexdigest()[:8]
    frozen = {
        "life_kernel/kernel.py": sha8(ROOT / "life_kernel/kernel.py"),
        "life_kernel/constitution.json": sha8(ROOT / "life_kernel/constitution.json"),
        "authoritative_state.json": sha8(ROOT / "authoritative_state.json"),
        "audit_l3_gap_targeted/result.json": sha8(ROOT / "audit_l3_gap_targeted/result.json"),
        "SESSION_HANDOFF.md:1-2400": first2400,
    }
    defect_files = [
        "audit_safari_signal_masking_fix_20261226/first_hand_evidence.json",
        "audit_governance_replay_finalize_20261226/first_hand_evidence.json",
        "audit_meta_level_gain_ablation_20261226/ablation_result.json",
        "META_LEVEL_GAIN_ABLATION_20261226.md",
    ]
    source_files = [
        "tools/heuristic_infra_evolution.py",
        "tools/heartbeat_evolution.py",
        "tools/evolution_governance.py",
        "tools/evolution_cycle.py",
    ]
    out = {
        "schema": "first_hand_baseline_v1",
        "id": "first_hand_baseline_audit_meta_level_gain_real_drive_20261227",
        "captured_at_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "purpose": "§4S815 按①②③④把 meta_level_gain 改成真实驱动；分析前锁定真实台账与缺陷现场",
        "frozen_five": frozen,
        "verdict": json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))["verdict"],
        "six_fields_boundary": EXPECTED,
        "real_ledgers": {
            "life_kernel/data/heartbeat_evolution_log.jsonl": {
                "rows": len(hb), "sha256": sha256(hb_path)},
            "life_kernel/data/evolution_governance_log.jsonl": {
                "rows": len(gov), "sha256": sha256(gov_path)},
        },
        "real_hl_events": sum(1 for r in gov if r.get("event") in hl_events),
        "real_rsi_meta_contract_events": sum(1 for r in gov if r.get("event") == "RSI_META_CONTRACT"),
        "real_heartbeat_with_heuristic_infra": sum(
            1 for r in hb if "heuristic_infra" in (r.get("evidence") or {})),
        "real_records_with_pair_fields": sum(
            1 for r in hb + gov if all(k in r for k in ("improver_v1_sha256", "improver_v2_sha256"))),
        "heartbeat_criterion_improve": crit,
        "governance_event_counts": dict(collections.Counter(r.get("event") for r in gov)),
        "proposal_prediction_hits": [
            {"ts": r.get("ts"), "proposal_id": r.get("proposal_id"),
             "kind": r.get("kind"), "prediction_hit_rate": (r.get("sim") or {}).get("prediction_hit_rate"),
             "predictions_missed": (r.get("sim") or {}).get("predictions_missed"),
             "context_round": (r.get("evaluation_context") or {}).get("round")}
            for r in proposals],
        "meta_proposals": [
            {"ts": r.get("ts"), "night_key": r.get("night_key"),
             "fast_cycle_count": r.get("fast_cycle_count"), "stats": r.get("stats")}
            for r in metas],
        "defect_first_hand_sources": {
            p: {"sha256": sha256(ROOT / p), "exists": (ROOT / p).exists()}
            for p in defect_files},
        "source_code_sha256": {p: sha256(ROOT / p) for p in source_files},
        "initial_policy_sha256": H.POLICY_SHAS["strict_hl"],
        "bottom_line_sha256": H.bottom_line_digest(),
        "six_fields_ok": all(r.get(k) == v for r in hb + gov for k, v in EXPECTED.items() if k in r),
        "read_only": True,
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (A / (OUT.name + ".sha256")).write_text(
        sha256(OUT) + "  " + OUT.name + "\n", encoding="utf-8")
    print(json.dumps({
        "hb_rows": len(hb), "gov_rows": len(gov), "crit_rows": len(crit),
        "real_hl_events": out["real_hl_events"],
        "real_rsi_meta_contract_events": out["real_rsi_meta_contract_events"],
        "real_records_with_pair_fields": out["real_records_with_pair_fields"],
        "frozen_five": frozen, "baseline_sha256": sha256(OUT),
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
