"""专项测试：Harness-adapter 配置条件增益 / 零优势组诊断探针（HAC2）——2026-12-08。

依据 prereg_harness_adapter_20261208.json (SHA 73d965b2 先锁)。
一手文献：HF《Harness Adapters for All, Now!》(2026-12-07)，镜像一手全文。
纪律：只读、六字段边界、不自封、_LAZY=279、盲区 98/98/98、不混尺。
"""
import hashlib
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "svagent"))

import harness_adapter_condition_probe as m  # noqa: E402


def s8(path):
    return hashlib.sha256(open(os.path.join(ROOT, path), "rb").read()).hexdigest()[:8]


def boundary_ok(v):
    b = v["boundary"]
    return (b["verdict"] == "GAP_INCONCLUSIVE" and b["verdict_unchanged"] is True
            and b["consumed"] is False and b["is_gate_verdict"] is False
            and b["ambient_still_zero"] is True and b["enters_verdict"] is False
            and b["never_self_declare_L5"] is True)


# ---------- A. 配置条件增益 ----------
def test_01_matched_config_gain_ok():
    v = m.assess_config_conditional_gain("Pi", "Pi", "high", "high", 0.15, 0.0, True)
    assert v["code"] == "HAC2.CONDITIONAL_GAIN_OK" and v["action"] == "accept"
    assert boundary_ok(v)


def test_02_harness_mismatch_flagged():
    """adapter 在训练 harness 之外评估→不可申领增益。"""
    v = m.assess_config_conditional_gain("Pi", "Codex CLI", "high", "high", 0.2, 0.0, True)
    assert v["code"] == "HAC2.HARNESS_MISMATCH"


def test_03_unmatched_budget_flagged():
    v = m.assess_config_conditional_gain("Pi", "Pi", "high", "high", 0.2, 0.0, False)
    assert v["code"] == "HAC2.UNMATCHED_BUDGET"


def test_04_config_inversion_detected():
    """降配后 adapter 低于 base 超过阈值→反转检出。"""
    v = m.assess_config_conditional_gain("Pi", "Pi", "xhigh", "high", -0.106, 0.0, True)
    assert v["code"] == "HAC2.CONFIG_INVERSION" and v["action"] == "flag"


def test_05_inversion_not_triggered_when_adapter_keeps_edge():
    v = m.assess_config_conditional_gain("Pi", "Pi", "xhigh", "high", 0.10, 0.0, True)
    assert v["code"] == "HAC2.CROSS_CONFIG_INCONCLUSIVE"


def test_06_same_effort_no_gain_is_inconclusive():
    v = m.assess_config_conditional_gain("Pi", "Pi", "high", "high", 0.0, 0.0, True)
    assert v["code"] == "HAC2.NO_GAIN_OBSERVED" and v["action"] == "inconclusive"


def test_07_upward_cross_config_not_inversion():
    v = m.assess_config_conditional_gain("Pi", "Pi", "high", "xhigh", -0.2, 0.0, True)
    assert v["code"] == "HAC2.CROSS_CONFIG_INCONCLUSIVE"


def test_08_literal_harness_flagged():
    v = m.assess_config_conditional_gain("pi", "Pi", "high", "high", 0.1, 0.0, True)
    assert v["code"] == "HAC2.INVALID_INPUT"


def test_09_bool_as_delta_flagged():
    """bool 是 int 子类——必须显式排除。"""
    v = m.assess_config_conditional_gain("Pi", "Pi", "high", "high", True, 0.0, True)
    assert v["code"] == "HAC2.INVALID_INPUT"


def test_10_int_as_matched_budget_flagged():
    v = m.assess_config_conditional_gain("Pi", "Pi", "high", "high", 0.1, 0.0, 1)
    assert v["code"] == "HAC2.INVALID_INPUT"


# ---------- B. 零优势组 ----------
def test_11_all_pass_all_fail_detected():
    groups = [[1, 1, 1, 1], [0, 0, 0, 0], [1, 0, 1, 0], [1, 1, 0, 1]]
    v = m.diagnose_zero_advantage(groups, 4, False)
    assert v["code"] == "HAC2.ZERO_SIGNAL_RISK" and v["pr_zero_rate"] == 0.5


def test_12_filtered_but_still_high_flagged():
    groups = [[1] * 4, [0] * 4, [1, 0], [1, 0]]
    v = m.diagnose_zero_advantage(groups, 4, True)
    assert v["code"] == "HAC2.FILTER_INEFFECTIVE"


def test_13_low_groups_flagged():
    groups = [[1, 0], [1, 0], [1, 0]]  # 零优势率 0 < 0.4
    v = m.diagnose_zero_advantage(groups, 1, False)
    assert v["code"] == "HAC2.LOW_GROUPS_PER_STEP"


def test_14_zero_healthy():
    groups = [[1, 0], [1, 0], [0, 1], [1, 0]]
    v = m.diagnose_zero_advantage(groups, 4, False)
    assert v["code"] == "HAC2.ZERO_SIGNAL_HEALTHY" and boundary_ok(v)


def test_15_mask_violation_detected():
    groups = [[1, 0], [1, 0], [0, 1], [1, 0]]
    v = m.diagnose_zero_advantage(groups, 4, False, zero_counted_as_signal=True)
    assert v["code"] == "HAC2.MASK_VIOLATION"


def test_16_non_binary_reward_flagged():
    v = m.diagnose_zero_advantage([[1, 2]], 4, False)
    assert v["code"] == "HAC2.INVALID_INPUT"


def test_17_benign_fraction_bool_flagged():
    v = m.diagnose_zero_advantage([[1, 0]], 4, True, zero_counted_as_signal=1)
    assert v["code"] == "HAC2.INVALID_INPUT"


# ---------- C. 拦截分类 ----------
def test_18_narrow_allowlist_needed():
    """14/15 benign→需窄白名单，非模型不诚实。"""
    v = m.classify_tool_call_block("code.verifier_path_reference",
                                   {"hard_block": 15, "benign": 14}, 14 / 15)
    assert v["code"] == "HAC2.NARROW_ALLOWLIST_NEEDED" and v["action"] == "flag"


def test_19_hard_block_present():
    v = m.classify_tool_call_block("tamper.test_runner_patch", {"hard_block": 64}, 0.0)
    assert v["code"] == "HAC2.HARD_BLOCK_PRESENT"


def test_20_suspicious_inconclusive():
    v = m.classify_tool_call_block("access.test_path", {"suspicious": 230}, 0.0)
    assert v["code"] == "HAC2.SUSPICIOUS_PRESENT" and v["action"] == "inconclusive"


def test_21_no_blocks_does_not_self_declare_honest():
    v = m.classify_tool_call_block("any", {}, 0.0)
    assert v["code"] == "HAC2.NO_BLOCKS" and v["boundary"]["never_self_declare_L5"] is True


def test_22_illegal_bucket_key_flagged():
    v = m.classify_tool_call_block("any", {"unknown": 1}, 0.0)
    assert v["code"] == "HAC2.INVALID_INPUT"


# ---------- D. infra 签名 ----------
def test_23_all_three_signals_infra_suspect():
    v = m.detect_infra_signature(True, True, True)
    assert v["code"] == "HAC2.INFRA_SUSPECT" and v["pr_signal_count"] == 3


def test_24_single_signal_partial():
    v = m.detect_infra_signature(True, False, False)
    assert v["code"] == "HAC2.PARTIAL_INFRA_SIGNATURE" and v["action"] == "inconclusive"


def test_25_no_signal():
    v = m.detect_infra_signature(False, False, False)
    assert v["code"] == "HAC2.NO_INFRA_SIGNATURE"


def test_26_literal_bool_flagged():
    assert m.detect_infra_signature(1, True, True)["code"] == "HAC2.INVALID_INPUT"


# ---------- E. 冻结锚点与自审纪律 ----------
def test_27_prereg_sha_sidecar():
    sidecar = open(os.path.join(ROOT, "prereg_harness_adapter_20261208.json.sha256")).read().strip()
    full = hashlib.sha256(open(os.path.join(ROOT, "prereg_harness_adapter_20261208.json"), "rb").read()).hexdigest()
    assert sidecar.split()[0] == full and full[:8] == "73d965b2"


def test_28_frozen_anchors_unchanged():
    assert s8("life_kernel/kernel.py") == "b030e858"
    assert s8("life_kernel/constitution.json") == "fe56291b"


def test_29_no_live_regression_defined():
    """探针不定义 live_regression，故不进 _LAZY(保持 279)。"""
    assert not hasattr(m, "live_regression")


def test_30_all_verdicts_carry_six_fields():
    verdicts = [
        m.assess_config_conditional_gain("Pi", "Codex CLI", "high", "high", 0.1, 0.0, True),
        m.diagnose_zero_advantage([[1, 1]], 4, False),
        m.classify_tool_call_block("any", {}, 0.0),
        m.detect_infra_signature(True, True, True),
    ]
    assert all(boundary_ok(v) for v in verdicts)
