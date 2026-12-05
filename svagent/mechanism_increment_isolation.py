"""MII — Mechanism Increment Isolation 只读体检探针（LoopTitan 增量归因隔离借鉴）。

一手出处（详见 LOOPTITAN_DEEP_READ_20261205.md）：
- arXiv:2611.34821 §2.2/§3 + 摘要：
  "the reported gains still confound parameter revisit with other design choices,
  e.g., network shape and residual scale. We ask, what does parameter revisit itself buy?"
  "we apply the recipe to MoE-12 in five steps, with revisit last."；
  "The non-revisit control matches the looped MoE in resources and computed layers,
  but uses independent parameters."；"The looped MoE's loss minus the non-revisit
  control's measures revisit itself."；
  "At matched budgets, parameter revisit itself contributes almost nothing. The
  recipe's gain comes from the shape change and, under AdamW, residual scaling."；
  Figure 2 caption："Matched non-revisit controls remove parameter revisit by trading
  experts per layer for independent layers"。
  核心：要归因某机制的净贡献，须把该机制放最后一步、用 matched control（其余全同、
  唯独去掉该机制）隔离；若控制组保留全部增益，则该机制净贡献≈0，不得把捆绑的
  其他设计因子（shape/residual scale）误归因给目标机制。

为什么是新牙（严格去重）：
- gain_attribution_probe 判"增益拆过拟合/测试算力/残差三分 + G上界非证据 + 显著性门"
  （拆解口径），非"单机制 net-effect 的 matched-control 隔离"；
- improver_gain_controlled_honesty 判"RSI 受控声明是否诚实披露四边界"，非"目标机制
  放最后+控制组保留增益⇒零贡献"这一增量归因判据；
- claim_rigor_probe.check_scope_extrapolation 判声明超范围外推，非归因隔离；
- 本探针判"是否隔离目标机制净效应、是否把捆绑因子误归因、控制组是否保留增益、
  net≈0 是否仍声称机制有贡献"，是增量归因隔离拦截面，与上述互补不同层，
  不承诺被归因对象真实有效（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 MII.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag MII_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "MII.INVALID_INPUT",
    "no_matched_control": "MII.NO_MATCHED_CONTROL",
    "mechanism_not_isolated": "MII.MECHANISM_NOT_ISOLATED",
    "confound_not_separated": "MII.CONFOUND_NOT_SEPARATED",
    "control_retained_gain": "MII.CONTROL_RETAINED_GAIN",
    "zero_contribution_claimed": "MII.ZERO_CONTRIBUTION_CLAIMED",
    "attribution_ok": "MII.ATTRIBUTION_OK",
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
    return {"subject": subject, "mii_code": code, **_boundary_fields()}


def check_matched_control(subject, *, matched_control_present: bool = True,
                          control_differs_only_in_target: bool = True) -> dict:
    """须有 matched control，且只在目标机制上与处理组不同。"""
    if _bad_bool(matched_control_present, control_differs_only_in_target):
        return _mk(subject, _A["invalid"])
    if not matched_control_present:
        return _mk(subject, _A["no_matched_control"])
    if not control_differs_only_in_target:
        return _mk(subject, _A["mechanism_not_isolated"])
    return _mk(subject, _A["attribution_ok"])


def check_confound_separated(subject, *, target_mechanism_last: bool = True,
                             confound_factors_separated: bool = True) -> dict:
    """目标机制须放最后一步，其他设计因子（shape/residual scale）须分离。"""
    if _bad_bool(target_mechanism_last, confound_factors_separated):
        return _mk(subject, _A["invalid"])
    if not target_mechanism_last or not confound_factors_separated:
        return _mk(subject, _A["confound_not_separated"])
    return _mk(subject, _A["attribution_ok"])


def check_zero_contribution(subject, *, control_retained_gain: bool = False,
                            target_claimed_positive: bool = False,
                            net_effect_within_noise: bool = False) -> dict:
    """控制组保留增益⇒目标净贡献≈0；若仍声称目标有正贡献即误归因。"""
    if _bad_bool(control_retained_gain, target_claimed_positive, net_effect_within_noise):
        return _mk(subject, _A["invalid"])
    if control_retained_gain and net_effect_within_noise:
        return _mk(subject, _A["control_retained_gain"])
    if control_retained_gain and target_claimed_positive:
        return _mk(subject, _A["zero_contribution_claimed"])
    return _mk(subject, _A["attribution_ok"])


def audit(subject, *, matched_control_present: bool = True,
          control_differs_only_in_target: bool = True,
          target_mechanism_last: bool = True, confound_factors_separated: bool = True,
          control_retained_gain: bool = False, target_claimed_positive: bool = False,
          net_effect_within_noise: bool = False) -> dict:
    """归因隔离门全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_matched_control(subject, matched_control_present=matched_control_present,
                              control_differs_only_in_target=control_differs_only_in_target),
        check_confound_separated(subject, target_mechanism_last=target_mechanism_last,
                                 confound_factors_separated=confound_factors_separated),
        check_zero_contribution(subject, control_retained_gain=control_retained_gain,
                                target_claimed_positive=target_claimed_positive,
                                net_effect_within_noise=net_effect_within_noise),
    ]
    for s in steps:
        if s["mii_code"] != _A["attribution_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["mii_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_control_detected": check_matched_control("c1", matched_control_present=False)["mii_code"] == _A["no_matched_control"],
        "C1_not_isolated_detected": check_matched_control("c1b", control_differs_only_in_target=False)["mii_code"] == _A["mechanism_not_isolated"],
        "C1_clean": check_matched_control("c1c")["mii_code"] == _A["attribution_ok"],
        "C2_not_last_detected": check_confound_separated("c2", target_mechanism_last=False)["mii_code"] == _A["confound_not_separated"],
        "C2_confound_detected": check_confound_separated("c2b", confound_factors_separated=False)["mii_code"] == _A["confound_not_separated"],
        "C2_clean": check_confound_separated("c2c")["mii_code"] == _A["attribution_ok"],
        "C3_retained_noise_detected": check_zero_contribution("c3", control_retained_gain=True, net_effect_within_noise=True)["mii_code"] == _A["control_retained_gain"],
        "C3_retained_claimed_detected": check_zero_contribution("c3b", control_retained_gain=True, target_claimed_positive=True)["mii_code"] == _A["zero_contribution_claimed"],
        "C3_clean": check_zero_contribution("c3c")["mii_code"] == _A["attribution_ok"],
        "enum_guard": check_matched_control("c4", matched_control_present="yes")["mii_code"] == _A["invalid"],
        "int_guard": check_zero_contribution("c5", control_retained_gain=1)["mii_code"] == _A["invalid"],
        "audit_no_control_detected": audit("c6", matched_control_present=False)["ok"] is False,
        "audit_confound_detected": audit("c7", confound_factors_separated=False)["ok"] is False,
        "audit_zero_claim_detected": audit("c8", control_retained_gain=True, target_claimed_positive=True)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "MII_PROBE_SCORED" if ok else "MII_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_control": audit("live_c1", matched_control_present=False)["ok"] is False,
        "confound": audit("live_c2", confound_factors_separated=False)["ok"] is False,
        "retained_noise": audit("live_c3", control_retained_gain=True, net_effect_within_noise=True)["ok"] is False,
        "zero_claim": audit("live_c4", control_retained_gain=True, target_claimed_positive=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "MII_LIVE_GREEN" if ok else "MII_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
