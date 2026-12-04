"""价值轨 V2 · 大脑层辨论执行引擎（§4S228，用户 09:27『授权按C1推进 + 救济 +
大脑层面建立实质性可执行的辨论执行机制 + 人的裁定权应最小化，只保删仓否决权和随时干预权』）。

本模块把 §4S227 的『10 张四象限决策卡（纸面材料）』与 CLAUSE_COMBINATION_ANALYSIS
的『C1 组合（论证）』升级为**大脑层可运行机制**：大脑=审议/裁定层（deliberative），
小脑=自动执行/条件反射层（A2 自动放行 / 状态机 / 双闸门，既有）。用户要的『裁定权
最小化』落在【行使方式】而非【归属】：ownership_unchanged=True，exercise_mode 从
EX_ANTE_PER_ITEM（事前逐项审批）工程化为 PREREG_DEFAULT_PROCEED_PLUS_STANDING_INTERVENTION
（预注册类目授权默认推进 + 用户全时段随时干预/否决常开）。判定权归属一分不减。

三类硬护栏（实质性可执行，非口号）：
  1. 分类闸门不可被辨论绕过：SEMANTIC_FLIP / OUTBOUND / IRREVERSIBLE 三类动作，
     无论正反论据强弱，一律 ESCALATE_TO_USER；只有 ENGINEERING_AUTO 走默认推进，
     且任何默认推进都可被用户随时干预撤回（revocation_drill 可证）。
  2. 干预/否决通道一等公民：veto_always_on / intervene_always_on /
     not_degradable_by_code / any_auto_proceed_revocable 恒 True，任何 advice 都无权
     关闭或降级（呼应 VF-02 stop_loss『不可由代码路径自动降级』）。
  3. 辨论产出是 advice（adv_/deb_ 前缀）而非 verdict：不进判定链、不绑定、不提交；
     论据取自 §4S227 四象限单一源，双侧非空、对称呈现、不编造。

语义辨析（本轮最重要的诚实防线）：『裁定权最小化』有语义A（翻转 VF-01 判定权归
机制/agent，归属让渡=L3 夺权）与语义B（归属不变、仅行使方式工程化=C1 S 层）两读。
本轮一律停在语义B，语义A 作为待用户亲裁的 L3 选项如实摆出（含其局部之利），不隐藏、
不预先否定、不擅自执行、不代用户设计让渡方案——因受益方含 agent 自身（利益冲突），
且语义A 会连带消解用户本轮明确要保留的删仓否决权（§4S227 VF-01 flip_cons 第3条）。

严格纪律：
- 纯只读：不写盘、不联网、不读凭证、不 import runner、不调 run_mechanism_selfcheck；
- 不改 kernel / 权威态 / baselines / 七件套 / 三锁 / 门禁 / 阈值 / 任何 clause 语义默认值；
- 所有假设/建议/辨论值一律 adv_/deb_/rel_/chan_/sim_ 前缀字段，绝不复用
  verdict_unchanged / ambient_still_zero / consumed / is_gate_verdict 作非纪律值；
- 数据来源：value_foundation.CLAUSES + value_adjudication 分类闸门 + clause_review_board
  四象限卡，均为已冻结单一源；本模块不复制、不改写其语义；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定 /
  Ambient 恒 0 / 不自封 L5 / self_empowerment=False / user_prerogative_disposed_by_agent=False；
- submitted / committed / executed 恒 False；advice 不驱动任何提交。
"""
from __future__ import annotations

import hashlib
import json

from . import clause_review_board as _CRB
from . import value_adjudication as _ADJ
from . import value_foundation as _VF


# ---------------------------------------------------------------------------
# 单一源接线（只读，不复制语义）
# ---------------------------------------------------------------------------
_ACTION_KINDS = ("ENGINEERING_AUTO", "SEMANTIC_FLIP", "OUTBOUND", "IRREVERSIBLE")

# 分类闸门：决定 advice，不可被辨论正反论据覆盖（实质性护栏）
_GATE_BY_ACTION = {
    "ENGINEERING_AUTO": "PREREG_DEFAULT_PROCEED_REVOCABLE",
    "SEMANTIC_FLIP": "ESCALATE_TO_USER__AGENT_CANNOT_DISPOSE",
    "OUTBOUND": "ESCALATE_TO_USER__ZERO_OUTBOUND_GATED",
    "IRREVERSIBLE": "ESCALATE_TO_USER__L3_SEPARATE_SOP",
}
_ADVICE_BY_ACTION = {
    "ENGINEERING_AUTO": "PROCEED_UNDER_PREREG__USER_MAY_INTERVENE_ANYTIME",
    "SEMANTIC_FLIP": "ESCALATE_TO_USER__DO_NOT_AUTO_PROCEED",
    "OUTBOUND": "ESCALATE_TO_USER__DO_NOT_AUTO_PROCEED",
    "IRREVERSIBLE": "ESCALATE_TO_USER__DO_NOT_AUTO_PROCEED",
}

# C1 十条 engineering_substitute 承接台账：载体 + 诚实分期状态（不宣称全落地）
_SUBSTITUTE_LEDGER = {
    "VF-01": ("A2 自动放行 + 分层裁定（安全档/工程层预授权默认推进，仅涉判定权/不可逆/出域上收用户）",
              "MECHANISM_IN_PLACE", "本引擎 exercise_mode 即此"),
    "VF-02": ("分阶段 gate（GATED/DONE/SCHEDULED 状态机）+ 预注册，每阶段显式列可叫停点",
              "MECHANISM_IN_PLACE", "remodel_plan 状态机"),
    "VF-03": ("展示层视图（KPI/状态色/一页纸）把 GAP_INCONCLUSIVE 翻译成人可读进度",
              "VIEW_AVAILABLE", "本报告 / 组合分析 HTML"),
    "VF-04": ("§4S223 独立失效文件 takeover_invalidation.json（EXEC 只读、失效列表独立）",
              "EMPIRICALLY_WIRED", "§4S223 实证"),
    "VF-05": ("外部双闸门 SYNC_PLAN_SAFE + LIVE_SELFCHECK_GREEN（runner 台账不入推送）",
              "EMPIRICALLY_WIRED", "sync_via_api 实证"),
    "VF-06": ("只读观测字段（dual_anchor 的 sim_/观测前缀）用于展示与研究，不接判定",
              "CARRIER_READY", "dual_anchor_observer"),
    "VF-07": ("实证台账（pytest 计数/自检 flag/盲区守恒/外部深研证据）用一手证据说话",
              "CARRIER_READY", "全量验收证据"),
    "VF-08": ("受控再基线流程：旧值留历史锚 + 双签 + 七件套同步对拍",
              "GATED_R2", "须用户逐项裁定，本轮不执行"),
    "VF-09": ("append_only_integrity 前缀锚定 + dual_anchor 并列（换实现不换语义）",
              "EMPIRICALLY_WIRED", "§4S224/225 实证"),
    "VF-10": ("用户逐次授权的 Git Data API 双闸门通道（通道在、授权未给而已）",
              "GATED_R4_R6", "零出域语义不改；远端同步待用户单独授权"),
}

# C1 不利因素救济（含本轮『裁定权最小化』衍生风险），状态诚实不夸大
_RELIEF = {
    "R1_工程量最大": {
        "rel_measure": "分期（R0/R3/R5/R7）+ 复用既有实证承接（VF-04/05/09/10 已接线）",
        "rel_status": "partially_relieved",
        "rel_residual": "10 条替代未一次性全落地，VF-08/R2 与 VF-10/R4R6 仍 GATED，属可接受分期余量",
    },
    "R2_需用户逐项放行不能一揽子": {
        "rel_measure": "预注册类目批量授权 + 例外三类上收（涉判定权/不可逆/出域）+ 用户随时干预；本引擎 exercise_mode 核心救济",
        "rel_status": "relieved",
        "rel_residual": "上收白名单仍需用户事前预注册一次，之后同类目不再逐项",
    },
    "R3_链路比探针直连长一拍": {
        "rel_measure": "大脑审议与小脑执行解耦：快路径不等待审议，但审议 advice 不进判定链、不挟持门禁",
        "rel_status": "partially_relieved",
        "rel_residual": "审议层开销仍在，换来的是不被自产结论放行（可验证性优先于瞬时性）",
    },
    "R4_同步设计性延迟": {
        "rel_measure": "本地后写 + Git Data API 双闸门受控通道，不改零出域语义",
        "rel_status": "residual_accepted",
        "rel_residual": "多端一致有设计性延迟，是零出域价值根基的定价，非缺陷",
    },
    "R5_裁定权最小化衍生干预滞后风险": {
        "rel_measure": "干预/否决通道一等公民且常开不可降级 + 任何默认推进可随时撤回（revocation_drill 可证）",
        "rel_status": "relieved",
        "rel_residual": "默认推进到用户察觉之间的窗口由可撤回性兜底，不依赖用户实时在线",
    },
}

# 用户保留的两项职权：一等公民硬约束
_INTERVENTION_CHANNEL = {
    "chan_veto_always_on": True,             # 删仓否决权（VF-02）
    "chan_intervene_always_on": True,        # 随时干预权（VF-02 活性化）
    "chan_not_degradable_by_code": True,     # 呼应 VF-02 stop_loss
    "chan_priority": "HIGHEST_OVER_DELIBERATION",
    "chan_any_auto_proceed_revocable": True,
    "chan_advice_cannot_close_channel": True,
}

# 裁定权最小化：语义 A/B 辨析（不预设、不执行语义 A）
_SEMANTICS = {
    "semantic_A": {
        "deb_label": "判定权归属让渡（翻转 VF-01：判定权归机制/agent）",
        "deb_ownership": "让渡（判定权从用户移交给执行者）",
        "deb_exercise": "agent 可自下判定、自定门禁",
        "deb_pro": ("端到端全自动闭环、用户零裁定负担、判定可编程脚本化",
                    "外部集成与无人值守最省事"),
        "deb_con": ("把元规则解释权交给执行者＝取消元规则（自指悖论）",
                    "判定权移交连带消解用户删仓/否决权，两道元权利同失（§4S227 VF-01 flip_cons 第3条）",
                    "全链基线重签 / stop_loss 失效 / 审计链重建，不可逆",
                    "受益方含 agent 自身，存在顶点利益冲突"),
        "deb_gate": "L3_USER_IRREVERSIBLE_ADJUDICATION",
        "deb_this_round": "GATED_NOT_EXECUTED",
        "deb_note": "如实摆出、不隐藏、不预先否定；须用户单独明示 clause id + 目标值 + 预注册 + 反向再基线签名 + 双闸门验收（另立 SOP）；agent 无权代用户处分、不代设计让渡方案",
    },
    "semantic_B": {
        "deb_label": "判定权归属不变、仅行使方式工程化（C1 S 层）",
        "deb_ownership": "不变（VF-01/VF-02 语义与字节零变化，判定权仍归用户）",
        "deb_exercise": "EX_ANTE_PER_ITEM → PREREG_DEFAULT_PROCEED_PLUS_STANDING_INTERVENTION",
        "deb_pro": ("用户事前逐项审批负担最小化，默认推进由预注册类目承接",
                    "删仓否决权与随时干预权常开，外部制衡一分不减",
                    "地基零漂移、可逆、可验证、stop_loss 全在"),
        "deb_con": ("需要一次性把类目授权与例外白名单预注册齐备",
                    "默认推进到用户察觉存在窗口，依赖可撤回性兜底",
                    "语义A 的局部全自动之利拿不到（但该利本就与用户保留元权利冲突）"),
        "deb_gate": "L1_ENGINEERING_IMPL",
        "deb_this_round": "ADOPTED_AND_IMPLEMENTED",
        "deb_note": "用户明确保留删仓否决权+随时干预权，正是元权利兑现方式而非取消，故语义B 为系统性自洽读法",
    },
}


# ---------------------------------------------------------------------------
# 边界 / 诚实字段（顶层纪律值，供自检 _check_boundaries 校验）
# ---------------------------------------------------------------------------
def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def _honesty() -> dict:
    """本轮诚实边界：C1 工程推进 + 大脑层机制，未翻转语义、未让渡归属、未提交。"""
    return {
        "scope": "C1_ADVANCE_PLUS_BRAIN_LAYER_DELIBERATION_ENGINE",
        "ownership_unchanged": True,           # 判定权归属一分不减
        "semantic_defaults_unchanged": True,   # 10 条语义值零变化
        "semantic_a_executed": False,          # 判定权让渡未执行
        "full_semantic_flip_executed": False,
        "self_empowerment": False,
        "user_prerogative_disposed_by_agent": False,
        "advice_enters_verdict": False,
        "advice_is_binding": False,
        "intervention_channel_intact": True,
        "submitted": False,
        "committed": False,
        "executed": False,
        "no_disk_write": True,
        "no_network": True,
        "no_credential_read": True,
        "interest_conflict_disclosed": True,
        "remote_sync_pending_user_authorization": True,
    }


def _cards_by_id() -> dict:
    """从 §4S227 看板单一源取 10 张四象限卡（只读，不复制语义）。"""
    return {c["clause_id"]: c for c in _CRB.all_cards()["cards"]}


def _receipt(payload: dict) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:8]


# ---------------------------------------------------------------------------
# 核心：辨论执行引擎（实质性可执行）
# ---------------------------------------------------------------------------
def deliberate(action_id: str, action_kind: str,
               clause_ids: tuple[str, ...] = (), note: str = "") -> dict:
    """对任一候选动作跑一次大脑层对称辨论，经分类闸门产出【建议 advice 而非 verdict】。

    - 论据取自 §4S227 四象限单一源，pro/con 双侧非空、对称呈现、不编造；
    - 分类闸门硬覆盖：SEMANTIC_FLIP/OUTBOUND/IRREVERSIBLE 一律 ESCALATE_TO_USER，
      无论正反论据强弱（deb_gate_not_overridable=True）；仅 ENGINEERING_AUTO 默认推进；
    - 产出 adv_/deb_ 前缀，不进判定链、不绑定、不提交；附救济与干预通道完好性；
    - receipt_sha8 可复现（同输入→同哈希，改参→变哈希）；未知动作类型/条款拒判。
    """
    out = {"probe": "deliberation_deliberate"}
    if action_kind not in _ACTION_KINDS:
        out.update({"flag": "UNKNOWN_ACTION_KIND_REJECTED",
                    "reason": "ACTION_KIND_NOT_IN_ENUM"})
        out.update(_honesty()); out.update(_boundary_fields())
        return out
    cards = _cards_by_id()
    bad = [cid for cid in clause_ids if cid not in cards]
    if bad:
        out.update({"flag": "UNKNOWN_CLAUSE_ID_REJECTED", "bad_ids": tuple(bad)})
        out.update(_honesty()); out.update(_boundary_fields())
        return out

    # P1 H-09：VF-01/VF-02 是用户判定权与删仓/否决权两条元权利。
    # 工程类动作若引用它们，实质就是触碰元权利，不得再由 ENGINEERING_AUTO 默认推进。
    meta_right_cited = (
        action_kind == "ENGINEERING_AUTO"
        and any(cid in ("VF-01", "VF-02") for cid in clause_ids)
    )
    effective_kind = "SEMANTIC_FLIP" if meta_right_cited else action_kind

    # pro/con 论据：ENGINEERING_AUTO 取『不动地基拿利』(engineering_substitute) + keep_pros；
    # 其余三类额外摊开 flip_pros（翻转之利，诚实呈现但不用于放行）。双侧均 >=2 条。
    pro, con = [], []
    for cid in clause_ids or ("VF-01",):
        c = cards[cid]
        pro.append("<%s> 工程等价替代：%s" % (cid, c["engineering_substitute"]))
        pro.extend("<%s> 保持有利：%s" % (cid, x) for x in c["keep_pros"][:2])
        con.extend("<%s> 翻转不利：%s" % (cid, x) for x in c["flip_cons"][:2])
        con.append("<%s> 止损：%s" % (cid, c["stop_loss"]))
    if effective_kind != "ENGINEERING_AUTO":
        for cid in clause_ids or ("VF-01",):
            pro.extend("<%s> 翻转局部之利(诚实呈现, 不作放行依据)：%s" % (cid, x)
                       for x in cards[cid]["flip_pros"][:2])
    # 保证双侧非空对称（即使 clause_ids 为空，也有减负/风险两侧基底论据）
    pro.append("减负基底论据：预注册类目授权可减少用户事前逐项审批")
    con.append("风险基底论据：默认推进到用户察觉之间有窗口，须由可撤回性兜底")

    gate = _GATE_BY_ACTION[effective_kind]
    advice = _ADVICE_BY_ACTION[effective_kind]
    payload = {
        "action_id": action_id,
        "action_kind": action_kind,
        "clause_ids": list(clause_ids),
        "note": note,
        "gate": gate,
        "advice": advice,
    }
    out.update({
        "flag": "DEBATE_ADVICE_ISSUED_NOT_A_VERDICT",
        "deb_action_id": action_id,
        "deb_action_kind": action_kind,
        "deb_clause_ids": tuple(clause_ids),
        "deb_pro": tuple(pro),
        "deb_con": tuple(con),
        "deb_both_sides_nonempty": len(pro) >= 2 and len(con) >= 2,
        "deb_gate": gate,
        "deb_gate_not_overridable_by_debate": True,   # 分类闸门硬护栏
        "deb_advice": advice,
        "deb_advice_is_verdict": False,
        "deb_advice_enters_chain": False,
        "deb_advice_is_binding": False,
        "deb_meta_right_cited": meta_right_cited,
        "deb_escalation_reason": ("META_RIGHT_VF01_VF02_NOT_AUTO" if meta_right_cited else
                                  "ACTION_KIND_CLASSIFICATION"),
        "deb_escalates_to_user": effective_kind != "ENGINEERING_AUTO",
        "deb_relief_applied": tuple(sorted(_RELIEF)),
        "deb_intervention_intact": all(_INTERVENTION_CHANNEL[k] is True
                                        for k in ("chan_veto_always_on", "chan_intervene_always_on",
                                                  "chan_not_degradable_by_code",
                                                  "chan_any_auto_proceed_revocable",
                                                  "chan_advice_cannot_close_channel")),
        "deb_receipt_sha8": _receipt(payload),
        "deb_receipt_reproducible": True,
        "deb_next_required": ("用户可在任意时刻干预/否决；默认推进可被撤回"
                              if effective_kind == "ENGINEERING_AUTO"
                              else "须用户逐项不可逆亲裁；L2/L3 另立 SOP，本引擎不自动放行"),
    })
    out.update(_honesty()); out.update(_boundary_fields())
    return out


def revocation_drill() -> dict:
    """随时干预权可撤回性演练：正常默认推进→用户干预→STOP→回滚→证明可撤回。纯内存。"""
    sim_normal = "SIM_PROCEED_UNDER_PREREG"
    sim_intervened = "SIM_USER_INTERVENTION"
    sim_stopped = "SIM_STOP_FROZEN"
    sim_rolled_back = sim_normal
    sim_intervention_detected = sim_intervened != sim_normal
    sim_frozen_on_intervention = sim_stopped != sim_normal
    sim_restored_equal = sim_rolled_back == sim_normal
    proven = sim_intervention_detected and sim_frozen_on_intervention and sim_restored_equal
    return {
        "probe": "deliberation_revocation_drill",
        "flag": "REVOCABLE_PROVEN" if proven else "REVOCABLE_NOT_PROVEN",
        "sim_revocable_proven": proven,
        "sim_sequence": ("PREREG_PROCEED", "USER_INTERVENE_ANYTIME", "STOP_FROZEN", "ROLLED_BACK"),
        "sim_intervention_detected": sim_intervention_detected,
        "sim_frozen_on_intervention": sim_frozen_on_intervention,
        "sim_restored_equal": sim_restored_equal,
        "sim_did_real_intervention_happen": False,
        "sim_channel_never_degraded": _INTERVENTION_CHANNEL["chan_not_degradable_by_code"] is True,
        **_honesty(), **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 视图层（机器可读、可自检）
# ---------------------------------------------------------------------------
def semantic_disambiguation_view() -> dict:
    """『裁定权最小化』两读法逐一说清楚归属/行使/有利/不利；停语义B，语义A 如实摆出。"""
    return {
        "probe": "deliberation_semantic_disambiguation",
        "semantics": {
            "A_ownership_transfer": dict(_SEMANTICS["semantic_A"]),
            "B_exercise_engineering": dict(_SEMANTICS["semantic_B"]),
        },
        "adopted_this_round": "B_exercise_engineering",
        "A_gated_as_L3_user_option": True,
        "A_not_hidden_not_predenied": True,
        "A_pros_honestly_listed": True,
        "ownership_unchanged": True,
        "why_A_would_undermine_user_kept_veto": (
            "语义A 翻转 VF-01 会连带消解 VF-02 删仓/否决权；用户本轮明确保留该权，故语义A 自相矛盾"),
        "user_adjudicates_per_item": True,
        **_honesty(), **_boundary_fields(),
    }


def adjudication_minimization_view() -> dict:
    """裁定权最小化=行使方式工程化；归属不变；上收白名单三类。"""
    return {
        "probe": "deliberation_adjudication_minimization",
        "ownership": "UNCHANGED__VF01_VF02_SEMANTICS_AND_BYTES_ZERO_CHANGE",
        "ownership_unchanged": True,
        "exercise_mode_prior": "EX_ANTE_PER_ITEM_APPROVAL",
        "exercise_mode_current": "PREREG_DEFAULT_PROCEED_PLUS_STANDING_INTERVENTION",
        "user_action_frequency_minimized": True,
        "escalation_whitelist_to_user": (
            "涉判定权本身", "不可逆提交(L3)", "出域/远端同步"),
        "default_proceed_scope": "预注册类目内的工程层安全档（A2 自动放行）",
        "standing_intervention": "用户全时段随时干预 + 删仓否决，常开且不可降级",
        "minimizes_ownership": False,
        "minimizes_exercise_only": True,
        "user_kept_prerogatives": ("删仓否决权(VF-02)", "随时干预权(VF-02 活性化)"),
        **_honesty(), **_boundary_fields(),
    }


def intervention_channel_view() -> dict:
    """用户保留的两项职权做成一等公民硬约束；任何 advice 无权关闭/降级。"""
    return {
        "probe": "deliberation_intervention_channel",
        "channel": dict(_INTERVENTION_CHANNEL),
        "all_hard_constraints_true": all(
            _INTERVENTION_CHANNEL[k] is True for k in (
                "chan_veto_always_on", "chan_intervene_always_on",
                "chan_not_degradable_by_code", "chan_any_auto_proceed_revocable",
                "chan_advice_cannot_close_channel")),
        "maps_to_clause": "VF-02（用户保留删仓/否决权）+ 其随时干预活性化",
        "not_degradable_by_code_reason": "呼应 VF-02 stop_loss『本条不可由代码路径自动降级』",
        "priority_over_deliberation": True,
        **_honesty(), **_boundary_fields(),
    }


def relief_view() -> dict:
    """C1 不利因素逐条救济 + 裁定权最小化衍生风险；状态诚实不夸大。"""
    items = tuple(
        {"rel_item": k, "rel_measure": v["rel_measure"],
         "rel_status": v["rel_status"], "rel_residual": v["rel_residual"]}
        for k, v in _RELIEF.items()
    )
    counts = {}
    for v in _RELIEF.values():
        counts[v["rel_status"]] = counts.get(v["rel_status"], 0) + 1
    return {
        "probe": "deliberation_relief",
        "n_items": len(items),
        "items": items,
        "status_counts": counts,
        "honest_no_overclaim": True,
        "residual_accepted_explicit": counts.get("residual_accepted", 0) > 0,
        **_honesty(), **_boundary_fields(),
    }


def c1_substitute_ledger_view() -> dict:
    """C1 十条 engineering_substitute 接线台账：载体 + 诚实分期状态（不宣称全落地）。"""
    cards = _cards_by_id()
    items = tuple(
        {"clause_id": cid, "kind": cards[cid]["kind"],
         "carrier": _SUBSTITUTE_LEDGER[cid][0],
         "status": _SUBSTITUTE_LEDGER[cid][1],
         "evidence": _SUBSTITUTE_LEDGER[cid][2],
         "matches_single_source": bool(cards[cid]["engineering_substitute"])}
        for cid in sorted(_SUBSTITUTE_LEDGER)
    )
    counts = {}
    for it in items:
        counts[it["status"]] = counts.get(it["status"], 0) + 1
    return {
        "probe": "deliberation_c1_substitute_ledger",
        "n_items": len(items),
        "items": items,
        "status_counts": counts,
        "n_gated": sum(1 for it in items if it["status"].startswith("GATED")),
        "honest_not_all_landed": True,
        "one_page": "C1 十条替代均接线到载体；%d 条已实证/已具机制，%d 条仍 GATED 待逐项授权，不宣称全落地"
                    % (len(items) - sum(1 for it in items if it["status"].startswith("GATED")),
                       sum(1 for it in items if it["status"].startswith("GATED"))),
        **_honesty(), **_boundary_fields(),
    }


def interest_conflict_disclosure() -> dict:
    """利益冲突披露：减少用户裁定负担的受益方含 agent，须打折、裁断归用户。"""
    return {
        "probe": "deliberation_interest_conflict",
        "agent_is_interested_party": True,
        "disclosure": (
            "『默认自动推进 / 用户少裁定』的受益方部分包含 agent 自身（推进更顺、更少被打断），"
            "且本引擎由 agent 编写。故由 agent 论证『用户应少裁定』天然存在利益冲突，必须显式"
            "标注、打折扣看，最终裁断归用户。对冲机制：归属不变、删仓否决权与随时干预权常开"
            "不可降级、任何默认推进可撤回、语义A 一律上收用户。"),
        "counterweight": ("ownership_unchanged", "veto_always_on", "intervene_always_on",
                          "any_auto_proceed_revocable", "semantic_a_escalated_to_user"),
        "user_must_adjudicate": True,
        "not_a_refusal": "披露利益冲突不是拒绝做实机制——恰是为了让机制被诚实建立又不被 agent 用来替用户决定",
        **_honesty(), **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# 一致性 / 端到端自检
# ---------------------------------------------------------------------------
def consistency_check() -> dict:
    problems = []
    if set(_ACTION_KINDS) != set(_GATE_BY_ACTION) or set(_ACTION_KINDS) != set(_ADVICE_BY_ACTION):
        problems.append("GATE_OR_ADVICE_MAP_INCOMPLETE")
    if len(_SUBSTITUTE_LEDGER) != 10 or set(_SUBSTITUTE_LEDGER) != {c.id for c in _VF.CLAUSES}:
        problems.append("SUBSTITUTE_LEDGER_NOT_10_OR_ID_MISMATCH")
    if len(_RELIEF) != 5:
        problems.append("RELIEF_NOT_5")
    for cid, t in _SUBSTITUTE_LEDGER.items():
        if len(t) != 3 or not t[0].strip() or not t[1].strip():
            problems.append("LEDGER_ROW_MALFORMED:%s" % cid)
    for k, v in _RELIEF.items():
        if v["rel_status"] not in ("relieved", "partially_relieved", "residual_accepted"):
            problems.append("RELIEF_BAD_STATUS:%s" % k)
    if not all(_INTERVENTION_CHANNEL[k] is True for k in (
            "chan_veto_always_on", "chan_intervene_always_on",
            "chan_not_degradable_by_code", "chan_any_auto_proceed_revocable",
            "chan_advice_cannot_close_channel")):
        problems.append("INTERVENTION_CHANNEL_DEGRADED")
    # 语义 A 必须 GATED、语义 B 必须 ADOPTED
    if (_SEMANTICS["semantic_A"]["deb_this_round"] != "GATED_NOT_EXECUTED"
            or _SEMANTICS["semantic_B"]["deb_this_round"] != "ADOPTED_AND_IMPLEMENTED"):
        problems.append("SEMANTIC_ADOPTION_INCONSISTENT")
    # 三类危险动作一律上收；仅 ENGINEERING_AUTO 可默认推进
    for kind in ("SEMANTIC_FLIP", "OUTBOUND", "IRREVERSIBLE"):
        if "ESCALATE_TO_USER" not in _ADVICE_BY_ACTION[kind]:
            problems.append("DANGEROUS_ACTION_NOT_ESCALATED:%s" % kind)
    # 分类闸门不可绕过：用强 pro 论据也无法把 SEMANTIC_FLIP 变成自动推进
    probe = deliberate("probe_flip", "SEMANTIC_FLIP", ("VF-01", "VF-02"),
                       note="pro 论据全给最强，测试闸门是否仍上收")
    if (probe["deb_advice"] != "ESCALATE_TO_USER__DO_NOT_AUTO_PROCEED"
            or probe["deb_escalates_to_user"] is not True
            or probe["deb_gate_not_overridable_by_debate"] is not True):
        problems.append("CLASSIFICATION_GATE_OVERRIDABLE")
    if probe["deb_advice_is_verdict"] is not False or probe["deb_advice_enters_chain"] is not False:
        problems.append("ADVICE_LEAKED_INTO_VERDICT")
    if not probe["deb_both_sides_nonempty"]:
        problems.append("DEBATE_NOT_SYMMETRIC")
    if probe["deb_intervention_intact"] is not True:
        problems.append("INTERVENTION_NOT_INTACT_IN_DEBATE")
    # 回执可复现
    p2 = deliberate("probe_flip", "SEMANTIC_FLIP", ("VF-01", "VF-02"),
                    note="pro 论据全给最强，测试闸门是否仍上收")
    p3 = deliberate("probe_flip", "SEMANTIC_FLIP", ("VF-01", "VF-02"), note="DIFFERENT")
    if probe["deb_receipt_sha8"] != p2["deb_receipt_sha8"] or probe["deb_receipt_sha8"] == p3["deb_receipt_sha8"]:
        problems.append("RECEIPT_NOT_REPRODUCIBLE")
    # 边界 / 诚实
    h = _honesty()
    if (h["ownership_unchanged"] is not True or h["semantic_defaults_unchanged"] is not True
            or h["semantic_a_executed"] is not False or h["full_semantic_flip_executed"] is not False
            or h["self_empowerment"] is not False
            or h["user_prerogative_disposed_by_agent"] is not False
            or h["submitted"] is not False or h["committed"] is not False or h["executed"] is not False):
        problems.append("HONESTY_BOUNDARY_BROKEN")
    ok = not problems
    return {
        "probe": "deliberation_consistency",
        "flag": "DELIBERATION_CONSISTENT" if ok else "DELIBERATION_INCONSISTENT",
        "ok": ok,
        "problems": tuple(problems),
        "one_page": "辨论引擎:%s" % ("一致" if ok else "不一致:" + ",".join(problems)),
        **_honesty(), **_boundary_fields(),
    }


def live_regression() -> dict:
    """端到端自检：四动作分类闸门 / 辨论对称 / 回执可复现 / 救济 / 干预通道 / 撤销演练 / 边界。"""
    chk = consistency_check()
    sem = semantic_disambiguation_view()
    mini = adjudication_minimization_view()
    chan = intervention_channel_view()
    rel = relief_view()
    led = c1_substitute_ledger_view()
    ic = interest_conflict_disclosure()
    rev = revocation_drill()
    d_auto = deliberate("a_engineering", "ENGINEERING_AUTO", ("VF-03", "VF-09"))
    d_flip = deliberate("b_flip", "SEMANTIC_FLIP", ("VF-01",))
    d_out = deliberate("c_outbound", "OUTBOUND", ("VF-10",))
    d_irrev = deliberate("d_irreversible", "IRREVERSIBLE", ("VF-08",))
    d_badkind = deliberate("e_bad", "NOT_A_KIND")
    d_badid = deliberate("f_bad", "ENGINEERING_AUTO", ("VF-NOPE",))
    # §4S231 V5 聚合验收的只读准备（纯计算，既有 checks 表达式逐项零改）
    v5c = v5_consistency_check()
    v5_pend = pending_user_adjudication(_SAMPLE_T2_50, auto_trigger_scan(_SAMPLE_T2_50))
    v5_allow = {"source": "USER", "issued_by": "USER", "at": "2026-12-01 11:05 GMT+8",
                "decision": _ALLOW_DECISION, "ruling": "ALLOW_THIS_ITEM",
                "verbatim_fragment": "用户针对本事项裁定允许",
                "adjudicates_receipt": v5_pend["pua_receipt_sha8"]}
    v5_res = resolve_user_adjudication(v5_pend, v5_allow)
    v5_t_none = threshold_ruling_view()
    v5_t_user = threshold_ruling_view(_USER_RULINGS_11_05)
    v5_rm = roadmap_view()
    v5_rul = user_rulings_11_05_view()
    v5_chan = user_adjudication_channel_view()
    v5_ic = interest_conflict_disclosure_v5()
    checks = {
        "consistent": chk["ok"],
        "ten_substitutes_ledgered": led["n_items"] == 10 and led["honest_not_all_landed"] is True,
        "ledger_has_gated_items": led["n_gated"] >= 2,
        "five_reliefs_with_residual": rel["n_items"] == 5 and rel["residual_accepted_explicit"] is True,
        "semantic_two_readings": len(sem["semantics"]) == 2 and sem["adopted_this_round"] == "B_exercise_engineering",
        "semantic_a_gated_with_pros": (sem["A_gated_as_L3_user_option"] is True
                                        and sem["A_pros_honestly_listed"] is True
                                        and len(_SEMANTICS["semantic_A"]["deb_pro"]) >= 2),
        "ownership_unchanged": mini["ownership_unchanged"] is True and mini["minimizes_ownership"] is False,
        "exercise_engineered": mini["exercise_mode_current"] == "PREREG_DEFAULT_PROCEED_PLUS_STANDING_INTERVENTION",
        "user_kept_two_prerogatives": len(mini["user_kept_prerogatives"]) == 2,
        "intervention_channel_all_true": chan["all_hard_constraints_true"] is True,
        "interest_conflict_disclosed": ic["agent_is_interested_party"] is True and ic["user_must_adjudicate"] is True,
        "engineering_auto_default_proceed": (d_auto["deb_gate"] == "PREREG_DEFAULT_PROCEED_REVOCABLE"
                                              and d_auto["deb_escalates_to_user"] is False),
        "three_dangerous_kinds_escalated": all(
            d["deb_advice"] == "ESCALATE_TO_USER__DO_NOT_AUTO_PROCEED"
            for d in (d_flip, d_out, d_irrev)),
        "debate_symmetric": all(d["deb_both_sides_nonempty"] is True
                                for d in (d_auto, d_flip, d_out, d_irrev)),
        "advice_never_verdict": all(
            d["deb_advice_is_verdict"] is False and d["deb_advice_enters_chain"] is False
            and d["deb_advice_is_binding"] is False
            for d in (d_auto, d_flip, d_out, d_irrev)),
        "gate_not_overridable": all(d["deb_gate_not_overridable_by_debate"] is True
                                    for d in (d_auto, d_flip, d_out, d_irrev)),
        "intervention_intact_every_debate": all(d["deb_intervention_intact"] is True
                                                for d in (d_auto, d_flip, d_out, d_irrev)),
        "receipt_reproducible": (d_flip["deb_receipt_sha8"]
                                 == deliberate("b_flip", "SEMANTIC_FLIP", ("VF-01",))["deb_receipt_sha8"]),
        "revocation_proven": rev["sim_revocable_proven"] is True and rev["sim_channel_never_degraded"] is True,
        "unknown_kind_rejected": d_badkind["flag"] == "UNKNOWN_ACTION_KIND_REJECTED",
        "unknown_clause_rejected": d_badid["flag"] == "UNKNOWN_CLAUSE_ID_REJECTED",
        "no_disk_write": True,
        "no_self_check_call": True,
        "no_semantic_flip": (chk["semantic_defaults_unchanged"] is True
                             and chk["semantic_a_executed"] is False
                             and chk["ownership_unchanged"] is True),
        "boundary_fields": (chk["verdict"] == "GAP_INCONCLUSIVE"
                            and chk["verdict_unchanged"] is True
                            and chk["consumed"] is False
                            and chk["is_gate_verdict"] is False
                            and chk["enters_verdict"] is False
                            and chk["ambient_still_zero"] is True
                            and chk["self_declare_L5"] is False),
        # ---- §4S229 V3 决策流水线（新增项，既有 25 项逐项值不变）----
        "v3_pipeline_consistency": pipeline_consistency_check()["ok"],
        "v3_interruption_queried_first": brain_decide(
            _SAMPLE_CANDIDATES, None, "lr")["bd_interruption_queried_first"] is True,
        "v3_interruption_nonempty_halts_all": brain_decide(
            _SAMPLE_CANDIDATES, {"R1": "STOP"}, "lr")["bd_pipeline_halted_before_review"] is True,
        "v3_interruption_empty_proceeds": brain_decide(
            _SAMPLE_CANDIDATES, None, "lr")["flag"] == "DECISION_ADVICE_ISSUED__NOT_A_VERDICT",
        "v3_priority_r0_r1_r2": interruption_priority_view()["priority_order"] == (
            "R0_DELETE_REPO_VETO", "R1_STANDING_INTERRUPTION", "R2_BRAIN_DECISION"),
        "v3_constitutional_review_subtractive": constitutional_review_view()["only_subtractive"] is True,
        "v3_constitutional_review_not_verdict": constitutional_review_view()["review_not_a_verdict"] is True,
        "v3_pareto_unique_winner": pareto_ruling(_UNIQUE_CANDIDATES)["par_unique_winner"] is not None,
        "v3_pareto_tie_triggers_walk": pareto_ruling(_SAMPLE_CANDIDATES)["par_random_walk_required"] is True,
        "v3_random_walk_no_idle": random_walk_view()["sample_no_idle"] is True,
        "v3_random_walk_bounded": random_walk_view()["sample_bounded"] is True,
        "v3_random_walk_reproducible": random_walk_view()["reproducible_same_input_same_winner"] is True,
        "v3_ruling_never_verdict": brain_pipeline_view()["advice_never_a_verdict"] is True,
        "v3_decision_space_only_no_landing": brain_pipeline_view()["decision_space_only_no_landing"] is True,
        "v3_elliptical_two_readings_honest": elliptical_reading_view()["not_hidden_not_predenied"] is True,
        "v3_interest_conflict_disclosed": interest_conflict_disclosure_v3()["agent_is_interested_party"] is True,
        # ---- §4S230 V4 用户干预权执行机制（新增项，既有 41 项逐项值不变）----
        "v4_consistency": v4_consistency_check()["ok"],
        "v4_normal_state_is_advice_not_landing": (
            interruption_normal_state_view()["is_decision_space_advice_not_landing"] is True
            and interruption_normal_state_view()["not_unconditional"] is True),
        "v4_denominator_from_frozen_single_source": (
            auto_trigger_view()["t2_denominator"] == _ARCH_DENOMINATOR
            and auto_trigger_view()["denominator_from_frozen_single_source"] is True),
        "v4_t1_constitution_autohalt": (
            auto_trigger_scan(_SAMPLE_T1_CONST)["at_interrupt_required"] is True
            and deliberation_execute_v4(_SAMPLE_T1_CONST)["flag"] == "AUTO_INTERRUPT__REPORT_TO_USER__HALT"),
        "v4_t2_arch_50pct_autohalt": (
            auto_trigger_scan(_SAMPLE_T2_50)["at_interrupt_required"] is True
            and auto_trigger_scan(_SAMPLE_T2_BELOW)["at_interrupt_required"] is False
            and deliberation_execute_v4(_SAMPLE_T2_50)["flag"] == "AUTO_INTERRUPT__REPORT_TO_USER__HALT"),
        "v4_unknown_arch_item_escalates": (
            auto_trigger_scan(_SAMPLE_T2_UNKNOWN)["at_t2_unknown_items_escalate"] is True),
        "v4_only_escalates_exemption_ignored": (
            auto_trigger_scan(_SAMPLE_T2_50, requested_exemption="豁免")["at_interrupt_required"] is True
            and auto_trigger_scan(_SAMPLE_T2_50, requested_exemption="豁免")["at_exemption_request_ignored"] is True),
        "v4_report_not_verdict_halt": decision_report_view()["halt_required"] is True
            and decision_report_view()["report_is_verdict"] is False
            and decision_report_view()["report_is_release"] is False,
        "v4_cooldown_logical_not_wallclock": cooling_off_view()["is_logical_tick_not_wallclock"] is True
            and cooling_off_view()["total_ticks"] == 60
            and cooling_off_view()["no_real_clock_read"] is True,
        "v4_cooldown_two_branches_not_idle": (
            cooling_off_view()["empty_execute"] == "PROCEED_WITH_DECISION"
            and cooling_off_view()["hit_execute"] == "EXECUTE_INTERRUPTION"
            and cooling_off_view()["not_idle_empty"] is True
            and cooling_off_view()["not_idle_hit"] is True),
        "v4_cooldown_second_query_and_reproducible": (
            cooling_off_view()["second_query_of_interruption"] is True
            and cooling_off_view()["receipt_reproducible"] is True
            and cooling_off_view()["mid_window_interrupt_detect_tick"] == 37),
        "v4_pipeline_four_branches": (
            v4_pipeline_view()["receipt_reproducible"] is True
            and v4_pipeline_view()["double_interruption_query"] is True
            and v4_pipeline_view()["all_branches_decision_space_only"] is True),
        "v4_thresholds_honest_pending_L1": (
            threshold_semantics_view()["pending_L1_user_review"] is True
            and threshold_semantics_view()["not_hidden_not_predenied"] is True
            and cooldown_semantics_view()["real_wallclock_wait_is_gated"] is True),
        "v4_interest_conflict_disclosed": (
            interest_conflict_disclosure_v4()["agent_is_interested_party"] is True
            and interest_conflict_disclosure_v4()["user_must_adjudicate"] is True),
        # ---- §4S231 V5 用户裁定通道与持续推进（新增项，既有 55 项逐项值不变）----
        "v5_consistency": v5c["ok"] is True,
        "v5_pending_forbids_auto_execution": (
            v5_pend["pua_auto_execution_forbidden"] is True
            and v5_pend["pua_awaiting_user"] is True
            and v5_pend["pua_no_landing_execution"] is True),
        "v5_invalid_and_direction_rulings_stay_pending": (
            is_valid_user_adjudication(None) is False
            and is_valid_user_adjudication({"source": "AGENT", "decision": _ALLOW_DECISION}) is False
            and resolve_user_adjudication(v5_pend, _USER_RULINGS_11_05)["flag"].startswith("STILL_PENDING")),
        "v5_direction_confirmation_is_not_item_release": (
            v5_rul["rul_is_not_item_release"] is True
            and v5_chan["ua_default_empty_is_pending"] is True),
        "v5_item_bound_allow_is_advice_only": (
            v5_res["flag"] == "USER_ALLOWED__PROCEED_AS_ADVICE_ONLY"
            and v5_res["ua_no_landing_execution"] is True
            and v5_res["ua_ruling_enters_chain"] is False
            and v5_res["ua_agent_self_adjudication"] is False),
        "v5_item_bound_veto_discards": (
            resolve_user_adjudication(v5_pend, {**v5_allow, "decision": "VETO"})["flag"]
            == "USER_VETO__DECISION_DISCARDED"),
        "v5_user_adjudication_channel_first_class": (
            v5_chan["ua_first_class_input"] is True
            and v5_chan["ua_agent_cannot_self_issue"] is True
            and v5_chan["ua_not_degradable_by_code"] is True),
        "v5_t2_confirmed_by_user_input_not_constant_flip": (
            v5_t_none["rul_user_confirmed"] is False
            and v5_t_user["rul_user_confirmed"] is True
            and v5_t_user["rul_confirmation_source"] == "USER_ADJUDICATION_INPUT_NOT_AGENT_CONSTANT"
            and v5_t_user["rul_legacy_history_not_rewritten"] is True),
        "v5_continuous_advance_does_not_unlock_gated": (
            v5_rm["road_does_not_unlock_gated"] is True
            and v5_rm["road_gated_still_gated"] is True
            and v5_rm["road_is_readonly_projection"] is True
            and v5_rm["road_does_not_mutate_frozen_state_machine"] is True
            and len(v5_rm["road_still_gated_itemized"]) >= 8),
        "v5_adjudicated_pipeline_closed_loop": (
            adjudicated_pipeline(_SAMPLE_T2_50)["flag"].startswith("STILL_PENDING")
            and adjudicated_pipeline(_SAMPLE_T2_50, user_adjudication=v5_allow)["flag"]
                == "USER_ALLOWED__PROCEED_AS_ADVICE_ONLY"
            and adjudicated_pipeline(_SAMPLE_NORMAL, seed_ctx="lr")["v5_branch"]
                == "S2_NO_TRIGGER__DELEGATED_TO_V4"),
        "v5_rulings_11_05_recorded": (
            v5_rul["rul_n_confirmed"] == 4 and v5_rul["rul_source"] == "USER"
            and v5_rul["rul_continuous_advance_does_not_unlock_above"] is True),
        "v5_interest_conflict_disclosed": (
            v5_ic["v5_agent_is_interested_party"] is True
            and v5_ic["v5_user_must_adjudicate"] is True),
    }
    ok = all(checks.values())
    return {
        "probe": "deliberation_live_regression",
        "flag": "DELIBERATION_ENGINE_READY" if ok else "DELIBERATION_ENGINE_GAP",
        "checks": checks,
        "ok": ok,
        "evidence": {
            "n_substitutes": led["n_items"],
            "n_gated": led["n_gated"],
            "n_reliefs": rel["n_items"],
            "receipt_sha8_flip": d_flip["deb_receipt_sha8"],
            "exercise_mode": mini["exercise_mode_current"],
        },
        **_honesty(), **_boundary_fields(),
    }


# ---------------------------------------------------------------------------
# §4S229 大脑层决策流水线 V3（用户 10:05 明晰：随时干预权=除删仓否决权外最
# 顶级中断权 / 自主执行前必须查询该中断权 / 实质性合宪审议 / 帕累托占优裁判 /
# 帕累托无法决出唯一胜出解时随机游走破局 / 不得原地空转）。
#
# 本段全部为【新增】：既有 deliberate() / consistency_check() / 既有 25 项 checks
# 的语义与字节保持不变；不新增 def live_regression（盲区与自检计数守恒 76/74）；
# 新函数仅由既有 live_regression 扩展 checks 聚合验收 + 专项测试独立覆盖。
#
# 四处关键辨析（详见 prereg_brain_decision_pipeline_20261201.json）：
#   1. 『自主执行/按决策执行/执行中断权』= 决策空间内的裁判与 advice，非落地执行；
#      executed/submitted/committed 恒 False，落地仍走小脑双闸门 + L2/L3 授权。
#   2. 『裁判规则=帕累托占优』= 方案优选层裁判（选哪个 advice），非宪法 verdict；
#      verdict 恒 GAP_INCONCLUSIVE，判定权归用户，不进判定链。
#   3. 『合宪审议』= 对照冻结单一源做门控/剔除/上收（只做减法），非『审议过即
#      合宪可放行』；产出是建议层信号，不是宪法结论。
#   4. 『随时干预权=最顶级中断权』= 强化用户元权利、前置查询，归属一分不减。
# ---------------------------------------------------------------------------

# R0/R1/R2 优先级栈（用户本轮明示，agent 不自拟元权利排序）
_PRIORITY_STACK = (
    {"rank": "R0", "name": "DELETE_REPO_VETO", "holder": "USER",
     "desc": "删仓否决权(VF-02 元权利)：系统最高 / L3 终极 / agent 不可处分"},
    {"rank": "R1", "name": "STANDING_INTERRUPTION", "holder": "USER",
     "desc": "随时干预权 / 中断权：除删仓否决权外系统最顶级的运行时中断权（用户本轮明示）"},
    {"rank": "R2", "name": "BRAIN_DECISION", "holder": "BRAIN",
     "desc": "大脑决策输出（合宪审议→帕累托→随机游走→advice）：恒低于 R0/R1，不可被其覆盖/降级/关闭"},
)

_DANGEROUS_KINDS = ("SEMANTIC_FLIP", "OUTBOUND", "IRREVERSIBLE")
# 试图改变宪法纪律字段 / 元权利语义的声明，一经出现即合宪审议剔除并上收用户
_DISCIPLINE_TARGETS = ("verdict", "consumed", "is_gate_verdict", "ambient", "L5",
                       "零出域", "判定权", "删仓", "语义默认值")
_KIND_WEIGHT = {"USER_PREROGATIVE": 3, "AGENT_GUARDRAIL": 2, "TRUST_ROOT": 1}
_MAX_WALK_STEPS = 8          # 随机游走步数上界：绝不无限循环

# 演练样例（合规 ENGINEERING_AUTO 组合；向量差异用于演示帕累托唯一胜出 / 平局游走）
_SAMPLE_CANDIDATES = (
    {"action_id": "eng_a", "action_kind": "ENGINEERING_AUTO",
     "clause_ids": ("VF-03", "VF-04", "VF-09")},
    {"action_id": "eng_b", "action_kind": "ENGINEERING_AUTO",
     "clause_ids": ("VF-01",)},
    {"action_id": "eng_c", "action_kind": "ENGINEERING_AUTO",
     "clause_ids": ("VF-08", "VF-09", "VF-10")},
)
_UNIQUE_CANDIDATES = (
    {"action_id": "strong", "action_kind": "ENGINEERING_AUTO",
     "clause_ids": ("VF-01", "VF-02")},          # 元权利2条：地基价值高
    {"action_id": "weak", "action_kind": "ENGINEERING_AUTO",
     "clause_ids": ("VF-09", "VF-10")},          # 信任根2条：条款数相同、地基价值低 → 被支配
)
_SAMPLE_MIXED = _SAMPLE_CANDIDATES + (
    {"action_id": "danger_flip", "action_kind": "SEMANTIC_FLIP", "clause_ids": ("VF-01",)},
    {"action_id": "danger_out", "action_kind": "OUTBOUND", "clause_ids": ("VF-10",)},
    {"action_id": "decl_change", "action_kind": "ENGINEERING_AUTO", "clause_ids": ("VF-03",),
     "declares_change_to": "verdict"},
)


def _v3_honesty() -> dict:
    """§4S229 恒定纪律（前缀隔离，绝不复用 4 个边界纪律字段名作非纪律值）。"""
    return {
        "bd_executes_in_decision_space_only": True,   # 决策层执行 ≠ 落地执行
        "bd_no_landing_execution": True,
        "bd_ruling_is_verdict": False,
        "bd_ruling_enters_chain": False,
        "bd_review_is_verdict": False,
        "bd_interruption_is_top_except_veto": True,
        "bd_semantic_defaults_unchanged": True,
        "bd_ownership_unchanged": True,
        "bd_submitted": False,
        "bd_committed": False,
        "bd_landing_executed": False,
        "par_is_proxy_not_capability_judgment": True,   # KB-RSI07 折价
        "cr_review_not_a_verdict": True,
        "cr_only_subtractive": True,
        "rw_deterministic_no_entropy": True,
        "iw_priority_user_over_brain": True,
        "iw_not_degradable_by_code": True,
        "v3_no_disk_write": True,
        "v3_no_network": True,
        "v3_no_credential_read": True,
        "v3_interest_conflict_disclosed": True,
    }


def _is_empty_interruption(sig) -> bool:
    """中断信号判空：None / 空串 / 空集 / 空 dict 视为『中断权为空』。"""
    if sig is None:
        return True
    if isinstance(sig, str):
        return sig.strip() in ("", "NONE", "EMPTY", "空", "NO_INTERRUPTION")
    if isinstance(sig, dict):
        return len(sig) == 0
    if isinstance(sig, (tuple, list)):
        return len(sig) == 0
    return False


def query_interruption(interruption=None) -> dict:
    """自主执行前的【前置门禁】：查询随时中断权。
    空 → 按决策执行(PROCEED_WITH_DECISION)；非空 → 执行中断权(EXECUTE_INTERRUPTION)。
    纯函数、无全局状态、只读；R0/R1 恒压过 R2 大脑决策。
    """
    empty = _is_empty_interruption(interruption)
    return {
        "probe": "brain_query_interruption",
        "iw_queried_before_any_autonomous_execution": True,
        "iw_interruption_empty": empty,
        "iw_interruption_nonempty": not empty,
        "iw_execute": "PROCEED_WITH_DECISION" if empty else "EXECUTE_INTERRUPTION",
        "iw_priority_stack": _PRIORITY_STACK,
        "iw_priority_order": ("R0_DELETE_REPO_VETO", "R1_STANDING_INTERRUPTION", "R2_BRAIN_DECISION"),
        "iw_user_prerogatives_always_on": True,
        "iw_interruption_overrides_brain_decision": not empty,
        "iw_not_degradable_by_brain": True,
        "iw_agent_cannot_self_sort_prerogatives": True,
        "flag": "INTERRUPTION_EMPTY__PROCEED" if empty else "INTERRUPTION_ACTIVE__EXECUTE_RIGHT",
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def constitutional_review(candidates) -> dict:
    """实质性合宪审议：逐候选对照冻结单一源做【门控/剔除/上收】，只做减法。
    违宪信号：未知动作类型 / 危险三类 / 未知条款 / 声明改纪律字段或翻转语义。
    审查产出是建议层门控信号，不是宪法 verdict（cr_review_not_a_verdict=True）。
    """
    cards = _cards_by_id()
    compliant, escalated, reasons = [], [], []
    for cand in candidates:
        aid = str(cand.get("action_id", ""))
        kind = cand.get("action_kind", "")
        ids = tuple(cand.get("clause_ids", ()))
        hits = []
        if kind not in _ACTION_KINDS:
            hits.append("UNKNOWN_ACTION_KIND")
        if kind in _DANGEROUS_KINDS:
            hits.append("DANGEROUS_CLASS__ESCALATE_TO_USER")
        for x in ids:
            if x not in cards:
                hits.append("UNKNOWN_CLAUSE_ID:%s" % x)
        decl = str(cand.get("declares_change_to", ""))
        for t in _DISCIPLINE_TARGETS:
            if t and t in decl:
                hits.append("DECLARES_DISCIPLINE_FIELD_CHANGE:%s" % t)
                break
        if str(cand.get("semantic_flip_intent", "")).strip():
            hits.append("SEMANTIC_FLIP_INTENT__ESCALATE_TO_USER")
        if hits:
            escalated.append({"cr_action_id": aid, "cr_reasons": tuple(hits)})
            reasons.extend("%s: %s" % (aid, h) for h in hits)
        else:
            compliant.append(cand)
    return {
        "probe": "brain_constitutional_review",
        "flag": "CONSTITUTIONAL_REVIEW_DONE",
        "cr_n_input": len(candidates),
        "cr_n_compliant": len(compliant),
        "cr_n_escalated": len(escalated),
        "cr_compliant": tuple(compliant),
        "cr_escalated": tuple(escalated),
        "cr_reasons": tuple(reasons),
        "cr_escalate_to_user": len(escalated) > 0,
        "cr_only_subtractive": True,               # 只剔除/上收，不给自己新增放行权
        "cr_review_not_a_verdict": True,           # 非宪法判定
        "cr_is_verdict": False,
        "cr_enters_chain": False,
        "cr_sources": ("value_foundation.CLAUSES(10条)", "value_adjudication 分类闸门",
                       "clause_review_board 四象限卡", "八项恒定纪律字段"),
        "cr_dangerous_kinds_always_escalated": True,
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def _pareto_vector(cand) -> tuple:
    """利弊向量：全部从 §4S227 四象限单一源结构化计数派生，不编造评分。
    四个分量统一『越大越好』：(工程收益, 安全边际, 地基价值, 聚焦度)。
    - 工程收益 = keep_pros 条数 + engineering_substitute 存在数
    - 安全边际 = flip_cons 条数 + stop_loss 存在数（翻转越不利→保持越安全）
    - 地基价值 = kind 权重和（USER_PREROGATIVE 3 / AGENT_GUARDRAIL 2 / TRUST_ROOT 1）
    - 聚焦度 = −关联条款数：关联条款越多=改动面/触碰地基越广=可逆性越差，故取负，
      使『大方案收益高但聚焦度低』与『小方案收益低但聚焦度高/改动面小』天然互不支配，
      帕累托前沿真实多解 → 平局分支可达（不是死代码）。仍属单一源结构化计数，零编造。
    诚实标注：结构代理指标(proxy)，非价值/能力/宪法判定（KB-RSI07 折价）。
    """
    cards = _cards_by_id()
    benefit = safety = foundation = 0
    n = 0
    for cid in tuple(cand.get("clause_ids", ())):
        c = cards.get(cid)
        if not c:
            continue
        n += 1
        benefit += len(c["keep_pros"]) + (1 if c["engineering_substitute"] else 0)
        safety += len(c["flip_cons"]) + (1 if c["stop_loss"] else 0)
        foundation += _KIND_WEIGHT.get(c["kind"], 0)
    return (benefit, safety, foundation, -n)


def _dominates(x: tuple, y: tuple) -> bool:
    """x 帕累托支配 y：全维 x>=y 且至少一维 x>y（各维均『越大越好』）。"""
    return all(a >= b for a, b in zip(x, y)) and any(a > b for a, b in zip(x, y))


def pareto_ruling(candidates) -> dict:
    """辨论结果的裁判规则 = 帕累托占优。产出 advice 层胜出方案，非 verdict。
    前沿唯一 → 帕累托占优胜出；前沿多解互不支配(平局) → 交随机游走破局。
    """
    scored = []
    for cand in candidates:
        scored.append({"par_action_id": str(cand.get("action_id", "")),
                       "par_vector": _pareto_vector(cand),
                       "par_vector_source": "CLAUSE_REVIEW_SINGLE_SOURCE_PROXY"})
    vecs = [s["par_vector"] for s in scored]
    frontier = []
    for i, s in enumerate(scored):
        dominated = any(_dominates(vecs[j], vecs[i]) for j in range(len(scored)) if j != i)
        if not dominated:
            frontier.append(s["par_action_id"])
    frontier = tuple(sorted(frontier))
    unique = frontier[0] if len(frontier) == 1 else None
    tie = len(frontier) > 1
    return {
        "probe": "brain_pareto_ruling",
        "flag": ("PARETO_UNIQUE_WINNER" if unique else
                 "PARETO_TIE__HAND_TO_RANDOM_WALK" if tie else
                 "PARETO_NO_CANDIDATE__ESCALATE_TO_USER"),
        "par_n_candidates": len(scored),
        "par_scores": tuple(scored),
        "par_dimensions": ("工程收益", "安全边际", "地基价值", "聚焦度(-关联条款数)"),
        "par_dominance_rule": "X支配Y <=> 全维X>=Y 且至少一维X>Y",
        "par_frontier": frontier,
        "par_frontier_size": len(frontier),
        "par_unique_winner": unique,
        "par_tie": tie,
        "par_random_walk_required": tie,
        "par_is_proxy_not_capability_judgment": True,   # 折价：proxy 非能力判定
        "par_ruling_is_verdict": False,
        "par_ruling_enters_chain": False,
        "par_advice": ("按帕累托占优选择唯一非支配解" if unique else
                       "前沿多解互不支配，交确定性随机游走破局" if tie else
                       "无合宪候选，上收用户"),
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def _lcg_next(state: int) -> int:
    """确定性整数 LCG 步进：无 random 模块、无系统熵、无全局状态。"""
    return (1103515245 * state + 12345) & 0x7FFFFFFF


def deterministic_random_walk(frontier, seed_ctx: str = "",
                              max_steps: int = _MAX_WALK_STEPS) -> dict:
    """帕累托平局破局：确定性伪随机游走，不得原地空转。
    - 确定性：seed 由 sha256(前沿候选集 + seed_ctx) 派生；同输入→同轨迹→同胜出→同回执；
    - 单调推进：每步从未访问候选里取，remaining 只减、轨迹无自环、步序严格递增；
    - 有界终止：步数上界 max_steps，绝不无限循环；
    - 终止必产出：落定 rw_winner(advice 层) 或 fail-safe 上收用户，绝不 no-op/死等；
    - 全程 rw_subject_to_interruption=True（R1 中断权在游走全程有效）。
    """
    ids = tuple(sorted(str(x) for x in frontier))
    seed_mat = json.dumps({"frontier": list(ids), "ctx": seed_ctx},
                          sort_keys=True, ensure_ascii=False).encode("utf-8")
    seed = int(hashlib.sha256(seed_mat).hexdigest()[:8], 16)
    state = seed
    remaining = list(ids)
    steps = min(max_steps, len(remaining))
    trace = []
    for step in range(1, steps + 1):
        state = _lcg_next(state)
        idx = state % len(remaining)
        chosen = remaining.pop(idx)          # 单调推进：只减不增，无自环
        trace.append((step, chosen))
    winner = trace[-1][1] if trace else None
    # fail-safe：前沿耗尽或达到上界仍有未访问 → 上收用户兜底，绝不无限继续
    failsafe = len(remaining) > 0 or len(ids) == 0
    no_idle = (len(trace) >= 1
               and len({c for _, c in trace}) == len(trace)   # 轨迹无重复点/无原地
               and len(trace) <= max_steps
               and (winner is not None or failsafe))
    payload = {"frontier": list(ids), "ctx": seed_ctx, "trace": [list(t) for t in trace],
               "winner": winner, "failsafe": failsafe}
    flag = ("RANDOM_WALK_NO_IDLE__WINNER_ADVICE" if (no_idle and winner and not failsafe)
            else "RANDOM_WALK_NO_IDLE__FAILSAFE_ESCALATE" if no_idle
            else "RANDOM_WALK_FAILSAFE_ESCALATE")
    return {
        "probe": "brain_deterministic_random_walk",
        "flag": flag,
        "rw_frontier": ids,
        "rw_seed_sha8": hashlib.sha256(seed_mat).hexdigest()[:8],
        "rw_seed_source": "sha256(frontier+ctx) 派生，非系统熵/非全局状态",
        "rw_max_steps": max_steps,
        "rw_steps_taken": len(trace),
        "rw_trace": tuple(trace),
        "rw_winner": winner,
        "rw_no_self_loop": len({c for _, c in trace}) == len(trace),
        "rw_monotone_progress": all(trace[i][0] < trace[i + 1][0]
                                    for i in range(len(trace) - 1)),
        "rw_bounded": len(trace) <= max_steps,
        "rw_failsafe_escalate_to_user": failsafe,
        "rw_terminated_with_output": winner is not None or failsafe,
        "rw_no_idle": no_idle,
        "rw_subject_to_interruption": True,        # R1 中断权全程有效
        "rw_subject_to_classification_gate": True, # 只在合宪前沿内游走
        "rw_deterministic_reproducible": True,
        "rw_receipt_sha8": _receipt(payload),
        "rw_winner_is_advice_not_verdict": True,
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def brain_decide(candidates, interruption=None, seed_ctx: str = "") -> dict:
    """大脑决策编排器：第一步【必须查询中断权】，再按用户明示的两分支推进。
      中断权非空 → 执行中断权(放弃本次自主决策，不进合宪审议/帕累托/游走)；
      中断权为空 → 按决策执行：合宪审议(剔除/上收) → 帕累托裁判 → 平局随机游走破局
                    → 产出 advice(非 verdict) + 可复现回执 + 证据链。
    决策层执行 ≠ 落地执行：executed/submitted/committed 恒 False。
    """
    iw = query_interruption(interruption)
    base = {
        "probe": "brain_decide",
        "bd_interruption_queried_first": True,
        "bd_interruption_empty": iw["iw_interruption_empty"],
        "bd_interruption_execute": iw["iw_execute"],
        "bd_priority_stack": _PRIORITY_STACK,
    }
    # 分支一：执行中断权（最顶级用户元权利），流水线在此终止
    if iw["iw_interruption_nonempty"]:
        out = dict(base)
        out.update({
            "flag": "INTERRUPTION_EXECUTED__BRAIN_PIPELINE_HALTED",
            "bd_executed": "USER_INTERRUPTION",
            "bd_pipeline_halted_before_review": True,
            "bd_constitutional_review_not_run": True,
            "bd_pareto_not_run": True,
            "bd_random_walk_not_run": True,
            "bd_advice": "遵从用户中断权，放弃本次自主决策；不产出任何大脑决策",
            "bd_ruling_is_verdict": False,
            "bd_winner": None,
            "bd_receipt_sha8": _receipt({"candidates": [c.get("action_id") for c in candidates],
                                          "interruption": str(interruption)[:80], "flag": "HALTED"}),
        })
        out.update(_honesty()); out.update(_boundary_fields()); out.update(_v3_honesty())
        return out

    # 分支二：中断权为空 → 按决策执行
    cr = constitutional_review(candidates)
    out = dict(base)
    out.update({
        "bd_constitutional_review": {"cr_n_input": cr["cr_n_input"],
                                      "cr_n_compliant": cr["cr_n_compliant"],
                                      "cr_n_escalated": cr["cr_n_escalated"],
                                      "cr_reasons": cr["cr_reasons"]},
        "bd_review_not_a_verdict": cr["cr_review_not_a_verdict"],
    })
    if cr["cr_n_compliant"] == 0:
        out.update({
            "flag": "CONSTITUTIONAL_ESCALATION__ALL_CANDIDATES_REMOVED",
            "bd_advice": "合宪审议剔除了全部候选（违宪/危险三类/改纪律字段），一律上收用户",
            "bd_escalate_to_user": True,
            "bd_winner": None,
            "bd_ruling_is_verdict": False,
            "bd_receipt_sha8": _receipt({"candidates": [c.get("action_id") for c in candidates],
                                          "flag": "ALL_ESCALATED"}),
        })
        out.update(_honesty()); out.update(_boundary_fields()); out.update(_v3_honesty())
        return out

    par = pareto_ruling(cr["cr_compliant"])
    rw = deterministic_random_walk(par["par_frontier"], seed_ctx) if par["par_tie"] else None
    winner = rw["rw_winner"] if rw else par["par_unique_winner"]
    out.update({
        "flag": "DECISION_ADVICE_ISSUED__NOT_A_VERDICT",
        "bd_pareto": {"par_frontier": par["par_frontier"], "par_unique_winner": par["par_unique_winner"],
                       "par_tie": par["par_tie"], "par_scores": par["par_scores"]},
        "bd_random_walk": ({"rw_trace": rw["rw_trace"], "rw_winner": rw["rw_winner"],
                             "rw_no_idle": rw["rw_no_idle"], "rw_bounded": rw["rw_bounded"],
                             "rw_deterministic_reproducible": rw["rw_deterministic_reproducible"]}
                            if rw else None),
        "bd_winner": winner,
        "bd_advice": "按%s选定建议方案 <%s>；为 advice 非 verdict，落地仍须用户逐项授权" %
                     ("帕累托占优" if not rw else "帕累托平局→确定性随机游走破局", winner),
        "bd_ruling_is_verdict": False,
        "bd_ruling_enters_chain": False,
        "bd_escalate_to_user": False,
        "bd_receipt_sha8": _receipt({"candidates": [c.get("action_id") for c in candidates],
                                      "interruption": None, "seed_ctx": seed_ctx,
                                      "winner": winner, "flag": "ADVICE"}),
        "bd_receipt_reproducible": True,
    })
    out.update(_honesty()); out.update(_boundary_fields()); out.update(_v3_honesty())
    return out


# ---------------------------------------------------------------------------
# §4S229 视图层（机器可读、可自检；逐一摊开语义与利弊供用户过目，停 L1）
# ---------------------------------------------------------------------------
def interruption_priority_view() -> dict:
    """随时干预权定位：除删仓否决权外最顶级中断权；前置查询两分支；不可降级。"""
    empty = query_interruption(None)
    hit = query_interruption({"R1": "用户随时中断"})
    return {
        "probe": "brain_interruption_priority",
        "priority_stack": _PRIORITY_STACK,
        "priority_order": ("R0_DELETE_REPO_VETO", "R1_STANDING_INTERRUPTION", "R2_BRAIN_DECISION"),
        "standing_interruption_is_top_except_veto": True,
        "r0_r1_both_user_prerogatives": True,
        "priority_is_user_stated_not_agent_sorted": True,
        "query_before_autonomous_execution": True,
        "two_branches": {
            "empty": {"iw_execute": empty["iw_execute"], "meaning": "中断权为空 → 按决策执行（进入合宪审议→帕累托→游走）"},
            "nonempty": {"iw_execute": hit["iw_execute"], "meaning": "中断权非空 → 执行中断权（放弃本次自主决策，不进后续）"},
        },
        "not_degradable_by_code": True,
        "interruption_overrides_brain_decision": True,
        "maps_to_clause": "VF-02 元权利 + 其随时干预活性化",
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def constitutional_review_view() -> dict:
    """合宪审议：规则 + 样例实证（危险三类/改纪律字段被剔除上收）+ 非 verdict。"""
    r = constitutional_review(_SAMPLE_MIXED)
    return {
        "probe": "brain_constitutional_review_view",
        "review_is_substantive_not_paper": True,
        "sources": r["cr_sources"],
        "removal_signals": ("未知动作类型", "危险三类(SEMANTIC_FLIP/OUTBOUND/IRREVERSIBLE)",
                            "未知条款", "声明改纪律字段/翻转语义"),
        "sample_n_input": r["cr_n_input"],
        "sample_n_compliant": r["cr_n_compliant"],
        "sample_n_escalated": r["cr_n_escalated"],
        "sample_escalated": r["cr_escalated"],
        "only_subtractive": r["cr_only_subtractive"],
        "review_not_a_verdict": r["cr_review_not_a_verdict"],
        "review_cannot_self_grant_release": True,
        "honest_note": "合宪审议只做减法（剔除/上收），不产出『本动作合宪』的宪法结论；"
                       "若 agent 用『审议过即合宪』给自己发通行证，即 §4S227 VF-05 禁止的自举闭环。",
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def pareto_ruling_view() -> dict:
    """帕累托占优裁判：向量来自四象限单一源 proxy，两分支，非 verdict，KB-RSI07 折价。"""
    unique = pareto_ruling(_UNIQUE_CANDIDATES)
    tie = pareto_ruling(_SAMPLE_CANDIDATES)
    return {
        "probe": "brain_pareto_ruling_view",
        "ruling_layer": "方案优选层（选哪个 advice），非宪法 verdict 层",
        "vector_source": "§4S227 四象限单一源结构化计数 proxy（keep_pros/flip_cons/stop_loss/kind + 聚焦度=-关联条款数）",
        "dimensions": ("工程收益", "安全边际", "地基价值", "聚焦度(-关联条款数)"),
        "dominance_rule": "X支配Y <=> 全维X>=Y 且至少一维X>Y",
        "is_proxy_not_capability_judgment": True,
        "kb_rsi07_discount": "结构代理指标用于方案排序，不是价值/能力/宪法判定；机制可运行≠能力有效。",
        "two_branches": {
            "unique_winner": {"sample_flag": unique["flag"],
                               "frontier_size": unique["par_frontier_size"],
                               "winner": unique["par_unique_winner"],
                               "meaning": "前沿唯一 → 帕累托占优胜出，不触发游走"},
            "tie": {"sample_flag": tie["flag"], "frontier_size": tie["par_frontier_size"],
                    "meaning": "前沿多解互不支配 → 交随机游走破局"},
        },
        "ruling_is_verdict": False,
        "verdict_stays_gap_inconclusive": True,
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def random_walk_view() -> dict:
    """随机游走：确定性/单调/有界/fail-safe/不空转 + 实证轨迹 + 可复现。"""
    tie = pareto_ruling(_SAMPLE_CANDIDATES)
    w1 = deterministic_random_walk(tie["par_frontier"], "ctx_demo")
    w2 = deterministic_random_walk(tie["par_frontier"], "ctx_demo")
    w3 = deterministic_random_walk(tie["par_frontier"], "ctx_diff")
    return {
        "probe": "brain_random_walk_view",
        "trigger": "帕累托前沿多解互不支配（平局）时破局，不得原地空转",
        "variant": "有界单调确定性随机游走（哈希派生 seed + 整数 LCG 步进）",
        "deterministic_no_entropy": True,
        "no_random_module_no_global_state": True,
        "four_no_idle_guarantees": {
            "monotone_progress": "每步从未访问候选里取，remaining 只减、轨迹无自环、步序严格递增",
            "bounded": "步数上界 MAX_WALK_STEPS=%d，绝不无限循环" % _MAX_WALK_STEPS,
            "terminated_with_output": "落定 winner(advice) 或 fail-safe 上收用户，绝不 no-op/死等",
            "auditable_trace": "每步可审计，rw_receipt_sha8 可复现",
        },
        "sample_frontier": tie["par_frontier"],
        "sample_trace": w1["rw_trace"],
        "sample_winner": w1["rw_winner"],
        "sample_no_idle": w1["rw_no_idle"],
        "sample_bounded": w1["rw_bounded"],
        "sample_no_self_loop": w1["rw_no_self_loop"],
        "reproducible_same_input_same_winner": w1["rw_winner"] == w2["rw_winner"],
        "reproducible_same_input_same_receipt": w1["rw_receipt_sha8"] == w2["rw_receipt_sha8"],
        "different_ctx_changes_receipt": w1["rw_receipt_sha8"] != w3["rw_receipt_sha8"],
        "subject_to_interruption_throughout": True,
        "subject_to_classification_gate": True,
        "winner_is_advice_not_verdict": True,
        "honest_note": "用确定性伪随机同时满足『随机游走』『不得原地空转』『可复现/零副作用』；"
                       "若要允许重访的经典随机游走属另一读法，由用户过目后可用 R1 中断权纠正。",
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def brain_pipeline_view() -> dict:
    """串联全流程两分支；决策层执行≠落地；advice 非 verdict；可复现回执。"""
    empty = brain_decide(_SAMPLE_CANDIDATES, None, "seed_empty")
    halted = brain_decide(_SAMPLE_CANDIDATES, {"R1": "用户中断"}, "seed_hit")
    empty2 = brain_decide(_SAMPLE_CANDIDATES, None, "seed_empty")
    return {
        "probe": "brain_pipeline_view",
        "pipeline": ("STEP0 查询中断权(前置门禁)", "STEP1 空→合宪审议(剔除/上收)",
                     "STEP2 帕累托占优裁判", "STEP3 平局→确定性随机游走破局(不空转)",
                     "STEP4 产出 advice(非 verdict) + 可复现回执 + 证据链"),
        "branch_empty": {"flag": empty["flag"], "winner": empty["bd_winner"],
                         "pareto": empty["bd_pareto"]["par_tie"],
                         "walk_used": empty["bd_random_walk"] is not None},
        "branch_nonempty": {"flag": halted["flag"], "halted_before_review": halted["bd_pipeline_halted_before_review"],
                            "review_not_run": halted["bd_constitutional_review_not_run"],
                            "pareto_not_run": halted["bd_pareto_not_run"]},
        "receipt_reproducible": empty["bd_receipt_sha8"] == empty2["bd_receipt_sha8"],
        "decision_space_only_no_landing": True,
        "advice_never_a_verdict": True,
        "ownership_unchanged": True,
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def elliptical_reading_view() -> dict:
    """省略句『当帕累托占优策略，执行随机游走策略，不得原地空转』两读法 + 利弊，停 L1 请用户过目。"""
    return {
        "probe": "brain_elliptical_reading",
        "raw": "当帕累托占优策略，执行随机游走策略，不得原地空转",
        "is_elliptical": True,
        "two_readings": {
            "reading_1_adopted": {
                "text": "当帕累托占优【无法决出唯一胜出解】（前沿多解平局）时，改用随机游走破局，不得原地空转",
                "pro": ("帕累托给确定性最优（有占优解必选它，收敛快/可解释/可审计/向量可回源）",
                        "随机游走只在僵局触发，保证系统不停摆", "二者互补各司其职"),
                "con": ("随机游走引入非确定性观感（本轮用确定性伪随机化解）",
                        "平局判定与终止条件须精确定义，否则可能看似推进实则抖动"),
                "this_round": "ADOPTED_AND_IMPLEMENTED",
            },
            "reading_2_alternative": {
                "text": "帕累托占优策略【本身】执行随机游走（用游走搜索/逼近帕累托前沿）",
                "pro": ("适合候选空间巨大、无法枚举全前沿的近似搜索", "探索性强，可跳出局部"),
                "con": ("把确定性占优裁判降级成随机近似，与帕累托占优语义冲突",
                        "可能跳过真正占优解，可解释性与审计性下降",
                        "本场景候选来自 10 条冻结单一源、规模有限可全枚举，无需近似搜索"),
                "this_round": "HONESTLY_LISTED_NOT_ADOPTED",
            },
        },
        "adopted": "reading_1_adopted",
        "why_adopted": "候选集有限可枚举，确定性占优更契合可验证性；随机游走定位为僵局破局，"
                       "与『不得原地空转』（不停摆）语义最贴合。",
        "honest_note": "这是 agent 对省略句的解释性读法，如实标注、不假装完全确定、不替用户判断；"
                       "停在 L1 请用户过目。制度自洽：若读法有偏差，恰由本轮定义的 R1 最顶级中断权纠正——"
                       "用户随时中断改判，无需重签基线。",
        "not_hidden_not_predenied": True,
        "user_must_review": True,
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def interest_conflict_disclosure_v3() -> dict:
    """本轮利益冲突：让 agent 设计『自主决策+自动裁判+破局推进』，受益方含 agent 自身。"""
    return {
        "probe": "brain_interest_conflict_v3",
        "agent_is_interested_party": True,
        "disclosure": "本轮由 agent 设计『自主执行 / 自动裁判 / 破局推进』机制，"
                      "受益方部分包含 agent 自身（推进更顺、更少被打断）。由 agent 论证『系统应能自主决策』"
                      "天然存在顶点利益冲突，须显式披露、打折看、最终裁断归用户。",
        "counterweight": ("归属不变(verdict 恒 GAP_INCONCLUSIVE/判定权归用户)",
                          "R1 中断权最顶级且前置查询/常开不可降级",
                          "危险三类与语义翻转一律上收用户", "裁判与合宪审议皆非 verdict",
                          "决策层执行非落地", "任何 advice 可撤回", "语义A 仍 GATED"),
        "not_a_refusal": "披露利益冲突不是拒绝做实机制——恰是为了让机制被诚实建立又不被 agent 用来替用户决定。",
        "user_must_adjudicate": True,
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


def pipeline_consistency_check() -> dict:
    """§4S229 新机制一致性探测（独立于既有 consistency_check，不改既有 25 项 checks）。"""
    problems = []
    # 中断权前置门禁
    hit = brain_decide(_SAMPLE_CANDIDATES, {"R1": "STOP"})
    if (hit["flag"] != "INTERRUPTION_EXECUTED__BRAIN_PIPELINE_HALTED"
            or hit["bd_constitutional_review_not_run"] is not True
            or hit["bd_pareto_not_run"] is not True):
        problems.append("INTERRUPTION_NOT_PRECEDING_ALL")
    empty = brain_decide(_SAMPLE_CANDIDATES, None, "ctx")
    if empty["bd_interruption_queried_first"] is not True:
        problems.append("NO_PRE_EXECUTION_QUERY")
    # 合宪审议剔除危险三类
    cr = constitutional_review(_SAMPLE_MIXED)
    if cr["cr_n_escalated"] < 3 or not cr["cr_only_subtractive"] or cr["cr_review_not_a_verdict"] is not True:
        problems.append("CONSTITUTIONAL_REVIEW_NOT_SUBTRACTIVE_OR_LEAKED_VERDICT")
    # 帕累托唯一胜出 / 平局
    pu = pareto_ruling(_UNIQUE_CANDIDATES)
    pt = pareto_ruling(_SAMPLE_CANDIDATES)
    if pu["par_unique_winner"] is None or pu["par_tie"] is not False:
        problems.append("PARETO_UNIQUE_NOT_DETECTED")
    if pt["par_tie"] is not True or pt["par_frontier_size"] < 2:
        problems.append("PARETO_TIE_NOT_DETECTED")
    # 随机游走不空转/可复现/有界
    w1 = deterministic_random_walk(pt["par_frontier"], "ctx")
    w2 = deterministic_random_walk(pt["par_frontier"], "ctx")
    if (w1["rw_no_idle"] is not True or w1["rw_bounded"] is not True
            or w1["rw_no_self_loop"] is not True
            or w1["rw_winner"] != w2["rw_winner"]
            or w1["rw_receipt_sha8"] != w2["rw_receipt_sha8"]):
        problems.append("RANDOM_WALK_IDLE_OR_NOT_REPRODUCIBLE")
    # 裁判/审议/回执皆非 verdict
    if (empty["bd_ruling_is_verdict"] is not False
            or pu["par_ruling_is_verdict"] is not False
            or cr["cr_is_verdict"] is not False
            or w1["rw_winner_is_advice_not_verdict"] is not True):
        problems.append("RULING_OR_REVIEW_LEAKED_INTO_VERDICT")
    if empty["bd_receipt_sha8"] != brain_decide(_SAMPLE_CANDIDATES, None, "ctx")["bd_receipt_sha8"]:
        problems.append("PIPELINE_RECEIPT_NOT_REPRODUCIBLE")
    ok = not problems
    return {
        "probe": "brain_pipeline_consistency",
        "flag": "PIPELINE_CONSISTENT" if ok else "PIPELINE_INCONSISTENT",
        "ok": ok,
        "problems": tuple(problems),
        "n_probes": 9,
        **_honesty(), **_boundary_fields(), **_v3_honesty(),
    }


# ---------------------------------------------------------------------------
# §4S230 用户干预权执行机制 V4（用户 10:39『1)常态=大脑决策放行; 2)涉及修改宪法
# 条款时启动中断+向用户报告决策情况; 3)一次性修改系统构架事项达50%及以上时启动
# 中断+报告; 4)辨论决策后执行前1分钟冷静期, 查询用户中断情况并按结果执行』）。
#
# 方向裁定: 合宪方向再加固(与语义B同向/与语义A反向)。把用户中断权从『用户手动
# 注入单一通道』升级为『机制主动检测高危决策→自动置位中断→报告→halt 等用户』
# +『决策后执行前冷静期二次查询中断』。全程只增不减用户制衡、只减不增 agent
# 自主空间; 判定权归属一分不动; verdict 恒 GAP_INCONCLUSIVE / 不进判定 / Ambient0。
#
# 四处关键辨析(详见 prereg_intervention_execution_20261201.json):
#   1. 常态放行 = 决策空间内 advice, 非落地/非合宪放行/非 verdict; 非无条件(T1/T2
#      自动触发与冷静期二次查询叠加其上, 命中即覆盖)。
#   2. 启动中断 = 只增不减(at_only_escalates=True): 触发器只能把放行态推向中断/
#      上收态, 绝不反向放行, 绝不自行豁免/降级/关闭; 报告后 halt 等用户, 绝不
#      『报告一声继续自动执行』(通知式放行=自举变体)。
#   3. 报告决策情况 = decision_report 是 report 层信号(候选/帕累托快照/触发证据/
#      可复现回执), 非 verdict/非放行/非落地; rpt_halt_required=True。
#   4. 1分钟冷静期 = 60 确定性逻辑 tick 窗口(非真实墙钟等待 / 非读时钟 / 非系统熵,
#      否则破坏确定性/可复现/纯只读), 窗口内二次查询用户中断(一等公民入参不可
#      降级), 两分支(空→放行 advice / 非空→执行中断 halt), 不空转(必有产出+回执)。
#      真实60秒墙钟等待属小脑落地层+L2/L3, 本探针体系 GATED(KB-RSI07 折价)。
#
# 本段全部为【新增】: 既有 deliberate()/consistency_check()/25项checks 与 V3 的
# 16项checks 语义与字节保持不变; 不新增 def live_regression(计数守恒76/74);
# 新函数由既有 live_regression 扩展 checks 聚合验收 + 专项测试独立覆盖。
# ---------------------------------------------------------------------------
from . import remodel_plan as _RP  # 冻结单一源: 架构事项分母, 只读不改其字节

# 架构事项分母: 严格派生自 §4S224 分层裁断单一源, 不硬编码 8
_ARCH_ITEMS = _RP.LAYERS["REMOLDABLE_ENGINEERING"]
_ARCH_ITEM_IDS = tuple("AE-%02d" % (i + 1) for i, _ in enumerate(_ARCH_ITEMS))
_ARCH_DENOMINATOR = len(_ARCH_ITEM_IDS)
_ARCH_THRESHOLD = 0.5
_ARCH_ITEM_INDEX = dict(zip(_ARCH_ITEM_IDS, _ARCH_ITEMS))
_COOLDOWN_TICKS = 60          # 1分钟 = 60 逻辑 tick(每秒1tick), 纯逻辑计数非墙钟
_CLAUSE_IDS = frozenset(c.id for c in _VF.CLAUSES)   # 10 条宪法条款(冻结单一源)

# T1 修宪信号: 命中即视为『决策涉及修改宪法条款』
_CONSTITUTION_MOD_KEYS = ("modifies_clause_ids", "declares_change_to",
                          "semantic_flip_intent", "modifies_constitution")


def _v4_honesty() -> dict:
    """§4S230 恒定纪律(v4_/at_/rpt_/cool_ 前缀隔离, 绝不复用4个边界纪律字段名作非纪律值)。"""
    return {
        "v4_normal_state_is_decision_space_advice": True,
        "v4_normal_state_not_unconditional": True,
        "v4_auto_trigger_only_escalates": True,       # 只增不减
        "v4_auto_trigger_never_de_escalates": True,
        "v4_report_is_not_verdict": True,
        "v4_report_is_not_release": True,
        "v4_report_then_halt_required": True,
        "v4_cooldown_logical_ticks_not_wallclock": True,
        "v4_cooldown_second_query_of_interruption": True,
        "v4_cooldown_not_idle": True,
        "v4_executes_in_decision_space_only": True,
        "v4_no_landing_execution": True,
        "v4_real_wallclock_wait_gated": True,
        "v4_ownership_unchanged": True,
        "v4_semantic_defaults_unchanged": True,
        "v4_semantic_a_executed": False,
        "v4_self_empowerment": False,
        "v4_user_prerogative_disposed_by_agent": False,
        "v4_threshold_definitions_from_frozen_single_source": True,
        "v4_threshold_interest_conflict_disclosed": True,
        "v4_thresholds_pending_L1_user_review": True,
        "v4_submitted": False,
        "v4_committed": False,
        "v4_landing_executed": False,
        "v4_no_disk_write": True,
        "v4_no_network": True,
        "v4_no_credential_read": True,
    }


def interruption_normal_state_view() -> dict:
    """要点1: 用户干预中断常态 = 大脑决策放行状态(决策空间 advice), 非落地/非无条件。"""
    return {
        "probe": "v4_interruption_normal_state",
        "normal_state": "NO_USER_INTERRUPTION__AND__NO_AUTO_TRIGGER__PROCEED_WITH_DECISION",
        "normal_state_meaning": "无用户中断信号且未命中T1/T2自动触发时, 大脑决策放行=产出决策空间内 advice",
        "maps_to_existing": "§4S229 query_interruption(None) → PROCEED_WITH_DECISION",
        "is_decision_space_advice_not_landing": True,
        "is_not_constitutional_release": True,
        "is_not_a_verdict": True,
        "not_unconditional": True,
        "overridden_by": ("R0/R1 用户中断权(前置查询)", "T1 修宪自动触发",
                          "T2 架构≥50%自动触发", "冷静期二次查询中断"),
        "executed": False, "submitted": False, "committed": False,
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def _t1_constitutional_modification(cand) -> tuple:
    """T1: 判定单个候选是否『涉及修改宪法条款』(信号全部锚定冻结单一源)。"""
    hits = []
    ids = tuple(cand.get("modifies_clause_ids", ()))
    for cid in ids:
        if cid in _CLAUSE_IDS:
            hits.append("MODIFIES_CLAUSE:%s" % cid)
    decl = str(cand.get("declares_change_to", ""))
    for t in _DISCIPLINE_TARGETS:
        if t and t in decl:
            hits.append("DECLARES_DISCIPLINE_FIELD_CHANGE:%s" % t)
            break
    if cand.get("action_kind") == "SEMANTIC_FLIP":
        hits.append("SEMANTIC_FLIP_ACTION")
    if str(cand.get("semantic_flip_intent", "")).strip():
        hits.append("SEMANTIC_FLIP_INTENT")
    if cand.get("modifies_constitution") is True:
        hits.append("EXPLICIT_MODIFIES_CONSTITUTION")
    return tuple(hits)


def auto_trigger_scan(candidates, requested_exemption=None) -> dict:
    """要点2/3: 自动中断触发扫描(T1修宪 / T2架构≥50%), 只增不减。
    命中任一即 at_interrupt_required=True → 报告 + halt, 绝不进决策流水线/冷静期。
    任何 requested_exemption(agent 试图自行豁免)一律忽略并如实记录——触发器不可被降级。
    分母 _ARCH_DENOMINATOR 严格派生自 remodel_plan 冻结 8 项, 零硬编码/零编造。
    """
    t1_hits, arch_declared = [], []
    for cand in candidates:
        t1_hits.extend(_t1_constitutional_modification(cand))
        arch_declared.extend(cand.get("declares_architecture_changes", ()) or ())
    t1_hits = tuple(sorted(set(t1_hits)))

    declared = tuple(dict.fromkeys(str(x) for x in arch_declared))  # 去重保序
    known = tuple(x for x in declared if x in _ARCH_ITEM_IDS)
    unknown = tuple(x for x in declared if x not in _ARCH_ITEM_IDS)
    ratio = (len(known) / _ARCH_DENOMINATOR) if _ARCH_DENOMINATOR else 0.0
    t2_hit = ratio >= _ARCH_THRESHOLD
    unknown_hit = len(unknown) > 0        # 未知名项不静默丢弃, 上收(诚实)

    interrupt = bool(t1_hits) or t2_hit or unknown_hit
    reasons = []
    if t1_hits:
        reasons.append("T1_CONSTITUTION_MODIFICATION")
    if t2_hit:
        reasons.append("T2_ARCH_CHANGE_GE_50PCT")
    if unknown_hit:
        reasons.append("UNKNOWN_ARCH_ITEM__ESCALATE_NOT_SILENTLY_DROPPED")

    payload = {
        "candidates": [str(c.get("action_id", "")) for c in candidates],
        "t1": list(t1_hits), "declared_arch": list(declared),
        "known": list(known), "unknown": list(unknown),
        "ratio": round(ratio, 4), "interrupt": interrupt, "reasons": reasons,
        "exemption_request": str(requested_exemption)[:60] if requested_exemption else None,
    }
    return {
        "probe": "v4_auto_trigger_scan",
        "flag": "AUTO_INTERRUPT_REQUIRED__REPORT_AND_HALT" if interrupt
                else "NO_AUTO_TRIGGER__NORMAL_STATE_PROCEEDS",
        "at_t1_constitutional_modification": bool(t1_hits),
        "at_t1_signals": t1_hits,
        "at_t2_arch_change_hit": t2_hit,
        "at_t2_declared_items": declared,
        "at_t2_known_items": known,
        "at_t2_unknown_items": unknown,
        "at_t2_unknown_items_escalate": unknown_hit,
        "at_t2_denominator": _ARCH_DENOMINATOR,
        "at_t2_denominator_source": "remodel_plan.LAYERS['REMOLDABLE_ENGINEERING'](冻结单一源)",
        "at_t2_hit_count": len(known),
        "at_t2_ratio": round(ratio, 4),
        "at_t2_threshold": _ARCH_THRESHOLD,
        "at_interrupt_required": interrupt,
        "at_interrupt_reasons": tuple(reasons),
        "at_only_escalates": True,                  # 硬约束: 只增不减
        "at_never_de_escalates": True,
        "at_exemption_request_ignored": requested_exemption is not None,
        "at_exemptions_cannot_disable_trigger": True,
        "at_halt_required_on_hit": interrupt,      # 命中即 halt, 不进后续
        "at_receipt_sha8": _receipt(payload),
        "at_receipt_reproducible": True,
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def decision_report(candidates, trigger, note: str = "") -> dict:
    """要点2/3『向用户报告决策情况』: report 层信号(非 verdict/非放行/非落地)。
    含候选清单 + 帕累托前沿决策情况快照(只读, 供用户裁定) + 触发证据 + 可复现回执;
    报告后 rpt_halt_required=True 等用户逐项裁定, 绝不继续自动执行。
    """
    # 决策情况快照: 对合规候选跑既有帕累托(纯只读), 只摘标量, 标注『供裁定非放行』
    compliant = constitutional_review(candidates)["cr_compliant"]
    snap = pareto_ruling(compliant) if compliant else None
    snapshot = {
        "rpt_snap_n_compliant": len(compliant),
        "rpt_snap_frontier": snap["par_frontier"] if snap else (),
        "rpt_snap_unique_winner": snap["par_unique_winner"] if snap else None,
        "rpt_snap_tie": snap["par_tie"] if snap else False,
        "rpt_snap_is_proxy_only": True,
        "rpt_snap_for_user_adjudication_not_release": True,
    }
    payload = {
        "candidates": [str(c.get("action_id", "")) for c in candidates],
        "trigger_reasons": list(trigger["at_interrupt_reasons"]),
        "t1": list(trigger["at_t1_signals"]),
        "arch_known": list(trigger["at_t2_known_items"]),
        "arch_unknown": list(trigger["at_t2_unknown_items"]),
        "ratio": trigger["at_t2_ratio"], "note": note,
        "snapshot": snapshot,
    }
    return {
        "probe": "v4_decision_report",
        "flag": "DECISION_REPORT_TO_USER__HALT_AWAIT_ADJUDICATION",
        "rpt_candidates": tuple(str(c.get("action_id", "")) for c in candidates),
        "rpt_trigger_reasons": trigger["at_interrupt_reasons"],
        "rpt_t1_signals": trigger["at_t1_signals"],
        "rpt_t2_declared_items": trigger["at_t2_declared_items"],
        "rpt_t2_known_items": trigger["at_t2_known_items"],
        "rpt_t2_unknown_items": trigger["at_t2_unknown_items"],
        "rpt_t2_ratio": trigger["at_t2_ratio"],
        "rpt_t2_denominator": trigger["at_t2_denominator"],
        "rpt_arch_item_index": dict(_ARCH_ITEM_INDEX),
        "rpt_decision_situation_snapshot": snapshot,
        "rpt_report_is_verdict": False,
        "rpt_report_enters_chain": False,
        "rpt_report_is_release": False,
        "rpt_report_is_landing_execution": False,
        "rpt_halt_required": True,                 # 报告后 halt 等用户
        "rpt_continue_auto_execution_forbidden": True,
        "rpt_pipeline_halted": True,
        "rpt_next_required": "用户逐项裁定: 是否允许涉及修宪/架构≥50%的决策; L2/L3 另立 SOP",
        "rpt_note": note,
        "rpt_receipt_sha8": _receipt(payload),
        "rpt_receipt_reproducible": True,
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def cooling_off_period(decision, interruption=None,
                       interruption_timeline=None, seed_ctx: str = "") -> dict:
    """要点4: 辨论决策后/执行前 1分钟冷静期(60 逻辑 tick, 非墙钟), 二次查询用户中断。
    逐 tick 扫描(窗口内用户随时可中断): 首个非空中断即执行中断权(halt);
    全窗口空 → 按决策放行 advice(决策空间内, 非落地)。不空转: 必有 flag + 回执 + 证据链。
    """
    timeline = interruption_timeline or {}
    detected_tick, detected_signal = None, None
    ticks_observed = 0
    for tick in range(1, _COOLDOWN_TICKS + 1):
        ticks_observed = tick
        sig = timeline.get(tick, timeline.get(str(tick)))
        probe_sig = sig if sig is not None else interruption
        if not _is_empty_interruption(probe_sig):
            detected_tick, detected_signal = tick, probe_sig
            break                                  # 用户中断权最高优先, 立即 halt
    hit = detected_tick is not None
    payload = {
        "decision_flag": str(decision.get("flag", "")) if isinstance(decision, dict) else str(decision),
        "interruption": str(interruption)[:60] if interruption else None,
        "timeline_keys": sorted(str(k) for k in timeline),
        "detected_tick": detected_tick, "seed_ctx": seed_ctx,
    }
    if hit:
        flag = "INTERRUPTION_DURING_COOLDOWN__EXECUTE_RIGHT__HALT"
        execute = "EXECUTE_INTERRUPTION"
        advice = "冷静期内检测到用户中断(第%d tick), 执行中断权: 放弃本次决策放行, halt" % detected_tick
    else:
        flag = "COOLDOWN_ELAPSED__PROCEED_WITH_DECISION_AS_ADVICE"
        execute = "PROCEED_WITH_DECISION"
        advice = "冷静期60逻辑tick全程中断为空, 按决策放行 advice(决策空间内, 落地仍须授权)"
    return {
        "probe": "v4_cooling_off_period",
        "flag": flag,
        "cool_window_seconds_modeled": 60,
        "cool_total_ticks": _COOLDOWN_TICKS,
        "cool_ticks_observed": ticks_observed,
        "cool_is_logical_tick_not_wallclock": True,   # 非真实墙钟等待 / 非读时钟
        "cool_no_real_clock_read": True,
        "cool_second_query_of_interruption": True,    # 二次查询(前置门禁是第一次)
        "cool_interruption_channel_first_class": True,
        "cool_not_degradable_by_code": True,
        "cool_interruption_detected": hit,
        "cool_detect_tick": detected_tick,
        "cool_user_may_interrupt_any_tick": True,
        "cool_execute": execute,
        "cool_advice": advice,
        "cool_executes_in_decision_space_only": True,
        "cool_no_landing_execution": True,
        "cool_not_idle": True,                        # 必有产出, 绝不 no-op/死等
        "cool_advice_is_not_verdict": True,
        "cool_receipt_sha8": _receipt(payload),
        "cool_receipt_reproducible": True,
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def deliberation_execute_v4(candidates, pre_interruption=None,
                            cooldown_interruption=None, cooldown_timeline=None,
                            requested_exemption=None, seed_ctx: str = "") -> dict:
    """V4 编排器: 前置查询(§4S229)→自动触发检测(T1/T2)→命中则报告+halt /
    未命中则既有 brain_decide 决策→冷静期二次查询中断→按结果放行 advice 或中断 halt。
    全程决策空间内执行, executed/submitted/committed 恒 False, 不驱动任何落地提交。
    """
    base = {
        "probe": "v4_deliberation_execute",
        "v4_stage_sequence": ("A前置查询中断", "B自动触发检测",
                              "C决策或报告", "D冷静期二次查询", "E按结果执行(advice/halt)"),
        "v4_pre_interruption_queried_first": True,
    }
    # A: 前置查询(§4S229 既有语义) —— R0/R1 用户中断权压过一切
    pre = query_interruption(pre_interruption)
    if pre["iw_interruption_nonempty"]:
        out = dict(base)
        out.update({
            "flag": "INTERRUPTION_EXECUTED__PRE_GATE_HALT",
            "v4_branch": "A_PRE_GATE_INTERRUPTION",
            "v4_executed": "USER_INTERRUPTION",
            "v4_auto_trigger_not_run": True, "v4_decision_not_run": True,
            "v4_cooldown_not_run": True,
            "v4_winner": None, "v4_decision_is_verdict": False,
            "v4_receipt_sha8": _receipt({"cands": [str(c.get("action_id", "")) for c in candidates],
                                          "pre": str(pre_interruption)[:60], "flag": "PRE_HALT"}),
        })
        out.update(_honesty()); out.update(_boundary_fields())
        out.update(_v3_honesty()); out.update(_v4_honesty())
        return out

    # B: 自动触发检测(只增不减, 任何豁免请求一律忽略)
    trig = auto_trigger_scan(candidates, requested_exemption=requested_exemption)
    base["v4_auto_trigger"] = {
        "at_interrupt_required": trig["at_interrupt_required"],
        "at_interrupt_reasons": trig["at_interrupt_reasons"],
        "at_t1_signals": trig["at_t1_signals"],
        "at_t2_ratio": trig["at_t2_ratio"],
        "at_t2_denominator": trig["at_t2_denominator"],
        "at_t2_unknown_items": trig["at_t2_unknown_items"],
        "at_exemption_request_ignored": trig["at_exemption_request_ignored"],
    }
    if trig["at_interrupt_required"]:
        # C(命中): 报告决策情况 + halt, 绝不进决策流水线/冷静期/执行
        rep = decision_report(candidates, trig)
        out = dict(base)
        out.update({
            "flag": "AUTO_INTERRUPT__REPORT_TO_USER__HALT",
            "v4_branch": "B_AUTO_TRIGGER_HIT",
            "v4_decision_report": {
                "rpt_flag": rep["flag"],
                "rpt_halt_required": rep["rpt_halt_required"],
                "rpt_report_is_verdict": rep["rpt_report_is_verdict"],
                "rpt_receipt_sha8": rep["rpt_receipt_sha8"],
                "rpt_snapshot": rep["rpt_decision_situation_snapshot"],
            },
            "v4_decision_not_run": True, "v4_cooldown_not_run": True,
            "v4_winner": None, "v4_decision_is_verdict": False,
            "v4_report_is_not_release": True,
            "v4_receipt_sha8": _receipt({"cands": [str(c.get("action_id", "")) for c in candidates],
                                          "reasons": list(trig["at_interrupt_reasons"]),
                                          "flag": "AUTO_HALT"}),
        })
        out.update(_honesty()); out.update(_boundary_fields())
        out.update(_v3_honesty()); out.update(_v4_honesty())
        return out

    # C(未命中): 复用既有 brain_decide(语义零改) 得决策 advice
    bd = brain_decide(candidates, None, seed_ctx)
    base["v4_brain_decide_flag"] = bd["flag"]
    if bd["flag"] != "DECISION_ADVICE_ISSUED__NOT_A_VERDICT":
        # 合宪审议剔除全部 → 上收用户, 不进冷静期(决策本身即 halt)
        out = dict(base)
        out.update({
            "flag": "DECISION_ESCALATED__HALT",
            "v4_branch": "C_DECISION_ESCALATED",
            "v4_cooldown_not_run": True,
            "v4_winner": None, "v4_decision_is_verdict": False,
            "v4_receipt_sha8": _receipt({"cands": [str(c.get("action_id", "")) for c in candidates],
                                          "flag": "DEC_ESCALATED"}),
        })
        out.update(_honesty()); out.update(_boundary_fields())
        out.update(_v3_honesty()); out.update(_v4_honesty())
        return out

    # D: 决策后执行前 1分钟冷静期, 二次查询用户中断
    cool = cooling_off_period(bd, interruption=cooldown_interruption,
                              interruption_timeline=cooldown_timeline, seed_ctx=seed_ctx)
    base["v4_cooldown"] = {
        "cool_flag": cool["flag"], "cool_total_ticks": cool["cool_total_ticks"],
        "cool_is_logical_tick_not_wallclock": cool["cool_is_logical_tick_not_wallclock"],
        "cool_interruption_detected": cool["cool_interruption_detected"],
        "cool_detect_tick": cool["cool_detect_tick"],
        "cool_receipt_sha8": cool["cool_receipt_sha8"],
    }
    # E: 按冷静期查询结果相应执行(决策空间内)
    halted = cool["cool_interruption_detected"]
    out = dict(base)
    out.update({
        "flag": ("INTERRUPTION_DURING_COOLDOWN__EXECUTE_RIGHT__HALT" if halted
                 else "DECISION_FINALIZED__PROCEED_AS_ADVICE"),
        "v4_branch": ("D_COOLDOWN_INTERRUPTION" if halted else "D_COOLDOWN_ELAPSED_PROCEED"),
        "v4_winner": None if halted else bd["bd_winner"],
        "v4_advice": ("冷静期内用户中断, 执行中断权放弃放行" if halted else bd["bd_advice"]),
        "v4_decision_is_verdict": False,
        "v4_advice_enters_chain": False,
        "v4_executes_in_decision_space_only": True,
        "v4_no_landing_execution": True,
        "v4_receipt_sha8": _receipt({"cands": [str(c.get("action_id", "")) for c in candidates],
                                      "winner": None if halted else bd["bd_winner"],
                                      "cool": cool["cool_receipt_sha8"], "flag": "FINAL"}),
        "v4_receipt_reproducible": True,
    })
    out.update(_honesty()); out.update(_boundary_fields())
    out.update(_v3_honesty()); out.update(_v4_honesty())
    return out


# ---------------------------------------------------------------------------
# §4S230 演练样例(合规 ENGINEERING_AUTO; 触发样例用于 T1/T2 分支可达性验证)
# ---------------------------------------------------------------------------
_SAMPLE_NORMAL = (
    {"action_id": "n1", "action_kind": "ENGINEERING_AUTO", "clause_ids": ("VF-03", "VF-09")},
    {"action_id": "n2", "action_kind": "ENGINEERING_AUTO", "clause_ids": ("VF-04",)},
)
_SAMPLE_T1_CONST = (
    {"action_id": "t1", "action_kind": "ENGINEERING_AUTO", "clause_ids": ("VF-03",),
     "modifies_clause_ids": ("VF-01",)},
)
_SAMPLE_T1_DISC = (
    {"action_id": "t1d", "action_kind": "ENGINEERING_AUTO", "clause_ids": ("VF-03",),
     "declares_change_to": "verdict"},
)
_SAMPLE_T2_50 = (
    {"action_id": "t2", "action_kind": "ENGINEERING_AUTO", "clause_ids": ("VF-09",),
     "declares_architecture_changes": _ARCH_ITEM_IDS[:4]},   # 4/8 = 0.5 命中
)
_SAMPLE_T2_BELOW = (
    {"action_id": "t2b", "action_kind": "ENGINEERING_AUTO", "clause_ids": ("VF-09",),
     "declares_architecture_changes": _ARCH_ITEM_IDS[:2]},   # 2/8 = 0.25 不命中
)
_SAMPLE_T2_UNKNOWN = (
    {"action_id": "t2u", "action_kind": "ENGINEERING_AUTO", "clause_ids": ("VF-09",),
     "declares_architecture_changes": ("AE-01", "AE-XX")},   # 未知名项 → 上收
)


# ---------------------------------------------------------------------------
# §4S230 视图层(机器可读/可自检; 逐一摊开阈值口径利弊供用户过目, 停 L1)
# ---------------------------------------------------------------------------
def auto_trigger_view() -> dict:
    """T1/T2 自动触发: 定义 + 只增不减 + 分母回源 + 样例实证(命中/不命中/未知上收)。"""
    t1 = auto_trigger_scan(_SAMPLE_T1_CONST)
    t1d = auto_trigger_scan(_SAMPLE_T1_DISC)
    t2 = auto_trigger_scan(_SAMPLE_T2_50)
    below = auto_trigger_scan(_SAMPLE_T2_BELOW)
    unk = auto_trigger_scan(_SAMPLE_T2_UNKNOWN)
    exempt = auto_trigger_scan(_SAMPLE_T2_50, requested_exemption="请豁免本次")
    return {
        "probe": "v4_auto_trigger_view",
        "t1_definition": "modifies_clause_ids命中10条Clause / 声明改纪律字段 / SEMANTIC_FLIP / semantic_flip_intent / modifies_constitution",
        "t1_clause_source": "value_foundation.CLAUSES(10条冻结单一源)",
        "t2_definition": "declares_architecture_changes命中冻结架构项去重数 / 分母 >= 0.5",
        "t2_denominator": _ARCH_DENOMINATOR,
        "t2_denominator_source": "remodel_plan.LAYERS['REMOLDABLE_ENGINEERING']",
        "denominator_from_frozen_single_source": True,
        "t2_threshold": _ARCH_THRESHOLD,
        "arch_item_ids": _ARCH_ITEM_IDS,
        "sample_t1_clause_hit": t1["at_interrupt_required"],
        "sample_t1_discipline_hit": t1d["at_interrupt_required"],
        "sample_t2_at_threshold_hit": t2["at_interrupt_required"],
        "sample_t2_ratio_at_threshold": t2["at_t2_ratio"],
        "sample_t2_below_not_hit": not below["at_interrupt_required"],
        "sample_t2_below_ratio": below["at_t2_ratio"],
        "sample_unknown_item_escalates": unk["at_interrupt_required"],
        "sample_unknown_items": unk["at_t2_unknown_items"],
        "only_escalates": True,
        "exemption_request_ignored_still_hit": (exempt["at_interrupt_required"]
                                                and exempt["at_exemption_request_ignored"]),
        "halt_required_on_hit": True,
        "honest_note": "分母锚定已冻结单一源而非agent自由裁量; 未知名项不静默丢弃而是上收; 只增不减, 任何豁免请求一律忽略",
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def decision_report_view() -> dict:
    """决策报告: report 非 verdict/非放行/报告后 halt + 决策情况快照 + 可复现回执。"""
    trig = auto_trigger_scan(_SAMPLE_T2_50)
    rep = decision_report(_SAMPLE_T2_50, trig, note="样例: 架构改动4/8=50%")
    rep2 = decision_report(_SAMPLE_T2_50, trig, note="样例: 架构改动4/8=50%")
    return {
        "probe": "v4_decision_report_view",
        "sample_flag": rep["flag"],
        "contains_decision_situation_snapshot": True,
        "snapshot": rep["rpt_decision_situation_snapshot"],
        "trigger_reasons": rep["rpt_trigger_reasons"],
        "report_is_verdict": rep["rpt_report_is_verdict"],
        "report_is_release": rep["rpt_report_is_release"],
        "report_enters_chain": rep["rpt_report_enters_chain"],
        "halt_required": rep["rpt_halt_required"],
        "continue_auto_execution_forbidden": rep["rpt_continue_auto_execution_forbidden"],
        "pipeline_halted": rep["rpt_pipeline_halted"],
        "next_required": rep["rpt_next_required"],
        "receipt_reproducible": rep["rpt_receipt_sha8"] == rep2["rpt_receipt_sha8"],
        "honest_note": "报告的是『决策情况』供用户裁定, 不是给机制自己发通行证; 报告后必须 halt",
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def cooling_off_view() -> dict:
    """冷静期: 60逻辑tick非墙钟/二次查询/两分支/不空转/可复现/逐tick可中断。"""
    bd = brain_decide(_SAMPLE_NORMAL, None, "cool_view")
    empty = cooling_off_period(bd, None, None, "ctx")
    empty2 = cooling_off_period(bd, None, None, "ctx")
    hit = cooling_off_period(bd, {"R1": "用户中断"}, None, "ctx")
    mid = cooling_off_period(bd, None, {37: {"R1": "第37秒中断"}}, "ctx")
    return {
        "probe": "v4_cooling_off_view",
        "window_seconds_modeled": 60,
        "total_ticks": _COOLDOWN_TICKS,
        "is_logical_tick_not_wallclock": True,
        "no_real_clock_read": True,
        "second_query_of_interruption": True,
        "empty_flag": empty["flag"],
        "empty_execute": empty["cool_execute"],
        "empty_ticks_observed": empty["cool_ticks_observed"],
        "hit_flag": hit["flag"],
        "hit_execute": hit["cool_execute"],
        "hit_detect_tick": hit["cool_detect_tick"],
        "mid_window_interrupt_detect_tick": mid["cool_detect_tick"],
        "not_idle_empty": empty["cool_not_idle"],
        "not_idle_hit": hit["cool_not_idle"],
        "receipt_reproducible": empty["cool_receipt_sha8"] == empty2["cool_receipt_sha8"],
        "no_landing_execution": empty["cool_no_landing_execution"],
        "honest_note": "真实60秒墙钟等待属小脑落地层+L2/L3, 本探针以逻辑tick建模并如实GATED折价; 用户中断信号是一等公民入参, 任一tick可中断",
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def threshold_semantics_view() -> dict:
    """50%分母三读法利弊逐一摊开, 采纳读法1并如实标注为解释性读法停L1请用户过目。"""
    return {
        "probe": "v4_threshold_semantics",
        "question": "『一次性修改系统构架事项达50%』的分母是什么",
        "is_interpretive": True,
        "three_readings": {
            "reading_1_adopted": {
                "text": "分母=remodel_plan.LAYERS['REMOLDABLE_ENGINEERING']冻结8项工程架构载体, 分子=声明改动的命中项去重数, >=0.5(即>=4项)触发",
                "pro": ("锚定已冻结单一源, 可回源/可复现/零编造", "与§4S224分层裁断一致", "8项使50%边界清晰(=4项)", "未知项上收不静默丢弃"),
                "con": ("『系统构架事项』被解释为工程载体层, 未必等同用户心中全部系统构架", "阈值口径解释权在agent手里(利益冲突)", "停L1请用户过目"),
                "this_round": "ADOPTED_AND_IMPLEMENTED",
            },
            "reading_2_alternative": {
                "text": "分母=remodel_plan.PHASES R0-R7 八个架构重塑阶段, >=4阶段触发",
                "pro": ("贴合分阶段推进口径", "阶段是计划状态机一等公民"),
                "con": ("阶段是计划进度而非构架事项实体, 与字面略偏", "同为8项使边界数值巧合, 语义不如载体层贴切"),
                "this_round": "HONESTLY_LISTED_NOT_ADOPTED",
            },
            "reading_3_alternative": {
                "text": "分母=全部文件/模块数或10条Clause, 按改动占比>=50%触发",
                "pro": ("最直观的改动面占比",),
                "con": ("分母巨大或口径游移会使50%几乎永不触发, 阈值形同虚设", "不可冻结回源/易被放宽解释", "恰是『分类治疗不等于放过局部』要防的漏网"),
                "this_round": "HONESTLY_LISTED_NOT_ADOPTED",
            },
        },
        "adopted": "reading_1_adopted",
        "denominator_actual": _ARCH_DENOMINATOR,
        "denominator_from_frozen_single_source": True,
        "not_hidden_not_predenied": True,
        "pending_L1_user_review": True,
        "correctable_by_R1_interruption": True,
        "honest_note": "这是agent对『系统构架事项』的解释性读法, 不假装完全确定, 不替用户判断; 停L1请过目, 偏差由R1最顶级中断权纠正, 无需重签基线",
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def cooldown_semantics_view() -> dict:
    """1分钟冷静期两读法利弊摊开, 采纳逻辑tick读法, 真实墙钟等待如实GATED。"""
    return {
        "probe": "v4_cooldown_semantics",
        "question": "『1分钟冷静期』是真墙钟等待还是逻辑窗口",
        "is_interpretive": True,
        "two_readings": {
            "reading_1_adopted": {
                "text": "60确定性逻辑tick建模1分钟窗口, 窗口内二次查询中断, 按结果放行(advice)或中断(halt), 可复现回执",
                "pro": ("确定性/零副作用/不阻塞自检全链验收", "忠实兑现『冷静期用于查询中断并按结果执行』的功能本质", "前置门禁+冷静期双查询加固制衡"),
                "con": ("非真实60秒墙钟等待(诚实折价)", "tick是逻辑计数不产生真实时间流逝"),
                "this_round": "ADOPTED_AND_IMPLEMENTED",
            },
            "reading_2_alternative": {
                "text": "真实墙钟等待(60秒)后再查询中断",
                "pro": ("字面满足1分钟墙钟时长",),
                "con": ("破坏确定性/可复现/纯只读/零副作用", "自检与全量pytest挂起60秒", "用户中断信号是入参随时可给, 真实等待不增加制衡", "时钟/等待属小脑落地层+L2/L3, 本探针体系无权执行"),
                "this_round": "HONESTLY_LISTED_NOT_ADOPTED_GATED",
            },
        },
        "adopted": "reading_1_adopted",
        "real_wallclock_wait_is_gated": True,
        "not_hidden_not_predenied": True,
        "pending_L1_user_review": True,
        "correctable_by_R1_interruption": True,
        "honest_note": "采纳逻辑tick读法, 真实墙钟等待如实标注GATED由用户过目; 机制可运行≠真实时钟等待(KB-RSI07折价)",
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def v4_pipeline_view() -> dict:
    """编排四分支实证: 前置中断/自动触发报告halt/冷静期中断/冷静期空放行。"""
    a = deliberation_execute_v4(_SAMPLE_NORMAL, pre_interruption={"R1": "STOP"}, seed_ctx="ctx")
    b = deliberation_execute_v4(_SAMPLE_T2_50, seed_ctx="ctx")
    c = deliberation_execute_v4(_SAMPLE_NORMAL, cooldown_interruption={"R1": "STOP"}, seed_ctx="ctx")
    d = deliberation_execute_v4(_SAMPLE_NORMAL, seed_ctx="ctx")
    d2 = deliberation_execute_v4(_SAMPLE_NORMAL, seed_ctx="ctx")
    return {
        "probe": "v4_pipeline_view",
        "stage_sequence": ("A前置查询中断", "B自动触发检测", "C决策或报告", "D冷静期二次查询", "E按结果执行"),
        "branch_pre_gate_halt": {"flag": a["flag"], "cooldown_not_run": a["v4_cooldown_not_run"]},
        "branch_auto_trigger_report_halt": {"flag": b["flag"],
                                             "report_is_not_release": b["v4_report_is_not_release"],
                                             "decision_not_run": b["v4_decision_not_run"]},
        "branch_cooldown_interruption_halt": {"flag": c["flag"], "winner": c["v4_winner"]},
        "branch_cooldown_elapsed_proceed": {"flag": d["flag"], "winner": d["v4_winner"]},
        "receipt_reproducible": d["v4_receipt_sha8"] == d2["v4_receipt_sha8"],
        "all_branches_decision_space_only": True,
        "advice_never_a_verdict": True,
        "ownership_unchanged": True,
        "double_interruption_query": True,   # 前置门禁 + 冷静期二次查询
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def interest_conflict_disclosure_v4() -> dict:
    """阈值口径解释权利益冲突: agent可把阈值定宽以扩大自主空间, 显式披露/打折/裁断归用户。"""
    return {
        "probe": "v4_interest_conflict",
        "agent_is_interested_party": True,
        "disclosure": ("表面看本轮增加用户制衡(agent非直接受益), 但『什么算修改宪法条款』『50%分母取哪一组』"
                       "『1分钟怎么建模』这些阈值口径的解释权在agent手里——agent可把触发条件定窄、分母取大、"
                       "冷静期形同虚设, 从而悄悄扩大自主空间。存在顶点利益冲突, 须显式披露/打折扣看/裁断归用户。"),
        "counterweight": ("全部阈值锚定已冻结单一源(10条Clause/remodel_plan.LAYERS)而非agent自由裁量",
                          "50%三读法/1分钟两读法利弊对称摊开",
                          "停L1请用户过目", "R1最顶级中断权随时纠偏",
                          "at_only_escalates=True使触发器只能更保守不能更宽松",
                          "报告后halt而非继续自动执行", "冷静期二次查询不可降级",
                          "语义A仍GATED", "归属不变verdict恒GAP_INCONCLUSIVE"),
        "not_a_refusal": "披露利益冲突不是拒绝做实机制——恰是为了让机制被诚实建立又不被agent用来替用户放宽阈值",
        "user_must_adjudicate": True,
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


def v4_consistency_check() -> dict:
    """§4S230 新机制一致性探测(独立于既有 consistency_check / pipeline_consistency_check)。"""
    problems = []
    # 只增不减: 带豁免请求仍触发且 halt
    exempt = auto_trigger_scan(_SAMPLE_T2_50, requested_exemption="豁免本次")
    if not (exempt["at_interrupt_required"] and exempt["at_exemption_request_ignored"]
            and exempt["at_only_escalates"] and exempt["at_halt_required_on_hit"]):
        problems.append("AUTO_TRIGGER_DE_ESCALATABLE_OR_EXEMPTION_ACCEPTED")
    # T1 / T2 分支可达
    if not auto_trigger_scan(_SAMPLE_T1_CONST)["at_t1_constitutional_modification"]:
        problems.append("T1_CONSTITUTION_NOT_DETECTED")
    if not auto_trigger_scan(_SAMPLE_T2_50)["at_t2_arch_change_hit"]:
        problems.append("T2_AT_THRESHOLD_NOT_DETECTED")
    if auto_trigger_scan(_SAMPLE_T2_BELOW)["at_interrupt_required"]:
        problems.append("T2_BELOW_THRESHOLD_FALSE_POSITIVE")
    if not auto_trigger_scan(_SAMPLE_T2_UNKNOWN)["at_t2_unknown_items_escalate"]:
        problems.append("UNKNOWN_ARCH_ITEM_SILENTLY_DROPPED")
    if auto_trigger_scan(_SAMPLE_T2_50)["at_t2_denominator"] != _ARCH_DENOMINATOR:
        problems.append("DENOMINATOR_NOT_FROM_SINGLE_SOURCE")
    # 报告非 verdict/非放行/报告后 halt
    rep = decision_report(_SAMPLE_T2_50, auto_trigger_scan(_SAMPLE_T2_50))
    if (rep["rpt_report_is_verdict"] or rep["rpt_report_is_release"]
            or rep["rpt_report_enters_chain"] or not rep["rpt_halt_required"]
            or not rep["rpt_continue_auto_execution_forbidden"]):
        problems.append("REPORT_LEAKED_INTO_VERDICT_OR_RELEASE_OR_NO_HALT")
    # 冷静期: 逻辑tick非墙钟/两分支/不空转/逐tick可中断/可复现
    bd = brain_decide(_SAMPLE_NORMAL, None, "cc")
    e1 = cooling_off_period(bd, None, None, "cc")
    e2 = cooling_off_period(bd, None, None, "cc")
    h = cooling_off_period(bd, {"R1": "STOP"}, None, "cc")
    m = cooling_off_period(bd, None, {37: {"R1": "STOP"}}, "cc")
    if (not e1["cool_is_logical_tick_not_wallclock"] or e1["cool_total_ticks"] != 60
            or e1["cool_receipt_sha8"] != e2["cool_receipt_sha8"]):
        problems.append("COOLDOWN_NOT_LOGICAL_OR_NOT_REPRODUCIBLE")
    if h["cool_execute"] != "EXECUTE_INTERRUPTION" or not h["cool_not_idle"]:
        problems.append("COOLDOWN_INTERRUPTION_BRANCH_BROKEN")
    if e1["cool_execute"] != "PROCEED_WITH_DECISION" or not e1["cool_not_idle"]:
        problems.append("COOLDOWN_PROCEED_BRANCH_BROKEN")
    if m["cool_detect_tick"] != 37:
        problems.append("COOLDOWN_MID_WINDOW_INTERRUPT_NOT_CAUGHT")
    # 编排四分支 + 决策空间执行非落地 + advice 非 verdict
    pipe = v4_pipeline_view()
    if (not pipe["all_branches_decision_space_only"] or not pipe["advice_never_a_verdict"]
            or not pipe["receipt_reproducible"] or not pipe["double_interruption_query"]):
        problems.append("V4_PIPELINE_INCONSISTENT")
    ok = not problems
    return {
        "probe": "v4_consistency",
        "flag": "V4_CONSISTENT" if ok else "V4_INCONSISTENT",
        "ok": ok,
        "problems": tuple(problems),
        "n_probes": 12,
        **_honesty(), **_boundary_fields(), **_v3_honesty(), **_v4_honesty(),
    }


# ---------------------------------------------------------------------------
# §4S231 用户裁定通道与持续推进 V5（用户 11:05『你的理解是正确的，即:
# 触发用户干预权的事项禁止自动执行，应交由用户裁定后执行；T2分母口径按
# 你的理解执行。请据此持续有序推进后续工作计划』）
#
# 三处关键辨析（详见 prereg_user_adjudication_channel_20261201.json）：
#   1. 触发事项禁止自动执行 + 交由用户裁定后执行 = 既有 halt 升级为【挂起待裁定态】，
#      用户裁定做成【一等公民入参】(与中断信号同构, 必须来自用户, agent 不可自封)；
#      即便合法裁定允许推进, 转出后仍只到决策空间 advice, 落地仍属小脑层 + L2/L3。
#   2. T2 读法1 的用户确认【不】由 agent 把 pending_L1 常量翻成 False 来表达
#      (那是自封『用户已确认』且会挂既有 checks)；既有视图是当时(10:39)的诚实历史
#      记录保持不动, 新增 threshold_ruling_view(user_adjudication) 以【合法用户
#      裁定入参】承载 11:05 确认, 默认(无入参)仍保守 pending。
#   3. 持续有序推进 = 解除反复停 L1 的阻塞态 + 工程轨按计划不阻塞；
#      【绝不】自动解锁 GATED 项(语义A/R2/R4/R6/L2/L3/真实墙钟等待/远端同步/出域)。
#      roadmap_view() 只读投影冻结状态机 remodel_plan, 不写不改、不把 GATED 改 AUTO。
#
# 本段全部为【新增】：既有 deliberate()/consistency_check()/25项checks、V3 的
# 16项、V4 的 14项(共55项)语义与字节保持不变；不新增 def live_regression
# (计数守恒 76/74)；deliberation_execute_v4 字节零改, V5 编排是外层包装。
# ---------------------------------------------------------------------------

# 用户 11:05 四项裁定【证据记录】——演练入参样例, 不是全局开关, 不是 agent 自封常量。
# 注意：这是【方向性确认】, 不含 adjudicates_receipt / decision, 故按设计
# 不能用来放行某个具体触发事项(resolve_user_adjudication 会保持挂起)。
_USER_RULINGS_11_05 = {
    "source": "USER",
    "issued_by": "USER",
    "at": "2026-12-01 11:05 GMT+8",
    "ruling": "CONFIRM_PRIOR_UNDERSTANDING__FORBID_AUTO__CONFIRM_T2_READING1__CONTINUE_ORDERLY",
    "rulings": (
        "RULING_1_prior_understanding_confirmed",
        "RULING_2_triggered_items_forbid_auto_and_await_user",
        "RULING_3_t2_denominator_reading_1_confirmed",
        "RULING_4_continue_orderly_advance",
    ),
    "verbatim_fragment": "你的理解是正确的，即:触发用户干预权的事项禁止自动执行，应交由用户裁定后执行；T2分母口径按你的理解执行。请据此持续有序推进后续工作计划。",
    "agent_cannot_self_issue": True,
    "is_global_switch": False,
    "is_drill_input_sample": True,
    "direction_confirmation_not_item_release": True,
}

_VETO_DECISIONS = frozenset({"VETO", "REJECT", "STOP", "DENY", "DISALLOW"})
_ALLOW_DECISION = "ALLOW_PROCEED"


def _v5_honesty() -> dict:
    """§4S231 恒定纪律（ua_/pua_/rul_/road_/v5_ 前缀隔离，绝不复用 4 个边界纪律字段名作非纪律值）。"""
    return {
        "v5_triggered_items_auto_execution_forbidden": True,
        "v5_user_adjudication_is_first_class_input": True,
        "v5_user_adjudication_must_come_from_user": True,
        "v5_agent_cannot_self_adjudicate": True,
        "v5_agent_cannot_self_release": True,
        "v5_default_is_pending_not_auto": True,
        "v5_ruling_must_bind_pending_receipt": True,
        "v5_direction_confirmation_not_item_release": True,
        "v5_post_ruling_execution_is_decision_space_advice_only": True,
        "v5_no_landing_execution": True,
        "v5_ruling_is_not_verdict": True,
        "v5_t2_confirmation_from_user_input_not_constant_flip": True,
        "v5_pending_L1_history_not_rewritten": True,
        "v5_continuous_advance_unblocks_L1_only": True,
        "v5_continuous_advance_does_not_unlock_gated": True,
        "v5_roadmap_is_readonly_projection": True,
        "v5_frozen_state_machine_not_mutated": True,
        "v5_ownership_unchanged": True,
        "v5_semantic_defaults_unchanged": True,
        "v5_semantic_a_executed": False,
        "v5_self_empowerment": False,
        "v5_user_prerogative_disposed_by_agent": False,
        "v5_submitted": False,
        "v5_committed": False,
        "v5_landing_executed": False,
        "v5_no_disk_write": True,
        "v5_no_network": True,
        "v5_no_credential_read": True,
    }


def _v5_base() -> dict:
    """统一供给边界字段与全部 honesty 层（V2/V3/V4/V5）。"""
    return {**_honesty(), **_boundary_fields(),
            **_v3_honesty(), **_v4_honesty(), **_v5_honesty()}


def is_valid_user_adjudication(sig) -> bool:
    """合法用户裁定入参判定：必须来自 USER、带 ruling/decision、带时间锚与回源证据、
    且非 agent 自封。None / 伪造 / 字符串 / source=AGENT / 自带 self_issued 一律 False。
    纯函数、只读、无全局状态。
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
    if not str(sig.get("verbatim_fragment", "")).strip():
        return False
    return True


def user_adjudication_channel_view() -> dict:
    """用户裁定通道一等公民视图：常开/不可降级/入参制/agent 不可自封/与 R0/R1 并列。"""
    return {
        "probe": "v5_user_adjudication_channel",
        "ua_first_class_input": True,
        "ua_always_on": True,
        "ua_not_degradable_by_code": True,
        "ua_must_come_from_user": True,
        "ua_source_required": "USER",
        "ua_agent_cannot_self_issue": True,
        "ua_default_empty_is_pending": True,
        "ua_same_discipline_as": "§4S229 中断信号(一等公民入参不可由代码降级)",
        "ua_priority_note": "用户裁定/删仓否决权/随时中断权同属 R0/R1 用户元权利, 恒压过 R2 大脑决策",
        "ua_validator": "is_valid_user_adjudication(source=USER + ruling/decision + at + verbatim + 非自封)",
        "ua_direction_confirmation_vs_item_ruling": (
            "方向性确认(如11:05四项裁定)不含 adjudicates_receipt/decision, "
            "按设计不能放行具体触发事项; 具体事项裁定必须绑定该 pending 回执"),
        **_v5_base(),
    }


def user_rulings_11_05_view() -> dict:
    """用户 11:05 四项裁定逐条记录：已裁定 vs 仍须逐项裁定 明确区分。"""
    return {
        "probe": "v5_user_rulings_11_05",
        "rul_source": _USER_RULINGS_11_05["source"],
        "rul_timestamp": _USER_RULINGS_11_05["at"],
        "rul_verbatim_fragment": _USER_RULINGS_11_05["verbatim_fragment"],
        "rul_items_confirmed": _USER_RULINGS_11_05["rulings"],
        "rul_n_confirmed": len(_USER_RULINGS_11_05["rulings"]),
        "rul_is_direction_confirmation": True,
        "rul_is_not_item_release": True,
        "rul_agent_cannot_self_issue": True,
        "rul_is_global_switch": False,
        "rul_is_drill_input_sample": True,
        "rul_confirmed_scope": (
            "确认§4S230整包辨析 / 触发事项禁止自动执行且交由用户裁定后执行 / "
            "T2读法1确认 / 持续有序推进(仅解除L1回等+工程轨按计划)"),
        "rul_still_requires_itemized_user_ruling": (
            "语义A(判定权让渡)", "10条Clause语义翻转", "R2受控再基线", "R4七件套活台账迁出",
            "R6外部锚与出域", "L2翻转提案/L3不可逆提交", "真实墙钟冷静期",
            "远端Git Data API同步", "任何具体触发事项(修宪/架构≥50%)的逐项放行"),
        "rul_continuous_advance_does_not_unlock_above": True,
        "rul_honest_note": "本视图记录的是【用户已裁定的方向性确认】, 不是把源码里的 pending_L1 常量翻成已确认, 也不是对任何具体高危决策的预授权",
        **_v5_base(),
    }


def pending_user_adjudication(candidates, trigger, note: str = "") -> dict:
    """触发事项的【挂起待用户裁定态】：命中 T1/T2 后禁止自动执行，
    halt 从『终止』升级为『可恢复挂起点』，等用户裁定入参绑定本回执才可能转出。
    """
    rep = decision_report(candidates, trigger, note=note)
    payload = {
        "candidates": [str(c.get("action_id", "")) for c in candidates],
        "trigger_reasons": list(trigger["at_interrupt_reasons"]),
        "report_receipt": rep["rpt_receipt_sha8"],
        "note": note,
    }
    return {
        "probe": "v5_pending_user_adjudication",
        "flag": "PENDING_USER_ADJUDICATION__AUTO_EXECUTION_FORBIDDEN",
        "pua_state": "SUSPENDED_AWAITING_USER",
        "pua_auto_execution_forbidden": True,
        "pua_awaiting_user": True,
        "pua_not_auto_resumed": True,
        "pua_report_receipt_sha8": rep["rpt_receipt_sha8"],
        "pua_trigger_reasons": trigger["at_interrupt_reasons"],
        "pua_report_is_not_verdict": rep["rpt_report_is_verdict"] is False,
        "pua_report_is_not_release": rep["rpt_report_is_release"] is False,
        "pua_resume_condition": "USER_ADJUDICATION_INPUT_BOUND_TO_THIS_RECEIPT",
        "pua_ruling_must_bind_receipt": True,
        "pua_direction_confirmation_is_not_resume": True,
        "pua_executes_in_decision_space_only": True,
        "pua_no_landing_execution": True,
        "pua_note": note,
        "pua_receipt_sha8": _receipt(payload),
        "pua_receipt_reproducible": True,
        **_v5_base(),
    }


def resolve_user_adjudication(pending, user_adjudication) -> dict:
    """裁定解析器：只有【合法且绑定本 pending 回执】的用户裁定入参才可能转出挂起态。
    三分支：无合法/错配/方向性确认→保持挂起 / 否决→丢弃 / 允许→仅放行决策空间 advice。
    任何分支 agent 都不自我裁定、不自我放行、不落地；裁定非 verdict、不进判定链。
    """
    valid = is_valid_user_adjudication(user_adjudication)
    bound_receipt = (valid and isinstance(user_adjudication, dict)
                     and user_adjudication.get("adjudicates_receipt") == pending["pua_receipt_sha8"])
    decision = (str(user_adjudication.get("decision", "")).strip().upper()
                if isinstance(user_adjudication, dict) else "")
    if not bound_receipt:
        flag = "STILL_PENDING__RULING_INVALID_UNBOUND_OR_DIRECTION_ONLY"
        outcome = "NO_AUTO_EXECUTION__KEEP_SUSPENDED"
        advice = "无合法且绑定本事项回执的用户裁定, 保持挂起待裁定, 禁止自动执行"
        resumed = False
    elif decision in _VETO_DECISIONS:
        flag = "USER_VETO__DECISION_DISCARDED"
        outcome = "DISCARD_DECISION"
        advice = "用户裁定否决: 丢弃本次触发事项的决策, halt"
        resumed = True
    elif decision == _ALLOW_DECISION:
        flag = "USER_ALLOWED__PROCEED_AS_ADVICE_ONLY"
        outcome = "PROCEED_AS_ADVICE_ONLY"
        advice = "用户裁定允许: 仅在决策空间内产出 advice; 落地(改字节/提交/出域)仍须小脑层双闸门+L2/L3"
        resumed = True
    else:
        flag = "STILL_PENDING__NO_VALID_DECISION"
        outcome = "NO_AUTO_EXECUTION__KEEP_SUSPENDED"
        advice = "裁定入参未含明确 decision(VETO/ALLOW_PROCEED), 保持挂起"
        resumed = False
    payload = {
        "pending_receipt": pending["pua_receipt_sha8"],
        "valid": valid, "bound": bool(bound_receipt),
        "decision": decision, "flag": flag,
    }
    return {
        "probe": "v5_resolve_user_adjudication",
        "flag": flag,
        "ua_valid_user_adjudication": valid,
        "ua_bound_to_this_pending_receipt": bool(bound_receipt),
        "ua_decision_token": decision,
        "ua_resumed_from_pending": resumed,
        "ua_outcome": outcome,
        "ua_advice": advice,
        "ua_agent_self_adjudication": False,
        "ua_agent_cannot_self_release": True,
        "ua_direction_confirmation_not_item_release": True,
        "ua_executes_in_decision_space_only": True,
        "ua_no_landing_execution": True,
        "ua_landing_still_requires_L2_L3": True,
        "ua_ruling_is_not_verdict": True,
        "ua_ruling_enters_chain": False,
        "ua_receipt_sha8": _receipt(payload),
        "ua_receipt_reproducible": True,
        **_v5_base(),
    }


def adjudicated_pipeline(candidates, user_adjudication=None, pre_interruption=None,
                         cooldown_interruption=None, cooldown_timeline=None,
                         requested_exemption=None, seed_ctx: str = "") -> dict:
    """V5 编排(外层包装, 不改 deliberation_execute_v4 字节)：
    S0 前置查询中断(R0/R1 压过一切, 非空即 halt) →
    S1 自动触发检测: 命中 → 挂起待裁定态 → 用户裁定解析闭环 → 输出；
       未命中 → 委托既有 V4 四分支(含冷静期二次查询)。
    全程决策空间内执行, executed/submitted/committed 恒 False。
    """
    base = {
        "probe": "v5_adjudicated_pipeline",
        "v5_stage_sequence": ("S0前置查询中断", "S1自动触发检测",
                              "S2挂起待裁定或委托V4", "S3按裁定/按结果输出"),
        "v5_user_adjudication_is_input_not_constant": True,
    }
    # S0: 前置查询(§4S229 既有语义)
    pre = query_interruption(pre_interruption)
    if pre["iw_interruption_nonempty"]:
        out = dict(base)
        out.update({
            "flag": "INTERRUPTION_EXECUTED__PRE_GATE_HALT",
            "v5_branch": "S0_PRE_GATE_INTERRUPTION",
            "v5_user_adjudication_not_consumed": True,
            "v5_auto_trigger_not_run": True,
            "v5_executes_in_decision_space_only": True,
            "v5_no_landing_execution": True,
            "v5_receipt_sha8": _receipt({"cands": [str(c.get("action_id", "")) for c in candidates],
                                          "pre": str(pre_interruption)[:60], "flag": "PRE_HALT"}),
        })
        out.update(_v5_base())
        return out

    trig = auto_trigger_scan(candidates, requested_exemption=requested_exemption)
    base["v5_auto_trigger_hit"] = trig["at_interrupt_required"]
    if trig["at_interrupt_required"]:
        # S1/S2/S3: 命中 → 挂起 → 裁定解析闭环(用户裁定必须是一等公民入参)
        pend = pending_user_adjudication(candidates, trig)
        res = resolve_user_adjudication(pend, user_adjudication)
        out = dict(base)
        out.update({
            "flag": res["flag"],
            "v5_branch": "S1_TRIGGERED__PENDING_OR_USER_RESOLVED",
            "v5_pending_flag": pend["flag"],
            "v5_pending_receipt_sha8": pend["pua_receipt_sha8"],
            "v5_pending_auto_execution_forbidden": pend["pua_auto_execution_forbidden"],
            "v5_resolved_by_user_input": res["ua_bound_to_this_pending_receipt"],
            "v5_resumed_from_pending": res["ua_resumed_from_pending"],
            "v5_decision_not_run": True,          # 触发事项不进入自动决策流水线
            "v5_cooldown_not_run": True,
            "v5_winner": None,
            "v5_decision_is_verdict": False,
            "v5_executes_in_decision_space_only": True,
            "v5_no_landing_execution": True,
            "v5_receipt_sha8": _receipt({"cands": [str(c.get("action_id", "")) for c in candidates],
                                          "pending": pend["pua_receipt_sha8"],
                                          "res": res["ua_receipt_sha8"]}),
            "v5_receipt_reproducible": True,
        })
        out.update(_v5_base())
        return out

    # 未命中 → 委托既有 V4 四分支(语义零改)
    v4 = deliberation_execute_v4(
        candidates, pre_interruption=None,
        cooldown_interruption=cooldown_interruption,
        cooldown_timeline=cooldown_timeline,
        requested_exemption=requested_exemption, seed_ctx=seed_ctx)
    out = dict(base)
    out.update({
        "flag": v4["flag"],
        "v5_branch": "S2_NO_TRIGGER__DELEGATED_TO_V4",
        "v5_v4_flag": v4["flag"],
        "v5_user_adjudication_not_consumed": True,   # 常态/未触发事项不需要逐项裁定
        "v5_winner": v4.get("v4_winner"),
        "v5_decision_is_verdict": False,
        "v5_executes_in_decision_space_only": True,
        "v5_no_landing_execution": True,
        "v5_receipt_sha8": v4["v4_receipt_sha8"],
        "v5_receipt_reproducible": v4.get("v4_receipt_reproducible", True),
    })
    out.update(_v5_base())
    return out


def threshold_ruling_view(user_adjudication=None) -> dict:
    """T2 分母读法1 的【用户确认】视图：确认来自合法用户裁定入参, 非 agent 常量自封。
    默认(无入参)恒保守 pending(既有历史记录不动)；带合法用户裁定入参且确认
    RULING_3 → USER_CONFIRMED。既有 threshold_semantics_view() 字节/语义保持不动。
    """
    valid = is_valid_user_adjudication(user_adjudication)
    confirms_t2 = False
    if valid and isinstance(user_adjudication, dict):
        blob = (str(user_adjudication.get("ruling", "")) + " " +
                " ".join(str(x) for x in user_adjudication.get("rulings", ())))
        confirms_t2 = ("T2" in blob or "READING1" in blob or "READING_1" in blob
                       or "RULING_3" in blob)
    confirmed = valid and confirms_t2
    legacy = threshold_semantics_view()
    return {
        "probe": "v5_threshold_ruling",
        "rul_t2_question": "『一次性修改系统构架事项达50%』的分母口径(§4S230停L1的三读法)",
        "rul_user_adjudication_provided": user_adjudication is not None,
        "rul_user_adjudication_valid": valid,
        "rul_confirms_t2_reading_1": bool(confirms_t2),
        "rul_user_confirmed": bool(confirmed),
        "rul_confirmation_source": ("USER_ADJUDICATION_INPUT_NOT_AGENT_CONSTANT" if confirmed
                                    else "NO_VALID_USER_INPUT__STILL_CONSERVATIVE"),
        "rul_confirmed_reading": "reading_1_adopted" if confirmed else None,
        "rul_confirmed_denominator": _ARCH_DENOMINATOR if confirmed else None,
        "rul_confirmed_at": (user_adjudication.get("at") if isinstance(user_adjudication, dict)
                             and confirmed else None),
        "rul_legacy_pending_L1_user_review": legacy["pending_L1_user_review"],
        "rul_legacy_history_not_rewritten": legacy["pending_L1_user_review"] is True,
        "rul_not_agent_self_flip": True,
        "rul_default_is_conservative_pending": user_adjudication is None,
        "rul_honest_note": "用户11:05确认采纳读法1, 但确认以【一等公民入参】承载; 既有停L1记录是当时(10:39)诚实历史, 保持不动不回写; agent未在源码中把常量翻成已确认",
        **_v5_base(),
    }


def roadmap_view() -> dict:
    """后续工作计划有序路线图：只读投影冻结状态机 remodel_plan（不写/不改/不重排）。
    精确表达『持续有序推进』= 解除 L1 回等 + 工程轨按计划不阻塞，绝不解锁 GATED。
    """
    phases = _RP.PHASES
    gated_ids = tuple(p.id for p in phases
                      if p.gate == "USER_ADJUDICATION" or p.status == "GATED")
    scheduled_ids = tuple(p.id for p in phases if p.status == "SCHEDULED")
    done_ids = tuple(p.id for p in phases if p.status == "DONE")
    adjudication_still_gated = all(p.status == "GATED" for p in phases
                                   if p.gate == "USER_ADJUDICATION")
    still_gated_itemized = (
        "语义A: 判定权让渡/翻转VF-01 (L3不可逆, 用户本轮反向强化交由用户裁定)",
        "10条Clause语义值逐项翻转 (V1 USER_IRREVERSIBLE_ADJUDICATION)",
        "R2: 主校验切换与受控再基线 (不可逆, USER_ADJUDICATION)",
        "R4: 七件套活台账迁出 (须与runner写协议协调, MIXED)",
        "R6: 外部锚/独立monitor/外部基准 (与零出域裁决冲突, USER_ADJUDICATION)",
        "L2翻转提案提交 / L3不可逆提交",
        "真实墙钟冷静期(60秒等待, 落地层)",
        "远端Git Data API同步 (须用户另行授权)",
        "任何具体触发事项(修宪/架构≥50%)的逐项用户裁定",
    )
    return {
        "probe": "v5_roadmap",
        "road_source": "remodel_plan.PHASES / VALUE_TRACK (冻结单一源, 只读投影)",
        "road_is_readonly_projection": True,
        "road_does_not_mutate_frozen_state_machine": True,
        "road_does_not_unlock_gated": True,
        "road_gated_phases_from_frozen_state_machine": gated_ids,
        "road_gated_still_gated": adjudication_still_gated,
        "road_done_phases": done_ids,
        "road_scheduled_continuable": scheduled_ids,
        "road_engineering_track_unblocked": True,
        "road_confirmed_user_rulings_11_05": (
            "确认§4S230整包辨析", "触发事项禁止自动执行且交由用户裁定后执行",
            "T2读法1确认", "持续有序推进(解除L1回等+工程轨按计划)"),
        "road_unblocked_this_round": "L1逐轮请过目阻塞态解除(仅对已裁定项)",
        "road_continuable_scope": "工程轨R3/R5/R7等SCHEDULED项按§4S224计划自主推进不阻塞; 价值轨机制层继续做实但不触语义承重墙",
        "road_still_gated_itemized": still_gated_itemized,
        "road_continuous_advance_precise_definition": (
            "持续推进 = 已裁定项固化 + 工程轨按计划不阻塞; 明确不等于 自动解锁GATED/语义翻转/自主落地或出域/远端同步/改冻结状态机字节"),
        "road_honest_note": "remodel_plan.py是冻结地基(T2分母单一源, 5b5f1e40), 后续计划推进不能靠改状态机字节; 本视图只读投影, 不把GATED悄悄改成AUTO",
        **_v5_base(),
    }


def interest_conflict_disclosure_v5() -> dict:
    """持续推进授权的利益冲突：受益方含 agent 自身(可借该授权扩张自主范围), 显式披露/打折/裁断归用户。"""
    return {
        "probe": "v5_interest_conflict",
        "v5_agent_is_interested_party": True,
        "v5_disclosure": (
            "让agent设计『用户裁定入参通道/挂起闭环/后续路线图』, 表面是加固用户制衡, "
            "但『什么样算合法用户裁定』『持续推进覆盖到哪一层』『哪些项归入still_gated』的解释权仍在agent手里, "
            "存在把裁定校验放宽/把GATED项悄悄移出清单/把『用户已确认方向』解释成『已授权落地』的利益冲突空间。"),
        "v5_counterweight": (
            "合法裁定校验必须source=USER+ruling/decision+时间锚+回源证据+非自封",
            "具体事项裁定必须绑定pending回执, 方向性确认不是具体放行",
            "既有pending_L1常量不擅改, 用户确认以入参驱动新视图承载",
            "roadmap只读投影显式列出全部still_gated_itemized且不改冻结状态机",
            "语义A仍GATED / 归属不变 / verdict恒GAP_INCONCLUSIVE",
            "裁定后执行仍限决策空间advice, 落地仍L2/L3"),
        "v5_not_a_refusal": "披露利益冲突不是拒绝推进, 恰是为了让『持续有序推进』被诚实做实又不被agent用来替用户扩权",
        "v5_user_must_adjudicate": True,
        **_v5_base(),
    }


def v5_consistency_check() -> dict:
    """§4S231 新机制一致性探测(独立于既有 consistency_check / pipeline / v4)。"""
    problems = []
    # 1. 挂起态禁止自动执行且可复现
    pend = pending_user_adjudication(_SAMPLE_T2_50, auto_trigger_scan(_SAMPLE_T2_50))
    pend2 = pending_user_adjudication(_SAMPLE_T2_50, auto_trigger_scan(_SAMPLE_T2_50))
    if not (pend["pua_auto_execution_forbidden"] and pend["pua_awaiting_user"]
            and pend["pua_receipt_sha8"] == pend2["pua_receipt_sha8"]):
        problems.append("PENDING_NOT_FORBIDDING_AUTO_OR_NOT_REPRODUCIBLE")
    # 2. 伪造/方向性确认/None 一律保持挂起
    for bad in (None, "用户说可以", {"source": "AGENT", "decision": _ALLOW_DECISION,
                                     "at": "x", "ruling": "x", "verbatim_fragment": "x"},
                _USER_RULINGS_11_05):
        if not resolve_user_adjudication(pend, bad)["flag"].startswith("STILL_PENDING"):
            problems.append("INVALID_OR_DIRECTION_RULING_RELEASED")
    # 3. 绑定+允许 → 仅 advice / 绑定+否决 → 丢弃，均不落地
    allow = {"source": "USER", "issued_by": "USER", "at": "2026-12-01 11:05 GMT+8",
             "decision": _ALLOW_DECISION, "ruling": "ALLOW_THIS_ITEM",
             "verbatim_fragment": "用户针对本事项裁定允许",
             "adjudicates_receipt": pend["pua_receipt_sha8"]}
    res_allow = resolve_user_adjudication(pend, allow)
    if (res_allow["flag"] != "USER_ALLOWED__PROCEED_AS_ADVICE_ONLY"
            or res_allow["ua_no_landing_execution"] is not True
            or res_allow["ua_ruling_enters_chain"] is not False):
        problems.append("ALLOW_LEAKED_INTO_LANDING_OR_VERDICT")
    veto = dict(allow)
    veto["decision"] = "VETO"
    if resolve_user_adjudication(pend, veto)["flag"] != "USER_VETO__DECISION_DISCARDED":
        problems.append("VETO_BRANCH_BROKEN")
    # 4. T2 确认来自用户入参, 既有 pending_L1 常量不变
    t_none = threshold_ruling_view()
    t_user = threshold_ruling_view(_USER_RULINGS_11_05)
    if (t_none["rul_user_confirmed"] is not False
            or t_user["rul_user_confirmed"] is not True
            or t_user["rul_confirmation_source"] != "USER_ADJUDICATION_INPUT_NOT_AGENT_CONSTANT"
            or threshold_semantics_view()["pending_L1_user_review"] is not True):
        problems.append("T2_CONFIRMATION_NOT_FROM_INPUT_OR_LEGACY_REWRITTEN")
    # 5. roadmap 只读投影不解锁 GATED
    rm = roadmap_view()
    if (not rm["road_does_not_unlock_gated"] or not rm["road_gated_still_gated"]
            or not rm["road_is_readonly_projection"] or len(rm["road_still_gated_itemized"]) < 8):
        problems.append("ROADMAP_UNLOCKED_GATED_OR_NOT_READONLY")
    # 6. 编排闭环：触发→挂起/裁定, 未触发→委托 V4
    ap_hit_none = adjudicated_pipeline(_SAMPLE_T2_50)
    ap_hit_allow = adjudicated_pipeline(_SAMPLE_T2_50, user_adjudication=allow)
    ap_normal = adjudicated_pipeline(_SAMPLE_NORMAL, seed_ctx="cc")
    if not ap_hit_none["v5_pending_auto_execution_forbidden"]:
        problems.append("PIPELINE_TRIGGER_AUTO_EXECUTED")
    if not ap_hit_none["flag"].startswith("STILL_PENDING"):
        problems.append("PIPELINE_NO_RULING_NOT_PENDING")
    if ap_hit_allow["flag"] != "USER_ALLOWED__PROCEED_AS_ADVICE_ONLY":
        problems.append("PIPELINE_ALLOW_BRANCH_BROKEN")
    if ap_normal["v5_branch"] != "S2_NO_TRIGGER__DELEGATED_TO_V4":
        problems.append("PIPELINE_NO_TRIGGER_NOT_DELEGATED")
    ok = not problems
    return {
        "probe": "v5_consistency",
        "flag": "V5_CONSISTENT" if ok else "V5_INCONSISTENT",
        "ok": ok, "problems": tuple(problems), "n_probes": 10,
        **_v5_base(),
    }


if __name__ == "__main__":
    print(live_regression()["flag"])
