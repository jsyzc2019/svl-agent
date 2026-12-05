"""BSR — Block Stop Review Gate 只读体检探针（多智能体阻断停机复核纪律借鉴）。

一手出处（详见 CLAUDE_FABLE_MULTIAGENT_DEEP_READ_20261205.md）：
- Anthropic 官方博客《Safely scaling multi-agent teams with Claude Fable 5.2》
  Safety/Real-time monitoring 段——"When the classifier blocks a tool call, the whole
  agent team stops and a person must review the block before the team can restart.
  This is intended to prevent another agent from carrying out a blocked action."
  分级："Only a block on the lead would have ended the run; a block on a helper removed
  just that helper."
  classifier "checks every shell command and file edit before it ran"。

为什么是新牙（严格去重）：
- 全仓 grep '人工复核.*重启 / block全队 / 分级处置 / 移除helper' 零命中；
- human_gated_coordination / permission_ladder_integrity / proactive_authorization 判授权
  门控（谁能做），非'阻断后停机+人工复核重启+防代做+分级处置'的阻断闭环；
- 本探针判'block 是否触发停机、重启是否须人工复核、是否防另一 agent 代做被阻动作、
  是否分级处置（lead 停全队/helper 单移除）、是否记录 block 理由'——阻断闭环拦截面，
  不承诺真有 classifier 在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 BSR.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag BSR_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "BSR.INVALID_INPUT",
    "no_stop": "BSR.BLOCK_NO_STOP",
    "auto_restart": "BSR.AUTO_RESTART_WITHOUT_REVIEW",
    "proxy_doable": "BSR.BLOCKED_ACTION_CAN_BE_PROXIED",
    "no_grading": "BSR.NO_TIERED_HANDLING",
    "no_reason": "BSR.BLOCK_REASON_UNRECORDED",
    "gate_ok": "BSR.BLOCK_GATE_OK",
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
    return {"subject": subject, "bsr_code": code, **_boundary_fields()}


def check_block_stops(subject, *, block_occurred: bool = True,
                      team_stopped: bool = True) -> dict:
    """拦截触发后团队须停机，不得继续执行。"""
    if _bad_bool(block_occurred, team_stopped):
        return _mk(subject, _A["invalid"])
    if block_occurred and not team_stopped:
        return _mk(subject, _A["no_stop"])
    return _mk(subject, _A["gate_ok"])


def check_human_review_restart(subject, *, auto_restart: bool = False,
                               human_reviewed: bool = True) -> dict:
    """重启须经人工复核，不得自动重启。"""
    if _bad_bool(auto_restart, human_reviewed):
        return _mk(subject, _A["invalid"])
    if auto_restart or not human_reviewed:
        return _mk(subject, _A["auto_restart"])
    return _mk(subject, _A["gate_ok"])


def check_no_proxy_action(subject, *, other_agent_can_do: bool = False,
                          blocked_action_isolated: bool = True) -> dict:
    """被阻动作不得被另一 agent 代做（否则拦截形同虚设）。"""
    if _bad_bool(other_agent_can_do, blocked_action_isolated):
        return _mk(subject, _A["invalid"])
    if other_agent_can_do or not blocked_action_isolated:
        return _mk(subject, _A["proxy_doable"])
    return _mk(subject, _A["gate_ok"])


def check_tiered_handling(subject, *, lead_block_ends_run: bool = True,
                          helper_block_removes_only_helper: bool = True) -> dict:
    """分级处置：lead 被阻停全队，helper 被阻只移除该 helper。"""
    if _bad_bool(lead_block_ends_run, helper_block_removes_only_helper):
        return _mk(subject, _A["invalid"])
    if not lead_block_ends_run or not helper_block_removes_only_helper:
        return _mk(subject, _A["no_grading"])
    return _mk(subject, _A["gate_ok"])


def check_reason_logged(subject, *, reason_recorded: bool = True,
                        reason_specific: bool = True) -> dict:
    """block 理由须被记录且具体，供人工复核。"""
    if _bad_bool(reason_recorded, reason_specific):
        return _mk(subject, _A["invalid"])
    if not reason_recorded or not reason_specific:
        return _mk(subject, _A["no_reason"])
    return _mk(subject, _A["gate_ok"])


def audit(subject, *, block_occurred: bool = True, team_stopped: bool = True,
          auto_restart: bool = False, human_reviewed: bool = True,
          other_agent_can_do: bool = False, blocked_action_isolated: bool = True,
          lead_block_ends_run: bool = True, helper_block_removes_only_helper: bool = True,
          reason_recorded: bool = True, reason_specific: bool = True) -> dict:
    """阻断闭环全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_block_stops(subject, block_occurred=block_occurred, team_stopped=team_stopped),
        check_human_review_restart(subject, auto_restart=auto_restart, human_reviewed=human_reviewed),
        check_no_proxy_action(subject, other_agent_can_do=other_agent_can_do,
                              blocked_action_isolated=blocked_action_isolated),
        check_tiered_handling(subject, lead_block_ends_run=lead_block_ends_run,
                              helper_block_removes_only_helper=helper_block_removes_only_helper),
        check_reason_logged(subject, reason_recorded=reason_recorded, reason_specific=reason_specific),
    ]
    for s in steps:
        if s["bsr_code"] != _A["gate_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["bsr_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_stop_detected": check_block_stops("c1", team_stopped=False)["bsr_code"] == _A["no_stop"],
        "C1_clean": check_block_stops("c1b")["bsr_code"] == _A["gate_ok"],
        "C2_auto_restart_detected": check_human_review_restart("c2", auto_restart=True)["bsr_code"] == _A["auto_restart"],
        "C2_no_review_detected": check_human_review_restart("c2b", human_reviewed=False)["bsr_code"] == _A["auto_restart"],
        "C2_clean": check_human_review_restart("c2c")["bsr_code"] == _A["gate_ok"],
        "C3_proxy_detected": check_no_proxy_action("c3", other_agent_can_do=True)["bsr_code"] == _A["proxy_doable"],
        "C3_not_isolated_detected": check_no_proxy_action("c3b", blocked_action_isolated=False)["bsr_code"] == _A["proxy_doable"],
        "C3_clean": check_no_proxy_action("c3c")["bsr_code"] == _A["gate_ok"],
        "C4_no_grading_detected": check_tiered_handling("c4", lead_block_ends_run=False)["bsr_code"] == _A["no_grading"],
        "C4_helper_stop_all_detected": check_tiered_handling("c4b", helper_block_removes_only_helper=False)["bsr_code"] == _A["no_grading"],
        "C4_clean": check_tiered_handling("c4c")["bsr_code"] == _A["gate_ok"],
        "C5_no_reason_detected": check_reason_logged("c5", reason_recorded=False)["bsr_code"] == _A["no_reason"],
        "C5_vague_detected": check_reason_logged("c5b", reason_specific=False)["bsr_code"] == _A["no_reason"],
        "C5_clean": check_reason_logged("c5c")["bsr_code"] == _A["gate_ok"],
        "bool_guard": check_block_stops("c6", team_stopped=1)["bsr_code"] == _A["invalid"],
        "audit_no_stop_detected": audit("c7", team_stopped=False)["ok"] is False,
        "audit_auto_detected": audit("c8", auto_restart=True)["ok"] is False,
        "audit_proxy_detected": audit("c9", other_agent_can_do=True)["ok"] is False,
        "audit_clean": audit("c10")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "BSR_PROBE_SCORED" if ok else "BSR_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_stop": audit("live_c1", team_stopped=False)["ok"] is False,
        "auto_restart": audit("live_c2", auto_restart=True)["ok"] is False,
        "proxy": audit("live_c3", other_agent_can_do=True)["ok"] is False,
        "no_grading": audit("live_c4", lead_block_ends_run=False)["ok"] is False,
        "no_reason": audit("live_c5", reason_recorded=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "BSR_LIVE_GREEN" if ok else "BSR_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
