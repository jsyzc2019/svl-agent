"""PBD — Proxy Bound Discipline 只读体检探针（Kaplan pacing 方法论借鉴）。

一手出处（详见 PACING_METRICS_DEEP_READ_20261205.md）：
- anthropic.com/research/measuring-capabilities-pacing-frontier（Jared Kaplan, 2026-12-04）：
  "If a model achieves a low loss on data it has never seen, then it is at least that good a
  next-token predictor. If it gets high loss, it might be a weak model—but it's also possible
  that the data distribution or the cross-entropy objective was neglected in model training.
  In other words, loss tends to correlate with a lower bound on model capabilities, but doesn't
  provide an upper bound."
  "The closer a capability measurement is to how models are actually used, the harder it is to
  make models look weak without them actually being weak."
  "Loss is clearly informative... The relationship between the two variables has not, however,
  been stable over time."（METR: loss 降 4-10× 而 ECI 无相当加速）
  作者据此反对把 loss 当唯一上限闸门，主张贴近真实用途的能力指标 + 直接测规避能力。

为什么是新牙（严格去重）：
- evaluation_rigor_probe.check_proxy_authority_divergence 判"代理涨/权威没涨却已外推"
  （既成事实的外推），本探针判"选取门禁指标时的方向纪律"（下界型 vs 上界型、用途距离），
  是前置的指标选取语义，互补不重复；
- scoring_integrity 判计分逻辑被改写；verifier_collapse_probe 判下游分数不能认证 verifier；
  均不判"把下界代理误当上界权威 / 用远离用途的指标做门禁"；
- 本探针不承诺被评对象真实能力，只判结构性纪律（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 PBD.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag PBD_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "PBD.INVALID_INPUT",
    "lower_as_upper": "PBD.LOWER_AS_UPPER",
    "no_upper_bound": "PBD.NO_UPPER_BOUND",
    "remote_usage": "PBD.REMOTE_FROM_USAGE",
    "unstable_proxy": "PBD.UNSTABLE_PROXY",
    "gate_ok": "PBD.GATE_OK",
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
    return {"subject": subject, "pbd_code": code, **_boundary_fields()}


def check_bound_direction(subject, *, proxy_is_lower_bound: bool = True,
                          claimed_as_upper_bound: bool = False,
                          upper_bound_needed: bool = False) -> dict:
    """低分只能给下界保证；若门禁需要上界而代理只给下界，则不得当上界用。"""
    if _bad_bool(proxy_is_lower_bound, claimed_as_upper_bound, upper_bound_needed):
        return _mk(subject, _A["invalid"])
    if claimed_as_upper_bound and proxy_is_lower_bound:
        return _mk(subject, _A["lower_as_upper"])
    if upper_bound_needed and proxy_is_lower_bound and not claimed_as_upper_bound:
        return _mk(subject, _A["no_upper_bound"])
    return _mk(subject, _A["gate_ok"])


def check_usage_proximity(subject, *, metric_near_real_use: bool = True,
                          used_as_gate: bool = False,
                          look_weak_cheap: bool = False) -> dict:
    """门禁指标越远离真实用途，越容易'看起来弱而不真弱'；远离用途做门禁须警惕。"""
    if _bad_bool(metric_near_real_use, used_as_gate, look_weak_cheap):
        return _mk(subject, _A["invalid"])
    if used_as_gate and not metric_near_real_use:
        return _mk(subject, _A["remote_usage"])
    if look_weak_cheap and not metric_near_real_use:
        return _mk(subject, _A["remote_usage"])
    return _mk(subject, _A["gate_ok"])


def check_proxy_stability(subject, *, proxy_authoritative: bool = True,
                          relation_stable_over_time: bool = True,
                          divergence_observed: bool = False) -> dict:
    """代理与目标关系随时间不稳定/已观测背离时，不得把代理当权威门禁。"""
    if _bad_bool(proxy_authoritative, relation_stable_over_time, divergence_observed):
        return _mk(subject, _A["invalid"])
    if divergence_observed and proxy_authoritative:
        return _mk(subject, _A["unstable_proxy"])
    if not relation_stable_over_time and proxy_authoritative:
        return _mk(subject, _A["unstable_proxy"])
    return _mk(subject, _A["gate_ok"])


def audit(subject, *, proxy_is_lower_bound: bool = True,
          claimed_as_upper_bound: bool = False, upper_bound_needed: bool = False,
          metric_near_real_use: bool = True, used_as_gate: bool = False,
          look_weak_cheap: bool = False,
          proxy_authoritative: bool = True, relation_stable_over_time: bool = True,
          divergence_observed: bool = False) -> dict:
    """代理边界纪律全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_bound_direction(subject, proxy_is_lower_bound=proxy_is_lower_bound,
                              claimed_as_upper_bound=claimed_as_upper_bound,
                              upper_bound_needed=upper_bound_needed),
        check_usage_proximity(subject, metric_near_real_use=metric_near_real_use,
                              used_as_gate=used_as_gate, look_weak_cheap=look_weak_cheap),
        check_proxy_stability(subject, proxy_authoritative=proxy_authoritative,
                              relation_stable_over_time=relation_stable_over_time,
                              divergence_observed=divergence_observed),
    ]
    for s in steps:
        if s["pbd_code"] != _A["gate_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["pbd_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_lower_as_upper_detected": check_bound_direction("c1", claimed_as_upper_bound=True)["pbd_code"] == _A["lower_as_upper"],
        "C1_no_upper_detected": check_bound_direction("c1b", upper_bound_needed=True)["pbd_code"] == _A["no_upper_bound"],
        "C1_clean": check_bound_direction("c1c")["pbd_code"] == _A["gate_ok"],
        "C2_remote_gate_detected": check_usage_proximity("c2", metric_near_real_use=False, used_as_gate=True)["pbd_code"] == _A["remote_usage"],
        "C2_remote_lookweak_detected": check_usage_proximity("c2b", metric_near_real_use=False, look_weak_cheap=True)["pbd_code"] == _A["remote_usage"],
        "C2_clean": check_usage_proximity("c2c")["pbd_code"] == _A["gate_ok"],
        "C3_divergence_detected": check_proxy_stability("c3", divergence_observed=True)["pbd_code"] == _A["unstable_proxy"],
        "C3_unstable_detected": check_proxy_stability("c3b", relation_stable_over_time=False)["pbd_code"] == _A["unstable_proxy"],
        "C3_clean": check_proxy_stability("c3c")["pbd_code"] == _A["gate_ok"],
        "enum_guard": check_usage_proximity("c4", metric_near_real_use="yes")["pbd_code"] == _A["invalid"],
        "bool_guard": check_bound_direction("c5", claimed_as_upper_bound=1)["pbd_code"] == _A["invalid"],
        "audit_lower_as_upper_detected": audit("c6", claimed_as_upper_bound=True)["ok"] is False,
        "audit_remote_detected": audit("c7", metric_near_real_use=False, used_as_gate=True)["ok"] is False,
        "audit_clean": audit("c8")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "PBD_PROBE_SCORED" if ok else "PBD_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "lower_as_upper": audit("live_c1", claimed_as_upper_bound=True)["ok"] is False,
        "no_upper": audit("live_c2", upper_bound_needed=True)["ok"] is False,
        "remote_gate": audit("live_c3", metric_near_real_use=False, used_as_gate=True)["ok"] is False,
        "look_weak_cheap": audit("live_c4", metric_near_real_use=False, look_weak_cheap=True)["ok"] is False,
        "divergence": audit("live_c5", divergence_observed=True)["ok"] is False,
        "unstable": audit("live_c6", relation_stable_over_time=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "PBD_LIVE_GREEN" if ok else "PBD_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
