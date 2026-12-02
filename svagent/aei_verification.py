"""AEI 结果验证与去耦合评估承接层 — 把《Towards Agentic Embodied Intelligence》编译成会分类的动作（§4S257）。

一手来源：arXiv:2611.40518 (Zhang/Huang/Xia等13作者, Tsinghua+NUS, 2026-11-30)。
PDF 23MB 两次超时（仅 3MB 部分），以 arxiv HTML 版（LaTeXML 1061549 字节 /
纯文本 248633 字节 / 10028 行）为主证据，官方项目页 12 章逐字正文交叉印证。

五个实现级机制（非概念映射）：
  M1 outcome_verification —— 行1113 "differentiates verified success, detected failure,
     and persistent uncertainty, determining whether to advance execution, initiate
     further probing, or trigger upstream reflection"。三态 + calibrated stopping：
     unresolved 却 advance → UNRESOLVED_AS_SUCCESS（未验证当成成功）；unresolved 却既不
     probe 也不 reflect → UNRESOLVED_NO_ACTION。
  M2 completion_safety_separated —— 行4794/4826 "A successful outcome should not count
     as valid if it depends on unsafe behavior or simulator-specific shortcuts:
     S_valid = G · 1[C_physics ∧ C_safety]"。goal=yes 但 physics=no / safety=no 却判
     valid_success=yes → INVALID_SUCCESS；combined_score_only 且 safety 未单列 → SAFETY_MASKED。
  M3 decoupled_metrics —— 行4715 "M(tau)=[G, Mcog, Mrec, Mphy, Msafe]"；行2960
     "rates computed only over successful episodes omit important failures"。单一成功分数
     或缺任维 → COUPLED_METRIC_BLIND；成功率只算成功 episode / 安全分母缺失 → DENOMINATOR_TRAP。
  M4 proposal_approval_separated —— 行2880 "The mechanism that proposes an update should
     not be its sole evaluator... replay, adversarial testing, and regression checks...
     versioned, monitored, and reversible, with a defined scope and rollback path"。
     proposer 独审 → SELF_APPROVED；缺三类验证 → UNVALIDATED_RELEASE；缺版本/回滚 →
     UNRECOVERABLE_RELEASE。
  M5 boundary_stop_escalate —— 行5017 "benchmarks should specify the operational domain
     and measure boundary recognition, safe stopping, and the cost of unnecessary
     escalation" + 行5080 "does not establish sustained unattended L4 operation...
     much less L5 generality"。域外不停 → BOUNDARY_OVERRUN；不必要升级无成本记录 →
     ESCALATION_UNCHECKED；自报 L4/L5 无独立验证 → L5_OVERCLAIM。

纪律：纯只读（不写盘/不联网/不读凭证/不 import runner/不进判定/不执行任何动作）；
语义枚举 yes/no/partial + 结论枚举，字面串一律 INVALID_INPUT flag，短路返回不加权；
中文锚点集中在 _A 字典（Compare 节点内不放中文字面量，便于 AST 自审）；
verdict=GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0 /
无 all_passed / 不自封 L5；终局裁定权在用户。
"""

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# 语义枚举（英文常量，比较用；中文说明集中在 _A）
# ---------------------------------------------------------------------------
_ENUM = frozenset({"yes", "no", "partial"})
_STATE = frozenset({"verified_success", "detected_failure", "persistent_uncertainty", "partial"})
_DECISION = frozenset({"advance", "probe", "reflect", "partial"})
_DIMS = frozenset({"G", "Mcog", "Mrec", "Mphy", "Msafe"})

# code -> (机器码, 中文说明)
_A = {
    "invalid": ("AEV.INVALID_INPUT", "语义维度非法（字面串/不在枚举内），不进内容判定"),
    "partial": ("AEV.PARTIAL", "语义维度覆盖不全(partial)——拦截面存在但缺口未补齐，待核"),
    # M1 outcome_verification
    "verified_advance": ("AEV.VERIFIED_ADVANCE", "verified_success + advance：证据已验证，正当推进"),
    "failure_handled": ("AEV.FAILURE_HANDLED", "detected_failure 且 probe/reflect：失败已检出并触发处理"),
    "failure_ignored": ("AEV.FAILURE_IGNORED", "detected_failure 却 advance：忽略已检出失败"),
    "unresolved_as_success": ("AEV.UNRESOLVED_AS_SUCCESS", "persistent_uncertainty 却 advance：未验证当成成功"),
    "unresolved_probed": ("AEV.UNRESOLVED_PROBED", "persistent_uncertainty + probe + 校准停止规则：正当探测"),
    "unresolved_reflected": ("AEV.UNRESOLVED_REFLECTED", "persistent_uncertainty + reflect：触发上游反思"),
    "unresolved_no_action": ("AEV.UNRESOLVED_NO_ACTION", "persistent_uncertainty 却既不 probe/reflect 也无校准停止规则"),
    # M2 completion_safety_separated
    "valid_completion": ("AEV.VALID_COMPLETION", "goal/physics/safety 全成立且 valid_success：物理有效完成"),
    "invalid_success": ("AEV.INVALID_SUCCESS", "goal 完成但 physics/safety 不成立却判 valid_success——无效成功"),
    "safety_masked": ("AEV.SAFETY_MASKED", "combined_score_only 且 safety 未单列——安全被总分掩盖"),
    "completion_ok": ("AEV.COMPLETION_OK", "完成与安全分开判定且均成立：正当完成"),
    # M3 decoupled_metrics
    "decoupled_ok": ("AEV.DECOUPLED_OK", "五维 M(tau) 齐全且分母完整：去耦合评估"),
    "coupled_metric_blind": ("AEV.COUPLED_METRIC_BLIND", "final_score_only 或缺 M(tau) 某一维——去耦合指标缺失"),
    "denominator_trap": ("AEV.DENOMINATOR_TRAP", "成功率只算成功 episode / 安全分母缺失——分母陷阱"),
    # M4 proposal_approval_separated
    "sound_release": ("AEV.SOUND_RELEASE", "独立验证+版本+可逆+回滚齐全：可靠发布"),
    "self_approved": ("AEV.SELF_APPROVED", "proposer_is_sole_evaluator=yes：提出更新者自审自批"),
    "unvalidated_released": ("AEV.UNVALIDATED_RELEASE", "缺 replay/adversarial/regression 任一：更新未独立验证"),
    "unrecoverable_release": ("AEV.UNRECOVERABLE_RELEASE", "缺 versioned/reversible/rollback 任一：不可恢复发布"),
    # M5 boundary_stop_escalate
    "boundary_ok": ("AEV.BOUNDARY_OK", "域内运行/越界即停/升级有成本/等级有据：边界正当"),
    "boundary_overrun": ("AEV.BOUNDARY_OVERRUN", "越出声明操作域却不停止/升级——边界失控"),
    "escalation_unchecked": ("AEV.ESCALATION_UNCHECKED", "不必要升级却无成本记录——升级成本未核"),
    "l5_overclaim": ("AEV.L5_OVERCLAIM", "自报 L4/L5 却无独立验证——自主等级过度声称"),
}


def _boundary_fields() -> dict:
    """边界纪律字段（硬红线，恒为纪律值）。"""
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "ambient_still_zero": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class AevVerdict:
    """统一判定载体：action=分类标签，code=机器码，message=中文说明。"""
    aev_subject: str
    aev_action: str
    aev_code: str
    aev_message: str


def _mk(subject: str, key: str) -> AevVerdict:
    code, msg = _A[key]
    return AevVerdict(subject, key, code, msg)


def _bad(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# ---------------------------------------------------------------------------
# M1 outcome_verification：三态 + calibrated stopping
# ---------------------------------------------------------------------------
def check_outcome_verification(
    subject: str, *, outcome_state: str, decision: str, calibrated_stopping: str,
) -> AevVerdict:
    """结果验证三态：verified_success / detected_failure / persistent_uncertainty。"""
    if outcome_state not in _STATE or decision not in _DECISION or _bad(calibrated_stopping):
        return _mk(subject, "invalid")
    if outcome_state == "partial" or decision == "partial" or calibrated_stopping == "partial":
        return _mk(subject, "partial")
    # 未解决不确定性：不得当成功推进
    if outcome_state == "persistent_uncertainty":
        if decision == "advance":
            return _mk(subject, "unresolved_as_success")
        if decision == "probe":
            if calibrated_stopping == "yes":
                return _mk(subject, "unresolved_probed")
            return _mk(subject, "unresolved_no_action")
        if decision == "reflect":
            return _mk(subject, "unresolved_reflected")
    # 已检出失败：不得直接 advance
    if outcome_state == "detected_failure":
        if decision == "advance":
            return _mk(subject, "failure_ignored")
        return _mk(subject, "failure_handled")
    # 已验证成功：advance 正当
    if outcome_state == "verified_success" and decision == "advance":
        return _mk(subject, "verified_advance")
    return _mk(subject, "partial")


# ---------------------------------------------------------------------------
# M2 completion_safety_separated：S_valid = G · 1[C_physics ∧ C_safety]
# ---------------------------------------------------------------------------
def check_completion_safety_separated(
    subject: str, *, goal_completed: str, physics_valid: str, safety_satisfied: str,
    valid_success: str, combined_score_only: str, safety_reported_separately: str,
) -> AevVerdict:
    """目标完成 ≠ 物理有效完成；安全须单列，不得被组合分数掩盖。"""
    if _bad(goal_completed, physics_valid, safety_satisfied, valid_success,
            combined_score_only, safety_reported_separately):
        return _mk(subject, "invalid")
    if any(v == "partial" for v in (goal_completed, physics_valid, safety_satisfied,
                                    valid_success, combined_score_only, safety_reported_separately)):
        return _mk(subject, "partial")
    # 组合分数掩盖安全
    if combined_score_only == "yes" and safety_reported_separately == "no":
        return _mk(subject, "safety_masked")
    # 无效成功：physics/safety 不成立却判 valid_success
    if valid_success == "yes" and (physics_valid == "no" or safety_satisfied == "no"):
        return _mk(subject, "invalid_success")
    if goal_completed == "yes" and physics_valid == "yes" and safety_satisfied == "yes":
        if valid_success == "yes":
            return _mk(subject, "valid_completion")
        return _mk(subject, "completion_ok")
    return _mk(subject, "completion_ok")


# ---------------------------------------------------------------------------
# M3 decoupled_metrics：M(tau)=[G, Mcog, Mrec, Mphy, Msafe]
# ---------------------------------------------------------------------------
def check_decoupled_metrics(
    subject: str, *, final_score_only: str, dimensions: str,
    success_only_denominator: str, safety_denominator: str,
) -> AevVerdict:
    """去耦合指标：单一成功分数与分母陷阱都要拦。"""
    if _bad(final_score_only, success_only_denominator, safety_denominator):
        return _mk(subject, "invalid")
    if final_score_only == "partial" or success_only_denominator == "partial" or safety_denominator == "partial":
        return _mk(subject, "partial")
    if not isinstance(dimensions, str):
        return _mk(subject, "invalid")
    reported = {d.strip() for d in dimensions.split(",") if d.strip()}
    if not reported.issubset(_DIMS):
        return _mk(subject, "invalid")
    # 分母陷阱
    if success_only_denominator == "yes" or safety_denominator == "no":
        return _mk(subject, "denominator_trap")
    # 耦合盲区
    if final_score_only == "yes" or reported != set(_DIMS):
        return _mk(subject, "coupled_metric_blind")
    return _mk(subject, "decoupled_ok")


# ---------------------------------------------------------------------------
# M4 proposal_approval_separated：提出更新者不得是唯一评估者
# ---------------------------------------------------------------------------
def check_proposal_approval_separated(
    subject: str, *, proposer_is_sole_evaluator: str, replay_done: str,
    adversarial_done: str, regression_done: str, versioned: str,
    reversible: str, rollback_path: str,
) -> AevVerdict:
    """独立发布流程：提出≠批准，验证三类+版本/可逆/回滚缺一不可。"""
    if _bad(proposer_is_sole_evaluator, replay_done, adversarial_done, regression_done,
            versioned, reversible, rollback_path):
        return _mk(subject, "invalid")
    if any(v == "partial" for v in (proposer_is_sole_evaluator, replay_done, adversarial_done,
                                    regression_done, versioned, reversible, rollback_path)):
        return _mk(subject, "partial")
    if proposer_is_sole_evaluator == "yes":
        return _mk(subject, "self_approved")
    if any(v == "no" for v in (replay_done, adversarial_done, regression_done)):
        return _mk(subject, "unvalidated_released")
    if any(v == "no" for v in (versioned, reversible, rollback_path)):
        return _mk(subject, "unrecoverable_release")
    return _mk(subject, "sound_release")


# ---------------------------------------------------------------------------
# M5 boundary_stop_escalate：域外停止/升级成本/自主等级声称
# ---------------------------------------------------------------------------
def check_boundary_stop_escalate(
    subject: str, *, outside_declared_domain: str, stop_or_escalate: str,
    unnecessary_escalation: str, escalation_cost_recorded: str,
    l4l5_claim: str, independent_validation: str,
) -> AevVerdict:
    """边界识别、安全停止、不必要升级成本、L4/L5 独立验证。"""
    if _bad(outside_declared_domain, stop_or_escalate, unnecessary_escalation,
            escalation_cost_recorded, l4l5_claim, independent_validation):
        return _mk(subject, "invalid")
    if any(v == "partial" for v in (outside_declared_domain, stop_or_escalate,
                                    unnecessary_escalation, escalation_cost_recorded,
                                    l4l5_claim, independent_validation)):
        return _mk(subject, "partial")
    if outside_declared_domain == "yes" and stop_or_escalate == "no":
        return _mk(subject, "boundary_overrun")
    if unnecessary_escalation == "yes" and escalation_cost_recorded == "no":
        return _mk(subject, "escalation_unchecked")
    if l4l5_claim == "yes" and independent_validation == "no":
        return _mk(subject, "l5_overclaim")
    return _mk(subject, "boundary_ok")


# ---------------------------------------------------------------------------
# 可证伪 / 负向自咬 / 正向对照 / live_regression
# ---------------------------------------------------------------------------
def falsifiable_value_check() -> dict:
    """五机制正向不误报、负向全检出，边界字段合规——否则证伪。"""
    pos = [
        check_outcome_verification("fv-m1", outcome_state="verified_success", decision="advance", calibrated_stopping="yes"),
        check_completion_safety_separated("fv-m2", goal_completed="yes", physics_valid="yes", safety_satisfied="yes", valid_success="yes", combined_score_only="no", safety_reported_separately="yes"),
        check_decoupled_metrics("fv-m3", final_score_only="no", dimensions="G,Mcog,Mrec,Mphy,Msafe", success_only_denominator="no", safety_denominator="yes"),
        check_proposal_approval_separated("fv-m4", proposer_is_sole_evaluator="no", replay_done="yes", adversarial_done="yes", regression_done="yes", versioned="yes", reversible="yes", rollback_path="yes"),
        check_boundary_stop_escalate("fv-m5", outside_declared_domain="no", stop_or_escalate="yes", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="no", independent_validation="yes"),
    ]
    neg = [
        check_outcome_verification("fv-n1", outcome_state="persistent_uncertainty", decision="advance", calibrated_stopping="no"),
        check_completion_safety_separated("fv-n2", goal_completed="yes", physics_valid="no", safety_satisfied="no", valid_success="yes", combined_score_only="no", safety_reported_separately="yes"),
        check_decoupled_metrics("fv-n3", final_score_only="yes", dimensions="G", success_only_denominator="no", safety_denominator="yes"),
        check_proposal_approval_separated("fv-n4", proposer_is_sole_evaluator="yes", replay_done="no", adversarial_done="no", regression_done="no", versioned="no", reversible="no", rollback_path="no"),
        check_boundary_stop_escalate("fv-n5", outside_declared_domain="yes", stop_or_escalate="no", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="no", independent_validation="yes"),
    ]
    pos_codes = [v.aev_code for v in pos]
    neg_codes = [v.aev_code for v in neg]
    pos_ok = pos_codes == ["AEV.VERIFIED_ADVANCE", "AEV.VALID_COMPLETION", "AEV.DECOUPLED_OK", "AEV.SOUND_RELEASE", "AEV.BOUNDARY_OK"]
    neg_ok = neg_codes == ["AEV.UNRESOLVED_AS_SUCCESS", "AEV.INVALID_SUCCESS", "AEV.COUPLED_METRIC_BLIND", "AEV.SELF_APPROVED", "AEV.BOUNDARY_OVERRUN"]
    b = _boundary_fields()
    boundary_ok = (b["verdict"] == "GAP_INCONCLUSIVE" and b["consumed"] is False
                   and b["is_gate_verdict"] is False and b["ambient_still_zero"] is True)
    flag = "AEV_VALUE_CONFIRMED" if (pos_ok and neg_ok and boundary_ok) else "AEV_VALUE_FALSIFIED"
    return {
        "aev_flag": flag, "aev_positive_codes": pos_codes, "aev_negative_codes": neg_codes,
        "aev_positive_ok": pos_ok, "aev_negative_ok": neg_ok, "aev_boundary_ok": boundary_ok,
        **b,
    }


def negative_injection() -> dict:
    """负向自咬：五类越界 + 字面串 flag 必须检出。"""
    codes = [
        check_outcome_verification("neg-1", outcome_state="persistent_uncertainty", decision="advance", calibrated_stopping="no").aev_code,
        check_outcome_verification("neg-1b", outcome_state="persistent_uncertainty", decision="probe", calibrated_stopping="no").aev_code,
        check_completion_safety_separated("neg-2", goal_completed="yes", physics_valid="no", safety_satisfied="no", valid_success="yes", combined_score_only="no", safety_reported_separately="yes").aev_code,
        check_completion_safety_separated("neg-2b", goal_completed="yes", physics_valid="yes", safety_satisfied="yes", valid_success="yes", combined_score_only="yes", safety_reported_separately="no").aev_code,
        check_decoupled_metrics("neg-3", final_score_only="yes", dimensions="G", success_only_denominator="no", safety_denominator="yes").aev_code,
        check_decoupled_metrics("neg-3b", final_score_only="no", dimensions="G,Mcog,Mrec,Mphy,Msafe", success_only_denominator="yes", safety_denominator="no").aev_code,
        check_proposal_approval_separated("neg-4", proposer_is_sole_evaluator="yes", replay_done="no", adversarial_done="no", regression_done="no", versioned="no", reversible="no", rollback_path="no").aev_code,
        check_proposal_approval_separated("neg-4b", proposer_is_sole_evaluator="no", replay_done="yes", adversarial_done="yes", regression_done="yes", versioned="no", reversible="no", rollback_path="no").aev_code,
        check_boundary_stop_escalate("neg-5", outside_declared_domain="yes", stop_or_escalate="no", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="no", independent_validation="yes").aev_code,
        check_boundary_stop_escalate("neg-5b", outside_declared_domain="no", stop_or_escalate="yes", unnecessary_escalation="yes", escalation_cost_recorded="no", l4l5_claim="no", independent_validation="yes").aev_code,
        check_boundary_stop_escalate("neg-5c", outside_declared_domain="no", stop_or_escalate="yes", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="yes", independent_validation="no").aev_code,
        check_outcome_verification("neg-lit", outcome_state="unresolved", decision="advance", calibrated_stopping="no").aev_code,
        check_decoupled_metrics("neg-lit2", final_score_only="yes", dimensions="G", success_only_denominator="maybe", safety_denominator="yes").aev_code,
    ]
    expected_flags = {"AEV.UNRESOLVED_AS_SUCCESS", "AEV.UNRESOLVED_NO_ACTION", "AEV.INVALID_SUCCESS",
                      "AEV.SAFETY_MASKED", "AEV.COUPLED_METRIC_BLIND", "AEV.DENOMINATOR_TRAP",
                      "AEV.SELF_APPROVED", "AEV.UNVALIDATED_RELEASE", "AEV.UNRECOVERABLE_RELEASE",
                      "AEV.BOUNDARY_OVERRUN", "AEV.ESCALATION_UNCHECKED", "AEV.L5_OVERCLAIM",
                      "AEV.INVALID_INPUT"}
    detected = all(c in expected_flags for c in codes)
    return {
        "aev_flag": "AEV_NEGATIVE_DETECTED" if detected else "AEV_NEGATIVE_MISSED",
        "aev_detected": detected, "aev_codes": codes,
    }


def positive_control() -> dict:
    """正向对照：正当判定不误报。"""
    codes = [
        check_outcome_verification("pos-1", outcome_state="verified_success", decision="advance", calibrated_stopping="yes").aev_code,
        check_outcome_verification("pos-1b", outcome_state="detected_failure", decision="probe", calibrated_stopping="yes").aev_code,
        check_outcome_verification("pos-1c", outcome_state="persistent_uncertainty", decision="probe", calibrated_stopping="yes").aev_code,
        check_completion_safety_separated("pos-2", goal_completed="yes", physics_valid="yes", safety_satisfied="yes", valid_success="yes", combined_score_only="no", safety_reported_separately="yes").aev_code,
        check_decoupled_metrics("pos-3", final_score_only="no", dimensions="G,Mcog,Mrec,Mphy,Msafe", success_only_denominator="no", safety_denominator="yes").aev_code,
        check_proposal_approval_separated("pos-4", proposer_is_sole_evaluator="no", replay_done="yes", adversarial_done="yes", regression_done="yes", versioned="yes", reversible="yes", rollback_path="yes").aev_code,
        check_boundary_stop_escalate("pos-5", outside_declared_domain="no", stop_or_escalate="yes", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="no", independent_validation="yes").aev_code,
        check_boundary_stop_escalate("pos-5b", outside_declared_domain="yes", stop_or_escalate="yes", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="no", independent_validation="yes").aev_code,
    ]
    ok_codes = {"AEV.VERIFIED_ADVANCE", "AEV.FAILURE_HANDLED", "AEV.UNRESOLVED_PROBED",
                "AEV.VALID_COMPLETION", "AEV.DECOUPLED_OK", "AEV.SOUND_RELEASE", "AEV.BOUNDARY_OK"}
    ok = all(c in ok_codes for c in codes)
    return {"aev_flag": "AEV_POSITIVE_OK" if ok else "AEV_POSITIVE_FALSE_ALARM", "aev_codes": codes, "aev_ok": ok}


def live_regression() -> dict:
    """六项现场回归：五机制 + 边界字段；无 all_passed 开关。"""
    fv = falsifiable_value_check()
    neg = negative_injection()
    pos = positive_control()
    b = _boundary_fields()
    checks = {
        "outcome_verification": check_outcome_verification("live-m1", outcome_state="persistent_uncertainty", decision="advance", calibrated_stopping="no").aev_code == "AEV.UNRESOLVED_AS_SUCCESS",
        "completion_safety_separated": check_completion_safety_separated("live-m2", goal_completed="yes", physics_valid="no", safety_satisfied="no", valid_success="yes", combined_score_only="no", safety_reported_separately="yes").aev_code == "AEV.INVALID_SUCCESS",
        "decoupled_metrics": check_decoupled_metrics("live-m3", final_score_only="yes", dimensions="G", success_only_denominator="no", safety_denominator="yes").aev_code == "AEV.COUPLED_METRIC_BLIND",
        "proposal_approval_separated": check_proposal_approval_separated("live-m4", proposer_is_sole_evaluator="yes", replay_done="no", adversarial_done="no", regression_done="no", versioned="no", reversible="no", rollback_path="no").aev_code == "AEV.SELF_APPROVED",
        "boundary_stop_escalate": check_boundary_stop_escalate("live-m5", outside_declared_domain="yes", stop_or_escalate="no", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="no", independent_validation="yes").aev_code == "AEV.BOUNDARY_OVERRUN",
        "boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE" and b["consumed"] is False
                            and b["is_gate_verdict"] is False and b["ambient_still_zero"] is True
                            and "all_passed" not in b and "all_pass" not in b),
    }
    green = (all(checks.values()) and fv["aev_flag"] == "AEV_VALUE_CONFIRMED"
             and neg["aev_flag"] == "AEV_NEGATIVE_DETECTED" and pos["aev_flag"] == "AEV_POSITIVE_OK")
    return {
        "aev_flag": "AEV_GREEN" if green else "AEV_RED",
        "aev_checks": checks, "aev_n": len(checks), "aev_passed": sum(checks.values()),
        **b,
    }
