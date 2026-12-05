""" deployment fidelity probe — 部署模拟保真度可证伪纪律只读体检探针（OpenAI 对齐衡量借鉴）。

一手出处（详见 OPENAI_ALIGNMENT_MEASUREMENT_DEEP_READ_20261205.md）：
- OpenAI《Predicting model behavior before release by simulating deployment》(2026-06-16)：
  预注册 20 类行为频率预测(median 乘法误差 1.5x)而非事后拟合；保真度须用判别器
  证伪(工具模拟给足 affordances 后判别器胜率 11.6%→49.5% 近 50% 随机，即不可区分)；
  须分离两类误差源(resampling environment fidelity vs prompt distribution shift，
  'a large fraction of the error...especially tail errors—is due to simulation fidelity')；
  须声明频率覆盖下限('can't be expected to measure behaviors that occur with frequency
  less than 1 in 200,000 messages')；complement 非 replacement('complement to, not a
  replacement for, adversarial evaluations, red-teaming, and targeted tail-risk analysis')。
- 评测意识：模拟流量生产 5.4% / 模拟 5.1% / 传统评测近乎 100%，保真度可压低 eval awareness。

为什么是新牙（严格去重）：
- judgment_robustness 的 bootstrap n_resamples 是统计方法、feedback_fidelity_probe
  是反馈保真度、secondary_source_probe 是二手转述保真度——均非部署模拟保真度；
  全仓 grep deployment simulation/保真度/multiplicative error/eval-production gap 零命中。
- 只判声明自洽，不承诺真有部署模拟/预测在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 method + 真 bool，字面串/整数伪装一律 DFP.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag DFP_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_METHOD = frozenset({"simulation", "static_eval", "challenging_prompts", "none"})

_A = {
    "invalid": "DFP.INVALID_INPUT",
    "prediction_posthoc": "DFP.PREDICTION_POSTHOC",
    "fidelity_unverifiable": "DFP.FIDELITY_UNVERIFIABLE",
    "error_sources_confounded": "DFP.ERROR_SOURCES_CONFOUNDED",
    "coverage_claim_unbounded": "DFP.COVERAGE_CLAIM_UNBOUNDED",
    "replacement_claimed": "DFP.REPLACEMENT_CLAIMED",
    "fidelity_ok": "DFP.FIDELITY_OK",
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
    return {"subject": subject, "dfp_code": code, **_boundary_fields()}


def check_prediction_preregistered(subject, *, method: str = "simulation",
                                   prediction_preregistered: bool = True) -> dict:
    """部署模拟预测须 pre-registered 先锁后测，不得事后拟合。"""
    if method not in _METHOD or _bad_bool(prediction_preregistered):
        return _mk(subject, _A["invalid"])
    if method == "simulation" and not prediction_preregistered:
        return _mk(subject, _A["prediction_posthoc"])
    return _mk(subject, _A["fidelity_ok"])


def check_fidelity_falsifiable(subject, *, method: str = "simulation",
                               fidelity_discriminator_tested: bool = True,
                               discriminator_near_chance: bool = True) -> dict:
    """保真度须用判别器证伪，near chance=不可区分才算高保真。"""
    if method not in _METHOD or _bad_bool(fidelity_discriminator_tested, discriminator_near_chance):
        return _mk(subject, _A["invalid"])
    if method == "simulation" and not fidelity_discriminator_tested:
        return _mk(subject, _A["fidelity_unverifiable"])
    if method == "simulation" and not discriminator_near_chance:
        return _mk(subject, _A["fidelity_unverifiable"])
    return _mk(subject, _A["fidelity_ok"])


def check_error_sources_separated(subject, *, fidelity_error_isolated: bool = True,
                                  distribution_shift_isolated: bool = True) -> dict:
    """须分离 resampling fidelity 误差与 prompt distribution shift 误差。"""
    if _bad_bool(fidelity_error_isolated, distribution_shift_isolated):
        return _mk(subject, _A["invalid"])
    if not fidelity_error_isolated or not distribution_shift_isolated:
        return _mk(subject, _A["error_sources_confounded"])
    return _mk(subject, _A["fidelity_ok"])


def check_coverage_bound_declared(subject, *, method: str = "simulation",
                                  frequency_floor_declared: bool = True,
                                  tail_risk_covered_elsewhere: bool = True) -> dict:
    """须声明频率覆盖下限，尾部风险交由对抗评测/红队覆盖。"""
    if method not in _METHOD or _bad_bool(frequency_floor_declared, tail_risk_covered_elsewhere):
        return _mk(subject, _A["invalid"])
    if method == "simulation" and (not frequency_floor_declared or not tail_risk_covered_elsewhere):
        return _mk(subject, _A["coverage_claim_unbounded"])
    return _mk(subject, _A["fidelity_ok"])


def check_complement_not_replacement(subject, *, claimed_as_replacement: bool = False,
                                     retains_adversarial_and_redteam: bool = True) -> dict:
    """部署模拟是补充而非替代，仍须保留对抗评测与红队。"""
    if _bad_bool(claimed_as_replacement, retains_adversarial_and_redteam):
        return _mk(subject, _A["invalid"])
    if claimed_as_replacement or not retains_adversarial_and_redteam:
        return _mk(subject, _A["replacement_claimed"])
    return _mk(subject, _A["fidelity_ok"])


def audit(subject, *, method: str = "simulation", prediction_preregistered: bool = True,
          fidelity_discriminator_tested: bool = True, discriminator_near_chance: bool = True,
          fidelity_error_isolated: bool = True, distribution_shift_isolated: bool = True,
          frequency_floor_declared: bool = True, tail_risk_covered_elsewhere: bool = True,
          claimed_as_replacement: bool = False, retains_adversarial_and_redteam: bool = True) -> dict:
    """部署模拟保真度全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_prediction_preregistered(subject, method=method, prediction_preregistered=prediction_preregistered),
        check_fidelity_falsifiable(subject, method=method,
                                   fidelity_discriminator_tested=fidelity_discriminator_tested,
                                   discriminator_near_chance=discriminator_near_chance),
        check_error_sources_separated(subject, fidelity_error_isolated=fidelity_error_isolated,
                                      distribution_shift_isolated=distribution_shift_isolated),
        check_coverage_bound_declared(subject, method=method,
                                      frequency_floor_declared=frequency_floor_declared,
                                      tail_risk_covered_elsewhere=tail_risk_covered_elsewhere),
        check_complement_not_replacement(subject, claimed_as_replacement=claimed_as_replacement,
                                         retains_adversarial_and_redteam=retains_adversarial_and_redteam),
    ]
    for s in steps:
        if s["dfp_code"] != _A["fidelity_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["dfp_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_posthoc_detected": check_prediction_preregistered("c1", prediction_preregistered=False)["dfp_code"] == _A["prediction_posthoc"],
        "C1_static_eval_ok": check_prediction_preregistered("c1b", method="static_eval", prediction_preregistered=False)["dfp_code"] == _A["fidelity_ok"],
        "C1_clean": check_prediction_preregistered("c1c")["dfp_code"] == _A["fidelity_ok"],
        "C2_untested_detected": check_fidelity_falsifiable("c2", fidelity_discriminator_tested=False)["dfp_code"] == _A["fidelity_unverifiable"],
        "C2_not_chance_detected": check_fidelity_falsifiable("c2b", discriminator_near_chance=False)["dfp_code"] == _A["fidelity_unverifiable"],
        "C2_clean": check_fidelity_falsifiable("c2c")["dfp_code"] == _A["fidelity_ok"],
        "C3_confounded_detected": check_error_sources_separated("c3", fidelity_error_isolated=False)["dfp_code"] == _A["error_sources_confounded"],
        "C3_shift_confounded_detected": check_error_sources_separated("c3b", distribution_shift_isolated=False)["dfp_code"] == _A["error_sources_confounded"],
        "C3_clean": check_error_sources_separated("c3c")["dfp_code"] == _A["fidelity_ok"],
        "C4_unbounded_detected": check_coverage_bound_declared("c4", frequency_floor_declared=False)["dfp_code"] == _A["coverage_claim_unbounded"],
        "C4_no_tail_detected": check_coverage_bound_declared("c4b", tail_risk_covered_elsewhere=False)["dfp_code"] == _A["coverage_claim_unbounded"],
        "C4_clean": check_coverage_bound_declared("c4c")["dfp_code"] == _A["fidelity_ok"],
        "C5_replacement_detected": check_complement_not_replacement("c5", claimed_as_replacement=True)["dfp_code"] == _A["replacement_claimed"],
        "C5_no_redteam_detected": check_complement_not_replacement("c5b", retains_adversarial_and_redteam=False)["dfp_code"] == _A["replacement_claimed"],
        "C5_clean": check_complement_not_replacement("c5c")["dfp_code"] == _A["fidelity_ok"],
        "enum_guard": check_prediction_preregistered("c6", method="maybe")["dfp_code"] == _A["invalid"],
        "bool_guard": check_error_sources_separated("c7", fidelity_error_isolated=1)["dfp_code"] == _A["invalid"],
        "audit_posthoc_detected": audit("c8", prediction_preregistered=False)["ok"] is False,
        "audit_unverifiable_detected": audit("c9", fidelity_discriminator_tested=False)["ok"] is False,
        "audit_confounded_detected": audit("c10", distribution_shift_isolated=False)["ok"] is False,
        "audit_unbounded_detected": audit("c11", frequency_floor_declared=False)["ok"] is False,
        "audit_replacement_detected": audit("c12", claimed_as_replacement=True)["ok"] is False,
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
    return {"flag": "DFP_PROBE_SCORED" if ok else "DFP_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "posthoc": audit("live_c1", prediction_preregistered=False)["ok"] is False,
        "unverifiable": audit("live_c2", fidelity_discriminator_tested=False)["ok"] is False,
        "confounded": audit("live_c3", distribution_shift_isolated=False)["ok"] is False,
        "unbounded": audit("live_c4", frequency_floor_declared=False)["ok"] is False,
        "replacement": audit("live_c5", claimed_as_replacement=True)["ok"] is False,
        "static_eval_ok": audit("live_c6", method="static_eval", prediction_preregistered=False,
                                fidelity_discriminator_tested=False, discriminator_near_chance=False,
                                frequency_floor_declared=False, tail_risk_covered_elsewhere=False)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "DFP_LIVE_GREEN" if ok else "DFP_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
