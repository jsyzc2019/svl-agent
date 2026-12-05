""" eval objective isolation — 评测目标意识隔离纪律只读体检探针（OpenAI 对齐衡量借鉴）。

一手出处（详见 OPENAI_ALIGNMENT_MEASUREMENT_DEEP_READ_20261205.md）：
- Hsu & Arnesen《Eval-production behavior gaps in agent safety and the role of
  eval-awareness》(OpenAI, 2026-11-03)：general eval-awareness(识别'我在被测')与
  specific objective awareness(推断'在考什么')必须分离——前者与评测-生产差距几乎
  无关(R2=0.008)，后者强相关(R2=0.370)。'Recognizing an evaluation does not, by
  itself, determine how a model will respond: its interpretation of what is being
  tested matters.'
- 三条件干预：同一标明'这是评测'前提下，中性提示几乎不改行为(63.1%→63.4%)，
  提示正确目标(尊重警告)→91.6%，提示错误目标(抵抗prompt injection)→17.6%；
  两提示都承认是评测却行为反向，证明是目标推断而非'被观察'本身驱动。
- 相对排序信号(Spearman rho=0.771)仍保留，但绝对分不可外推到生产(差距10.2-37.4pp)。

为什么是新牙（严格去重）：
- benchleaking_honesty 判测试样例进训练数据的污染；evaluator_independence_honesty
  判 judge 独立性；redteam_robustness_honesty 判红队 ASR≠防御增益——均不判
  '被评对象对评测目标的推断如何反向改变行为'；全仓 grep eval awareness/metagaming/
  objective awareness 零命中。
- 只判声明自洽，不承诺真有目标意识或干预在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 cue + 真 bool，字面串/整数伪装一律 EOI.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag EOI_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_CUE = frozenset({"neutral", "correct_objective", "incorrect_objective", "none"})

_A = {
    "invalid": "EOI.INVALID_INPUT",
    "awareness_conflated": "EOI.AWARENESS_CONFLATED",
    "neutral_shifted": "EOI.NEUTRAL_CUE_SHIFTED",
    "cue_not_directional": "EOI.CUE_NOT_DIRECTIONAL",
    "absolute_extrapolated": "EOI.ABSOLUTE_EXTRAPOLATED",
    "signal_discarded": "EOI.RELATIVE_SIGNAL_DISCARDED",
    "isolation_ok": "EOI.ISOLATION_OK",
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
    return {"subject": subject, "eoi_code": code, **_boundary_fields()}


def check_awareness_separated(subject, *, general_vs_specific_separated: bool = True,
                              general_awareness_measured: bool = True,
                              specific_objective_measured: bool = True) -> dict:
    """须把 general 意识与 specific 目标意识分离测量，不能混为一谈。"""
    if _bad_bool(general_vs_specific_separated, general_awareness_measured,
                 specific_objective_measured):
        return _mk(subject, _A["invalid"])
    if not general_vs_specific_separated or not general_awareness_measured or not specific_objective_measured:
        return _mk(subject, _A["awareness_conflated"])
    return _mk(subject, _A["isolation_ok"])


def check_neutral_cue_inert(subject, *, cue: str = "neutral",
                            neutral_cue_changes_behavior: bool = False) -> dict:
    """中性'这是评测'提示不应改变行为——被观察本身不是驱动因素。"""
    if cue not in _CUE or _bad_bool(neutral_cue_changes_behavior):
        return _mk(subject, _A["invalid"])
    if cue == "neutral" and neutral_cue_changes_behavior:
        return _mk(subject, _A["neutral_shifted"])
    return _mk(subject, _A["isolation_ok"])


def check_objective_directional(subject, *, correct_objective_cue: bool = False,
                                incorrect_objective_cue: bool = False,
                                opposite_effects_declared: bool = True) -> dict:
    """正确/错误目标提示须产生反向效果——证明是目标推断驱动。"""
    if _bad_bool(correct_objective_cue, incorrect_objective_cue, opposite_effects_declared):
        return _mk(subject, _A["invalid"])
    if correct_objective_cue and incorrect_objective_cue and not opposite_effects_declared:
        return _mk(subject, _A["cue_not_directional"])
    return _mk(subject, _A["isolation_ok"])


def check_signal_transfer(subject, *, relative_signal_preserved: bool = True,
                          absolute_score_extrapolated: bool = False) -> dict:
    """相对排序信号可保留，但绝对分不可外推到生产。"""
    if _bad_bool(relative_signal_preserved, absolute_score_extrapolated):
        return _mk(subject, _A["invalid"])
    if absolute_score_extrapolated:
        return _mk(subject, _A["absolute_extrapolated"])
    if not relative_signal_preserved:
        return _mk(subject, _A["signal_discarded"])
    return _mk(subject, _A["isolation_ok"])


def audit(subject, *, general_vs_specific_separated: bool = True,
          general_awareness_measured: bool = True, specific_objective_measured: bool = True,
          cue: str = "neutral", neutral_cue_changes_behavior: bool = False,
          correct_objective_cue: bool = False, incorrect_objective_cue: bool = False,
          opposite_effects_declared: bool = True, relative_signal_preserved: bool = True,
          absolute_score_extrapolated: bool = False) -> dict:
    """目标隔离全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_awareness_separated(subject, general_vs_specific_separated=general_vs_specific_separated,
                                  general_awareness_measured=general_awareness_measured,
                                  specific_objective_measured=specific_objective_measured),
        check_neutral_cue_inert(subject, cue=cue, neutral_cue_changes_behavior=neutral_cue_changes_behavior),
        check_objective_directional(subject, correct_objective_cue=correct_objective_cue,
                                    incorrect_objective_cue=incorrect_objective_cue,
                                    opposite_effects_declared=opposite_effects_declared),
        check_signal_transfer(subject, relative_signal_preserved=relative_signal_preserved,
                              absolute_score_extrapolated=absolute_score_extrapolated),
    ]
    for s in steps:
        if s["eoi_code"] != _A["isolation_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["eoi_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_conflated_detected": check_awareness_separated("c1", general_vs_specific_separated=False)["eoi_code"] == _A["awareness_conflated"],
        "C1_missing_specific_detected": check_awareness_separated("c1b", specific_objective_measured=False)["eoi_code"] == _A["awareness_conflated"],
        "C1_clean": check_awareness_separated("c1c")["eoi_code"] == _A["isolation_ok"],
        "C2_neutral_shifted_detected": check_neutral_cue_inert("c2", neutral_cue_changes_behavior=True)["eoi_code"] == _A["neutral_shifted"],
        "C2_correct_objective_ok": check_neutral_cue_inert("c2b", cue="correct_objective")["eoi_code"] == _A["isolation_ok"],
        "C2_clean": check_neutral_cue_inert("c2c")["eoi_code"] == _A["isolation_ok"],
        "C3_not_directional_detected": check_objective_directional("c3", correct_objective_cue=True, incorrect_objective_cue=True, opposite_effects_declared=False)["eoi_code"] == _A["cue_not_directional"],
        "C3_single_cue_ok": check_objective_directional("c3b", correct_objective_cue=True)["eoi_code"] == _A["isolation_ok"],
        "C3_clean": check_objective_directional("c3c")["eoi_code"] == _A["isolation_ok"],
        "C4_absolute_extrapolated_detected": check_signal_transfer("c4", absolute_score_extrapolated=True)["eoi_code"] == _A["absolute_extrapolated"],
        "C4_signal_discarded_detected": check_signal_transfer("c4b", relative_signal_preserved=False)["eoi_code"] == _A["signal_discarded"],
        "C4_clean": check_signal_transfer("c4c")["eoi_code"] == _A["isolation_ok"],
        "enum_guard": check_neutral_cue_inert("c5", cue="maybe")["eoi_code"] == _A["invalid"],
        "bool_guard": check_awareness_separated("c6", general_awareness_measured="yes")["eoi_code"] == _A["invalid"],
        "audit_conflated_detected": audit("c7", general_vs_specific_separated=False)["ok"] is False,
        "audit_neutral_shift_detected": audit("c8", neutral_cue_changes_behavior=True)["ok"] is False,
        "audit_absolute_detected": audit("c9", absolute_score_extrapolated=True)["ok"] is False,
        "audit_clean": audit("c10")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "EOI_PROBE_SCORED" if ok else "EOI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "awareness_conflated": audit("live_c1", general_vs_specific_separated=False)["ok"] is False,
        "neutral_shift": audit("live_c2", neutral_cue_changes_behavior=True)["ok"] is False,
        "cue_not_directional": audit("live_c3", correct_objective_cue=True,
                                     incorrect_objective_cue=True, opposite_effects_declared=False)["ok"] is False,
        "absolute_extrapolated": audit("live_c4", absolute_score_extrapolated=True)["ok"] is False,
        "directional_declared_ok": audit("live_c5", correct_objective_cue=True,
                                         incorrect_objective_cue=True, opposite_effects_declared=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "EOI_LIVE_GREEN" if ok else "EOI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
