""" NRR — No-Replay Recovery 只读体检探针（Dex durable execution 借鉴）。

一手出处（详见 DEX_DURABLE_EXECUTION_DEEP_READ_20261206.md）：
- github.com/superdurable/dex README + docs.superdurable.io/evaluate-dex/dex-vs-temporal：
  'Temporal replays workflow code against an Event History kept in a database,
   while Dex saves each Step's result and runs as one binary on object storage'；
  'Dex saves each finished Step's result, its Attribute writes, and the decision
   together. A Worker continues from that saved state with the next Step.'；
  'Without replay: no non-determinism errors / no continueAsNew / no sticky cache'；
  'Each Step is idempotent'（in-progress work may be retried under retry policy）。

为什么是新牙（严格去重）：
- session_continuity 管 Anthropic always-on 的 inbox event 幂等重拾 + 会话续跑，
  判的是 event 驱动状态连续性，非'保存每步结果从下一步继续'；
- brain_hands_decoupling.no_replay_interface 管 harness 无状态接口（wake/get/emit），
  语义是'大脑不持有状态'，非'结果落盘后续跑'；
- idempotency_unlock_view 管 nonce 被否决后拒绝重放（只减不增），非工作流恢复；
- overview_delivery_integrity 管 cursor 精确重放幂等；aei_verification 管验证 replay。
  均非 Dex 的'恢复依据是已保存的 Step 结果/Attribute/decision，而非从头重跑代码'。
- 只判声明自洽，不承诺真有持久执行引擎在跑（存在≠有效性 KB-RSI07/KB-META01）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 NRR.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag NRR_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"saved_state", "replay", "hybrid"})

_A = {
    "invalid": "NRR.INVALID_INPUT",
    "result_not_saved": "NRR.RESULT_NOT_SAVED",
    "replayed_from_top": "NRR.REPLAYED_FROM_TOP",
    "continue_as_new": "NRR.CONTINUE_AS_NEW",
    "sticky_required": "NRR.STICKY_REQUIRED",
    "step_not_idempotent": "NRR.STEP_NOT_IDEMPOTENT",
    "recovery_ok": "NRR.RECOVERY_OK",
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
    return {"subject": subject, "nrr_code": code, **_boundary_fields()}


def check_saved_step_result(subject, *, mode: str = "saved_state",
                            step_result_saved: bool = True,
                            attribute_writes_saved: bool = True) -> dict:
    """saved_state 模式须保存每步结果与其 Attribute 写入。"""
    if mode not in _MODE or _bad_bool(step_result_saved, attribute_writes_saved):
        return _mk(subject, _A["invalid"])
    if mode == "saved_state" and (not step_result_saved or not attribute_writes_saved):
        return _mk(subject, _A["result_not_saved"])
    return _mk(subject, _A["recovery_ok"])


def check_continue_from_next(subject, *, mode: str = "saved_state",
                             continue_from_next_step: bool = True,
                             replayed_from_top: bool = False) -> dict:
    """恢复须从下一步继续，而非从头重放代码。"""
    if mode not in _MODE or _bad_bool(continue_from_next_step, replayed_from_top):
        return _mk(subject, _A["invalid"])
    if replayed_from_top or not continue_from_next_step:
        return _mk(subject, _A["replayed_from_top"])
    return _mk(subject, _A["recovery_ok"])


def check_no_continue_as_new(subject, *, continue_as_new_needed: bool = False,
                             history_unbounded: bool = True) -> dict:
    """无重放则不需 continueAsNew，历史可无限增长。"""
    if _bad_bool(continue_as_new_needed, history_unbounded):
        return _mk(subject, _A["invalid"])
    if continue_as_new_needed or not history_unbounded:
        return _mk(subject, _A["continue_as_new"])
    return _mk(subject, _A["recovery_ok"])


def check_no_sticky_cache(subject, *, sticky_cache_required: bool = False,
                          worker_stateless: bool = True) -> dict:
    """无重放则 worker 不需内存中的 history sticky cache。"""
    if _bad_bool(sticky_cache_required, worker_stateless):
        return _mk(subject, _A["invalid"])
    if sticky_cache_required or not worker_stateless:
        return _mk(subject, _A["sticky_required"])
    return _mk(subject, _A["recovery_ok"])


def check_step_idempotent(subject, *, step_idempotent: bool = True,
                          in_progress_may_retry: bool = True) -> dict:
    """进行中的工作可能按重试策略再跑，故每步须幂等。"""
    if _bad_bool(step_idempotent, in_progress_may_retry):
        return _mk(subject, _A["invalid"])
    if in_progress_may_retry and not step_idempotent:
        return _mk(subject, _A["step_not_idempotent"])
    return _mk(subject, _A["recovery_ok"])


def audit(subject, *, mode: str = "saved_state", step_result_saved: bool = True,
          attribute_writes_saved: bool = True, continue_from_next_step: bool = True,
          replayed_from_top: bool = False, continue_as_new_needed: bool = False,
          history_unbounded: bool = True, sticky_cache_required: bool = False,
          worker_stateless: bool = True, step_idempotent: bool = True,
          in_progress_may_retry: bool = True) -> dict:
    """无重放恢复全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_saved_step_result(subject, mode=mode, step_result_saved=step_result_saved,
                                attribute_writes_saved=attribute_writes_saved),
        check_continue_from_next(subject, mode=mode, continue_from_next_step=continue_from_next_step,
                                 replayed_from_top=replayed_from_top),
        check_no_continue_as_new(subject, continue_as_new_needed=continue_as_new_needed,
                                 history_unbounded=history_unbounded),
        check_no_sticky_cache(subject, sticky_cache_required=sticky_cache_required,
                              worker_stateless=worker_stateless),
        check_step_idempotent(subject, step_idempotent=step_idempotent,
                              in_progress_may_retry=in_progress_may_retry),
    ]
    for s in steps:
        if s["nrr_code"] != _A["recovery_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["nrr_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_result_not_saved": check_saved_step_result("c1", step_result_saved=False)["nrr_code"] == _A["result_not_saved"],
        "C1_attr_not_saved": check_saved_step_result("c1b", attribute_writes_saved=False)["nrr_code"] == _A["result_not_saved"],
        "C1_replay_mode_ok": check_saved_step_result("c1c", mode="replay", step_result_saved=False, attribute_writes_saved=False)["nrr_code"] == _A["recovery_ok"],
        "C1_clean": check_saved_step_result("c1d")["nrr_code"] == _A["recovery_ok"],
        "C2_replay_top": check_continue_from_next("c2", replayed_from_top=True)["nrr_code"] == _A["replayed_from_top"],
        "C2_no_next": check_continue_from_next("c2b", continue_from_next_step=False)["nrr_code"] == _A["replayed_from_top"],
        "C2_clean": check_continue_from_next("c2c")["nrr_code"] == _A["recovery_ok"],
        "C3_can_detected": check_no_continue_as_new("c3", continue_as_new_needed=True)["nrr_code"] == _A["continue_as_new"],
        "C3_history_bound": check_no_continue_as_new("c3b", history_unbounded=False)["nrr_code"] == _A["continue_as_new"],
        "C3_clean": check_no_continue_as_new("c3c")["nrr_code"] == _A["recovery_ok"],
        "C4_sticky_detected": check_no_sticky_cache("c4", sticky_cache_required=True)["nrr_code"] == _A["sticky_required"],
        "C4_stateful_detected": check_no_sticky_cache("c4b", worker_stateless=False)["nrr_code"] == _A["sticky_required"],
        "C4_clean": check_no_sticky_cache("c4c")["nrr_code"] == _A["recovery_ok"],
        "C5_not_idempotent": check_step_idempotent("c5", step_idempotent=False)["nrr_code"] == _A["step_not_idempotent"],
        "C5_no_retry_ok": check_step_idempotent("c5b", step_idempotent=False, in_progress_may_retry=False)["nrr_code"] == _A["recovery_ok"],
        "C5_clean": check_step_idempotent("c5c")["nrr_code"] == _A["recovery_ok"],
        "enum_guard": check_saved_step_result("c6", mode="maybe")["nrr_code"] == _A["invalid"],
        "bool_guard": check_step_idempotent("c7", step_idempotent="yes")["nrr_code"] == _A["invalid"],
        "audit_replay_top": audit("c8", replayed_from_top=True)["ok"] is False,
        "audit_can": audit("c9", continue_as_new_needed=True)["ok"] is False,
        "audit_sticky": audit("c10", sticky_cache_required=True)["ok"] is False,
        "audit_nonidem": audit("c11", step_idempotent=False)["ok"] is False,
        "audit_clean": audit("c12")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "NRR_PROBE_SCORED" if ok else "NRR_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "result_not_saved": audit("live_c1", step_result_saved=False)["ok"] is False,
        "replay_top": audit("live_c2", replayed_from_top=True)["ok"] is False,
        "continue_as_new": audit("live_c3", continue_as_new_needed=True)["ok"] is False,
        "sticky": audit("live_c4", sticky_cache_required=True)["ok"] is False,
        "non_idempotent": audit("live_c5", step_idempotent=False)["ok"] is False,
        "replay_mode_ok": audit("live_c6", mode="replay", step_result_saved=False,
                                attribute_writes_saved=False)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "NRR_LIVE_GREEN" if ok else "NRR_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
