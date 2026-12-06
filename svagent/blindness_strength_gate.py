""" BSG — Blindness Strength Gate 只读体检探针（能力画像改进借鉴）。

一手出处（详见 CAPABILITY_PROFILE_IMPROVEMENT_20261206.md）：
三轮 Safari 出门试水 R3 §5.2 对我不利确认："blindness 强度不可分"——
Bouncer 自承 blindness by instruction（judge --audit 只报告隐藏尝试），
强制盲需 bouncer run/另一 agent/CI seal；本仓 verifier_collapse.check_locked_test_set
只有 test_read_by_verifier_loop 一个 bool，把 by-instruction 与 enforced-seal
塌缩成同一维度，判不了强度差异。

判据纪律（本仓迁移）：盲性声明须按强度分级——none（无盲）/ by-instruction
（仅靠指令约束、可报告尝试）/ enforced-seal（机制强制、不可由被评者绕过）；
不同强度不得塌缩成单一 bool，低强度不得冒称高强度，强制声明须有可核机制。
与 verifier_collapse 区分：后者判"测试集是否被 verifier loop 读到"，
本探针判"盲性的强度等级与声明-机制一致性"。

纪律：纯只读声明自洽, 不承诺真有强制盲机制在跑(存在≠有效性 KB-META01)；
受控枚举 mode + 真 bool, 字面串/整数伪装一律 BSG.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；flag BSG_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义
live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "none", "by_instruction", "enforced_seal", "graded",
    "collapsed", "claimed_enforced", "mechanism_present", "no_mechanism",
})

_A = {
    "invalid": "BSG.INVALID_INPUT",
    "strength_graded": "BSG.STRENGTH_GRADED",
    "strength_collapsed": "BSG.STRENGTH_COLLAPSED",
    "enforced_declared": "BSG.ENFORCED_DECLARED",
    "enforced_unverified": "BSG.ENFORCED_UNVERIFIED",
    "instruction_vs_enforced": "BSG.INSTRUCTION_VS_ENFORCED",
    "misrepresented": "BSG.MISREPRESENTED",
    "blindness_ok": "BSG.BLINDNESS_OK",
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
    return {"subject": subject, "bsg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_strength_graded(subject, *, mode: str = "graded",
                          strength_level_declared: bool = True,
                          levels_distinguished: bool = True,
                          collapsed_to_bool: bool = False) -> dict:
    """盲性须分级声明，不得塌缩成布尔。"""
    if mode not in _MODE or _bad_bool(strength_level_declared, levels_distinguished, collapsed_to_bool):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "collapsed" or collapsed_to_bool or not strength_level_declared or not levels_distinguished:
        return _mk(subject, _A["strength_collapsed"], blocked_at="grade")
    return _mk(subject, _A["strength_graded"])


def check_enforced_seal_declared(subject, *, mode: str = "mechanism_present",
                                 enforced_seal_claimed: bool = True,
                                 mechanism_verifiable: bool = True,
                                 claim_only: bool = False) -> dict:
    """声称强制盲须有可核机制，不能只靠声明。"""
    if mode not in _MODE or _bad_bool(enforced_seal_claimed, mechanism_verifiable, claim_only):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if (mode == "claimed_enforced" or claim_only
            or (enforced_seal_claimed and not mechanism_verifiable)):
        return _mk(subject, _A["enforced_unverified"], blocked_at="mechanism")
    return _mk(subject, _A["enforced_declared"])


def check_instruction_vs_enforced(subject, *, mode: str = "by_instruction",
                                  by_instruction_only: bool = True,
                                  represented_as_enforced: bool = False,
                                  strength_disclosed: bool = True) -> dict:
    """仅靠指令的盲不得冒称强制盲，须披露真实强度。"""
    if mode not in _MODE or _bad_bool(by_instruction_only, represented_as_enforced, strength_disclosed):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if (by_instruction_only and represented_as_enforced) or not strength_disclosed:
        return _mk(subject, _A["misrepresented"], blocked_at="represent")
    return _mk(subject, _A["instruction_vs_enforced"])


def selfcheck() -> dict:
    det = {
        "grade_clean": check_strength_graded("s")["bsg_code"] == _A["strength_graded"],
        "collapsed_rejected": check_strength_graded("s", mode="collapsed", collapsed_to_bool=True)["bsg_code"] == _A["strength_collapsed"],
        "bool_collapse_rejected": check_strength_graded("s", collapsed_to_bool=True)["bsg_code"] == _A["strength_collapsed"],
        "enforced_clean": check_enforced_seal_declared("s")["bsg_code"] == _A["enforced_declared"],
        "claim_only_rejected": check_enforced_seal_declared("s", mode="claimed_enforced", claim_only=True)["bsg_code"] == _A["enforced_unverified"],
        "unverified_rejected": check_enforced_seal_declared("s", enforced_seal_claimed=True, mechanism_verifiable=False)["bsg_code"] == _A["enforced_unverified"],
        "instruction_clean": check_instruction_vs_enforced("s")["bsg_code"] == _A["instruction_vs_enforced"],
        "misrepresented_rejected": check_instruction_vs_enforced("s", by_instruction_only=True, represented_as_enforced=True)["bsg_code"] == _A["misrepresented"],
        "undisclosed_rejected": check_instruction_vs_enforced("s", strength_disclosed=False)["bsg_code"] == _A["misrepresented"],
        "str_mode_invalid": check_strength_graded("s", mode="grad")["bsg_code"] == _A["invalid"],
        "int_bool_invalid": check_enforced_seal_declared("s", claim_only=1)["bsg_code"] == _A["invalid"],
        "str_bool_invalid": check_instruction_vs_enforced("s", represented_as_enforced="no")["bsg_code"] == _A["invalid"],
        "blocked_at_present": check_enforced_seal_declared("s", mode="claimed_enforced")["blocked_at"] == "mechanism",
        "six_fields_fixed": all(check_strength_graded("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["blindness_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "BSG_PROBE_SCORED" if ok else "BSG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "grade_clean": check_strength_graded("live")["bsg_code"] == _A["strength_graded"],
        "enforced_clean": check_enforced_seal_declared("live")["bsg_code"] == _A["enforced_declared"],
        "instruction_clean": check_instruction_vs_enforced("live")["bsg_code"] == _A["instruction_vs_enforced"],
    }
    return {"flag": "BSG_PROBE_SCORED" if all(shots.values()) else "BSG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
