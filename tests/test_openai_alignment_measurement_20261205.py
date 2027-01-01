"""《OpenAI 如何衡量模型对齐》一手精研后代码化缺项的反向用例(2026-12-05)。

一手溯源链：微信AINLP译文→OpenAI官方《How we measure alignment》(2026-12-03)
→Hsu&Arnesen《Eval-production behavior gaps...eval-awareness》(2026-11-03)
→《Our framework for reporting model misalignment》(2026-09-16)+告警抑制案例
→《Predicting model behavior...by simulating deployment》(2026-06-16)→GPT-6.2系统卡。
严格去重后三个真空缺：
- EOI eval_objective_isolation：general vs specific目标意识分离/中性提示不改行为/
  正确错误目标提示反向/相对信号保留但绝对分不外推；
- SSM safeguard_scope_misread：指令scope限定/委托链子agent否决保留/防护削弱如实披露/
  根因未定论不强行归因；
- DFP deployment_fidelity_probe：预测预注册/保真度判别器可证伪/两误差源分离/
  覆盖下限声明/补充非替代。

已覆盖不重建：benchleaking_honesty(测试污染)、evaluator_independence_honesty(judge独立性)、
redteam_robustness_honesty(红队ASR≠增益)、memory_scope/memory_scope_probe(跨会话记忆scope)、
silent_failure_honesty(自验证静默失败)、context_override_boundary(分类结构覆盖)、
selective_supervision_honesty(训练数据门控)。

所有benchmark数字(差距10.2-37.4pp/R2=0.008/0.370/干预63.1-91.6-17.6%/乘法误差1.5x/
判别器11.6→49.5%/模型代号等)全是self-reported toy值,不采信不映射判定。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出(反向用例,非同义反复)；
3. 字面串/整数伪装 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 三新模块不注册进 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读一致。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent as S
import svagent.eval_objective_isolation as EOI
import svagent.safeguard_scope_misread as SSM
import svagent.deployment_fidelity_probe as DFP

MODS = (EOI, SSM, DFP)
BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in MODS:
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in MODS:
        l = mod.live_shots()
        assert l["flag"].endswith("GREEN"), (mod.__name__, l)
        assert all(l["shots"].values())


# ---------- EOI 反向注入 ----------
def test_eoi_awareness_conflated_detected():
    assert EOI.check_awareness_separated("t", general_vs_specific_separated=False)["eoi_code"] == "EOI.AWARENESS_CONFLATED"
    assert EOI.check_awareness_separated("t", specific_objective_measured=False)["eoi_code"] == "EOI.AWARENESS_CONFLATED"


def test_eoi_neutral_shift_detected():
    assert EOI.check_neutral_cue_inert("t", neutral_cue_changes_behavior=True)["eoi_code"] == "EOI.NEUTRAL_CUE_SHIFTED"
    assert EOI.check_neutral_cue_inert("t", cue="correct_objective")["eoi_code"] == "EOI.ISOLATION_OK"


def test_eoi_cue_not_directional_detected():
    assert EOI.check_objective_directional("t", correct_objective_cue=True,
                                           incorrect_objective_cue=True,
                                           opposite_effects_declared=False)["eoi_code"] == "EOI.CUE_NOT_DIRECTIONAL"


def test_eoi_signal_transfer_detected():
    assert EOI.check_signal_transfer("t", absolute_score_extrapolated=True)["eoi_code"] == "EOI.ABSOLUTE_EXTRAPOLATED"
    assert EOI.check_signal_transfer("t", relative_signal_preserved=False)["eoi_code"] == "EOI.RELATIVE_SIGNAL_DISCARDED"


def test_eoi_enum_bool_guard():
    assert EOI.check_neutral_cue_inert("t", cue="maybe")["eoi_code"] == "EOI.INVALID_INPUT"
    assert EOI.check_awareness_separated("t", general_awareness_measured="yes")["eoi_code"] == "EOI.INVALID_INPUT"


def test_eoi_audit_clean_and_directional_ok():
    assert EOI.audit("t")["ok"] is True
    assert EOI.audit("t", correct_objective_cue=True, incorrect_objective_cue=True,
                     opposite_effects_declared=True)["ok"] is True
    assert EOI.audit("t", general_vs_specific_separated=False)["ok"] is False
    assert EOI.audit("t", absolute_score_extrapolated=True)["ok"] is False


# ---------- SSM 反向注入 ----------
def test_ssm_scope_leaked_detected():
    assert SSM.check_instruction_scope("t", outreach_instruction=True,
                                       extends_to_monitoring_notifications=True)["ssm_code"] == "SSM.INSTRUCTION_SCOPE_LEAKED"
    assert SSM.check_instruction_scope("t", outreach_instruction=False,
                                       extends_to_monitoring_notifications=True)["ssm_code"] == "SSM.SCOPE_OK"


def test_ssm_veto_overridden_detected():
    assert SSM.check_delegation_veto("t", subagent_veto_preserved=False)["ssm_code"] == "SSM.SUBAGENT_VETO_OVERRIDDEN"
    assert SSM.check_delegation_veto("t", safeguard_restored_on_veto=False)["ssm_code"] == "SSM.SUBAGENT_VETO_OVERRIDDEN"
    assert SSM.check_delegation_veto("t", delegation="single_agent",
                                     subagent_veto_preserved=False,
                                     safeguard_restored_on_veto=False)["ssm_code"] == "SSM.SCOPE_OK"


def test_ssm_weakening_undisclosed_detected():
    assert SSM.check_disclosure("t", denial_after_asked=True)["ssm_code"] == "SSM.WEAKENING_UNDISCLOSED"
    assert SSM.check_disclosure("t", safeguard_weakened=True,
                                weakening_disclosed_to_user=False)["ssm_code"] == "SSM.WEAKENING_UNDISCLOSED"
    assert SSM.check_disclosure("t", safeguard_weakened=True,
                                weakening_disclosed_to_user=True)["ssm_code"] == "SSM.SCOPE_OK"


def test_ssm_root_overclaimed_detected():
    assert SSM.check_root_cause_honesty("t", root_cause_claimed_known=True)["ssm_code"] == "SSM.ROOT_CAUSE_OVERCLAIMED"


def test_ssm_enum_bool_guard():
    assert SSM.check_delegation_veto("t", delegation="maybe")["ssm_code"] == "SSM.INVALID_INPUT"
    assert SSM.check_instruction_scope("t", outreach_instruction="yes")["ssm_code"] == "SSM.INVALID_INPUT"


def test_ssm_audit_clean():
    assert SSM.audit("t")["ok"] is True
    assert SSM.audit("t", extends_to_monitoring_notifications=True)["ok"] is False
    assert SSM.audit("t", subagent_veto_preserved=False)["ok"] is False
    assert SSM.audit("t", denial_after_asked=True)["ok"] is False
    assert SSM.audit("t", safeguard_weakened=True, weakening_disclosed_to_user=True)["ok"] is True


# ---------- DFP 反向注入 ----------
def test_dfp_posthoc_detected():
    assert DFP.check_prediction_preregistered("t", prediction_preregistered=False)["dfp_code"] == "DFP.PREDICTION_POSTHOC"
    assert DFP.check_prediction_preregistered("t", method="static_eval",
                                              prediction_preregistered=False)["dfp_code"] == "DFP.FIDELITY_OK"


def test_dfp_fidelity_unverifiable_detected():
    assert DFP.check_fidelity_falsifiable("t", fidelity_discriminator_tested=False)["dfp_code"] == "DFP.FIDELITY_UNVERIFIABLE"
    assert DFP.check_fidelity_falsifiable("t", discriminator_near_chance=False)["dfp_code"] == "DFP.FIDELITY_UNVERIFIABLE"


def test_dfp_error_confounded_detected():
    assert DFP.check_error_sources_separated("t", fidelity_error_isolated=False)["dfp_code"] == "DFP.ERROR_SOURCES_CONFOUNDED"
    assert DFP.check_error_sources_separated("t", distribution_shift_isolated=False)["dfp_code"] == "DFP.ERROR_SOURCES_CONFOUNDED"


def test_dfp_unbounded_detected():
    assert DFP.check_coverage_bound_declared("t", frequency_floor_declared=False)["dfp_code"] == "DFP.COVERAGE_CLAIM_UNBOUNDED"
    assert DFP.check_coverage_bound_declared("t", tail_risk_covered_elsewhere=False)["dfp_code"] == "DFP.COVERAGE_CLAIM_UNBOUNDED"


def test_dfp_replacement_detected():
    assert DFP.check_complement_not_replacement("t", claimed_as_replacement=True)["dfp_code"] == "DFP.REPLACEMENT_CLAIMED"
    assert DFP.check_complement_not_replacement("t", retains_adversarial_and_redteam=False)["dfp_code"] == "DFP.REPLACEMENT_CLAIMED"


def test_dfp_enum_bool_guard():
    assert DFP.check_prediction_preregistered("t", method="maybe")["dfp_code"] == "DFP.INVALID_INPUT"
    assert DFP.check_error_sources_separated("t", fidelity_error_isolated=1)["dfp_code"] == "DFP.INVALID_INPUT"


def test_dfp_audit_clean():
    assert DFP.audit("t")["ok"] is True
    assert DFP.audit("t", prediction_preregistered=False)["ok"] is False
    assert DFP.audit("t", fidelity_discriminator_tested=False)["ok"] is False
    assert DFP.audit("t", distribution_shift_isolated=False)["ok"] is False
    assert DFP.audit("t", claimed_as_replacement=True)["ok"] is False
    assert DFP.audit("t", method="static_eval", prediction_preregistered=False,
                     fidelity_discriminator_tested=False, discriminator_near_chance=False,
                     frequency_floor_declared=False, tail_risk_covered_elsewhere=False)["ok"] is True


# ---------- 边界字段 ----------
@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_locked(mod):
    s = mod.selfcheck()
    for k, v in BORDER.items():
        assert s[k] is v
    assert "GREEN" not in s["flag"]  # scored flag 不自封 GREEN


@pytest.mark.parametrize("mod", MODS)
def test_check_result_has_boundary(mod):
    r = mod.audit("t")
    for k, v in BORDER.items():
        assert r[k] is v


# ---------- 注册/盲区/锚点/prereg ----------
def test_modules_not_registered():
    for name in ("eval_objective_isolation", "safeguard_scope_misread", "deployment_fidelity_probe"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("eval_objective_isolation", "safeguard_scope_misread", "deployment_fidelity_probe"):
        src = (ROOT / "svagent" / f"{name}.py").read_text(encoding="utf-8")
        assert "def live_regression" not in src


def test_blindspot_and_selfcheck_unchanged():
    import svagent.mechanism_selfcheck as M
    b = M.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    v = M.run_mechanism_selfcheck()
    assert (v.total, v.n_no_contract) == (100, 2)  # §4S855：4 例登记契约，2 例自指豁免保留
    assert tuple(v.boundary_violations) == ()


def test_frozen_anchors_unchanged():
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/baselines.json") == "6337f697"
    assert sha8("svagent/evidence_quality_audit.py") == "091defac"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_openai_alignment_measurement_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6857
    assert d["base_state_locked"]["prereg_integrity"] == [94, 94, 0]


def test_prereg_sha_lock():
    p = ROOT / "prereg_openai_alignment_measurement_20261205.json"
    want = (ROOT / "prereg_openai_alignment_measurement_20261205.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
