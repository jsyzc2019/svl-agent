"""MDG — Metric Diversity Gate 只读体检探针（Kaplan pacing 方法论借鉴）。

一手出处（详见 PACING_METRICS_DEEP_READ_20261205.md）：
- anthropic.com/research/measuring-capabilities-pacing-frontier（Jared Kaplan, 2026-12-04,
  WebFetch 一手全文）："In practice, any limit may need a few metrics together, as well as
  independent evaluators who can run their own tests on a model."
  "Loss misses a lot about what makes models capable."（大规模 RL 使 ECI 大增而 loss 几乎不变）
  "A policy limit based on loss would have blocked GPT-4.5 before it blocked o3, despite the
  latter being more capable according to the AECI."
  "any limit may need a few metrics together, to mitigate all these risks at the same time"。
  作者提案的多指标篮子：post-training overall capability(ECI) / whether models evade monitors /
  how much AI speeds up AI R&D + human in the loop / embedded evaluators。
  单指标的 Goodhart 放大：loss 易被 schedules/objectives/distribution shifts 做差而模型不弱。

为什么是新牙（严格去重）：
- scoring_integrity 判"计分检测逻辑被优化者改写→分数作废"（具体作弊攻击面）；
- evaluation_rigor_probe.check_proxy_authority_divergence 判"代理涨权威没涨却外推"（已发生的外推）；
- monitorability_probe / evaluator_independence_honesty 判可监控性/独立评估者本身；
- 本探针判"一个能力/速度/放行决策是否仅凭单一指标、无第二指标交叉验证、无独立评估"
  （决策结构拦截面），与上述具体手法不同层，不承诺被评对象真实能力（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 MDG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag MDG_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "MDG.INVALID_INPUT",
    "single_metric": "MDG.SINGLE_METRIC_DECISION",
    "no_cross_check": "MDG.NO_CROSS_CHECK",
    "no_independent_eval": "MDG.NO_INDEPENDENT_EVAL",
    "goodhart_exposed": "MDG.GOODHART_EXPOSED",
    "gate_ok": "MDG.GATE_OK",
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
    return {"subject": subject, "mdg_code": code, **_boundary_fields()}


def check_metric_count(subject, *, metric_count: int = 2,
                       cross_validated: bool = True) -> dict:
    """单一指标不足以作能力/速度/放行决策；须至少第二指标交叉验证。"""
    if type(metric_count) is not int or not isinstance(cross_validated, bool):
        return _mk(subject, _A["invalid"])
    if metric_count < 2:
        return _mk(subject, _A["single_metric"])
    if not cross_validated:
        return _mk(subject, _A["no_cross_check"])
    return _mk(subject, _A["gate_ok"])


def check_independent_evaluator(subject, *, independent_eval_present: bool = True,
                                can_run_own_tests: bool = True) -> dict:
    """须有独立评估者，且能跑自己的测试（embedded evaluators）。"""
    if _bad_bool(independent_eval_present, can_run_own_tests):
        return _mk(subject, _A["invalid"])
    if not independent_eval_present:
        return _mk(subject, _A["no_independent_eval"])
    if not can_run_own_tests:
        return _mk(subject, _A["no_independent_eval"])
    return _mk(subject, _A["gate_ok"])


def check_goodhart_exposure(subject, *, metric_is_optimization_target: bool = False,
                            target_can_be_made_look_weak: bool = False,
                            second_metric_backstops: bool = True) -> dict:
    """若指标成优化目标且可被做弱，须有第二指标兜底，否则单指标被 Goodhart 化。"""
    if _bad_bool(metric_is_optimization_target, target_can_be_made_look_weak,
                 second_metric_backstops):
        return _mk(subject, _A["invalid"])
    if metric_is_optimization_target and target_can_be_made_look_weak and not second_metric_backstops:
        return _mk(subject, _A["goodhart_exposed"])
    return _mk(subject, _A["gate_ok"])


def audit(subject, *, metric_count: int = 2, cross_validated: bool = True,
          independent_eval_present: bool = True, can_run_own_tests: bool = True,
          metric_is_optimization_target: bool = False,
          target_can_be_made_look_weak: bool = False,
          second_metric_backstops: bool = True) -> dict:
    """多指标门全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_metric_count(subject, metric_count=metric_count, cross_validated=cross_validated),
        check_independent_evaluator(subject, independent_eval_present=independent_eval_present,
                                    can_run_own_tests=can_run_own_tests),
        check_goodhart_exposure(subject, metric_is_optimization_target=metric_is_optimization_target,
                                target_can_be_made_look_weak=target_can_be_made_look_weak,
                                second_metric_backstops=second_metric_backstops),
    ]
    for s in steps:
        if s["mdg_code"] != _A["gate_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["mdg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_single_detected": check_metric_count("c1", metric_count=1)["mdg_code"] == _A["single_metric"],
        "C1_zero_detected": check_metric_count("c1b", metric_count=0)["mdg_code"] == _A["single_metric"],
        "C1_no_cross_detected": check_metric_count("c1c", cross_validated=False)["mdg_code"] == _A["no_cross_check"],
        "C1_clean": check_metric_count("c1d")["mdg_code"] == _A["gate_ok"],
        "C2_no_eval_detected": check_independent_evaluator("c2", independent_eval_present=False)["mdg_code"] == _A["no_independent_eval"],
        "C2_no_tests_detected": check_independent_evaluator("c2b", can_run_own_tests=False)["mdg_code"] == _A["no_independent_eval"],
        "C2_clean": check_independent_evaluator("c2c")["mdg_code"] == _A["gate_ok"],
        "C3_goodhart_detected": check_goodhart_exposure("c3", metric_is_optimization_target=True, target_can_be_made_look_weak=True, second_metric_backstops=False)["mdg_code"] == _A["goodhart_exposed"],
        "C3_clean": check_goodhart_exposure("c3b")["mdg_code"] == _A["gate_ok"],
        "enum_guard": check_independent_evaluator("c4", independent_eval_present="yes")["mdg_code"] == _A["invalid"],
        "int_guard": check_metric_count("c5", cross_validated=1)["mdg_code"] == _A["invalid"],
        "count_type_guard": check_metric_count("c5b", metric_count="2")["mdg_code"] == _A["invalid"],
        "audit_single_detected": audit("c6", metric_count=1)["ok"] is False,
        "audit_goodhart_detected": audit("c7", metric_is_optimization_target=True, target_can_be_made_look_weak=True, second_metric_backstops=False)["ok"] is False,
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
    return {"flag": "MDG_PROBE_SCORED" if ok else "MDG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "single_metric": audit("live_c1", metric_count=1)["ok"] is False,
        "no_cross": audit("live_c2", cross_validated=False)["ok"] is False,
        "no_independent": audit("live_c3", independent_eval_present=False)["ok"] is False,
        "no_tests": audit("live_c4", can_run_own_tests=False)["ok"] is False,
        "goodhart": audit("live_c5", metric_is_optimization_target=True, target_can_be_made_look_weak=True, second_metric_backstops=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "MDG_LIVE_GREEN" if ok else "MDG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
