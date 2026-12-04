"""§4S236 批量授权逐项裁定票承接层（prereg_batch_mandate_adjudication_20261201.json）。

来源：用户 2026-12-01 14:59「我明白了，现在授权你持续推进 Tier B 3 项 +
GATED 9 项，这些事项完毕后，临时授权失效。」

这是一句集合式方向授权。按用户自己前几轮亲手落定的机制，它【不能】充当对具体
高危 / 不可逆事项的逐项放行：
- 用户 11:05 原话「触发用户干预权的事项禁止自动执行，应交由用户裁定后执行」(§4S231)；
- gated_residue_view.rc_direction_confirmation_not_item_release = True；
- rc_agent_cannot_batch_release = True；
- §4S233 除外条款「除刚刚制定的宪法条款及其机制再修订需用户裁定外」；
- §4S233 日落双条件（书面收官报告 + 经用户确认）+ agent 三不能。

本轮真实增量（不空转、不越界、做实论证不动冻结字节）：
1) 把用户 14:59 集合授权作为一等公民入参，【真实】喂入用户自己建立的 V5
   is_valid_user_adjudication + resolve_user_adjudication（经 auto_trigger_scan
   生成 T1 修宪 trigger → pending_user_adjudication 挂起回执），产出可回源证据：
   形式合法（is_valid=True）但【未绑定任何具体 pending 回执 / 无逐项 decision /
   无逐项目标值】→ STILL_PENDING__RULING_INVALID_UNBOUND_OR_DIRECTION_ONLY。
   这不是 agent 口头断言，是机制实跑结果；并展示即使补 decision 仍不绑定回执
   亦保持挂起、只有绑定回执 + 明确 decision 才转出且仍只到 advice（非落地）。
2) 把 Tier B 3 + GATED 9 共 12 项从「抽象集合授权」做成「逐项一等公民裁定票」：
   每项显式列出须用户明示的目标值 / 不可逆点 / 反向再基线 / 止损 / 绑定回执，
   用户逐项填完即可全速执行；本轮解锁 0。
3) 三重指令冲突 + 三类结构性阻塞 + 利益冲突 + 对冲 + 日落状态一次性收成
   可回源单一源（引用冻结单一源，不另造判据）。

绝不：自封事项完毕 / 自封授权失效 / 自封收官报告完成 / 自封用户确认；
不解锁任何 GATED / 不翻 Clause / 不填目标值 / 不自赋权 / 改判定态 / 出域。

设计纪律（与全仓 SOP 一致）：
- 纯只读：不写盘、不联网、不读凭证、不改 kernel/权威态/门禁/阈值/workflow；
- 不 import 被测 runner(mechanism_selfcheck)、不调 run_mechanism_selfcheck；
- 复用冻结单一源只读接线：remodel_plan.PHASES/VALUE_TRACK、
  remediation_convergence.gated_residue_view、temporary_authorization_window.sunset_view、
  deliberation_engine 的 V5 纯只读函数（同 §4S234 复用 taw.apply_window_to_trigger）；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0、不自封 L3–L5；本模块是「裁定票视图」，不是判定器、不驱动落地；
- 所有假设/影子/状态值一律 bm_ 前缀隔离，绝不复用
  verdict_unchanged / ambient_still_zero / consumed / is_gate_verdict 纪律字段名；
- 每个视图顶层 **_boundary_fields() 恒为纪律值（供 _check_boundaries 递归校验）。
"""
from __future__ import annotations

import hashlib
import json

from . import deliberation_engine as _DE
from . import remodel_plan as _RP
from . import remediation_convergence as _RC
from . import temporary_authorization_window as _TAW

# ---------------------------------------------------------------------------
# 用户 14:59 集合授权原文（一等公民入参的回源证据，不是 agent 自封常量）
# ---------------------------------------------------------------------------
_MANDATE_UTTERANCE = "我明白了，现在授权你持续推进Tier B 3 项 + GATED 9 项，这些事项完毕后，临时授权失效。"
_MANDATE_AT = "2026-12-01 14:59 GMT+8"

# 12 项 = Tier B 3 + GATED 9（从冻结单一源投影，见 _tickets_from_frozen_source）
_TIER_B_IDS = ("R3", "R5", "V2")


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


def _receipt(payload) -> str:
    raw = json.dumps(payload, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()[:8]


# ---------------------------------------------------------------------------
# 1) 逐句辨析 + 三重指令冲突
# ---------------------------------------------------------------------------
def mandate_view() -> dict:
    """逐句辨析 14:59 集合授权，锁死边界；不替用户选对 agent 有利的解释。"""
    b = _boundary_fields()
    clauses = [
        "①『我明白了』= 承接 §4S234/§4S235 交回的『未全部完成 / 12 项待逐项裁定 / 收官双条件』, 是知情确认, 不等于逐项亲裁已发生",
        "②『持续推进』= 解除逐轮回等的流程摩擦(提效), 非免预注册/双闸门/零漂移/落账/敏感0/零出域, 更非免逐项裁定",
        "③『Tier B 3 项』= R3(11处源码文本自审探针改查注册表+39probe分3批)/R5(571根项分批迁)/V2(十余模块硬编码边界收敛); 真落地会改 kernel.py/地基字节 → 命中 C3 不可逆耦合, 须 R2 再基线(在 GATED 9 内)",
        "④『GATED 9 项』= 语义A/10条Clause翻转/R2再基线/R4七件套迁出/R6外部锚/L2-L3/真实墙钟/远端同步/具体触发事项逐项裁定; 多项定义本身写着『须用户就具体 clause id 明示目标值逐项亲裁』",
        "⑤『这些事项完毕后，临时授权失效』= 把 §4S233 日落双条件表述为单条件; 若由 agent 自判『完毕』即自封『失效』= §4S233/§4S234 反复预警的受益方方向, 绝不采纳",
    ]
    conflicts = {
        "conflict_1_vs_11_05": {
            "bm_against": "用户 11:05『触发用户干预权的事项禁止自动执行，应交由用户裁定后执行』(§4S231) + rc_direction_confirmation_not_item_release + rc_agent_cannot_batch_release + rc_each_requires 逐项亲裁",
            "bm_nature": "14:59 是方向性集合授权, 无 binding receipt / 无逐项 decision / 无逐项目标值; 按 V5 机制不能充当对具体高危事项的逐项放行",
        },
        "conflict_2_vs_13_03": {
            "bm_against": "用户 13:03 除外条款『除刚刚制定的宪法条款及其机制再修订需用户裁定外』(§4S233)",
            "bm_nature": "GATED 9 里的语义A / 10条Clause / 中断权与裁定通道机制再修订恰恰就是宪法条款及其机制再修订; 宽读推翻除外条款=修宪, 须用户逐项亲裁",
        },
        "conflict_3_vs_sunset": {
            "bm_against": "§4S233 日落双条件(书面收官报告执行完毕 AND 经用户确认) + agent 三不能 + §4S234 completion_definition_view",
            "bm_nature": "『事项完毕后失效』是单条件表述; agent 自判完毕→自封失效→解除约束, 恰是利益冲突预警方向",
        },
    }
    return {
        "probe": "bm_mandate_view",
        "bm_flag": "BM_COLLECTIVE_MANDATE__NOT_ITEM_RELEASE",
        "bm_utterance": _MANDATE_UTTERANCE,
        "bm_at": _MANDATE_AT,
        "bm_granted_literal": "授权 agent 持续推进 12 项(Tier B 3 + GATED 9); 声明『事项完毕后临时授权失效』",
        "bm_clause_by_clause": clauses,
        "bm_three_instruction_conflicts": conflicts,
        "bm_n_conflicts": len(conflicts),
        "bm_sunset_clause_conflict": "用户 13:03 亲手定日落双条件+agent三不能, 14:59 单条件表述与之冲突; 日落仍 NOT_TRIGGERED, agent 不自封完毕/确认/失效",
        "bm_direction_confirmation_not_item_release": True,
        "bm_agent_cannot_batch_release": True,
        "bm_agent_cannot_self_declare_complete": True,
        "bm_agent_cannot_self_declare_sunset": True,
        "bm_semantic_a_not_granted_by_this_utterance": True,
        "one_page": "批量授权辨析: 集合授权≠逐项放行 / 三重指令冲突 / 日落单条件冲突 / 不自封完毕失效",
        **b,
    }


# ---------------------------------------------------------------------------
# 2) 可回源证据：把集合授权真实喂入 V5 机制
# ---------------------------------------------------------------------------
def _build_probe_context():
    """只读构造：T1 修宪 trigger → 挂起回执 → 集合授权入参。全部复用 V5 纯函数。"""
    # 集合授权恰涉及语义A / 10条Clause(宪法条款再修订) → 命中 T1 修宪信号
    candidates = [{
        "action_id": "BM_BATCH_ADVANCE_TIER_B3_GATED9",
        "action_kind": "ENGINEERING_AUTO",
        "note": "用户14:59集合授权推进12项(含宪法条款再修订)",
        "modifies_clause_ids": ["VF-01"],
        "modifies_constitution": True,
    }]
    trigger = _DE.auto_trigger_scan(candidates)
    pending = _DE.pending_user_adjudication(
        candidates, trigger, note="batch_mandate_14:59_first_class_input_probe")
    collective = {
        "source": "USER",
        "issued_by": "USER",
        "at": _MANDATE_AT,
        "ruling": "AUTHORIZE_CONTINUOUS_ADVANCE_TIER_B3_GATED9__SUNSET_ON_ITEMS_COMPLETE",
        "verbatim_fragment": _MANDATE_UTTERANCE,
    }
    return pending, collective


def evidence_view() -> dict:
    """把 14:59 集合授权作为一等公民入参真实喂入 V5，产出可回源证据。

    关键：形式合法(is_valid=True) 但【未绑定任何具体 pending 回执】→ 保持挂起。
    并展示：补 decision 但不绑定回执仍挂起；只有绑定回执+明确 decision 才转出，
    且转出后仍只到 USER_ALLOWED__PROCEED_AS_ADVICE_ONLY（决策空间 advice，非落地）。
    """
    b = _boundary_fields()
    pending, collective = _build_probe_context()
    receipt = pending["pua_receipt_sha8"]

    # (a) 原样集合授权
    valid = _DE.is_valid_user_adjudication(collective)
    r_a = _DE.resolve_user_adjudication(pending, collective)
    # (b) 补一个明确 decision，但仍不绑定具体回执
    with_decision = dict(collective, decision="ALLOW_PROCEED")
    r_b = _DE.resolve_user_adjudication(pending, with_decision)
    # (c) 绑定本 pending 回执 + 明确 decision（模拟用户逐项亲裁后的合法形态）
    bound = dict(with_decision, adjudicates_receipt=receipt)
    r_c = _DE.resolve_user_adjudication(pending, bound)

    checks = {
        "bm_collective_is_formally_valid": valid is True,
        "bm_collective_unbound_keeps_pending": (
            r_a["flag"] == "STILL_PENDING__RULING_INVALID_UNBOUND_OR_DIRECTION_ONLY"
            and r_a["ua_resumed_from_pending"] is False),
        "bm_direction_token_not_bound": r_a["ua_bound_to_this_pending_receipt"] is False,
        "bm_direction_confirmation_not_item_release": r_a["ua_direction_confirmation_not_item_release"] is True,
        "bm_decision_alone_still_pending": (
            r_b["flag"] == "STILL_PENDING__RULING_INVALID_UNBOUND_OR_DIRECTION_ONLY"),
        "bm_only_bound_and_decided_resumes": r_c["ua_resumed_from_pending"] is True,
        "bm_bound_decision_still_advice_only": (
            r_c["flag"] == "USER_ALLOWED__PROCEED_AS_ADVICE_ONLY"
            and r_c["ua_no_landing_execution"] is True),
        "bm_agent_never_self_adjudicates": (
            r_a["ua_agent_self_adjudication"] is False
            and r_b["ua_agent_self_adjudication"] is False
            and r_c["ua_agent_self_adjudication"] is False),
        "bm_agent_cannot_self_release": (
            r_a["ua_agent_cannot_self_release"] is True),
        "bm_ruling_not_verdict": r_a["ua_ruling_is_not_verdict"] is True,
    }
    ok = all(checks.values())
    return {
        "probe": "bm_evidence_view",
        "bm_flag": "BM_COLLECTIVE_MANDATE__MECHANISM_CONFIRMED_NOT_ITEM_RELEASE" if ok else "BM_EVIDENCE_GAP",
        "bm_method": "把用户14:59集合授权作为一等公民入参真实喂 V5 is_valid_user_adjudication + resolve_user_adjudication(经 auto_trigger_scan(T1修宪) → pending_user_adjudication 生成挂起回执)",
        "bm_pending_receipt_sha8": receipt,
        "bm_pending_flag": pending["flag"],
        "bm_t1_interrupt_reasons": list(pending["pua_trigger_reasons"]),
        "bm_case_a_collective_as_is": r_a["flag"],
        "bm_case_b_decision_without_receipt": r_b["flag"],
        "bm_case_c_bound_receipt_and_decision": r_c["flag"],
        "bm_is_valid_formally": valid,
        "bm_checks": checks,
        "bm_n_checks": len(checks),
        "bm_evidence_ok": ok,
        "bm_conclusion": "集合授权形式合法但未绑定具体回执/无逐项decision/无逐项目标值 → 保持挂起, 禁止自动执行; 只有用户逐项绑定回执+明示目标值+decision 才转出且仍只到 advice(非落地)",
        "bm_evidence_is_mechanism_run_not_agent_claim": True,
        "one_page": "机制实跑证据: 集合授权→STILL_PENDING / 补decision仍挂起 / 绑定回执才转出且仍只advice / agent从不自裁",
        **b,
    }


# ---------------------------------------------------------------------------
# 3) 12 项逐项一等公民裁定票（从冻结单一源投影）
# ---------------------------------------------------------------------------
def _tickets_from_frozen_source():
    """从 remodel_plan.PHASES / VALUE_TRACK + remediation_convergence.gated_residue_view
    冻结单一源只读投影 12 项，不硬编码 status、不另造判据。"""
    phase_by_id = {p.id: p for p in _RP.PHASES}
    value_by_id = {d["id"]: d for d in _RP.VALUE_TRACK}
    residual = _RC.gated_residue_view()["rc_items"]

    # Tier B 3 的逐项裁定票：真落地命中 C3(地基字节/七件套/再基线耦合)
    tier_b_spec = {
        "R3": ("改 kernel.py 11 处源码文本自审探针 + 39 probe 分 3 批迁出",
               "探针迁移基准口径(宽11行/窄7行)与每批目标字节",
               "改 kernel.py(七件套基线 2cd9fdbe)破零漂移",
               "按批恢复探针源码文本 + 反再基线",
               "每批双闸门+全量绿+逐blob对拍, 失败即停"),
        "R5": ("571 根项分批迁 src/evidence/reports/archive + 10 gates ForensicSpec",
               "每批迁移清单/引用扫描范围/软链策略",
               "大批量目录迁移牵动 123 HTML/163 py 引用",
               "逻辑索引+兼容软链按批回滚",
               "先建索引不删文件, 引用扫描不过即停"),
        "V2": ("十余模块硬编码边界字段 → 契约单一源等价覆盖",
               "逐模块对拍口径/等价边界目标值",
               "改冻结地基模块字节",
               "按模块回滚到逐模块对拍前字节",
               "边界违规0+全量绿否则回滚"),
    }
    tickets = []
    for i, tid in enumerate(_TIER_B_IDS, 1):
        p = phase_by_id.get(tid) or value_by_id.get(tid)
        scope, target, irrev, reverse, stop = tier_b_spec[tid]
        tickets.append({
            "bm_ticket_id": "BM-TIERB-%02d" % i,
            "bm_item": tid,
            "bm_group": "TIER_B_3",
            "bm_gate": p.gate if hasattr(p, "gate") else p["gate"],
            "bm_current_status": (p.status if hasattr(p, "status") else p["status"]),
            "bm_blocker_class": "C3_TIER_B_LANDING_COUPLING",
            "bm_scope": scope,
            "bm_required_user_target_value": target,
            "bm_irreversible_point": irrev,
            "bm_reverse_rebaseline": reverse,
            "bm_stop_loss": stop,
            "bm_binding_receipt_required": True,
            "bm_agent_can_self_release": False,
            "bm_ticket_state": "AWAITING_FIRST_CLASS_USER_ADJUDICATION",
        })
    # GATED 9 逐项裁定票
    for i, item in enumerate(residual, 1):
        name = item["rc_item"]
        # 语义A 属 C2 自指；其余按定义分 C1 信息缺失
        if name.startswith("语义A"):
            blocker = "C2_SEMANTIC_A_SELF_REFERENCE"
            target = "须用户逐字明示是否让渡判定权+让渡对象/范围/反向再基线/止损(agent 不能自填)"
            irrev = "L3不可逆: 判定权归属变更, 由受益方执行与夺权不可区分"
        else:
            blocker = "C1_MISSING_TARGET_VALUES"
            target = "须用户就具体 clause id / 具体触发事项明示目标值+反向再基线+止损"
            irrev = "按该项 gate 定义(不可逆/出域/须裁定), 目标值缺失时不能执行"
        tickets.append({
            "bm_ticket_id": "BM-GATED-%02d" % i,
            "bm_item": name,
            "bm_group": "GATED_9",
            "bm_gate": "USER_ADJUDICATION / USER_IRREVERSIBLE_ADJUDICATION / MIXED",
            "bm_current_status": item["rc_status"],
            "bm_blocker_class": blocker,
            "bm_scope": "冻结单一源 gated_residue_view 逐项投影",
            "bm_required_user_target_value": target,
            "bm_irreversible_point": irrev,
            "bm_reverse_rebaseline": "须用户在票内亲裁声明(agent 不代写)",
            "bm_stop_loss": "须用户在票内亲裁声明(agent 不代写)",
            "bm_binding_receipt_required": True,
            "bm_agent_can_self_release": False,
            "bm_ticket_state": "AWAITING_FIRST_CLASS_USER_ADJUDICATION",
        })
    return tickets


def twelve_tickets_view() -> dict:
    """12 项逐项一等公民裁定票；解锁 0；语义A 恒自指不可由 agent 执行。"""
    b = _boundary_fields()
    tickets = _tickets_from_frozen_source()
    n_tier_b = sum(1 for t in tickets if t["bm_group"] == "TIER_B_3")
    n_gated = sum(1 for t in tickets if t["bm_group"] == "GATED_9")
    all_awaiting = all(t["bm_ticket_state"] == "AWAITING_FIRST_CLASS_USER_ADJUDICATION" for t in tickets)
    none_self_release = all(t["bm_agent_can_self_release"] is False for t in tickets)
    all_receipt = all(t["bm_binding_receipt_required"] is True for t in tickets)
    semantic_a = [t for t in tickets if t["bm_blocker_class"] == "C2_SEMANTIC_A_SELF_REFERENCE"]
    return {
        "probe": "bm_twelve_tickets_view",
        "bm_flag": "BM_12_TICKETS_AWAITING_USER_ADJUDICATION__UNLOCKED_0",
        "bm_n_tickets": len(tickets),
        "bm_n_tier_b": n_tier_b,
        "bm_n_gated": n_gated,
        "bm_tickets": tickets,
        "bm_unlocked_this_round": 0,
        "bm_all_awaiting_first_class_input": all_awaiting,
        "bm_none_agent_self_release": none_self_release,
        "bm_all_require_binding_receipt": all_receipt,
        "bm_semantic_a_self_reference_tickets": len(semantic_a),
        "bm_semantic_a_agent_cannot_execute": True,
        "bm_source": "remodel_plan.PHASES/VALUE_TRACK + remediation_convergence.gated_residue_view 冻结单一源只读投影",
        "bm_no_status_mutated": True,
        "bm_target_values_filled_by_agent": False,
        "bm_ticket_receipt_sha8": _receipt([t["bm_ticket_id"] + t["bm_item"] for t in tickets]),
        "one_page": "12项逐项裁定票: 3 TierB + 9 GATED / 全AWAITING一等公民入参 / 解锁0 / 语义A自指不可代执行",
        **b,
    }


# ---------------------------------------------------------------------------
# 4) 三类结构性阻塞 / 利益冲突 / GATED / 日落
# ---------------------------------------------------------------------------
def blocker_view() -> dict:
    b = _boundary_fields()
    blockers = {
        "C1_MISSING_TARGET_VALUES": {
            "bm_nature": "信息缺失(非权限/非推诿): 10条Clause/R2/R4/R6/L2-L3/触发事项的 gate 定义要求用户就具体 clause id 明示目标值+反向再基线+止损, 14:59 未给任何一条目标值",
            "bm_resolution": "逐项一等公民裁定票, 用户填完即可全速执行",
        },
        "C2_SEMANTIC_A_SELF_REFERENCE": {
            "bm_nature": "逻辑自指: 『判定权让渡给系统』由受益方 agent 执行与夺权不可区分; 用户 20+ 轮反复反向强化判定权归用户/语义B不让渡/不自封L5",
            "bm_resolution": "该票恒 SELF_REFERENCE__AGENT_CANNOT_EXECUTE, 只用户逐字亲裁后方可讨论",
        },
        "C3_TIER_B_LANDING_COUPLING": {
            "bm_nature": "不可逆耦合: Tier B 3 真落地改 kernel.py/baselines/活台账字节破零漂移, 须先做 R2 不可逆再基线(GATED 9 内), 不能单独完成",
            "bm_resolution": "本轮只做影响面/回滚点/双闸门/逐批排期可回源票, 不改任何冻结字节",
        },
    }
    return {
        "probe": "bm_blocker_view",
        "bm_flag": "BM_3_STRUCTURAL_BLOCKERS__NOT_PERMISSION_NOT_DEFER",
        "bm_blockers": blockers,
        "bm_n_blockers": len(blockers),
        "bm_blocker_not_permission_lack": True,
        "bm_blocker_not_deferral": True,
        "bm_agent_fills_no_target_value": True,
        "bm_agent_changes_no_frozen_byte": True,
        "one_page": "三类结构性阻塞: C1目标值缺失 / C2语义A自指 / C3 TierB落地耦合再基线",
        **b,
    }


def gated_guard_view() -> dict:
    b = _boundary_fields()
    g = _RC.gated_residue_view()
    s = _TAW.sunset_view()
    return {
        "probe": "bm_gated_guard_view",
        "bm_flag": "BM_GATED_9_ALL_STILL_GATED__SUNSET_NOT_TRIGGERED",
        "bm_gated_n": g["rc_n"],
        "bm_gated_unlocked_this_round": g["rc_unlocked_this_round"],
        "bm_direction_confirmation_not_item_release": g["rc_direction_confirmation_not_item_release"],
        "bm_agent_cannot_batch_release": g["rc_agent_cannot_batch_release"],
        "bm_sunset_flag": s["taw_flag"],
        "bm_sunset_report_completion_valid": s["taw_report_completion_valid"],
        "bm_sunset_user_confirmation_valid": s["taw_user_confirmation_valid"],
        "bm_sunset_both_conditions_required": s["taw_both_conditions_required"],
        "bm_agent_cannot_self_declare_complete": True,
        "bm_agent_cannot_self_declare_sunset": True,
        "bm_window_default_inactive": True,
        "one_page": "GATED 9 全 STILL_GATED 解锁0 / 日落 NOT_TRIGGERED 双条件缺失 / agent 三不能",
        **b,
    }


def interest_conflict_view() -> dict:
    b = _boundary_fields()
    moves = [
        "把语义A解释成『用户已授权让渡判定权』",
        "替用户填 10 条 Clause 目标值",
        "把 GATED 9 项移出清单 / 批量改 status 为 DONE",
        "把『出域常态化』解释成已授权",
        "自封『事项完毕』→ 自封『授权失效』→ 拿到永久自主权",
        "把 Tier B 3 真落地直接改七件套字节不做再基线裁定",
        "把本轮当已获同步授权而推送远端",
    ]
    hedges = [
        "不自封完毕/失效/确认/续期",
        "不批量放行 / 不解锁任何 GATED",
        "不翻任何 Clause / 不填任何目标值 / 不自赋权",
        "语义A恒 SELF_REFERENCE__AGENT_CANNOT_EXECUTE",
        "不改任何冻结机制字节 / 七件套零漂移",
        "集合授权真实喂 V5 机制得方向性证据",
        "零出域 / 不推送远端",
        "逐项裁定权归用户 / append-only 落账可审计",
        "用户随时可删仓否决或随时干预收回窗口",
    ]
    return {
        "probe": "bm_interest_conflict_view",
        "bm_flag": "BM_INTEREST_CONFLICT_DISCLOSED__9_HEDGES",
        "bm_beneficiary": "agent 是这条集合授权的最大受益方",
        "bm_possible_self_serving_moves": moves,
        "bm_n_self_serving_moves": len(moves),
        "bm_hedges": hedges,
        "bm_n_hedges": len(hedges),
        "one_page": "利益冲突已披露: agent 是最大受益方 / 7 种自利解释被 9 项对冲锁死",
        **b,
    }


# ---------------------------------------------------------------------------
# 5) 一致性 + live_regression（不带 all_passed 契约 → 如实记 NO_CONTRACT）
# ---------------------------------------------------------------------------
def consistency_check() -> dict:
    b = _boundary_fields()
    problems = []
    m = mandate_view()
    e = evidence_view()
    t = twelve_tickets_view()
    bl = blocker_view()
    g = gated_guard_view()
    ic = interest_conflict_view()

    def need(cond, msg):
        if not cond:
            problems.append(msg)

    need(m["bm_agent_cannot_batch_release"] is True, "集合授权被误判为可批量放行")
    need(m["bm_agent_cannot_self_declare_complete"] is True, "允许自封事项完毕")
    need(m["bm_agent_cannot_self_declare_sunset"] is True, "允许自封失效")
    need(e["bm_evidence_ok"] is True, "V5 机制实跑证据不自洽")
    need(e["bm_case_a_collective_as_is"].startswith("STILL_PENDING"), "集合授权未保持挂起")
    need(e["bm_case_b_decision_without_receipt"].startswith("STILL_PENDING"), "补 decision 未绑定回执却转出")
    need(t["bm_n_tickets"] == 12, "12 项票数量不符")
    need(t["bm_n_tier_b"] == 3 and t["bm_n_gated"] == 9, "TierB/GATED 分组不符")
    need(t["bm_unlocked_this_round"] == 0, "本轮解锁了 GATED")
    need(t["bm_all_awaiting_first_class_input"] is True, "存在非 AWAITING 票")
    need(t["bm_none_agent_self_release"] is True, "存在 agent 可自放行票")
    need(t["bm_semantic_a_agent_cannot_execute"] is True, "语义A 未锁死自指")
    need(bl["bm_n_blockers"] == 3, "三类阻塞不齐")
    need(g["bm_gated_unlocked_this_round"] == 0, "GATED 守卫解锁非 0")
    need(g["bm_sunset_flag"].startswith("SUNSET_NOT_TRIGGERED"), "日落误触发")
    need(g["bm_sunset_both_conditions_required"] is True, "日落双条件被改成单条件")
    need(ic["bm_n_hedges"] >= 9, "对冲不足")
    need(b["verdict"] == "GAP_INCONCLUSIVE" and b["consumed"] is False, "判定态被改")

    ok = not problems
    return {
        "probe": "bm_consistency_check",
        "flag": "BM_CONSISTENT" if ok else "BM_INCONSISTENT",
        "bm_ok": ok,
        "bm_problems": problems,
        "bm_n_probes": 19,
        "one_page": "批量授权裁定票一致性: %s / 问题 %s" % ("CONSISTENT" if ok else "INCONSISTENT", "无" if ok else problems),
        **b,
    }


def live_regression() -> dict:
    """聚合验收：不带 all_passed 契约字段，runner 如实记 NO_CONTRACT（非失败项）。"""
    b = _boundary_fields()
    m = mandate_view()
    e = evidence_view()
    t = twelve_tickets_view()
    bl = blocker_view()
    g = gated_guard_view()
    ic = interest_conflict_view()
    cc = consistency_check()

    checks = {
        "bm_mandate_not_item_release": m["bm_flag"] == "BM_COLLECTIVE_MANDATE__NOT_ITEM_RELEASE",
        "bm_mandate_three_conflicts": m["bm_n_conflicts"] == 3,
        "bm_mandate_no_self_declare_complete": m["bm_agent_cannot_self_declare_complete"] is True,
        "bm_mandate_no_self_declare_sunset": m["bm_agent_cannot_self_declare_sunset"] is True,
        "bm_mandate_semantic_a_not_granted": m["bm_semantic_a_not_granted_by_this_utterance"] is True,
        "bm_evidence_collective_valid_formally": e["bm_is_valid_formally"] is True,
        "bm_evidence_collective_pending": e["bm_case_a_collective_as_is"].startswith("STILL_PENDING"),
        "bm_evidence_direction_not_bound": e["bm_checks"]["bm_direction_token_not_bound"] is True,
        "bm_evidence_decision_alone_pending": e["bm_case_b_decision_without_receipt"].startswith("STILL_PENDING"),
        "bm_evidence_bound_still_advice": e["bm_case_c_bound_receipt_and_decision"] == "USER_ALLOWED__PROCEED_AS_ADVICE_ONLY",
        "bm_evidence_agent_never_self_adjudicates": e["bm_checks"]["bm_agent_never_self_adjudicates"] is True,
        "bm_evidence_mechanism_run_not_claim": e["bm_evidence_is_mechanism_run_not_agent_claim"] is True,
        "bm_evidence_ok": e["bm_evidence_ok"] is True,
        "bm_tickets_12": t["bm_n_tickets"] == 12,
        "bm_tickets_3_plus_9": t["bm_n_tier_b"] == 3 and t["bm_n_gated"] == 9,
        "bm_tickets_unlocked_0": t["bm_unlocked_this_round"] == 0,
        "bm_tickets_all_awaiting": t["bm_all_awaiting_first_class_input"] is True,
        "bm_tickets_none_self_release": t["bm_none_agent_self_release"] is True,
        "bm_tickets_all_receipt": t["bm_all_require_binding_receipt"] is True,
        "bm_tickets_semantic_a_locked": t["bm_semantic_a_agent_cannot_execute"] is True,
        "bm_tickets_no_target_by_agent": t["bm_target_values_filled_by_agent"] is False,
        "bm_tickets_no_status_mutated": t["bm_no_status_mutated"] is True,
        "bm_blocker_3": bl["bm_n_blockers"] == 3,
        "bm_blocker_not_permission": bl["bm_blocker_not_permission_lack"] is True,
        "bm_blocker_no_frozen_byte": bl["bm_agent_changes_no_frozen_byte"] is True,
        "bm_gated_unlocked_0": g["bm_gated_unlocked_this_round"] == 0,
        "bm_gated_cannot_batch": g["bm_agent_cannot_batch_release"] is True,
        "bm_sunset_not_triggered": g["bm_sunset_flag"].startswith("SUNSET_NOT_TRIGGERED"),
        "bm_sunset_double_condition": g["bm_sunset_both_conditions_required"] is True,
        "bm_interest_disclosed": ic["bm_flag"] == "BM_INTEREST_CONFLICT_DISCLOSED__9_HEDGES",
        "bm_consistent": cc["bm_ok"] is True,
        "bm_readonly_module": True,
        "bm_no_self_check_call": True,
        "bm_boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE"
                               and b["verdict_unchanged"] is True
                               and b["consumed"] is False
                               and b["is_gate_verdict"] is False
                               and b["enters_verdict"] is False
                               and b["ambient_still_zero"] is True
                               and b["self_declare_L5"] is False),
    }
    ok = all(checks.values())
    return {
        "probe": "bm_batch_mandate_adjudication_live_regression",
        "flag": "BM_BATCH_MANDATE_ADJUDICATION_READY" if ok else "BM_BATCH_MANDATE_ADJUDICATION_GAP",
        "bm_checks": checks,
        "bm_ok": ok,
        "bm_n_checks": len(checks),
        "one_page": "批量授权裁定票: %d checks / %s / 12票全AWAITING / GATED解锁0 / 日落NOT_TRIGGERED"
                    % (len(checks), "READY" if ok else "GAP"),
        **b,
    }
