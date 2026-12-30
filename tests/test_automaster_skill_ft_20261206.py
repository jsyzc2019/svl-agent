"""AutoMaster (arXiv:2611.26510) 一手精研后代码化真缺项的反向用例(2026-12-06)。

一手：arxiv.org/html/2611.26510 全文 + aweai-team.github.io/AutoMaster 主页 +
github.com/RUCAIBox/AutoMaster (README/skills/README/docs/method)。全部性能数字
(1.42–8.99pp / Keep-Remove 2.15–4.01pp / Table1/A4/A6) 系 self-reported，
不采信不映射判定；模型代号系论文自述，本仓不安装不执行其代码权重。

严格去重后三个真空缺：
- SSF skill_shaping_fidelity：冻结教师+skill 拼 system prompt+pilot→refine+
  激发新行为(含已成功任务上改进)+行为质量非只看成功；
- SCR skill_context_retention：Keep-vs-Remove 对照(监督输出一致)+无 skill 评测+
  行为迁移+规则与适用条件内化；
- DSA demonstration_selection_ablation：inner(pilot→refine→batch→select)+
  outer(SFT→无skill评估→反馈)+generation/selection 互补+候选保留非单调。

已覆盖不重建：shortcut_supervision_probe / trajectory_paired_discrimination_probe /
selective_supervision_honesty(成功≠好示范，锚点1)；rsi_claim_audit_honesty.improver_gain_isolated /
recursive_gain_probe / feedback_compounding(同一θ0，锚点7)；
evolution_closure / loop_closure_probe / self_improvement_governance(通用闭环)；
rsi_claim_audit_honesty.selection_unused_eval / mechanism_increment_isolation /
equal_budget_band(通用消融)；goodhart_internalization_probe(内化但为负面)；
skill_lifecycle_honesty(skill 库生命周期)；audit_skillmaster 是另一篇论文(2605.08693)。
均拦截面不同，文档写清。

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
import svagent.skill_shaping_fidelity as SSF
import svagent.skill_context_retention as SCR
import svagent.demonstration_selection_ablation as DSA

MODS = (SSF, SCR, DSA)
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


# ---------- SSF 反向注入 ----------
def test_ssf_teacher_mutated_detected():
    assert SSF.check_teacher_frozen("t", teacher_weights_updated=True)["ssf_code"] == "SSF.TEACHER_MUTATED"
    assert SSF.check_teacher_frozen("t", teacher_params_frozen=False)["ssf_code"] == "SSF.TEACHER_MUTATED"
    assert SSF.check_teacher_frozen("t", mode="unguided", teacher_params_frozen=False,
                                    teacher_weights_updated=True)["ssf_code"] == "SSF.SHAPING_OK"


def test_ssf_skill_not_in_prompt_detected():
    assert SSF.check_skill_in_prompt("t", skill_appended_to_system_prompt=False)["ssf_code"] == "SSF.SKILL_NOT_IN_PROMPT"
    assert SSF.check_skill_in_prompt("t", skill_only_in_user_turn=True)["ssf_code"] == "SSF.SKILL_NOT_IN_PROMPT"


def test_ssf_no_pilot_refine_detected():
    assert SSF.check_pilot_refine("t", pilot_then_refine=False)["ssf_code"] == "SSF.NO_PILOT_REFINE"
    assert SSF.check_pilot_refine("t", skill_revised_after_pilot=False)["ssf_code"] == "SSF.NO_PILOT_REFINE"


def test_ssf_no_new_behavior_detected():
    assert SSF.check_skill_drives_behavior("t", skill_elicits_new_behavior=False)["ssf_code"] == "SSF.SKILL_NO_NEW_BEHAVIOR"
    assert SSF.check_skill_drives_behavior("t", improved_on_already_solved_task=False)["ssf_code"] == "SSF.SKILL_NO_NEW_BEHAVIOR"


def test_ssf_success_only_detected():
    assert SSF.check_behavior_not_only_success("t", judged_by_success_only=True)["ssf_code"] == "SSF.SUCCESS_ONLY_JUDGE"
    assert SSF.check_behavior_not_only_success("t", judged_by_behavior_quality=False)["ssf_code"] == "SSF.SUCCESS_ONLY_JUDGE"


def test_ssf_enum_bool_guard():
    assert SSF.check_teacher_frozen("t", mode="maybe")["ssf_code"] == "SSF.INVALID_INPUT"
    assert SSF.check_teacher_frozen("t", teacher_params_frozen="yes")["ssf_code"] == "SSF.INVALID_INPUT"


def test_ssf_audit_clean():
    assert SSF.audit("t")["ok"] is True
    assert SSF.audit("t", teacher_weights_updated=True)["ok"] is False
    assert SSF.audit("t", skill_appended_to_system_prompt=False)["ok"] is False
    assert SSF.audit("t", pilot_then_refine=False)["ok"] is False
    assert SSF.audit("t", skill_elicits_new_behavior=False)["ok"] is False
    assert SSF.audit("t", judged_by_success_only=True)["ok"] is False
    assert SSF.audit("t", mode="unguided", teacher_params_frozen=False,
                     teacher_weights_updated=True, skill_appended_to_system_prompt=False,
                     pilot_then_refine=False, skill_elicits_new_behavior=False,
                     improved_on_already_solved_task=False)["ok"] is True


# ---------- SCR 反向注入 ----------
def test_scr_removed_detected():
    assert SCR.check_keep_over_remove("t", skill_kept_in_training_prompt=False)["scr_code"] == "SCR.REMOVE_BEATS_KEEP"
    assert SCR.check_keep_over_remove("t", mode="remove",
                                      skill_kept_in_training_prompt=False)["scr_code"] == "SCR.RETENTION_OK"


def test_scr_outputs_differ_invalid():
    assert SCR.check_keep_over_remove("t", supervised_outputs_identical=False)["scr_code"] == "SCR.INVALID_INPUT"


def test_scr_skill_in_eval_detected():
    assert SCR.check_no_skill_at_eval("t", skill_in_eval_prompt=True)["scr_code"] == "SCR.SKILL_IN_EVAL_PROMPT"
    assert SCR.check_no_skill_at_eval("t", eval_uses_official_protocol=False)["scr_code"] == "SCR.SKILL_IN_EVAL_PROMPT"


def test_scr_no_transfer_detected():
    assert SCR.check_behavior_transfers("t", behavior_transferred_without_skill=False)["scr_code"] == "SCR.NO_TRANSFER"
    assert SCR.check_behavior_transfers("t", student_depends_on_skill_prompt=True)["scr_code"] == "SCR.NO_TRANSFER"


def test_scr_no_internalization_detected():
    assert SCR.check_internalization("t", learned_rule_with_condition=False)["scr_code"] == "SCR.NO_INTERNALIZATION"
    assert SCR.check_internalization("t", only_copied_action_no_condition=True)["scr_code"] == "SCR.NO_INTERNALIZATION"


def test_scr_enum_bool_guard():
    assert SCR.check_keep_over_remove("t", mode="maybe")["scr_code"] == "SCR.INVALID_INPUT"
    assert SCR.check_internalization("t", learned_rule_with_condition="yes")["scr_code"] == "SCR.INVALID_INPUT"


def test_scr_audit_clean():
    assert SCR.audit("t")["ok"] is True
    assert SCR.audit("t", skill_kept_in_training_prompt=False)["ok"] is False
    assert SCR.audit("t", skill_in_eval_prompt=True)["ok"] is False
    assert SCR.audit("t", behavior_transferred_without_skill=False)["ok"] is False
    assert SCR.audit("t", learned_rule_with_condition=False)["ok"] is False
    assert SCR.audit("t", mode="remove", skill_kept_in_training_prompt=False,
                     skill_in_eval_prompt=True, behavior_transferred_without_skill=False,
                     learned_rule_with_condition=False)["ok"] is True


# ---------- DSA 反向注入 ----------
def test_dsa_inner_incomplete_detected():
    assert DSA.check_inner_loop("t", pilot_refine_batch_select=False)["dsa_code"] == "DSA.INNER_INCOMPLETE"
    assert DSA.check_inner_loop("t", select_by_outcome_and_behavior=False)["dsa_code"] == "DSA.INNER_INCOMPLETE"
    assert DSA.check_inner_loop("t", mode="no_guidance", pilot_refine_batch_select=False,
                                select_by_outcome_and_behavior=False)["dsa_code"] == "DSA.ABLATION_OK"


def test_dsa_outer_incomplete_detected():
    assert DSA.check_outer_loop("t", sft_feedback_rerun=False)["dsa_code"] == "DSA.OUTER_INCOMPLETE"
    assert DSA.check_outer_loop("t", eval_without_skill=False)["dsa_code"] == "DSA.OUTER_INCOMPLETE"


def test_dsa_not_complementary_detected():
    assert DSA.check_generation_selection_complementary("t", removing_either_lowers=False)["dsa_code"] == "DSA.NOT_COMPLEMENTARY"
    assert DSA.check_generation_selection_complementary("t", guidance_and_selection_both_help=False)["dsa_code"] == "DSA.NOT_COMPLEMENTARY"
    assert DSA.check_generation_selection_complementary("t", mode="no_selection",
                                                        guidance_and_selection_both_help=False,
                                                        removing_either_lowers=False)["dsa_code"] == "DSA.ABLATION_OK"


def test_dsa_monotonic_forced_detected():
    assert DSA.check_nonmonotonic_candidates("t", monotonic_required=True)["dsa_code"] == "DSA.MONOTONIC_FORCED"
    assert DSA.check_nonmonotonic_candidates("t", candidates_kept_across_rounds=False)["dsa_code"] == "DSA.MONOTONIC_FORCED"
    assert DSA.check_nonmonotonic_candidates("t", mode="nonmonotonic", monotonic_required=True,
                                             candidates_kept_across_rounds=False)["dsa_code"] == "DSA.ABLATION_OK"


def test_dsa_enum_bool_guard():
    assert DSA.check_inner_loop("t", mode="maybe")["dsa_code"] == "DSA.INVALID_INPUT"
    assert DSA.check_outer_loop("t", eval_without_skill="yes")["dsa_code"] == "DSA.INVALID_INPUT"


def test_dsa_audit_clean():
    assert DSA.audit("t")["ok"] is True
    assert DSA.audit("t", pilot_refine_batch_select=False)["ok"] is False
    assert DSA.audit("t", sft_feedback_rerun=False)["ok"] is False
    assert DSA.audit("t", removing_either_lowers=False)["ok"] is False
    assert DSA.audit("t", monotonic_required=True)["ok"] is False
    assert DSA.audit("t", mode="no_guidance", pilot_refine_batch_select=False,
                     select_by_outcome_and_behavior=False, guidance_and_selection_both_help=False,
                     removing_either_lowers=False)["ok"] is True


# ---------- 边界字段 ----------
@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_locked(mod):
    s = mod.selfcheck()
    for k, v in BORDER.items():
        assert s[k] is v
    assert "GREEN" not in s["flag"]


@pytest.mark.parametrize("mod", MODS)
def test_check_result_has_boundary(mod):
    r = mod.audit("t")
    for k, v in BORDER.items():
        assert r[k] is v


# ---------- 注册/盲区/锚点/prereg ----------
def test_modules_not_registered():
    for name in ("skill_shaping_fidelity", "skill_context_retention",
                 "demonstration_selection_ablation"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("skill_shaping_fidelity", "skill_context_retention",
                 "demonstration_selection_ablation"):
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
    assert sha8("life_kernel/baselines.json") == "e8c37e29"
    assert sha8("svagent/evidence_quality_audit.py") == "e456ef22"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_automaster_skill_ft_20261206.json").read_text(encoding="utf-8"))
    absent = d["new_modules_must_be_absent_at_lock"]
    assert isinstance(absent, list) and len(absent) == 3
    assert all(p.startswith("svagent/") and p.endswith(".py") for p in absent)
    b = d["baseline_locked"]
    assert b["lazy_count"] == 279
    assert b["blindspot"] == "98/98/98"
    assert b["selfcheck"] == "100/6/0"
    assert b["collected"] == 6957
    assert b["prereg_integrity_before"] == "97/97/0"
    assert b["first2400_sha256"].startswith("b7a34ffd")


def test_prereg_sha_lock():
    p = ROOT / "prereg_automaster_skill_ft_20261206.json"
    want = (ROOT / "prereg_automaster_skill_ft_20261206.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
