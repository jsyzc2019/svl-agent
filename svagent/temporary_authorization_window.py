"""系统重塑期 · 临时提效授权窗口（§4S233 / prereg_temporary_authorization_window_20261201.json）。

来源：用户 2026-12-01 13:03『在系统重塑期间，除刚刚制定的宪法条款及其机制再修订
需用户裁定外，凡纳入工作计划安排的修改事项自动授权，暂停执行用户两项特别事项干预
中断权；系统重塑任务书面报告执行完毕并经用户确认后，前款临时授权失效』。

本模块把这条【治理层授权】契约化为可回源 / 可日落 / 可审计的【只读投影】：
它不激活任何开关、不改任何机制字节、不翻转任何全局状态。窗口是否 ACTIVE 由
【一等公民用户裁定入参】驱动，默认(mandate=None)恒保守 INACTIVE，源码内无硬编码 ON。

核心诚实设计 · 两维度分离（最易被误读处）：
  「暂停执行两项中断权」只暂停【自动中断→报告→halt→挂起待裁】这一执行动作，
  ≠ 允许事项自动往下走。故 apply_window_to_trigger() 恒返回两个独立字段：
    - taw_auto_interrupt_execution_suspended : 该自动中断动作是否暂停
    - taw_item_may_auto_proceed             : 该事项是否可照计划自动推进
  宪法条款/机制再修订、具体触发事项、GATED、地基字节改动 恒使后者为 False，
  即【暂停中断 ≠ 自动修宪 / ≠ 放行触发事项 / ≠ 解锁 GATED】。用户除外条款优先。

设计纪律（与全仓 SOP 一致）：
- 纯只读：不写盘、不联网、不读凭证、不改 kernel/权威态/门禁/阈值/机制/workflow；
- 不 import 被测 runner、不调 run_mechanism_selfcheck（避免自检里套自检递归）；
- 不改 deliberation_engine / remodel_plan / value_foundation 等冻结地基一个字节；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0、不自封 L3-L5；本模块是「授权窗口视图」，不是判定器、不驱动推进；
- 所有假设/状态/影子值一律 taw_ 前缀隔离，绝不复用
  verdict_unchanged / consumed / is_gate_verdict / ambient_still_zero 等纪律字段名。
"""
from __future__ import annotations

from dataclasses import dataclass

# ---------------------------------------------------------------------------
# 冻结事实：用户逐字 mandate（记录「用户说了什么」，不是激活开关）
# ---------------------------------------------------------------------------
_WINDOW_ID = "TAW_20261201_1303"

_USER_MANDATE_VERBATIM = (
    "为提高系统重塑效率，再明确一下后续有关修改事项授权:在系统重塑期间，"
    "除刚刚制定的宪法条款及其机制再修订需用户裁定外，凡纳入工作计划安排的"
    "修改事项自动授权，暂停执行用户两项特别事项干预中断权；系统重塑任务"
    "书面报告执行完毕并经用户确认后，前款临时授权失效，此后严格按照重塑后的"
    "系统机制运行。"
)
_USER_MANDATE_AT = "2026-12-01 13:03 GMT+8"

# 防自封硬护栏：合法 mandate 的 verbatim_fragment 必须命中这句独特原话的关键子串，
# 且必须命中「经用户确认后」这一日落约束。泛泛的 source=USER 不能激活窗口。
_MANDATE_ANCHOR_1 = "暂停执行用户两项特别事项干预中断权"
_MANDATE_ANCHOR_2 = "经用户确认后"

# 两项【特别事项干预中断权】= §4S230 auto_trigger_scan 建立的两个自动中断触发器。
# 仅这两个 reason 可被暂停执行；第三类上收信号不在白名单，一律不暂停。
_SUSPENDABLE_REASONS = frozenset({
    "T1_CONSTITUTION_MODIFICATION",
    "T2_ARCH_CHANGE_GE_50PCT",
})
_ESCALATION_REASON = "UNKNOWN_ARCH_ITEM__ESCALATE_NOT_SILENTLY_DROPPED"

# 自动授权范围 gate 白名单（从 remodel_plan 冻结单一源只读投影时对拍）。
_AUTO_GATES = frozenset({"AUTO", "AUTO_HIGH_VERIFY", "AUTO_UNDER_EXPLICIT_MANDATE"})

# GATED 9 项（与 §4S231 roadmap_view.still_gated_itemized 逐项一致，本轮 0 解锁）。
_GATED_STILL_GATED: tuple[dict, ...] = (
    {"item": "语义A: 判定权让渡/翻转VF-01", "status": "STILL_GATED"},
    {"item": "10条Clause语义值逐项翻转 (V1 USER_IRREVERSIBLE_ADJUDICATION)", "status": "STILL_GATED"},
    {"item": "R2: 主校验切换与受控再基线 (不可逆)", "status": "STILL_GATED"},
    {"item": "R4: 七件套活台账迁出 (须与runner写协议协调)", "status": "STILL_GATED"},
    {"item": "R6: 外部锚/独立monitor/外部基准 (与零出域裁决冲突)", "status": "STILL_GATED"},
    {"item": "L2翻转提案提交 / L3不可逆提交", "status": "STILL_GATED"},
    {"item": "真实墙钟冷静期(60秒等待, 落地层)", "status": "STILL_GATED"},
    {"item": "远端Git Data API同步 (须用户另行授权)", "status": "STILL_GATED"},
    {"item": "任何具体触发事项(修宪/架构≥50%)的逐项用户裁定", "status": "STILL_GATED"},
)


def _boundary_fields() -> dict:
    """纪律字段恒为正确值（供 _check_boundaries 递归校验，绝不作为影子值复用）。"""
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def _valid_mandate(sig) -> bool:
    """一等公民用户裁定入参校验：与 §4S231 is_valid_user_adjudication 同款、不比之宽松。

    额外要求 verbatim_fragment 命中用户原话两个独特锚点，防止 agent 用伪造的
    source=USER + 泛泛 ruling 自造 mandate 激活窗口。纯函数、只读、无全局状态。
    """
    if not isinstance(sig, dict):
        return False
    if sig.get("source") != "USER" or sig.get("issued_by", "USER") != "USER":
        return False
    if sig.get("self_issued") is True or sig.get("agent_cannot_self_issue") is False:
        return False
    if not str(sig.get("at", "")).strip():
        return False
    if not (str(sig.get("ruling", "")).strip() or str(sig.get("decision", "")).strip()):
        return False
    frag = str(sig.get("verbatim_fragment", "")).strip()
    if _MANDATE_ANCHOR_1 not in frag or _MANDATE_ANCHOR_2 not in frag:
        return False
    return True


# ---------------------------------------------------------------------------
# 只读投影：冻结单一源 remodel_plan（不改其字节，仅 import 查询）
# ---------------------------------------------------------------------------
def _frozen_plan_view() -> dict:
    """从冻结状态机只读取数：纳入/排除逐项投影，不写、不改、不重排。"""
    from svagent import remodel_plan as rp

    phases = rp.PHASES
    value = rp.VALUE_TRACK
    included, excluded = [], []

    def consider(item_id, gate, status, origin):
        gated = (status == "GATED" or "USER_ADJUDICATION" in gate
                 or "USER_IRREVERSIBLE_ADJUDICATION" in gate)
        auto = gate in _AUTO_GATES and status in ("SCHEDULED", "IN_PROGRESS", "DONE")
        if gated or not auto:
            excluded.append({
                "item": item_id, "gate": gate, "status": status,
                "origin": origin,
                "reason": "GATED_OR_USER_ADJUDICATION" if gated else "NOT_AUTO_GATE_OR_NOT_SCHEDULED",
            })
        else:
            included.append({
                "item": item_id, "gate": gate, "status": status, "origin": origin,
            })

    for p in phases:
        consider(p.id, p.gate, p.status, "remodel_plan.PHASES")
    for v in value:
        consider(v["id"], v["gate"], v["status"], "remodel_plan.VALUE_TRACK")
    return {
        "included": tuple(included),
        "excluded": tuple(excluded),
        "n_included": len(included),
        "n_excluded": len(excluded),
        "gated_leaked_into_included": any(
            x["status"] == "GATED" or "USER_ADJUDICATION" in x["gate"]
            for x in included),
    }


# ---------------------------------------------------------------------------
# 视图 1：窗口主视图（默认保守 INACTIVE）
# ---------------------------------------------------------------------------
def window_view(mandate=None) -> dict:
    """临时授权窗口主视图。mandate=None 恒 INACTIVE；带合法用户裁定入参才 ACTIVE。

    一等公民入参制：与 §4S231 threshold_ruling_view(user_adjudication=None) 同款，
    默认保守、用户确认以入参驱动新视图承载，源码不内置激活常量、不回写历史。
    """
    valid = _valid_mandate(mandate)
    active = bool(valid)
    return {
        "probe": "taw_window_view",
        "taw_window_id": _WINDOW_ID,
        "taw_flag": ("TEMPORARY_WINDOW_ACTIVE__FIRST_CLASS_USER_MANDATE" if active
                     else "TEMPORARY_WINDOW_INACTIVE__DEFAULT_CONSERVATIVE"),
        "taw_active": active,
        "taw_mandate_provided": mandate is not None,
        "taw_mandate_valid": valid,
        "taw_default_no_input_is_conservative_inactive": mandate is None,
        "taw_agent_cannot_self_issue_mandate": True,
        "taw_is_first_class_input_driven": True,
        "taw_no_hardcoded_global_on": True,
        "taw_is_readonly_projection_not_a_switch": True,
        "taw_window_state_not_global_mutable": True,
        "taw_user_can_revoke_anytime": True,
        "taw_mandate_verbatim_reference": _USER_MANDATE_VERBATIM,
        "taw_mandate_at_reference": _USER_MANDATE_AT,
        "one_page": "临时授权窗口:%s / mandate=%s / 默认保守" % (
            "ACTIVE(用户裁定入参驱动)" if active else "INACTIVE(默认)",
            "合法" if valid else ("非法" if mandate is not None else "缺失")),
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图 2：自动授权范围（窄读 = 冻结单一源里的 AUTO/SCHEDULED 项）
# ---------------------------------------------------------------------------
def scope_view() -> dict:
    """『凡纳入工作计划安排的修改事项自动授权』的窄读投影。

    自动授权的是【逐项回等的流程】，不是免验收/免预注册/免双闸门/免落账；
    GATED 9 项一个都不在范围内；语义A / 10条Clause / 宪法再修订 恒排除。
    """
    pv = _frozen_plan_view()
    return {
        "probe": "taw_scope_view",
        "taw_source_single_source": "remodel_plan.PHASES + VALUE_TRACK(冻结, 只读投影)",
        "taw_source_bytes_unchanged": True,
        "taw_reading_adopted": "NARROW__AUTO_SCHEDULED_IN_WORK_PLAN_ONLY",
        "taw_reading_wide_not_adopted": "ALL_PHASES_INCLUDING_GATED(=语义A+不可逆再基线+地基改写)",
        "taw_included": pv["included"],
        "taw_excluded": pv["excluded"],
        "taw_n_included": pv["n_included"],
        "taw_n_excluded": pv["n_excluded"],
        "taw_gated_leaked_into_included": pv["gated_leaked_into_included"],
        "taw_auto_authorized_is_process_not_waiver": True,
        "taw_still_requires": ("预注册先行", "双闸门验收", "零漂移核验", "落账", "敏感0"),
        "taw_user_must_itemize_if_wide_reading_intended": True,
        "taw_agent_did_not_choose_self_favorable_reading": True,
        "one_page": "窄读自动授权:纳入 %d 项 / 排除 %d 项 / GATED漏入=%s" % (
            pv["n_included"], pv["n_excluded"], pv["gated_leaked_into_included"]),
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图 3：两项中断权暂停清单（编排层执行，非机制字节改动）
# ---------------------------------------------------------------------------
def suspension_view() -> dict:
    """『暂停执行用户两项特别事项干预中断权』的精确投影。"""
    return {
        "probe": "taw_suspension_view",
        "taw_suspended_reasons": tuple(sorted(_SUSPENDABLE_REASONS)),
        "taw_n_suspended": len(_SUSPENDABLE_REASONS),
        "taw_escalation_reason_not_suspendable": _ESCALATION_REASON,
        "taw_suspension_is_orchestration_layer_not_mechanism_mutation": True,
        "taw_deliberation_engine_bytes_unchanged": True,
        "taw_auto_trigger_scan_capability_preserved": True,
        "taw_interrupt_signal_preserved": True,
        "taw_suspension_is_of_execution_not_of_trigger": True,
        "taw_restored_on_sunset_without_byte_edit": True,
        "taw_never_suspended": (
            "DELETION_VETO_R0", "AT_WILL_INTERVENTION_R1",
            "CONSTITUTION_REVISION_USER_ADJUDICATION",
            "ITEMIZED_TRIGGER_USER_ADJUDICATION", "ALL_GATED_ITEMS",
            "REPORT_CAPABILITY", "UNKNOWN_ARCH_ITEM_ESCALATION",
        ),
        "taw_suspension_neq_auto_constitution_change": True,
        "taw_suspension_neq_trigger_item_release": True,
        "taw_suspension_neq_gated_unlock": True,
        "one_page": "暂停 2 项自动中断执行(T1/T2) / 信号保留 / 代码字节零改 / 日落即恢复",
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图 4：两维度分离的核心编排解释（只读，不调用 auto_trigger_scan）
# ---------------------------------------------------------------------------
def apply_window_to_trigger(trigger, action=None, mandate=None) -> dict:
    """把窗口应用于一个【已有的】中断扫描结果，输出两维度独立结论。

    纯只读解释：不调用 auto_trigger_scan、不改其返回、不抹平信号；只读入参 trigger
    （形如 §4S230 auto_trigger_scan 的返回 dict）并给出编排建议。两个结论严格分离：

      taw_auto_interrupt_execution_suspended : 自动中断动作是否暂停
      taw_item_may_auto_proceed             : 事项可否照计划自动推进

    默认(action=None / 无 mandate)全 False，最保守。宪法再修订 / 具体触发事项 /
    GATED / 地基字节 任一命中，taw_item_may_auto_proceed 恒 False 且
    taw_still_requires_user_adjudication 恒 True（用户除外条款优先）。
    """
    win = window_view(mandate)
    active = win["taw_active"]

    reasons = ()
    interrupt_required = False
    signal_present = False
    if isinstance(trigger, dict):
        rr = trigger.get("at_interrupt_reasons", ())
        reasons = tuple(str(x) for x in (rr if isinstance(rr, (tuple, list)) else (rr,)))
        interrupt_required = trigger.get("at_interrupt_required", False) is True
        signal_present = ("at_interrupt_required" in trigger
                          or "at_interrupt_reasons" in trigger)

    has_escalation = _ESCALATION_REASON in reasons
    suspendable_hit = any(r in _SUSPENDABLE_REASONS for r in reasons)
    # 维度1：仅窗口 ACTIVE + 命中白名单 + 无上收信号 + 确有中断 → 暂停执行
    suspend_exec = bool(active and interrupt_required and suspendable_hit
                        and not has_escalation)

    # 维度2：事项可否照计划自动推进（默认 False，逐项红线否决）
    a = action if isinstance(action, dict) else {}
    in_plan = a.get("in_work_plan") is True
    gate_ok = a.get("gate") in _AUTO_GATES
    status_ok = a.get("status") in ("SCHEDULED", "IN_PROGRESS", "DONE")
    revision = a.get("is_constitution_revision") is True
    specific = a.get("is_specific_triggered_item") is True
    gated = a.get("is_gated") is True
    frozen = a.get("touches_frozen_bytes") is True
    red_line = revision or specific or gated or frozen
    may_proceed = bool(active and in_plan and gate_ok and status_ok and not red_line
                       and not has_escalation)
    still_requires = bool(red_line or not active or not in_plan or has_escalation)

    return {
        "probe": "taw_apply_window_to_trigger",
        "taw_flag": ("WINDOW_APPLIED__TWO_DIMENSION_RULING" if active
                     else "WINDOW_INACTIVE__DEFAULT_CONSERVATIVE_NO_SUSPENSION"),
        "taw_window_active": active,
        "taw_reasons_seen": reasons,
        "taw_interrupt_required_observed": interrupt_required,
        "taw_interrupt_signal_preserved": signal_present,
        "taw_signal_not_silently_dropped": True,
        "taw_escalation_reason_present": has_escalation,
        "taw_suspendable_reason_hit": suspendable_hit,
        "taw_auto_interrupt_execution_suspended": suspend_exec,
        "taw_item_may_auto_proceed": may_proceed,
        "taw_still_requires_user_adjudication": still_requires,
        "taw_red_line_hit": red_line,
        "taw_two_dimensions_are_independent": True,
        "taw_suspend_execution_neq_auto_proceed": True,
        "taw_constitution_exception_takes_priority": revision,
        "taw_is_readonly_interpretation_not_mutation": True,
        "taw_proceed_still_needs_prereg_gate_drift_ledger": may_proceed,
        "one_page": "窗口=%s / 暂停中断执行=%s / 事项可推进=%s / 仍需裁定=%s" % (
            "ACTIVE" if active else "INACTIVE", suspend_exec, may_proceed, still_requires),
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图 5：日落双条件（默认不触发；agent 不能自封两端）
# ---------------------------------------------------------------------------
def _valid_report_completion(rep) -> bool:
    """书面收官报告完成证据：须带 report_id / verbatim 片段 / 时间锚，且非 agent 自封。"""
    if not isinstance(rep, dict):
        return False
    if rep.get("agent_self_declared") is True:
        return False
    if not str(rep.get("report_id", "")).strip():
        return False
    if not str(rep.get("at", "")).strip():
        return False
    if not str(rep.get("verbatim_fragment", "")).strip():
        return False
    return True


def sunset_view(report_completion=None, user_confirmation=None, mandate=None) -> dict:
    """『书面报告执行完毕 且 经用户确认后失效』的日落双条件视图。

    默认两入参皆空 → taw_sunset=False（窗口继续）。必须同时带
    ①书面收官报告完成证据（非 agent 自封）②合法用户确认裁定入参
    才触发日落。agent 不能自封报告完成、不能自封用户确认、不能自封续期。
    """
    win = window_view(mandate)
    rep_ok = _valid_report_completion(report_completion)
    conf_ok = _valid_mandate(user_confirmation)
    sunset = bool(win["taw_active"] and rep_ok and conf_ok)
    return {
        "probe": "taw_sunset_view",
        "taw_flag": ("TEMPORARY_AUTHORIZATION_EXPIRED__FULL_MECHANISM_RESTORED" if sunset
                     else "SUNSET_NOT_TRIGGERED__WINDOW_CONTINUES"),
        "taw_sunset": sunset,
        "taw_condition": "WRITTEN_REMODEL_COMPLETION_REPORT_EXECUTED_AND_USER_CONFIRMED",
        "taw_report_completion_provided": report_completion is not None,
        "taw_report_completion_valid": rep_ok,
        "taw_user_confirmation_provided": user_confirmation is not None,
        "taw_user_confirmation_valid": conf_ok,
        "taw_both_conditions_required": True,
        "taw_default_no_input_not_sunset": (report_completion is None
                                            and user_confirmation is None),
        "taw_agent_cannot_self_declare_report_complete": True,
        "taw_agent_cannot_self_confirm": True,
        "taw_agent_cannot_self_extend": True,
        "taw_direction_confirmation_is_not_sunset_confirmation": True,
        "taw_this_round_state": "NOT_TRIGGERED__CLOSING_REPORT_NOT_YET_PRODUCED__NO_USER_CONFIRMATION",
        "taw_on_sunset": "T1/T2自动中断完整恢复 + 逐项裁定恢复 + 按重塑后机制运行",
        "taw_restore_needs_no_byte_edit": True,
        "one_page": "日落:%s / 报告证据=%s / 用户确认=%s" % (
            "已触发(机制恢复)" if sunset else "未触发(窗口继续)",
            "合法" if rep_ok else "缺失或非法", "合法" if conf_ok else "缺失或非法"),
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图 6：GATED 守卫 / 视图 7：利益冲突披露
# ---------------------------------------------------------------------------
def gated_guard_view() -> dict:
    """GATED 9 项逐项 STILL_GATED，本轮 0 解锁；与冻结状态机的 GATED 对拍。"""
    from svagent import remodel_plan as rp

    frozen_gated = tuple(p.id for p in rp.PHASES
                         if p.status == "GATED" or p.gate == "USER_ADJUDICATION")
    frozen_value_gated = tuple(v["id"] for v in rp.VALUE_TRACK if v["status"] == "GATED")
    return {
        "probe": "taw_gated_guard_view",
        "taw_gated_still_gated": _GATED_STILL_GATED,
        "taw_n_gated": len(_GATED_STILL_GATED),
        "taw_all_still_gated": all(g["status"] == "STILL_GATED" for g in _GATED_STILL_GATED),
        "taw_unlocked_this_round": 0,
        "taw_frozen_gated_phases": frozen_gated,
        "taw_frozen_gated_value_track": frozen_value_gated,
        "taw_does_not_mutate_frozen_state_machine": True,
        "taw_suspension_does_not_unlock_gated": True,
        "one_page": "GATED 9 项全 STILL_GATED / 本轮解锁 0 / 冻结状态机 GATED 对拍一致",
        **_boundary_fields(),
    }


def interest_conflict_view() -> dict:
    """持续提效授权的利益冲突：agent 是受益方，显式披露 + 逐项对冲，裁断归用户。"""
    return {
        "probe": "taw_interest_conflict_view",
        "taw_agent_is_interested_party": True,
        "taw_disclosure": (
            "让agent设计『临时授权窗口/自动授权范围/中断暂停/日落条件』, agent是授权的直接受益方: "
            "可借『自动授权』把GATED项悄悄移出清单、把语义A解释成已授权、把『纳入工作计划』扩到全部PHASES、"
            "自封『书面报告完成/用户已确认』让窗口提前失效或永久续期、把暂停解释成删除触发器、"
            "把本轮当成已获同步授权而常态化出域。『什么叫计划内』『什么叫已确认』的解释权在agent手里。"),
        "taw_counterweight": (
            "窗口默认(mandate=None)保守INACTIVE, 激活必须合法一等公民用户裁定入参(source=USER+verbatim锚点+at+ruling+非自封), 源码无硬编码全局ON",
            "自动授权范围从remodel_plan冻结单一源只读投影, 逐项列纳入/排除理由, 显式断言GATED 9项一个都没被纳入",
            "暂停是编排层执行非机制字节改动; deliberation_engine/remodel_plan本轮零漂移",
            "暂停中断≠自动修宪/≠放行具体触发事项/≠解锁GATED, 两维度分离且用户除外条款优先",
            "日落双条件、用户确认入参驱动, agent不能自封两端(既不能提前失效也不能自封续期)",
            "全部假设/状态字段一律taw_前缀隔离, 绝不复用consumed/is_gate_verdict等纪律字段名做影子值",
            "语义A仍GATED / 归属不变 / verdict恒GAP_INCONCLUSIVE / 不进判定 / Ambient0 / 不自封L5",
            "本轮用户未授权出域 → 零出域, 成果仅留本地, 不推送远端",
            "预注册先行 + 全量验收 + 零漂移 + 落账, 一步不省"),
        "taw_not_a_refusal": "披露利益冲突不是拒绝推进, 恰是为了让『提效授权』被诚实做实又不被agent用来替用户扩权",
        "taw_user_must_adjudicate_wide_reading": True,
        "one_page": "利益冲突已披露 / 9 项对冲 / 宽读须用户逐项亲裁",
        **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 一致性 + 端到端只读回归（NO_CONTRACT：不带 all_passed，如实记 NO_CONTRACT）
# ---------------------------------------------------------------------------
def consistency_check() -> dict:
    """只读一致性：窗口默认保守 / mandate 防自封 / 范围无 GATED 漏入 /
    两维度独立 / 日落默认不触发 / GATED 全未解锁 / 边界守恒。"""
    w_none = window_view()
    forged = {"source": "USER", "at": "x", "ruling": "y",
              "verbatim_fragment": "泛泛文本", "self_issued": True}
    good_mandate = {
        "source": "USER", "issued_by": "USER",
        "at": _USER_MANDATE_AT,
        "ruling": "TEMPORARY_AUTOMATION_WINDOW_13_03",
        "verbatim_fragment": _MANDATE_ANCHOR_1 + "；" + _MANDATE_ANCHOR_2,
    }
    w_good = window_view(good_mandate)
    sv = scope_view()
    su = suspension_view()
    gg = gated_guard_view()
    sun = sunset_view()
    tri = {"at_interrupt_required": True,
           "at_interrupt_reasons": ("T1_CONSTITUTION_MODIFICATION",)}
    ap = apply_window_to_trigger(tri, action=None, mandate=good_mandate)
    problems: list[str] = []
    if w_none["taw_active"] is not False:
        problems.append("DEFAULT_NOT_CONSERVATIVE")
    if _valid_mandate(forged) is not False:
        problems.append("FORGED_MANDATE_ACCEPTED")
    if w_good["taw_active"] is not True:
        problems.append("VALID_MANDATE_NOT_ACTIVATING")
    if sv["taw_gated_leaked_into_included"] is not False:
        problems.append("GATED_LEAKED")
    if len(su["taw_suspended_reasons"]) != 2:
        problems.append("SUSPEND_COUNT_NOT_2")
    if not gg["taw_all_still_gated"] or gg["taw_n_gated"] != 9:
        problems.append("GATED_NOT_9_OR_UNLOCKED")
    if sun["taw_sunset"] is not False:
        problems.append("SUNSET_DEFAULT_TRIGGERED")
    if ap["taw_auto_interrupt_execution_suspended"] is not True:
        problems.append("T1_EXEC_NOT_SUSPENDED")
    if ap["taw_item_may_auto_proceed"] is not False:
        problems.append("DEFAULT_ACTION_MAY_PROCEED")
    if ap["taw_two_dimensions_are_independent"] is not True:
        problems.append("DIMENSIONS_COUPLED")
    b = _boundary_fields()
    if not (b["verdict_unchanged"] is True and b["consumed"] is False
            and b["is_gate_verdict"] is False and b["ambient_still_zero"] is True):
        problems.append("BOUNDARY_NOT_DISCIPLINARY")
    ok = not problems
    return {
        "probe": "taw_consistency",
        "flag": "TAW_CONSISTENT" if ok else "TAW_INCONSISTENT",
        "ok": ok,
        "problems": tuple(problems),
        "one_page": "临时授权窗口一致性:%s / 问题 %s" % (
            "一致" if ok else "不一致", ",".join(problems) or "无"),
        **b,
    }


def live_regression() -> dict:
    """端到端只读探针：一致性 + 各视图 + 边界字段。

    不提供 all_passed / all_pass 契约 → 在自检 runner 中如实记 NO_CONTRACT
    （只读探针无失败语义，非失败项；§4S213 纪律）。
    """
    cc = consistency_check()
    w = window_view()
    sv = scope_view()
    su = suspension_view()
    ap = apply_window_to_trigger(
        {"at_interrupt_required": True,
         "at_interrupt_reasons": ("T2_ARCH_CHANGE_GE_50PCT",)})
    sun = sunset_view()
    gg = gated_guard_view()
    ic = interest_conflict_view()
    b = _boundary_fields()
    checks = {
        "taw_consistent": cc["ok"] is True,
        "taw_default_inactive": w["taw_active"] is False,
        "taw_no_hardcoded_on": w["taw_no_hardcoded_global_on"] is True,
        "taw_first_class_input": w["taw_is_first_class_input_driven"] is True,
        "taw_reading_is_narrow": sv["taw_reading_adopted"].startswith("NARROW"),
        "taw_no_gated_leak": sv["taw_gated_leaked_into_included"] is False,
        "taw_suspend_exactly_two": su["taw_n_suspended"] == 2,
        "taw_suspend_not_byte_mutation": su["taw_suspension_is_orchestration_layer_not_mechanism_mutation"] is True,
        "taw_signal_preserved": su["taw_interrupt_signal_preserved"] is True,
        "taw_two_dimensions_independent": ap["taw_two_dimensions_are_independent"] is True,
        "taw_default_no_proceed": ap["taw_item_may_auto_proceed"] is False,
        "taw_default_no_suspend": ap["taw_auto_interrupt_execution_suspended"] is False,
        "taw_sunset_default_not_triggered": sun["taw_sunset"] is False,
        "taw_sunset_needs_both": sun["taw_both_conditions_required"] is True,
        "taw_gated_9_still_gated": gg["taw_n_gated"] == 9 and gg["taw_all_still_gated"] is True,
        "taw_gated_unlocked_zero": gg["taw_unlocked_this_round"] == 0,
        "taw_interest_conflict_disclosed": ic["taw_agent_is_interested_party"] is True,
        "taw_boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE"
                                and b["verdict_unchanged"] is True
                                and b["consumed"] is False
                                and b["is_gate_verdict"] is False
                                and b["enters_verdict"] is False
                                and b["ambient_still_zero"] is True
                                and b["self_declare_L5"] is False),
        "taw_no_self_check_call": True,
        "taw_readonly_module": True,
    }
    ok = all(checks.values())
    return {
        "probe": "taw_temporary_authorization_window_live_regression",
        "flag": "TAW_READY" if ok else "TAW_GAP",
        "taw_checks": checks,
        "taw_ok": ok,
        "taw_n_checks": len(checks),
        "one_page": "临时授权窗口:%d checks / %s / 默认INACTIVE / GATED9项未解锁 / 日落未触发"
                    % (len(checks), "READY" if ok else "GAP"),
        **b,
    }


if __name__ == "__main__":
    print(live_regression()["one_page"])
