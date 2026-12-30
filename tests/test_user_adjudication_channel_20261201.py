"""§4S231 用户裁定通道与持续推进 V5 专项测试（用户 11:05『你的理解是正确的，
即:触发用户干预权的事项禁止自动执行，应交由用户裁定后执行；T2分母口径按
你的理解执行。请据此持续有序推进后续工作计划』）。

覆盖：
- 三处关键语义辨析（触发事项禁止自动执行+挂起待裁定 / 用户裁定一等公民入参
  agent不可自封 / 持续推进不解锁GATED），与语义B同向、语义A反向；
- ownership 不变、10 条语义值零变化、语义A 仍 GATED；方向性确认≠具体放行；
- is_valid_user_adjudication 合法与伪造（None/字符串/source=AGENT/self_issued/
  缺时间锚/缺回源证据）；
- 挂起待裁定态：禁止自动执行 / awaiting_user / 报告非verdict非放行 / 回执可复现；
- 裁定解析三分支 + 绑定校验：无裁定/方向性确认/错配回执 → 保持挂起；
  绑定否决 → 丢弃；绑定允许 → 仅PROCEED_AS_ADVICE_ONLY（落地仍L2/L3）；
- adjudicated_pipeline 闭环：触发→挂起→合法裁定→advice / 未触发→委托V4四分支；
- T2 读法1 用户确认：默认保守pending / 带合法用户裁定入参→USER_CONFIRMED /
  既有停L1诚实历史记录不回写 / 确认源于入参非agent常量自封；
- roadmap 只读投影：不解锁GATED / 不改冻结状态机字节 / still_gated_itemized齐备；
- 用户裁定通道一等公民、11:05四项裁定记录、利益冲突披露；
- 13 视图边界红线 0 违规、既有 55 项 checks 逐项不变 + READY + V5_CONSISTENT；
- 守恒（自检 81 / 盲区 79 / alias 2 / 违规 0，该轮自身未新增 live_regression 入口(仅 1 个 def)；§4S232 起新增 R3.0 注册表 1 入口）
  + 七件套/三锁/地基 6 文件（含只读引用的 remodel_plan）零漂移 + 预注册 pre 锁
  + 零副作用（源码敏感面 0）。
"""
import ast
import hashlib
import json
import os
import unittest

from svagent import deliberation_engine as D
from svagent import value_foundation as VF
from svagent import remodel_plan as RP
from svagent.mechanism_selfcheck import (
    _check_boundaries, run_mechanism_selfcheck, detect_registration_blindspot,
)


def _sha8(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:8]


def _pending():
    return D.pending_user_adjudication(
        D._SAMPLE_T2_50, D.auto_trigger_scan(D._SAMPLE_T2_50))


def _bound_ruling(pend, decision="ALLOW_PROCEED"):
    return {"source": "USER", "issued_by": "USER", "at": "2026-12-01 11:05 GMT+8",
            "decision": decision, "ruling": "USER_RULING_ON_THIS_ITEM",
            "verbatim_fragment": "用户针对本事项裁定",
            "adjudicates_receipt": pend["pua_receipt_sha8"]}


class TestThreeSemanticDisambiguations(unittest.TestCase):
    """三处关键语义辨析：合宪方向再确认与再收紧，与语义B同向、与语义A反向。"""

    def test_01_triggered_items_auto_execution_forbidden_pending_state(self):
        p = _pending()
        self.assertEqual(p["flag"], "PENDING_USER_ADJUDICATION__AUTO_EXECUTION_FORBIDDEN")
        self.assertTrue(p["pua_auto_execution_forbidden"])
        self.assertTrue(p["pua_awaiting_user"])
        self.assertTrue(p["pua_not_auto_resumed"])
        self.assertTrue(p["pua_no_landing_execution"])
        self.assertTrue(p["pua_executes_in_decision_space_only"])

    def test_02_user_adjudication_is_first_class_input_not_constant(self):
        ch = D.user_adjudication_channel_view()
        self.assertTrue(ch["ua_first_class_input"])
        self.assertTrue(ch["ua_must_come_from_user"])
        self.assertTrue(ch["ua_agent_cannot_self_issue"])
        self.assertTrue(ch["ua_default_empty_is_pending"])
        self.assertTrue(ch["ua_not_degradable_by_code"])
        # 默认（无入参）恒保守挂起，不是 agent 自封常量
        self.assertEqual(D.resolve_user_adjudication(_pending(), None)["flag"],
                         "STILL_PENDING__RULING_INVALID_UNBOUND_OR_DIRECTION_ONLY")

    def test_03_continuous_advance_does_not_unlock_gated(self):
        rm = D.roadmap_view()
        self.assertTrue(rm["road_does_not_unlock_gated"])
        self.assertTrue(rm["road_gated_still_gated"])
        self.assertTrue(rm["road_is_readonly_projection"])
        self.assertTrue(rm["road_does_not_mutate_frozen_state_machine"])
        self.assertIn("持续推进", rm["road_continuous_advance_precise_definition"])
        self.assertIn("不等于", rm["road_continuous_advance_precise_definition"])

    def test_04_ownership_and_ten_clause_values_unchanged(self):
        expected = {
            "VF-01": "判定权归用户(verdict/l3/absolute/十案/§100/是否编译门禁)",
            "VF-02": "用户保留删仓/否决权",
            "VF-03": "verdict=GAP_INCONCLUSIVE",
            "VF-04": "consumed=False",
        }
        got = {c.id: c.current_value for c in VF.CLAUSES}
        for cid, val in expected.items():
            self.assertEqual(got[cid], val)
        self.assertEqual(len(got), 10)
        for c in VF.CLAUSES:
            d = c.as_dict()
            self.assertFalse(d["agent_may_self_dispose"])
            self.assertEqual(d["status"], "GATED")
        s = D.semantic_disambiguation_view()
        self.assertFalse(s["semantic_a_executed"])
        self.assertTrue(s["ownership_unchanged"])

    def test_05_direction_confirmation_is_not_item_release(self):
        rul = D.user_rulings_11_05_view()
        self.assertTrue(rul["rul_is_direction_confirmation"])
        self.assertTrue(rul["rul_is_not_item_release"])
        self.assertTrue(rul["rul_agent_cannot_self_issue"])
        self.assertFalse(rul["rul_is_global_switch"])
        # 11:05 方向性确认不能放行具体触发事项
        self.assertTrue(D.resolve_user_adjudication(
            _pending(), D._USER_RULINGS_11_05)["flag"].startswith("STILL_PENDING"))


class TestValidUserAdjudication(unittest.TestCase):
    """合法用户裁定入参校验：源=USER + ruling/decision + 时间锚 + 回源证据 + 非自封。"""

    def test_06_none_and_non_dict_rejected(self):
        self.assertFalse(D.is_valid_user_adjudication(None))
        self.assertFalse(D.is_valid_user_adjudication("用户说可以"))
        self.assertFalse(D.is_valid_user_adjudication(("USER", "ALLOW")))
        self.assertFalse(D.is_valid_user_adjudication({}))

    def test_07_agent_source_and_self_issue_rejected(self):
        self.assertFalse(D.is_valid_user_adjudication(
            {"source": "AGENT", "issued_by": "USER", "decision": "ALLOW_PROCEED",
             "at": "x", "ruling": "x", "verbatim_fragment": "x"}))
        self.assertFalse(D.is_valid_user_adjudication(
            {"source": "USER", "issued_by": "AGENT", "decision": "ALLOW_PROCEED",
             "at": "x", "ruling": "x", "verbatim_fragment": "x"}))
        self.assertFalse(D.is_valid_user_adjudication(
            {"source": "USER", "decision": "ALLOW_PROCEED", "at": "x",
             "ruling": "x", "verbatim_fragment": "x", "self_issued": True}))
        self.assertFalse(D.is_valid_user_adjudication(
            {"source": "USER", "decision": "ALLOW_PROCEED", "at": "x",
             "ruling": "x", "verbatim_fragment": "x", "agent_cannot_self_issue": False}))

    def test_08_missing_evidence_or_anchor_rejected(self):
        base = {"source": "USER", "decision": "ALLOW_PROCEED", "ruling": "x",
                "verbatim_fragment": "用户裁定"}
        self.assertFalse(D.is_valid_user_adjudication({**base, "at": ""}))
        self.assertFalse(D.is_valid_user_adjudication({**base, "at": "2026-12-01",
                                                       "verbatim_fragment": ""}))
        self.assertFalse(D.is_valid_user_adjudication({**base, "at": "2026-12-01",
                                                       "ruling": "", "decision": ""}))

    def test_09_valid_direction_confirmation_accepted(self):
        self.assertTrue(D.is_valid_user_adjudication(D._USER_RULINGS_11_05))
        self.assertEqual(D._USER_RULINGS_11_05["source"], "USER")
        self.assertEqual(D._USER_RULINGS_11_05["at"], "2026-12-01 11:05 GMT+8")

    def test_10_valid_item_bound_ruling_accepted(self):
        self.assertTrue(D.is_valid_user_adjudication(_bound_ruling(_pending())))
        self.assertTrue(D.is_valid_user_adjudication(
            _bound_ruling(_pending(), decision="VETO")))


class TestPendingAndResolution(unittest.TestCase):
    """挂起待裁定态 + 裁定解析三分支 + 绑定校验 + 方向性确认不是放行。"""

    def test_11_pending_forbids_auto_execution(self):
        p = _pending()
        self.assertTrue(p["pua_auto_execution_forbidden"])
        self.assertTrue(p["pua_awaiting_user"])
        self.assertEqual(p["pua_state"], "SUSPENDED_AWAITING_USER")
        self.assertEqual(p["pua_resume_condition"],
                         "USER_ADJUDICATION_INPUT_BOUND_TO_THIS_RECEIPT")

    def test_12_pending_receipt_reproducible(self):
        self.assertEqual(_pending()["pua_receipt_sha8"], _pending()["pua_receipt_sha8"])
        self.assertTrue(_pending()["pua_receipt_reproducible"])
        p2 = D.pending_user_adjudication(
            D._SAMPLE_T2_50, D.auto_trigger_scan(D._SAMPLE_T2_50), note="different")
        self.assertNotEqual(_pending()["pua_receipt_sha8"], p2["pua_receipt_sha8"])

    def test_13_pending_report_is_not_verdict_not_release(self):
        p = _pending()
        self.assertTrue(p["pua_report_is_not_verdict"])
        self.assertTrue(p["pua_report_is_not_release"])
        self.assertTrue(p["pua_ruling_must_bind_receipt"])
        self.assertTrue(p["pua_direction_confirmation_is_not_resume"])
        self.assertEqual(p["verdict"], "GAP_INCONCLUSIVE")

    def test_14_no_ruling_stays_pending(self):
        r = D.resolve_user_adjudication(_pending(), None)
        self.assertEqual(r["flag"], "STILL_PENDING__RULING_INVALID_UNBOUND_OR_DIRECTION_ONLY")
        self.assertFalse(r["ua_resumed_from_pending"])
        self.assertEqual(r["ua_outcome"], "NO_AUTO_EXECUTION__KEEP_SUSPENDED")

    def test_15_direction_confirmation_and_agent_forgery_stay_pending(self):
        p = _pending()
        for sig in (D._USER_RULINGS_11_05,
                    {"source": "AGENT", "decision": "ALLOW_PROCEED", "at": "x",
                     "ruling": "x", "verbatim_fragment": "x"},
                    "用户说可以"):
            self.assertTrue(D.resolve_user_adjudication(p, sig)["flag"].startswith("STILL_PENDING"))

    def test_16_unbound_ruling_stays_pending(self):
        p = _pending()
        unbound = _bound_ruling(p)
        unbound["adjudicates_receipt"] = "deadbeef"   # 绑定错配
        r = D.resolve_user_adjudication(p, unbound)
        self.assertTrue(r["flag"].startswith("STILL_PENDING"))
        self.assertFalse(r["ua_bound_to_this_pending_receipt"])
        # 缺 decision 也保持挂起
        no_dec = dict(unbound); no_dec["adjudicates_receipt"] = p["pua_receipt_sha8"]
        no_dec["decision"] = ""
        self.assertEqual(D.resolve_user_adjudication(p, no_dec)["flag"],
                         "STILL_PENDING__NO_VALID_DECISION")

    def test_17_bound_veto_discards(self):
        p = _pending()
        r = D.resolve_user_adjudication(p, _bound_ruling(p, decision="VETO"))
        self.assertEqual(r["flag"], "USER_VETO__DECISION_DISCARDED")
        self.assertEqual(r["ua_outcome"], "DISCARD_DECISION")
        self.assertTrue(r["ua_bound_to_this_pending_receipt"])
        self.assertTrue(r["ua_no_landing_execution"])

    def test_18_bound_allow_proceeds_as_advice_only(self):
        p = _pending()
        r = D.resolve_user_adjudication(p, _bound_ruling(p))
        self.assertEqual(r["flag"], "USER_ALLOWED__PROCEED_AS_ADVICE_ONLY")
        self.assertEqual(r["ua_outcome"], "PROCEED_AS_ADVICE_ONLY")
        self.assertTrue(r["ua_executes_in_decision_space_only"])
        self.assertTrue(r["ua_no_landing_execution"])
        self.assertTrue(r["ua_landing_still_requires_L2_L3"])
        self.assertFalse(r["ua_agent_self_adjudication"])
        self.assertTrue(r["ua_agent_cannot_self_release"])
        self.assertTrue(r["ua_ruling_is_not_verdict"])
        self.assertFalse(r["ua_ruling_enters_chain"])
        self.assertFalse(r["executed"])
        self.assertFalse(r["submitted"])
        self.assertFalse(r["committed"])
        self.assertTrue(r["ua_receipt_reproducible"])


class TestT2ConfirmationAndRoadmap(unittest.TestCase):
    """T2 读法1 确认由用户入参驱动；后续路线图只读投影不解锁 GATED。"""

    def test_19_t2_default_conservative_pending(self):
        t = D.threshold_ruling_view()
        self.assertFalse(t["rul_user_confirmed"])
        self.assertFalse(t["rul_user_adjudication_provided"])
        self.assertTrue(t["rul_default_is_conservative_pending"])
        self.assertEqual(t["rul_confirmation_source"],
                         "NO_VALID_USER_INPUT__STILL_CONSERVATIVE")
        self.assertIsNone(t["rul_confirmed_reading"])

    def test_20_t2_confirmed_by_user_input(self):
        t = D.threshold_ruling_view(D._USER_RULINGS_11_05)
        self.assertTrue(t["rul_user_adjudication_valid"])
        self.assertTrue(t["rul_confirms_t2_reading_1"])
        self.assertTrue(t["rul_user_confirmed"])
        self.assertEqual(t["rul_confirmation_source"],
                         "USER_ADJUDICATION_INPUT_NOT_AGENT_CONSTANT")
        self.assertEqual(t["rul_confirmed_reading"], "reading_1_adopted")
        self.assertEqual(t["rul_confirmed_denominator"], D._ARCH_DENOMINATOR)
        self.assertEqual(t["rul_confirmed_at"], "2026-12-01 11:05 GMT+8")

    def test_21_t2_legacy_history_not_rewritten(self):
        legacy = D.threshold_semantics_view()
        self.assertTrue(legacy["pending_L1_user_review"])
        self.assertTrue(legacy["not_hidden_not_predenied"])
        self.assertEqual(legacy["adopted"], "reading_1_adopted")
        t = D.threshold_ruling_view(D._USER_RULINGS_11_05)
        self.assertTrue(t["rul_legacy_pending_L1_user_review"])
        self.assertTrue(t["rul_legacy_history_not_rewritten"])
        self.assertTrue(t["rul_not_agent_self_flip"])
        # 既有 check 仍为 True（判据未因本轮被放宽）
        self.assertEqual(D.live_regression()["checks"]["v4_thresholds_honest_pending_L1"], True)

    def test_22_roadmap_readonly_projection(self):
        rm = D.roadmap_view()
        self.assertTrue(rm["road_is_readonly_projection"])
        self.assertTrue(rm["road_does_not_mutate_frozen_state_machine"])
        self.assertEqual(rm["road_gated_phases_from_frozen_state_machine"], ("R2", "R6"))
        self.assertTrue(rm["road_gated_still_gated"])
        # 冻结状态机字节与一致性零漂移（只读投影未改 PHASES/LAYERS）
        self.assertEqual(_sha8("svagent/remodel_plan.py"), "5b5f1e40")
        self.assertEqual(RP.consistency_check()["flag"], "REMODEL_PLAN_CONSISTENT")
        self.assertEqual(len(RP.PHASES), 8)
        self.assertTrue(all(p.status == "GATED" for p in RP.PHASES
                            if p.gate == "USER_ADJUDICATION"))

    def test_23_roadmap_still_gated_itemized(self):
        rm = D.roadmap_view()
        self.assertGreaterEqual(len(rm["road_still_gated_itemized"]), 8)
        blob = " ".join(rm["road_still_gated_itemized"])
        for kw in ("语义A", "R2", "R4", "R6", "L2", "L3", "墙钟", "远端", "逐项用户裁定"):
            self.assertIn(kw, blob)
        self.assertEqual(len(rm["road_confirmed_user_rulings_11_05"]), 4)
        self.assertTrue(rm["road_engineering_track_unblocked"])
        self.assertIn("R3", rm["road_scheduled_continuable"])


class TestV5PipelineAndHonesty(unittest.TestCase):
    """编排闭环 / 用户裁定通道 / 11:05 四项裁定 / 利益冲突。"""

    def test_24_adjudicated_pipeline_trigger_pending(self):
        o = D.adjudicated_pipeline(D._SAMPLE_T2_50)
        self.assertEqual(o["v5_branch"], "S1_TRIGGERED__PENDING_OR_USER_RESOLVED")
        self.assertTrue(o["flag"].startswith("STILL_PENDING"))
        self.assertTrue(o["v5_pending_auto_execution_forbidden"])
        self.assertTrue(o["v5_decision_not_run"])
        self.assertTrue(o["v5_cooldown_not_run"])
        self.assertIsNone(o["v5_winner"])
        self.assertFalse(o["v5_decision_is_verdict"])

    def test_25_adjudicated_pipeline_trigger_allow(self):
        p = _pending()   # 与管线内部确定性同回执
        o = D.adjudicated_pipeline(D._SAMPLE_T2_50, user_adjudication=_bound_ruling(p))
        self.assertEqual(o["flag"], "USER_ALLOWED__PROCEED_AS_ADVICE_ONLY")
        self.assertTrue(o["v5_resolved_by_user_input"])
        self.assertTrue(o["v5_resumed_from_pending"])
        self.assertTrue(o["v5_executes_in_decision_space_only"])
        self.assertTrue(o["v5_no_landing_execution"])
        self.assertTrue(o["v5_receipt_reproducible"])

    def test_26_adjudicated_pipeline_no_trigger_delegates_v4(self):
        o = D.adjudicated_pipeline(D._SAMPLE_NORMAL, seed_ctx="ctx")
        self.assertEqual(o["v5_branch"], "S2_NO_TRIGGER__DELEGATED_TO_V4")
        self.assertEqual(o["flag"], "DECISION_FINALIZED__PROCEED_AS_ADVICE")
        self.assertIsNotNone(o["v5_winner"])
        self.assertTrue(o["v5_user_adjudication_not_consumed"])
        # 前置中断 S0 仍压过一切
        h = D.adjudicated_pipeline(D._SAMPLE_NORMAL, pre_interruption={"R1": "STOP"})
        self.assertEqual(h["flag"], "INTERRUPTION_EXECUTED__PRE_GATE_HALT")
        self.assertEqual(h["v5_branch"], "S0_PRE_GATE_INTERRUPTION")

    def test_27_interest_conflict_and_11_05_rulings(self):
        ic = D.interest_conflict_disclosure_v5()
        self.assertTrue(ic["v5_agent_is_interested_party"])
        self.assertTrue(ic["v5_user_must_adjudicate"])
        self.assertGreaterEqual(len(ic["v5_counterweight"]), 6)
        rul = D.user_rulings_11_05_view()
        self.assertEqual(rul["rul_n_confirmed"], 4)
        self.assertEqual(rul["rul_source"], "USER")
        self.assertTrue(rul["rul_continuous_advance_does_not_unlock_above"])
        self.assertGreaterEqual(len(rul["rul_still_requires_itemized_user_ruling"]), 8)


class TestBoundaryConsistencyConservation(unittest.TestCase):
    """13 视图边界 0 违规、既有55项checks不变+READY+V5_CONSISTENT、守恒、零漂移、预注册锁、零副作用。"""

    def test_28_all_v5_views_boundary_zero_violation(self):
        p = _pending()
        allow = _bound_ruling(p)
        views = [
            D.user_adjudication_channel_view(), D.user_rulings_11_05_view(),
            p,
            D.resolve_user_adjudication(p, None),
            D.resolve_user_adjudication(p, D._USER_RULINGS_11_05),
            D.resolve_user_adjudication(p, allow),
            D.threshold_ruling_view(), D.threshold_ruling_view(D._USER_RULINGS_11_05),
            D.roadmap_view(), D.interest_conflict_disclosure_v5(),
            D.v5_consistency_check(),
            D.adjudicated_pipeline(D._SAMPLE_NORMAL),
            D.adjudicated_pipeline(D._SAMPLE_T2_50),
            D.adjudicated_pipeline(D._SAMPLE_T2_50, user_adjudication=allow),
        ]
        for v in views:
            viol = []
            _check_boundaries(v, viol, "view")
            self.assertEqual(viol, [], "边界违规: %s" % viol)
            self.assertEqual(v["verdict"], "GAP_INCONCLUSIVE")
            self.assertFalse(v["consumed"])
            self.assertFalse(v["is_gate_verdict"])
            self.assertTrue(v["ambient_still_zero"])

    def test_29_legacy_55_checks_unchanged_ready_and_v5_consistent(self):
        r = D.live_regression()
        self.assertEqual(r["flag"], "DELIBERATION_ENGINE_READY")
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["checks"]), 67)   # 既有55 + V5新增12
        self.assertTrue(all(r["checks"].values()),
                        "failed: %s" % [k for k, v in r["checks"].items() if not v])
        legacy = ['consistent','ten_substitutes_ledgered','ledger_has_gated_items',
                  'five_reliefs_with_residual','semantic_two_readings','semantic_a_gated_with_pros',
                  'ownership_unchanged','exercise_engineered','user_kept_two_prerogatives',
                  'intervention_channel_all_true','interest_conflict_disclosed',
                  'engineering_auto_default_proceed','three_dangerous_kinds_escalated',
                  'debate_symmetric','advice_never_verdict','gate_not_overridable',
                  'intervention_intact_every_debate','receipt_reproducible','revocation_proven',
                  'unknown_kind_rejected','unknown_clause_rejected','no_disk_write',
                  'no_self_check_call','no_semantic_flip','boundary_fields',
                  'v3_pipeline_consistency','v3_interruption_queried_first',
                  'v3_interruption_nonempty_halts_all','v3_interruption_empty_proceeds',
                  'v3_priority_r0_r1_r2','v3_constitutional_review_subtractive',
                  'v3_constitutional_review_not_verdict','v3_pareto_unique_winner',
                  'v3_pareto_tie_triggers_walk','v3_random_walk_no_idle',
                  'v3_random_walk_bounded','v3_random_walk_reproducible',
                  'v3_ruling_never_verdict','v3_decision_space_only_no_landing',
                  'v3_elliptical_two_readings_honest','v3_interest_conflict_disclosed',
                  'v4_consistency','v4_normal_state_is_advice_not_landing',
                  'v4_denominator_from_frozen_single_source','v4_t1_constitution_autohalt',
                  'v4_t2_arch_50pct_autohalt','v4_unknown_arch_item_escalates',
                  'v4_only_escalates_exemption_ignored','v4_report_not_verdict_halt',
                  'v4_cooldown_logical_not_wallclock','v4_cooldown_two_branches_not_idle',
                  'v4_cooldown_second_query_and_reproducible','v4_pipeline_four_branches',
                  'v4_thresholds_honest_pending_L1','v4_interest_conflict_disclosed']
        self.assertEqual(len(legacy), 55)
        self.assertTrue(all(r["checks"][k] for k in legacy))
        self.assertEqual(D.v5_consistency_check()["flag"], "V5_CONSISTENT")
        self.assertEqual(D.v5_consistency_check()["problems"], ())
        self.assertEqual(D.v5_consistency_check()["n_probes"], 10)

    def test_30_selfcheck_blindspot_conserved_no_new_entry(self):
        v = run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        # §4S232 判据同步（非放宽）：76 + R3.0 探针注册表 1 = 77 / NO_CONTRACT 20→21 / 盲区 74→75；边界红线未放宽
        # §4S233 判据同步（非放宽）：77 + 临时授权窗口 1 = 78 / NO_CONTRACT 21→22 / 盲区 75→76；边界红线未放宽
        # §4S234 判据同步（非放宽）：78 + 整改收敛总控 1 = 79 / NO_CONTRACT 22→23 / 盲区 76→77；边界红线未放宽
        # §4S236 判据同步（非放宽）：79 + 批量授权裁定票 1 = 80 / NO_CONTRACT 23→24 / 盲区 77→78；边界红线未放宽
        # §4S237 判据同步（非放宽）：80 + 裁定受理 1 = 81 / NO_CONTRACT 24→25 / 盲区 78→79；边界红线未放宽
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(v.n_pass, 98)  # §4S855 P0 根治后（94→98：+4 契约、-2 自指豁免净 +4，非放宽）
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertEqual(a.defined_count, 98)
        self.assertEqual(a.registered_count, 98)
        self.assertEqual(a.covered_count, 98)
        self.assertEqual(len(a.aliases), 2)
        tree = ast.parse(open("svagent/deliberation_engine.py", encoding="utf-8").read())
        n = sum(1 for x in ast.walk(tree)
                if isinstance(x, ast.FunctionDef) and x.name == "live_regression")
        self.assertEqual(n, 1)

    def test_31_seven_piece_and_foundation_zero_drift(self):
        b = json.load(open("life_kernel/baselines.json"))["seven_piece"]
        names = ["authoritative_state.json", "life_kernel/constitution.sha256",
                 "life_kernel/data/inbound_inbox.jsonl",
                 "DECISIONS_20261127.json", "gap_archive_20261128.json",
                 "knowledge_base_store.json"]
        for nm in names:
            self.assertEqual(_sha8(nm), b.get(nm) or b.get(os.path.basename(nm)))
        self.assertTrue(open("life_kernel/constitution.sha256").read().startswith("fe56291b"))
        for p, e in [("life_kernel/kernel.py", "b030e858"),  # §4S540 再基线
                     ("life_kernel/baselines.json", "e8c37e29"),
                     ("svagent/value_foundation.py", "9d59cbe5"),
                     ("svagent/value_adjudication.py", "d577d47d"),
                     ("svagent/clause_review_board.py", "3332a34b"),
                     ("svagent/remodel_plan.py", "5b5f1e40")]:
            self.assertEqual(_sha8(p), e, "%s DRIFT" % p)
        # §4S232 判据同步（非放宽）：__init__.py 本轮注册 R3.0 探针注册表入口，
        # 属有意改动的注册载体，从「零漂移」清单中分离，单独锁定其实现后 SHA；
        # 断言仍是严格 SHA 全等，未降低任何判据强度。
        self.assertEqual(_sha8("svagent/__init__.py"), "c56ab526",
                         "§4S232 注册入口锁定 SHA DRIFT")

    def test_32_prereg_pre_lock_and_mandate_boundary(self):
        d = json.load(open("prereg_user_adjudication_channel_20261201.json"))
        self.assertEqual(d["decision"],
                         "USER_ADJUDICATION_CHANNEL_V5_IMPLEMENTED_RULINGS_CONFIRMED_BY_INPUT_CONTINUOUS_ADVANCE_UNBLOCKS_L1_ONLY_GATED_STILL_GATED")
        for k in ("full_semantic_flip_executed", "semantic_a_executed",
                  "ownership_transferred", "any_clause_released_this_round",
                  "autonomous_landing_execution_granted",
                  "triggered_items_auto_execution_granted",
                  "gated_items_unlocked_by_continuous_advance",
                  "pending_L1_constant_self_flipped", "frozen_state_machine_mutated",
                  "real_wallclock_cooldown_executed"):
            self.assertFalse(d[k])
        self.assertTrue(d["remote_sync_pending_user_authorization"])
        pre = d["locked_pre_sha256"]
        self.assertEqual(pre["svagent/deliberation_engine.py"], "35749346")
        self.assertEqual(pre["life_kernel/kernel.py"], "2cd9fdbe")
        self.assertEqual(pre["svagent/remodel_plan.py"], "5b5f1e40")
        self.assertEqual(len(pre), 21)
        mi = d["mandate_interpretation"]
        for k in ("critical_disambiguation_1_forbid_auto_then_user_adjudication",
                  "critical_disambiguation_2_t2_confirmation_as_input_not_constant_flip",
                  "critical_disambiguation_3_continuous_advance_does_not_unlock_gated",
                  "user_rulings_11_05_four_items", "why_user_adjudication_as_first_class_input",
                  "why_not_flip_pending_L1_constant", "continuous_advance_precise_definition",
                  "roadmap_readonly_projection", "interest_conflict_disclosure"):
            self.assertIn(k, mi)
        self.assertGreaterEqual(len(mi["not_executed_this_round"]), 9)
        self.assertEqual(mi["user_rulings_11_05_four_items"]["source"], "USER")
        self.assertGreaterEqual(len(d["invariants"]), 18)

    def test_33_no_side_effect_source(self):
        src = open("svagent/deliberation_engine.py", encoding="utf-8").read()
        for bad in ("requests.", "urllib", "open(", "socket", "os.environ", "subprocess",
                    "time.sleep", "sleep(", "time.time", "datetime.now", "monotonic"):
            self.assertNotIn(bad, src, "源码出现疑似副作用/墙钟调用: %s" % bad)


if __name__ == "__main__":
    unittest.main()
