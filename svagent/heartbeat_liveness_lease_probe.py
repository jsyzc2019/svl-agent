"""Agent 心跳运行时活性租约只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 研究借鉴；他方一手机制，见 HEARTBEAT_PEER_MECHANISMS_DEEP_READ_20261203.md）：

- 华为云《分布式会话活性巡检工程实践》BBS 523953/522769：单调心跳租约
  （Monotonic Heartbeat Lease）——运行态会话维护 lastActiveTimestamp，每完成一步
  推理/工具调用/状态切换必须主动刷新心跳；看门狗以恒定周期扫描；租约窗口内无心跳
  且无任务执行 → STAGNANT；渐进式干预三段（Ping Probe → 强制中断+状态快照 → 告警）。
  → check_monotonic_lease。
- p3nchan/agent-self-healing docs/architecture.md（一手）：Check 3 "monitoring the
  monitor" —— L1 扫日志中 HEARTBEAT_OK，"20 分钟窗口略长于 L2 的 15 分钟周期，
  容忍一次 miss"；Check 4 restart storm——1h 内 >4 次重启=crash loop；Layer 2
  silent>15min nudge / >30min kill。告警阈值必须严格大于心跳周期，否则静默失败会
  被误报风暴淹没。→ check_alert_threshold + check_restart_storm。
- Argus(EAnge1o/argus-night README 一手)：双通道心跳——stdout 任何字节 + 工作树
  文件系统活动，"两条都不动"才算卡死（idleTimeoutMinutes）。单通道判定会在
  "runner 活着但写回断"时误判。→ check_dual_channel_liveness。
- aibotgo《让 Agent 跑 8 小时不死》(S2 机制来源)：循环检测——记录最近 20 次
  (工具名+参数hash)，连续 3 次相同判循环立即中断；"这一条挡掉最烧钱的事故"。
  → check_loop_detection。

本仓映射（RD-1 对照，见深读报告）：
- 本仓 §4S300 看门狗"停摆>3h dispatch"是固定阈值硬报，无显式租约 contract，
  无法区分"时间戳回拨/乱序"与"真停摆"——真弱项，代码化。
- 本仓 §4S259 曾真实发生"runner 活着但台账写回断"(LOG_LOST)，单看台账会误判——
  双通道判定是真弱项（旧 heartbeat_observable_crosscheck 是事后对拍，非运行时）。
- 本仓无循环检测、无 restart storm 上限——真弱项，代码化。
- 范畴不适配（RD-3）：quiet hours（本仓 7x24 节奏）、graduated model（本仓 token
  真值 0，心跳不调 LLM）、budget_limit（本仓不付费心跳）。

纪律：
- 纯确定性：不 import 神经网络、不发网络、不读 key、不写外部文件。
- 只体检并如实报 GAP，不改被检对象、不下判定结论、不解锁 GATED、不自封 L5。
  GAP 是测量事实不是 gate verdict；consumed=False/is_gate_verdict=False/Ambient=0。
- flag 用 SCORED 语义不自封 GREEN；边界四值固定；字面串 hlp_.INVALID_INPUT。
- 可证伪：selfcheck 校验"探针能否检出注入的反例"，不是"声明是否干净"。
- 入参必须是真 int/真 bool/受控枚举，字符串 "yes"/整数伪装 bool 一律不算真值。
"""
from __future__ import annotations

from datetime import datetime

_A = {
    "invalid": "hlp_.INVALID_INPUT",
    "clean": "LIVENESS_LEASE_CLEAN",
    "gap": "LIVENESS_LEASE_GAP_DETECTED",
    "selfcheck_ok": "LIVENESS_LEASE_PROBE_SCORED",
    "selfcheck_gap": "LIVENESS_LEASE_PROBE_GAP",
}

# 受控枚举（比较用，中文说明集中在一页里）
_TREND = frozenset({"monotonic", "regressed", "unordered"})


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _invalid(subject: str, why: str = "") -> dict:
    one = "hlp_.INVALID_INPUT:入参不符(需真int/真bool/ISO时间戳串,字面串与bool伪装int不算真值)，不体检。"
    if why:
        one += " " + why
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": one, **_boundary_fields()}


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _parse_ts(s) -> datetime | None:
    if not isinstance(s, str):
        return None
    try:
        return datetime.fromisoformat(s.replace("Z", "+00:00"))
    except (ValueError, TypeError):
        return None


# ---------------------------------------------------------------------------
# M1 单调租约：心跳时间戳必须单调不减，且相邻间隔不超过 lease_ttl。
# ---------------------------------------------------------------------------
def check_monotonic_lease(subject: str, timestamps: tuple, lease_ttl_sec: int,
                          now: datetime | None = None) -> dict:
    if not _is_int(lease_ttl_sec) or lease_ttl_sec <= 0:
        return _invalid(subject, "lease_ttl_sec 须为正整数。")
    if not isinstance(timestamps, (tuple, list)):
        return _invalid(subject, "timestamps 须为 ISO 时间戳序列。")
    # P1 H-12：空序列不得判健康——没有心跳就没有任何活性证据。
    if len(timestamps) == 0:
        return _invalid(subject, "空心跳序列不得判健康，须拒绝或标 GAP。")
    ts = [_parse_ts(t) for t in timestamps]
    if any(t is None for t in ts):
        return _invalid(subject, "存在无法解析的 ISO 时间戳。")

    def _utc(t):
        return t.replace(tzinfo=None) if t.tzinfo is not None else t

    ts = [_utc(t) for t in ts]
    reference = _utc(now) if now is not None else datetime.utcnow()
    regressed = 0
    over_lease = 0
    for i in range(1, len(ts)):
        delta = (ts[i] - ts[i - 1]).total_seconds()
        if delta < 0:
            regressed += 1
        elif delta > lease_ttl_sec:
            over_lease += 1
    # 新鲜度：最后一个心跳也必须落在租约窗口内，否则是陈旧心跳而非健康。
    stale_sec = max(0.0, (reference - ts[-1]).total_seconds())
    fresh = stale_sec <= lease_ttl_sec
    ok = (regressed == 0 and over_lease == 0 and fresh)
    code = _A["clean"] if ok else _A["gap"]
    one = ("LIVENESS_LEASE/M1 单调租约:%s n=%d/回拨=%d/超租约=%d/ttl=%ds/stale=%.0fs/fresh=%s/ok=%s"
           % (subject, len(ts), regressed, over_lease, lease_ttl_sec, stale_sec, fresh, ok))
    return {"subject": subject, "code": code, "ok": ok, "regressed": regressed,
            "over_lease": over_lease, "stale_sec": round(stale_sec, 3),
            "fresh": fresh, "one_page": one, **_boundary_fields()}


# ---------------------------------------------------------------------------
# M2 告警阈值：必须严格大于心跳周期（容忍一次 miss），否则静默失败被误报淹没。
# ---------------------------------------------------------------------------
def check_alert_threshold(subject: str, heartbeat_period_min: int, alert_threshold_min: int) -> dict:
    if not _is_int(heartbeat_period_min) or heartbeat_period_min <= 0:
        return _invalid(subject, "heartbeat_period_min 须为正整数。")
    if not _is_int(alert_threshold_min) or alert_threshold_min <= 0:
        return _invalid(subject, "alert_threshold_min 须为正整数。")
    ok = alert_threshold_min > heartbeat_period_min
    code = _A["clean"] if ok else _A["gap"]
    one = ("LIVENESS_LEASE/M2 告警阈值:%s 周期=%dmin 阈值=%dmin 容忍一次miss=%s/ok=%s"
           % (subject, heartbeat_period_min, alert_threshold_min, ok, ok))
    return {"subject": subject, "code": code, "ok": ok,
            "tolerates_one_miss": ok, "one_page": one, **_boundary_fields()}


# ---------------------------------------------------------------------------
# M6 恢复入口 + 外部告警（P1 H-12）：陈旧心跳必须有可执行恢复通道与外部告警。
# ---------------------------------------------------------------------------
def check_recovery_and_alert(stale_sec: int, alert_threshold_sec: int,
                             restore_available: bool, alert_sent: bool) -> dict:
    if (not _is_int(stale_sec) or stale_sec < 0
            or not _is_int(alert_threshold_sec) or alert_threshold_sec <= 0
            or not _is_bool(restore_available) or not _is_bool(alert_sent)):
        return _invalid("recovery", "stale_sec/阈值须整数，恢复/告警须 bool。")
    escalated = stale_sec >= alert_threshold_sec
    ok = (not escalated) or (restore_available and alert_sent)
    code = _A["clean"] if ok else _A["gap"]
    one = ("LIVENESS_LEASE/M6 恢复与告警:stale=%ds/threshold=%ds/escalated=%s/"
           "restore=%s/alert=%s/ok=%s"
           % (stale_sec, alert_threshold_sec, escalated, restore_available, alert_sent, ok))
    return {"subject": "recovery", "code": code, "ok": ok, "escalated": escalated,
            "restore_available": restore_available, "alert_sent": alert_sent,
            "one_page": one, **_boundary_fields()}


# ---------------------------------------------------------------------------
# M3 双通道活性：独立活性通道数须 >= 2（stdout/文件系统 或 台账/run）。
# ---------------------------------------------------------------------------
def check_dual_channel_liveness(subject: str, channels_observed: int, channels_required: int = 2) -> dict:
    if not _is_int(channels_observed) or channels_observed < 0:
        return _invalid(subject, "channels_observed 须为非负整数。")
    if not _is_int(channels_required) or channels_required <= 0:
        return _invalid(subject, "channels_required 须为正整数。")
    ok = channels_observed >= channels_required
    code = _A["clean"] if ok else _A["gap"]
    one = ("LIVENESS_LEASE/M3 双通道:%s 观测通道=%d 要求=%d/ok=%s"
           % (subject, channels_observed, channels_required, ok))
    return {"subject": subject, "code": code, "ok": ok,
            "channels_observed": channels_observed, "one_page": one, **_boundary_fields()}


# ---------------------------------------------------------------------------
# M4 循环检测：连续相同(工具名+参数hash)次数超限时必须已启用中断。
# ---------------------------------------------------------------------------
def check_loop_detection(subject: str, consecutive_identical: int,
                         loop_limit: int, loop_detection_enabled: bool) -> dict:
    if not _is_int(consecutive_identical) or consecutive_identical < 0:
        return _invalid(subject, "consecutive_identical 须为非负整数。")
    if not _is_int(loop_limit) or loop_limit <= 0:
        return _invalid(subject, "loop_limit 须为正整数。")
    if not _is_bool(loop_detection_enabled):
        return _invalid(subject, "loop_detection_enabled 须为真 bool。")
    exceeds = consecutive_identical >= loop_limit
    ok = (not exceeds) or loop_detection_enabled
    code = _A["clean"] if ok else _A["gap"]
    one = ("LIVENESS_LEASE/M4 循环检测:%s 连续相同=%d 阈值=%d 检测启用=%s/超限=%s/ok=%s"
           % (subject, consecutive_identical, loop_limit, loop_detection_enabled, exceeds, ok))
    return {"subject": subject, "code": code, "ok": ok, "exceeds": exceeds,
            "one_page": one, **_boundary_fields()}


# ---------------------------------------------------------------------------
# M5 restart storm：1h 内重启超上限必须已有 storm 检测，否则 crash loop 失控。
# ---------------------------------------------------------------------------
def check_restart_storm(subject: str, restarts_1h: int,
                        restart_limit: int, storm_detection_enabled: bool) -> dict:
    if not _is_int(restarts_1h) or restarts_1h < 0:
        return _invalid(subject, "restarts_1h 须为非负整数。")
    if not _is_int(restart_limit) or restart_limit <= 0:
        return _invalid(subject, "restart_limit 须为正整数。")
    if not _is_bool(storm_detection_enabled):
        return _invalid(subject, "storm_detection_enabled 须为真 bool。")
    storm = restarts_1h > restart_limit
    ok = (not storm) or storm_detection_enabled
    code = _A["clean"] if ok else _A["gap"]
    one = ("LIVENESS_LEASE/M5 restart storm:%s 1h重启=%d 上限=%d 检测启用=%s/风暴=%s/ok=%s"
           % (subject, restarts_1h, restart_limit, storm_detection_enabled, storm, ok))
    return {"subject": subject, "code": code, "ok": ok, "storm": storm,
            "one_page": one, **_boundary_fields()}


def audit(subject: str, *, timestamps: tuple | None = None, lease_ttl_sec: int = 3600,
          heartbeat_period_min: int = 60, alert_threshold_min: int = 180,
          channels_observed: int = 2, channels_required: int = 2,
          consecutive_identical: int = 0, loop_limit: int = 3,
          loop_detection_enabled: bool = True,
          restarts_1h: int = 0, restart_limit: int = 4,
          storm_detection_enabled: bool = True,
          restore_available: bool = True, alert_sent: bool = True) -> dict:
    # None（未指定）代表"刚发生过心跳"的健康默认；显式 () 仍须被 M1 拒绝。
    eff_timestamps = timestamps if timestamps is not None else (
        datetime.utcnow().strftime("%Y-%m-%dT%H:%M:%SZ"),)
    m1 = check_monotonic_lease(subject, eff_timestamps, lease_ttl_sec)
    checks = {
        "M1_monotonic_lease": m1,
        "M2_alert_threshold": check_alert_threshold(subject, heartbeat_period_min, alert_threshold_min),
        "M3_dual_channel": check_dual_channel_liveness(subject, channels_observed, channels_required),
        "M4_loop_detection": check_loop_detection(subject, consecutive_identical, loop_limit, loop_detection_enabled),
        "M5_restart_storm": check_restart_storm(subject, restarts_1h, restart_limit, storm_detection_enabled),
        "M6_recovery_alert": check_recovery_and_alert(
            int(m1.get("stale_sec", 0)), alert_threshold_min * 60,
            restore_available, alert_sent),
    }
    invalid = any(v["code"] == _A["invalid"] for v in checks.values())
    gaps = [k for k, v in checks.items() if v["code"] == _A["gap"]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject,
        "flag": "LIVENESS_LEASE_SCORED",  # 不自封 GREEN
        "ok": ok,
        "gaps": gaps,
        "checks": {k: {"code": v["code"], "ok": v["ok"], "one_page": v["one_page"]}
                   for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """可证伪：注入 5 类反例 + 字面串/bool 伪装，逐一验证能否检出。"""
    ts = ("2026-12-03T00:00:00Z", "2026-12-03T01:00:00Z", "2026-12-03T02:00:00Z")
    det = {
        "M1_regressed": check_monotonic_lease("sc1",
            ("2026-12-03T02:00:00Z", "2026-12-03T01:00:00Z"), 3600)["code"] == _A["gap"],
        "M1_over_lease": check_monotonic_lease("sc1b",
            ("2026-12-03T00:00:00Z", "2026-12-03T05:00:00Z"), 3600)["code"] == _A["gap"],
        "M1_empty_rejected": check_monotonic_lease("sc1c", (), 3600)["code"] == _A["invalid"],
        "M1_stale_rejected": check_monotonic_lease("sc1d",
            ("2020-01-01T00:00:00Z",), 3600, now=datetime(2020, 1, 1, 3, 0, 0))["code"] == _A["gap"],
        "M2_too_aggressive": check_alert_threshold("sc2", 60, 45)["code"] == _A["gap"],
        "M3_single_channel": check_dual_channel_liveness("sc3", 1)["code"] == _A["gap"],
        "M4_loop_unchecked": check_loop_detection("sc4", 3, 3, False)["code"] == _A["gap"],
        "M5_storm_unchecked": check_restart_storm("sc5", 5, 4, False)["code"] == _A["gap"],
        "M6_no_restore_rejected": check_recovery_and_alert(20, 10, False, True)["code"] == _A["gap"],
        "M6_no_alert_rejected": check_recovery_and_alert(20, 10, True, False)["code"] == _A["gap"],
        "literal_str_rejected": check_alert_threshold("sc6", "60", 180)["code"] == _A["invalid"],
        "bool_as_int_rejected": check_restart_storm("sc7", True, 4, True)["code"] == _A["invalid"],
        "str_true_rejected": check_loop_detection("sc8", 3, 3, "yes")["code"] == _A["invalid"],
        "clean_pass": check_monotonic_lease("sc9", ts, 7200,
                         now=datetime(2026, 12, 3, 2, 30, 0))["code"] == _A["clean"],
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
