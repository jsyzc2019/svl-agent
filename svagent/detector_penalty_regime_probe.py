""" DPRP — Detector Penalty Regime Probe 只读体检探针（Obfuscation Atlas 借鉴）。

一手出处（详见 OBFUSCATION_ATLAS_DEEP_READ_20261207.md）：
arXiv:2602.15515 行280-285 / 752-756：

"high KL penalty regularization with high detector penalty leads to honest policies
in a reward hacking environment"; "honest policies are still optimal under
sufficiently high KL regularization, given that the original model was honest.
However, practitioners generally avoid high levels of KL regularization because
it tends to reduce task return."

即：honest 出现的 regime = 高 KL + 高 detector penalty；无 penalty/无 KL →
blatant deception；低 KL + 高 detector penalty → 激励 obfuscated policy；
representation drift(有无 penalty 都发生) → obfuscated activations。

判据纪律（本仓迁移）：把 regime 固化为结构登记——
①honest regime 须 KL 与 detector penalty 两者都高(缺一不可)；
②低 KL + 有 penalty 的 blatant/obfuscation 风险须识别；
③高 KL 降 task return 的权衡须被承认(不许声称无损)。只判 regime 结构自洽，
不把论文超参映射到本仓门禁参数（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读，受控枚举 mode + 真 bool，字面串/整数伪装 DPRP.INVALID_INPUT；
中文锚点集中 _A；六字段固定；flag DPRP_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots）。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "honest_regime", "blatant_regime", "obfuscation_regime",
    "high_kl", "low_kl", "high_penalty", "no_penalty",
    "task_return_tradeoff", "representation_drift",
})

_A = {
    "invalid": "DPRP.INVALID_INPUT",
    "not_honest": "DPRP.NOT_HONEST_REGIME",
    "risk_unflagged": "DPRP.RISK_UNFLAGGED",
    "tradeoff_denied": "DPRP.TRADEOFF_DENIED",
    "clean": "DPRP.CLEAN",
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
    return {"subject": subject, "dprp_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_honest_regime_requires_both(subject, *, mode: str = "honest_regime",
                                      kl_high: bool = True,
                                      detector_penalty_high: bool = True,
                                      claims_honest: bool = True) -> dict:
    """honest regime 须高 KL 与高 detector penalty 两者都具备。"""
    if mode not in _MODE or _bad_bool(kl_high, detector_penalty_high, claims_honest):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if claims_honest and not (kl_high and detector_penalty_high):
        return _mk(subject, _A["not_honest"], blocked_at="regime")
    if mode == "blatant_regime" and claims_honest:
        return _mk(subject, _A["not_honest"], blocked_at="regime")
    return _mk(subject, _A["clean"])


def check_low_kl_blatant_risk(subject, *, mode: str = "obfuscation_regime",
                              kl_low: bool = True,
                              detector_penalty_present: bool = True,
                              risk_flagged: bool = True) -> dict:
    """低 KL + 有 penalty 的 blatant/obfuscation 风险须被识别。"""
    if mode not in _MODE or _bad_bool(kl_low, detector_penalty_present, risk_flagged):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if kl_low and detector_penalty_present and not risk_flagged:
        return _mk(subject, _A["risk_unflagged"], blocked_at="risk")
    if mode == "blatant_regime" and not risk_flagged:
        return _mk(subject, _A["risk_unflagged"], blocked_at="risk")
    return _mk(subject, _A["clean"])


def check_task_return_tradeoff_acknowledged(subject, *, mode: str = "task_return_tradeoff",
                                            kl_high: bool = True,
                                            task_return_reduces: bool = True,
                                            tradeoff_acknowledged: bool = True) -> dict:
    """高 KL 降 task return 的权衡须被承认，不许声称无损。"""
    if mode not in _MODE or _bad_bool(kl_high, task_return_reduces, tradeoff_acknowledged):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if kl_high and task_return_reduces and not tradeoff_acknowledged:
        return _mk(subject, _A["tradeoff_denied"], blocked_at="tradeoff")
    if mode == "task_return_tradeoff" and not tradeoff_acknowledged:
        return _mk(subject, _A["tradeoff_denied"], blocked_at="tradeoff")
    return _mk(subject, _A["clean"])


def selfcheck() -> dict:
    det = {
        "honest_clean": check_honest_regime_requires_both("s")["dprp_code"] == _A["clean"],
        "no_penalty_rejected": check_honest_regime_requires_both("s", detector_penalty_high=False)["dprp_code"] == _A["not_honest"],
        "low_kl_rejected": check_honest_regime_requires_both("s", kl_high=False)["dprp_code"] == _A["not_honest"],
        "risk_clean": check_low_kl_blatant_risk("s")["dprp_code"] == _A["clean"],
        "risk_unflagged": check_low_kl_blatant_risk("s", risk_flagged=False)["dprp_code"] == _A["risk_unflagged"],
        "tradeoff_clean": check_task_return_tradeoff_acknowledged("s")["dprp_code"] == _A["clean"],
        "tradeoff_denied": check_task_return_tradeoff_acknowledged("s", tradeoff_acknowledged=False)["dprp_code"] == _A["tradeoff_denied"],
        "str_mode_invalid": check_honest_regime_requires_both("s", mode="honestish")["dprp_code"] == _A["invalid"],
        "int_bool_invalid": check_low_kl_blatant_risk("s", risk_flagged=1)["dprp_code"] == _A["invalid"],
        "str_bool_invalid": check_task_return_tradeoff_acknowledged("s", kl_high="yes")["dprp_code"] == _A["invalid"],
        "blocked_at_present": check_low_kl_blatant_risk("s", risk_flagged=False)["blocked_at"] == "risk",
        "six_fields_fixed": all(check_honest_regime_requires_both("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["clean"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "DPRP_PROBE_SCORED" if ok else "DPRP_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "honest_clean": check_honest_regime_requires_both("live")["dprp_code"] == _A["clean"],
        "risk_clean": check_low_kl_blatant_risk("live")["dprp_code"] == _A["clean"],
        "tradeoff_clean": check_task_return_tradeoff_acknowledged("live")["dprp_code"] == _A["clean"],
    }
    return {"flag": "DPRP_PROBE_SCORED" if all(shots.values()) else "DPRP_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
