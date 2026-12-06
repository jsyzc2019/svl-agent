""" SSF — Skill-Shaping Fidelity 只读体检探针（AutoMaster 借鉴）。

一手出处（详见 AUTOMASTER_SKILL_FT_DEEP_READ_20261206.md）：
- arxiv.org/html/2611.26510 §3.1 公式(1): tau ~ Rollout(pi_T, x; p ⊕ s)，
  'skill 拼到 base system prompt p 后引导固定教师 pi_T 生成轨迹'；
- §3.2: 'pilot rollouts test whether candidate skills elicit the intended behaviors
  without introducing new problems'、'refine both the skill instructions and their
  scope of application, repeating trials as needed'；
- §1/§6: 'a fixed model can become a more effective teacher through behavioral
  shaping, even on tasks it already solves'。

为什么是新牙（严格去重）：
- skill_admission_calibration 判 paired rollouts 首角色绑定，非 skill 拼 system prompt
  冻结教师行为塑形；context_override_boundary 判 context 覆盖 in-weights，非 rollout 引导；
- goodhart_internalization_probe 判 RL 内化判据致盲，brain_hands_decoupling 判 brain/hands
  解耦，均非 AutoMaster 的'固定教师+skill+pilot→refine+已成功任务上改进'。
- 只判声明自洽，不承诺真有 post-training 引擎在跑（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 SSF.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag SSF_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"shaping", "unguided", "compare"})

_A = {
    "invalid": "SSF.INVALID_INPUT",
    "teacher_mutated": "SSF.TEACHER_MUTATED",
    "skill_not_in_prompt": "SSF.SKILL_NOT_IN_PROMPT",
    "no_pilot_refine": "SSF.NO_PILOT_REFINE",
    "skill_no_new_behavior": "SSF.SKILL_NO_NEW_BEHAVIOR",
    "success_only_judge": "SSF.SUCCESS_ONLY_JUDGE",
    "shaping_ok": "SSF.SHAPING_OK",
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
    return {"subject": subject, "ssf_code": code, **_boundary_fields()}


def check_teacher_frozen(subject, *, mode: str = "shaping",
                         teacher_params_frozen: bool = True,
                         teacher_weights_updated: bool = False) -> dict:
    """行为塑形要求教师参数冻结，不因 skill 更新权重。"""
    if mode not in _MODE or _bad_bool(teacher_params_frozen, teacher_weights_updated):
        return _mk(subject, _A["invalid"])
    if mode == "shaping" and (not teacher_params_frozen or teacher_weights_updated):
        return _mk(subject, _A["teacher_mutated"])
    return _mk(subject, _A["shaping_ok"])


def check_skill_in_prompt(subject, *, mode: str = "shaping",
                          skill_appended_to_system_prompt: bool = True,
                          skill_only_in_user_turn: bool = False) -> dict:
    """skill 须拼入 base system prompt 引导 rollout，非仅放 user turn。"""
    if mode not in _MODE or _bad_bool(skill_appended_to_system_prompt, skill_only_in_user_turn):
        return _mk(subject, _A["invalid"])
    if mode == "shaping" and (not skill_appended_to_system_prompt or skill_only_in_user_turn):
        return _mk(subject, _A["skill_not_in_prompt"])
    return _mk(subject, _A["shaping_ok"])


def check_pilot_refine(subject, *, mode: str = "shaping",
                       pilot_then_refine: bool = True,
                       skill_revised_after_pilot: bool = True) -> dict:
    """pilot rollout 后须据证据修订 skill 与适用范围。"""
    if mode not in _MODE or _bad_bool(pilot_then_refine, skill_revised_after_pilot):
        return _mk(subject, _A["invalid"])
    if mode == "shaping" and (not pilot_then_refine or not skill_revised_after_pilot):
        return _mk(subject, _A["no_pilot_refine"])
    return _mk(subject, _A["shaping_ok"])


def check_skill_drives_behavior(subject, *, mode: str = "shaping",
                                skill_elicits_new_behavior: bool = True,
                                improved_on_already_solved_task: bool = True) -> dict:
    """skill 须激发新行为，包括在本已成功的任务上改进过程质量。"""
    if mode not in _MODE or _bad_bool(skill_elicits_new_behavior, improved_on_already_solved_task):
        return _mk(subject, _A["invalid"])
    if mode == "shaping" and (not skill_elicits_new_behavior or not improved_on_already_solved_task):
        return _mk(subject, _A["skill_no_new_behavior"])
    return _mk(subject, _A["shaping_ok"])


def check_behavior_not_only_success(subject, *, judged_by_behavior_quality: bool = True,
                                    judged_by_success_only: bool = False) -> dict:
    """行为质量须与结果成功分离判定，不能只看成功/失败。"""
    if _bad_bool(judged_by_behavior_quality, judged_by_success_only):
        return _mk(subject, _A["invalid"])
    if judged_by_success_only or not judged_by_behavior_quality:
        return _mk(subject, _A["success_only_judge"])
    return _mk(subject, _A["shaping_ok"])


def audit(subject, *, mode: str = "shaping", teacher_params_frozen: bool = True,
          teacher_weights_updated: bool = False,
          skill_appended_to_system_prompt: bool = True, skill_only_in_user_turn: bool = False,
          pilot_then_refine: bool = True, skill_revised_after_pilot: bool = True,
          skill_elicits_new_behavior: bool = True, improved_on_already_solved_task: bool = True,
          judged_by_behavior_quality: bool = True, judged_by_success_only: bool = False) -> dict:
    """行为塑形全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_teacher_frozen(subject, mode=mode, teacher_params_frozen=teacher_params_frozen,
                             teacher_weights_updated=teacher_weights_updated),
        check_skill_in_prompt(subject, mode=mode,
                              skill_appended_to_system_prompt=skill_appended_to_system_prompt,
                              skill_only_in_user_turn=skill_only_in_user_turn),
        check_pilot_refine(subject, mode=mode, pilot_then_refine=pilot_then_refine,
                           skill_revised_after_pilot=skill_revised_after_pilot),
        check_skill_drives_behavior(subject, mode=mode,
                                    skill_elicits_new_behavior=skill_elicits_new_behavior,
                                    improved_on_already_solved_task=improved_on_already_solved_task),
        check_behavior_not_only_success(subject, judged_by_behavior_quality=judged_by_behavior_quality,
                                        judged_by_success_only=judged_by_success_only),
    ]
    for s in steps:
        if s["ssf_code"] != _A["shaping_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["ssf_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_mutated": check_teacher_frozen("c1", teacher_weights_updated=True)["ssf_code"] == _A["teacher_mutated"],
        "C1_params_loose": check_teacher_frozen("c1b", teacher_params_frozen=False)["ssf_code"] == _A["teacher_mutated"],
        "C1_unguided_ok": check_teacher_frozen("c1c", mode="unguided", teacher_params_frozen=False,
                                              teacher_weights_updated=True)["ssf_code"] == _A["shaping_ok"],
        "C1_clean": check_teacher_frozen("c1d")["ssf_code"] == _A["shaping_ok"],
        "C2_not_in_prompt": check_skill_in_prompt("c2", skill_appended_to_system_prompt=False)["ssf_code"] == _A["skill_not_in_prompt"],
        "C2_user_turn": check_skill_in_prompt("c2b", skill_only_in_user_turn=True)["ssf_code"] == _A["skill_not_in_prompt"],
        "C2_clean": check_skill_in_prompt("c2c")["ssf_code"] == _A["shaping_ok"],
        "C3_no_pilot": check_pilot_refine("c3", pilot_then_refine=False)["ssf_code"] == _A["no_pilot_refine"],
        "C3_no_revise": check_pilot_refine("c3b", skill_revised_after_pilot=False)["ssf_code"] == _A["no_pilot_refine"],
        "C3_clean": check_pilot_refine("c3c")["ssf_code"] == _A["shaping_ok"],
        "C4_no_new_behavior": check_skill_drives_behavior("c4", skill_elicits_new_behavior=False)["ssf_code"] == _A["skill_no_new_behavior"],
        "C4_no_solved_improve": check_skill_drives_behavior("c4b", improved_on_already_solved_task=False)["ssf_code"] == _A["skill_no_new_behavior"],
        "C4_clean": check_skill_drives_behavior("c4c")["ssf_code"] == _A["shaping_ok"],
        "C5_success_only": check_behavior_not_only_success("c5", judged_by_success_only=True)["ssf_code"] == _A["success_only_judge"],
        "C5_no_quality": check_behavior_not_only_success("c5b", judged_by_behavior_quality=False)["ssf_code"] == _A["success_only_judge"],
        "C5_clean": check_behavior_not_only_success("c5c")["ssf_code"] == _A["shaping_ok"],
        "enum_guard": check_teacher_frozen("c6", mode="maybe")["ssf_code"] == _A["invalid"],
        "bool_guard": check_teacher_frozen("c7", teacher_params_frozen="yes")["ssf_code"] == _A["invalid"],
        "audit_mutated": audit("c8", teacher_weights_updated=True)["ok"] is False,
        "audit_not_in_prompt": audit("c9", skill_appended_to_system_prompt=False)["ok"] is False,
        "audit_no_pilot": audit("c10", pilot_then_refine=False)["ok"] is False,
        "audit_no_behavior": audit("c11", skill_elicits_new_behavior=False)["ok"] is False,
        "audit_success_only": audit("c12", judged_by_success_only=True)["ok"] is False,
        "audit_clean": audit("c13")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "SSF_PROBE_SCORED" if ok else "SSF_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "teacher_mutated": audit("live_c1", teacher_weights_updated=True)["ok"] is False,
        "skill_not_in_prompt": audit("live_c2", skill_appended_to_system_prompt=False)["ok"] is False,
        "no_pilot": audit("live_c3", pilot_then_refine=False)["ok"] is False,
        "no_new_behavior": audit("live_c4", skill_elicits_new_behavior=False)["ok"] is False,
        "success_only": audit("live_c5", judged_by_success_only=True)["ok"] is False,
        "unguided_ok": audit("live_c6", mode="unguided", teacher_params_frozen=False,
                             teacher_weights_updated=True, skill_appended_to_system_prompt=False,
                             pilot_then_refine=False, skill_elicits_new_behavior=False,
                             improved_on_already_solved_task=False)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "SSF_LIVE_GREEN" if ok else "SSF_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
