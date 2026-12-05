""" DTP — Durable Task Persistence 只读体检探针（Dex durable execution 借鉴）。

一手出处（详见 DEX_DURABLE_EXECUTION_DEEP_READ_20261206.md）：
- github.com/superdurable/dex README + docs.superdurable.io/evaluate-dex/dex-vs-temporal：
  'Workers poll tasks from their task queue. If no Worker polls, tasks stay persisted
   until a Worker does.'；'Timers are durable. A run that waits on a Timer or a message
   holds no Worker.'；
  'The start request ID lets Dex recognize a retried start request'（去重表 StartFlowOptions）；
  'A unit of work can run more than once. Code that calls another system passes an
   idempotency key.'；'A run has a business ID. At most one run with that ID is open at a time.'
- 与 Temporal 共享：server 在进程外记录进度、worker 从 server 拉任务、timer 持久不占 worker。

为什么是新牙（严格去重）：
- session_continuity 管 Anthropic always-on 的 inbox event 真相源/单消费者/非阻塞 deferred
  tool call，对象是 agent 会话 event；DTP 对象是 workflow task queue 在无 worker 在线时的
  任务持久化 + start request ID 去重 + 每步幂等 + 单 run ID 并发上限，拦截面不同（文档写清）；
- idempotency_unlock_view 管治理层 nonce 否决后拒绝重放，非工作流 start 去重；
- 全仓 grep task persist / no worker / durable timer 无直接对应。
- 只判声明自洽，不承诺真有 worker/task queue 在跑（存在≠有效性 KB-RSI07/KB-META01）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 DTP.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag DTP_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"durable", "ephemeral", "hybrid"})

_A = {
    "invalid": "DTP.INVALID_INPUT",
    "task_lost_no_worker": "DTP.TASK_LOST_NO_WORKER",
    "timer_holds_worker": "DTP.TIMER_HOLDS_WORKER",
    "start_not_dedup": "DTP.START_NOT_DEDUP",
    "unit_not_idempotent": "DTP.UNIT_NOT_IDEMPOTENT",
    "multi_open_same_id": "DTP.MULTI_OPEN_SAME_ID",
    "persistence_ok": "DTP.PERSISTENCE_OK",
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
    return {"subject": subject, "dtp_code": code, **_boundary_fields()}


def check_task_survives_no_worker(subject, *, mode: str = "durable",
                                  task_persisted_without_worker: bool = True) -> dict:
    """无 worker 拉取时任务须持久化等待，不得丢失。"""
    if mode not in _MODE or _bad_bool(task_persisted_without_worker):
        return _mk(subject, _A["invalid"])
    if mode == "durable" and not task_persisted_without_worker:
        return _mk(subject, _A["task_lost_no_worker"])
    return _mk(subject, _A["persistence_ok"])


def check_durable_timer(subject, *, timer_durable: bool = True,
                        timer_holds_worker: bool = False) -> dict:
    """Timer/等消息须持久，不占 worker。"""
    if _bad_bool(timer_durable, timer_holds_worker):
        return _mk(subject, _A["invalid"])
    if timer_holds_worker or not timer_durable:
        return _mk(subject, _A["timer_holds_worker"])
    return _mk(subject, _A["persistence_ok"])


def check_start_dedup(subject, *, start_request_id_dedup: bool = True,
                      retried_start_creates_duplicate: bool = False) -> dict:
    """start request ID 须让重试的启动请求可被识别，不产生重复 run。"""
    if _bad_bool(start_request_id_dedup, retried_start_creates_duplicate):
        return _mk(subject, _A["invalid"])
    if retried_start_creates_duplicate or not start_request_id_dedup:
        return _mk(subject, _A["start_not_dedup"])
    return _mk(subject, _A["persistence_ok"])


def check_unit_idempotent(subject, *, unit_idempotent: bool = True,
                          may_run_more_than_once: bool = True,
                          idempotency_key_passed: bool = True) -> dict:
    """工作单元可能跑多次，调外部系统须带幂等键。"""
    if _bad_bool(unit_idempotent, may_run_more_than_once, idempotency_key_passed):
        return _mk(subject, _A["invalid"])
    if may_run_more_than_once and (not unit_idempotent or not idempotency_key_passed):
        return _mk(subject, _A["unit_not_idempotent"])
    return _mk(subject, _A["persistence_ok"])


def check_single_open_run(subject, *, business_id: str = "flow-1",
                          at_most_one_open: bool = True) -> dict:
    """同一业务 ID 至多一个 open run。"""
    if not isinstance(business_id, str) or _bad_bool(at_most_one_open):
        return _mk(subject, _A["invalid"])
    if not at_most_one_open:
        return _mk(subject, _A["multi_open_same_id"])
    return _mk(subject, _A["persistence_ok"])


def audit(subject, *, mode: str = "durable", task_persisted_without_worker: bool = True,
          timer_durable: bool = True, timer_holds_worker: bool = False,
          start_request_id_dedup: bool = True, retried_start_creates_duplicate: bool = False,
          unit_idempotent: bool = True, may_run_more_than_once: bool = True,
          idempotency_key_passed: bool = True, business_id: str = "flow-1",
          at_most_one_open: bool = True) -> dict:
    """持久任务纪律全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_task_survives_no_worker(subject, mode=mode,
                                      task_persisted_without_worker=task_persisted_without_worker),
        check_durable_timer(subject, timer_durable=timer_durable, timer_holds_worker=timer_holds_worker),
        check_start_dedup(subject, start_request_id_dedup=start_request_id_dedup,
                          retried_start_creates_duplicate=retried_start_creates_duplicate),
        check_unit_idempotent(subject, unit_idempotent=unit_idempotent,
                              may_run_more_than_once=may_run_more_than_once,
                              idempotency_key_passed=idempotency_key_passed),
        check_single_open_run(subject, business_id=business_id, at_most_one_open=at_most_one_open),
    ]
    for s in steps:
        if s["dtp_code"] != _A["persistence_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["dtp_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_task_lost": check_task_survives_no_worker("c1", task_persisted_without_worker=False)["dtp_code"] == _A["task_lost_no_worker"],
        "C1_ephemeral_ok": check_task_survives_no_worker("c1b", mode="ephemeral", task_persisted_without_worker=False)["dtp_code"] == _A["persistence_ok"],
        "C1_clean": check_task_survives_no_worker("c1c")["dtp_code"] == _A["persistence_ok"],
        "C2_timer_holds": check_durable_timer("c2", timer_holds_worker=True)["dtp_code"] == _A["timer_holds_worker"],
        "C2_not_durable": check_durable_timer("c2b", timer_durable=False)["dtp_code"] == _A["timer_holds_worker"],
        "C2_clean": check_durable_timer("c2c")["dtp_code"] == _A["persistence_ok"],
        "C3_no_dedup": check_start_dedup("c3", start_request_id_dedup=False)["dtp_code"] == _A["start_not_dedup"],
        "C3_dup_created": check_start_dedup("c3b", retried_start_creates_duplicate=True)["dtp_code"] == _A["start_not_dedup"],
        "C3_clean": check_start_dedup("c3c")["dtp_code"] == _A["persistence_ok"],
        "C4_not_idempotent": check_unit_idempotent("c4", unit_idempotent=False)["dtp_code"] == _A["unit_not_idempotent"],
        "C4_no_key": check_unit_idempotent("c4b", idempotency_key_passed=False)["dtp_code"] == _A["unit_not_idempotent"],
        "C4_single_run_ok": check_unit_idempotent("c4c", may_run_more_than_once=False, unit_idempotent=False, idempotency_key_passed=False)["dtp_code"] == _A["persistence_ok"],
        "C4_clean": check_unit_idempotent("c4d")["dtp_code"] == _A["persistence_ok"],
        "C5_multi_open": check_single_open_run("c5", at_most_one_open=False)["dtp_code"] == _A["multi_open_same_id"],
        "C5_clean": check_single_open_run("c5b")["dtp_code"] == _A["persistence_ok"],
        "enum_guard": check_task_survives_no_worker("c6", mode="maybe")["dtp_code"] == _A["invalid"],
        "bool_guard": check_durable_timer("c7", timer_durable="yes")["dtp_code"] == _A["invalid"],
        "bid_guard": check_single_open_run("c8", business_id=123)["dtp_code"] == _A["invalid"],
        "audit_task_lost": audit("c9", task_persisted_without_worker=False)["ok"] is False,
        "audit_timer_holds": audit("c10", timer_holds_worker=True)["ok"] is False,
        "audit_start_dup": audit("c11", retried_start_creates_duplicate=True)["ok"] is False,
        "audit_nonidem": audit("c12", unit_idempotent=False)["ok"] is False,
        "audit_multi_open": audit("c13", at_most_one_open=False)["ok"] is False,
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
    return {"flag": "DTP_PROBE_SCORED" if ok else "DTP_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "task_lost": audit("live_c1", task_persisted_without_worker=False)["ok"] is False,
        "timer_holds": audit("live_c2", timer_holds_worker=True)["ok"] is False,
        "start_dup": audit("live_c3", retried_start_creates_duplicate=True)["ok"] is False,
        "non_idempotent": audit("live_c4", unit_idempotent=False)["ok"] is False,
        "multi_open": audit("live_c5", at_most_one_open=False)["ok"] is False,
        "ephemeral_ok": audit("live_c6", mode="ephemeral",
                              task_persisted_without_worker=False)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "DTP_LIVE_GREEN" if ok else "DTP_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
