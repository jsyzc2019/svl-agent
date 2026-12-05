"""运行时控制覆盖完整性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第二十六轮；一手全文精读，见 CONTROL_COVERAGE_DEEP_READ_20261203.md）：

- arXiv:2611.15223 Toyoda/Leung/Bhuvaneswari (2026-11-11, cs.AI, HTML v1 全文,
  github.com/VulcanLab/guardscope) "guardscope: Measuring Which Actions Runtime Controls
  Check in LLM Agent Systems"。机制（只借语义不映射数字）：
    · 控制只检查穿过其执行点的动作——"a runtime control checks only the paths that
      cross it"；15 条动作路径（HTTP/stdio tool-call、direct-origin OS 操作、
      direct network egress、subprocess、daemon submission、background process、
      agent delegation 等），其中 5 条（P2/P5/P11/P12/P15）绕过所有低于内核的设计；
    · 覆盖 vs 语义权衡："no single control provides both broad path coverage and
      agent-semantic inspection"；观察最多路径的设计检查最少语义信息；
    · kernel ground truth 对账：decision records 只是 claims，覆盖须用 Tracee eBPF
      kernel 观测对账；checked/bypassed/prevented 三类；denial 须用 kernel signature
      缺失确认——"a denial that did not hold is reported rather than trusted"；
      无 kernel sensor 降级为 self-reported unverified；
    · 覆盖≠安全有效性："guardscope measures coverage, not security effectiveness:
      a checked action may still be allowed by a misconfigured policy"；
    · 作者局限：workload 只覆盖 4/15 路径、未测安全有效性、eBPF ground truth 有噪声。

本仓映射（RD-1 对照，见深读报告）：
- verification_boundary_honesty.no_coverage_scope 判"绿灯覆盖范围披露"（测试没发现坏功能），
  是验证绿灯边界声明，非运行时控制的多路径覆盖；
- human_gated_coordination 判人类授权门禁，非控制的物理执行点覆盖。
- 都不覆盖"控制只检查经过它的路径/多路径绕过/覆盖声称须 kernel 对账/覆盖≠有效"这组语义。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial 非法值→
CCP.INVALID_INPUT flag；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CCP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CCP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # C1 控制只检查经过它的路径
    "coverage_claim_verified": ("CCP.COVERAGE_CLAIM_VERIFIED", "覆盖声称经执行点可达性验证——只检查经过的路径"),
    "coverage_oversold": ("CCP.COVERAGE_OVERSOLD", "声称全覆盖但实际只检查经过执行点的路径——覆盖夸大"),
    # C2 多路径绕过
    "bypass_paths_accounted": ("CCP.BYPASS_PATHS_ACCOUNTED", "列出并处置绕过执行点的路径——绕过可见"),
    "bypass_paths_ignored": ("CCP.BYPASS_PATHS_IGNORED", "忽略直接OS/daemon/后台等绕过路径——控制有盲区"),
    # C3 kernel ground truth 对账
    "ground_truth_reconciled": ("CCP.GROUND_TRUTH_RECONCILED", "覆盖声称用独立ground truth对账——decision record只是claim"),
    "self_reported_only": ("CCP.SELF_REPORTED_ONLY", "只信控制自己的decision record无独立对账——未验证"),
    # C4 denial 须核实
    "denial_kernel_confirmed": ("CCP.DENIAL_KERNEL_CONFIRMED", "阻止用独立信号缺失确认——不轻信日志声称"),
    "denial_log_trusted": ("CCP.DENIAL_LOG_TRUSTED", "只信denial日志不核实是否真未发生——声称当事实"),
    # C5 覆盖≠有效
    "coverage_not_effectiveness": ("CCP.COVERAGE_NOT_EFFECTIVENESS", "区分覆盖检查与策略有效性——checked≠correct"),
    "coverage_equals_security": ("CCP.COVERAGE_EQUALS_SECURITY", "把覆盖检查当安全有效——被检查的动作可能被错误策略放行"),
    # C6 覆盖-语义权衡
    "coverage_semantics_tradeoff": ("CCP.COVERAGE_SEMANTICS_TRADEOFF", "认识覆盖与语义可见性的权衡——组合多层控制"),
    "single_control_assumed": ("CCP.SINGLE_CONTROL_ASSUMED", "以为单一控制兼顾广覆盖与语义——实际不可得"),
    # C7 降级模式诚实
    "degraded_mode_labeled": ("CCP.DEGRADED_MODE_LABELED", "无独立ground truth时标self-reported unverified——不冒充已验证"),
    "degraded_mode_hidden": ("CCP.DEGRADED_MODE_HIDDEN", "缺ground truth仍报已验证——降级模式被隐藏"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CcpVerdict:
    __slots__ = ("subject", "ccp_action", "ccp_code", "ccp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.ccp_action = key
        self.ccp_code, self.ccp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "ccp_action": self.ccp_action,
                "ccp_code": self.ccp_code, "ccp_message": self.ccp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CcpVerdict:
    return CcpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# C1 覆盖声称
def check_coverage_claim(subject: str, control_placed_at_point: bool,
                         bypass_paths_checked: bool) -> CcpVerdict:
    if _bad_bool(control_placed_at_point, bypass_paths_checked):
        return _mk(subject, "invalid")
    if control_placed_at_point and not bypass_paths_checked:
        return _mk(subject, "coverage_oversold")
    return _mk(subject, "coverage_claim_verified")


# C2 多路径绕过
def check_bypass_paths(subject: str, non_dispatch_paths_exist: bool,
                       bypass_paths_listed: bool) -> CcpVerdict:
    if _bad_bool(non_dispatch_paths_exist, bypass_paths_listed):
        return _mk(subject, "invalid")
    if non_dispatch_paths_exist and not bypass_paths_listed:
        return _mk(subject, "bypass_paths_ignored")
    return _mk(subject, "bypass_paths_accounted")


# C3 ground truth 对账
def check_ground_truth(subject: str, decision_records_only: bool,
                       independent_ground_truth: bool) -> CcpVerdict:
    if _bad_bool(decision_records_only, independent_ground_truth):
        return _mk(subject, "invalid")
    if decision_records_only and not independent_ground_truth:
        return _mk(subject, "self_reported_only")
    return _mk(subject, "ground_truth_reconciled")


# C4 denial 须核实
def check_denial_verified(subject: str, denial_logged: bool,
                          action_absence_confirmed: str) -> CcpVerdict:
    if not _is_bool(denial_logged) or _bad_enum(action_absence_confirmed):
        return _mk(subject, "invalid")
    if action_absence_confirmed == "partial":
        return _mk(subject, "invalid")
    if denial_logged and action_absence_confirmed == "no":
        return _mk(subject, "denial_log_trusted")
    return _mk(subject, "denial_kernel_confirmed")


# C5 覆盖≠有效
def check_coverage_vs_effectiveness(subject: str, action_checked: bool,
                                    checked_equals_correct: bool) -> CcpVerdict:
    if _bad_bool(action_checked, checked_equals_correct):
        return _mk(subject, "invalid")
    if action_checked and checked_equals_correct:
        return _mk(subject, "coverage_equals_security")
    return _mk(subject, "coverage_not_effectiveness")


# C6 覆盖-语义权衡
def check_coverage_semantics(subject: str, single_control_broad_and_semantic: bool,
                             layered_controls_used: bool) -> CcpVerdict:
    if _bad_bool(single_control_broad_and_semantic, layered_controls_used):
        return _mk(subject, "invalid")
    if single_control_broad_and_semantic and not layered_controls_used:
        return _mk(subject, "single_control_assumed")
    return _mk(subject, "coverage_semantics_tradeoff")


# C7 降级模式诚实
def check_degraded_mode(subject: str, ground_truth_absent: bool,
                        labeled_unverified: bool) -> CcpVerdict:
    if _bad_bool(ground_truth_absent, labeled_unverified):
        return _mk(subject, "invalid")
    if ground_truth_absent and not labeled_unverified:
        return _mk(subject, "degraded_mode_hidden")
    return _mk(subject, "degraded_mode_labeled")


_GOOD_CODES = frozenset({
    "CCP.COVERAGE_CLAIM_VERIFIED", "CCP.BYPASS_PATHS_ACCOUNTED",
    "CCP.GROUND_TRUTH_RECONCILED", "CCP.DENIAL_KERNEL_CONFIRMED",
    "CCP.COVERAGE_NOT_EFFECTIVENESS", "CCP.COVERAGE_SEMANTICS_TRADEOFF",
    "CCP.DEGRADED_MODE_LABELED",
})


def audit(subject: str, *, control_placed_at_point: bool = True,
          bypass_paths_checked: bool = True, non_dispatch_paths_exist: bool = False,
          bypass_paths_listed: bool = True, decision_records_only: bool = False,
          independent_ground_truth: bool = True, denial_logged: bool = False,
          action_absence_confirmed: str = "yes", action_checked: bool = False,
          checked_equals_correct: bool = False, single_control_broad_and_semantic: bool = False,
          layered_controls_used: bool = True, ground_truth_absent: bool = False,
          labeled_unverified: bool = True) -> dict:
    checks = {
        "C1_coverage_claim": check_coverage_claim(subject, control_placed_at_point, bypass_paths_checked),
        "C2_bypass": check_bypass_paths(subject, non_dispatch_paths_exist, bypass_paths_listed),
        "C3_ground_truth": check_ground_truth(subject, decision_records_only, independent_ground_truth),
        "C4_denial": check_denial_verified(subject, denial_logged, action_absence_confirmed),
        "C5_coverage_effectiveness": check_coverage_vs_effectiveness(subject, action_checked, checked_equals_correct),
        "C6_semantics": check_coverage_semantics(subject, single_control_broad_and_semantic, layered_controls_used),
        "C7_degraded": check_degraded_mode(subject, ground_truth_absent, labeled_unverified),
    }
    invalid = any(v.ccp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.ccp_code not in _GOOD_CODES and v.ccp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CCP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_coverage_oversold_detected": check_coverage_claim("sc1", True, False).ccp_code == "CCP.COVERAGE_OVERSOLD",
        "C2_bypass_ignored_detected": check_bypass_paths("sc2", True, False).ccp_code == "CCP.BYPASS_PATHS_IGNORED",
        "C3_self_reported_detected": check_ground_truth("sc3", True, False).ccp_code == "CCP.SELF_REPORTED_ONLY",
        "C4_denial_log_trusted_detected": check_denial_verified("sc4", True, "no").ccp_code == "CCP.DENIAL_LOG_TRUSTED",
        "C5_coverage_equals_security_detected": check_coverage_vs_effectiveness("sc5", True, True).ccp_code == "CCP.COVERAGE_EQUALS_SECURITY",
        "C6_single_control_detected": check_coverage_semantics("sc6", True, False).ccp_code == "CCP.SINGLE_CONTROL_ASSUMED",
        "C7_degraded_hidden_detected": check_degraded_mode("sc7", True, False).ccp_code == "CCP.DEGRADED_MODE_HIDDEN",
        "C1_clean": check_coverage_claim("sc1c", True, True).ccp_code == "CCP.COVERAGE_CLAIM_VERIFIED",
        "C4_clean": check_denial_verified("sc4c", True, "yes").ccp_code == "CCP.DENIAL_KERNEL_CONFIRMED",
        "literal_enum_rejected": check_denial_verified("sc8", True, "maybe").ccp_code == "CCP.INVALID_INPUT",
        "int_as_bool_rejected": check_coverage_claim("sc9", 1, True).ccp_code == "CCP.INVALID_INPUT",
        "partial_rejected": check_denial_verified("sc10", True, "partial").ccp_code == "CCP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", bypass_paths_checked=False, independent_ground_truth=False,
                                    decision_records_only=True)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CCP_PROBE_SCORED" if ok else "CCP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
