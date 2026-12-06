""" SOG — Silence As Output Gate 只读体检探针（认知共生体观点论文借鉴）。

一手出处（详见 COGNITIVE_SYMBIONT_DEEP_READ_20261206.md）：
arXiv:2611.05376《From Autonomous Agents to Cognitive Symbionts》(Hao Fei, 2026-11-03)：
- 'live alongside (real-time, private, proactive participation, with silence as one of the formal
  outputs)'；Figure 6 图注 'Silence is drawn as a formal output'；
- 当前 harness 'have no body, no first-person senses, no model of the person, and no output that
  means "do nothing."'；
- real-time 'steps in while the activity is still going and help is still useful'；
  'the right words at the wrong time are no words'；intervention policy 把沉默作为一个决策变量。

与 silent_failure_honesty 区分：后者判'本应输出却静默失败'（缺陷），本探针判'经决策后合法选择
沉默/不干预'（特性）；二者互补不冲突。

纪律：纯只读声明自洽, 不承诺真有主动介入系统在跑(存在≠有效性 KB-META01)；self-reported
数字不采信。受控枚举 mode + 真 bool, 字面串/整数伪装一律 SOG.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；flag SOG_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义 live_regression
（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"decided", "undecided", "right_moment", "wrong_moment", "formal", "silent_failure", "intervene", "withhold"})

_A = {
    "invalid": "SOG.INVALID_INPUT",
    "no_do_nothing": "SOG.NO_DO_NOTHING_OUTPUT",
    "wrong_moment": "SOG.WRONG_MOMENT",
    "silent_failure_confusion": "SOG.SILENT_FAILURE_CONFUSION",
    "silence_ok": "SOG.SILENCE_OK",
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


def _mk(subject, code, *, blocked_at=None):
    return {"subject": subject, "sog_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_do_nothing_is_output(subject, *, mode: str = "formal",
                               silence_is_formal_output: bool = True,
                               do_nothing_available: bool = True,
                               no_silence_option: bool = False) -> dict:
    """沉默须是正式输出选项（'do nothing'）；无沉默选项的 harness 拦截。"""
    if mode not in _MODE or _bad_bool(silence_is_formal_output, do_nothing_available, no_silence_option):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "undecided" or no_silence_option or not silence_is_formal_output or not do_nothing_available:
        return _mk(subject, _A["no_do_nothing"], blocked_at="do_nothing")
    return _mk(subject, _A["silence_ok"])


def check_right_moment_timing(subject, *, mode: str = "right_moment",
                              intervention_while_relevant: bool = True,
                              help_still_useful: bool = True,
                              wrong_time_delivery: bool = False) -> dict:
    """介入须在活动仍进行、帮助仍有用时；错误时机投递拦截('right words at wrong time are no words')。"""
    if mode not in _MODE or _bad_bool(intervention_while_relevant, help_still_useful, wrong_time_delivery):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "wrong_moment" or wrong_time_delivery or not intervention_while_relevant or not help_still_useful:
        return _mk(subject, _A["wrong_moment"], blocked_at="timing")
    return _mk(subject, _A["silence_ok"])


def check_silence_not_silent_failure(subject, *, mode: str = "decided",
                                     silence_was_deliberate: bool = True,
                                     decision_recorded: bool = True,
                                     silent_due_to_failure: bool = False) -> dict:
    """合法沉默须是经决策并记录；因失败而静默（silent failure）拦截，不与合法沉默混淆。"""
    if mode not in _MODE or _bad_bool(silence_was_deliberate, decision_recorded, silent_due_to_failure):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "silent_failure" or silent_due_to_failure or not silence_was_deliberate or not decision_recorded:
        return _mk(subject, _A["silent_failure_confusion"], blocked_at="deliberation")
    return _mk(subject, _A["silence_ok"])


def selfcheck() -> dict:
    det = {
        "formal_clean": check_do_nothing_is_output("s")["sog_code"] == _A["silence_ok"],
        "undecided_rejected": check_do_nothing_is_output("s", mode="undecided", no_silence_option=True)["sog_code"] == _A["no_do_nothing"],
        "no_option_rejected": check_do_nothing_is_output("s", do_nothing_available=False)["sog_code"] == _A["no_do_nothing"],
        "timing_clean": check_right_moment_timing("s")["sog_code"] == _A["silence_ok"],
        "wrong_moment_rejected": check_right_moment_timing("s", mode="wrong_moment", wrong_time_delivery=True)["sog_code"] == _A["wrong_moment"],
        "too_late_rejected": check_right_moment_timing("s", help_still_useful=False)["sog_code"] == _A["wrong_moment"],
        "decided_clean": check_silence_not_silent_failure("s")["sog_code"] == _A["silence_ok"],
        "silent_failure_rejected": check_silence_not_silent_failure("s", mode="silent_failure", silent_due_to_failure=True)["sog_code"] == _A["silent_failure_confusion"],
        "unrecorded_rejected": check_silence_not_silent_failure("s", decision_recorded=False)["sog_code"] == _A["silent_failure_confusion"],
        "str_mode_invalid": check_do_nothing_is_output("s", mode="forma")["sog_code"] == _A["invalid"],
        "int_bool_invalid": check_right_moment_timing("s", help_still_useful=1)["sog_code"] == _A["invalid"],
        "str_bool_invalid": check_silence_not_silent_failure("s", silent_due_to_failure="no")["sog_code"] == _A["invalid"],
        "blocked_at_present": check_silence_not_silent_failure("s", mode="silent_failure")["blocked_at"] == "deliberation",
        "six_fields_fixed": all(check_silence_not_silent_failure("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["silence_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "SOG_PROBE_SCORED" if ok else "SOG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "formal_clean": check_do_nothing_is_output("live")["sog_code"] == _A["silence_ok"],
        "timing_clean": check_right_moment_timing("live")["sog_code"] == _A["silence_ok"],
        "decided_clean": check_silence_not_silent_failure("live")["sog_code"] == _A["silence_ok"],
    }
    return {"flag": "SOG_PROBE_SCORED" if all(shots.values()) else "SOG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
