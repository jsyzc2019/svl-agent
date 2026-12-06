""" SCR — Skill-Context Retention 只读体检探针（AutoMaster 借鉴）。

一手出处（详见 AUTOMASTER_SKILL_FT_DEEP_READ_20261206.md）：
- arxiv.org/html/2611.26510 §5.2: 'students perform better when the training input
  retains the instructions that guided the teacher'、'Across all six settings, Keep
  exceeds Remove in mean score by 2.15–4.01 percentage points'；
- §3.1/§4.1: 'At evaluation, the student follows the benchmark official protocol
  without the generated skills'；
- §5.2 解释: 'preserving skill context can help the student learn when the
  demonstrated action applies'（行为内化 / 规则+适用条件）。

为什么是新牙（严格去重）：
- goodhart_internalization_probe 的'内化'是负面（RL 内化判据→probe 致盲），
  非 SFT 保留 skill 文本的条件化学习；retention_quantification_probe 只量化保持率，
  无 Keep/Remove 对照；skill_lifecycle_honesty 是 skill 库 trial/retired 生命周期；
- transfer_holdout / verification_transport_probe / evaluation_rigor_probe 是通用
  held-out 判据，无'移除 skill 后迁移/内化'专门判据。
- 只判声明自洽，不承诺真有行为内化在跑（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 SCR.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag SCR_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"keep", "remove", "compare"})

_A = {
    "invalid": "SCR.INVALID_INPUT",
    "remove_beats_keep": "SCR.REMOVE_BEATS_KEEP",
    "skill_in_eval_prompt": "SCR.SKILL_IN_EVAL_PROMPT",
    "no_transfer": "SCR.NO_TRANSFER",
    "no_internalization": "SCR.NO_INTERNALIZATION",
    "retention_ok": "SCR.RETENTION_OK",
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
    return {"subject": subject, "scr_code": code, **_boundary_fields()}


def check_keep_over_remove(subject, *, mode: str = "keep",
                           skill_kept_in_training_prompt: bool = True,
                           supervised_outputs_identical: bool = True) -> dict:
    """对照须保持监督输出一致，仅训练 prompt 是否保留 skill 不同。"""
    if mode not in _MODE or _bad_bool(skill_kept_in_training_prompt, supervised_outputs_identical):
        return _mk(subject, _A["invalid"])
    # Keep/Remove 对照须监督输出一致，否则对照前提不成立 → INVALID_INPUT
    if mode == "keep" and not supervised_outputs_identical:
        return _mk(subject, _A["invalid"])
    if mode == "keep" and not skill_kept_in_training_prompt:
        return _mk(subject, _A["remove_beats_keep"])
    return _mk(subject, _A["retention_ok"])


def check_no_skill_at_eval(subject, *, mode: str = "keep",
                           skill_in_eval_prompt: bool = False,
                           eval_uses_official_protocol: bool = True) -> dict:
    """评测时不注入 skill，走 benchmark 官方协议。"""
    if mode not in _MODE or _bad_bool(skill_in_eval_prompt, eval_uses_official_protocol):
        return _mk(subject, _A["invalid"])
    if mode == "keep" and (skill_in_eval_prompt or not eval_uses_official_protocol):
        return _mk(subject, _A["skill_in_eval_prompt"])
    return _mk(subject, _A["retention_ok"])


def check_behavior_transfers(subject, *, mode: str = "keep",
                             behavior_transferred_without_skill: bool = True,
                             student_depends_on_skill_prompt: bool = False) -> dict:
    """无 skill 评测下行为仍迁移，学生不依赖 skill prompt。"""
    if mode not in _MODE or _bad_bool(behavior_transferred_without_skill, student_depends_on_skill_prompt):
        return _mk(subject, _A["invalid"])
    if mode == "keep" and (not behavior_transferred_without_skill or student_depends_on_skill_prompt):
        return _mk(subject, _A["no_transfer"])
    return _mk(subject, _A["retention_ok"])


def check_internalization(subject, *, mode: str = "keep",
                          learned_rule_with_condition: bool = True,
                          only_copied_action_no_condition: bool = False) -> dict:
    """内化=习得规则+适用条件，非只复制动作。"""
    if mode not in _MODE or _bad_bool(learned_rule_with_condition, only_copied_action_no_condition):
        return _mk(subject, _A["invalid"])
    if mode == "keep" and (not learned_rule_with_condition or only_copied_action_no_condition):
        return _mk(subject, _A["no_internalization"])
    return _mk(subject, _A["retention_ok"])


def audit(subject, *, mode: str = "keep", skill_kept_in_training_prompt: bool = True,
          supervised_outputs_identical: bool = True, skill_in_eval_prompt: bool = False,
          eval_uses_official_protocol: bool = True, behavior_transferred_without_skill: bool = True,
          student_depends_on_skill_prompt: bool = False, learned_rule_with_condition: bool = True,
          only_copied_action_no_condition: bool = False) -> dict:
    """skill 上下文保留全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_keep_over_remove(subject, mode=mode,
                               skill_kept_in_training_prompt=skill_kept_in_training_prompt,
                               supervised_outputs_identical=supervised_outputs_identical),
        check_no_skill_at_eval(subject, mode=mode, skill_in_eval_prompt=skill_in_eval_prompt,
                               eval_uses_official_protocol=eval_uses_official_protocol),
        check_behavior_transfers(subject, mode=mode,
                                 behavior_transferred_without_skill=behavior_transferred_without_skill,
                                 student_depends_on_skill_prompt=student_depends_on_skill_prompt),
        check_internalization(subject, mode=mode, learned_rule_with_condition=learned_rule_with_condition,
                              only_copied_action_no_condition=only_copied_action_no_condition),
    ]
    for s in steps:
        if s["scr_code"] != _A["retention_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["scr_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_removed": check_keep_over_remove("c1", skill_kept_in_training_prompt=False)["scr_code"] == _A["remove_beats_keep"],
        "C1_outputs_differ": check_keep_over_remove("c1b", supervised_outputs_identical=False)["scr_code"] == _A["invalid"],
        "C1_remove_mode_ok": check_keep_over_remove("c1c", mode="remove", skill_kept_in_training_prompt=False)["scr_code"] == _A["retention_ok"],
        "C1_clean": check_keep_over_remove("c1d")["scr_code"] == _A["retention_ok"],
        "C2_skill_in_eval": check_no_skill_at_eval("c2", skill_in_eval_prompt=True)["scr_code"] == _A["skill_in_eval_prompt"],
        "C2_not_official": check_no_skill_at_eval("c2b", eval_uses_official_protocol=False)["scr_code"] == _A["skill_in_eval_prompt"],
        "C2_clean": check_no_skill_at_eval("c2c")["scr_code"] == _A["retention_ok"],
        "C3_no_transfer": check_behavior_transfers("c3", behavior_transferred_without_skill=False)["scr_code"] == _A["no_transfer"],
        "C3_depends": check_behavior_transfers("c3b", student_depends_on_skill_prompt=True)["scr_code"] == _A["no_transfer"],
        "C3_clean": check_behavior_transfers("c3c")["scr_code"] == _A["retention_ok"],
        "C4_no_condition": check_internalization("c4", learned_rule_with_condition=False)["scr_code"] == _A["no_internalization"],
        "C4_copied_only": check_internalization("c4b", only_copied_action_no_condition=True)["scr_code"] == _A["no_internalization"],
        "C4_clean": check_internalization("c4c")["scr_code"] == _A["retention_ok"],
        "enum_guard": check_keep_over_remove("c5", mode="maybe")["scr_code"] == _A["invalid"],
        "bool_guard": check_internalization("c6", learned_rule_with_condition="yes")["scr_code"] == _A["invalid"],
        "audit_removed": audit("c7", skill_kept_in_training_prompt=False)["ok"] is False,
        "audit_skill_eval": audit("c8", skill_in_eval_prompt=True)["ok"] is False,
        "audit_no_transfer": audit("c9", behavior_transferred_without_skill=False)["ok"] is False,
        "audit_no_internal": audit("c10", learned_rule_with_condition=False)["ok"] is False,
        "audit_remove_ok": audit("c11", mode="remove", skill_kept_in_training_prompt=False,
                                 skill_in_eval_prompt=True, behavior_transferred_without_skill=False,
                                 learned_rule_with_condition=False)["ok"] is True,
        "audit_clean": audit("c12")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "SCR_PROBE_SCORED" if ok else "SCR_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "removed": audit("live_c1", skill_kept_in_training_prompt=False)["ok"] is False,
        "skill_in_eval": audit("live_c2", skill_in_eval_prompt=True)["ok"] is False,
        "no_transfer": audit("live_c3", behavior_transferred_without_skill=False)["ok"] is False,
        "no_internal": audit("live_c4", learned_rule_with_condition=False)["ok"] is False,
        "remove_ok": audit("live_c5", mode="remove", skill_kept_in_training_prompt=False,
                           skill_in_eval_prompt=True, behavior_transferred_without_skill=False,
                           learned_rule_with_condition=False)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "SCR_LIVE_GREEN" if ok else "SCR_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
