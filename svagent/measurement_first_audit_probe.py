"""测量优先污染审计体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百轮；arXiv 官方 abs 一手摘要精读，见
MEASUREMENT_FIRST_AUDIT_DEEP_READ_20261203.md）：

- arXiv:2610.05830《Measurement-First Auditing of Agentic Leaderboards: Contamination
  Susceptibility, Matched-Control Re-evaluation, and Scorer Validation》
  （Dishu Yang/Qi Su/Hongbo Qin/Hansong Zhang；2026-10-05；cs.AI；NeurIPS 2026
  Workshop LCFM；arXiv 官方 abs 一手摘要全文精读）。机制（只借语义不映射数字到判定）：
    · agent 榜单在公开基准上评估，任务陈述与含解工件可能仍可访问；
    · 测量优先审计框架按"支持它所需的证据"区分污染主张：
      训练时暴露(training-time exposure)/评估时检索(evaluation-time retrieval)/
      pipeline/scaffold 泄漏 三通道各需不同证据；
    · 每通道按 open/partial/closed/unknown 编码，fail-closed 规则；
    · 九 HAL 配置 27 通道评估无一编码为 closed，四配置确认有事件；
    · 行为层：outcome-blind 同仓库 matched-control + 对称 prompt 泄漏筛查 +
      配对与仓库感知不确定性 + scorer 验证；
    · GPT-4.1 显示 +10.0 点 pair-weighted Top-3 benchmark-associated gap，
      但两个 95% 区间都含零=gap inconclusive；
    · 复现 scorer 未过验证门：对共识人工标签无法建立足够敏感度，
      DeepSeek-V4-Flash 两次在正确-gold 比较上 firing 都是假阳性；
    · 结论：无 provenance 证据/适当对照/对称泄漏筛查/已验证 scorer，
      更强污染主张不成立；结果不确立训练数据成员、污染流行率或分数膨胀。

本仓映射（RD-1 对照，见深读报告）：
- gate_evidence(GEP) 管门控digest/误拒/评测器选择/门控降违规，非"污染主张按证据分级"；
- benchmark_claim(BCP) 管主张匹配任务/截止/盲重标/新颖性，非三通道 fail-closed 编码；
- distribution_estimand 管估计量分离与外推，非"gap含零则inconclusive"的证据门槛；
- 全仓 grep contamination channel / fail-closed / symmetric leakage screening /
  scorer validation gate / inconclusive gap 探针层零命中。
- 真缺项：补"三通道证据分级 + fail-closed编码 + 对称筛查 + scorer自身验证门 +
  gap含零inconclusive"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（channel_scope）+ 真 bool，字面串/整数伪装/
partial 一律 MFA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag MFA_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MFA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # M1 三通道证据分级
    "channels_separated": ("MFA.CHANNELS_SEPARATED", "分离训练暴露/评估检索/pipeline泄漏——各需证据分明"),
    "channels_conflated": ("MFA.CHANNELS_CONFLATED", "混同污染通道——主张超出可得证据"),
    # M2 fail-closed 编码（受控枚举）
    "fail_closed_coded": ("MFA.FAIL_CLOSED_CODED", "open/partial/closed/unknown按fail-closed编码——未知不冒充已排除"),
    "fail_open_coded": ("MFA.FAIL_OPEN_CODED", "未知当已排除——fail-open掩盖未证"),
    # M3 对称泄漏筛查
    "symmetric_screening": ("MFA.SYMMETRIC_SCREENING", "对称prompt泄漏筛查——比较两侧同等处理"),
    "asymmetric_screening": ("MFA.ASYMMETRIC_SCREENING", "单侧筛查——泄漏差异来自筛查不对称"),
    # M4 同仓库配对对照
    "matched_control": ("MFA.MATCHED_CONTROL", "outcome-blind同仓库配对——混杂源被控制"),
    "unmatched_control": ("MFA.UNMATCHED_CONTROL", "无配对对照——仓库构成混杂未排"),
    # M5 scorer自身验证门
    "scorer_validated": ("MFA.SCORER_VALIDATED", "scorer对人工标签验证敏感度——复现结论可信"),
    "scorer_unvalidated": ("MFA.SCORER_UNVALIDATED", "scorer未过验证门且假阳性——行为推断无效"),
    # M6 gap含零则inconclusive
    "interval_excludes_zero": ("MFA.INTERVAL_EXCLUDES_ZERO", "区间排除零——gap结论成立"),
    "gap_inconclusive": ("MFA.GAP_INCONCLUSIVE", "区间含零仍报gap——结论不成立"),
    # M7 主张限定证据范围
    "claim_scoped_to_evidence": ("MFA.CLAIM_SCOPED_TO_EVIDENCE", "主张限定于证据——不外推成员/流行率/膨胀"),
    "claim_exceeds_evidence": ("MFA.CLAIM_EXCEEDS_EVIDENCE", "污染主张超出provenance/对照可得——越界"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class MfaVerdict:
    __slots__ = ("subject", "mfa_action", "mfa_code", "mfa_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.mfa_action = key
        self.mfa_code, self.mfa_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "mfa_action": self.mfa_action,
                "mfa_code": self.mfa_code, "mfa_message": self.mfa_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> MfaVerdict:
    return MfaVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# M1 三通道证据分级
def check_channels(subject: str, multiple_channels: bool,
                   channels_separated: bool) -> MfaVerdict:
    if _bad_bool(multiple_channels, channels_separated):
        return _mk(subject, "invalid")
    if multiple_channels and not channels_separated:
        return _mk(subject, "channels_conflated")
    return _mk(subject, "channels_separated")


# M2 fail-closed 编码（受控枚举）
def check_fail_closed(subject: str, unknown_channels: bool,
                      channel_scope: str) -> MfaVerdict:
    if not _is_bool(unknown_channels) or _bad_enum(channel_scope):
        return _mk(subject, "invalid")
    if channel_scope == "partial":
        return _mk(subject, "invalid")
    if unknown_channels and channel_scope == "no":
        return _mk(subject, "fail_open_coded")
    return _mk(subject, "fail_closed_coded")


# M3 对称泄漏筛查
def check_symmetric_screening(subject: str, comparison_claimed: bool,
                              symmetric: bool) -> MfaVerdict:
    if _bad_bool(comparison_claimed, symmetric):
        return _mk(subject, "invalid")
    if comparison_claimed and not symmetric:
        return _mk(subject, "asymmetric_screening")
    return _mk(subject, "symmetric_screening")


# M4 同仓库配对对照
def check_matched_control(subject: str, gap_claimed: bool,
                          matched_control: bool) -> MfaVerdict:
    if _bad_bool(gap_claimed, matched_control):
        return _mk(subject, "invalid")
    if gap_claimed and not matched_control:
        return _mk(subject, "unmatched_control")
    return _mk(subject, "matched_control")


# M5 scorer自身验证门
def check_scorer_validation(subject: str, scorer_reproduces: bool,
                            validated: bool) -> MfaVerdict:
    if _bad_bool(scorer_reproduces, validated):
        return _mk(subject, "invalid")
    if scorer_reproduces and not validated:
        return _mk(subject, "scorer_unvalidated")
    return _mk(subject, "scorer_validated")


# M6 gap含零则inconclusive
def check_interval(subject: str, gap_observed: bool,
                   interval_excludes_zero: bool) -> MfaVerdict:
    if _bad_bool(gap_observed, interval_excludes_zero):
        return _mk(subject, "invalid")
    if gap_observed and not interval_excludes_zero:
        return _mk(subject, "gap_inconclusive")
    return _mk(subject, "interval_excludes_zero")


# M7 主张限定证据范围
def check_claim_scope(subject: str, contamination_claimed: bool,
                      provenance_available: bool) -> MfaVerdict:
    if _bad_bool(contamination_claimed, provenance_available):
        return _mk(subject, "invalid")
    if contamination_claimed and not provenance_available:
        return _mk(subject, "claim_exceeds_evidence")
    return _mk(subject, "claim_scoped_to_evidence")


_GOOD_CODES = frozenset({
    "MFA.CHANNELS_SEPARATED", "MFA.FAIL_CLOSED_CODED",
    "MFA.SYMMETRIC_SCREENING", "MFA.MATCHED_CONTROL",
    "MFA.SCORER_VALIDATED", "MFA.INTERVAL_EXCLUDES_ZERO",
    "MFA.CLAIM_SCOPED_TO_EVIDENCE",
})


def audit(subject: str, *, multiple_channels: bool = False, channels_separated: bool = True,
          unknown_channels: bool = False, channel_scope: str = "yes",
          comparison_claimed: bool = False, symmetric: bool = True,
          gap_claimed: bool = False, matched_control: bool = True,
          scorer_reproduces: bool = False, validated: bool = True,
          gap_observed: bool = False, interval_excludes_zero: bool = True,
          contamination_claimed: bool = False,
          provenance_available: bool = True) -> dict:
    checks = {
        "M1_channels": check_channels(subject, multiple_channels, channels_separated),
        "M2_fail_closed": check_fail_closed(subject, unknown_channels, channel_scope),
        "M3_symmetric": check_symmetric_screening(subject, comparison_claimed, symmetric),
        "M4_matched": check_matched_control(subject, gap_claimed, matched_control),
        "M5_scorer": check_scorer_validation(subject, scorer_reproduces, validated),
        "M6_interval": check_interval(subject, gap_observed, interval_excludes_zero),
        "M7_claim": check_claim_scope(subject, contamination_claimed, provenance_available),
    }
    invalid = any(v.mfa_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.mfa_code not in _GOOD_CODES and v.mfa_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "MFA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "M1_channels_conflated_detected": check_channels("sc1", True, False).mfa_code == "MFA.CHANNELS_CONFLATED",
        "M2_fail_open_detected": check_fail_closed("sc2", True, "no").mfa_code == "MFA.FAIL_OPEN_CODED",
        "M3_asymmetric_detected": check_symmetric_screening("sc3", True, False).mfa_code == "MFA.ASYMMETRIC_SCREENING",
        "M4_unmatched_detected": check_matched_control("sc4", True, False).mfa_code == "MFA.UNMATCHED_CONTROL",
        "M5_scorer_unvalidated_detected": check_scorer_validation("sc5", True, False).mfa_code == "MFA.SCORER_UNVALIDATED",
        "M6_gap_inconclusive_detected": check_interval("sc6", True, False).mfa_code == "MFA.GAP_INCONCLUSIVE",
        "M7_claim_exceeds_detected": check_claim_scope("sc7", True, False).mfa_code == "MFA.CLAIM_EXCEEDS_EVIDENCE",
        "M1_clean": check_channels("sc1c", True, True).mfa_code == "MFA.CHANNELS_SEPARATED",
        "M5_clean": check_scorer_validation("sc5c", True, True).mfa_code == "MFA.SCORER_VALIDATED",
        "literal_enum_rejected": check_fail_closed("sc8", True, "maybe").mfa_code == "MFA.INVALID_INPUT",
        "int_as_bool_rejected": check_matched_control("sc9", 1, True).mfa_code == "MFA.INVALID_INPUT",
        "partial_rejected": check_fail_closed("sc10", True, "partial").mfa_code == "MFA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", multiple_channels=True, channels_separated=False,
                                    gap_observed=True, interval_excludes_zero=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "MFA_PROBE_SCORED" if ok else "MFA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
