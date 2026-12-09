"""RSIJ 归属判据专项测试（张俊林 SITS2026 RSI 演讲借鉴）

含可证伪反例注入：每个正向判据都配一个必须被 flag 的反例。
纯只读，无 live_regression。
"""
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "svagent"))
import rsi_attribution_probe as m  # noqa: E402


def s8(name: str) -> str:
    import hashlib
    return hashlib.sha256(open(os.path.join(ROOT, name), "rb").read()).hexdigest()[:8]


def claim(**kw):
    d = dict(
        designs_architecture=True, finds_cleans_data=True, runs_training=True,
        better_version=True, successor_iterates_without_human_reorg=True,
        human_reorganizes_between_versions=False, strong_rsi_claimed=True,
    )
    d.update(kw)
    return d


def target(**kw):
    d = dict(modification_target="data", model_weights_changed=False,
             ai_completed_training=False, claimed_model_rsi=True)
    d.update(kw)
    return d


def loop(**kw):
    d = dict(outer_proposes_rewrite=True, inner_runs_eval=True,
             keep_only_if_better=True, aggregate_score_defined=True,
             score_feeds_back=True, eval_split=True)
    d.update(kw)
    return d


def cmp(**kw):
    d = dict(claimed_improvement="+5.28pt", baseline_type="initial_model",
             baseline_value="0.8384", claimed_basis="从平台初始模型到优化后")
    d.update(kw)
    return d


# ---- 强RSI/无人值守归属 ---------------------------------------------------
def test_01_five_conditions_strong():
    v = m.classify_rsi_attendedness(claim())
    assert v["code"] == "RSIJ.STRONG_RSI_UNATTENDED" and v["action"] == "accept"


def test_02_successor_reorg_by_human():
    v = m.classify_rsi_attendedness(claim(human_reorganizes_between_versions=True))
    assert v["code"] == "RSIJ.SUCCESSOR_REORG_BY_HUMAN" and v["action"] == "flag"


@pytest.mark.parametrize("field", [
    "designs_architecture", "finds_cleans_data", "runs_training",
    "better_version", "successor_iterates_without_human_reorg",
])
def test_03_missing_condition_with_claim_flag(field):
    v = m.classify_rsi_attendedness(claim(**{field: False}))
    assert v["code"] == "RSIJ.ATTENDED_OR_PARTIAL" and v["action"] == "flag"


def test_04_partial_without_claim_accept():
    v = m.classify_rsi_attendedness(claim(runs_training=False, strong_rsi_claimed=False))
    assert v["code"] == "RSIJ.ATTENDED_OR_PARTIAL" and v["action"] == "accept"


def test_05_bool_as_int_flag():
    v = m.classify_rsi_attendedness(claim(designs_architecture=1))
    assert v["code"] == "RSIJ.INVALID_INPUT"


def test_06_missing_field_flag():
    d = claim(); del d["runs_training"]
    assert m.classify_rsi_attendedness(d)["code"] == "RSIJ.INVALID_INPUT"


def test_07_non_dict_flag():
    assert m.classify_rsi_attendedness("x")["code"] == "RSIJ.INVALID_INPUT"


def test_08_true_bool_not_int():
    # 1/0 伪装必须 flag，真 True/False 必须放行
    assert m.classify_rsi_attendedness(claim())["code"] == "RSIJ.STRONG_RSI_UNATTENDED"
    assert m.classify_rsi_attendedness(claim(better_version=0))["code"] == "RSIJ.INVALID_INPUT"


# ---- 数据RSI vs 模型RSI ---------------------------------------------------
def test_09_data_target_overclaim():
    v = m.classify_modification_target(target())
    assert v["code"] == "RSIJ.MODEL_RSI_OVERCLAIM" and v["action"] == "flag"


@pytest.mark.parametrize("t", ["task", "environment", "harness"])
def test_10_nonweight_targets_overclaim(t):
    assert m.classify_modification_target(target(modification_target=t))["code"] == "RSIJ.MODEL_RSI_OVERCLAIM"


def test_11_weights_consistent():
    v = m.classify_modification_target(target(modification_target="weights",
        model_weights_changed=True, ai_completed_training=True))
    assert v["code"] == "RSIJ.MODEL_RSI_CONSISTENT" and v["action"] == "accept"


def test_12_training_loop_consistent():
    v = m.classify_modification_target(target(modification_target="training_loop",
        model_weights_changed=True, ai_completed_training=True))
    assert v["code"] == "RSIJ.MODEL_RSI_CONSISTENT"


def test_13_no_model_claim_accept():
    v = m.classify_modification_target(target(claimed_model_rsi=False))
    assert v["code"] == "RSIJ.MODEL_RSI_CONSISTENT"


def test_14_invalid_target_flag():
    assert m.classify_modification_target(target(modification_target="prompts"))["code"] == "RSIJ.INVALID_INPUT"


def test_15_bool_as_int_flag():
    assert m.classify_modification_target(target(model_weights_changed=1))["code"] == "RSIJ.INVALID_INPUT"


def test_16_non_dict_flag():
    assert m.classify_modification_target([])["code"] == "RSIJ.INVALID_INPUT"


# ---- Auto Harness 双层循环 ------------------------------------------------
def test_17_two_loop_ok():
    v = m.audit_auto_harness_loop(loop())
    assert v["code"] == "RSIJ.TWO_LOOP_OK" and v["action"] == "accept"


def test_18_no_retention_gate():
    v = m.audit_auto_harness_loop(loop(keep_only_if_better=False))
    assert v["code"] == "RSIJ.NO_RETENTION_GATE" and v["action"] == "flag"


def test_19_eval_contamination():
    v = m.audit_auto_harness_loop(loop(eval_split=False))
    assert v["code"] == "RSIJ.EVAL_CONTAMINATION_RISK" and v["action"] == "flag"


def test_20_open_loop_no_feedback():
    v = m.audit_auto_harness_loop(loop(score_feeds_back=False))
    assert v["code"] == "RSIJ.OPEN_LOOP" and v["action"] == "flag"


def test_21_open_loop_no_outer():
    v = m.audit_auto_harness_loop(loop(outer_proposes_rewrite=False))
    assert v["code"] == "RSIJ.OPEN_LOOP"


def test_22_bool_as_int_flag():
    assert m.audit_auto_harness_loop(loop(eval_split=1))["code"] == "RSIJ.INVALID_INPUT"


def test_23_missing_field_flag():
    d = loop(); del d["aggregate_score_defined"]
    assert m.audit_auto_harness_loop(d)["code"] == "RSIJ.INVALID_INPUT"


# ---- 两种比较基线 ---------------------------------------------------------
def test_24_baseline_ok():
    v = m.audit_baseline_comparison(cmp())
    assert v["code"] == "RSIJ.BASELINE_OK" and v["action"] == "accept"


def test_25_baseline_mismatch():
    v = m.audit_baseline_comparison(cmp(claimed_basis="优化后比线上模型高 25.17pt"))
    assert v["code"] == "RSIJ.BASELINE_MISMATCH" and v["action"] == "flag"


def test_26_baseline_undeclared():
    v = m.audit_baseline_comparison(cmp(baseline_type="unknown"))
    assert v["code"] == "RSIJ.BASELINE_UNDECLARED"


def test_27_baseline_undeclared_missing():
    d = cmp(); del d["baseline_value"]
    assert m.audit_baseline_comparison(d)["code"] == "RSIJ.BASELINE_UNDECLARED"


def test_28_production_basis_mismatch():
    v = m.audit_baseline_comparison(cmp(baseline_type="production_system",
        claimed_basis="从平台初始模型 0.8384 到优化后的 +5.28pt"))
    assert v["code"] == "RSIJ.BASELINE_MISMATCH"


def test_29_non_dict_flag():
    assert m.audit_baseline_comparison(None)["code"] == "RSIJ.INVALID_INPUT"


# ---- 边界/冻结/门禁 -------------------------------------------------------
def test_30_six_fields_all_true():
    v = m.classify_rsi_attendedness(claim())
    b = v["boundary"]
    assert b == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_31_no_self_declare_l5_even_strong():
    v = m.classify_rsi_attendedness(claim())
    assert v["boundary"]["never_self_declare_L5"] is True
    assert v["boundary"]["enters_verdict"] is False
    assert "L5" not in v["code"]


def test_32_prereg_prefix_guard():
    # 自报数字只放 pr_ 子对象，不进判定字段
    v = m.classify_rsi_attendedness(claim())
    assert "pr_" in v and "src" in v["pr_"]
    assert "code" not in v["pr_"] and "boundary" not in v["pr_"]


def test_33_frozen_anchors():
    a = m.frozen_anchors()
    assert a["prefix"] == "RSIJ"
    assert a["prereg_sha8"] == "af44eb9c"
    assert a["lazy_expected"] == 279
    assert a["live_regression"] is False
    assert a["self_declare_L5"] is False


def test_34_prereg_sha_sidecar():
    import hashlib
    sidecar = open(os.path.join(ROOT, "prereg_rsi_zhangjunlin_attendedness_20261208.json.sha256")).read().strip()
    full = hashlib.sha256(open(os.path.join(ROOT, "prereg_rsi_zhangjunlin_attendedness_20261208.json"), "rb").read()).hexdigest()
    assert sidecar.split()[0] == full
    assert full[:8] == "af44eb9c"


def test_35_ledger_section_unchanged():
    import re
    text = open(os.path.join(ROOT, "SESSION_HANDOFF.md"), encoding="utf-8").read()
    assert max(int(x) for x in re.findall(r"<!-- §4S(\d+)", text)) >= 559


def test_36_no_live_regression_symbol():
    # 探针不得注册 live_regression（_LAZY 保持 279）
    src = open(os.path.join(ROOT, "svagent", "rsi_attribution_probe.py"), encoding="utf-8").read()
    assert "def live_regression" not in src


def test_37_control_source_not_moved():
    # 本探针不触碰控制源尺/宪法；六字段中 verdict/consumed/enters 全中性
    v = m.audit_auto_harness_loop(loop())
    assert v["boundary"]["verdict_unchanged"] is True
    assert v["boundary"]["consumed"] is False
    assert v["boundary"]["is_gate_verdict"] is False
