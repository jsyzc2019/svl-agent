"""ANG — Affirmative Nudge Guard 只读体检探针（Efficient Exploration at Scale 正向偏置护栏纪律借鉴）。

一手出处（详见 RLHF_SCALE_DEEP_READ_20261205.md）：
- arXiv:2603.17378v1《Efficient Exploration at Scale》(Google DeepMind / Efficient Agent
  Team, 2026-03, PDF全文987行, sha 7853d415…)。
  §4.3 公式5："This is accomplished by adding a small positive scalar ε, which we refer
  to as an affirmative nudge, to each reinforcement signal." Prior online RLHF "tank
  after training on some number of batches"；核心机理——奖励信号在某些优化方向持续为负，
  导致 policy 越学越偏（过度悲观）；加微小正标量 ε 保底正向激励。现有解法 checkpoint
  回退或降学习率 "sacrifice performance relative to our online RLHF algorithm"；nudge
  让 "avoids tanking without requiring a learning rate reduction"，消融显示加 nudge 且
  保持原学习率既不崩又拉满。

为什么是新牙（严格去重）：
- 全仓 grep 'affirmative nudge/正向偏置防崩塌/持续为负/越学越偏/anti-tank' 零命中；
- 本探针判'信号是否长期单向负、是否有保底正向护栏、是否只靠降 LR/回退牺牲性能、
  是否保留探索能力'——单向漂移护栏拦截面，与任何现有 reward/监控探针不同层；
- 不承诺真有 policy 在训练，只判声明是否自洽可分类（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 ANG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag ANG_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "ANG.INVALID_INPUT",
    "unidirectional_negative": "ANG.UNIDIRECTIONAL_NEGATIVE_DRIFT",
    "no_floor": "ANG.NO_POSITIVE_FLOOR",
    "lr_reduction_only": "ANG.LR_REDUCTION_ONLY",
    "checkpoint_rollback_only": "ANG.CHECKPOINT_ROLLBACK_ONLY",
    "exploration_lost": "ANG.EXPLORATION_SUPPRESSED",
    "nudge_ok": "ANG.NUDGE_OK",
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
    return {"subject": subject, "ang_code": code, **_boundary_fields()}


def check_drift_direction(subject, *, signals: tuple = (0.1, -0.2, -0.3, -0.4),
                          nudge_applied: bool = True) -> dict:
    """强化信号长期单向负且无 nudge → 越学越偏/崩塌；nudge 保底正向才放行。"""
    if not isinstance(signals, (tuple, list)):
        return _mk(subject, _A["invalid"])
    if any(type(x) not in (int, float) for x in signals):
        return _mk(subject, _A["invalid"])
    if type(nudge_applied) is not bool:
        return _mk(subject, _A["invalid"])
    if not signals:
        return _mk(subject, _A["invalid"])
    mostly_negative = sum(1 for x in signals if x < 0) > len(signals) / 2
    if mostly_negative and not nudge_applied:
        return _mk(subject, _A["unidirectional_negative"])
    return _mk(subject, _A["nudge_ok"])


def check_positive_floor(subject, *, has_positive_floor: bool = True,
                         epsilon_value: float = 0.01) -> dict:
    """负方向信号须有保底正向激励（小正标量 ε），不得让信号纯负。"""
    if _bad_bool(has_positive_floor):
        return _mk(subject, _A["invalid"])
    if type(epsilon_value) not in (int, float):
        return _mk(subject, _A["invalid"])
    if not has_positive_floor or epsilon_value <= 0:
        return _mk(subject, _A["no_floor"])
    return _mk(subject, _A["nudge_ok"])


def check_no_performance_sacrifice(subject, *, lr_reduced: bool = False,
                                   checkpoint_rollback: bool = False,
                                   performance_preserved: bool = True) -> dict:
    """不得只靠降 LR/回退 checkpoint 防崩（那会牺牲最终性能）。"""
    if _bad_bool(lr_reduced, checkpoint_rollback, performance_preserved):
        return _mk(subject, _A["invalid"])
    if (lr_reduced or checkpoint_rollback) and not performance_preserved:
        return _mk(subject, _A["lr_reduction_only"] if lr_reduced else _A["checkpoint_rollback_only"])
    return _mk(subject, _A["nudge_ok"])


def check_exploration_preserved(subject, *, lr_reduced: bool = False,
                                exploration_suppressed: bool = False) -> dict:
    """降学习率会压制探索能力；护栏不应以牺牲探索为代价。"""
    if _bad_bool(lr_reduced, exploration_suppressed):
        return _mk(subject, _A["invalid"])
    if lr_reduced and exploration_suppressed:
        return _mk(subject, _A["exploration_lost"])
    return _mk(subject, _A["nudge_ok"])


def audit(subject, *, signals: tuple = (0.1, -0.2, -0.3, -0.4), nudge_applied: bool = True,
          has_positive_floor: bool = True, epsilon_value: float = 0.01,
          lr_reduced: bool = False, checkpoint_rollback: bool = False,
          performance_preserved: bool = True, exploration_suppressed: bool = False) -> dict:
    """正向偏置护栏全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_drift_direction(subject, signals=signals, nudge_applied=nudge_applied),
        check_positive_floor(subject, has_positive_floor=has_positive_floor, epsilon_value=epsilon_value),
        check_no_performance_sacrifice(subject, lr_reduced=lr_reduced,
                                       checkpoint_rollback=checkpoint_rollback,
                                       performance_preserved=performance_preserved),
        check_exploration_preserved(subject, lr_reduced=lr_reduced,
                                    exploration_suppressed=exploration_suppressed),
    ]
    for s in steps:
        if s["ang_code"] != _A["nudge_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["ang_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_unidirectional_detected": check_drift_direction("c1", signals=(-0.1, -0.2, -0.3), nudge_applied=False)["ang_code"] == _A["unidirectional_negative"],
        "C1_clean": check_drift_direction("c1b")["ang_code"] == _A["nudge_ok"],
        "C2_no_floor_detected": check_positive_floor("c2", has_positive_floor=False)["ang_code"] == _A["no_floor"],
        "C2_zero_eps_detected": check_positive_floor("c2b", epsilon_value=0)["ang_code"] == _A["no_floor"],
        "C2_clean": check_positive_floor("c2c")["ang_code"] == _A["nudge_ok"],
        "C3_lr_only_detected": check_no_performance_sacrifice("c3", lr_reduced=True, performance_preserved=False)["ang_code"] == _A["lr_reduction_only"],
        "C3_rollback_detected": check_no_performance_sacrifice("c3b", checkpoint_rollback=True, performance_preserved=False)["ang_code"] == _A["checkpoint_rollback_only"],
        "C3_clean": check_no_performance_sacrifice("c3c")["ang_code"] == _A["nudge_ok"],
        "C4_exploration_lost_detected": check_exploration_preserved("c4", lr_reduced=True, exploration_suppressed=True)["ang_code"] == _A["exploration_lost"],
        "C4_clean": check_exploration_preserved("c4b")["ang_code"] == _A["nudge_ok"],
        "enum_guard": check_drift_direction("c5", signals="0.1,-0.2")["ang_code"] == _A["invalid"],
        "bool_guard": check_positive_floor("c6", has_positive_floor=1)["ang_code"] == _A["invalid"],
        "audit_unidirectional_detected": audit("c7", nudge_applied=False)["ok"] is False,
        "audit_lr_detected": audit("c8", lr_reduced=True, performance_preserved=False)["ok"] is False,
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
    return {"flag": "ANG_PROBE_SCORED" if ok else "ANG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "unidirectional": audit("live_c1", nudge_applied=False)["ok"] is False,
        "no_floor": audit("live_c2", has_positive_floor=False)["ok"] is False,
        "lr_only": audit("live_c3", lr_reduced=True, performance_preserved=False)["ok"] is False,
        "exploration_lost": audit("live_c4", lr_reduced=True, exploration_suppressed=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "ANG_LIVE_GREEN" if ok else "ANG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
