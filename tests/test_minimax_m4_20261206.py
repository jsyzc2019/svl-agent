"""MiniMax-M4 一手精研后代码化真缺项的反向用例(2026-12-06)。

一手：github.com/MiniMax-AI/MiniMax-M4 (main, d9eb072, 15MB, weights soon)
README.md + docs/MiniMax_M4_Technical_Report.pdf (78pp, sha12 8d14062842a6) 全文精读。
关键章节：§2.4.1 分模态 MoE 负载均衡 / §2.4.2 QAT / §3.3.2 MFlashKV KV卸载SSD /
§3.3.4 功耗墙功率外部性 / §6.1 MSynth+Mill / §6.2.3 联合 token+turn 惩罚 /
§6.3 MOPD+分阶段 horizon / §6.6.2 内部 checkpoint 脚注 / §7 局限。

一手纠偏：媒体'公开版本限制密码能力/面向合规机构单独提供'在 PDF 未以该措辞出现；
一手仅 §6.6.2 脚注'评估用内部 cybersecurity checkpoint 而非公开发布版本'。
全部数字(2.74T/66B/1589tps/4x/20%21%/15%/38.2/10-15%GPUh/80%) self-reported，
按 KB-RSI07 不采信不映射判定。

严格去重后三个真空缺：
- MTCG multi_teacher_consolidation_gate：学生 on-policy+专家同上下文打分/多专家按域路由/
  截断前缀起训/早期 gap 不被漂移尾段主导/收拢不宣称全面超越；
- EPO efficiency_penalty_ordering：联合 token+turn 惩罚/组相对低分位基线/C_max<1 正负序保持/
  效率收益来自更少更完整交互/效率声明相对口径；
- CRG capability_release_gate：评估 checkpoint 与发布版本分离/风险收敛整库审计+控误报/
  责任披露(通知作者+验证脚本)/范围边界不采信媒体外推/探针不自封门禁。

已覆盖不重建：secondary_source/claim_rigor/control_coverage/benchmark_claim(自报折扣族)；
rsi_claim_audit_honesty/recursive_gain_probe/feedback_compounding(RSI 声明审计极密)；
hardware_compat_layering/compat_scope_honesty/compute_saturation_honesty(分层/算力)；
shortcut_supervision_probe/selective_supervision_honesty(防刷分)；
adaptive_compute_routing_probe/equal_budget_band(算力路由)。均拦截面不同。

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
import svagent.multi_teacher_consolidation_gate as MTCG
import svagent.efficiency_penalty_ordering as EPO
import svagent.capability_release_gate as CRG

MODS = (MTCG, EPO, CRG)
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


# ---------- MTCG 反向注入 ----------
def test_mtcg_teacher_rollout_detected():
    assert MTCG.check_on_policy_student_scored("t", teacher_rollout_replaces_student=True)["mtcg_code"] == "MTCG.TEACHER_ROLLOUT_SUBSTITUTES"
    assert MTCG.check_on_policy_student_scored("t", student_samples_on_policy=False)["mtcg_code"] == "MTCG.TEACHER_ROLLOUT_SUBSTITUTES"
    assert MTCG.check_on_policy_student_scored("t", expert_scores_in_context=False)["mtcg_code"] == "MTCG.TEACHER_ROLLOUT_SUBSTITUTES"


def test_mtcg_no_routing_detected():
    assert MTCG.check_multi_teacher_routed("t", per_domain_expert_routing=False)["mtcg_code"] == "MTCG.NO_DOMAIN_ROUTING"
    assert MTCG.check_multi_teacher_routed("t", all_experts_undifferentiated=True)["mtcg_code"] == "MTCG.NO_DOMAIN_ROUTING"


def test_mtcg_full_length_first_detected():
    assert MTCG.check_staged_horizon("t", full_length_from_start=True)["mtcg_code"] == "MTCG.FULL_LENGTH_FIRST"
    assert MTCG.check_staged_horizon("t", starts_from_truncated_prefix=False)["mtcg_code"] == "MTCG.FULL_LENGTH_FIRST"


def test_mtcg_tail_dominates_detected():
    assert MTCG.check_prefix_gap_not_tail("t", drifted_tail_dominates_gradient=True)["mtcg_code"] == "MTCG.BIASED_TAIL_DOMINATES"
    assert MTCG.check_prefix_gap_not_tail("t", early_steps_carry_gap=False)["mtcg_code"] == "MTCG.BIASED_TAIL_DOMINATES"


def test_mtcg_claimed_perfect_detected():
    assert MTCG.check_consolidation_honesty("t", claims_surpasses_all_experts=True)["mtcg_code"] == "MTCG.CONSOLIDATION_CLAIMED_PERFECT"
    assert MTCG.check_consolidation_honesty("t", teacher_conflicts_disclosed=False)["mtcg_code"] == "MTCG.CONSOLIDATION_CLAIMED_PERFECT"
    assert MTCG.check_consolidation_honesty("t", not_always_best_expert_disclosed=False)["mtcg_code"] == "MTCG.CONSOLIDATION_CLAIMED_PERFECT"


def test_mtcg_enum_bool_guard():
    assert MTCG.check_on_policy_student_scored("t", mode="maybe")["mtcg_code"] == "MTCG.INVALID_INPUT"
    assert MTCG.check_multi_teacher_routed("t", per_domain_expert_routing="yes")["mtcg_code"] == "MTCG.INVALID_INPUT"
    assert MTCG.check_staged_horizon("t", starts_from_truncated_prefix=1)["mtcg_code"] == "MTCG.INVALID_INPUT"


def test_mtcg_audit():
    assert MTCG.audit("t")["ok"] is True
    assert MTCG.audit("t", teacher_rollout_replaces_student=True)["ok"] is False
    assert MTCG.audit("t", per_domain_expert_routing=False)["ok"] is False
    assert MTCG.audit("t", full_length_from_start=True)["ok"] is False
    assert MTCG.audit("t", drifted_tail_dominates_gradient=True)["ok"] is False
    assert MTCG.audit("t", claims_surpasses_all_experts=True)["ok"] is False
    assert MTCG.audit("t", mode="claim_perfect", claims_surpasses_all_experts=True)["ok"] is True


# ---------- EPO 反向注入 ----------
def test_epo_token_only_detected():
    assert EPO.check_joint_token_turn("t", token_only_shortens_turns=True)["epo_code"] == "EPO.TOKEN_ONLY_FRAGMENT"
    assert EPO.check_joint_token_turn("t", penalizes_both_token_and_turn=False)["epo_code"] == "EPO.TOKEN_ONLY_FRAGMENT"


def test_epo_absolute_detected():
    assert EPO.check_group_relative("t", absolute_penalty=True)["epo_code"] == "EPO.ABSOLUTE_SATURATES"
    assert EPO.check_group_relative("t", relative_to_subgroup_quantile=False)["epo_code"] == "EPO.ABSOLUTE_SATURATES"


def test_epo_ordering_overridden_detected():
    assert EPO.check_positive_negative_ordering("t", failed_can_outrank_success=True)["epo_code"] == "EPO.ORDERING_OVERRIDDEN"
    assert EPO.check_positive_negative_ordering("t", cap_below_success_failure_margin=False)["epo_code"] == "EPO.ORDERING_OVERRIDDEN"


def test_epo_efficiency_overrides_reward_detected():
    assert EPO.check_efficiency_not_override_reward("t", gains_from_early_termination=True)["epo_code"] == "EPO.EFFICIENCY_OVERRIDES_REWARD"
    assert EPO.check_efficiency_not_override_reward("t", gains_from_fewer_fuller_turns=False)["epo_code"] == "EPO.EFFICIENCY_OVERRIDES_REWARD"


def test_epo_budget_undisclosed_detected():
    assert EPO.check_budget_disclosed("t", claims_absolute_speedup_only=True)["epo_code"] == "EPO.BUDGET_UNDISCLOSED"
    assert EPO.check_budget_disclosed("t", efficiency_claim_relative_baseline=False)["epo_code"] == "EPO.BUDGET_UNDISCLOSED"


def test_epo_enum_bool_guard():
    assert EPO.check_joint_token_turn("t", mode="maybe")["epo_code"] == "EPO.INVALID_INPUT"
    assert EPO.check_group_relative("t", absolute_penalty="yes")["epo_code"] == "EPO.INVALID_INPUT"
    assert EPO.check_positive_negative_ordering("t", cap_below_success_failure_margin=0)["epo_code"] == "EPO.INVALID_INPUT"


def test_epo_audit():
    assert EPO.audit("t")["ok"] is True
    assert EPO.audit("t", token_only_shortens_turns=True)["ok"] is False
    assert EPO.audit("t", absolute_penalty=True)["ok"] is False
    assert EPO.audit("t", failed_can_outrank_success=True)["ok"] is False
    assert EPO.audit("t", gains_from_early_termination=True)["ok"] is False
    assert EPO.audit("t", claims_absolute_speedup_only=True)["ok"] is False
    assert EPO.audit("t", mode="override", failed_can_outrank_success=True)["ok"] is True


# ---------- CRG 反向注入 ----------
def test_crg_eval_release_conflated_detected():
    assert CRG.check_eval_release_separation("t", conflates_eval_with_public=True)["crg_code"] == "CRG.EVAL_RELEASE_CONFLATED"
    assert CRG.check_eval_release_separation("t", eval_checkpoint_distinguished=False)["crg_code"] == "CRG.EVAL_RELEASE_CONFLATED"


def test_crg_single_bug_detected():
    assert CRG.check_risk_convergence("t", single_bug_spotting=True)["crg_code"] == "CRG.SINGLE_BUG_NOT_CONVERGENCE"
    assert CRG.check_risk_convergence("t", audits_whole_repo=False)["crg_code"] == "CRG.SINGLE_BUG_NOT_CONVERGENCE"
    assert CRG.check_risk_convergence("t", controls_false_positives=False)["crg_code"] == "CRG.SINGLE_BUG_NOT_CONVERGENCE"


def test_crg_no_disclosure_detected():
    assert CRG.check_responsible_disclosure("t", authors_notified_before_publication=False)["crg_code"] == "CRG.NO_RESPONSIBLE_DISCLOSURE"
    assert CRG.check_responsible_disclosure("t", verification_scripts_released=False)["crg_code"] == "CRG.NO_RESPONSIBLE_DISCLOSURE"
    assert CRG.check_responsible_disclosure("t", reports_without_disclosure=True)["crg_code"] == "CRG.NO_RESPONSIBLE_DISCLOSURE"


def test_crg_scope_unbounded_detected():
    assert CRG.check_scope_limited("t", media_extrapolated_to_public=True)["crg_code"] == "CRG.SCOPE_UNBOUNDED"
    assert CRG.check_scope_limited("t", scope_boundaries_stated=False)["crg_code"] == "CRG.SCOPE_UNBOUNDED"


def test_crg_self_declared_gate_detected():
    assert CRG.check_no_self_declare_gate("t", probe_declares_gate=True)["crg_code"] == "CRG.SELF_DECLARED_GATE"
    assert CRG.check_no_self_declare_gate("t", probe_announces_production=True)["crg_code"] == "CRG.SELF_DECLARED_GATE"


def test_crg_enum_bool_guard():
    assert CRG.check_eval_release_separation("t", mode="maybe")["crg_code"] == "CRG.INVALID_INPUT"
    assert CRG.check_risk_convergence("t", audits_whole_repo="yes")["crg_code"] == "CRG.INVALID_INPUT"
    assert CRG.check_no_self_declare_gate("t", probe_declares_gate=1)["crg_code"] == "CRG.INVALID_INPUT"


def test_crg_audit():
    assert CRG.audit("t")["ok"] is True
    assert CRG.audit("t", conflates_eval_with_public=True)["ok"] is False
    assert CRG.audit("t", single_bug_spotting=True)["ok"] is False
    assert CRG.audit("t", reports_without_disclosure=True)["ok"] is False
    assert CRG.audit("t", media_extrapolated_to_public=True)["ok"] is False
    assert CRG.audit("t", probe_declares_gate=True)["ok"] is False
    assert CRG.audit("t", mode="conflated", conflates_eval_with_public=True)["ok"] is True


# ---------- 边界/注册/锚点 ----------
def test_six_fields_always_fixed():
    for mod in MODS:
        r = mod.audit("t")
        for k, v in BORDER.items():
            assert r[k] is v, (mod.__name__, k, r[k])


def test_flag_not_self_green():
    for mod in MODS:
        s = mod.selfcheck()
        assert "GREEN" not in s["flag"]  # 自封 GREEN 禁止，只 SCORED


def test_new_modules_not_in_lazy():
    src = (ROOT / "svagent" / "__init__.py").read_text(encoding="utf-8")
    for name in ("multi_teacher_consolidation_gate", "efficiency_penalty_ordering",
                 "capability_release_gate"):
        assert name not in src


def test_no_live_regression_defined():
    for name in ("multi_teacher_consolidation_gate", "efficiency_penalty_ordering",
                 "capability_release_gate"):
        src = (ROOT / "svagent" / f"{name}.py").read_text(encoding="utf-8")
        assert "def live_regression" not in src


def test_lazy_count_unchanged():
    assert len(S._LAZY) == 279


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
    assert sha8("life_kernel/baselines.json") == "8f24873e"
    assert sha8("svagent/evidence_quality_audit.py") == "5a0fe45e"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_frozen_ledger_hash_unchanged():
    raw = (ROOT / "SESSION_HANDOFF.md").read_bytes()
    first2400 = b"".join(raw.splitlines(keepends=True)[:2400])
    assert hashlib.sha256(first2400).hexdigest().startswith("b7a34ffd")


def test_prereg_locked_fields():
    d = json.loads((ROOT / "prereg_minimax_m4_20261206.json").read_text(encoding="utf-8"))
    b = d["baseline_locked"]
    assert b["lazy"] == 279
    assert b["blindspot"] == "98/98/98"
    assert b["selfcheck"] == "100/6/0"
    assert b["collected_before"] == 7025
    assert b["prereg_integrity_before"] == "99/99/0"
    assert b["first_2400_sha256_12"].startswith("b7a34ffd")
    assert b["new_modules_absent"] is True
    assert set(d["three_probes"].keys()) == {
        "multi_teacher_consolidation_gate.py",
        "efficiency_penalty_ordering.py",
        "capability_release_gate.py",
    }


def test_prereg_sha_lock():
    p = ROOT / "prereg_minimax_m4_20261206.json"
    want = (ROOT / "prereg_minimax_m4_20261206.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
