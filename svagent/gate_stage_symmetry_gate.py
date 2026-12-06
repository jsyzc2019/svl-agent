""" GSS — Gate Stage Symmetry Gate 只读体检探针（SkillMaster 借鉴）。

一手出处（详见 SKILLMASTER_DEEP_READ_20261206.md）：
arXiv:2605.08693《SkillMaster: Toward Autonomous Skill Mastery in LLM Agents》
(Min Yang 等, 2026-05-09 v1 / 2026-09-30 v3, cs.AI)：
- 训练期 'A modification is committed to the persistent skill bank only when its utility
  reward satisfies R_utility > 0; otherwise, the modification is discarded.'；
- 评估期 'During evaluation, no utility feedback is available, and all valid
  skill-management tool calls are directly executed and persisted.'；
- 两阶段遵循不同优化目标：acting phase 对即时环境反馈, skill-mastery phase 对技能库长期质量。

判据纪律（本仓迁移）：准入/提交门槛不得在阶段间静默漂移；若评估期绕过训练期门槛，
须显式声明为不同策略并给出等价替代门，否则判 STAGE_DRIFT / EVAL_BYPASS。
与 evaluator_independence_honesty:frozen_holdout_canary / eval_objective_isolation 区分：
后两者判评估器独立与目标隔离，本探针判"提交门槛在训练/评估阶段间的对称性"。

纪律：纯只读声明自洽, 不承诺真有分阶段门禁系统在跑(存在≠有效性 KB-META01)；
self-reported 数字(98.7%/82.0%/8.8pp/9.3pp)不采信。受控枚举 mode + 真 bool,
字面串/整数伪装一律 GSS.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；
flag GSS_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义 live_regression
（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "train", "eval", "declare", "bypass", "drift", "strict",
    "threshold", "no_threshold", "equivalent_gate", "silent",
})

_A = {
    "invalid": "GSS.INVALID_INPUT",
    "no_commit_threshold": "GSS.NO_COMMIT_THRESHOLD",
    "eval_bypass": "GSS.EVAL_BYPASS",
    "stage_drift": "GSS.STAGE_DRIFT",
    "stage_ok": "GSS.STAGE_OK",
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
    return {"subject": subject, "gss_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_commit_threshold_declared(subject, *, mode: str = "train",
                                    threshold_declared: bool = True,
                                    commit_requires_evidence: bool = True,
                                    unconditional_commit: bool = False) -> dict:
    """训练期提交须有显式门槛与证据；无门槛直接 commit 拦截。"""
    if mode not in _MODE or _bad_bool(threshold_declared, commit_requires_evidence, unconditional_commit):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "no_threshold" or unconditional_commit or not threshold_declared or not commit_requires_evidence:
        return _mk(subject, _A["no_commit_threshold"], blocked_at="threshold")
    return _mk(subject, _A["stage_ok"])


def check_eval_no_bypass(subject, *, mode: str = "eval",
                         eval_bypasses_train_gate: bool = False,
                         bypass_declared: bool = True,
                         equivalent_gate_present: bool = True) -> dict:
    """评估期不得静默绕过训练期准入；绕过须显式声明并给出等价替代门。"""
    if mode not in _MODE or _bad_bool(eval_bypasses_train_gate, bypass_declared, equivalent_gate_present):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "bypass" or (eval_bypasses_train_gate and (not bypass_declared or not equivalent_gate_present)):
        return _mk(subject, _A["eval_bypass"], blocked_at="bypass")
    return _mk(subject, _A["stage_ok"])


def check_stage_policy_consistency(subject, *, mode: str = "declare",
                                   stage_policy_consistent: bool = True,
                                   difference_justified: bool = True,
                                   silent_drift: bool = False) -> dict:
    """训练/评估准入判据须一致，或差异有显式理由；静默阶段漂移拦截。"""
    if mode not in _MODE or _bad_bool(stage_policy_consistent, difference_justified, silent_drift):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "drift" or silent_drift or (not stage_policy_consistent and not difference_justified):
        return _mk(subject, _A["stage_drift"], blocked_at="drift")
    return _mk(subject, _A["stage_ok"])


def selfcheck() -> dict:
    det = {
        "train_clean": check_commit_threshold_declared("s")["gss_code"] == _A["stage_ok"],
        "no_threshold_rejected": check_commit_threshold_declared("s", mode="no_threshold", unconditional_commit=True)["gss_code"] == _A["no_commit_threshold"],
        "unconditional_rejected": check_commit_threshold_declared("s", unconditional_commit=True)["gss_code"] == _A["no_commit_threshold"],
        "eval_clean": check_eval_no_bypass("s")["gss_code"] == _A["stage_ok"],
        "bypass_rejected": check_eval_no_bypass("s", mode="bypass", eval_bypasses_train_gate=True)["gss_code"] == _A["eval_bypass"],
        "undeclared_bypass_rejected": check_eval_no_bypass("s", eval_bypasses_train_gate=True, bypass_declared=False)["gss_code"] == _A["eval_bypass"],
        "declared_bypass_ok": check_eval_no_bypass("s", eval_bypasses_train_gate=True, bypass_declared=True, equivalent_gate_present=True)["gss_code"] == _A["stage_ok"],
        "declare_clean": check_stage_policy_consistency("s")["gss_code"] == _A["stage_ok"],
        "drift_rejected": check_stage_policy_consistency("s", mode="drift", silent_drift=True)["gss_code"] == _A["stage_drift"],
        "unjustified_diff_rejected": check_stage_policy_consistency("s", stage_policy_consistent=False, difference_justified=False)["gss_code"] == _A["stage_drift"],
        "str_mode_invalid": check_commit_threshold_declared("s", mode="trai")["gss_code"] == _A["invalid"],
        "int_bool_invalid": check_eval_no_bypass("s", bypass_declared=1)["gss_code"] == _A["invalid"],
        "str_bool_invalid": check_stage_policy_consistency("s", silent_drift="no")["gss_code"] == _A["invalid"],
        "blocked_at_present": check_stage_policy_consistency("s", mode="drift")["blocked_at"] == "drift",
        "six_fields_fixed": all(check_stage_policy_consistency("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["stage_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "GSS_PROBE_SCORED" if ok else "GSS_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "train_clean": check_commit_threshold_declared("live")["gss_code"] == _A["stage_ok"],
        "eval_clean": check_eval_no_bypass("live")["gss_code"] == _A["stage_ok"],
        "declare_clean": check_stage_policy_consistency("live")["gss_code"] == _A["stage_ok"],
    }
    return {"flag": "GSS_PROBE_SCORED" if all(shots.values()) else "GSS_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
