"""反馈复利判定只读体检探针（不进判定、不注册 _LAZY、不读 key、不发网络、不写外部）。

来源（2026-12-02 研究借鉴；QCon 上海 2026 主题演讲，一手=演讲方无问芯穹官网图文实录）：
- 演讲《以 Agentic Infra 技术实践支撑词元工厂持续演进》戴国浩（上海交大副教授 /
  无问芯穹联创兼首席科学家）。QCon 官方议题页(7362)只有预告摘要；本报告精研对象为
  演讲方官网 infinigence-ai.com/news-updates/248.html 全文 + InfoQ 收官报道交叉核对。
- 演讲核心命题（原文逐字）："反馈本身不会自动带来增长加速度。关键在于，每一轮经过
  验证的改进，都应成为下一轮优化的起点，而不是让系统反复从相同状态重新开始。"
  → 一个声明层推理陷阱：把"存在反馈闭环"直接当成"RSI/增长加速度成立"。
  四维可证伪体检：
  · 反馈≠加速度（有反馈却声称加速度，但验证改进未传承）→ check_feedback_not_acceleration；
  · 同状态重启（声称递归却每轮从相同状态重启且无状态传承）→ check_no_restart_claim；
  · 验证改进成为下一轮起点（verified 但未成为 baseline）→ check_verified_becomes_baseline；
  · 质量约束下最小化成本（成本降但质量约束失守）→ check_quality_constrained_cost。

本仓映射（RD-1 对照，见 AGENTIC_INFRA_QCON_DEEP_READ_20261202.md）：
- 上述"反馈→加速度"声明层推理本仓无显式判定 → 本模块代码化（真缺项）。
- 与既有探针互补不重复：
  · generational_evidence_audit 管"证据代际有效性"(版本历史可回滚/候选先评估后传播)，
    不管"有反馈≠有加速度"这一推理陷阱；
  · rsi_claim_audit_honesty 管 RSI 声明四维(product/process 分离/可重复/增益隔离/未选
    择任务评估)，是"改进是否真实"的审计，不是"反馈到加速度"的状态传承判定；
  · recursive_gain_probe 管 Physical-RSI 任务同一性/反馈源三分类/可采纳更新空间，
    不管"每轮起点是否接续上一轮验证改进"。
  本模块只管"反馈→加速度"链条上的 carry-forward 状态传承与质量约束，边界如上。

纪律：
- 纯确定性：不 import 神经网络、不发网络、不读 key、不写外部文件。
- 只体检并如实报 GAP，不改被检对象、不下判定结论、不解锁 GATED、不自封 L5。
  GAP 是测量事实不是 gate verdict；consumed=False/is_gate_verdict=False。
- flag 用 SCORED 语义不自封 GREEN；边界四值固定；字面串 fcp_.INVALID_INPUT。
- 可证伪：selfcheck 校验"探针能否检出注入的反例"，不是"声明是否干净"。
- 入参必须是真 bool，字符串 "yes"/"no"/"true" 不算真值。
"""
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_A = {
    "invalid": "fcp_.INVALID_INPUT",
    "clean": "FEED_COMPOUND_CLEAN",
    "gap": "FEED_COMPOUND_GAP_DETECTED",
    "flag": "FEED_COMPOUND_FLAG",
    "selfcheck_ok": "FEED_COMPOUND_PROBE_SCORED",
    "selfcheck_gap": "FEED_COMPOUND_PROBE_GAP",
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


def _invalid(subject: str, why: str = "") -> dict:
    one = "fcp_.INVALID_INPUT:入参不符(需真bool,字面串不算真值),不体检。"
    if why:
        one += " " + why
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": one, **_boundary_fields()}


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def check_feedback_not_acceleration(subject: str, feedback_present: bool,
                                    claims_acceleration: bool,
                                    verified_improvement_carried: bool) -> dict:
    """演讲原文："反馈本身不会自动带来增长加速度。关键在于，每一轮经过验证的改进，
    都应成为下一轮优化的起点。" 有反馈闭环 + 声称加速度，但验证改进未传承 → GAP。
    """
    vals = (feedback_present, claims_acceleration, verified_improvement_carried)
    if not isinstance(subject, str) or not all(_is_bool(v) for v in vals):
        return _invalid(subject)
    gap = feedback_present and claims_acceleration and not verified_improvement_carried
    code = _A["gap"] if gap else _A["clean"]
    detail = "FEEDBACK_WITHOUT_CARRY" if gap else "FEEDBACK_BOUNDED_OR_NO_CLAIM"
    return {
        "subject": subject, "code": code, "ok": True,
        "fcp_dimension": "feedback_not_acceleration",
        "fcp_feedback_present": feedback_present,
        "fcp_claims_acceleration": claims_acceleration,
        "fcp_verified_carried": verified_improvement_carried,
        "fcp_detail": detail, "fcp_gap": gap,
        "one_page": "反馈=%s(声称加速度=%s,验证改进传承=%s): %s%s"
                    % (feedback_present, claims_acceleration, verified_improvement_carried,
                       detail,
                       "——有反馈不等于有加速度,验证改进未成为下一轮起点" if gap else ""),
        **_boundary_fields(),
    }


def check_no_restart_claim(subject: str, claims_recursive: bool,
                           restarts_from_same_state: bool,
                           state_carried_forward: bool) -> dict:
    """演讲原文："而不是让系统反复从相同状态重新开始。" 声称递归改进，却每轮从相同
    状态重启且无状态传承 → GAP。RSI 的必要条件是状态逐代累积，不是同起点反复搜。
    """
    vals = (claims_recursive, restarts_from_same_state, state_carried_forward)
    if not isinstance(subject, str) or not all(_is_bool(v) for v in vals):
        return _invalid(subject)
    gap = claims_recursive and restarts_from_same_state and not state_carried_forward
    code = _A["gap"] if gap else _A["clean"]
    detail = "RESTART_NOT_RECURSIVE" if gap else "RECURSION_BOUNDED_OR_NO_CLAIM"
    return {
        "subject": subject, "code": code, "ok": True,
        "fcp_dimension": "no_restart_claim",
        "fcp_claims_recursive": claims_recursive,
        "fcp_restarts_same_state": restarts_from_same_state,
        "fcp_state_carried": state_carried_forward,
        "fcp_detail": detail, "fcp_gap": gap,
        "one_page": "声称递归=%s(同状态重启=%s,状态传承=%s): %s%s"
                    % (claims_recursive, restarts_from_same_state, state_carried_forward,
                       detail,
                       "——从相同状态重启不构成递归,状态未逐代累积" if gap else ""),
        **_boundary_fields(),
    }


def check_verified_becomes_baseline(subject: str, improvement_verified: bool,
                                    becomes_next_baseline: bool) -> dict:
    """演讲原文："每一轮经过验证的改进，都应成为下一轮优化的起点。" 改进已验证却未
    成为下一轮基线 → GAP（验证成果断链，无法累积）。
    """
    vals = (improvement_verified, becomes_next_baseline)
    if not isinstance(subject, str) or not all(_is_bool(v) for v in vals):
        return _invalid(subject)
    gap = improvement_verified and not becomes_next_baseline
    code = _A["gap"] if gap else _A["clean"]
    detail = "VERIFIED_NOT_CARRIED" if gap else "VERIFIED_CARRIED_OR_NOT_CLAIMED"
    return {
        "subject": subject, "code": code, "ok": True,
        "fcp_dimension": "verified_becomes_baseline",
        "fcp_improvement_verified": improvement_verified,
        "fcp_becomes_baseline": becomes_next_baseline,
        "fcp_detail": detail, "fcp_gap": gap,
        "one_page": "改进已验证=%s(成为下一轮起点=%s): %s%s"
                    % (improvement_verified, becomes_next_baseline, detail,
                       "——验证过的改进未成为下一轮起点,复利链断裂" if gap else ""),
        **_boundary_fields(),
    }


def check_quality_constrained_cost(subject: str, cost_minimized: bool,
                                   quality_constraint_held: bool) -> dict:
    """演讲原则："在满足质量约束的前提下最小化端到端成本" + "单位可验证任务成本"。
    成本被声称最小化，但质量约束失守 → GAP（只降成本不守质量，不是有效供给）。
    """
    vals = (cost_minimized, quality_constraint_held)
    if not isinstance(subject, str) or not all(_is_bool(v) for v in vals):
        return _invalid(subject)
    gap = cost_minimized and not quality_constraint_held
    code = _A["gap"] if gap else _A["clean"]
    detail = "COST_WITHOUT_QUALITY" if gap else "COST_BOUNDED_OR_NOT_CLAIMED"
    return {
        "subject": subject, "code": code, "ok": True,
        "fcp_dimension": "quality_constrained_cost",
        "fcp_cost_minimized": cost_minimized,
        "fcp_quality_held": quality_constraint_held,
        "fcp_detail": detail, "fcp_gap": gap,
        "one_page": "成本最小化=%s(质量约束守=%s): %s%s"
                    % (cost_minimized, quality_constraint_held, detail,
                       "——成本降但质量约束失守,不是有效供给" if gap else ""),
        **_boundary_fields(),
    }


def audit(claim: dict) -> dict:
    """对一条"反馈驱动自主改进"声明做四维体检。claim 为结构化 dict：
      subject, feedback_present, claims_acceleration, verified_improvement_carried,
      claims_recursive, restarts_from_same_state, state_carried_forward,
      improvement_verified, becomes_next_baseline,
      cost_minimized, quality_constraint_held
    任一字段非法 -> INVALID_INPUT；否则逐体检并汇总 GAP。
    不进判定、不下结论、不改被检声明、不自封 L5。
    """
    if not isinstance(claim, dict):
        return _invalid("<claim>")
    s = claim.get("subject")
    checks = [
        check_feedback_not_acceleration(s, claim.get("feedback_present"),
                                        claim.get("claims_acceleration"),
                                        claim.get("verified_improvement_carried")),
        check_no_restart_claim(s, claim.get("claims_recursive"),
                               claim.get("restarts_from_same_state"),
                               claim.get("state_carried_forward")),
        check_verified_becomes_baseline(s, claim.get("improvement_verified"),
                                        claim.get("becomes_next_baseline")),
        check_quality_constrained_cost(s, claim.get("cost_minimized"),
                                       claim.get("quality_constraint_held")),
    ]
    invalid = [c for c in checks if c["code"] == _A["invalid"]]
    if invalid:
        return _invalid(s if isinstance(s, str) else "<claim>", "字段非法:%d项" % len(invalid))
    gaps = [c["fcp_detail"] for c in checks if c.get("fcp_gap")]
    overall = _A["gap"] if gaps else _A["clean"]
    return {
        "subject": s, "code": overall, "ok": True,
        "fcp_dimensions": checks, "fcp_gaps": gaps,
        "one_page": "反馈复利声明体检=%s(GAP %d 项:%s)"
                    % (overall, len(gaps), ",".join(gaps) or "无"),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """可证伪自检：验证探针能否检出四类注入反例 + 字面串伪装 + 干净声明放行。
    不是验证"声明是否干净"——那是 audit 的事。flag=SCORED 不自封 GREEN。
    """
    base = dict(subject="sc", feedback_present=True, claims_acceleration=True,
                verified_improvement_carried=True, claims_recursive=True,
                restarts_from_same_state=False, state_carried_forward=True,
                improvement_verified=True, becomes_next_baseline=True,
                cost_minimized=True, quality_constraint_held=True)
    clean = audit(base)
    cases = {
        "clean_pass": clean["code"] == _A["clean"],
        "feedback_without_carry_gap": audit(dict(base, verified_improvement_carried=False))["fcp_gaps"] == ["FEEDBACK_WITHOUT_CARRY"],
        "feedback_no_accel_claim_clean": audit(dict(base, claims_acceleration=False, verified_improvement_carried=False))["code"] == _A["clean"],
        "restart_not_recursive_gap": audit(dict(base, restarts_from_same_state=True, state_carried_forward=False))["fcp_gaps"] == ["RESTART_NOT_RECURSIVE"],
        "restart_with_carry_clean": audit(dict(base, restarts_from_same_state=True, state_carried_forward=True))["code"] == _A["clean"],
        "verified_not_carried_gap": audit(dict(base, becomes_next_baseline=False))["fcp_gaps"] == ["VERIFIED_NOT_CARRIED"],
        "not_verified_clean": audit(dict(base, improvement_verified=False, becomes_next_baseline=False))["code"] == _A["clean"],
        "cost_without_quality_gap": audit(dict(base, quality_constraint_held=False))["fcp_gaps"] == ["COST_WITHOUT_QUALITY"],
        "quality_held_clean": audit(dict(base, cost_minimized=False, quality_constraint_held=False))["code"] == _A["clean"],
        "literal_string_rejected": audit(dict(base, feedback_present="yes"))["code"] == _A["invalid"],
        "boundary_fixed": all(clean[k] == v for k, v in _boundary_fields().items()),
        "no_selfseal_l5": clean["consumed"] is False and clean["is_gate_verdict"] is False,
        "multi_gap": len(audit(dict(base, verified_improvement_carried=False,
                                    becomes_next_baseline=False,
                                    quality_constraint_held=False))["fcp_gaps"]) == 3,
    }
    passed = sum(1 for v in cases.values() if v)
    total = len(cases)
    ok = passed == total
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "passed": passed, "total": total, "cases": cases,
        "one_page": "反馈复利探针自检 %d/%d%s" % (passed, total, "全过" if ok else "有失败"),
        **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
