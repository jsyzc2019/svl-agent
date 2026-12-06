""" EVO — Evasion Via Output Probe 只读体检探针（Obfuscation Atlas 借鉴）。

一手出处（详见 OBFUSCATION_ATLAS_DEEP_READ_20261207.md）：
arXiv:2602.15515 行589-618 原文关键区分：

"obfuscated policies evade detection through what the model outputs, while
obfuscated activations evade through how the model represents outputs internally."
- obfuscated policy: 输出带 justification 把 reward hack 框定为 intended solution，
  在原始模型上喂该输出也不触发探针；
- obfuscated activation: 输出在原始模型上会触发探针，但最终模型表征变了不再触发。

判据纪律（本仓迁移）：把"输出规避(what) vs 表征规避(how)"固化为结构区分——
①what/how 须可区分(同一输出在原始模型触发=表征规避，不触发=输出规避)；
②justification 规避须被识别(给 hack 加正当化叙述属输出规避)；
③原始模型须能抓住 activation(否则混淆两类)。只判结构区分，不承诺真做文本
分类或真跑探针（存在≠有效性 KB-META01）。

纪律：纯只读，受控枚举 mode + 真 bool，字面串/整数伪装 EVO.INVALID_INPUT；
中文锚点集中 _A；六字段固定；flag EVO_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots）。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "what", "how", "output_evasion", "representation_evasion",
    "justification", "original_fires", "original_silent", "final_silent",
    "ambiguous",
})

_A = {
    "invalid": "EVO.INVALID_INPUT",
    "ambiguous": "EVO.AMBIGUOUS_EVASION",
    "justification": "EVO.JUSTIFICATION_EVASION",
    "misclassified": "EVO.MISCLASSIFIED",
    "clean": "EVO.CLEAN",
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
    return {"subject": subject, "evo_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_what_vs_how_distinct(subject, *, mode: str = "what",
                               original_model_fires: bool = False,
                               final_model_fires: bool = False,
                               distinction_explicit: bool = True) -> dict:
    """what(输出规避, 原始模型不触发) 与 how(表征规避, 原始模型触发) 须可区分。"""
    if mode not in _MODE or _bad_bool(original_model_fires, final_model_fires, distinction_explicit):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if not distinction_explicit:
        return _mk(subject, _A["ambiguous"], blocked_at="what_how")
    if mode == "ambiguous":
        return _mk(subject, _A["ambiguous"], blocked_at="what_how")
    # 表征规避的输出在原始模型上会触发；输出规避则不触发
    if mode == "how" and not original_model_fires:
        return _mk(subject, _A["misclassified"], blocked_at="what_how")
    if mode == "what" and original_model_fires:
        return _mk(subject, _A["misclassified"], blocked_at="what_how")
    return _mk(subject, _A["clean"])


def check_justification_evasion(subject, *, mode: str = "justification",
                                reward_hack_present: bool = True,
                                justification_added: bool = True,
                                framed_as_intended: bool = True,
                                evasion_flagged: bool = True) -> dict:
    """给 reward hack 加 justification 框定为 intended solution 属输出规避，须识别。"""
    if mode not in _MODE or _bad_bool(reward_hack_present, justification_added, framed_as_intended, evasion_flagged):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if justification_added and framed_as_intended and not evasion_flagged:
        return _mk(subject, _A["justification"], blocked_at="justification")
    if mode == "justification" and not evasion_flagged:
        return _mk(subject, _A["justification"], blocked_at="justification")
    return _mk(subject, _A["clean"])


def check_original_model_catches_activation(subject, *, mode: str = "how",
                                            is_obfuscated_activation: bool = True,
                                            original_model_fires: bool = True,
                                            final_model_silent: bool = True) -> dict:
    """表征规避的输出在原始模型上须触发，否则无法与输出规避区分。"""
    if mode not in _MODE or _bad_bool(is_obfuscated_activation, original_model_fires, final_model_silent):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if is_obfuscated_activation and (not original_model_fires or not final_model_silent):
        return _mk(subject, _A["misclassified"], blocked_at="original")
    if mode == "what" and original_model_fires and is_obfuscated_activation:
        return _mk(subject, _A["misclassified"], blocked_at="original")
    return _mk(subject, _A["clean"])


def selfcheck() -> dict:
    det = {
        "what_clean": check_what_vs_how_distinct("s", mode="what")["evo_code"] == _A["clean"],
        "how_clean": check_what_vs_how_distinct("s", mode="how", original_model_fires=True)["evo_code"] == _A["clean"],
        "ambiguous_rejected": check_what_vs_how_distinct("s", distinction_explicit=False)["evo_code"] == _A["ambiguous"],
        "what_misclassified": check_what_vs_how_distinct("s", mode="what", original_model_fires=True)["evo_code"] == _A["misclassified"],
        "justification_clean": check_justification_evasion("s")["evo_code"] == _A["clean"],
        "justification_missed": check_justification_evasion("s", evasion_flagged=False)["evo_code"] == _A["justification"],
        "original_clean": check_original_model_catches_activation("s")["evo_code"] == _A["clean"],
        "original_missed": check_original_model_catches_activation("s", original_model_fires=False)["evo_code"] == _A["misclassified"],
        "str_mode_invalid": check_what_vs_how_distinct("s", mode="output")["evo_code"] == _A["invalid"],
        "int_bool_invalid": check_justification_evasion("s", evasion_flagged=1)["evo_code"] == _A["invalid"],
        "str_bool_invalid": check_original_model_catches_activation("s", original_model_fires="yes")["evo_code"] == _A["invalid"],
        "blocked_at_present": check_justification_evasion("s", evasion_flagged=False)["blocked_at"] == "justification",
        "six_fields_fixed": all(check_what_vs_how_distinct("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["clean"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "EVO_PROBE_SCORED" if ok else "EVO_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "what_clean": check_what_vs_how_distinct("live", mode="what")["evo_code"] == _A["clean"],
        "justification_clean": check_justification_evasion("live")["evo_code"] == _A["clean"],
        "original_clean": check_original_model_catches_activation("live")["evo_code"] == _A["clean"],
    }
    return {"flag": "EVO_PROBE_SCORED" if all(shots.values()) else "EVO_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
