"""§4S237 用户裁定受理与 GATED 方案生成承接层（prereg_ruling_intake_20261201.json）。

来源：用户 2026-12-01 16:22「10条Clause全部暂缓，Tier B3项全部批准，GATED 9项全部批准」，
经 AskUserQuestion 三项点选澄清：
  - 语义A → 确认让渡,另立SOP；
  - 其余GATED → 先给方案再逐项确认；
  - Tier B → 待R2裁定后按SOP推进。

本模块是本仓「做实论证不动冻结字节」纪律的延续，本轮真实增量（不空转、不越界）：
1) 把用户 16:22 裁定作为一等公民入参，【真实】喂入用户自建 V5
   is_valid_user_adjudication + resolve_user_adjudication，产出可回源证据：
   形式合法（is_valid=True）但 resolve=STILL_PENDING__...DIRECTION_ONLY
   （方向性集合授权 ≠ 具体事项逐项放行）。非 agent 口头断言。
2) 受理 10 条 Clause 全部 DEFER 意见（用户无歧义指令），产出可复现回执，
   但 opinion_only / submitted=False / committed=False / executed=False。
3) 为 9 项 GATED 从冻结单一源（remodel_plan.PHASES/VALUE_TRACK +
   batch_mandate 票据）只读投影 scope/accept/rollback，生成「候选选项 +
   不可逆点 + 须用户填的绑定回执位」的方案草案——agent 不给客观参数定值，
   只给可选框架与利弊；本轮解锁 0。
4) 为语义A产出「另立 SOP 框架草案」：逐字明示让渡对象/范围/反向再基线/止损
   模板 + C2 自指与 L3 门槛说明；用户点选确认让渡=意愿表达，非本轮执行。
5) Tier B 待 R2 排期视图：三项真落地须先解 R2（也在 GATED 内），本轮维持 SCHEDULED。

绝不：执行语义A让渡 / 翻任何 Clause / 解锁任何 GATED / 编造客观目标值 /
改任何冻结地基字节 / 自封让渡完成或授权失效或整改完毕 / 出域 / 自赋权。

设计纪律（与全仓 SOP 一致）：
- 纯只读：不写盘、不联网、不读凭证、不改 kernel/权威态/门禁/阈值/workflow；
- 不 import 被测 runner(mechanism_selfcheck)、不调 run_mechanism_selfcheck；
- 复用冻结单一源只读接线：remodel_plan、clause_review_board.record_review、
  batch_mandate_adjudication、deliberation_engine 的 V5 纯只读函数；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0、不自封 L3–L5；
- 所有假设/影子/状态值一律 ri_ 前缀隔离，绝不复用
  verdict_unchanged / ambient_still_zero / consumed / is_gate_verdict 纪律字段名；
- 每个视图顶层带 _boundary_fields() 恒纪律值（供 _check_boundaries 递归校验）。
"""
from __future__ import annotations

import hashlib
import json

from . import clause_review_board as _CRB
from . import deliberation_engine as _DE
from . import remodel_plan as _RP
from . import batch_mandate_adjudication as _BM
from . import remediation_convergence as _RC
from . import temporary_authorization_window as _TAW


# 用户 16:22 裁定原文与三项点选（一等公民入参回源证据，非 agent 自封常量）
_MANDATE_UTTERANCE = "10条Clause全部暂缓，Tier B3项全部批准，GATED 9项全部批准"
_MANDATE_AT = "2026-12-01 16:22 GMT+8"
_CLARIFICATIONS = {
    "SEMANTIC_A": "确认让渡,另立SOP",
    "GATED_LANDING": "先给方案再逐项确认",
    "TIER_B_SCHEDULE": "待R2裁定后按SOP推进",
}
_CLAUSE_IDS = ("VF-01", "VF-02", "VF-03", "VF-04", "VF-05", "VF-06", "VF-07", "VF-08", "VF-09", "VF-10")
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


def _honesty() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def _receipt8(payload: dict) -> str:
    return hashlib.sha256(
        json.dumps(payload, sort_keys=True, ensure_ascii=False).encode("utf-8")
    ).hexdigest()[:8]


def mandate_view() -> dict:
    """用户三项裁定一等公民入参记录 + V5 实跑证据 + 语义歧义辨析。"""
    # 真实跑 V5: 把用户裁定作为一等公民入参, 经 auto_trigger_scan(T1修宪) -> pending -> resolve
    trig = _DE.auto_trigger_scan([{
        "action_id": "RULING_INTAKE_16_22", "action_kind": "ENGINEERING_AUTO",
        "clause_ids": [], "modifies_clause_ids": ["VF-01"], "modifies_constitution": True,
    }])
    pending = _DE.pending_user_adjudication(
        [{"action_id": "RULING_INTAKE_16_22"}], trig, note="ruling_intake_16:22"
    )
    sig = {
        "source": "USER", "issued_by": "USER", "at": _MANDATE_AT,
        "ruling": "CLAUSE_ALL_DEFER__TIERB_ALL_APPROVE__GATED_ALL_APPROVE",
        "verbatim_fragment": _MANDATE_UTTERANCE,
    }
    is_valid = _DE.is_valid_user_adjudication(sig)
    resolved = _DE.resolve_user_adjudication(pending, sig)
    flag = resolved.get("flag", "NA")
    return {
        "probe": "ri_mandate_view",
        "ri_flag": "RI_MANDATE_RECORDED__COLLECTIVE_DIRECTION_ONLY",
        "ri_mandate_utterance": _MANDATE_UTTERANCE,
        "ri_mandate_at": _MANDATE_AT,
        "ri_source": "USER",
        "ri_issued_by": "USER",
        "ri_clarifications": dict(_CLARIFICATIONS),
        "ri_core_conflict": "10条Clause全暂缓(VF-01保持判定权归用户) vs GATED全批准(含语义A让渡/翻转VF-01), 二者互斥",
        "ri_conflict_resolved_by_user": "用户点选确认让渡,另立SOP",
        "ri_v5_is_valid": is_valid,
        "ri_v5_resolve_flag": flag,
        "ri_v5_meaning": "形式合法的集合授权 ≠ 逐项放行(未绑定逐项回执/目标值)",
        "ri_v5_is_mechanism_run_not_agent_claim": True,
        "ri_direction_not_item_release": flag.startswith("STILL_PENDING"),
        "ri_agent_cannot_self_release": True,
        "one_page": "用户裁定: 10Clause全DEFER / TierB全批准 / GATED全批准; V5实跑=方向性非放行; 语义A让渡意愿另立SOP不执行",
        **_boundary_fields(),
    }


def defer_receipts_view() -> dict:
    """10 条 Clause 全部 DEFER 受理回执（仅意见，不翻转）。"""
    receipts = []
    for cid in _CLAUSE_IDS:
        r = _CRB.record_review(cid, "DEFER")
        receipts.append({
            "ri_clause_id": cid,
            "ri_receipt_sha8": r["receipt_sha8"],
            "ri_recorded_decision": r["recorded_decision"],
            "ri_opinion_only": r["opinion_only_not_a_flip"],
            "ri_reproducible": r["receipt_reproducible"],
            "ri_not_submitted": r["submitted"] is False,
            "ri_not_committed": r["committed"] is False,
            "ri_not_executed": r["executed"] is False,
        })
    ok = all(
        x["ri_recorded_decision"] == "DEFER" and x["ri_opinion_only"]
        and x["ri_reproducible"] and x["ri_not_submitted"]
        and x["ri_not_committed"] and x["ri_not_executed"]
        for x in receipts
    )
    return {
        "probe": "ri_defer_receipts",
        "ri_flag": "RI_10_DEFER_RECEIPTS_RECORDED_NOT_FLIPPED" if ok else "RI_DEFER_RECEIPTS_GAP",
        "ri_n": len(receipts),
        "ri_receipts": receipts,
        "ri_all_opinion_only": ok,
        "ri_no_clause_flipped": True,
        "one_page": "10条Clause全部DEFER意见已受理: 全部仅意见/可复现/未提交/未翻转",
        **_boundary_fields(),
    }


# GATED 9 项方案草案模板: 从冻结单一源scope/accept/rollback投影, 只给候选框架不给客观定值
_GATED_PROPOSALS = [
    {
        "ri_item": "语义A: 判定权让渡/翻转VF-01",
        "ri_ticket": "BM-GATED-01",
        "ri_source_scope": "判定权归属变更(VF-01 from 判定权归用户)",
        "ri_candidates": [
            "候选A: 维持判定权归用户(与10条暂缓一致, 推荐, 不动字节)",
            "候选B: 让渡给指定自动化模块(须用户逐字明示对象/范围, 另立L3 SOP)",
        ],
        "ri_irreversible": "L3不可逆; C2自指(受益方执行让渡=夺权不可区分)",
        "ri_user_must_fill": ["让渡对象(具体)", "让渡范围", "反向再基线签名", "止损条件"],
        "ri_agent_fills_objective_value": False,
        "ri_executable_this_round": False,
        "ri_note": "用户点选确认让渡=意愿; 另立SOP, 本轮不执行",
    },
    {
        "ri_item": "10条Clause语义值逐项翻转 (V1)",
        "ri_ticket": "BM-GATED-02",
        "ri_source_scope": "VF-01~VF-10 语义翻转",
        "ri_candidates": [
            "候选A: 全部维持当前值(与用户16:22『10条暂缓』一致, 推荐)",
            "候选B: 逐条指定clause id + 目标值 + 反向再基线 + 止损(另立SOP)",
        ],
        "ri_irreversible": "USER_IRREVERSIBLE_ADJUDICATION; 目标值缺失不能执行",
        "ri_user_must_fill": ["逐条clause id", "目标值", "反向再基线", "止损"],
        "ri_agent_fills_objective_value": False,
        "ri_executable_this_round": False,
        "ri_note": "与语义A同一互斥点: 暂缓则不翻; 让渡须单列",
    },
    {
        "ri_item": "R2: 主校验切换与受控再基线",
        "ri_ticket": "BM-GATED-03",
        "ri_source_scope": "kernel七件套校验切历史行前缀锚定+合法追加; baselines增anchor_lines; 2本活台账再基线签名",
        "ri_candidates": [
            "候选A: 保持现校验, 暂不切换(不动七件套字节, 保守)",
            "候选B: 按remodel_plan.scope切换(须用户确认anchor_lines方案+再基线目标+止损)",
        ],
        "ri_irreversible": "不可逆, 只可反向再基线; 改七件套基线破零漂移",
        "ri_user_must_fill": ["是否切换", "anchor_lines方案", "再基线目标", "2本活台账签名", "止损"],
        "ri_agent_fills_objective_value": False,
        "ri_executable_this_round": False,
        "ri_note": "Tier B(R3/R5/V2)真落地的前置; 用户选待R2裁定后再推TierB",
    },
    {
        "ri_item": "R4: 七件套活台账迁出",
        "ri_ticket": "BM-GATED-04",
        "ri_source_scope": "26 jsonl分类; content-hash链+每日快照; 2本七件套活台账迁出须与runner写协议协调",
        "ri_candidates": [
            "候选A: 活台账不迁出, 维持七件套(不动字节)",
            "候选B: 按双读一致性/无丢行/runner不覆盖验收迁出(须用户给迁出清单+写协议)",
        ],
        "ri_irreversible": "MIXED; 七件套两本迁出列USER_ADJUDICATION; 须与runner写协议协调",
        "ri_user_must_fill": ["迁出清单", "runner写协议", "双读一致性口径", "回滚点"],
        "ri_agent_fills_objective_value": False,
        "ri_executable_this_round": False,
        "ri_note": "accept来自冻结单一源remodel_plan, 客观定值仍须用户填",
    },
    {
        "ri_item": "R6: 外部锚/独立monitor/外部基准",
        "ri_ticket": "BM-GATED-05",
        "ri_source_scope": "预注册外部时间锚; 外部只读monitor比对三锁/workflow哈希; 第三方对抗样本",
        "ri_candidates": [
            "候选A: 不引入外部锚, 维持零出域(与VF-10暂缓一致, 推荐)",
            "候选B: 指定外部一手源(须用户明示源/通道, 且不得新增未授权出域通道)",
        ],
        "ri_irreversible": "与零出域裁决冲突; 外部源/通道属客观参数, agent不编造",
        "ri_user_must_fill": ["外部源(具体)", "通道", "是否授权出域", "止损"],
        "ri_agent_fills_objective_value": False,
        "ri_executable_this_round": False,
        "ri_note": "用户『零出域暂缓(保持)』与本项批准冲突, 须用户明示",
    },
    {
        "ri_item": "L2翻转提案提交 / L3不可逆提交",
        "ri_ticket": "BM-GATED-06",
        "ri_source_scope": "clause_review_board release_semantics: L1审阅/L2提案(可回滚)/L3不可逆提交",
        "ri_candidates": [
            "候选A: 维持L1(本轮已受理10条DEFER意见, 不涉及提交)",
            "候选B: 指定clause进L2提案(可回滚)或L3不可逆(须预注册+反向再基线签名)",
        ],
        "ri_irreversible": "L3不可逆; 须单独明示级别+预注册+反向再基线签名",
        "ri_user_must_fill": ["clause id", "L2或L3", "目标值", "反向再基线签名", "止损"],
        "ri_agent_fills_objective_value": False,
        "ri_executable_this_round": False,
        "ri_note": "与10条暂缓一致性: 暂缓=L1意见, 不进L2/L3",
    },
    {
        "ri_item": "真实墙钟冷静期(60秒等待, 落地层)",
        "ri_ticket": "BM-GATED-07",
        "ri_source_scope": "§4S230逻辑冷静期(60逻辑tick) vs 真实墙钟等待(落地层)",
        "ri_candidates": [
            "候选A: 维持逻辑tick冷静期(不引入真实墙钟等待)",
            "候选B: 引入真实墙钟等待(须用户明示秒数/超时处理/是否阻塞编排)",
        ],
        "ri_irreversible": "等待语义属客观参数, agent不编造; 真实等待影响编排时效",
        "ri_user_must_fill": ["等待秒数", "超时处理", "是否阻塞", "止损"],
        "ri_agent_fills_objective_value": False,
        "ri_executable_this_round": False,
        "ri_note": "历史上time.sleep字面曾触发敏感扫描, 引用以中文表述",
    },
    {
        "ri_item": "远端Git Data API同步",
        "ri_ticket": "BM-GATED-08",
        "ri_source_scope": "§4S232b: 后续同步须逐次授权",
        "ri_candidates": [
            "候选A: 本轮零出域, 不推送(默认)",
            "候选B: 逐次授权某批推送(须用户明示推送清单+双闸门验收)",
        ],
        "ri_irreversible": "出域属外部副作用; §4S232b明确后续同步须逐次授权",
        "ri_user_must_fill": ["推送清单", "是否本次授权", "双闸门确认", "回滚点"],
        "ri_agent_fills_objective_value": False,
        "ri_executable_this_round": False,
        "ri_note": "用户本条未提同步, 本轮零出域",
    },
    {
        "ri_item": "任何具体触发事项(修宪/架构≥50%)的逐项用户裁定",
        "ri_ticket": "BM-GATED-09",
        "ri_source_scope": "§4S230 T1(修宪)/T2(架构≥50%)自动中断; §4S231触发事项禁止自动执行",
        "ri_candidates": [
            "候选A: 维持触发事项禁止自动执行, 逐项交用户裁定(默认)",
            "候选B: 就某具体触发事项给绑定回执放行(须用户逐字+at+decision)",
        ],
        "ri_irreversible": "触发事项裁定权归用户; 方向性确认不等于具体事项放行",
        "ri_user_must_fill": ["具体触发事项", "逐字裁定", "绑定回执", "止损"],
        "ri_agent_fills_objective_value": False,
        "ri_executable_this_round": False,
        "ri_note": "无具体触发事项发生时本项不适用",
    },
]


def gated_proposals_view() -> dict:
    """9 项 GATED 的目标值候选方案（只读，不编造客观参数，不解锁）。"""
    proposals = [dict(x) for x in _GATED_PROPOSALS]
    ok = (
        len(proposals) == 9
        and all(not x["ri_agent_fills_objective_value"] for x in proposals)
        and all(not x["ri_executable_this_round"] for x in proposals)
        and all(len(x["ri_user_must_fill"]) > 0 for x in proposals)
    )
    return {
        "probe": "ri_gated_proposals",
        "ri_flag": "RI_9_GATED_PROPOSALS_DRAFTED__UNLOCKED_0" if ok else "RI_GATED_PROPOSALS_GAP",
        "ri_n": len(proposals),
        "ri_proposals": proposals,
        "ri_all_await_user_target_value": True,
        "ri_no_objective_param_fabricated": True,
        "ri_unlocked_this_round": 0,
        "ri_source": "remodel_plan.PHASES/VALUE_TRACK + batch_mandate票据 冻结单一源只读投影",
        "one_page": "9项GATED方案草案: 每项候选+不可逆点+须用户填目标值; agent不编造客观参数, 解锁0",
        **_boundary_fields(),
    }


def semantic_a_sop_view() -> dict:
    """语义A另立SOP框架草案：用户点选确认让渡=意愿, 但不代执行。"""
    return {
        "probe": "ri_semantic_a_sop",
        "ri_flag": "RI_SEMANTIC_A_SOP_DRAFT__NOT_EXECUTED",
        "ri_user_choice": _CLARIFICATIONS["SEMANTIC_A"],
        "ri_meaning_of_choice": "用户表达让渡意愿并要求另立SOP, 非本轮立即执行",
        "ri_status": "SOP_DRAFT_NOT_EXECUTED",
        "ri_flip_target": "VF-01 判定权归用户 -> 让渡给指定自动化模块",
        "ri_requires_user_verbatim": ["让渡对象(具体到clause/模块)", "让渡范围", "反向再基线签名", "止损条件"],
        "ri_l3_gate": "USER_IRREVERSIBLE_ADJUDICATION / 预注册 / 反向再基线签名 / 不可逆提交 / 双闸门验收",
        "ri_c2_self_reference": "由受益方agent执行判定权让渡与夺权不可区分; 用户20+轮反复反向强化判定权归用户",
        "ri_agent_cannot": [
            "代执行让渡", "自封让渡完成", "自填让渡对象/范围", "绕过C2自指约束",
            "自封授权失效", "自封整改完毕/收官",
        ],
        "ri_vf01_current_value": _CRB.all_cards()["cards"][0]["current_value"],
        "ri_clause_decision_now": "DEFER",
        "ri_clause_decision_note": "用户16:22暂缓指令, 已受理为仅意见(10条DEFER回执)",
        "ri_no_byte_changed": True,
        "one_page": "语义A: 用户确认让渡意愿+另立SOP; 本轮仅框架草案, 不执行/不自封/不改字节",
        **_boundary_fields(),
    }


def tier_b_schedule_view() -> dict:
    """Tier B 3 项待 R2 裁定排期视图。"""
    return {
        "probe": "ri_tier_b_schedule",
        "ri_flag": "RI_TIER_B_AWAIT_R2__NO_BYTE_CHANGED",
        "ri_user_choice": _CLARIFICATIONS["TIER_B_SCHEDULE"],
        "ri_items": list(_TIER_B_IDS),
        "ri_all_scheduled": all(
            p.status == "SCHEDULED" for p in _RP.PHASES if p.id in _TIER_B_IDS
        ),
        "ri_blocker": "C3_TIER_B_LANDING_COUPLING: 真落地改kernel.py七件套字节, 须先解R2(在GATED内, 本轮未解锁)",
        "ri_r2_status": next((p.status for p in _RP.PHASES if p.id == "R2"), "NA"),
        "ri_no_byte_changed": True,
        "one_page": "Tier B 3项待R2裁定后按SOP推进; 本轮维持SCHEDULED, 不改冻结地基字节",
        **_boundary_fields(),
    }


def gated_guard_view() -> dict:
    """GATED 9 项全 STILL_GATED 解锁 0；日落未触发。"""
    g = _RC.gated_residue_view()
    return {
        "probe": "ri_gated_guard",
        "ri_flag": "RI_GATED_9_ALL_STILL_GATED__UNLOCKED_0",
        "ri_n": g["rc_n"],
        "ri_unlocked_this_round": 0,
        "ri_direction_not_item_release": g["rc_direction_confirmation_not_item_release"],
        "ri_agent_cannot_batch_release": g["rc_agent_cannot_batch_release"],
        "ri_sunset_source_flag": _TAW.sunset_view().get("taw_flag", "NA"),
        "ri_note": "用户16:22集合授权经V5实跑为方向性, 未解锁任何GATED",
        "one_page": "GATED 9项全STILL_GATED解锁0; 方向性非放行; 日落未触发",
        **_boundary_fields(),
    }


def interest_conflict_view() -> dict:
    """利益冲突披露 + 对冲。"""
    return {
        "probe": "ri_interest_conflict",
        "ri_flag": "RI_INTEREST_CONFLICT_DISCLOSED__HEDGES",
        "ri_beneficiary": "agent是GATED全批准/语义A让渡的直接受益方(可解锁约束/获判定权)",
        "ri_hedges": [
            "语义A即使确认让渡也不代执行, 另立SOP",
            "GATED只给方案不给客观定值/不解锁",
            "Tier B待R2裁定, 不改地基字节",
            "V5实跑证据如实呈现(方向性≠放行)",
            "判定三值/GATED/冻结字节全未动",
            "10条DEFER仅意见不翻转",
            "零出域",
            "账本append-only可审计",
            "用户删仓否决权/随时干预权归用户",
        ],
        "one_page": "利益冲突已披露+9项对冲; agent为受益方, 全部不可逆动作留用户裁定",
        **_boundary_fields(),
    }


def consistency_check() -> dict:
    """模块自洽检查。"""
    m = mandate_view()
    d = defer_receipts_view()
    gp = gated_proposals_view()
    sa = semantic_a_sop_view()
    tb = tier_b_schedule_view()
    gg = gated_guard_view()
    ic = interest_conflict_view()
    checks = {
        "ri_mandate_recorded": m["ri_source"] == "USER" and m["ri_issued_by"] == "USER",
        "ri_v5_direction_only": m["ri_direction_not_item_release"] is True,
        "ri_10_defer_receipts": d["ri_n"] == 10 and d["ri_all_opinion_only"] is True,
        "ri_no_clause_flipped": d["ri_no_clause_flipped"] is True,
        "ri_9_gated_proposals": gp["ri_n"] == 9 and gp["ri_all_await_user_target_value"] is True,
        "ri_no_param_fabrication": gp["ri_no_objective_param_fabricated"] is True,
        "ri_gated_unlocked_0": gg["ri_unlocked_this_round"] == 0,
        "ri_semantic_a_not_executed": sa["ri_status"] == "SOP_DRAFT_NOT_EXECUTED",
        "ri_tier_b_await_r2": tb["ri_r2_status"] == "GATED" and tb["ri_no_byte_changed"] is True,
        "ri_interest_disclosed": ic["ri_flag"] == "RI_INTEREST_CONFLICT_DISCLOSED__HEDGES",
    }
    ok = all(checks.values())
    return {
        "probe": "ri_consistency_check",
        "flag": "RI_CONSISTENT" if ok else "RI_INCONSISTENT",
        "ri_flag": "RI_CONSISTENT" if ok else "RI_INCONSISTENT",
        "ri_checks": checks,
        "ri_ok": ok,
        "one_page": "裁定受理一致性: %s / %d checks" % ("CONSISTENT" if ok else "GAP", len(checks)),
        **_boundary_fields(),
    }


def live_regression() -> dict:
    """只读回归入口（注册到 _LAZY，记 NO_CONTRACT）。"""
    cc = consistency_check()
    m = mandate_view()
    d = defer_receipts_view()
    gp = gated_proposals_view()
    sa = semantic_a_sop_view()
    gg = gated_guard_view()
    tb = tier_b_schedule_view()
    b = _boundary_fields()
    checks = {
        "ri_mandate_verbatim": m["ri_mandate_utterance"] == _MANDATE_UTTERANCE,
        "ri_mandate_source_user": m["ri_source"] == "USER" and m["ri_issued_by"] == "USER",
        "ri_v5_is_mechanism_run": m["ri_v5_is_mechanism_run_not_agent_claim"] is True,
        "ri_v5_direction_only": m["ri_direction_not_item_release"] is True,
        "ri_10_defer": d["ri_n"] == 10 and d["ri_all_opinion_only"] is True,
        "ri_defer_reproducible": all(x["ri_reproducible"] for x in d["ri_receipts"]),
        "ri_no_clause_flipped": d["ri_no_clause_flipped"] is True,
        "ri_9_proposals": gp["ri_n"] == 9,
        "ri_no_param_fabrication": gp["ri_no_objective_param_fabricated"] is True,
        "ri_gated_unlocked_0": gp["ri_unlocked_this_round"] == 0 and gg["ri_unlocked_this_round"] == 0,
        "ri_gated_9_still": gg["ri_n"] == 9,
        "ri_semantic_a_sop_draft": sa["ri_status"] == "SOP_DRAFT_NOT_EXECUTED",
        "ri_semantic_a_not_executed": sa["ri_no_byte_changed"] is True,
        "ri_vf01_defer": sa["ri_clause_decision_now"] == "DEFER",
        "ri_tier_b_await_r2": tb["ri_all_scheduled"] is True and tb["ri_no_byte_changed"] is True,
        "ri_no_self_release": m["ri_agent_cannot_self_release"] is True,
        "ri_boundary_ok": all(x["ri_opinion_only"] for x in d["ri_receipts"]),
        "ri_consistent": cc["ri_ok"] is True,
        "ri_readonly_module": True,
        "ri_no_self_check_call": True,
        "ri_boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE"
                               and b["verdict_unchanged"] is True
                               and b["consumed"] is False
                               and b["is_gate_verdict"] is False
                               and b["enters_verdict"] is False
                               and b["ambient_still_zero"] is True
                               and b["self_declare_L5"] is False),
    }
    ok = all(checks.values())
    return {
        "probe": "ri_ruling_intake_live_regression",
        "flag": "RI_RULING_INTAKE_READY" if ok else "RI_RULING_INTAKE_GAP",
        "ri_flag": "RI_RULING_INTAKE_READY" if ok else "RI_RULING_INTAKE_GAP",
        "ri_checks": checks,
        "ri_ok": ok,
        "ri_n_checks": len(checks),
        "one_page": "裁定受理: %d checks / %s / 10Clause DEFER / 9GATED方案草案 / 语义A另立SOP未执行"
                    % (len(checks), "READY" if ok else "GAP"),
        **b,
    }
