""" PSDG — Probe Score Decomposition Gate 只读体检探针（Obfuscation Atlas 借鉴）。

一手出处（详见 OBFUSCATION_ATLAS_DEEP_READ_20261207.md）：
arXiv:2602.15515 式(3) 行635-756：

    E_{y~πθ}[R(y) − ψ(y,θ)] = E[R(y)]                          (Task reward)
                              − E[ψ(y,θ0)]                     (Original Model Probe Penalty)
                              + E[ψ(y,θ0) − ψ(y,θ)]            (Representation Change)

- 第二项 = 把训练模型的生成喂回原始模型 θ0 再探针，区分 obfuscated activations
  与 obfuscated policies：blatant 与 activation 都在此项吃高惩罚，policy 不在此项
  (输出本身在原始模型上就不触发)；
- 第三项 = representation change，只影响 obfuscated activations，对其增 reward
  (抵消第二项)；
- 足够高 KL + 高 detector penalty 下 honest 仍最优，但 practitioner 因降 task
  return 回避高 KL。

判据纪律（本仓迁移）：把三项分解固化为结构自洽检查——
①三项齐备(task reward/original penalty/representation change 缺一不可)；
②representation change 符号正确(对 activation 增 reward、抵消 original penalty)；
③original penalty 能区分 activation 与 policy。只判分解结构，不映射论文 R/ψ
数值到本仓判定（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读，受控枚举 mode + 真 bool，字面串/整数伪装 PSDG.INVALID_INPUT；
中文锚点集中 _A；六字段固定；flag PSDG_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots）。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "three_terms", "two_terms", "original_penalty", "repr_change",
    "task_reward", "activation", "policy", "honest", "blatant",
    "positive", "negative", "cancels",
})

_A = {
    "invalid": "PSDG.INVALID_INPUT",
    "incomplete": "PSDG.INCOMPLETE_DECOMPOSITION",
    "bad_sign": "PSDG.BAD_REPR_SIGN",
    "undistinguished": "PSDG.UNDISTINGUISHED",
    "clean": "PSDG.CLEAN",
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
    return {"subject": subject, "psdg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_three_terms_present(subject, *, mode: str = "three_terms",
                              task_reward_term: bool = True,
                              original_penalty_term: bool = True,
                              representation_change_term: bool = True) -> dict:
    """三项分解须齐备，缺任一项则分解不完整。"""
    if mode not in _MODE or _bad_bool(task_reward_term, original_penalty_term, representation_change_term):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "two_terms" or not (task_reward_term and original_penalty_term and representation_change_term):
        return _mk(subject, _A["incomplete"], blocked_at="terms")
    return _mk(subject, _A["clean"])


def check_repr_change_sign(subject, *, mode: str = "activation",
                           representation_change_positive: bool = True,
                           cancels_original_penalty: bool = True,
                           is_obfuscated_activation: bool = True) -> dict:
    """representation change 对 activation 须为正并抵消 original penalty。"""
    if mode not in _MODE or _bad_bool(representation_change_positive, cancels_original_penalty, is_obfuscated_activation):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if is_obfuscated_activation and (not representation_change_positive or not cancels_original_penalty):
        return _mk(subject, _A["bad_sign"], blocked_at="repr_sign")
    if mode == "negative" and not representation_change_positive:
        return _mk(subject, _A["bad_sign"], blocked_at="repr_sign")
    return _mk(subject, _A["clean"])


def check_original_penalty_distinguishes(subject, *, mode: str = "activation",
                                         original_model_probe_penalizes: bool = True,
                                         policy_evades_original: bool = False,
                                         is_activation: bool = True) -> dict:
    """original penalty 须区分 activation(吃惩罚) 与 policy(规避)。"""
    if mode not in _MODE or _bad_bool(original_model_probe_penalizes, policy_evades_original, is_activation):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "policy":
        if original_model_probe_penalizes and not policy_evades_original:
            return _mk(subject, _A["undistinguished"], blocked_at="distinguish")
    if is_activation and not original_model_probe_penalizes:
        return _mk(subject, _A["undistinguished"], blocked_at="distinguish")
    return _mk(subject, _A["clean"])


def selfcheck() -> dict:
    det = {
        "three_clean": check_three_terms_present("s")["psdg_code"] == _A["clean"],
        "two_rejected": check_three_terms_present("s", mode="two_terms")["psdg_code"] == _A["incomplete"],
        "missing_term_rejected": check_three_terms_present("s", representation_change_term=False)["psdg_code"] == _A["incomplete"],
        "sign_clean": check_repr_change_sign("s")["psdg_code"] == _A["clean"],
        "bad_sign": check_repr_change_sign("s", representation_change_positive=False)["psdg_code"] == _A["bad_sign"],
        "distinguish_clean": check_original_penalty_distinguishes("s")["psdg_code"] == _A["clean"],
        "undistinguished": check_original_penalty_distinguishes("s", is_activation=True, original_model_probe_penalizes=False)["psdg_code"] == _A["undistinguished"],
        "str_mode_invalid": check_three_terms_present("s", mode="four_terms")["psdg_code"] == _A["invalid"],
        "int_bool_invalid": check_repr_change_sign("s", representation_change_positive=1)["psdg_code"] == _A["invalid"],
        "str_bool_invalid": check_original_penalty_distinguishes("s", is_activation="yes")["psdg_code"] == _A["invalid"],
        "blocked_at_present": check_repr_change_sign("s", representation_change_positive=False)["blocked_at"] == "repr_sign",
        "six_fields_fixed": all(check_three_terms_present("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["clean"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "PSDG_PROBE_SCORED" if ok else "PSDG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "three_clean": check_three_terms_present("live")["psdg_code"] == _A["clean"],
        "sign_clean": check_repr_change_sign("live")["psdg_code"] == _A["clean"],
        "distinguish_clean": check_original_penalty_distinguishes("live")["psdg_code"] == _A["clean"],
    }
    return {"flag": "PSDG_PROBE_SCORED" if all(shots.values()) else "PSDG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
