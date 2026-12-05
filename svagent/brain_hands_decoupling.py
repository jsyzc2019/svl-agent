"""BHD — Brain/Hands Decoupling 只读体检探针（always-on agents 借鉴）。

一手出处（详见 ALWAYS_ON_AGENTS_DEEP_READ_20261205.md）：
- anthropic.com/research/managed-agents《Scaling Managed Agents: Decoupling the
  brain from the hands》(一手全文 SHA 854a46c51907)：
  · 拆前"adopted a pet"——session/harness/sandbox 同容器,容器挂了 session 就丢;
  · 拆后把 brain(Claude+harness)、hands(sandbox+tools)、session(append-only 事件日志)
    三个接口解耦,各自可独立失败/替换;
  · harness 离开容器:"execute(name, input) → string" 把容器当普通工具调用;容器挂了
    作为工具错误回传,需要时 provision({resources}) 重新初始化 cattle;
  · harness 故障恢复:"wake(sessionId)"/"getSession(id)"/"emitEvent(id, event)",
    harness 内无需任何崩溃后存活的状态,新 harness 从日志最后一个事件恢复;
  · session 超越上下文窗口:"session provides ... a context object that lives outside
    Claude's context window",durably stored in the session log,getEvents() 可按位置切片;
  · 效果:容器按需创建,p50 TTFT 降约 60%,p95 降超 90%。
- claude.com/resources/articles/building-always-on-agents:"If a sandbox fails, the
  harness can provision another. If the harness fails, a new one can resume from the
  last event in the log."

为什么是新牙（严格去重）：
- svagent/session_continuity.py 判"事件驱动系统的状态连续性与可恢复性"(inbox 事实来源
  /单消费者/会话续跑/deferred 非阻塞),是 always-on 控制流层,不判"brain/hands/session
  三者接口解耦 + 执行单元无状态可替换";
- 全仓 svagent 无 brain/hands / stateless harness / append-only session log /
  wake-getSession-emitEvent 探针;LIFE_KERNEL 与 SESSION_HANDOFF 中该词零命中;
- 本探针判"解耦声明是否自洽",拦截面独立,不承诺性能真的提升(KB-META01)。

纪律：纯只读;受控枚举 + 真 bool,字面串/整数伪装一律 BHD.INVALID_INPUT;
短路返回不事后加权;中文锚点集中 _A;六字段边界固定;flag BHD_SCORED 不自封 GREEN;
不注册 _LAZY、不定义 live_regression(用 live_shots),盲区计数不变。
终局裁定权在用户。
"""

_A = {
    "invalid": "BHD.INVALID_INPUT",
    "coupled_container": "BHD.COUPLED_CONTAINER",
    "session_in_sandbox": "BHD.SESSION_IN_SANDBOX",
    "harness_stateful": "BHD.HARNESS_STATEFUL",
    "sandbox_not_replaceable": "BHD.SANDBOX_NOT_REPLACEABLE",
    "no_replay_interface": "BHD.NO_REPLAY_INTERFACE",
    "decoupling_ok": "BHD.DECOUPLING_OK",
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
    return {"subject": subject, "bhd_code": code, **_boundary_fields()}


def check_separation(subject, *, brain_hands_coupled: bool = False,
                     session_log_external: bool = True) -> dict:
    """brain/hands/session 三者解耦;session 是 harness 外的 append-only 日志。"""
    if _bad_bool(brain_hands_coupled, session_log_external):
        return _mk(subject, _A["invalid"])
    if brain_hands_coupled:
        return _mk(subject, _A["coupled_container"])
    if not session_log_external:
        return _mk(subject, _A["session_in_sandbox"])
    return _mk(subject, _A["decoupling_ok"])


def check_harness_stateless(subject, *, harness_holds_state: bool = False,
                            wake_get_emit_present: bool = True) -> dict:
    """harness 无状态可替换;wake/getSession/emitEvent 从日志末事件恢复。"""
    if _bad_bool(harness_holds_state, wake_get_emit_present):
        return _mk(subject, _A["invalid"])
    if harness_holds_state:
        return _mk(subject, _A["harness_stateful"])
    if not wake_get_emit_present:
        return _mk(subject, _A["no_replay_interface"])
    return _mk(subject, _A["decoupling_ok"])


def check_sandbox_replaceable(subject, *, execute_as_tool: bool = True,
                              provision_on_demand: bool = True,
                              sandbox_coupled_to_session: bool = False) -> dict:
    """沙箱按 execute() 工具调用;失败可 provision 重建,不与 session 共命运。"""
    if _bad_bool(execute_as_tool, provision_on_demand, sandbox_coupled_to_session):
        return _mk(subject, _A["invalid"])
    if sandbox_coupled_to_session:
        return _mk(subject, _A["coupled_container"])
    if not execute_as_tool or not provision_on_demand:
        return _mk(subject, _A["sandbox_not_replaceable"])
    return _mk(subject, _A["decoupling_ok"])


def check_context_object(subject, *, session_outside_context_window: bool = True,
                         getevents_sliceable: bool = True) -> dict:
    """session 作为上下文窗口外的持久对象,getEvents() 可按位置切片查询。"""
    if _bad_bool(session_outside_context_window, getevents_sliceable):
        return _mk(subject, _A["invalid"])
    if not session_outside_context_window:
        return _mk(subject, _A["session_in_sandbox"])
    if not getevents_sliceable:
        return _mk(subject, _A["no_replay_interface"])
    return _mk(subject, _A["decoupling_ok"])


def audit(subject, *, brain_hands_coupled=False, session_log_external=True,
          harness_holds_state=False, wake_get_emit_present=True,
          execute_as_tool=True, provision_on_demand=True,
          sandbox_coupled_to_session=False, session_outside_context_window=True,
          getevents_sliceable=True) -> dict:
    checks = {
        "separation": check_separation(subject, brain_hands_coupled=brain_hands_coupled,
                                       session_log_external=session_log_external),
        "harness": check_harness_stateless(subject, harness_holds_state=harness_holds_state,
                                           wake_get_emit_present=wake_get_emit_present),
        "sandbox": check_sandbox_replaceable(subject, execute_as_tool=execute_as_tool,
                                             provision_on_demand=provision_on_demand,
                                             sandbox_coupled_to_session=sandbox_coupled_to_session),
        "context": check_context_object(subject, session_outside_context_window=session_outside_context_window,
                                        getevents_sliceable=getevents_sliceable),
    }
    if any(c["bhd_code"] == _A["invalid"] for c in checks.values()):
        return {"subject": subject, "flag": "BHD_SCORED", "ok": False,
                "gaps": ["invalid_input"], **_boundary_fields()}
    gaps = [k for k, c in checks.items() if c["bhd_code"] != _A["decoupling_ok"]]
    return {"subject": subject, "flag": "BHD_SCORED", "ok": not gaps,
            "gaps": gaps, "checks": checks, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "D1_coupled_detected": check_separation("d1", brain_hands_coupled=True)["bhd_code"] == _A["coupled_container"],
        "D1_session_inside_detected": check_separation("d1b", session_log_external=False)["bhd_code"] == _A["session_in_sandbox"],
        "D1_clean": check_separation("d1c")["bhd_code"] == _A["decoupling_ok"],
        "D2_stateful_detected": check_harness_stateless("d2", harness_holds_state=True)["bhd_code"] == _A["harness_stateful"],
        "D2_no_replay_detected": check_harness_stateless("d2b", wake_get_emit_present=False)["bhd_code"] == _A["no_replay_interface"],
        "D2_clean": check_harness_stateless("d2c")["bhd_code"] == _A["decoupling_ok"],
        "D3_coupled_detected": check_sandbox_replaceable("d3", sandbox_coupled_to_session=True)["bhd_code"] == _A["coupled_container"],
        "D3_not_replaceable_detected": check_sandbox_replaceable("d3b", provision_on_demand=False)["bhd_code"] == _A["sandbox_not_replaceable"],
        "D3_clean": check_sandbox_replaceable("d3c")["bhd_code"] == _A["decoupling_ok"],
        "D4_context_inside_detected": check_context_object("d4", session_outside_context_window=False)["bhd_code"] == _A["session_in_sandbox"],
        "D4_no_slice_detected": check_context_object("d4b", getevents_sliceable=False)["bhd_code"] == _A["no_replay_interface"],
        "D4_clean": check_context_object("d4c")["bhd_code"] == _A["decoupling_ok"],
        "enum_guard": check_separation("d5", brain_hands_coupled="no")["bhd_code"] == _A["invalid"],
        "bool_guard": check_harness_stateless("d6", harness_holds_state=1)["bhd_code"] == _A["invalid"],
        "audit_gap_detected": audit("d7", brain_hands_coupled=True, harness_holds_state=True,
                                    sandbox_coupled_to_session=True)["ok"] is False,
        "audit_clean": audit("d8")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "BHD_PROBE_SCORED" if ok else "BHD_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "coupling": audit("live_d1", brain_hands_coupled=True)["ok"] is False,
        "harness_state": audit("live_d2", harness_holds_state=True)["ok"] is False,
        "sandbox": audit("live_d3", sandbox_coupled_to_session=True)["ok"] is False,
        "context": audit("live_d4", session_outside_context_window=False)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "BHD_LIVE_GREEN" if ok else "BHD_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
