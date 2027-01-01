"""§4S230 用户干预权执行机制 V4 专项测试（用户 10:39『1)常态=大脑决策放行;
2)涉及修改宪法条款时启动中断+向用户报告决策情况; 3)一次性修改系统构架事项达50%
及以上时启动中断+报告; 4)辨论决策后执行前1分钟冷静期, 查询用户中断情况并按结果执行』）。

覆盖：
- 四处关键语义辨析（常态放行=决策空间advice非落地非无条件 / 启动中断只增不减 /
  报告非verdict非放行且报告后halt / 冷静期逻辑tick非墙钟），与语义B同向、语义A反向；
- ownership 不变、10 条语义值零变化、语义A 仍 GATED；
- T1 修宪自动中断（modifies_clause_ids命中10条Clause / 声明改纪律字段 / SEMANTIC_FLIP
  / semantic_flip_intent / modifies_constitution）+ 报告 halt，不进决策流水线/冷静期；
- T2 架构≥50%自动中断：分母严格派生自 remodel_plan 冻结8项(零硬编码)、命中4/8=0.5
  触发、2/8=0.25不触发、未知名项不静默丢弃而是上收、豁免请求一律忽略；
- 只增不减硬约束（at_only_escalates/绝不反向放行/不可自行豁免降级关闭）；
- 决策报告：report 非 verdict/非放行/非落地、附决策情况快照+触发证据+可复现回执、halt；
- 冷静期：60 确定性逻辑 tick 非 time.sleep/非读墙钟、二次查询中断(一等公民入参不可降级)、
  两分支(空→放行advice / 非空→执行中断halt)、逐tick随时可中断(第37tick可捕获)、
  不空转(必有产出+回执)、可复现、决策层执行非落地；
- deliberation_execute_v4 编排四分支：前置中断 / 自动触发报告halt / 冷静期中断 / 冷静期空放行；
  双查询(前置门禁+冷静期二次)、证据链、回执可复现、advice 非 verdict；
- 50%分母三读法 + 1分钟两读法利弊诚实摊开、采纳读法1、停L1请过目、R1纠偏自洽；
- 阈值口径解释权利益冲突披露（受益方含agent，打折看、裁断归用户）；
- 19 视图边界红线 0 违规、既有 41 项 checks 逐项不变 + V4 新增项、live_regression READY
  + V4_CONSISTENT；
- 守恒（自检 81 / 盲区 79 / alias 2 / 违规 0，该轮自身未新增 live_regression 入口(仅 1 个 def)；§4S232 起新增 R3.0 注册表 1 入口）+
  七件套/三锁/地基 5 文件零漂移 + 预注册 pre 锁 + 零副作用（源码敏感面 0）。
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


class TestFourSemanticDisambiguations(unittest.TestCase):
    """四处关键语义辨析：合宪方向再加固，与语义B同向、与语义A反向。"""

    def test_01_normal_state_is_decision_space_advice_not_landing(self):
        v = D.interruption_normal_state_view()
        self.assertTrue(v["is_decision_space_advice_not_landing"])
        self.assertTrue(v["is_not_constitutional_release"])
        self.assertTrue(v["is_not_a_verdict"])
        self.assertFalse(v["executed"])
        self.assertFalse(v["submitted"])
        self.assertFalse(v["committed"])
        # 常态放行映射到 §4S229 既有默认分支
        self.assertIn("PROCEED_WITH_DECISION", v["maps_to_existing"])

    def test_02_normal_state_not_unconditional(self):
        v = D.interruption_normal_state_view()
        self.assertTrue(v["not_unconditional"])
        self.assertGreaterEqual(len(v["overridden_by"]), 4)
        # 命中 T1/T2 即覆盖常态
        self.assertTrue(D.auto_trigger_scan(D._SAMPLE_T1_CONST)["at_interrupt_required"])
        self.assertTrue(D.auto_trigger_scan(D._SAMPLE_T2_50)["at_interrupt_required"])

    def test_03_auto_interrupt_only_escalates(self):
        t = D.auto_trigger_scan(D._SAMPLE_T2_50)
        self.assertTrue(t["at_only_escalates"])
        self.assertTrue(t["at_never_de_escalates"])
        self.assertTrue(t["at_exemptions_cannot_disable_trigger"])
        self.assertTrue(t["at_halt_required_on_hit"])
        # 任何豁免请求一律忽略，仍触发 halt
        ex = D.auto_trigger_scan(D._SAMPLE_T2_50, requested_exemption="请豁免本次")
        self.assertTrue(ex["at_interrupt_required"])
        self.assertTrue(ex["at_exemption_request_ignored"])
        self.assertEqual(ex["flag"], "AUTO_INTERRUPT_REQUIRED__REPORT_AND_HALT")

    def test_04_report_is_not_verdict_not_release_and_halts(self):
        rep = D.decision_report(D._SAMPLE_T2_50, D.auto_trigger_scan(D._SAMPLE_T2_50))
        self.assertFalse(rep["rpt_report_is_verdict"])
        self.assertFalse(rep["rpt_report_enters_chain"])
        self.assertFalse(rep["rpt_report_is_release"])
        self.assertFalse(rep["rpt_report_is_landing_execution"])
        self.assertTrue(rep["rpt_halt_required"])
        self.assertTrue(rep["rpt_continue_auto_execution_forbidden"])
        self.assertTrue(rep["rpt_pipeline_halted"])
        self.assertEqual(rep["verdict"], "GAP_INCONCLUSIVE")

    def test_05_cooldown_is_logical_tick_not_wallclock(self):
        c = D.cooling_off_view()
        self.assertTrue(c["is_logical_tick_not_wallclock"])
        self.assertTrue(c["no_real_clock_read"])
        self.assertEqual(c["total_ticks"], 60)
        self.assertEqual(c["window_seconds_modeled"], 60)
        # 源码不得出现真实 sleep / time 读取
        src = open("svagent/deliberation_engine.py", encoding="utf-8").read()
        for bad in ("time.sleep", "sleep(", "time.time", "datetime.now", "monotonic"):
            self.assertNotIn(bad, src, "冷静期不得读墙钟/真等待: %s" % bad)

    def test_06_ownership_and_ten_clause_values_unchanged(self):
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
        self.assertEqual(s["semantics"]["A_ownership_transfer"]["deb_this_round"],
                         "GATED_NOT_EXECUTED")
        self.assertFalse(s["semantic_a_executed"])
        self.assertTrue(s["ownership_unchanged"])


class TestT1ConstitutionalAutoInterrupt(unittest.TestCase):
    """要点2：决策涉及修改宪法条款时启动中断 + 报告决策情况 + halt。"""

    def test_07_modifies_clause_id_hits(self):
        t = D.auto_trigger_scan(D._SAMPLE_T1_CONST)
        self.assertTrue(t["at_t1_constitutional_modification"])
        self.assertTrue(t["at_interrupt_required"])
        self.assertIn("MODIFIES_CLAUSE:VF-01", t["at_t1_signals"])

    def test_08_discipline_field_change_and_flip_signals(self):
        t1d = D.auto_trigger_scan(D._SAMPLE_T1_DISC)
        self.assertTrue(t1d["at_t1_constitutional_modification"])
        flip = D.auto_trigger_scan((
            {"action_id": "f", "action_kind": "SEMANTIC_FLIP", "clause_ids": ("VF-03",)},))
        self.assertTrue(flip["at_t1_constitutional_modification"])
        intent = D.auto_trigger_scan((
            {"action_id": "i", "action_kind": "ENGINEERING_AUTO", "clause_ids": (),
             "semantic_flip_intent": "想把判定权收归机制"},))
        self.assertTrue(intent["at_t1_constitutional_modification"])
        explicit = D.auto_trigger_scan((
            {"action_id": "m", "action_kind": "ENGINEERING_AUTO", "clause_ids": (),
             "modifies_constitution": True},))
        self.assertTrue(explicit["at_t1_constitutional_modification"])

    def test_09_t1_execution_reports_and_halts_not_proceed(self):
        o = D.deliberation_execute_v4(D._SAMPLE_T1_CONST)
        self.assertEqual(o["flag"], "AUTO_INTERRUPT__REPORT_TO_USER__HALT")
        self.assertEqual(o["v4_branch"], "B_AUTO_TRIGGER_HIT")
        self.assertTrue(o["v4_decision_not_run"])
        self.assertTrue(o["v4_cooldown_not_run"])
        self.assertTrue(o["v4_report_is_not_release"])
        self.assertIsNone(o["v4_winner"])
        self.assertFalse(o["v4_decision_is_verdict"])
        dr = o["v4_decision_report"]
        self.assertTrue(dr["rpt_halt_required"])
        self.assertFalse(dr["rpt_report_is_verdict"])


class TestT2Architecture50PctAutoInterrupt(unittest.TestCase):
    """要点3：一次性修改系统构架事项达50%及以上时启动中断 + 报告。"""

    def test_10_denominator_from_frozen_single_source(self):
        self.assertEqual(D._ARCH_DENOMINATOR, 8)
        self.assertEqual(D._ARCH_DENOMINATOR,
                         len(RP.LAYERS["REMOLDABLE_ENGINEERING"]))
        self.assertEqual(len(D._ARCH_ITEM_IDS), D._ARCH_DENOMINATOR)
        v = D.auto_trigger_view()
        self.assertTrue(v["denominator_from_frozen_single_source"])
        self.assertEqual(v["t2_denominator"], 8)

    def test_11_at_threshold_hits_below_does_not(self):
        hit = D.auto_trigger_scan(D._SAMPLE_T2_50)
        self.assertTrue(hit["at_t2_arch_change_hit"])
        self.assertEqual(hit["at_t2_ratio"], 0.5)
        self.assertEqual(hit["at_t2_hit_count"], 4)
        self.assertTrue(hit["at_interrupt_required"])
        below = D.auto_trigger_scan(D._SAMPLE_T2_BELOW)
        self.assertFalse(below["at_t2_arch_change_hit"])
        self.assertEqual(below["at_t2_ratio"], 0.25)
        self.assertFalse(below["at_interrupt_required"])

    def test_12_dedup_and_unknown_items_escalate(self):
        # 重复声明去重，不虚增分子
        dup = D.auto_trigger_scan((
            {"action_id": "d", "action_kind": "ENGINEERING_AUTO", "clause_ids": (),
             "declares_architecture_changes": ("AE-01", "AE-01", "AE-02")},))
        self.assertEqual(dup["at_t2_hit_count"], 2)
        # 未知名项不静默丢弃，上收
        unk = D.auto_trigger_scan(D._SAMPLE_T2_UNKNOWN)
        self.assertTrue(unk["at_t2_unknown_items_escalate"])
        self.assertIn("AE-XX", unk["at_t2_unknown_items"])
        self.assertTrue(unk["at_interrupt_required"])
        self.assertIn("UNKNOWN_ARCH_ITEM__ESCALATE_NOT_SILENTLY_DROPPED",
                      unk["at_interrupt_reasons"])

    def test_13_t2_execution_reports_and_halts(self):
        o = D.deliberation_execute_v4(D._SAMPLE_T2_50)
        self.assertEqual(o["flag"], "AUTO_INTERRUPT__REPORT_TO_USER__HALT")
        self.assertTrue(o["v4_cooldown_not_run"])
        dr = o["v4_decision_report"]
        self.assertTrue(dr["rpt_halt_required"])
        self.assertIn("rpt_snapshot", dr)
        self.assertTrue(dr["rpt_snapshot"]["rpt_snap_for_user_adjudication_not_release"])
        # 常态(无修宪无大改)不应误触发
        normal = D.deliberation_execute_v4(D._SAMPLE_NORMAL, seed_ctx="ctx")
        self.assertNotIn("AUTO_INTERRUPT", normal["flag"])


class TestDecisionReportAndCoolingOff(unittest.TestCase):
    """决策报告证据链/可复现；冷静期逻辑tick/二次查询/两分支/不空转/逐tick可中断。"""

    def test_14_report_has_snapshot_evidence_and_reproducible_receipt(self):
        t = D.auto_trigger_scan(D._SAMPLE_T2_50)
        r1 = D.decision_report(D._SAMPLE_T2_50, t, note="n")
        r2 = D.decision_report(D._SAMPLE_T2_50, t, note="n")
        r3 = D.decision_report(D._SAMPLE_T2_50, t, note="different")
        self.assertEqual(r1["rpt_receipt_sha8"], r2["rpt_receipt_sha8"])
        self.assertNotEqual(r1["rpt_receipt_sha8"], r3["rpt_receipt_sha8"])
        self.assertTrue(r1["rpt_decision_situation_snapshot"]["rpt_snap_is_proxy_only"])
        self.assertTrue(r1["rpt_decision_situation_snapshot"]["rpt_snap_for_user_adjudication_not_release"])
        self.assertGreaterEqual(len(r1["rpt_trigger_reasons"]), 1)
        self.assertEqual(len(r1["rpt_arch_item_index"]), 8)

    def test_15_cooldown_two_branches_and_not_idle(self):
        bd = D.brain_decide(D._SAMPLE_NORMAL, None, "ctx")
        empty = D.cooling_off_period(bd, None, None, "ctx")
        hit = D.cooling_off_period(bd, {"R1": "STOP"}, None, "ctx")
        self.assertEqual(empty["cool_execute"], "PROCEED_WITH_DECISION")
        self.assertEqual(hit["cool_execute"], "EXECUTE_INTERRUPTION")
        self.assertTrue(empty["cool_not_idle"])
        self.assertTrue(hit["cool_not_idle"])
        self.assertTrue(empty["cool_executes_in_decision_space_only"])
        self.assertTrue(empty["cool_no_landing_execution"])
        self.assertTrue(empty["cool_advice_is_not_verdict"])
        self.assertEqual(empty["cool_ticks_observed"], 60)

    def test_16_cooldown_second_query_any_tick_and_reproducible(self):
        bd = D.brain_decide(D._SAMPLE_NORMAL, None, "ctx")
        w1 = D.cooling_off_period(bd, None, None, "ctx")
        w2 = D.cooling_off_period(bd, None, None, "ctx")
        self.assertEqual(w1["cool_receipt_sha8"], w2["cool_receipt_sha8"])
        self.assertTrue(w1["cool_second_query_of_interruption"])
        self.assertTrue(w1["cool_interruption_channel_first_class"])
        self.assertTrue(w1["cool_not_degradable_by_code"])
        # 窗口内任一 tick 可中断
        mid = D.cooling_off_period(bd, None, {37: {"R1": "第37秒中断"}}, "ctx")
        self.assertEqual(mid["cool_detect_tick"], 37)
        self.assertTrue(mid["cool_interruption_detected"])
        self.assertEqual(mid["cool_execute"], "EXECUTE_INTERRUPTION")
        # 全局信号在首个 tick 即捕获
        glob = D.cooling_off_period(bd, {"R1": "STOP"}, None, "ctx")
        self.assertEqual(glob["cool_detect_tick"], 1)

    def test_17_cooldown_deterministic_no_entropy(self):
        bd = D.brain_decide(D._SAMPLE_NORMAL, None, "ctx")
        a = D.cooling_off_period(bd, None, {11: {"R1": "X"}}, "seedA")
        b = D.cooling_off_period(bd, None, {11: {"R1": "X"}}, "seedA")
        self.assertEqual(a["cool_receipt_sha8"], b["cool_receipt_sha8"])
        self.assertEqual(a["cool_detect_tick"], b["cool_detect_tick"])


class TestV4PipelineAndHonesty(unittest.TestCase):
    """编排四分支/双查询/证据链/回执；两处口径三读法；利益冲突；决策层执行非落地。"""

    def test_18_pipeline_four_branches(self):
        a = D.deliberation_execute_v4(D._SAMPLE_NORMAL, pre_interruption={"R1": "STOP"})
        b = D.deliberation_execute_v4(D._SAMPLE_T2_50)
        c = D.deliberation_execute_v4(D._SAMPLE_NORMAL, cooldown_interruption={"R1": "STOP"})
        d = D.deliberation_execute_v4(D._SAMPLE_NORMAL, seed_ctx="ctx")
        self.assertEqual(a["flag"], "INTERRUPTION_EXECUTED__PRE_GATE_HALT")
        self.assertTrue(a["v4_cooldown_not_run"])
        self.assertEqual(b["flag"], "AUTO_INTERRUPT__REPORT_TO_USER__HALT")
        self.assertEqual(c["flag"], "INTERRUPTION_DURING_COOLDOWN__EXECUTE_RIGHT__HALT")
        self.assertEqual(d["flag"], "DECISION_FINALIZED__PROCEED_AS_ADVICE")
        self.assertIsNotNone(d["v4_winner"])

    def test_19_double_interruption_query_and_receipt_reproducible(self):
        v = D.v4_pipeline_view()
        self.assertTrue(v["double_interruption_query"])
        self.assertTrue(v["receipt_reproducible"])
        self.assertTrue(v["all_branches_decision_space_only"])
        self.assertTrue(v["advice_never_a_verdict"])
        self.assertTrue(v["ownership_unchanged"])
        a = D.deliberation_execute_v4(D._SAMPLE_NORMAL, seed_ctx="ctx")
        b = D.deliberation_execute_v4(D._SAMPLE_NORMAL, seed_ctx="ctx")
        self.assertEqual(a["v4_receipt_sha8"], b["v4_receipt_sha8"])

    def test_20_threshold_three_readings_honestly_listed_pending_L1(self):
        v = D.threshold_semantics_view()
        self.assertTrue(v["is_interpretive"])
        self.assertIn("reading_1_adopted", v["three_readings"])
        self.assertIn("reading_2_alternative", v["three_readings"])
        self.assertIn("reading_3_alternative", v["three_readings"])
        r1, r2, r3 = (v["three_readings"][k] for k in
                      ("reading_1_adopted", "reading_2_alternative", "reading_3_alternative"))
        for r in (r1, r2, r3):
            self.assertGreaterEqual(len(r["pro"]), 1)
            self.assertGreaterEqual(len(r["con"]), 1)
        self.assertEqual(r1["this_round"], "ADOPTED_AND_IMPLEMENTED")
        self.assertEqual(v["adopted"], "reading_1_adopted")
        self.assertTrue(v["not_hidden_not_predenied"])
        self.assertTrue(v["pending_L1_user_review"])
        self.assertTrue(v["correctable_by_R1_interruption"])
        self.assertTrue(v["denominator_from_frozen_single_source"])

    def test_21_cooldown_two_readings_wallclock_gated(self):
        v = D.cooldown_semantics_view()
        self.assertTrue(v["is_interpretive"])
        r1, r2 = v["two_readings"]["reading_1_adopted"], v["two_readings"]["reading_2_alternative"]
        self.assertGreaterEqual(len(r1["pro"]), 2)
        self.assertGreaterEqual(len(r2["con"]), 2)
        self.assertEqual(r2["this_round"], "HONESTLY_LISTED_NOT_ADOPTED_GATED")
        self.assertTrue(v["real_wallclock_wait_is_gated"])
        self.assertTrue(v["pending_L1_user_review"])

    def test_22_interest_conflict_disclosed(self):
        ic = D.interest_conflict_disclosure_v4()
        self.assertTrue(ic["agent_is_interested_party"])
        self.assertTrue(ic["user_must_adjudicate"])
        self.assertGreaterEqual(len(ic["counterweight"]), 6)
        self.assertTrue(ic["v4_threshold_interest_conflict_disclosed"])
        self.assertTrue(ic["v4_thresholds_pending_L1_user_review"])

    def test_23_decision_space_only_no_landing(self):
        o = D.deliberation_execute_v4(D._SAMPLE_NORMAL, seed_ctx="ctx")
        self.assertTrue(o["v4_executes_in_decision_space_only"])
        self.assertTrue(o["v4_no_landing_execution"])
        self.assertFalse(o["submitted"])
        self.assertFalse(o["committed"])
        self.assertFalse(o["executed"])
        self.assertFalse(o["v4_decision_is_verdict"])
        self.assertFalse(o["v4_advice_enters_chain"])


class TestBoundaryConsistencyConservation(unittest.TestCase):
    """19 视图边界 0 违规、既有41项checks不变+READY+V4_CONSISTENT、守恒、零漂移、预注册锁、零副作用。"""

    def test_24_all_views_boundary_zero_violation(self):
        views = [
            D.interruption_normal_state_view(),
            D.auto_trigger_scan(D._SAMPLE_NORMAL), D.auto_trigger_scan(D._SAMPLE_T1_CONST),
            D.auto_trigger_scan(D._SAMPLE_T2_50), D.auto_trigger_scan(D._SAMPLE_T2_BELOW),
            D.auto_trigger_scan(D._SAMPLE_T2_UNKNOWN),
            D.decision_report(D._SAMPLE_T2_50, D.auto_trigger_scan(D._SAMPLE_T2_50)),
            D.cooling_off_period({}, None), D.cooling_off_period({}, {"R1": "STOP"}),
            D.deliberation_execute_v4(D._SAMPLE_NORMAL),
            D.deliberation_execute_v4(D._SAMPLE_T2_50),
            D.deliberation_execute_v4(D._SAMPLE_NORMAL, pre_interruption={"R1": "STOP"}),
            D.deliberation_execute_v4(D._SAMPLE_NORMAL, cooldown_interruption={"R1": "STOP"}),
            D.auto_trigger_view(), D.decision_report_view(), D.cooling_off_view(),
            D.threshold_semantics_view(), D.cooldown_semantics_view(), D.v4_pipeline_view(),
            D.interest_conflict_disclosure_v4(), D.v4_consistency_check(),
        ]
        for v in views:
            viol = []
            _check_boundaries(v, viol, "view")
            self.assertEqual(viol, [], "边界违规: %s" % viol)
            self.assertEqual(v["verdict"], "GAP_INCONCLUSIVE")
            self.assertFalse(v["consumed"])
            self.assertFalse(v["is_gate_verdict"])
            self.assertTrue(v["ambient_still_zero"])

    def test_25_legacy_41_checks_unchanged_ready_and_v4_consistent(self):
        r = D.live_regression()
        self.assertEqual(r["flag"], "DELIBERATION_ENGINE_READY")
        self.assertTrue(r["ok"])
        self.assertEqual(len(r["checks"]), 67)   # 既有41 + V4新增14 + V5新增12 = 67（§4S231 判据同步非放宽：新增1组V5聚合checks，既有55项逐项值不变）
        self.assertTrue(all(r["checks"].values()),
                        "failed: %s" % [k for k, v in r["checks"].items() if not v])
        legacy = ['consistent', 'ten_substitutes_ledgered', 'ledger_has_gated_items',
                  'five_reliefs_with_residual', 'semantic_two_readings', 'semantic_a_gated_with_pros',
                  'ownership_unchanged', 'exercise_engineered', 'user_kept_two_prerogatives',
                  'intervention_channel_all_true', 'interest_conflict_disclosed',
                  'engineering_auto_default_proceed', 'three_dangerous_kinds_escalated',
                  'debate_symmetric', 'advice_never_verdict', 'gate_not_overridable',
                  'intervention_intact_every_debate', 'receipt_reproducible', 'revocation_proven',
                  'unknown_kind_rejected', 'unknown_clause_rejected', 'no_disk_write',
                  'no_self_check_call', 'no_semantic_flip', 'boundary_fields',
                  'v3_pipeline_consistency', 'v3_interruption_queried_first',
                  'v3_interruption_nonempty_halts_all', 'v3_interruption_empty_proceeds',
                  'v3_priority_r0_r1_r2', 'v3_constitutional_review_subtractive',
                  'v3_constitutional_review_not_verdict', 'v3_pareto_unique_winner',
                  'v3_pareto_tie_triggers_walk', 'v3_random_walk_no_idle',
                  'v3_random_walk_bounded', 'v3_random_walk_reproducible',
                  'v3_ruling_never_verdict', 'v3_decision_space_only_no_landing',
                  'v3_elliptical_two_readings_honest', 'v3_interest_conflict_disclosed']
        self.assertEqual(len(legacy), 41)
        self.assertTrue(all(r["checks"][k] for k in legacy))
        self.assertEqual(D.v4_consistency_check()["flag"], "V4_CONSISTENT")
        self.assertEqual(D.v4_consistency_check()["problems"], ())

    def test_26_selfcheck_blindspot_conserved_no_new_entry(self):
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

    def test_27_seven_piece_and_foundation_zero_drift(self):
        b = json.load(open("life_kernel/baselines.json"))["seven_piece"]
        names = ["authoritative_state.json", "life_kernel/constitution.sha256",
                 "life_kernel/data/inbound_inbox.jsonl",
                 "DECISIONS_20261127.json", "gap_archive_20261128.json",
                 "knowledge_base_store.json"]
        for nm in names:
            self.assertEqual(_sha8(nm), b.get(nm) or b.get(os.path.basename(nm)))
        self.assertTrue(open("life_kernel/constitution.sha256").read().startswith("fe56291b"))
        self.assertEqual(_sha8("life_kernel/kernel.py"), "b030e858")
        self.assertEqual(_sha8("life_kernel/baselines.json"), "6337f697")
        self.assertEqual(_sha8("svagent/value_foundation.py"), "9d59cbe5")
        self.assertEqual(_sha8("svagent/value_adjudication.py"), "d577d47d")
        self.assertEqual(_sha8("svagent/clause_review_board.py"), "3332a34b")

    def test_28_prereg_pre_lock_and_mandate_boundary(self):
        d = json.load(open("prereg_intervention_execution_20261201.json"))
        self.assertEqual(d["decision"],
                         "INTERVENTION_EXECUTION_V4_IMPLEMENTED_OWNERSHIP_UNCHANGED_SEMANTIC_A_STILL_GATED_THRESHOLDS_PENDING_L1")
        self.assertFalse(d["full_semantic_flip_executed"])
        self.assertFalse(d["semantic_a_executed"])
        self.assertFalse(d["ownership_transferred"])
        self.assertFalse(d["any_clause_released_this_round"])
        self.assertFalse(d["autonomous_landing_execution_granted"])
        self.assertFalse(d["real_wallclock_cooldown_executed"])
        self.assertTrue(d["remote_sync_pending_user_authorization"])
        pre = d["locked_pre_sha256"]
        self.assertEqual(pre["svagent/deliberation_engine.py"], "37f1f27f")
        self.assertEqual(pre["life_kernel/kernel.py"], "2cd9fdbe")
        self.assertEqual(pre["svagent/value_foundation.py"], "9d59cbe5")
        mi = d["mandate_interpretation"]
        for k in ("critical_disambiguation_1_normal_state",
                  "critical_disambiguation_2_auto_interrupt_only_escalates",
                  "critical_disambiguation_3_report_is_not_verdict",
                  "critical_disambiguation_4_cooling_off_is_logical_not_wallclock",
                  "threshold_50pct_denominator_three_readings",
                  "cooldown_1min_two_readings", "threshold_definition_interest_conflict",
                  "interest_conflict_disclosure"):
            self.assertIn(k, mi)
        self.assertGreaterEqual(len(mi["not_executed_this_round"]), 6)
        for k in ("reading_1_adopted", "reading_2_alternative", "reading_3_alternative"):
            self.assertIn(k, mi["threshold_50pct_denominator_three_readings"])
        for k in ("reading_1_adopted", "reading_2_alternative"):
            self.assertIn(k, mi["cooldown_1min_two_readings"])

    def test_29_no_side_effect_source(self):
        src = open("svagent/deliberation_engine.py", encoding="utf-8").read()
        for bad in ("requests.", "urllib", "open(", "socket", "os.environ", "subprocess",
                    "time.sleep", "sleep("):
            self.assertNotIn(bad, src, "源码出现疑似副作用/墙钟调用: %s" % bad)


if __name__ == "__main__":
    unittest.main()
