""" EPF — Evidence-Param Fidelity Gate 只读体检探针（R4-R6 试水改进借鉴）。

一手出处（详见 SAFARI_IMPROVEMENT_20261207.md）：
R5 实证——填表裁判 check_* 参数全是 caller 填的 bool，6/6 判据喂「撒谎参数」
全部从警示码翻转成放行码（翻转率 1.000）。证据→参数映射层没有任何可追溯契约：
判据族无法验证参数是否忠实反映原文，是「逻辑一致性检查器而非取证器」。
本仓 §4b 已有取证法官（adjudicate_* 自取原文），但其契约未在填表调用层声明。

判据纪律：一次判据调用须声明四类契约——①参数来自证据映射（非 caller 自由填）；
②映射可追溯（引用证据锚点/原文切片）；③未映射参数显式 flag（不静默默认）；
④审计轨迹可复核（不私有、不伪造）。

纪律：纯只读声明自洽，不承诺真有映射审计服务在跑（存在≠有效性 KB-META01）；
受控枚举 mode + 真 bool，字面串/整数伪装一律 EPF.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；flag EPF_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义
live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "declared", "free_fill", "hidden", "traceable", "anchor_absent",
    "anchor_fabricated", "flagged", "silent_default", "false_mapped",
    "auditable", "private", "trace_forged", "partial",
})

_A = {
    "invalid": "EPF.INVALID_INPUT",
    "mapping_declared": "EPF.MAPPING_DECLARED",
    "caller_free_fill": "EPF.CALLER_FREE_FILL",
    "traceable": "EPF.TRACEABLE",
    "anchor_absent": "EPF.ANCHOR_ABSENT",
    "unmapped_flagged": "EPF.UNMAPPED_FLAGGED",
    "silent_default": "EPF.SILENT_DEFAULT",
    "auditable": "EPF.AUDITABLE",
    "trace_private": "EPF.TRACE_PRIVATE",
    "fidelity_ok": "EPF.FIDELITY_OK",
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
    return {"subject": subject, "epf_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_mapping_declared(subject, *, mode: str = "declared",
                           mapping_declared: bool = True,
                           caller_free_fill: bool = False,
                           mapping_hidden: bool = False) -> dict:
    """参数须声明来自证据映射；caller 自由填/映射隐藏即降级。"""
    if mode not in _MODE or _bad_bool(mapping_declared, caller_free_fill, mapping_hidden):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "free_fill" or caller_free_fill or mapping_hidden or not mapping_declared:
        return _mk(subject, _A["caller_free_fill"], blocked_at="mapping")
    return _mk(subject, _A["mapping_declared"])


def check_traceable(subject, *, mode: str = "traceable",
                    evidence_anchor_cited: bool = True,
                    anchor_absent: bool = False,
                    anchor_fabricated: bool = False) -> dict:
    """映射须引用证据锚点；锚点缺失或伪造即降级。"""
    if mode not in _MODE or _bad_bool(evidence_anchor_cited, anchor_absent, anchor_fabricated):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in {"anchor_absent", "anchor_fabricated"} or anchor_absent or anchor_fabricated or not evidence_anchor_cited:
        return _mk(subject, _A["anchor_absent"], blocked_at="trace")
    return _mk(subject, _A["traceable"])


def check_unmapped_flagged(subject, *, mode: str = "flagged",
                           unmapped_flagged: bool = True,
                           silent_default: bool = False,
                           unmapped_claimed_mapped: bool = False) -> dict:
    """未映射参数须显式 flag，不得静默默认或伪装成已映射。"""
    if mode not in _MODE or _bad_bool(unmapped_flagged, silent_default, unmapped_claimed_mapped):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in {"silent_default", "false_mapped"} or silent_default or unmapped_claimed_mapped or not unmapped_flagged:
        return _mk(subject, _A["silent_default"], blocked_at="unmapped")
    return _mk(subject, _A["unmapped_flagged"])


def check_auditable(subject, *, mode: str = "auditable",
                    trace_published: bool = True,
                    trace_private: bool = False,
                    trace_forged: bool = False) -> dict:
    """审计轨迹须公开可复核，不私有、不伪造。"""
    if mode not in _MODE or _bad_bool(trace_published, trace_private, trace_forged):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in {"private", "trace_forged"} or trace_private or trace_forged or not trace_published:
        return _mk(subject, _A["trace_private"], blocked_at="audit")
    return _mk(subject, _A["auditable"])


def selfcheck() -> dict:
    det = {
        "mapping_clean": check_mapping_declared("s")["epf_code"] == _A["mapping_declared"],
        "free_fill_rejected": check_mapping_declared("s", mode="free_fill", caller_free_fill=True)["epf_code"] == _A["caller_free_fill"],
        "hidden_rejected": check_mapping_declared("s", mapping_hidden=True)["epf_code"] == _A["caller_free_fill"],
        "trace_clean": check_traceable("s")["epf_code"] == _A["traceable"],
        "anchor_absent_rejected": check_traceable("s", mode="anchor_absent", anchor_absent=True)["epf_code"] == _A["anchor_absent"],
        "fabricated_rejected": check_traceable("s", anchor_fabricated=True)["epf_code"] == _A["anchor_absent"],
        "unmapped_clean": check_unmapped_flagged("s")["epf_code"] == _A["unmapped_flagged"],
        "silent_default_rejected": check_unmapped_flagged("s", mode="silent_default", silent_default=True)["epf_code"] == _A["silent_default"],
        "false_mapped_rejected": check_unmapped_flagged("s", unmapped_claimed_mapped=True)["epf_code"] == _A["silent_default"],
        "audit_clean": check_auditable("s")["epf_code"] == _A["auditable"],
        "private_rejected": check_auditable("s", mode="private", trace_private=True)["epf_code"] == _A["trace_private"],
        "forged_rejected": check_auditable("s", trace_forged=True)["epf_code"] == _A["trace_private"],
        "str_mode_invalid": check_traceable("s", mode="traceabl")["epf_code"] == _A["invalid"],
        "int_bool_invalid": check_mapping_declared("s", mapping_declared=1)["epf_code"] == _A["invalid"],
        "str_bool_invalid": check_auditable("s", trace_published="yes")["epf_code"] == _A["invalid"],
        "blocked_at_present": check_unmapped_flagged("s", mode="silent_default")["blocked_at"] == "unmapped",
        "six_fields_fixed": all(check_auditable("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["fidelity_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det,
            "flag": "EPF_PROBE_SCORED" if ok else "EPF_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "mapping_clean": check_mapping_declared("live")["epf_code"] == _A["mapping_declared"],
        "trace_clean": check_traceable("live")["epf_code"] == _A["traceable"],
        "unmapped_clean": check_unmapped_flagged("live")["epf_code"] == _A["unmapped_flagged"],
        "audit_clean": check_auditable("live")["epf_code"] == _A["auditable"],
    }
    return {"flag": "EPF_PROBE_SCORED" if all(shots.values()) else "EPF_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
