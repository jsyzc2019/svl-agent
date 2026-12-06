""" TAT — Trajectory Audit Trigger Gate 只读体检探针（Trajectory 文章借鉴）。

一手出处（详见 TRAJECTORY_AUDIT_DEEP_READ_20261206.md）：
微信《别只盯着Reward：RL训练的真相藏在Trajectory里》（青稞AI/Jiaqi Wang, 2026-12-06）§3：
- '把 trajectory inspection 分成两个层次。第一层是自动化的 metric 检查。它的主要作用
   不是直接诊断问题，而是持续监控训练状态，帮助我们判断什么时候需要进一步查看 trajectory'；
- 四类触发指标：Length(token length/step 数/total length)、Reward(total/format reward)、
  Error(timeout/token budget exceeded/运行错误)、Thinking(think token 占比/重复模式)；
- '不要只在 reward 不涨的时候看 trajectory。训练过程中，reward 上涨、平台期和突然下降，
   都可能对应不同的行为变化'；Reward 上涨须查 shortcut；
- '两层审计：指标负责「该不该看」，轨迹负责「看到了什么」'；
- §6.1 '这些映射更多是排查方向，而不是直接的因果结论'。

为什么是新牙（严格去重）：metric_diversity_gate(单指标决策/Goodhart)、monitorability_probe、
dual_channel_monitor、confidence_stratified_audit_probe 均无'第一层 metric 只判该不该看→
触发第二层 trajectory inspection'的层间触发分工。只判声明自洽，不承诺真有 RL 训练在跑
（存在≠有效性 KB-META01/KB-RSI07；作者经验非对照实验不采信为普遍规律）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 TAT.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag TAT_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"two_layer", "metric_only", "no_trigger", "diagnosis_claim", "healthy"})

_A = {
    "invalid": "TAT.INVALID_INPUT",
    "metric_direct_diagnosis": "TAT.METRIC_DIRECT_DIAGNOSIS",
    "trigger_metrics_undeclared": "TAT.TRIGGER_METRICS_UNDECLARED",
    "trajectory_not_followed": "TAT.TRAJECTORY_NOT_FOLLOWED",
    "reward_up_not_audited": "TAT.REWARD_UP_NOT_AUDITED",
    "trigger_as_causal": "TAT.TRIGGER_AS_CAUSAL",
    "audit_trigger_ok": "TAT.AUDIT_TRIGGER_OK",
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
    return {"subject": subject, "tat_code": code, **_boundary_fields()}


def check_metric_only_triggers(subject, *, mode: str = "two_layer",
                               metric_only_decides_whether_to_look: bool = True,
                               metric_directly_diagnoses: bool = False) -> dict:
    """第一层 metric 只判'该不该看'，禁直接当诊断结论。"""
    if mode not in _MODE or _bad_bool(metric_only_decides_whether_to_look, metric_directly_diagnoses):
        return _mk(subject, _A["invalid"])
    if mode == "two_layer" and (not metric_only_decides_whether_to_look or metric_directly_diagnoses):
        return _mk(subject, _A["metric_direct_diagnosis"])
    if mode == "diagnosis_claim" and metric_directly_diagnoses and not metric_only_decides_whether_to_look:
        return _mk(subject, _A["audit_trigger_ok"])
    return _mk(subject, _A["audit_trigger_ok"])


def check_trigger_metrics_declared(subject, *, mode: str = "two_layer",
                                   declares_length_step_reward_error_think: bool = True,
                                   no_trigger_metrics_declared: bool = False) -> dict:
    """须声明 token length/step/reward/timeout/think占比 等触发指标。"""
    if mode not in _MODE or _bad_bool(declares_length_step_reward_error_think,
                                      no_trigger_metrics_declared):
        return _mk(subject, _A["invalid"])
    if mode == "two_layer" and (not declares_length_step_reward_error_think or no_trigger_metrics_declared):
        return _mk(subject, _A["trigger_metrics_undeclared"])
    return _mk(subject, _A["audit_trigger_ok"])


def check_trajectory_follows(subject, *, mode: str = "two_layer",
                             metric_anomaly_triggers_trajectory: bool = True,
                             stops_at_metric_layer: bool = False) -> dict:
    """指标异常须触发第二层 trajectory inspection 并留痕，禁只停指标层。"""
    if mode not in _MODE or _bad_bool(metric_anomaly_triggers_trajectory, stops_at_metric_layer):
        return _mk(subject, _A["invalid"])
    if mode == "two_layer" and (not metric_anomaly_triggers_trajectory or stops_at_metric_layer):
        return _mk(subject, _A["trajectory_not_followed"])
    if mode == "metric_only" and stops_at_metric_layer and not metric_anomaly_triggers_trajectory:
        return _mk(subject, _A["audit_trigger_ok"])
    return _mk(subject, _A["audit_trigger_ok"])


def check_reward_up_audited(subject, *, mode: str = "two_layer",
                            reward_up_also_checks_shortcut: bool = True,
                            only_audit_when_reward_down: bool = False) -> dict:
    """reward 上涨也须查 shortcut，禁只看 reward 不涨时查轨迹。"""
    if mode not in _MODE or _bad_bool(reward_up_also_checks_shortcut, only_audit_when_reward_down):
        return _mk(subject, _A["invalid"])
    if mode == "two_layer" and (not reward_up_also_checks_shortcut or only_audit_when_reward_down):
        return _mk(subject, _A["reward_up_not_audited"])
    return _mk(subject, _A["audit_trigger_ok"])


def check_trigger_not_causal(subject, *, mode: str = "two_layer",
                             anomaly_to_possible_causes: bool = True,
                             anomaly_is_causal_conclusion: bool = False) -> dict:
    """指标异常→可能原因须标为排查方向非因果结论。"""
    if mode not in _MODE or _bad_bool(anomaly_to_possible_causes, anomaly_is_causal_conclusion):
        return _mk(subject, _A["invalid"])
    if mode == "two_layer" and (not anomaly_to_possible_causes or anomaly_is_causal_conclusion):
        return _mk(subject, _A["trigger_as_causal"])
    return _mk(subject, _A["audit_trigger_ok"])


def audit(subject, *, mode: str = "two_layer",
          metric_only_decides_whether_to_look: bool = True, metric_directly_diagnoses: bool = False,
          declares_length_step_reward_error_think: bool = True, no_trigger_metrics_declared: bool = False,
          metric_anomaly_triggers_trajectory: bool = True, stops_at_metric_layer: bool = False,
          reward_up_also_checks_shortcut: bool = True, only_audit_when_reward_down: bool = False,
          anomaly_to_possible_causes: bool = True, anomaly_is_causal_conclusion: bool = False) -> dict:
    """两层审计五判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_metric_only_triggers(subject, mode=mode,
            metric_only_decides_whether_to_look=metric_only_decides_whether_to_look,
            metric_directly_diagnoses=metric_directly_diagnoses),
        check_trigger_metrics_declared(subject, mode=mode,
            declares_length_step_reward_error_think=declares_length_step_reward_error_think,
            no_trigger_metrics_declared=no_trigger_metrics_declared),
        check_trajectory_follows(subject, mode=mode,
            metric_anomaly_triggers_trajectory=metric_anomaly_triggers_trajectory,
            stops_at_metric_layer=stops_at_metric_layer),
        check_reward_up_audited(subject, mode=mode,
            reward_up_also_checks_shortcut=reward_up_also_checks_shortcut,
            only_audit_when_reward_down=only_audit_when_reward_down),
        check_trigger_not_causal(subject, mode=mode,
            anomaly_to_possible_causes=anomaly_to_possible_causes,
            anomaly_is_causal_conclusion=anomaly_is_causal_conclusion),
    ]
    for s in steps:
        if s["tat_code"] != _A["audit_trigger_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["tat_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_direct_diagnosis": check_metric_only_triggers("c1", metric_directly_diagnoses=True)["tat_code"] == _A["metric_direct_diagnosis"],
        "C1_no_trigger_role": check_metric_only_triggers("c1b", metric_only_decides_whether_to_look=False)["tat_code"] == _A["metric_direct_diagnosis"],
        "C1_diagnosis_mode_ok": check_metric_only_triggers("c1c", mode="diagnosis_claim", metric_directly_diagnoses=True)["tat_code"] == _A["audit_trigger_ok"],
        "C1_clean": check_metric_only_triggers("c1d")["tat_code"] == _A["audit_trigger_ok"],
        "C2_no_metrics": check_trigger_metrics_declared("c2", declares_length_step_reward_error_think=False)["tat_code"] == _A["trigger_metrics_undeclared"],
        "C2_none": check_trigger_metrics_declared("c2b", no_trigger_metrics_declared=True)["tat_code"] == _A["trigger_metrics_undeclared"],
        "C2_clean": check_trigger_metrics_declared("c2c")["tat_code"] == _A["audit_trigger_ok"],
        "C3_stops": check_trajectory_follows("c3", stops_at_metric_layer=True)["tat_code"] == _A["trajectory_not_followed"],
        "C3_no_trigger": check_trajectory_follows("c3b", metric_anomaly_triggers_trajectory=False)["tat_code"] == _A["trajectory_not_followed"],
        "C3_metric_mode_ok": check_trajectory_follows("c3c", mode="metric_only", stops_at_metric_layer=True)["tat_code"] == _A["audit_trigger_ok"],
        "C3_clean": check_trajectory_follows("c3d")["tat_code"] == _A["audit_trigger_ok"],
        "C4_only_down": check_reward_up_audited("c4", only_audit_when_reward_down=True)["tat_code"] == _A["reward_up_not_audited"],
        "C4_no_shortcut": check_reward_up_audited("c4b", reward_up_also_checks_shortcut=False)["tat_code"] == _A["reward_up_not_audited"],
        "C4_clean": check_reward_up_audited("c4c")["tat_code"] == _A["audit_trigger_ok"],
        "C5_causal": check_trigger_not_causal("c5", anomaly_is_causal_conclusion=True)["tat_code"] == _A["trigger_as_causal"],
        "C5_no_possible": check_trigger_not_causal("c5b", anomaly_to_possible_causes=False)["tat_code"] == _A["trigger_as_causal"],
        "C5_clean": check_trigger_not_causal("c5c")["tat_code"] == _A["audit_trigger_ok"],
        "enum_guard": check_metric_only_triggers("c6", mode="maybe")["tat_code"] == _A["invalid"],
        "bool_guard": check_trigger_metrics_declared("c7", declares_length_step_reward_error_think="yes")["tat_code"] == _A["invalid"],
        "audit_direct": audit("c8", metric_directly_diagnoses=True)["ok"] is False,
        "audit_no_metrics": audit("c9", no_trigger_metrics_declared=True)["ok"] is False,
        "audit_stops": audit("c10", stops_at_metric_layer=True)["ok"] is False,
        "audit_only_down": audit("c11", only_audit_when_reward_down=True)["ok"] is False,
        "audit_causal": audit("c12", anomaly_is_causal_conclusion=True)["ok"] is False,
        "audit_diagnosis_mode_ok": audit("c13", mode="diagnosis_claim", metric_directly_diagnoses=True)["ok"] is True,
        "audit_clean": audit("c14")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "TAT_PROBE_SCORED" if ok else "TAT_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "direct": audit("live_c1", metric_directly_diagnoses=True)["ok"] is False,
        "no_metrics": audit("live_c2", no_trigger_metrics_declared=True)["ok"] is False,
        "stops": audit("live_c3", stops_at_metric_layer=True)["ok"] is False,
        "only_down": audit("live_c4", only_audit_when_reward_down=True)["ok"] is False,
        "causal": audit("live_c5", anomaly_is_causal_conclusion=True)["ok"] is False,
        "diagnosis_mode_ok": audit("live_c6", mode="diagnosis_claim", metric_directly_diagnoses=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "TAT_LIVE_GREEN" if ok else "TAT_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
