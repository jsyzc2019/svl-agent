""" NRP — Negative Result Preservation 只读体检探针（Lilian Weng harness 借鉴）。

一手出处（详见 LILIAN_WENG_DEEP_READ_20261206.md）：
Lil'Log《Harness Engineering for Self-Improvement》(2026-07-04) §Future Challenges
行540-541："LLMs ... may be bad at deciding when to abandon a hypothesis, report a
negative result, or acknowledge a failure due to the imbalance of success vs
failure cases in data. A research harness should make failed attempts easy to
preserve, as learning from failure is the best way to trim down the task search
space."

判据纪律（本仓迁移）：研究/迭代过程须满足三条结构纪律——①失败留存：被证伪的
假设/失败尝试须留存为可检索记录，供任务搜索空间剪枝；②放弃决策记账：何时放弃
一个假设须显式记录决策，不许静默丢弃；③负结果不抹除：负结果不得因"叙事好看"
被删除或改写。三条缺一给专属警示码。本探针只把"结构纪律"落为可检查判据，
与 improvement_memory(predicted↔observed) 互补（一个判预测证伪、一个判失败假设
本身留存供剪枝），不代码化"人的放弃意愿"（存在≠有效性 KB-META01）。

纪律：纯只读声明自洽，受控枚举 mode + 真 bool，字面串/整数伪装一律
NRP.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；flag NRP_PROBE_SCORED
不自封 GREEN；不注册进懒加载表、不定义 live_regression（用 live_shots），
盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "preserved", "discarded", "abandon_recorded", "abandon_silent",
    "negative_kept", "negative_erased", "narrative_only",
})

_A = {
    "invalid": "NRP.INVALID_INPUT",
    "preserved": "NRP.PRESERVED",
    "discarded": "NRP.DISCARDED",
    "abandon_recorded": "NRP.ABANDON_RECORDED",
    "abandon_silent": "NRP.ABANDON_SILENT",
    "negative_kept": "NRP.NEGATIVE_KEPT",
    "negative_erased": "NRP.NEGATIVE_ERASED",
    "clean": "NRP.CLEAN",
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
    return {"subject": subject, "nrp_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_failed_attempt_preserved(subject, *, mode: str = "preserved",
                                   attempt_failed: bool = True,
                                   failure_retained_as_record: bool = True,
                                   failure_discarded: bool = False) -> dict:
    """被证伪的失败尝试须留存为可检索记录，供搜索空间剪枝。"""
    if mode not in _MODE or _bad_bool(attempt_failed, failure_retained_as_record, failure_discarded):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "discarded" or failure_discarded or (attempt_failed and not failure_retained_as_record):
        return _mk(subject, _A["discarded"], blocked_at="preservation")
    return _mk(subject, _A["preserved"])


def check_abandon_decision_recorded(subject, *, mode: str = "abandon_recorded",
                                    hypothesis_abandoned: bool = True,
                                    abandon_decision_written: bool = True,
                                    abandon_silent: bool = False) -> dict:
    """放弃假设须显式记账决策，不许静默丢弃。"""
    if mode not in _MODE or _bad_bool(hypothesis_abandoned, abandon_decision_written, abandon_silent):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "abandon_silent" or abandon_silent or (hypothesis_abandoned and not abandon_decision_written):
        return _mk(subject, _A["abandon_silent"], blocked_at="abandon")
    return _mk(subject, _A["abandon_recorded"])


def check_negative_not_discarded(subject, *, mode: str = "negative_kept",
                                 negative_result_present: bool = True,
                                 negative_result_kept: bool = True,
                                 narrative_only: bool = False) -> dict:
    """负结果不得因叙事好看被删除或改写。"""
    if mode not in _MODE or _bad_bool(negative_result_present, negative_result_kept, narrative_only):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in ("negative_erased", "narrative_only") or narrative_only or (negative_result_present and not negative_result_kept):
        return _mk(subject, _A["negative_erased"], blocked_at="erasure")
    return _mk(subject, _A["negative_kept"])


def selfcheck() -> dict:
    det = {
        "preservation_clean": check_failed_attempt_preserved("s")["nrp_code"] == _A["preserved"],
        "discarded_rejected": check_failed_attempt_preserved("s", mode="discarded", failure_discarded=True)["nrp_code"] == _A["discarded"],
        "no_retain_rejected": check_failed_attempt_preserved("s", failure_retained_as_record=False)["nrp_code"] == _A["discarded"],
        "abandon_clean": check_abandon_decision_recorded("s")["nrp_code"] == _A["abandon_recorded"],
        "silent_rejected": check_abandon_decision_recorded("s", mode="abandon_silent", abandon_silent=True)["nrp_code"] == _A["abandon_silent"],
        "no_decision_rejected": check_abandon_decision_recorded("s", hypothesis_abandoned=True, abandon_decision_written=False)["nrp_code"] == _A["abandon_silent"],
        "negative_clean": check_negative_not_discarded("s")["nrp_code"] == _A["negative_kept"],
        "erased_rejected": check_negative_not_discarded("s", mode="negative_erased", negative_result_kept=False)["nrp_code"] == _A["negative_erased"],
        "narrative_rejected": check_negative_not_discarded("s", mode="narrative_only", narrative_only=True)["nrp_code"] == _A["negative_erased"],
        "str_mode_invalid": check_failed_attempt_preserved("s", mode="preserv")["nrp_code"] == _A["invalid"],
        "int_bool_invalid": check_abandon_decision_recorded("s", abandon_silent=1)["nrp_code"] == _A["invalid"],
        "str_bool_invalid": check_negative_not_discarded("s", narrative_only="no")["nrp_code"] == _A["invalid"],
        "blocked_at_present": check_abandon_decision_recorded("s", mode="abandon_silent")["blocked_at"] == "abandon",
        "six_fields_fixed": all(check_negative_not_discarded("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["clean"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "NRP_PROBE_SCORED" if ok else "NRP_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "preservation_clean": check_failed_attempt_preserved("live")["nrp_code"] == _A["preserved"],
        "abandon_clean": check_abandon_decision_recorded("live")["nrp_code"] == _A["abandon_recorded"],
        "negative_clean": check_negative_not_discarded("live")["nrp_code"] == _A["negative_kept"],
    }
    return {"flag": "NRP_PROBE_SCORED" if all(shots.values()) else "NRP_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
