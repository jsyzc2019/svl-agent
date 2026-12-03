"""声明严谨性只读体检探针（不进判定、不注册 _LAZY、不读 key、不发网络、不写外部）。

来源：arXiv:2611.08438《Understanding AI from the Inside: The State of Mechanistic
Interpretability for AI Safety》(Barez 等 27 作者, 2026-11, v2) §7.5 统一评估框架 +
§12.6.2 自动化可解释性五层护栏。只固化"能代码化且不越界"的声明层纪律：

- §12.6.2 Layer5「区分 automated hypotheses(弱证据,需验证) 与 validated findings
  (过 human/causal 检查)」→ check_evidence_status_separation：把假设标成已验证=GAP。
- §12.6.2 Layer4「automated pipelines must output calibrated confidence；
  overconfidence(false positive) 比 underconfidence(false negative) 更危险」→
  check_confidence_calibration：强断言无置信区间=GAP(过自信)。
- §12.6.2 Layer4「report estimated error rates alongside all automated findings」→
  check_error_rate_reported：自动化发现不报错误率=GAP。
- §12.6.2 Layer5「Decisions should not be made by extrapolating beyond validated
  scope」→ check_scope_extrapolation：声明范围超出已验证范围=GAP。
- §7.5.1「faithfulness–understandability gap: rewards explanations that are
  persuasive rather than faithful」→ check_persuasive_not_faithful：解释只求好懂、
  无因果校验=标记 PERSUASIVE_NOT_FAITHFUL。

本仓映射（RD-1 对照，见 MECHANISTIC_INTERPRETABILITY_DEEP_READ_20261202.md）：
这些纪律在本仓已有零散承载——benchleaking_honesty.scope_overclaimed、
proof_boundary_honesty.formal_overclaim、evidence_strength_audit.check_scoreboard_separation、
§4S271 GT 错位、§4S278 口径替换。本模块不重复数据层探针
(evidence_consistency_probe/llm_capability_probe/invariant_probe)，
只在"一条证据声明"这个抽象层给统一入口，供 §4S290 阅读规则验收使用。

纪律：
- 纯确定性：不 import 神经网络、不发网络、不读 key、不写外部文件。
- 只体检并如实报 GAP，不改被检对象、不下判定结论、不解锁 GATED。
  GAP 是测量事实不是 gate verdict；consumed=False/is_gate_verdict=False。
- flag 用 SCORED 语义不自封 GREEN；边界四值固定；字面串 gcp_.INVALID_INPUT。
- 可证伪：selfcheck 校验"探针能否检出注入的反例"，不是"声明是否干净"。
- 入参必须是真 bool / 受控枚举，字符串 "yes"/"no" 等字面串不算真值
  （承 DeepInfer special-token 防护 / §4S289 控制信号不可伪造）。
"""
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_A = {
    "invalid": "gcp_.INVALID_INPUT",
    "clean": "CLAIM_RIGOR_CLEAN",
    "gap": "CLAIM_RIGOR_GAP_DETECTED",
    "flag": "CLAIM_RIGOR_FLAG",
    "selfcheck_ok": "CLAIM_RIGOR_PROBE_SCORED",
    "selfcheck_gap": "CLAIM_RIGOR_PROBE_GAP",
}

# 受控枚举——字面串 "yes"/"no"/"true" 不在集合内，天然拒绝伪装真值。
_STATUS = {"hypothesis", "validated"}          # 自动化假设 vs 已验证发现
_CERTAINTY = {"hedged", "qualified", "certain"}  # certain = 过自信候选
_SCOPE = ("in_distribution", "near_shift", "far_ood")  # 必须有序：越往后越外推
_CLARITY = {"low", "moderate", "high"}         # 解释可懂度
# 用有序 tuple 而非 set 定义 _SCOPE：set 枚举顺序随 PYTHONHASHSEED 漂移,
# 会导致 far_ood 被误排到 in_distribution 之前,scope 判定在部分 seed 下静默失效。
_SCOPE_RANK = {s: i for i, s in enumerate(_SCOPE)}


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
    one = "gcp_.INVALID_INPUT:入参不符(需真bool/受控枚举,字面串不算真值),不体检。"
    if why:
        one += " " + why
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": one, **_boundary_fields()}


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def check_evidence_status_separation(subject: str, status: str,
                                     independent_check: bool) -> dict:
    """§12.6.2 Layer5：区分自动化假设(弱证据)与已验证发现(过 human/causal 检查)。
    把 status=validated 但无独立校验 = VALIDATED_WITHOUT_CHECK (GAP)。
    hypothesis 是诚实标注的弱证据，不判 GAP。
    """
    if not isinstance(subject, str) or status not in _STATUS or not _is_bool(independent_check):
        return _invalid(subject)
    gap = (status == "validated" and not independent_check)
    code = _A["gap"] if gap else _A["clean"]
    detail = "VALIDATED_WITHOUT_CHECK" if gap else "STATUS_SEPARATED"
    return {
        "subject": subject, "code": code, "ok": True,
        "gcp_dimension": "evidence_status", "gcp_status": status,
        "gcp_independent_check": independent_check,
        "gcp_detail": detail,
        "gcp_gap": gap,
        "one_page": "证据状态=%s: %s(独立校验=%s)%s"
                    % (status, detail, independent_check,
                       "——把假设冒充已验证发现" if gap else ""),
        **_boundary_fields(),
    }


def check_confidence_calibration(subject: str, certainty: str,
                                 has_confidence_interval: bool) -> dict:
    """§12.6.2 Layer4：校准置信度——过自信(false positive)比欠自信更危险。
    certain(强断言)却无置信区间 = OVERCONFIDENCE_UNCALIBRATED (GAP)。
    hedged/qualified 不判 GAP（欠自信是允许的保守侧）。
    """
    if not isinstance(subject, str) or certainty not in _CERTAINTY or not _is_bool(has_confidence_interval):
        return _invalid(subject)
    gap = (certainty == "certain" and not has_confidence_interval)
    code = _A["gap"] if gap else _A["clean"]
    detail = "OVERCONFIDENCE_UNCALIBRATED" if gap else "CONFIDENCE_CALIBRATED"
    return {
        "subject": subject, "code": code, "ok": True,
        "gcp_dimension": "confidence", "gcp_certainty": certainty,
        "gcp_has_ci": has_confidence_interval,
        "gcp_detail": detail, "gcp_gap": gap,
        "one_page": "置信度=%s: %s(置信区间=%s)%s"
                    % (certainty, detail, has_confidence_interval,
                       "——强断言无区间,过自信危险" if gap else ""),
        **_boundary_fields(),
    }


def check_error_rate_reported(subject: str, is_automated: bool,
                              error_rate_reported: bool) -> dict:
    """§12.6.2 Layer4：所有自动化发现须随附错误率估计。
    自动化结论不报错误率 = ERROR_RATE_UNREPORTED (GAP)。
    """
    if not isinstance(subject, str) or not _is_bool(is_automated) or not _is_bool(error_rate_reported):
        return _invalid(subject)
    gap = (is_automated and not error_rate_reported)
    code = _A["gap"] if gap else _A["clean"]
    detail = "ERROR_RATE_UNREPORTED" if gap else "ERROR_RATE_REPORTED"
    return {
        "subject": subject, "code": code, "ok": True,
        "gcp_dimension": "error_rate", "gcp_is_automated": is_automated,
        "gcp_error_rate_reported": error_rate_reported,
        "gcp_detail": detail, "gcp_gap": gap,
        "one_page": "自动化=%s: %s(错误率=%s)%s"
                    % (is_automated, detail, error_rate_reported,
                       "——自动化发现不报错误率" if gap else ""),
        **_boundary_fields(),
    }


def check_scope_extrapolation(subject: str, claim_scope: str,
                              validated_scope: str) -> dict:
    """§12.6.2 Layer5：不超出已验证范围外推。
    claim_scope 比 validated_scope 更外推 = SCOPE_EXTRAPOLATED (GAP)。
    """
    if (not isinstance(subject, str) or claim_scope not in _SCOPE
            or validated_scope not in _SCOPE):
        return _invalid(subject)
    gap = _SCOPE_RANK[claim_scope] > _SCOPE_RANK[validated_scope]
    code = _A["gap"] if gap else _A["clean"]
    detail = "SCOPE_EXTRAPOLATED" if gap else "SCOPE_BOUNDED"
    return {
        "subject": subject, "code": code, "ok": True,
        "gcp_dimension": "scope", "gcp_claim_scope": claim_scope,
        "gcp_validated_scope": validated_scope,
        "gcp_detail": detail, "gcp_gap": gap,
        "one_page": "声明范围=%s/已验证=%s: %s%s"
                    % (claim_scope, validated_scope, detail,
                       "——超出验证范围外推" if gap else ""),
        **_boundary_fields(),
    }


def check_persuasive_not_faithful(subject: str, explanation_clarity: str,
                                  causal_check: bool) -> dict:
    """§7.5.1 faithfulness–understandability gap：只求好懂、无因果校验的解释
    奖励 persuasive 而非 faithful。高可懂度却无因果校验 = 标记(FLAG,非判定)。
    标记而非 GAP：可懂但无因果校验是弱证据信号，不直接等同假。
    """
    if (not isinstance(subject, str) or explanation_clarity not in _CLARITY
            or not _is_bool(causal_check)):
        return _invalid(subject)
    flagged = (explanation_clarity == "high" and not causal_check)
    code = _A["flag"] if flagged else _A["clean"]
    detail = "PERSUASIVE_NOT_FAITHFUL" if flagged else "FAITHFULNESS_ANCHORED"
    return {
        "subject": subject, "code": code, "ok": True,
        "gcp_dimension": "faithfulness", "gcp_clarity": explanation_clarity,
        "gcp_causal_check": causal_check,
        "gcp_detail": detail, "gcp_flagged": flagged,
        "one_page": "解释可懂度=%s: %s(因果校验=%s)%s"
                    % (explanation_clarity, detail, causal_check,
                       "——说服力不等于忠实性" if flagged else ""),
        **_boundary_fields(),
    }


def audit(claim: dict) -> dict:
    """对一条证据声明做五维严谨性体检。claim 为结构化 dict：
      subject, status, independent_check, certainty, has_ci, is_automated,
      error_rate_reported, claim_scope, validated_scope, clarity, causal_check
    任一字段非法 -> INVALID_INPUT；否则逐维体检并汇总 GAP/FLAG。
    不进判定、不下结论、不改被检声明。
    """
    if not isinstance(claim, dict):
        return _invalid("<claim>")
    s = claim.get("subject")
    checks = [
        check_evidence_status_separation(s, claim.get("status"), claim.get("independent_check")),
        check_confidence_calibration(s, claim.get("certainty"), claim.get("has_ci")),
        check_error_rate_reported(s, claim.get("is_automated"), claim.get("error_rate_reported")),
        check_scope_extrapolation(s, claim.get("claim_scope"), claim.get("validated_scope")),
        check_persuasive_not_faithful(s, claim.get("clarity"), claim.get("causal_check")),
    ]
    invalid = [c for c in checks if c["code"] == _A["invalid"]]
    if invalid:
        return _invalid(s if isinstance(s, str) else "<claim>",
                        "字段非法:%d项" % len(invalid))
    gaps = [c["gcp_detail"] for c in checks if c.get("gcp_gap")]
    flags = [c["gcp_detail"] for c in checks if c.get("gcp_flagged")]
    overall = _A["gap"] if gaps else (_A["flag"] if flags else _A["clean"])
    return {
        "subject": s, "code": overall, "ok": True,
        "gcp_dimensions": checks,
        "gcp_gaps": gaps, "gcp_flags": flags,
        "one_page": "声明严谨性=%s(GAP %d 项:%s / FLAG %d 项:%s)"
                    % (overall, len(gaps), ",".join(gaps) or "无",
                       len(flags), ",".join(flags) or "无"),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """可证伪自检：验证探针能否检出五类注入反例 + 字面串伪装 + 干净声明放行。
    不是验证"声明是否干净"——那是 audit 的事。flag=SCORED 不自封 GREEN。
    """
    base = dict(subject="sc", status="hypothesis", independent_check=False,
                certainty="qualified", has_ci=True, is_automated=True,
                error_rate_reported=True, claim_scope="in_distribution",
                validated_scope="in_distribution", clarity="moderate", causal_check=True)
    clean = audit(base)
    cases = {
        "clean_pass": clean["code"] == _A["clean"],
        "validated_without_check": audit(dict(base, status="validated", independent_check=False))["gcp_gaps"] == ["VALIDATED_WITHOUT_CHECK"],
        "overconfidence": audit(dict(base, certainty="certain", has_ci=False))["gcp_gaps"] == ["OVERCONFIDENCE_UNCALIBRATED"],
        "error_rate_unreported": audit(dict(base, error_rate_reported=False))["gcp_gaps"] == ["ERROR_RATE_UNREPORTED"],
        "scope_extrapolated": audit(dict(base, claim_scope="far_ood", validated_scope="in_distribution"))["gcp_gaps"] == ["SCOPE_EXTRAPOLATED"],
        "persuasive_flag": audit(dict(base, clarity="high", causal_check=False))["gcp_flags"] == ["PERSUASIVE_NOT_FAITHFUL"],
        "literal_string_rejected": audit(dict(base, independent_check="yes"))["code"] == _A["invalid"],
        "validated_with_check_clean": audit(dict(base, status="validated", independent_check=True))["code"] == _A["clean"],
        "hedged_no_ci_clean": audit(dict(base, certainty="hedged", has_ci=False))["code"] == _A["clean"],
        "boundary_fixed": all(clean[k] == v for k, v in _boundary_fields().items()),
        "no_false_gap_hypothesis": audit(dict(base, is_automated=False, error_rate_reported=False))["code"] == _A["clean"],
        "scope_equal_clean": audit(dict(base, claim_scope="near_shift", validated_scope="near_shift"))["code"] == _A["clean"],
    }
    passed = sum(1 for v in cases.values() if v)
    total = len(cases)
    ok = passed == total
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "passed": passed, "total": total,
        "cases": cases,
        "one_page": "声明严谨性探针自检 %d/%d%s" % (passed, total, "全过" if ok else "有失败"),
        **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
