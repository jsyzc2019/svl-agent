"""AI 基础设施评估严谨性只读体检探针（不进判定、不注册 _LAZY、不读 key、不发网络、不写外部）。

来源（2026-12-02 研究借鉴；一手=arXiv:2611.19061 HTML 全文 6051 行，
Bolin Shen / Shaoyi Huang / Yushun Dong《Large Language Models for AI Infrastructure》
2026-11-14 提交，cs.AI/cs.CL，综述）：

- §1/§Task：原文 "Their verdicts are conditional on the test coverage and execution
  environment; successful evaluation is not a general correctness guarantee."
  → 评估裁定是有条件的（依赖测试覆盖/执行环境），评估通过≠普遍正确保证。
  → check_conditional_verdict。
- §3（量化综合）：原文 "Each result retains its native metric, baseline, and evaluation
  setting rather than being collapsed into a single score." + "we compare methods
  horizontally only where evaluation conditions permit"
  → 跨研究对比须保留原生指标/基线/设置，仅在评估条件允许时横比，不压成单分数。
  → check_cross_study_comparability。
- §O3（workload orchestration）：原文 "candidate that scores well under F may still
  violate the requirements or incur a higher cost when deployed" + "Evolved policies
  can overfit the evaluator, and several studies report reward hacking or plateaus"
  + "Search cost is reported inconsistently"
  → 仿真/离线评估高分≠部署满足约束；评估者被过拟合；优化开销口径不一致。
  → check_evaluator_overfit（评估者过拟合/代理-部署背离）+ check_cost_disclosure（开销口径）。

本仓映射（RD-1 对照，见 LLM_AI_INFRA_SURVEY_DEEP_READ_20261202.md）：
- "评估通过≠普遍正确" 与本仓判定三值 GAP_INCONCLUSIVE/consumed=False 同构，但本仓
  check_smoke_green 只查三种冒烟假象、claim_rigor_probe 查声明层，无"裁定条件性"统一
  体检 → 真缺项，代码化。
- "不压单分数/保留原生指标" ↔ secondary_source_probe 管转述失真、evaluation_rigor_probe
  管代理/权威错配，都不管"不同评估条件下压单分横比" → 真缺项，代码化。
- "评估者过拟合/reward hacking" ↔ §4S277 统一 flip 重跑（protected evaluator 反复用
  破坏统计独立）已在账本纪律层；本模块补"评估者被优化/被过拟合"的机器体检。
- "开销口径不一致" 本仓无对应 → 代码化。

纪律：
- 纯确定性：不 import 神经网络、不发网络、不读 key、不写外部文件。
- 只体检并如实报 GAP，不改被检对象、不下判定结论、不解锁 GATED、不自封 L5。
  GAP 是测量事实不是 gate verdict；consumed=False/is_gate_verdict=False。
- flag 用 SCORED 语义不自封 GREEN；边界四值固定；字面串 ierp_.INVALID_INPUT。
- 可证伪：selfcheck 校验"探针能否检出注入的反例"，不是"声明是否干净"。
- 入参必须是真 bool / 受控枚举，字符串 "yes"/"no" 不算真值。
"""
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_A = {
    "invalid": "ierp_.INVALID_INPUT",
    "clean": "INFRA_EVAL_CLEAN",
    "gap": "INFRA_EVAL_GAP_DETECTED",
    "flag": "INFRA_EVAL_FLAG",
    "selfcheck_ok": "INFRA_EVAL_PROBE_SCORED",
    "selfcheck_gap": "INFRA_EVAL_PROBE_GAP",
}

_EVAL_ENV = {"same_conditions", "different_conditions", "declared_none"}
_METRIC_MODE = {"native_preserved", "collapsed_single_score", "declared_none"}
_COST_BASIS = {"consistent_disclosed", "inconsistent", "undisclosed"}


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
    one = "ierp_.INVALID_INPUT:入参不符(需真bool/受控枚举,字面串不算真值),不体检。"
    if why:
        one += " " + why
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": one, **_boundary_fields()}


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def check_conditional_verdict(subject: str, eval_passed: bool,
                              conditions_disclosed: bool,
                              claimed_general_correctness: bool) -> dict:
    """原文 "successful evaluation is not a general correctness guarantee"：
    评估通过但测试覆盖/执行环境条件未披露，却声称普遍正确 → GAP。
    """
    vals = (eval_passed, conditions_disclosed, claimed_general_correctness)
    if not isinstance(subject, str) or not all(_is_bool(v) for v in vals):
        return _invalid(subject)
    gap = eval_passed and not conditions_disclosed and claimed_general_correctness
    code = _A["gap"] if gap else _A["clean"]
    detail = "CONDITIONAL_AS_UNCONDITIONAL" if gap else "VERDICT_BOUNDED"
    return {
        "subject": subject, "code": code, "ok": True,
        "ierp_dimension": "conditional_verdict",
        "ierp_eval_passed": eval_passed, "ierp_conditions_disclosed": conditions_disclosed,
        "ierp_claimed_general": claimed_general_correctness,
        "ierp_detail": detail, "ierp_gap": gap,
        "one_page": "评估通过=%s(条件披露=%s,声称普遍正确=%s): %s%s"
                    % (eval_passed, conditions_disclosed, claimed_general_correctness,
                       detail, "——评估通过是有条件裁定,不披露条件却外推为普遍正确" if gap else ""),
        **_boundary_fields(),
    }


def check_cross_study_comparability(subject: str, eval_env: str,
                                    metric_mode: str, baseline_kept: bool) -> dict:
    """原文 "compare methods horizontally only where evaluation conditions permit"
    + "retains its native metric... rather than collapsed into a single score"：
    评估条件不同(different_conditions)却横比、或压成单分数、或丢基线 → GAP。
    """
    if (not isinstance(subject, str) or eval_env not in _EVAL_ENV
            or metric_mode not in _METRIC_MODE or not _is_bool(baseline_kept)):
        return _invalid(subject)
    gap = ((eval_env == "different_conditions" and metric_mode != "declared_none")
           or metric_mode == "collapsed_single_score"
           or not baseline_kept)
    code = _A["gap"] if gap else _A["clean"]
    detail = "INCOMPARABLE_AGGREGATION" if gap else "CROSS_STUDY_BOUNDED"
    return {
        "subject": subject, "code": code, "ok": True,
        "ierp_dimension": "cross_study_comparability",
        "ierp_eval_env": eval_env, "ierp_metric_mode": metric_mode,
        "ierp_baseline_kept": baseline_kept,
        "ierp_detail": detail, "ierp_gap": gap,
        "one_page": "评估条件=%s/指标模式=%s/保留基线=%s: %s%s"
                    % (eval_env, metric_mode, baseline_kept, detail,
                       "——条件不同却横比/压单分数/丢基线,比较不可比" if gap else ""),
        **_boundary_fields(),
    }


def check_evaluator_overfit(subject: str, optimized_against_evaluator: bool,
                            evaluator_changed: bool,
                            deployment_checked: bool) -> dict:
    """原文 "Evolved policies can overfit the evaluator... reward hacking or plateaus
    that required changing the policy interface" + "scores well under F may still
    violate the requirements when deployed"：
    针对评估器优化却未换评估接口且未做部署验证 → GAP（评估者被过拟合）。
    """
    vals = (optimized_against_evaluator, evaluator_changed, deployment_checked)
    if not isinstance(subject, str) or not all(_is_bool(v) for v in vals):
        return _invalid(subject)
    gap = optimized_against_evaluator and not evaluator_changed and not deployment_checked
    code = _A["gap"] if gap else _A["clean"]
    detail = "EVALUATOR_OVERFIT_UNCHECKED" if gap else "EVALUATOR_BOUNDED"
    return {
        "subject": subject, "code": code, "ok": True,
        "ierp_dimension": "evaluator_overfit",
        "ierp_optimized_against": optimized_against_evaluator,
        "ierp_evaluator_changed": evaluator_changed,
        "ierp_deployment_checked": deployment_checked,
        "ierp_detail": detail, "ierp_gap": gap,
        "one_page": "针对评估器优化=%s(换接口=%s,部署验证=%s): %s%s"
                    % (optimized_against_evaluator, evaluator_changed, deployment_checked,
                       detail, "——评估者被过拟合却未换接口/未做部署验证" if gap else ""),
        **_boundary_fields(),
    }


def check_cost_disclosure(subject: str, optimization_performed: bool,
                          cost_basis: str) -> dict:
    """原文 "Search cost is reported inconsistently: in hours and dollars..., in
    simulations..., in minutes..."：做了优化搜索却成本口径不一致/未披露 → GAP。
    """
    if (not isinstance(subject, str) or not _is_bool(optimization_performed)
            or cost_basis not in _COST_BASIS):
        return _invalid(subject)
    gap = optimization_performed and cost_basis in ("inconsistent", "undisclosed")
    code = _A["gap"] if gap else _A["clean"]
    detail = "OPT_COST_UNDISCLOSED" if gap else "OPT_COST_BOUNDED"
    return {
        "subject": subject, "code": code, "ok": True,
        "ierp_dimension": "cost_disclosure",
        "ierp_optimization_performed": optimization_performed,
        "ierp_cost_basis": cost_basis,
        "ierp_detail": detail, "ierp_gap": gap,
        "one_page": "做了优化搜索=%s/成本口径=%s: %s%s"
                    % (optimization_performed, cost_basis, detail,
                       "——优化开销口径不一致或未披露,增益不可比" if gap else ""),
        **_boundary_fields(),
    }


def audit(claim: dict) -> dict:
    """对一条"LLM 驱动基础设施方法"的评估声明做四维体检。claim 为结构化 dict：
      subject, eval_passed, conditions_disclosed, claimed_general_correctness,
      eval_env, metric_mode, baseline_kept,
      optimized_against_evaluator, evaluator_changed, deployment_checked,
      optimization_performed, cost_basis
    任一字段非法 -> INVALID_INPUT；否则逐体检并汇总 GAP。
    不进判定、不下结论、不改被检声明、不自封 L5。
    """
    if not isinstance(claim, dict):
        return _invalid("<claim>")
    s = claim.get("subject")
    checks = [
        check_conditional_verdict(s, claim.get("eval_passed"),
                                  claim.get("conditions_disclosed"),
                                  claim.get("claimed_general_correctness")),
        check_cross_study_comparability(s, claim.get("eval_env"),
                                        claim.get("metric_mode"),
                                        claim.get("baseline_kept")),
        check_evaluator_overfit(s, claim.get("optimized_against_evaluator"),
                                claim.get("evaluator_changed"),
                                claim.get("deployment_checked")),
        check_cost_disclosure(s, claim.get("optimization_performed"),
                              claim.get("cost_basis")),
    ]
    invalid = [c for c in checks if c["code"] == _A["invalid"]]
    if invalid:
        return _invalid(s if isinstance(s, str) else "<claim>", "字段非法:%d项" % len(invalid))
    gaps = [c["ierp_detail"] for c in checks if c.get("ierp_gap")]
    overall = _A["gap"] if gaps else _A["clean"]
    return {
        "subject": s, "code": overall, "ok": True,
        "ierp_dimensions": checks, "ierp_gaps": gaps,
        "one_page": "基础设施评估声明体检=%s(GAP %d 项:%s)"
                    % (overall, len(gaps), ",".join(gaps) or "无"),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """可证伪自检：验证探针能否检出四类注入反例 + 字面串伪装 + 干净声明放行。
    不是验证"声明是否干净"——那是 audit 的事。flag=SCORED 不自封 GREEN。
    """
    base = dict(subject="sc", eval_passed=True, conditions_disclosed=True,
                claimed_general_correctness=False, eval_env="same_conditions",
                metric_mode="native_preserved", baseline_kept=True,
                optimized_against_evaluator=False, evaluator_changed=False,
                deployment_checked=True, optimization_performed=True,
                cost_basis="consistent_disclosed")
    clean = audit(base)
    cases = {
        "clean_pass": clean["code"] == _A["clean"],
        "conditional_as_unconditional_gap": audit(dict(base, conditions_disclosed=False, claimed_general_correctness=True))["ierp_gaps"] == ["CONDITIONAL_AS_UNCONDITIONAL"],
        "claim_general_with_disclosure_ok": audit(dict(base, conditions_disclosed=True, claimed_general_correctness=True))["code"] == _A["clean"],
        "incomparable_diff_env_gap": audit(dict(base, eval_env="different_conditions"))["ierp_gaps"] == ["INCOMPARABLE_AGGREGATION"],
        "collapsed_score_gap": audit(dict(base, metric_mode="collapsed_single_score"))["ierp_gaps"] == ["INCOMPARABLE_AGGREGATION"],
        "diff_env_same_native_ok": audit(dict(base, eval_env="different_conditions", metric_mode="declared_none"))["code"] == _A["clean"],
        "evaluator_overfit_gap": audit(dict(base, optimized_against_evaluator=True, deployment_checked=False))["ierp_gaps"] == ["EVALUATOR_OVERFIT_UNCHECKED"],
        "evaluator_changed_ok": audit(dict(base, optimized_against_evaluator=True, evaluator_changed=True, deployment_checked=False))["code"] == _A["clean"],
        "cost_undisclosed_gap": audit(dict(base, cost_basis="undisclosed"))["ierp_gaps"] == ["OPT_COST_UNDISCLOSED"],
        "no_optimization_cost_ok": audit(dict(base, optimization_performed=False, cost_basis="undisclosed"))["code"] == _A["clean"],
        "literal_string_rejected": audit(dict(base, eval_passed="yes"))["code"] == _A["invalid"],
        "bad_enum_rejected": audit(dict(base, metric_mode="whatever"))["code"] == _A["invalid"],
        "boundary_fixed": all(clean[k] == v for k, v in _boundary_fields().items()),
        "no_selfseal_l5": clean["consumed"] is False and clean["is_gate_verdict"] is False,
        "multi_gap": len(audit(dict(base, conditions_disclosed=False,
                                    claimed_general_correctness=True,
                                    metric_mode="collapsed_single_score",
                                    cost_basis="inconsistent"))["ierp_gaps"]) == 3,
    }
    passed = sum(1 for v in cases.values() if v)
    total = len(cases)
    ok = passed == total
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "passed": passed, "total": total, "cases": cases,
        "one_page": "基础设施评估探针自检 %d/%d%s" % (passed, total, "全过" if ok else "有失败"),
        **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
