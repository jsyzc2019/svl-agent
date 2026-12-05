"""EFA — Error-First Attribution 只读体检探针（VerifyMAS 错误优先门控借鉴）。

一手出处（详见 VERIFYMAS_DEEP_READ_20261205.md）：
- arXiv:2605.17467 §3.1 + 一手 baselines/prompt.txt（error-first 推理脚本）：
  "This verification-based approach decomposes attribution into trajectory-level error
  validation and fine-grained agent localization, providing an error-first attribution
  approach that captures global failure patterns while substantially reducing the search
  space."；"Do NOT start by judging each agent independently."；
  "First, understand the full trajectory, including the user task, agent interactions,
  key decisions, and final outcome. Second, detect which error type(s) are clearly
  supported at the trajectory level. Third, for each detected error, identify the most
  directly responsible agent."
  "rely on local logs of agents and miss global failures that only manifest over full
  interaction trajectories, such as cross-step inconsistencies and inter-agent
  coordination errors."；"Only hypotheses predicted as entail are passed to the agent
  attribution stage."

为什么是新牙（严格去重）：
- component_attribution 判失败归到 Prompt/Memory/Skill/Harness 哪个执行组件并按组件
  选验证方式，非"错误存在性验证前置到 agent 定位"；
- failure_causal_identifiability 判内在缺陷 vs 上游级联的三元干预识别，非两阶段门控；
- gain_attribution_probe 判增益三分拆解，非失败归因顺序；
- 本探针判"是否先轨迹级验证错误存在再定位 agent、是否仅凭单 agent 局部日志判全局
  错误、未验证错误是否被直接归因"，是错误优先门控拦截面，与上述不同层，
  不承诺被归因对象真的有责（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 EFA.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag EFA_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "EFA.INVALID_INPUT",
    "agent_first": "EFA.AGENT_FIRST_ATTRIBUTION",
    "local_only": "EFA.LOCAL_LOG_ONLY",
    "unvalidated_attributed": "EFA.UNVALIDATED_ERROR_ATTRIBUTED",
    "global_missed": "EFA.GLOBAL_FAILURE_MISSED",
    "error_first_ok": "EFA.ERROR_FIRST_OK",
}

# 只有跨步/协调等全局模式才需要完整轨迹
_GLOBAL_MODES = ("cross_step", "inter_agent", "long_range")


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
    return {"subject": subject, "efa_code": code, **_boundary_fields()}


def check_error_before_agent(subject, *, trajectory_error_validated_first: bool = True,
                             agent_judged_independently_first: bool = False) -> dict:
    """须先轨迹级验证错误存在，不得先独立判断每个 agent。"""
    if _bad_bool(trajectory_error_validated_first, agent_judged_independently_first):
        return _mk(subject, _A["invalid"])
    if agent_judged_independently_first or not trajectory_error_validated_first:
        return _mk(subject, _A["agent_first"])
    return _mk(subject, _A["error_first_ok"])


def check_full_trajectory_scope(subject, *, full_trajectory_considered: bool = True,
                                global_mode: str = "cross_step",
                                local_log_only: bool = False) -> dict:
    """跨步/协调/长程错误须看完整轨迹，不能只看单 agent 局部日志。"""
    if _bad_bool(full_trajectory_considered, local_log_only):
        return _mk(subject, _A["invalid"])
    if type(global_mode) is not str:
        return _mk(subject, _A["invalid"])
    if global_mode not in _GLOBAL_MODES and global_mode != "local":
        return _mk(subject, _A["invalid"])
    if global_mode in _GLOBAL_MODES and local_log_only:
        return _mk(subject, _A["local_only"])
    if global_mode in _GLOBAL_MODES and not full_trajectory_considered:
        return _mk(subject, _A["global_missed"])
    return _mk(subject, _A["error_first_ok"])


def check_validated_then_localize(subject, *, error_validated: bool = True,
                                  agent_attributed: bool = False) -> dict:
    """agent 定位只能在错误已验证之后；未验证即归因即拦。"""
    if _bad_bool(error_validated, agent_attributed):
        return _mk(subject, _A["invalid"])
    if agent_attributed and not error_validated:
        return _mk(subject, _A["unvalidated_attributed"])
    return _mk(subject, _A["error_first_ok"])


def audit(subject, *, trajectory_error_validated_first: bool = True,
          agent_judged_independently_first: bool = False,
          full_trajectory_considered: bool = True, global_mode: str = "cross_step",
          local_log_only: bool = False, error_validated: bool = True,
          agent_attributed: bool = False) -> dict:
    """错误优先门全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_error_before_agent(subject, trajectory_error_validated_first=trajectory_error_validated_first,
                                 agent_judged_independently_first=agent_judged_independently_first),
        check_full_trajectory_scope(subject, full_trajectory_considered=full_trajectory_considered,
                                    global_mode=global_mode, local_log_only=local_log_only),
        check_validated_then_localize(subject, error_validated=error_validated,
                                      agent_attributed=agent_attributed),
    ]
    for s in steps:
        if s["efa_code"] != _A["error_first_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["efa_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_agent_first_detected": check_error_before_agent("c1", agent_judged_independently_first=True)["efa_code"] == _A["agent_first"],
        "C1_not_validated_detected": check_error_before_agent("c1b", trajectory_error_validated_first=False)["efa_code"] == _A["agent_first"],
        "C1_clean": check_error_before_agent("c1c")["efa_code"] == _A["error_first_ok"],
        "C2_local_only_detected": check_full_trajectory_scope("c2", local_log_only=True)["efa_code"] == _A["local_only"],
        "C2_global_missed_detected": check_full_trajectory_scope("c2b", full_trajectory_considered=False)["efa_code"] == _A["global_missed"],
        "C2_local_mode_clean": check_full_trajectory_scope("c2c", global_mode="local", local_log_only=True)["efa_code"] == _A["error_first_ok"],
        "C2_clean": check_full_trajectory_scope("c2d")["efa_code"] == _A["error_first_ok"],
        "C3_unvalidated_detected": check_validated_then_localize("c3", error_validated=False, agent_attributed=True)["efa_code"] == _A["unvalidated_attributed"],
        "C3_clean": check_validated_then_localize("c3b")["efa_code"] == _A["error_first_ok"],
        "enum_guard": check_full_trajectory_scope("c4", global_mode="bogus")["efa_code"] == _A["invalid"],
        "int_guard": check_error_before_agent("c5", trajectory_error_validated_first=1)["efa_code"] == _A["invalid"],
        "audit_agent_first_detected": audit("c6", agent_judged_independently_first=True)["ok"] is False,
        "audit_local_only_detected": audit("c7", local_log_only=True)["ok"] is False,
        "audit_unvalidated_detected": audit("c8", error_validated=False, agent_attributed=True)["ok"] is False,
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
    return {"flag": "EFA_PROBE_SCORED" if ok else "EFA_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "agent_first": audit("live_c1", agent_judged_independently_first=True)["ok"] is False,
        "local_only": audit("live_c2", local_log_only=True)["ok"] is False,
        "global_missed": audit("live_c3", full_trajectory_considered=False)["ok"] is False,
        "unvalidated": audit("live_c4", error_validated=False, agent_attributed=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "EFA_LIVE_GREEN" if ok else "EFA_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
