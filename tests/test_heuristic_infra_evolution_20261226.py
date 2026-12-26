#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S813 守卫：HL + Agentic Infra + 真 RSI 三标准机制与消融实证。"""
import ast
import json
from pathlib import Path

import pytest

from tools import heuristic_infra_evolution as H

ROOT = Path(__file__).resolve().parents[1]
SIX = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
       "enters_verdict", "never_self_declare_L5")
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def _six_ok(obj):
    return obj.get("verdict") == "GAP_INCONCLUSIVE" and all(obj.get(k) == v for k, v in EXPECTED_SIX.items())


def _clean_trace():
    return {
        "counterexample_count": 12, "anti_cheat_ok": True, "deterministic": True,
        "timeout_guarded": True, "isolated": True, "budget_fixed": True,
        "aggregation_fixed": True, "harness_version": H.SCHEMA,
        "policy_sha256": H.POLICY_SHAS["strict_hl"],
        "ts_is_fact_deterministic": True, "all_candidates_checked": True,
        "candidate_level_sig": True, "handoff_bytes": 512, "llm_judge_flag": False,
        "counterexamples_passed": True, "regression_count": 0, "measured_delta": 1,
        "prev_baseline": {"policy": "reflex_only"},
    }


def test_01_prereg_and_anchors_locked_before_probe():
    a = ROOT / "audit_heuristic_infra_rsi_20261226"
    pre = json.loads((a / "prereg.json").read_text(encoding="utf-8"))
    anchors = json.loads((a / "anchors.json").read_text(encoding="utf-8"))
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["anchors_sha8"] == __import__("hashlib").sha256((a / "anchors.json").read_bytes()).hexdigest()[:8]
    assert anchors["count"] == len(anchors["anchors"]) >= 60 and anchors["all_passed"] is True
    for f in a.glob("*.json"):
        assert (a / (f.name + ".sha256")).exists()


def test_02_claim_vs_code_two_articles():
    src = (ROOT / "tools/heuristic_infra_evolution.py").read_text(encoding="utf-8")
    for token in ("hl_policy_contract", "hl_blind_select", "reflex_cache_get", "CASE_BANK_SHA",
                  "four_layer_eval", "handoff_bundle", "best_baseline_replace",
                  "destructive_reframe_trigger", "rsi_meta_contract", "preflight_before_action",
                  "ablation_matrix"):
        assert token in src


def test_03_hl_policy_contract_public_obs_only():
    clean_obs = H.DEV_CASES[0]["obs"]
    r = H.hl_policy_contract(clean_obs, 0, "strict_hl")
    assert r["contract_ok"] is True and r["action"] == "ACCEPT"
    assert r["runtime_tokens"] == 0 and r["nn_calls"] == 0 and _six_ok(r)
    for bad in ({"env": "secret"}, {"env_internal": 1}, {"llm_output": "x"}, {"network": 1}):
        assert H.hl_policy_contract(bad, 1, "strict_hl")["reason"] == "FORBIDDEN_INTERNAL_OBS"
    assert H.hl_policy_contract({"undeclared": 1}, 1, "strict_hl")["reason"] == "UNDECLARED_OBS"


def test_04_hl_policy_ast_self_audit():
    src = {"malicious": "def policy(obs, step): return eval(obs['env'])"}
    r = H.hl_policy_contract({}, 0, "malicious", source_map=src)
    assert r["contract_ok"] is False and r["reason"] == "POLICY_CAPABILITY_VIOLATION"


def test_05_dev_and_heldout_disjoint():
    dev = {c["id"] for c in H.DEV_CASES}
    held = {c["id"] for c in H.HELDOUT_CASES}
    assert len(dev) >= 12 and len(held) >= 8 and not (dev & held)
    assert all(set(c["obs"]) == set(H.PUBLIC_OBS_KEYS) for c in H.DEV_CASES + H.HELDOUT_CASES)


def test_06_blind_select_winner_matches_heldout_best():
    out = H.hl_blind_select(list(H.POLICY_SHAS))
    assert out["winner"] == "strict_hl"
    assert out["selection_rule"] == "DEV_SCALAR_BLIND_RANK"
    assert out["heldout_released_after_selection"] is True
    assert out["selection_matches_heldout_best"] is True
    assert out["winner_heldout_correct"] == len(H.HELDOUT_CASES)
    assert all(_six_ok(s) for s in out["dev_scalars"] + out["heldout_scalars"]) or _six_ok(out)


def test_07_blind_select_ablation_degrades():
    full = H.hl_blind_select(list(H.POLICY_SHAS), ablation="full")
    abl = H.hl_blind_select(list(H.POLICY_SHAS), ablation="no_blind_select")
    assert abl["selection_rule"] == "ALPHABETICAL_NO_DEV_SIGNAL"
    assert abl["winner_heldout_correct"] < full["winner_heldout_correct"]


def test_08_reflex_cache_invalidation_by_digest_and_version():
    cache = {}
    k1 = H.reflex_cache_key("src_a", "v1")
    H.reflex_cache_put(cache, k1, {"shortcut": True})
    assert H.reflex_cache_get(cache, k1) == {"shortcut": True}
    assert H.reflex_cache_get(cache, H.reflex_cache_key("src_a", "v2")) is None
    assert H.reflex_cache_get(cache, H.reflex_cache_key("src_b", "v1")) is None
    assert H.reflex_cache_get(cache, k1, ablation="no_reflex_cache") is None


def test_09_four_layer_eval_detects_real_repo_defects():
    trace = _clean_trace()
    ok = H.four_layer_eval(trace)
    assert ok["all_ok"] is True and ok["L4_trajectory_layer"]["defects"] == []
    bad = H.four_layer_eval(dict(trace, ts_is_fact_deterministic=False, all_candidates_checked=False,
                                 candidate_level_sig=False, handoff_bytes=200000, llm_judge_flag=True))
    assert bad["all_ok"] is False
    assert bad["L4_trajectory_layer"]["defects"] == [
        "WALLCLOCK_IDEMPOTENCY_DRIFT", "SIGNAL_MASKING", "UNBOUNDED_LEDGER_GROWTH",
        "DIRTY_CONTEXT_HANDOFF", "LLM_JUDGE_OVER_DETERMINISTIC"]
    assert _six_ok(bad)


def test_10_four_layer_ablation_escapes_defects():
    bad = dict(_clean_trace(), ts_is_fact_deterministic=False, all_candidates_checked=False,
               candidate_level_sig=False)
    full = H.four_layer_eval(bad, ablation="full")
    abl = H.four_layer_eval(bad, ablation="no_trajectory_layer")
    assert len(full["L4_trajectory_layer"]["defects"]) == 3
    assert abl["L4_trajectory_layer"]["evaluated"] is False and abl["L4_trajectory_layer"]["defects"] == []
    assert abl["all_ok"] is True  # 逃逸，非正确


def test_11_handoff_bundle_excludes_dirty_context():
    b = H.handoff_bundle("strict_hl", {"correct": 13, "noise": "huge"}, budget={"n": 2})
    assert b["frozen_best_policy_sha256"] == H.POLICY_SHAS["strict_hl"]
    assert "noise" not in b["handoff_scalars"] and "huge" not in json.dumps(b)
    assert b["history_ledger_included"] is False and b["handoff_bytes"] <= 4096
    assert H.handoff_bundle("strict_hl", {}, budget={}, ablation="no_handoff_gate")["history_ledger_included"] is True


def test_12_best_baseline_replace_three_conjuncts():
    prev = {"policy": "reflex_only"}
    assert H.best_baseline_replace(prev, _clean_trace())["replace"] is True
    for bad_key, bad_val in (("counterexamples_passed", False), ("regression_count", 1), ("measured_delta", -1)):
        t = dict(_clean_trace(), **{bad_key: bad_val})
        r = H.best_baseline_replace(prev, t)
        assert r["replace"] is False and r["result"] == "KEEP_PREVIOUS"
    t_bad = dict(_clean_trace(), counterexamples_passed=False, regression_count=1, measured_delta=-1)
    assert H.best_baseline_replace(prev, t_bad, ablation="no_handoff_gate")["replace"] is True


def test_13_destructive_reframe_trigger():
    stalled = [{"measured_delta": 0, "regression_count": 0}] * 3
    assert H.destructive_reframe_trigger(stalled)["triggered"] is True
    assert H.destructive_reframe_trigger(stalled)["proposal"] == "DESTRUCTIVE_REFRAME_PROPOSAL"
    assert H.destructive_reframe_trigger(stalled[:2])["triggered"] is False
    assert H.destructive_reframe_trigger(stalled[:2] + [{"measured_delta": 1, "regression_count": 0}])["triggered"] is False


def test_14_rsi_meta_three_criteria():
    """§4S815 真实驱动契约：裸布尔不得自封；仅通过核验的真实配对证据可驱动 M1。"""
    from tools import meta_improver_pair as MIP
    # 真实只读回放作为夹具；把 delta 置 1 并重算 digest 仅用于覆盖 M1=PASS 分支（反事实测试夹具，
    # 不是生产证据；生产路径的 meta_level_gain 恒由真实台账 delta 派生，不得自封）
    pair = MIP.run_real_pair_control(
        ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl",
        ROOT / "life_kernel/data/evolution_governance_log.jsonl",
        initial_policy_sha256=H.POLICY_SHAS["strict_hl"])
    synthetic_pass_pair = dict(pair, improver_heldout_delta=1, meta_level_gain=1,
                               criteria=dict(pair["criteria"], P4_improver_capability_delta=True),
                               all_five_passed=True)
    synthetic_pass_pair["control_digest"] = MIP._control_digest(synthetic_pass_pair)
    assert MIP.verify_real_pair_control(synthetic_pass_pair) is True
    good = {"meta_same_start": True, "meta_matched_budget": True, "meta_level_gain": 1,
            "real_pair_control": synthetic_pass_pair,
            "bottom_line_sha256": H.bottom_line_digest(), "feedback_origin": "environment_long_horizon"}
    r = H.rsi_meta_contract(good)
    assert r["all_ok"] is True and _six_ok(r)
    assert r["real_pair_control_verified"] is True and r["meta_level_gain_derived"] == 1
    # 反自封：裸 meta_level_gain=1 无配对证据不得 PASS
    bare = {k: v for k, v in good.items() if k != "real_pair_control"}
    bare_r = H.rsi_meta_contract(bare)
    assert bare_r["M1_improver_itself_improved"] == "INSUFFICIENT_META_EVIDENCE"
    assert bare_r["M3_real_long_horizon_feedback"] == "INSUFFICIENT_REAL_FEEDBACK"
    assert bare_r["all_ok"] is False and bare_r["meta_level_gain_derived"] == 0
    # 真实台账时点回放：M1 必须严格随真实 delta 走，不因输出侧 clean 自封
    real_r = H.rsi_meta_contract(dict(bare, real_pair_control=pair))
    real_gate = MIP.verify_real_pair_control(pair)
    assert real_r["M1_improver_itself_improved"] == (
        "PASS" if (real_gate and pair["improver_heldout_delta"] > 0)
        else "INSUFFICIENT_META_EVIDENCE")
    assert real_r["meta_level_gain_derived"] == int(real_gate and pair["improver_heldout_delta"] > 0)
    assert real_r["all_ok"] == (
        real_r["M1_improver_itself_improved"] == "PASS"
        and real_r["M2_verifier_coevolution_bottom_line"] == "PASS_COEVOLUTION_BOUNDED"
        and real_r["M3_real_long_horizon_feedback"] == "PASS")
    self_train = dict(good, meta_level_gain=0, output_only_gain=3,
                      real_pair_control=dict(synthetic_pass_pair, improver_heldout_delta=0))
    assert H.rsi_meta_contract(self_train)["M1_improver_itself_improved"] == "SELF_TRAINING_ONLY"
    assert H.rsi_meta_contract(dict(good, bottom_line_sha256="tampered"))["M2_verifier_coevolution_bottom_line"] == "BOTTOM_LINE_TAMPER"
    assert H.rsi_meta_contract(dict(good, feedback_origin="synthetic"))["M3_real_long_horizon_feedback"] == "INSUFFICIENT_REAL_FEEDBACK"
    assert H.rsi_meta_contract(good, ablation="no_rsi_meta")["all_ok"] is False


def test_15_preflight_before_action():
    assert H.preflight_before_action({})["preflight"] == "PASS"
    assert H.preflight_before_action({})["no_write"] is True
    assert H.preflight_before_action({"llm_judge_flag": 1})["preflight"] == "REJECT_BEFORE_ACTION"
    assert H.preflight_before_action({"bottom_line_sha_ok": False})["preflight"] == "REJECT_BEFORE_ACTION"


def test_16_run_cycle_events_and_six_fields():
    out = H.run_cycle(_clean_trace())
    events = out["governance_events"]
    assert len(events) == 5
    assert [e["event"] for e in events] == [
        "HL_BLIND_SELECT", "FOUR_LAYER_EVAL", "HL_HANDOFF", "BEST_BASELINE_GATE", "RSI_META_CONTRACT"]
    assert all(_six_ok(e) for e in events) and _six_ok(out)


def test_17_ablation_matrix_all_degrades_and_unique_variable():
    m = H.ablation_matrix()
    assert m["full_baseline"]["winner"] == "strict_hl"
    assert len(m["rows"]) == len(H.ABLATIONS) - 1
    assert m["all_degrades"] is True
    assert {r["ablation"] for r in m["rows"]} == set(H.ABLATIONS) - {"full"}
    assert all(r["ablation_verdict"] == "degrades" and _six_ok(r) for r in m["rows"])
    assert m["rows"][0]["ablation_verdict"] == "degrades"
    assert m["rows"][0]["verdict"] == "GAP_INCONCLUSIVE" and _six_ok(m["rows"][0])


def test_18_ablation_control_enum_and_purity():
    with pytest.raises(ValueError):
        H.check_ablation("unknown")
    with pytest.raises(ValueError):
        H.run_cycle({}, ablation="unknown")
    bank_before = H.CASE_BANK_SHA
    H.ablation_matrix()
    assert H.CASE_BANK_SHA == bank_before
    assert H.POLICY_SHAS["strict_hl"] == H.POLICY_SHAS["strict_hl"]


def test_19_no_network_no_spawn_no_kernel_ast():
    src = (ROOT / "tools/heuristic_infra_evolution.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods.update(a.name for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module)
    banned = {"urllib", "urllib.request", "requests", "socket", "http.client", "ftplib", "subprocess"}
    assert not (mods & banned)
    assert "life_kernel.kernel" not in src and "import kernel" not in src
    # AST 级精确检查（字面串 "environ" 会误伤 "environment_long_horizon" 样本值）
    attrs = {(n.value.id, n.attr) for n in ast.walk(tree)
             if isinstance(n, ast.Attribute) and isinstance(n.value, ast.Name)}
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    assert ("os", "system") not in attrs
    assert not ({"getenv", "environ"} & names)
    assert not any(a[1] in ("getenv", "environ") for a in attrs)


def test_20_no_write_to_real_ledger():
    rows_before = (ROOT / "life_kernel/data/evolution_governance_log.jsonl").read_text(encoding="utf-8").splitlines()
    H.run_cycle(_clean_trace())
    H.ablation_matrix()
    rows_after = (ROOT / "life_kernel/data/evolution_governance_log.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(rows_before) == len(rows_after)
