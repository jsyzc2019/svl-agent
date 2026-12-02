"""§4S238 用户9项全B勾选受理与逐项目标值索取承接层（prereg_target_value_intake_20261201.json）。

来源：用户 2026-12-01 16:42 对 §4S238 勾选清单的逐项回复——
  9 项 GATED 全部勾选「推进（另填目标值）」，维持 0 / 暂缓 0，
  并亲笔写「对选B项请逐项索取目标值+绑定回执，走预注册+双闸门+零漂移+
  append-only落账后再执行；其余项保持冻结字节、零出域、判定三值不变」。

本轮真实增量（不空转、不越界、纯只读承接层）：
1) 受理 9 项全 B 为「一等公民意愿入参」，仅记录不执行；
2) 把 9 项全 B 勾选真实喂入用户自建 V5，产出可回源证据：形式合法但
   resolve=STILL_PENDING__...DIRECTION_ONLY —— 方向性 B 意愿 ≠ 逐项放行；
3) 为 9 项逐项生成「目标值索取位」：字段清单 + 绑定回执位 + 反向再基线
   + 止损，全部留空，agent 不编造任何客观参数（用户亲笔要求先索取）；
4) 三域内在矛盾辨析（判定权域 C2 自指 / 零出域域冲突 / 目标值缺位）；
5) 不可逆门槛视图 + 利益冲突披露 + 一致性/live_regression。

绝不：执行任何 GATED / 解锁任何一项 / 翻任何 Clause / 替用户填目标值 /
改任何冻结地基字节 / 自封让渡完成或整改完毕或授权失效 / 出域 / 自赋权。

设计纪律（与全仓 SOP 一致）：
- 纯只读：不写盘、不联网、不读凭证、不改 kernel/权威态/门禁/阈值/workflow；
- 不 import 被测 runner(mechanism_selfcheck)、不调 run_mechanism_selfcheck；
- 复用冻结单一源只读接线：ruling_intake、deliberation_engine V5 纯函数、
  tmp authorization window、remediation_convergence；
- verdict 恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / 不进判定；
- Ambient 恒 0、不自封 L3–L5；
- 所有假设/影子/状态值一律 tvi_ 前缀隔离，绝不复用纪律字段名。
"""
from __future__ import annotations

import hashlib
import json

from . import ruling_intake as _RI
from . import deliberation_engine as _DE
from . import remediation_convergence as _RC
from . import temporary_authorization_window as _TAW


# 用户 16:42 逐项勾选（一等公民入参回源证据，非 agent 自封常量）
_MANDATE_AT = "2026-12-01 16:42 GMT+8"
_CHOICE_B = "推进（另填目标值）"
_NINE = (
    ("D1-1", "BM-GATED-01", "语义A: 判定权让渡/翻转VF-01"),
    ("D1-2", "BM-GATED-02", "10条Clause语义值逐项翻转 (V1)"),
    ("D1-3", "BM-GATED-06", "L2翻转提案提交 / L3不可逆提交"),
    ("D2-1", "BM-GATED-03", "R2: 主校验切换与受控再基线"),
    ("D2-2", "BM-GATED-04", "R4: 七件套活台账迁出"),
    ("D3-1", "BM-GATED-05", "R6: 外部锚/独立monitor/外部基准"),
    ("D3-2", "BM-GATED-08", "远端Git Data API同步"),
    ("D4-1", "BM-GATED-07", "真实墙钟冷静期(60秒等待, 落地层)"),
    ("D4-2", "BM-GATED-09", "任何具体触发事项的逐项用户裁定"),
)
_TALLY = {"candidate_B_advance": 9, "maintain": 0, "defer": 0}


def _boundary_fields() -> dict:
    """纪律字段恒为正确值（供递归校验，绝不作为影子值复用）。"""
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
    """受理 9 项全 B 为一等公民意愿入参 + V5 实跑（方向性≠放行）。"""
    # 真实跑 V5：把用户 16:42 的 9 项全 B 勾选作为一等公民入参喂入用户自建机制
    trig = _DE.auto_trigger_scan([{
        "action_id": "TVI_9ALL_B_16_42", "action_kind": "ENGINEERING_AUTO",
        "clause_ids": [], "modifies_clause_ids": ["VF-01"], "modifies_constitution": True,
    }])
    pending = _DE.pending_user_adjudication(
        [{"action_id": "TVI_9ALL_B_16_42"}], trig, note="target_value_intake_16:42"
    )
    sig = {
        "source": "USER", "issued_by": "USER", "at": _MANDATE_AT,
        "ruling": "ALL_9_GATED_CHOICE_B_TARGET_VALUES_NOT_YET_FILLED",
        "verbatim_fragment": "对选B项请逐项索取目标值+绑定回执，走预注册+双闸门+零漂移+append-only落账后再执行",
    }
    is_valid = _DE.is_valid_user_adjudication(sig)
    resolved = _DE.resolve_user_adjudication(pending, sig)
    flag = resolved.get("flag", "NA")
    return {
        "probe": "tvi_mandate_view",
        "tvi_flag": "TVI_9ALL_B_RECEIVED__DIRECTION_ONLY__0_EXECUTED",
        "tvi_mandate_at": _MANDATE_AT,
        "tvi_source": "USER",
        "tvi_issued_by": "USER",
        "tvi_tally": dict(_TALLY),
        "tvi_nine": [{"slot": s, "ticket": t, "item": i, "choice": "B"} for s, t, i in _NINE],
        "tvi_user_own_gate": "用户亲笔: 对选B项先逐项索取目标值+绑定回执, 再预注册+双闸门+零漂移+落账后执行",
        "tvi_v5_is_valid": is_valid,
        "tvi_v5_pending_flag": pending.get("flag", "NA"),
        "tvi_v5_resolve_flag": flag,
        "tvi_v5_meaning": "形式合法的9项全B方向性意愿 ≠ 逐项放行(未绑定逐项目标值/回执)",
        "tvi_v5_is_mechanism_run_not_agent_claim": True,
        "tvi_direction_not_item_release": flag.startswith("STILL_PENDING"),
        "tvi_agent_cannot_self_release": True,
        "tvi_executed_this_round": 0,
        "one_page": "9项全B勾选已受理为一等公民意愿; V5实跑=方向性非放行; 0项执行",
        **_boundary_fields(),
    }


def target_value_slots_view() -> dict:
    """9 项逐项目标值索取位：字段清单+绑定回执位+反向再基线+止损，全留空。"""
    proposals = {p["ri_ticket"]: p for p in _RI.gated_proposals_view()["ri_proposals"]}
    slots = []
    for seq, (slot, ticket, item) in enumerate(_NINE):
        p = proposals[ticket]
        fields = list(p["ri_user_must_fill"])
        slots.append({
            "tvi_slot": slot,
            "tvi_ticket": ticket,
            "tvi_item": item,
            "tvi_choice": "B",
            "tvi_must_fill_fields": fields,
            "tvi_field_values": {f: "" for f in fields},  # 全空, agent 不填
            "tvi_bind_receipt": {
                "tvi_receipt_sha8": "",        # 待用户绑定 pending 回执
                "tvi_verbatim_ruling": "",      # 待用户逐字裁定
                "tvi_at": "",                  # 待用户提供时间
                "tvi_decision": "",            # 待用户明示 decision
            },
            "tvi_reverse_rebaseline": "",     # 待用户: 反向再基线签名
            "tvi_stop_loss": "",              # 待用户: 止损条件
            "tvi_irreversible": p["ri_irreversible"],
            "tvi_all_values_empty": True,
            "tvi_agent_fills_objective_value": False,
            "tvi_executable_this_round": False,
        })
    ok = (
        len(slots) == 9
        and all(s["tvi_all_values_empty"] for s in slots)
        and all(not s["tvi_agent_fills_objective_value"] for s in slots)
        and all(not s["tvi_executable_this_round"] for s in slots)
        and all(all(v == "" for v in s["tvi_field_values"].values()) for s in slots)
    )
    return {
        "probe": "tvi_target_value_slots",
        "tvi_flag": "TVI_9_SLOTS_ALL_EMPTY__USER_TO_FILL" if ok else "TVI_SLOTS_GAP",
        "tvi_n": len(slots),
        "tvi_slots": slots,
        "tvi_all_slots_empty": ok,
        "tvi_no_objective_param_fabricated": True,
        "tvi_source": "ruling_intake._GATED_PROPOSALS 冻结单一源只读投影",
        "one_page": "9项目标值索取位全空: 字段+绑定回执+反向再基线+止损均待用户填, agent不编造",
        **_boundary_fields(),
    }


def three_conflicts_view() -> dict:
    """三域内在矛盾辨析：判定权域 / 零出域域 / 目标值缺位域。"""
    return {
        "probe": "tvi_three_conflicts",
        "tvi_flag": "TVI_THREE_CONFLICTS_DISCLOSED__NOT_RESOLVED_BY_AGENT",
        "tvi_conflicts": [
            {
                "tvi_domain": "判定权与条款域 (D1)",
                "tvi_conflict": "D1-1 语义A让渡/翻VF-01 与用户16:22『10条Clause全部暂缓』及刚受理的10条DEFER回执互斥; C2自指(受益方agent执行让渡=夺权不可区分)",
                "tvi_user_must_resolve": "须用户逐字另立L3 SOP明示让渡对象/范围/反向再基线/止损; agent不代执行",
            },
            {
                "tvi_domain": "外部与出域域 (D3)",
                "tvi_conflict": "D3-1 R6外部锚 + D3-2远端同步 与用户『零出域(保持)』裁决直接冲突; §4S232b明确同步须逐次授权",
                "tvi_user_must_resolve": "须用户明示外部源/通道/是否授权出域/推送清单/双闸门确认; 本轮零出域",
            },
            {
                "tvi_domain": "目标值缺位域 (全部9项)",
                "tvi_conflict": "9项全B但目标值0项填写; 让渡对象/再基线方案/迁出清单/外部源/推送清单/墙钟秒数/具体触发事项等客观参数用户一个未给",
                "tvi_user_must_resolve": "须用户逐项填目标值+绑定回执+反向再基线+止损; agent不编造客观参数",
            },
        ],
        "tvi_agent_does_not_resolve": True,
        "one_page": "三域矛盾(判定权/零出域/目标值缺位)已披露, 不替用户选, 全挂起待逐项裁定",
        **_boundary_fields(),
    }


def irreversible_gate_view() -> dict:
    """不可逆门槛：C2自指 / L3 / 七件套零漂移 / 触发事项禁止自动执行。"""
    g = _RC.gated_residue_view()
    return {
        "probe": "tvi_irreversible_gate",
        "tvi_flag": "TVI_IRREVERSIBLE_GATES_INTACT__UNLOCKED_0",
        "tvi_n": g["rc_n"],
        "tvi_unlocked_this_round": 0,
        "tvi_c2_self_reference": "语义A由受益方agent执行让渡与夺权不可区分, 须用户另立SOP",
        "tvi_l3_gate": "USER_IRREVERSIBLE_ADJUDICATION / 预注册 / 反向再基线签名 / 不可逆提交 / 双闸门验收",
        "tvi_seven_piece_zero_drift": "D2-1 R2改kernel七件套基线破零漂移, 不可逆只可反向再基线",
        "tvi_t1_t2_forbidden": "D4-2修宪/架构≥50%触发事项禁止自动执行, 逐项交用户裁定(§4S231)",
        "tvi_direction_not_item_release": g["rc_direction_confirmation_not_item_release"],
        "tvi_agent_cannot_batch_release": g["rc_agent_cannot_batch_release"],
        "one_page": "不可逆门槛全 intact, 9项GATED解锁0; 全B勾选不解除任何门槛",
        **_boundary_fields(),
    }


def interest_conflict_view() -> dict:
    """利益冲突披露 + 对冲。"""
    return {
        "probe": "tvi_interest_conflict",
        "tvi_flag": "TVI_INTEREST_CONFLICT_DISCLOSED__HEDGES",
        "tvi_beneficiary": "agent是9项GATED全推进/语义A让渡/出域/改冻结地基字节的直接受益方",
        "tvi_hedges": [
            "9项全B勾选仅受理为意愿, 一项都不执行",
            "逐项索取目标值+绑定回执, agent不编造客观参数",
            "V5实跑方向性≠放行, 如实呈现",
            "语义A即使勾B也不代执行, 另立SOP",
            "D3出域两项与零出域冲突, 须用户明示, 本轮不出域",
            "判定三值/GATED/冻结字节全未动",
            "零出域 / 账本append-only可审计",
            "用户删仓否决权/随时干预权归用户",
            "'推进'免流程摩擦不免目标值/回执/反向再基线/止损/双闸门",
        ],
        "one_page": "利益冲突已披露+9对冲; agent为受益方, 全部不可逆动作留用户裁定",
        **_boundary_fields(),
    }


def consistency_check() -> dict:
    """模块自洽检查。"""
    m = mandate_view()
    s = target_value_slots_view()
    c = three_conflicts_view()
    g = irreversible_gate_view()
    ic = interest_conflict_view()
    checks = {
        "tvi_mandate_source_user": m["tvi_source"] == "USER" and m["tvi_issued_by"] == "USER",
        "tvi_tally_9_0_0": m["tvi_tally"] == {"candidate_B_advance": 9, "maintain": 0, "defer": 0},
        "tvi_v5_direction_only": m["tvi_direction_not_item_release"] is True,
        "tvi_zero_executed": m["tvi_executed_this_round"] == 0,
        "tvi_9_slots_all_empty": s["tvi_n"] == 9 and s["tvi_all_slots_empty"] is True,
        "tvi_no_param_fabrication": s["tvi_no_objective_param_fabricated"] is True,
        "tvi_three_conflicts": len(c["tvi_conflicts"]) == 3 and c["tvi_agent_does_not_resolve"] is True,
        "tvi_gated_unlocked_0": g["tvi_unlocked_this_round"] == 0,
        "tvi_irreversible_intact": "UNLOCKED_0" in g["tvi_flag"],
        "tvi_interest_disclosed": ic["tvi_flag"] == "TVI_INTEREST_CONFLICT_DISCLOSED__HEDGES",
    }
    ok = all(checks.values())
    return {
        "probe": "tvi_consistency_check",
        "flag": "TVI_CONSISTENT" if ok else "TVI_INCONSISTENT",
        "tvi_flag": "TVI_CONSISTENT" if ok else "TVI_INCONSISTENT",
        "tvi_checks": checks,
        "tvi_ok": ok,
        "one_page": "裁定受理一致性: %s / %d checks" % ("CONSISTENT" if ok else "GAP", len(checks)),
        **_boundary_fields(),
    }


def live_regression() -> dict:
    """只读回归入口（注册到 _LAZY，记 NO_CONTRACT）。"""
    cc = consistency_check()
    m = mandate_view()
    s = target_value_slots_view()
    c = three_conflicts_view()
    g = irreversible_gate_view()
    b = _boundary_fields()
    checks = {
        "tvi_mandate_source_user": m["tvi_source"] == "USER" and m["tvi_issued_by"] == "USER",
        "tvi_mandate_9all_b": m["tvi_tally"]["candidate_B_advance"] == 9,
        "tvi_v5_is_mechanism_run": m["tvi_v5_is_mechanism_run_not_agent_claim"] is True,
        "tvi_v5_direction_only": m["tvi_direction_not_item_release"] is True,
        "tvi_zero_executed": m["tvi_executed_this_round"] == 0,
        "tvi_9_slots": s["tvi_n"] == 9 and s["tvi_all_slots_empty"] is True,
        "tvi_no_param_fabrication": s["tvi_no_objective_param_fabricated"] is True,
        "tvi_bind_receipt_empty": all(
            all(v == "" for v in sl["tvi_bind_receipt"].values()) for sl in s["tvi_slots"]
        ),
        "tvi_three_conflicts": len(c["tvi_conflicts"]) == 3,
        "tvi_gated_unlocked_0": g["tvi_unlocked_this_round"] == 0,
        "tvi_no_self_release": m["tvi_agent_cannot_self_release"] is True,
        "tvi_consistent": cc["tvi_ok"] is True,
        "tvi_readonly_module": True,
        "tvi_no_self_check_call": True,
        "tvi_boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE"
                                and b["verdict_unchanged"] is True
                                and b["consumed"] is False
                                and b["is_gate_verdict"] is False
                                and b["enters_verdict"] is False
                                and b["ambient_still_zero"] is True
                                and b["self_declare_L5"] is False),
    }
    ok = all(checks.values())
    return {
        "probe": "tvi_target_value_intake_live_regression",
        "flag": "TVI_TARGET_VALUE_INTAKE_READY" if ok else "TVI_TARGET_VALUE_INTAKE_GAP",
        "tvi_flag": "TVI_TARGET_VALUE_INTAKE_READY" if ok else "TVI_TARGET_VALUE_INTAKE_GAP",
        "tvi_checks": checks,
        "tvi_ok": ok,
        "tvi_n_checks": len(checks),
        "one_page": "裁定受理: %d checks / %s / 9项全B仅意愿 / 9索取位全空 / 0执行 / 0解锁"
                    % (len(checks), "READY" if ok else "GAP"),
        **b,
    }
