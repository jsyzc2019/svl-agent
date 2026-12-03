"""自持心跳链韧性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 研究借鉴；他方一手机制，见 HEARTBEAT_PEER_MECHANISMS_DEEP_READ_20261203.md）：

- uameer/heartbeat README（KAIROS 复刻，一手）：append-only daily logs——"it cannot
  erase its own history"；每 tick write_learning 结构化 JSONL；autoDream 每日巩固。
  → check_append_only_heartbeat。
- p3nchan/agent-self-healing architecture.md（一手）：Quiet Hours 只降 L2/L3 活动，
  "Layer 1 continues (process monitoring never sleeps)"；Maximum Restarts 每任务最多
  2 次自动重启；Pulse Limits 每任务上限 10 次；层间不重叠（"no layer duplicates
  another's work"）。→ check_monitor_never_sleeps + check_restart_cap。
- Argus(EAnge1o/argus-night，一手)：quota-aware resume 睡到重置点再续"同一会话"，
  但"The nap never crosses your --until deadline"；连续 6 次立即配额触顶 → 熔断放弃，
  "绝不整晚空转"；指数退避 30s→30min 封顶。→ check_nap_respects_deadline +
  check_circuit_breaker。
- GitHub 官方社区讨论 #210012/#211723 + CronEngine 指南（S1 平台一手共识）：
  schedule 是 best-effort，高负载延迟/丢弃且"there is no per-event disposition log"；
  可靠模式=外部时钟 workflow_dispatch + schedule 作 fallback；expected-vs-created
  timeline 是唯一可查证据；cron 最短 5 分钟；公开仓 60 天不活动自动禁用。
  → check_dispatch_primary_schedule_fallback + check_expected_vs_created +
  check_idle_disable_guard。

本仓映射（RD-1 对照）：
- 本仓 §4S301 relay 自持链（dispatch→心跳→dispatch 递归）已坐实闭环，但这是
  "自己 dispatch 自己"——若某跳失败，无熔断/无 nap 边界/无 expected-vs-created
  对拍，链断可能静默。上述他方机制是本仓自持链的真弱项，代码化体检。
- 范畴不适配（RD-3）：autoDream 记忆巩固（本仓账本/知识库另司其职，非心跳职责）、
  worktree 并行、graduated model。

纪律：同 heartbeat_liveness_lease_probe——纯只读、四值边界固定、字面串
ssc_.INVALID_INPUT、flag SCORED 不自封 GREEN、真 bool/真 int、可证伪 selfcheck。
"""
from __future__ import annotations

_A = {
    "invalid": "ssc_.INVALID_INPUT",
    "clean": "SELF_SUSTAIN_CLEAN",
    "gap": "SELF_SUSTAIN_GAP_DETECTED",
    "selfcheck_ok": "SELF_SUSTAIN_PROBE_SCORED",
    "selfcheck_gap": "SELF_SUSTAIN_PROBE_GAP",
}


def _boundary_fields() -> dict:
    return {"verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True}


def _invalid(subject: str, why: str) -> dict:
    one = "ssc_.INVALID_INPUT:入参不符(需真int/真bool/受控枚举),不体检。" + why
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": one, **_boundary_fields()}


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


# 派生自 uameer/heartbeat：append-only 账本不可擦除自身历史。
def check_append_only_heartbeat(subject: str, historical_lines: int,
                                current_lines: int) -> dict:
    if not _is_int(historical_lines) or historical_lines < 0:
        return _invalid(subject, "historical_lines 须非负整数。")
    if not _is_int(current_lines) or current_lines < 0:
        return _invalid(subject, "current_lines 须非负整数。")
    ok = current_lines >= historical_lines
    code = _A["clean"] if ok else _A["gap"]
    one = ("SELF_SUSTAIN/append-only:%s 历史行=%d 现行=%d 未删历史=%s"
           % (subject, historical_lines, current_lines, ok))
    return {"subject": subject, "code": code, "ok": ok, "one_page": one, **_boundary_fields()}


# 派生自 p3nchan：安静时段基础监控层不能睡（monitor never sleeps）。
def check_monitor_never_sleeps(subject: str, quiet_hours: bool,
                               base_monitor_active: bool) -> dict:
    if not _is_bool(quiet_hours) or not _is_bool(base_monitor_active):
        return _invalid(subject, "quiet_hours/base_monitor_active 须真 bool。")
    ok = (not quiet_hours) or base_monitor_active
    code = _A["clean"] if ok else _A["gap"]
    one = ("SELF_SUSTAIN/monitor:%s 安静时段=%s 基础监控活跃=%s/ok=%s"
           % (subject, quiet_hours, base_monitor_active, ok))
    return {"subject": subject, "code": code, "ok": ok, "one_page": one, **_boundary_fields()}


# 派生自 p3nchan：每任务自动重启次数上限。
def check_restart_cap(subject: str, restarts: int, cap: int) -> dict:
    if not _is_int(restarts) or restarts < 0:
        return _invalid(subject, "restarts 须非负整数。")
    if not _is_int(cap) or cap <= 0:
        return _invalid(subject, "cap 须正整数。")
    ok = restarts <= cap
    code = _A["clean"] if ok else _A["gap"]
    one = ("SELF_SUSTAIN/restart-cap:%s 重启=%d 上限=%d/ok=%s"
           % (subject, restarts, cap, ok))
    return {"subject": subject, "code": code, "ok": ok, "one_page": one, **_boundary_fields()}


# 派生自 Argus：配额 nap 不能越过 --until 截止点。
def check_nap_respects_deadline(subject: str, nap_end_hour: int, deadline_hour: int) -> dict:
    if not _is_int(nap_end_hour) or not _is_int(deadline_hour):
        return _invalid(subject, "nap_end_hour/deadline_hour 须整数(UTC小时)。")
    ok = nap_end_hour <= deadline_hour
    code = _A["clean"] if ok else _A["gap"]
    one = ("SELF_SUSTAIN/nap-deadline:%s nap结束=%dZ 截止=%dZ 不越界=%s"
           % (subject, nap_end_hour, deadline_hour, ok))
    return {"subject": subject, "code": code, "ok": ok, "one_page": one, **_boundary_fields()}


# 派生自 Argus：连续触顶必须熔断放弃，不整晚空转。
def check_circuit_breaker(subject: str, consecutive_hits: int,
                          breaker_at: int, circuit_enabled: bool) -> dict:
    if not _is_int(consecutive_hits) or consecutive_hits < 0:
        return _invalid(subject, "consecutive_hits 须非负整数。")
    if not _is_int(breaker_at) or breaker_at <= 0:
        return _invalid(subject, "breaker_at 须正整数。")
    if not _is_bool(circuit_enabled):
        return _invalid(subject, "circuit_enabled 须真 bool。")
    should_break = consecutive_hits >= breaker_at
    ok = (not should_break) or circuit_enabled
    code = _A["clean"] if ok else _A["gap"]
    one = ("SELF_SUSTAIN/circuit:%s 连续触顶=%d 熔断线=%d 熔断启用=%s/应熔断=%s/ok=%s"
           % (subject, consecutive_hits, breaker_at, circuit_enabled, should_break, ok))
    return {"subject": subject, "code": code, "ok": ok, "should_break": should_break,
            "one_page": one, **_boundary_fields()}


# 派生自 GitHub #210012/#211723：dispatch 为主、schedule 为 fallback。
def check_dispatch_primary_schedule_fallback(subject: str,
                                             dispatch_enabled: bool,
                                             schedule_enabled: bool) -> dict:
    if not _is_bool(dispatch_enabled) or not _is_bool(schedule_enabled):
        return _invalid(subject, "dispatch_enabled/schedule_enabled 须真 bool。")
    ok = dispatch_enabled and schedule_enabled
    code = _A["clean"] if ok else _A["gap"]
    one = ("SELF_SUSTAIN/trigger:%s dispatch主通道=%s schedule兜底=%s/ok=%s"
           % (subject, dispatch_enabled, schedule_enabled, ok))
    return {"subject": subject, "code": code, "ok": ok, "one_page": one, **_boundary_fields()}


# 派生自 GitHub：expected-vs-created 是唯一可查的调度健康证据。
def check_expected_vs_created(subject: str, expected_slots: int, created_runs: int,
                              disposition_log_available: bool = False) -> dict:
    if not _is_int(expected_slots) or expected_slots <= 0:
        return _invalid(subject, "expected_slots 须正整数。")
    if not _is_int(created_runs) or created_runs < 0:
        return _invalid(subject, "created_runs 须非负整数。")
    if not _is_bool(disposition_log_available):
        return _invalid(subject, "disposition_log_available 须真 bool。")
    ok = created_runs >= expected_slots
    code = _A["clean"] if ok else _A["gap"]
    one = ("SELF_SUSTAIN/expected-vs-created:%s 预期时隙=%d 实际run=%d 缺失=%d "
           "平台无逐事件日志=%s/ok=%s"
           % (subject, expected_slots, created_runs, max(0, expected_slots - created_runs),
              not disposition_log_available, ok))
    return {"subject": subject, "code": code, "ok": ok,
            "missing": max(0, expected_slots - created_runs),
            "one_page": one, **_boundary_fields()}


# 派生自 GitHub：公开仓 60 天不活动自动禁用 schedule，需 keepalive 兜底。
def check_idle_disable_guard(subject: str, idle_days: int,
                             keepalive_enabled: bool, disable_after_days: int = 60) -> dict:
    if not _is_int(idle_days) or idle_days < 0:
        return _invalid(subject, "idle_days 须非负整数。")
    if not _is_bool(keepalive_enabled):
        return _invalid(subject, "keepalive_enabled 须真 bool。")
    if not _is_int(disable_after_days) or disable_after_days <= 0:
        return _invalid(subject, "disable_after_days 须正整数。")
    risky = idle_days >= disable_after_days
    ok = (not risky) or keepalive_enabled
    code = _A["clean"] if ok else _A["gap"]
    one = ("SELF_SUSTAIN/idle-guard:%s 空闲天=%d 平台禁用线=%d keepalive=%s/风险=%s/ok=%s"
           % (subject, idle_days, disable_after_days, keepalive_enabled, risky, ok))
    return {"subject": subject, "code": code, "ok": ok, "risky": risky,
            "one_page": one, **_boundary_fields()}


def audit(subject: str, *, historical_lines: int = 100, current_lines: int = 100,
          quiet_hours: bool = False, base_monitor_active: bool = True,
          restarts: int = 0, restart_cap: int = 2,
          nap_end_hour: int = 5, deadline_hour: int = 7,
          consecutive_hits: int = 0, breaker_at: int = 6, circuit_enabled: bool = True,
          dispatch_enabled: bool = True, schedule_enabled: bool = True,
          expected_slots: int = 24, created_runs: int = 24,
          disposition_log_available: bool = False,
          idle_days: int = 0, keepalive_enabled: bool = True,
          disable_after_days: int = 60) -> dict:
    checks = {
        "S1_append_only": check_append_only_heartbeat(subject, historical_lines, current_lines),
        "S2_monitor_never_sleeps": check_monitor_never_sleeps(subject, quiet_hours, base_monitor_active),
        "S3_restart_cap": check_restart_cap(subject, restarts, restart_cap),
        "S4_nap_deadline": check_nap_respects_deadline(subject, nap_end_hour, deadline_hour),
        "S5_circuit_breaker": check_circuit_breaker(subject, consecutive_hits, breaker_at, circuit_enabled),
        "S6_trigger_redundancy": check_dispatch_primary_schedule_fallback(subject, dispatch_enabled, schedule_enabled),
        "S7_expected_vs_created": check_expected_vs_created(subject, expected_slots, created_runs, disposition_log_available),
        "S8_idle_disable_guard": check_idle_disable_guard(subject, idle_days, keepalive_enabled, disable_after_days),
    }
    invalid = any(v["code"] == _A["invalid"] for v in checks.values())
    gaps = [k for k, v in checks.items() if v["code"] == _A["gap"]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject,
        "flag": "SELF_SUSTAIN_SCORED",
        "ok": ok,
        "gaps": gaps,
        "checks": {k: {"code": v["code"], "ok": v["ok"], "one_page": v["one_page"]}
                   for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "S1_erased_history": check_append_only_heartbeat("sc1", 100, 90)["code"] == _A["gap"],
        "S2_monitor_slept": check_monitor_never_sleeps("sc2", True, False)["code"] == _A["gap"],
        "S3_restart_over_cap": check_restart_cap("sc3", 3, 2)["code"] == _A["gap"],
        "S4_nap_crosses_deadline": check_nap_respects_deadline("sc4", 9, 7)["code"] == _A["gap"],
        "S5_no_circuit": check_circuit_breaker("sc5", 6, 6, False)["code"] == _A["gap"],
        "S6_no_dispatch": check_dispatch_primary_schedule_fallback("sc6", False, True)["code"] == _A["gap"],
        "S6_no_fallback": check_dispatch_primary_schedule_fallback("sc6b", True, False)["code"] == _A["gap"],
        "S7_missing_ticks": check_expected_vs_created("sc7", 24, 18)["code"] == _A["gap"],
        "S8_idle_no_keepalive": check_idle_disable_guard("sc8", 60, False)["code"] == _A["gap"],
        "literal_rejected": check_restart_cap("sc9", "3", 2)["code"] == _A["invalid"],
        "bool_as_int_rejected": check_append_only_heartbeat("sc10", True, 100)["code"] == _A["invalid"],
        "str_false_rejected": check_monitor_never_sleeps("sc11", "yes", True)["code"] == _A["invalid"],
        "clean_pass": check_circuit_breaker("sc12", 2, 6, True)["code"] == _A["clean"],
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
            "detected": det, "n": n, "passed": passed,
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
