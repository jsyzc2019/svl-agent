""" TTR — Time-Travel Rerun 只读体检探针（Dex durable execution 借鉴）。

一手出处（详见 DEX_DURABLE_EXECUTION_DEEP_READ_20261206.md）：
- docs.superdurable.io/evaluate-dex/dex-vs-temporal 'Going back to an earlier point'：
  'Temporal Reset terminates the current run and starts a new run with a new Run ID.
   Time Travel moves the same run back to an earlier point. The Run ID stays the same,
   and the run gets a new run attempt.'；
  'Cancel running Steps: Dex discards anything a canceled attempt returns later.'
- README 'Durable agents': 'time travel reruns a session from an earlier point'。

为什么是新牙（严格去重）：
- memory_provenance_honesty 的 checkpoint/earlier version 是记忆版本可逆与溯源，
  非 workflow run 的'同一 Run ID 回退到早期点开新 attempt'；
- online_repair_honesty 的 no_rerun 是"不能重跑失败步骤只能追加节点"的服务修复诚实，
  非时间旅行；
- 全仓 grep time travel / 同一 Run ID / new attempt 零直接命中。
- 只判声明自洽，不承诺真有 time-travel 引擎在跑（存在≠有效性 KB-RSI07/KB-META01）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 TTR.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag TTR_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"time_travel", "reset", "hybrid"})

_A = {
    "invalid": "TTR.INVALID_INPUT",
    "run_id_changed": "TTR.RUN_ID_CHANGED",
    "terminate_rebuild": "TTR.TERMINATE_REBUILD",
    "late_result_pollution": "TTR.LATE_RESULT_POLLUTION",
    "point_untraceable": "TTR.POINT_UNTRACEABLE",
    "rerun_ok": "TTR.RERUN_OK",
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
    return {"subject": subject, "ttr_code": code, **_boundary_fields()}


def check_same_run_id(subject, *, mode: str = "time_travel",
                      run_id_unchanged: bool = True,
                      new_run_created: bool = False) -> dict:
    """time_travel 须保持同一 Run ID，不终止重建新 run。"""
    if mode not in _MODE or _bad_bool(run_id_unchanged, new_run_created):
        return _mk(subject, _A["invalid"])
    if mode == "time_travel" and (not run_id_unchanged or new_run_created):
        return _mk(subject, _A["run_id_changed"])
    return _mk(subject, _A["rerun_ok"])


def check_new_attempt(subject, *, mode: str = "time_travel",
                      earlier_point_selected: bool = True,
                      new_attempt_opened: bool = True) -> dict:
    """回退到早期点后开新 run attempt，而非新建 run。"""
    if mode not in _MODE or _bad_bool(earlier_point_selected, new_attempt_opened):
        return _mk(subject, _A["invalid"])
    if mode == "time_travel" and (not earlier_point_selected or not new_attempt_opened):
        return _mk(subject, _A["terminate_rebuild"])
    return _mk(subject, _A["rerun_ok"])


def check_late_result_discarded(subject, *, late_result_discarded: bool = True,
                                canceled_attempt_returns_later: bool = True) -> dict:
    """被取消 attempt 的迟到结果须丢弃，不污染回退后的 run。"""
    if _bad_bool(late_result_discarded, canceled_attempt_returns_later):
        return _mk(subject, _A["invalid"])
    if canceled_attempt_returns_later and not late_result_discarded:
        return _mk(subject, _A["late_result_pollution"])
    return _mk(subject, _A["rerun_ok"])


def check_point_traceable(subject, *, return_point_id: str = "step-7",
                          return_point_traceable: bool = True) -> dict:
    """回退点须可追溯（有明确 Step/attempt 标识）。"""
    if not isinstance(return_point_id, str) or not return_point_id or _bad_bool(return_point_traceable):
        return _mk(subject, _A["invalid"])
    if not return_point_traceable:
        return _mk(subject, _A["point_untraceable"])
    return _mk(subject, _A["rerun_ok"])


def audit(subject, *, mode: str = "time_travel", run_id_unchanged: bool = True,
          new_run_created: bool = False, earlier_point_selected: bool = True,
          new_attempt_opened: bool = True, late_result_discarded: bool = True,
          canceled_attempt_returns_later: bool = True, return_point_id: str = "step-7",
          return_point_traceable: bool = True) -> dict:
    """时间旅行重跑全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_same_run_id(subject, mode=mode, run_id_unchanged=run_id_unchanged,
                          new_run_created=new_run_created),
        check_new_attempt(subject, mode=mode, earlier_point_selected=earlier_point_selected,
                          new_attempt_opened=new_attempt_opened),
        check_late_result_discarded(subject, late_result_discarded=late_result_discarded,
                                    canceled_attempt_returns_later=canceled_attempt_returns_later),
        check_point_traceable(subject, return_point_id=return_point_id,
                              return_point_traceable=return_point_traceable),
    ]
    for s in steps:
        if s["ttr_code"] != _A["rerun_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["ttr_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_id_changed": check_same_run_id("c1", run_id_unchanged=False)["ttr_code"] == _A["run_id_changed"],
        "C1_new_run": check_same_run_id("c1b", new_run_created=True)["ttr_code"] == _A["run_id_changed"],
        "C1_reset_mode_ok": check_same_run_id("c1c", mode="reset", run_id_unchanged=False, new_run_created=True)["ttr_code"] == _A["rerun_ok"],
        "C1_clean": check_same_run_id("c1d")["ttr_code"] == _A["rerun_ok"],
        "C2_no_earlier": check_new_attempt("c2", earlier_point_selected=False)["ttr_code"] == _A["terminate_rebuild"],
        "C2_no_attempt": check_new_attempt("c2b", new_attempt_opened=False)["ttr_code"] == _A["terminate_rebuild"],
        "C2_clean": check_new_attempt("c2c")["ttr_code"] == _A["rerun_ok"],
        "C3_late_pollution": check_late_result_discarded("c3", late_result_discarded=False)["ttr_code"] == _A["late_result_pollution"],
        "C3_no_late_ok": check_late_result_discarded("c3b", late_result_discarded=False, canceled_attempt_returns_later=False)["ttr_code"] == _A["rerun_ok"],
        "C3_clean": check_late_result_discarded("c3c")["ttr_code"] == _A["rerun_ok"],
        "C4_untraceable": check_point_traceable("c4", return_point_traceable=False)["ttr_code"] == _A["point_untraceable"],
        "C4_empty_id": check_point_traceable("c4b", return_point_id="")["ttr_code"] == _A["invalid"],
        "C4_clean": check_point_traceable("c4c")["ttr_code"] == _A["rerun_ok"],
        "enum_guard": check_same_run_id("c5", mode="maybe")["ttr_code"] == _A["invalid"],
        "bool_guard": check_late_result_discarded("c6", late_result_discarded="yes")["ttr_code"] == _A["invalid"],
        "audit_id_changed": audit("c7", run_id_unchanged=False)["ok"] is False,
        "audit_no_attempt": audit("c8", new_attempt_opened=False)["ok"] is False,
        "audit_late": audit("c9", late_result_discarded=False)["ok"] is False,
        "audit_untraceable": audit("c10", return_point_traceable=False)["ok"] is False,
        "audit_clean": audit("c11")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "TTR_PROBE_SCORED" if ok else "TTR_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "id_changed": audit("live_c1", run_id_unchanged=False)["ok"] is False,
        "no_attempt": audit("live_c2", new_attempt_opened=False)["ok"] is False,
        "late_result": audit("live_c3", late_result_discarded=False)["ok"] is False,
        "untraceable": audit("live_c4", return_point_traceable=False)["ok"] is False,
        "reset_mode_ok": audit("live_c5", mode="reset", run_id_unchanged=False,
                               new_run_created=True, earlier_point_selected=False,
                               new_attempt_opened=False)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "TTR_LIVE_GREEN" if ok else "TTR_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
