""" VMP — Viewport Measurement Gate 只读体检探针（InfoQ PR 重构文章借鉴）。

一手出处（详见 INFOQ_PR_REBUILD_DEEP_READ_20261206.md）：
InfoQ《GitHub 能流畅打开百万行 PR 了，但人类审查 200 行就开始掉质量》
（Daniel Curtis 作 / 田橙译，2026-12-01；原文 github.blog 由 Alberto Gimeno 撰，2026-11-16）：
- '系统会在浏览器空闲时进行一次集中测量，批量读取已经挂载的区块，
  测量范围限制在视口前后约 2400 像素以内'；
- '布局修正会锚定在读者当前查看的内容上，因此界面不会在用户主动滚动时与其争夺位置'。

为什么是新牙（严格去重）：prefix_recovery_boundary.check_swa_window 是缓存命中查询
的局部窗口、heartbeat_liveness_lease_probe.check_monotonic_lease 是活性租约超时,
均无 'idle 门控 + 视口±窗口 + 批量读取已挂载区块 + 窗口外不得触发修正' 语义。
全仓无该判据。

纪律：纯只读声明自洽，不承诺真有前端渲染/虚拟化引擎在跑（存在≠有效性
KB-META01/KB-RSI07）；self-reported 数字（2400px）不采信为普遍规律，仅作锚点。
受控枚举 mode + 真 bool，字面串/整数伪装一律 VMP.INVALID_INPUT；短路返回不事后加权；
中文锚点集中 _A；六字段边界固定；flag VMP_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"idle", "busy", "in_window", "out_window", "batch", "single", "writeback"})

_A = {
    "invalid": "VMP.INVALID_INPUT",
    "busy_measurement": "VMP.BUSY_MEASUREMENT",
    "out_of_window": "VMP.OUT_OF_WINDOW",
    "writeback_in_loop": "VMP.WRITEBACK_IN_LOOP",
    "single_read": "VMP.SINGLE_READ",
    "gate_ok": "VMP.GATE_OK",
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
    return {"subject": subject, "vmp_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_idle_gate(subject, *, mode: str = "idle",
                    idle_gated: bool = True, measured_while_busy: bool = False) -> dict:
    """集中测量须在空闲时进行；忙碌期测量拦截。"""
    if mode not in _MODE or _bad_bool(idle_gated, measured_while_busy):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if not idle_gated or measured_while_busy:
        return _mk(subject, _A["busy_measurement"], blocked_at="idle_gate")
    return _mk(subject, _A["gate_ok"])


def check_viewport_window(subject, *, mode: str = "in_window",
                          within_window: bool = True,
                          correction_anchored_to_viewpoint: bool = True,
                          fights_active_scroll: bool = False) -> dict:
    """测量限视口附近窗口；修正锚定读者视点、不与主动滚动争位。"""
    if mode not in _MODE or _bad_bool(within_window, correction_anchored_to_viewpoint,
                                      fights_active_scroll):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "out_window" or not within_window:
        return _mk(subject, _A["out_of_window"], blocked_at="window")
    if fights_active_scroll or not correction_anchored_to_viewpoint:
        return _mk(subject, _A["out_of_window"], blocked_at="anchor")
    return _mk(subject, _A["gate_ok"])


def check_batch_read_no_write(subject, *, mode: str = "batch",
                              batched_read: bool = True,
                              writes_back_to_layout: bool = False,
                              mounted_only: bool = True) -> dict:
    """批量读取已挂载区块且不写回布局；写回形成反馈回路拦截，单读拦截。"""
    if mode not in _MODE or _bad_bool(batched_read, writes_back_to_layout, mounted_only):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if writes_back_to_layout:
        return _mk(subject, _A["writeback_in_loop"], blocked_at="writeback")
    if mode == "single" or not batched_read:
        return _mk(subject, _A["single_read"], blocked_at="batch")
    if not mounted_only:
        return _mk(subject, _A["single_read"], blocked_at="mounted")
    return _mk(subject, _A["gate_ok"])


def selfcheck() -> dict:
    det = {
        "idle_gate_clean": check_idle_gate("s")["vmp_code"] == _A["gate_ok"],
        "busy_rejected": check_idle_gate("s", mode="busy", measured_while_busy=True)["vmp_code"] == _A["busy_measurement"],
        "idle_off_rejected": check_idle_gate("s", idle_gated=False)["vmp_code"] == _A["busy_measurement"],
        "window_clean": check_viewport_window("s")["vmp_code"] == _A["gate_ok"],
        "out_window_rejected": check_viewport_window("s", mode="out_window", within_window=False)["vmp_code"] == _A["out_of_window"],
        "scroll_fight_rejected": check_viewport_window("s", fights_active_scroll=True)["vmp_code"] == _A["out_of_window"],
        "anchor_off_rejected": check_viewport_window("s", correction_anchored_to_viewpoint=False)["vmp_code"] == _A["out_of_window"],
        "batch_clean": check_batch_read_no_write("s")["vmp_code"] == _A["gate_ok"],
        "writeback_rejected": check_batch_read_no_write("s", mode="writeback", writes_back_to_layout=True)["vmp_code"] == _A["writeback_in_loop"],
        "single_rejected": check_batch_read_no_write("s", mode="single", batched_read=False)["vmp_code"] == _A["single_read"],
        "unmounted_rejected": check_batch_read_no_write("s", mounted_only=False)["vmp_code"] == _A["single_read"],
        "str_mode_invalid": check_idle_gate("s", mode="idle_clean")["vmp_code"] == _A["invalid"],
        "int_bool_invalid": check_idle_gate("s", idle_gated=1)["vmp_code"] == _A["invalid"],
        "str_bool_invalid": check_viewport_window("s", within_window="true")["vmp_code"] == _A["invalid"],
        "blocked_at_present": check_idle_gate("s", measured_while_busy=True)["blocked_at"] == "idle_gate",
        "six_fields_fixed": all(check_idle_gate("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["gate_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "VMP_PROBE_SCORED" if ok else "VMP_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "idle_clean": check_idle_gate("live")["vmp_code"] == _A["gate_ok"],
        "window_clean": check_viewport_window("live")["vmp_code"] == _A["gate_ok"],
        "batch_clean": check_batch_read_no_write("live")["vmp_code"] == _A["gate_ok"],
    }
    return {"flag": "VMP_PROBE_SCORED" if all(shots.values()) else "VMP_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
