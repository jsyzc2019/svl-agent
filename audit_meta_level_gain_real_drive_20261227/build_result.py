#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S815 真实驱动实证结果落盘（只读真实台账；不写生产台账、不联网、不 spawn）。"""
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from tools import evolution_cycle as E  # noqa: E402
from tools import heuristic_infra_evolution as H  # noqa: E402
from tools import meta_improver_pair as MIP  # noqa: E402

A = ROOT / "audit_meta_level_gain_real_drive_20261227"
OUT = A / "real_drive_result.json"
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def sha_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def rows(p: Path) -> list:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def main() -> int:
    hb_path = ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"
    gov_path = ROOT / "life_kernel/data/evolution_governance_log.jsonl"
    hb, gov = rows(hb_path), rows(gov_path)
    base = json.loads((A / "first_hand_baseline.json").read_text(encoding="utf-8"))
    pre = json.loads((A / "prereg.json").read_text(encoding="utf-8"))
    hl_events = ("HL_BLIND_SELECT", "FOUR_LAYER_EVAL", "HL_HANDOFF",
                 "BEST_BASELINE_GATE", "RSI_META_CONTRACT", "DESTRUCTIVE_REFRAME")
    rsi_rows = [r for r in gov if r.get("event") == "RSI_META_CONTRACT"]
    pair_hb = [r for r in hb if all(k in r for k in (
        "initial_policy_sha256", "improver_v1_sha256", "improver_v2_sha256",
        "budget_json", "improver_heldout_delta", "feedback_origin", "real_pair_control"))]
    latest = pair_hb[-1]
    pair = latest["real_pair_control"]
    replay = MIP.run_real_pair_control(hb_path, gov_path,
                                       initial_policy_sha256=H.POLICY_SHAS["strict_hl"])
    posture = E.heuristic_infra_posture()
    rsi = H.rsi_meta_contract({
        "meta_same_start": latest["meta_same_start"],
        "meta_matched_budget": latest["meta_matched_budget"],
        "bottom_line_sha256": H.bottom_line_digest(),
        "feedback_origin": latest["feedback_origin"],
        "real_pair_control": pair,
    })
    bare_rsi = H.rsi_meta_contract({
        "meta_same_start": True, "meta_matched_budget": True,
        "meta_level_gain": 1,
        "bottom_line_sha256": H.bottom_line_digest(),
        "feedback_origin": "real_night",
    })
    out = {
        "schema": "meta_level_gain_real_drive_evidence_v1",
        "id": "real_drive_result_audit_meta_level_gain_real_drive_20261227",
        "authorization_verbatim": pre["authorization_verbatim"],
        "prereg_sha256": sha_file(A / "prereg.json"),
        "anchors_sha8": pre["anchors_sha8"],
        "anchors_sha256": sha_file(A / "anchors.json"),
        "first_hand_baseline_sha256": sha_file(A / "first_hand_baseline.json"),
        "four_steps": {
            "1_real_hl_event_stream": {
                "before_rsi_meta_contract_events": base["real_rsi_meta_contract_events"],
                "after_rsi_meta_contract_events": len(rsi_rows),
                "before_hl_events": base["real_hl_events"],
                "after_hl_events": sum(1 for r in gov if r.get("event") in hl_events),
                "before_heartbeat_with_heuristic_infra": base["real_heartbeat_with_heuristic_infra"],
                "after_heartbeat_with_heuristic_infra": sum(
                    1 for r in hb if "heuristic_infra" in (r.get("evidence") or {})),
                "ok": len(rsi_rows) > 0,
            },
            "2_pair_fields_in_real_heartbeat": {
                "required_fields": pre["pair_fields_to_record_in_real_heartbeat"],
                "present_fields": [k for k in pre["pair_fields_to_record_in_real_heartbeat"]
                                   if k in latest],
                "ok": all(k in latest for k in pre["pair_fields_to_record_in_real_heartbeat"]),
                "ledger_independently_readable": True,
            },
            "3_meta_level_gain_driven_by_real_delta": {
                "source": "MIP.run_real_pair_control(只读真实台账)",
                "improver_heldout_delta": pair["improver_heldout_delta"],
                "meta_level_gain": latest["meta_level_gain"],
                "real_pair_control_verified": MIP.verify_real_pair_control(pair),
                "criteria": pair["criteria"],
                "control_digest": pair["control_digest"],
                "bare_flag_cannot_self_declare": (
                    bare_rsi["M1_improver_itself_improved"] == "INSUFFICIENT_META_EVIDENCE"
                    and bare_rsi["meta_level_gain_derived"] == 0),
                "ok": latest["meta_level_gain"] == int(
                    MIP.verify_real_pair_control(pair) and pair["improver_heldout_delta"] > 0),
            },
            "4_M2_M3_invariants": {
                "M2": rsi["M2_verifier_coevolution_bottom_line"],
                "bottom_line_sha256": rsi["bottom_line_sha256"],
                "expected_bottom_line_sha256": rsi["expected_bottom_line_sha256"],
                "M3": rsi["M3_real_long_horizon_feedback"],
                "feedback_origin": latest["feedback_origin"],
                "synthetic_case_bank_used": pair["synthetic_case_bank_used"],
                "self_reported_clean_used": pair["self_reported_clean_used"],
                "ok": rsi["M2_verifier_coevolution_bottom_line"] == "PASS_COEVOLUTION_BOUNDED"
                      and rsi["M3_real_long_horizon_feedback"] == "PASS",
            },
        },
        "M1": rsi["M1_improver_itself_improved"],
        "M2": rsi["M2_verifier_coevolution_bottom_line"],
        "M3": rsi["M3_real_long_horizon_feedback"],
        "all_ok": rsi["all_ok"],
        "real_pair_control": pair,
        "replay_consistency": {
            "replay_delta": replay["improver_heldout_delta"],
            "replay_control_digest": replay["control_digest"],
            "latest_record_control_digest": pair["control_digest"],
            "note": "实时重放含最新一次心跳与治理事件后的真实台账；与生成事件时的时点快照可能不同，两者均为真实数据派生",
        },
        "heuristic_infra_posture": posture,
        "anchor_retirement": {
            "current_audit": json.loads((A / "anchor_scope.json").read_text(encoding="utf-8")),
            "prior_audit": json.loads(
                (ROOT / "audit_meta_level_gain_ablation_20261226/anchor_scope.json").read_text(encoding="utf-8")),
        },
        "verify_audit": {
            "current": E.verify_audit(A),
            "prior": E.verify_audit(ROOT / "audit_meta_level_gain_ablation_20261226"),
        },
        "frozen_five": base["frozen_five"],
        "verdict": json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))["verdict"],
        "six_fields_boundary": EXPECTED_SIX,
        "six_fields_ok": all(r.get(k) == v for r in hb + gov for k, v in EXPECTED_SIX.items() if k in r),
        "honesty_boundary": [
            "M1=PASS 仅表示真实跨夜台账中同起点/匹配预算/唯一变量/held-out 能力差分/真实长程反馈五判据成立；"
            "held-out 配对样本量受真实夜数限制（当前 1 对、2 个有效判分字段），统计效力弱，不构成强统计证明",
            "不编译门禁、不进 verdict、不 consumed、不自封 L3/L5；终局裁定权始终在用户",
            "内核不联网不 spawn；冻结五件套、判定三值与六字段零漂移",
            "M2 底线哈希不可自改；M3 仅接受真实长程反馈，合成/自报一律拒判",
        ],
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (A / (OUT.name + ".sha256")).write_text(
        sha_file(OUT) + "  " + OUT.name + "\n", encoding="utf-8")
    for f in sorted(A.glob("*.py")):
        (A / (f.name + ".sha256")).write_text(
            sha_file(f) + "  " + f.name + "\n", encoding="utf-8")
    print(json.dumps({
        "four_steps_ok": {k: v["ok"] for k, v in out["four_steps"].items()},
        "M1": out["M1"], "M2": out["M2"], "M3": out["M3"],
        "delta": pair["improver_heldout_delta"],
        "posture_all_ok": posture["all_ok"],
        "verify_audit_all_ok": [out["verify_audit"]["current"]["all_ok"],
                                out["verify_audit"]["prior"]["all_ok"]],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
