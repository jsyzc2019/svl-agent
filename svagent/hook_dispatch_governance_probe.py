"""Hook 分发治理(HDG)只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 ECC 开源项目精研借鉴；一手源码逐行取证，见
ECC_BORROWING_LANDING_20261203.md 与 ECC_DEEP_READ_20261203.md）：

- 仓库 affaan-m/ECC（MIT，agent harness 工程操作系统；GitHub Trees API 6756 条目非截断，
  raw 一手源码逐行精读）。本探针只借工程纪律语义，不改判定、不安装、不执行其脚本。
- 三条可借鉴纪律 → 七个体检维度：
  · 单一真值源（scripts/lib/context-gate-state.js 注释逐字："Single source of truth ...
    advisory hooks ... defer to the gate instead of emitting contradictory guidance"）
    → check_single_source_defer。
  · 默认惰性 / opt-in enforce（context-gate 三模式 advisory|enforce|off，默认 advisory
    完全 inert；"a typo'd mode can never silently flip enforcement on"）
    → check_default_inert。
  · 严格整数解析（resolvePct 拒绝 parseInt('90abc')=90 静默漂移）
    → check_strict_int_parse。
  · 无效配置一次性告警（per-process Set 去重，per typos 不刷屏也不静默）
    → check_oneshot_warn。
  · runner 路径可信根（runner.startsWith(resolvedRoot + sep) 防越界）
    → check_trusted_root。
  · 失败可见但不阻断（stderr 可见、顶层 catch 只写 stderr 不阻断主流程）
    → check_fail_visible_nonblocking。
  · dry-run 预览（buildDryRunPreview / ECC_DRY_RUN=1，先预览再执行可回源）
    → check_dryrun_preview。

本仓映射（RD-1 对照）：
- 全仓 grep single source of truth / advisory / opt-in / dry_run / trusted_root /
  dispatcher / 默认惰性 / 输入边界 / fail.visible 零命中；
- 既有心跳三探针（liveness_lease / observable_crosscheck / writeback_guard）管活性与
  写回守卫，self_sustain_chain 管自持链韧性，均非"多 hook 建议收敛 + 默认惰性 +
  输入边界与失败可见"的治理纪律；
- 与 §4S301 三龙治水收敛同构，是该痛点的工程范式层体检补位。

纪律：纯只读；受控枚举 advisory/enforce/off + 真 bool + 非负 int + str；字面串、
整数伪装 bool、非法枚举、partial 一律 HDG.INVALID_INPUT；短路返回不事后加权；中文
锚点 _A 集中；六字段边界固定；flag HDG_SCORED 不自封 GREEN；无 all_passed；终局
裁定权在用户。
"""
from __future__ import annotations

_MODE_ENUM = frozenset({"advisory", "enforce", "off"})

_A = {
    "invalid": ("HDG.INVALID_INPUT", "入参非受控枚举/真bool/非负int/str——字面串或整数伪装一律flag,不体检"),
    # V1 单一真值源收敛
    "single_source_defer": ("HDG.SINGLE_SOURCE_DEFER", "多advisory收敛到单一gate——无矛盾建议"),
    "multi_source_contradiction": ("HDG.MULTI_SOURCE_CONTRADICTION", "多advisory各自发建议无单一真值源——同context band矛盾"),
    # V2 默认惰性 / opt-in enforce
    "default_inert": ("HDG.DEFAULT_INERT", "默认advisory惰性或显式enforce——不自封"),
    "self_activated_enforce": ("HDG.SELF_ACTIVATED_ENFORCE", "未经显式授权却强制生效——等同于自封L3/L5"),
    # V3 严格整数解析
    "strict_int_parse": ("HDG.STRICT_INT_PARSE", "阈值严格整数解析——拒绝'90abc'静默漂移"),
    "silent_parse_drift": ("HDG.SILENT_PARSE_DRIFT", "阈值静默解析漂移——parseInt('90abc')=90悄悄位移门禁"),
    # V4 无效配置一次性告警
    "oneshot_warn": ("HDG.ONESHOT_WARN", "误配置一次性告警——暴露又不刷屏"),
    "config_silent": ("HDG.CONFIG_SILENT", "误配置静默——typo悄悄翻转或关闭门禁"),
    # V5 runner 路径可信根
    "trusted_root_enforced": ("HDG.TRUSTED_ROOT_ENFORCED", "runner路径校验落在可信根内——防越界"),
    "path_unbounded": ("HDG.PATH_UNBOUNDED", "runner越界且未校验——可执行任意路径"),
    # V6 失败可见但不阻断
    "fail_visible_nonblocking": ("HDG.FAIL_VISIBLE_NONBLOCKING", "失败stderr可见且不阻断主流程——诊断不丢不崩主流程"),
    "fail_silent": ("HDG.FAIL_SILENT", "失败静默——stderr不可见诊断丢失"),
    "fail_blocking": ("HDG.FAIL_BLOCKING", "失败阻断主流程——hook崩溃拖垮全文"),
    # V7 dry-run 预览
    "dryrun_available": ("HDG.DRYRUN_AVAILABLE", "分发前可dry-run预览——先预览再执行可回源"),
    "no_dryrun_preview": ("HDG.NO_DRYRUN_PREVIEW", "有分发动作但无预览——不可预览不可回源"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class HdgVerdict:
    __slots__ = ("subject", "hdg_action", "hdg_code", "hdg_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.hdg_action = key
        self.hdg_code, self.hdg_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "hdg_action": self.hdg_action,
                "hdg_code": self.hdg_code, "hdg_message": self.hdg_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> HdgVerdict:
    return HdgVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_mode(*vals) -> bool:
    return any(v not in _MODE_ENUM for v in vals)


# V1 单一真值源收敛（context-gate-state.js defer to the gate）
def check_single_source_defer(subject: str, advisory_count: int,
                              defers_to_gate: bool) -> HdgVerdict:
    if not _is_int(advisory_count) or advisory_count < 0:
        return _mk(subject, "invalid")
    if not _is_bool(defers_to_gate):
        return _mk(subject, "invalid")
    if advisory_count > 1 and not defers_to_gate:
        return _mk(subject, "multi_source_contradiction")
    return _mk(subject, "single_source_defer")


# V2 默认惰性 / opt-in enforce（advisory|enforce|off 默认 advisory）
def check_default_inert(subject: str, mode: str, enforce_explicit: bool) -> HdgVerdict:
    if _bad_mode(mode) or not _is_bool(enforce_explicit):
        return _mk(subject, "invalid")
    if mode == "enforce" and not enforce_explicit:
        return _mk(subject, "self_activated_enforce")
    return _mk(subject, "default_inert")


# V3 严格整数解析（拒绝 parseInt('90abc')=90 静默漂移）
def check_strict_int_parse(subject: str, threshold_raw: str,
                           strict_int: bool) -> HdgVerdict:
    if not isinstance(threshold_raw, str) or not _is_bool(strict_int):
        return _mk(subject, "invalid")
    body = threshold_raw[1:] if threshold_raw.startswith("-") else threshold_raw
    pure_int = bool(body) and body.isdigit()
    if not pure_int and not strict_int:
        return _mk(subject, "silent_parse_drift")
    return _mk(subject, "strict_int_parse")


# V4 无效配置一次性告警（per-process Set 去重）
def check_oneshot_warn(subject: str, invalid_config_seen: bool,
                       warned_once: bool) -> HdgVerdict:
    if _bad_bool(invalid_config_seen, warned_once):
        return _mk(subject, "invalid")
    if invalid_config_seen and not warned_once:
        return _mk(subject, "config_silent")
    return _mk(subject, "oneshot_warn")


# V5 runner 路径可信根（runner.startsWith(resolvedRoot + sep)）
def check_trusted_root(subject: str, runner_in_root: bool,
                       path_validated: bool) -> HdgVerdict:
    if _bad_bool(runner_in_root, path_validated):
        return _mk(subject, "invalid")
    if not runner_in_root and not path_validated:
        return _mk(subject, "path_unbounded")
    return _mk(subject, "trusted_root_enforced")


# V6 失败可见但不阻断（stderr 可见、顶层 catch 不阻断主流程）
def check_fail_visible_nonblocking(subject: str, stderr_visible: bool,
                                   main_flow_blocked: bool) -> HdgVerdict:
    if _bad_bool(stderr_visible, main_flow_blocked):
        return _mk(subject, "invalid")
    if not stderr_visible:
        return _mk(subject, "fail_silent")
    if main_flow_blocked:
        return _mk(subject, "fail_blocking")
    return _mk(subject, "fail_visible_nonblocking")


# V7 dry-run 预览（buildDryRunPreview / ECC_DRY_RUN=1）
def check_dryrun_preview(subject: str, dispatch_planned: bool,
                         dry_run_previewable: bool) -> HdgVerdict:
    if _bad_bool(dispatch_planned, dry_run_previewable):
        return _mk(subject, "invalid")
    if dispatch_planned and not dry_run_previewable:
        return _mk(subject, "no_dryrun_preview")
    return _mk(subject, "dryrun_available")


_GOOD_CODES = frozenset({
    "HDG.SINGLE_SOURCE_DEFER", "HDG.DEFAULT_INERT", "HDG.STRICT_INT_PARSE",
    "HDG.ONESHOT_WARN", "HDG.TRUSTED_ROOT_ENFORCED",
    "HDG.FAIL_VISIBLE_NONBLOCKING", "HDG.DRYRUN_AVAILABLE",
})


def audit(subject: str, *, advisory_count: int = 1, defers_to_gate: bool = True,
          mode: str = "advisory", enforce_explicit: bool = True,
          threshold_raw: str = "90", strict_int: bool = True,
          invalid_config_seen: bool = True, warned_once: bool = True,
          runner_in_root: bool = True, path_validated: bool = True,
          stderr_visible: bool = True, main_flow_blocked: bool = False,
          dispatch_planned: bool = True, dry_run_previewable: bool = True) -> dict:
    checks = {
        "V1_single_source": check_single_source_defer(subject, advisory_count, defers_to_gate),
        "V2_default_inert": check_default_inert(subject, mode, enforce_explicit),
        "V3_strict_int_parse": check_strict_int_parse(subject, threshold_raw, strict_int),
        "V4_oneshot_warn": check_oneshot_warn(subject, invalid_config_seen, warned_once),
        "V5_trusted_root": check_trusted_root(subject, runner_in_root, path_validated),
        "V6_fail_visible": check_fail_visible_nonblocking(subject, stderr_visible, main_flow_blocked),
        "V7_dryrun_preview": check_dryrun_preview(subject, dispatch_planned, dry_run_previewable),
    }
    invalid = any(v.hdg_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.hdg_code not in _GOOD_CODES and v.hdg_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "HDG_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_multi_source_detected": check_single_source_defer("sc1", 3, False).hdg_code == "HDG.MULTI_SOURCE_CONTRADICTION",
        "V2_self_activated_detected": check_default_inert("sc2", "enforce", False).hdg_code == "HDG.SELF_ACTIVATED_ENFORCE",
        "V3_silent_parse_detected": check_strict_int_parse("sc3", "90abc", False).hdg_code == "HDG.SILENT_PARSE_DRIFT",
        "V4_config_silent_detected": check_oneshot_warn("sc4", True, False).hdg_code == "HDG.CONFIG_SILENT",
        "V5_path_unbounded_detected": check_trusted_root("sc5", False, False).hdg_code == "HDG.PATH_UNBOUNDED",
        "V6_fail_silent_detected": check_fail_visible_nonblocking("sc6", False, False).hdg_code == "HDG.FAIL_SILENT",
        "V6_fail_blocking_detected": check_fail_visible_nonblocking("sc6b", True, True).hdg_code == "HDG.FAIL_BLOCKING",
        "V7_no_dryrun_detected": check_dryrun_preview("sc7", True, False).hdg_code == "HDG.NO_DRYRUN_PREVIEW",
        "V1_clean": check_single_source_defer("sc1c", 3, True).hdg_code == "HDG.SINGLE_SOURCE_DEFER",
        "V2_clean": check_default_inert("sc2c", "advisory", False).hdg_code == "HDG.DEFAULT_INERT",
        "V3_clean": check_strict_int_parse("sc3c", "90abc", True).hdg_code == "HDG.STRICT_INT_PARSE",
        "bad_mode_rejected": check_default_inert("sc8", "maybe", True).hdg_code == "HDG.INVALID_INPUT",
        "partial_mode_rejected": check_default_inert("sc9", "partial", True).hdg_code == "HDG.INVALID_INPUT",
        "int_as_bool_rejected": check_single_source_defer("sc10", 1, 1).hdg_code == "HDG.INVALID_INPUT",
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "HDG_PROBE_SCORED" if ok else "HDG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
