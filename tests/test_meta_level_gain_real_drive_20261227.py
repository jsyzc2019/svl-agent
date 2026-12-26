#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S815 守卫：meta_level_gain 真实驱动（①②③④）、反自封与 M2/M3 不变量。"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "audit_meta_level_gain_real_drive_20261227"
SIX = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
       "enters_verdict", "never_self_declare_L5")
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
HL_EVENTS = ("HL_BLIND_SELECT", "FOUR_LAYER_EVAL", "HL_HANDOFF",
             "BEST_BASELINE_GATE", "RSI_META_CONTRACT", "DESTRUCTIVE_REFRAME")


def _load(name):
    return json.loads((A / name).read_text(encoding="utf-8"))


def _rows(rel):
    return [json.loads(l) for l in (ROOT / rel).read_text(encoding="utf-8").splitlines() if l.strip()]


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def test_01_prereg_first_hand_and_anchors_locked():
    pre, base = _load("prereg.json"), _load("first_hand_baseline.json")
    r = _load("real_drive_result.json")
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["first_hand_baseline_sha256"] == _sha(A / "first_hand_baseline.json")
    assert r["prereg_sha256"] == _sha(A / "prereg.json")
    assert r["anchors_sha8"] == pre["anchors_sha8"]
    assert r["first_hand_baseline_sha256"] == _sha(A / "first_hand_baseline.json")
    assert pre["six_fields_boundary"] == EXPECTED_SIX
    assert pre["boundary"]["no_gate_compilation"] is True
    assert pre["boundary"]["no_verdict_flip"] is True
    assert pre["boundary"]["M2_bottom_line_immutable"] is True
    assert pre["boundary"]["M3_real_long_horizon_only"] is True
    assert base["real_hl_events"] == 0 and base["real_rsi_meta_contract_events"] == 0
    assert base["real_records_with_pair_fields"] == 0


def test_02_verify_audit_both_current_and_prior():
    from tools import evolution_cycle as E
    for d, expect_locked in ((A, 4), (ROOT / "audit_meta_level_gain_ablation_20261226", 3)):
        v = E.verify_audit(d)
        assert v["all_ok"] is True and v["bad_anchors"] == []
        assert v["locked_defect_evidence_count"] == expect_locked
    r = _load("real_drive_result.json")
    assert r["verify_audit"]["current"]["all_ok"] is True
    assert r["verify_audit"]["prior"]["all_ok"] is True
    # 已锁 prereg 与 anchors.json 一字未回改
    assert _sha(ROOT / "audit_meta_level_gain_ablation_20261226/prereg.json").startswith("1c3313f7")
    assert _sha(ROOT / "audit_meta_level_gain_ablation_20261226/anchors.json").startswith("28d054b0")


def test_03_step1_real_hl_event_stream_nonzero():
    r = _load("real_drive_result.json")
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    hb = _rows("life_kernel/data/heartbeat_evolution_log.jsonl")
    s1 = r["four_steps"]["1_real_hl_event_stream"]
    assert s1["ok"] is True
    assert s1["before_rsi_meta_contract_events"] == 0
    assert s1["before_hl_events"] == 0
    # §4S816 起真实台账继续 append-only 增长：快照为当时读数，实时值只增不减
    assert sum(1 for x in gov if x.get("event") == "RSI_META_CONTRACT") >= s1["after_rsi_meta_contract_events"] >= 1
    assert sum(1 for x in gov if x.get("event") in HL_EVENTS) >= s1["after_hl_events"] >= 1
    assert sum(1 for x in hb if "heuristic_infra" in (x.get("evidence") or {})) >= s1["after_heartbeat_with_heuristic_infra"] >= 1


def test_04_step2_pair_fields_independently_readable():
    from tools import meta_improver_pair as MIP
    pre, r = _load("prereg.json"), _load("real_drive_result.json")
    hb = _rows("life_kernel/data/heartbeat_evolution_log.jsonl")
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    pair_hb = [x for x in hb if all(k in x for k in pre["pair_fields_to_record_in_real_heartbeat"])]
    rsi_gov = [x for x in gov if x.get("event") == "RSI_META_CONTRACT"
               and all(k in x for k in pre["pair_fields_to_record_in_real_heartbeat"])]
    assert pair_hb and rsi_gov
    assert r["four_steps"]["2_pair_fields_in_real_heartbeat"]["ok"] is True
    last = pair_hb[-1]
    pair = last["real_pair_control"]
    assert MIP.verify_real_pair_control(pair) is True
    assert last["initial_policy_sha256"] == pair["initial_policy_sha256"]
    assert last["improver_v1_sha256"] == MIP.IMPROVER_V1_SHA256
    assert last["improver_v2_sha256"] == MIP.IMPROVER_V2_SHA256
    assert last["budget_json"] == MIP.BUDGET_JSON
    assert last["feedback_origin"] == "real_night"
    assert last["night_key"] == last["slot"]["night_key"]
    assert rsi_gov[-1]["real_pair_control"]["control_digest"] == pair["control_digest"]
    assert rsi_gov[-1]["improver_heldout_delta"] == pair["improver_heldout_delta"]


def test_05_step3_meta_gain_derived_not_self_declared():
    from tools import heuristic_infra_evolution as H
    from tools import meta_improver_pair as MIP
    hb = _rows("life_kernel/data/heartbeat_evolution_log.jsonl")
    last = [x for x in hb if "real_pair_control" in x][-1]
    pair = last["real_pair_control"]
    ok = MIP.verify_real_pair_control(pair)
    assert last["meta_level_gain"] == int(ok and pair["improver_heldout_delta"] > 0)
    r = H.rsi_meta_contract({"meta_same_start": True, "meta_matched_budget": True,
                             "bottom_line_sha256": H.bottom_line_digest(),
                             "feedback_origin": "real_night",
                             "real_pair_control": pair})
    assert r["meta_level_gain_derived"] == last["meta_level_gain"]
    assert r["real_pair_control_verified"] is ok
    # 裸布尔与篡改证据均不得驱动 M1
    assert H.rsi_meta_contract({"meta_same_start": True, "meta_matched_budget": True,
                                "meta_level_gain": 1, "output_only_gain": 5,
                                "bottom_line_sha256": H.bottom_line_digest(),
                                "feedback_origin": "real_night"})["M1_improver_itself_improved"] == "SELF_TRAINING_ONLY"
    for key, val in (("control_digest", "0" * 64), ("improver_v2_sha256", "f" * 64),
                     ("improver_heldout_delta", 99), ("synthetic_case_bank_used", True)):
        bad = dict(pair, **{key: val})
        assert MIP.verify_real_pair_control(bad) is False


def test_06_step4_M2_M3_invariants():
    from tools import heuristic_infra_evolution as H
    last = [x for x in _rows("life_kernel/data/heartbeat_evolution_log.jsonl")
            if "real_pair_control" in x][-1]
    pair = last["real_pair_control"]
    good = {"meta_same_start": True, "meta_matched_budget": True,
            "bottom_line_sha256": H.bottom_line_digest(),
            "feedback_origin": "real_night", "real_pair_control": pair}
    r = H.rsi_meta_contract(good)
    assert r["M2_verifier_coevolution_bottom_line"] == "PASS_COEVOLUTION_BOUNDED"
    assert r["M3_real_long_horizon_feedback"] == "PASS"
    assert r["bottom_line_sha256"] == H.bottom_line_digest()
    assert H.rsi_meta_contract(dict(good, bottom_line_sha256="tampered"))[
        "M2_verifier_coevolution_bottom_line"] == "BOTTOM_LINE_TAMPER"
    assert H.rsi_meta_contract(dict(good, feedback_origin="synthetic"))[
        "M3_real_long_horizon_feedback"] == "INSUFFICIENT_REAL_FEEDBACK"
    assert pair["synthetic_case_bank_used"] is False
    assert pair["self_reported_clean_used"] is False


def test_07_real_pair_control_p1_to_p5_and_replay():
    from tools import heuristic_infra_evolution as H
    from tools import meta_improver_pair as MIP
    hb_path = ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"
    gov_path = ROOT / "life_kernel/data/evolution_governance_log.jsonl"
    pair = MIP.run_real_pair_control(hb_path, gov_path,
                                     initial_policy_sha256=H.POLICY_SHAS["strict_hl"])
    assert all(pair["criteria"].values()) is True
    assert pair["improver_heldout_delta"] > 0
    assert pair["dev_pairs"] and pair["heldout_pairs"]
    assert pair["dev_pairs"][0]["input_night_key"] < pair["heldout_pairs"][0]["label_night_key"]
    assert pair["control_digest"] == MIP._control_digest(pair)
    assert pair["criteria"]["P1_same_start"] is True


def test_08_heuristic_infra_posture_real_drive():
    from tools import evolution_cycle as E
    p = E.heuristic_infra_posture()
    assert p["all_ok"] is True
    assert p["six_field_violations"] == []
    assert p["ablation_conclusion_leak"] == []
    assert p["real_drive_violations"] == []
    assert p["rsi_meta_contract_events"] >= 1
    assert p["real_pair_control_verified_events"] >= 1


def test_09_result_four_steps_and_honesty_boundary():
    r = _load("real_drive_result.json")
    assert all(s["ok"] for s in r["four_steps"].values())
    assert r["M1"] == "PASS" and r["M2"] == "PASS_COEVOLUTION_BOUNDED" and r["M3"] == "PASS"
    assert r["all_ok"] is True
    assert r["real_pair_control"]["improver_heldout_delta"] == 1
    assert r["six_fields_ok"] is True and r["verdict"] == "GAP_INCONCLUSIVE"
    assert len(r["honesty_boundary"]) >= 4
    assert "统计效力弱" in "".join(r["honesty_boundary"])
    assert r["heuristic_infra_posture"]["all_ok"] is True


def test_10_frozen_five_and_kernel_no_network_no_spawn():
    r = _load("real_drive_result.json")
    frozen = r["frozen_five"]
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    for rel, expect in frozen.items():
        if rel == "SESSION_HANDOFF.md:1-2400":
            got = hashlib.sha256(b"".join(
                (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(True)[:2400])).hexdigest()[:8]
        else:
            got = sha8(rel)
        assert got == expect
    # 纯计算/配对模块不得含网络与凭证读取；心跳模块允许 allowlist 内只读 GET，
    # 但所有模块均不得 spawn 进程（AST 级精确检查，避免字面串误伤）
    for rel in ("tools/heuristic_infra_evolution.py", "tools/meta_improver_pair.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        for bad in ("urllib", "requests", "socket", "ftplib", "getenv"):
            assert bad not in src, f"{rel} 不得含 {bad}"
    for rel in ("tools/heuristic_infra_evolution.py", "tools/heartbeat_evolution.py",
                "tools/meta_improver_pair.py", "tools/evolution_cycle.py"):
        tree = ast.parse((ROOT / rel).read_text(encoding="utf-8"))
        for n in ast.walk(tree):
            if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name):
                assert not (n.value.id == "subprocess" and n.attr == "Popen")
                assert not (n.value.id == "os" and n.attr == "system")


def test_11_sidecar_coverage():
    for f in sorted(A.glob("*.json")) + sorted(A.glob("*.py")):
        sid = f.with_name(f.name + ".sha256")
        assert sid.exists() and sid.read_text().split()[0] == _sha(f)
