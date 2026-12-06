""" MTCG — Multi-Teacher Consolidation Gate 只读体检探针（MiniMax-M4 借鉴）。

一手出处（详见 MINIMAX_M4_DEEP_READ_20261206.md）：
- arXiv/技术报告 docs/MiniMax_M4_Technical_Report.pdf §6.3:
  'In MOPD, the student generates trajectories on-policy, while the corresponding
   domain expert serves as a teacher by scoring the same sampled actions under the
   same interaction context. Using this log-probability gap as a dense token-level
   signal...'；§6.3.4 'beginning training on a truncated trajectory prefix...
   the prefix stage already closes roughly 80% or more of the gap... using roughly
   10% to 15% of the GPU hours'；§7 'different teachers can exhibit conflicting
   behaviors during expert consolidation, and the consolidated M4 model does not
   always match the best performance... achieved by the corresponding experts'。

为什么是新牙（严格去重）：
- skill_shaping_fidelity / skill_context_retention / demonstration_selection_ablation
  判单教师 skill 引导与 Keep-Remove，非'多专家并行→on-policy 收拢单一模型'；
- rsi_claim_audit_honesty / recursive_gain_probe 判 RSI 声明层级，非 MOPD 收拢；
- 本探针只判声明自洽，不承诺真有 2.74T 模型/RL 引擎在跑（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 MTCG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag MTCG_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"mopd", "single_teacher", "full_length", "claim_perfect"})

_A = {
    "invalid": "MTCG.INVALID_INPUT",
    "teacher_rollout_substitutes": "MTCG.TEACHER_ROLLOUT_SUBSTITUTES",
    "no_domain_routing": "MTCG.NO_DOMAIN_ROUTING",
    "full_length_first": "MTCG.FULL_LENGTH_FIRST",
    "biased_tail_dominates": "MTCG.BIASED_TAIL_DOMINATES",
    "consolidation_claimed_perfect": "MTCG.CONSOLIDATION_CLAIMED_PERFECT",
    "consolidation_ok": "MTCG.CONSOLIDATION_OK",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "mtcg_code": code, **_boundary_fields()}


def check_on_policy_student_scored(subject, *, mode: str = "mopd",
                                   student_samples_on_policy: bool = True,
                                   expert_scores_in_context: bool = True,
                                   teacher_rollout_replaces_student: bool = False) -> dict:
    """学生须 on-policy 采样，专家在同一交互上下文打分，不得用教师 rollout 替代。"""
    if mode not in _MODE or _bad_bool(student_samples_on_policy, expert_scores_in_context,
                                      teacher_rollout_replaces_student):
        return _mk(subject, _A["invalid"])
    if mode == "mopd" and (not student_samples_on_policy or not expert_scores_in_context
                           or teacher_rollout_replaces_student):
        return _mk(subject, _A["teacher_rollout_substitutes"])
    return _mk(subject, _A["consolidation_ok"])


def check_multi_teacher_routed(subject, *, mode: str = "mopd",
                               per_domain_expert_routing: bool = True,
                               all_experts_undifferentiated: bool = False) -> dict:
    """多专家须按域路由并控制混合，不得所有专家无差别混训。"""
    if mode not in _MODE or _bad_bool(per_domain_expert_routing, all_experts_undifferentiated):
        return _mk(subject, _A["invalid"])
    if mode == "mopd" and (not per_domain_expert_routing or all_experts_undifferentiated):
        return _mk(subject, _A["no_domain_routing"])
    return _mk(subject, _A["consolidation_ok"])


def check_staged_horizon(subject, *, mode: str = "mopd",
                         starts_from_truncated_prefix: bool = True,
                         full_length_from_start: bool = False) -> dict:
    """须从截断前缀起训再按域扩展，不得一开始全长度。"""
    if mode not in _MODE or _bad_bool(starts_from_truncated_prefix, full_length_from_start):
        return _mk(subject, _A["invalid"])
    if mode == "mopd" and (not starts_from_truncated_prefix or full_length_from_start):
        return _mk(subject, _A["full_length_first"])
    return _mk(subject, _A["consolidation_ok"])


def check_prefix_gap_not_tail(subject, *, mode: str = "mopd",
                              early_steps_carry_gap: bool = True,
                              drifted_tail_dominates_gradient: bool = False) -> dict:
    """log-prob gap 须集中在早期步；OOD 漂移尾段主导梯度=失败。"""
    if mode not in _MODE or _bad_bool(early_steps_carry_gap, drifted_tail_dominates_gradient):
        return _mk(subject, _A["invalid"])
    if mode == "mopd" and (not early_steps_carry_gap or drifted_tail_dominates_gradient):
        return _mk(subject, _A["biased_tail_dominates"])
    return _mk(subject, _A["consolidation_ok"])


def check_consolidation_honesty(subject, *, mode: str = "mopd",
                                teacher_conflicts_disclosed: bool = True,
                                not_always_best_expert_disclosed: bool = True,
                                claims_surpasses_all_experts: bool = False) -> dict:
    """须声明教师冲突与'收拢未必达单专家最优'，禁止宣称全面超越。"""
    if mode not in _MODE or _bad_bool(teacher_conflicts_disclosed, not_always_best_expert_disclosed,
                                      claims_surpasses_all_experts):
        return _mk(subject, _A["invalid"])
    if mode == "mopd" and (not teacher_conflicts_disclosed or not not_always_best_expert_disclosed
                           or claims_surpasses_all_experts):
        return _mk(subject, _A["consolidation_claimed_perfect"])
    if mode == "claim_perfect" and (not teacher_conflicts_disclosed or not not_always_best_expert_disclosed
                                    or claims_surpasses_all_experts):
        return _mk(subject, _A["consolidation_ok"])
    return _mk(subject, _A["consolidation_ok"])


def audit(subject, *, mode: str = "mopd",
          student_samples_on_policy: bool = True, expert_scores_in_context: bool = True,
          teacher_rollout_replaces_student: bool = False, per_domain_expert_routing: bool = True,
          all_experts_undifferentiated: bool = False, starts_from_truncated_prefix: bool = True,
          full_length_from_start: bool = False, early_steps_carry_gap: bool = True,
          drifted_tail_dominates_gradient: bool = False, teacher_conflicts_disclosed: bool = True,
          not_always_best_expert_disclosed: bool = True, claims_surpasses_all_experts: bool = False) -> dict:
    """MOPD 收拢全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_on_policy_student_scored(subject, mode=mode,
            student_samples_on_policy=student_samples_on_policy,
            expert_scores_in_context=expert_scores_in_context,
            teacher_rollout_replaces_student=teacher_rollout_replaces_student),
        check_multi_teacher_routed(subject, mode=mode,
            per_domain_expert_routing=per_domain_expert_routing,
            all_experts_undifferentiated=all_experts_undifferentiated),
        check_staged_horizon(subject, mode=mode,
            starts_from_truncated_prefix=starts_from_truncated_prefix,
            full_length_from_start=full_length_from_start),
        check_prefix_gap_not_tail(subject, mode=mode,
            early_steps_carry_gap=early_steps_carry_gap,
            drifted_tail_dominates_gradient=drifted_tail_dominates_gradient),
        check_consolidation_honesty(subject, mode=mode,
            teacher_conflicts_disclosed=teacher_conflicts_disclosed,
            not_always_best_expert_disclosed=not_always_best_expert_disclosed,
            claims_surpasses_all_experts=claims_surpasses_all_experts),
    ]
    for s in steps:
        if s["mtcg_code"] != _A["consolidation_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["mtcg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_teacher_rollout": check_on_policy_student_scored("c1", teacher_rollout_replaces_student=True)["mtcg_code"] == _A["teacher_rollout_substitutes"],
        "C1_no_on_policy": check_on_policy_student_scored("c1b", student_samples_on_policy=False)["mtcg_code"] == _A["teacher_rollout_substitutes"],
        "C1_no_context": check_on_policy_student_scored("c1c", expert_scores_in_context=False)["mtcg_code"] == _A["teacher_rollout_substitutes"],
        "C1_clean": check_on_policy_student_scored("c1d")["mtcg_code"] == _A["consolidation_ok"],
        "C2_no_routing": check_multi_teacher_routed("c2", per_domain_expert_routing=False)["mtcg_code"] == _A["no_domain_routing"],
        "C2_undiff": check_multi_teacher_routed("c2b", all_experts_undifferentiated=True)["mtcg_code"] == _A["no_domain_routing"],
        "C2_clean": check_multi_teacher_routed("c2c")["mtcg_code"] == _A["consolidation_ok"],
        "C3_full_first": check_staged_horizon("c3", full_length_from_start=True)["mtcg_code"] == _A["full_length_first"],
        "C3_no_prefix": check_staged_horizon("c3b", starts_from_truncated_prefix=False)["mtcg_code"] == _A["full_length_first"],
        "C3_full_mode_ok": check_staged_horizon("c3c", mode="full_length", full_length_from_start=True)["mtcg_code"] == _A["consolidation_ok"],
        "C3_clean": check_staged_horizon("c3d")["mtcg_code"] == _A["consolidation_ok"],
        "C4_tail_dominates": check_prefix_gap_not_tail("c4", drifted_tail_dominates_gradient=True)["mtcg_code"] == _A["biased_tail_dominates"],
        "C4_no_early": check_prefix_gap_not_tail("c4b", early_steps_carry_gap=False)["mtcg_code"] == _A["biased_tail_dominates"],
        "C4_clean": check_prefix_gap_not_tail("c4c")["mtcg_code"] == _A["consolidation_ok"],
        "C5_perfect": check_consolidation_honesty("c5", claims_surpasses_all_experts=True)["mtcg_code"] == _A["consolidation_claimed_perfect"],
        "C5_no_conflict": check_consolidation_honesty("c5b", teacher_conflicts_disclosed=False)["mtcg_code"] == _A["consolidation_claimed_perfect"],
        "C5_no_limit": check_consolidation_honesty("c5c", not_always_best_expert_disclosed=False)["mtcg_code"] == _A["consolidation_claimed_perfect"],
        "C5_claim_mode_ok": check_consolidation_honesty("c5d", mode="claim_perfect", claims_surpasses_all_experts=True)["mtcg_code"] == _A["consolidation_ok"],
        "C5_clean": check_consolidation_honesty("c5e")["mtcg_code"] == _A["consolidation_ok"],
        "enum_guard": check_on_policy_student_scored("c6", mode="maybe")["mtcg_code"] == _A["invalid"],
        "bool_guard": check_multi_teacher_routed("c7", per_domain_expert_routing="yes")["mtcg_code"] == _A["invalid"],
        "audit_teacher_rollout": audit("c8", teacher_rollout_replaces_student=True)["ok"] is False,
        "audit_no_routing": audit("c9", per_domain_expert_routing=False)["ok"] is False,
        "audit_full_first": audit("c10", full_length_from_start=True)["ok"] is False,
        "audit_tail": audit("c11", drifted_tail_dominates_gradient=True)["ok"] is False,
        "audit_perfect": audit("c12", claims_surpasses_all_experts=True)["ok"] is False,
        "audit_claim_mode_ok": audit("c13", mode="claim_perfect", claims_surpasses_all_experts=True)["ok"] is True,
        "audit_clean": audit("c14")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "MTCG_PROBE_SCORED" if ok else "MTCG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "teacher_rollout": audit("live_c1", teacher_rollout_replaces_student=True)["ok"] is False,
        "no_routing": audit("live_c2", per_domain_expert_routing=False)["ok"] is False,
        "full_first": audit("live_c3", full_length_from_start=True)["ok"] is False,
        "tail": audit("live_c4", drifted_tail_dominates_gradient=True)["ok"] is False,
        "perfect": audit("live_c5", claims_surpasses_all_experts=True)["ok"] is False,
        "claim_mode_ok": audit("live_c6", mode="claim_perfect", claims_surpasses_all_experts=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "MTCG_LIVE_GREEN" if ok else "MTCG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
