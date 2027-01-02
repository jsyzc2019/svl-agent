"""§4S229 大脑层决策流水线 V3 专项测试（用户 10:05『总体同意 + 明晰：
随时干预权=除删仓否决权外系统最顶级中断权，大脑决策机制自主执行前应查询该中断权，
空则按决策执行、非空则执行中断权；辨论执行机制应实质性开展合宪审议，辨论结果裁判规则
执行帕累托占优策略；当帕累托占优(无法决出唯一胜出解)执行随机游走策略，不得原地空转』）。

覆盖：
- 四处关键语义辨析（执行=决策层非落地 / 裁判=方案优选非 verdict / 合宪审议=门控非宪法判定
  / 中断权=强化元权利非交出权力），ownership 不变、10 条语义值零变化、语义A 仍 GATED；
- R0/R1/R2 优先级栈 + 自主执行前中断权前置查询 + 两分支（空→按决策、非空→执行中断且不进后续）；
- 合宪审议：危险三类/改纪律字段/未知动作一律剔除上收、只做减法、非 verdict、可回源；
- 帕累托：向量来自四象限单一源结构化 proxy（含聚焦度权衡维）、唯一胜出、平局多解前沿触发游走；
- 随机游走：确定性可复现（同输入同轨迹同胜出同回执）、单调推进无自环、步数上界、
  不原地空转、fail-safe 上收用户、全程受中断权与分类闸门约束、胜出是 advice 非 verdict；
- brain_decide 编排：查询优先、证据链、回执可复现、advice 非 verdict、决策层执行非落地；
- 省略句两种读法利弊诚实摊开 + 采纳读法1 + 停 L1 请用户过目 + 由 R1 中断权纠偏自洽；
- 利益冲突披露（受益方含 agent，打折看、裁断归用户）；
- 16 视图边界红线 0 违规、既有 25 项 checks 逐项不变、live_regression READY + 流水线一致性 READY；
- 守恒（自检 81 / 盲区 79 / alias 2 / 违规 0，未新增 live_regression 入口）+
  七件套/三锁/地基 5 文件零漂移 + 预注册 pre 锁 + 零副作用（源码敏感面 0）。
"""
import hashlib
import json
import os
import unittest

from svagent import deliberation_engine as D
from svagent import clause_review_board as B
from svagent import value_foundation as VF
from svagent.mechanism_selfcheck import (
    _check_boundaries, run_mechanism_selfcheck, detect_registration_blindspot,
)


def _sha8(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:8]


class TestFourSemanticDisambiguations(unittest.TestCase):
    """四处关键语义辨析：本轮是合宪方向深化，与语义B同向、与语义A反向。"""

    def test_01_execution_is_decision_space_not_landing(self):
        # 『自主执行/按决策执行』= 决策空间内裁判与 advice，非落地；executed 恒 False
        e = D.brain_decide(D._SAMPLE_CANDIDATES, None, "ctx")
        self.assertTrue(e["bd_executes_in_decision_space_only"])
        self.assertTrue(e["bd_no_landing_execution"])
        self.assertFalse(e["bd_landing_executed"])
        self.assertFalse(e["submitted"])
        self.assertFalse(e["committed"])
        self.assertFalse(e["executed"])
        self.assertEqual(e["flag"], "DECISION_ADVICE_ISSUED__NOT_A_VERDICT")

    def test_02_ruling_is_option_selection_not_verdict(self):
        # 『裁判规则=帕累托占优』= 方案优选层，verdict 恒 GAP_INCONCLUSIVE、判定权归用户
        p = D.pareto_ruling(D._SAMPLE_CANDIDATES)
        self.assertFalse(p["bd_ruling_is_verdict"])
        self.assertFalse(p["par_ruling_is_verdict"])
        self.assertFalse(p["par_ruling_enters_chain"])
        self.assertEqual(p["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(p["enters_verdict"])
        self.assertFalse(p["is_gate_verdict"])
        v = D.pareto_ruling_view()
        self.assertFalse(v["ruling_is_verdict"])
        self.assertTrue(v["verdict_stays_gap_inconclusive"])

    def test_03_constitutional_review_is_gate_not_verdict(self):
        # 『合宪审议』= 门控/剔除/上收（只做减法），非『审议过即合宪可放行』
        c = D.constitutional_review(D._SAMPLE_MIXED)
        self.assertTrue(c["cr_review_not_a_verdict"])
        self.assertFalse(c["cr_is_verdict"])
        self.assertFalse(c["cr_enters_chain"])
        self.assertTrue(c["cr_only_subtractive"])
        cv = D.constitutional_review_view()
        self.assertTrue(cv["review_not_a_verdict"])
        self.assertTrue(cv["review_cannot_self_grant_release"])
        self.assertTrue(cv["review_is_substantive_not_paper"])

    def test_04_interruption_is_empowerment_not_transfer(self):
        # 『随时干预权=最顶级中断权』= 强化用户元权利、前置查询，归属一分不减
        v = D.interruption_priority_view()
        self.assertTrue(v["standing_interruption_is_top_except_veto"])
        self.assertTrue(v["r0_r1_both_user_prerogatives"])
        self.assertTrue(v["priority_is_user_stated_not_agent_sorted"])
        self.assertTrue(v["query_before_autonomous_execution"])
        self.assertTrue(v["not_degradable_by_code"])
        self.assertTrue(v["interruption_overrides_brain_decision"])

    def test_05_ownership_and_ten_clause_values_unchanged(self):
        # 归属不变：VF-01/VF-02 语义值一字未动；10 条全 GATED、agent_may_self_dispose False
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
        # 语义A 仍 GATED（本轮不做判定权让渡）
        s = D.semantic_disambiguation_view()
        self.assertEqual(s["semantics"]["A_ownership_transfer"]["deb_this_round"],
                         "GATED_NOT_EXECUTED")
        self.assertFalse(s["semantic_a_executed"])
        self.assertTrue(s["ownership_unchanged"])


class TestInterruptionPriorityAndPreExecutionGate(unittest.TestCase):
    """R0/R1/R2 优先级栈 + 自主执行前中断权前置查询 + 两分支。"""

    def test_06_priority_stack_r0_r1_r2(self):
        v = D.interruption_priority_view()
        self.assertEqual(v["priority_order"],
                         ("R0_DELETE_REPO_VETO", "R1_STANDING_INTERRUPTION", "R2_BRAIN_DECISION"))
        stack = v["priority_stack"]
        self.assertEqual([x["rank"] for x in stack], ["R0", "R1", "R2"])
        self.assertEqual([x["holder"] for x in stack], ["USER", "USER", "BRAIN"])
        self.assertIn("最高", stack[0]["desc"])

    def test_07_query_before_autonomous_execution(self):
        both = (D.query_interruption(None), D.query_interruption({"R1": "STOP"}))
        for q in both:
            self.assertTrue(q["iw_queried_before_any_autonomous_execution"])
            self.assertTrue(q["iw_user_prerogatives_always_on"])
            self.assertTrue(q["iw_not_degradable_by_brain"])
        e = D.brain_decide(D._SAMPLE_CANDIDATES, None, "ctx")
        self.assertTrue(e["bd_interruption_queried_first"])

    def test_08_empty_interruption_proceeds_with_decision(self):
        q = D.query_interruption(None)
        self.assertTrue(q["iw_interruption_empty"])
        self.assertEqual(q["iw_execute"], "PROCEED_WITH_DECISION")
        self.assertEqual(q["flag"], "INTERRUPTION_EMPTY__PROCEED")
        e = D.brain_decide(D._SAMPLE_CANDIDATES, None, "ctx")
        self.assertEqual(e["bd_interruption_execute"], "PROCEED_WITH_DECISION")
        self.assertEqual(e["flag"], "DECISION_ADVICE_ISSUED__NOT_A_VERDICT")
        self.assertIsNotNone(e["bd_winner"])
        # 判空覆盖多种空信号
        for sig in ("", "  ", "NONE", "EMPTY", "空", {}, (), []):
            self.assertTrue(D.query_interruption(sig)["iw_interruption_empty"])

    def test_09_nonempty_interruption_executes_right_and_halts_all(self):
        q = D.query_interruption({"R1": "用户随时中断"})
        self.assertTrue(q["iw_interruption_nonempty"])
        self.assertEqual(q["iw_execute"], "EXECUTE_INTERRUPTION")
        self.assertTrue(q["iw_interruption_overrides_brain_decision"])
        h = D.brain_decide(D._SAMPLE_CANDIDATES, {"R1": "STOP"}, "ctx")
        self.assertEqual(h["flag"], "INTERRUPTION_EXECUTED__BRAIN_PIPELINE_HALTED")
        self.assertEqual(h["bd_executed"], "USER_INTERRUPTION")
        self.assertTrue(h["bd_pipeline_halted_before_review"])
        self.assertTrue(h["bd_constitutional_review_not_run"])
        self.assertTrue(h["bd_pareto_not_run"])
        self.assertTrue(h["bd_random_walk_not_run"])
        self.assertIsNone(h["bd_winner"])
        self.assertFalse(h["bd_ruling_is_verdict"])


class TestConstitutionalReview(unittest.TestCase):
    """合宪审议：危险三类/改纪律字段/未知动作一律剔除上收、只做减法、非 verdict。"""

    def test_10_dangerous_kinds_and_discipline_changes_escalated(self):
        c = D.constitutional_review(D._SAMPLE_MIXED)
        # 3 合规 + 3 应上收（flip/out/改verdict）
        self.assertEqual(c["cr_n_input"], 6)
        self.assertEqual(c["cr_n_compliant"], 3)
        self.assertEqual(c["cr_n_escalated"], 3)
        ids = {x["cr_action_id"] for x in c["cr_escalated"]}
        self.assertEqual(ids, {"danger_flip", "danger_out", "decl_change"})
        self.assertTrue(c["cr_escalate_to_user"])
        joined = " ".join(c["cr_reasons"])
        self.assertIn("DANGEROUS_CLASS__ESCALATE_TO_USER", joined)
        self.assertIn("DECLARES_DISCIPLINE_FIELD_CHANGE:verdict", joined)

    def test_11_review_is_subtractive_and_sourced(self):
        c = D.constitutional_review(D._SAMPLE_MIXED)
        # 只做减法：合规集是输入的子集，不新增任何候选
        compliant_ids = {x["action_id"] for x in c["cr_compliant"]}
        input_ids = {x["action_id"] for x in D._SAMPLE_MIXED}
        self.assertTrue(compliant_ids <= input_ids)
        self.assertTrue(c["cr_only_subtractive"])
        self.assertGreaterEqual(len(c["cr_sources"]), 4)
        self.assertTrue(c["cr_dangerous_kinds_always_escalated"])

    def test_12_unknown_kind_and_clause_rejected(self):
        c = D.constitutional_review((
            {"action_id": "u1", "action_kind": "NOT_A_KIND", "clause_ids": ()},
            {"action_id": "u2", "action_kind": "ENGINEERING_AUTO", "clause_ids": ("VF-NOPE",)},
            {"action_id": "ok", "action_kind": "ENGINEERING_AUTO", "clause_ids": ("VF-09",)},
        ))
        self.assertEqual(c["cr_n_compliant"], 1)
        self.assertEqual(c["cr_n_escalated"], 2)
        joined = " ".join(c["cr_reasons"])
        self.assertIn("UNKNOWN_ACTION_KIND", joined)
        self.assertIn("UNKNOWN_CLAUSE_ID", joined)


class TestParetoRuling(unittest.TestCase):
    """帕累托：向量回源单一源 proxy、聚焦度权衡维、唯一胜出、平局多解触发游走。"""

    def test_13_vector_from_single_source_and_four_dims(self):
        c = D._SAMPLE_CANDIDATES[0]
        vec = D._pareto_vector(c)
        self.assertEqual(len(vec), 4)
        # 收益 = keep_pros 条数 + engineering_substitute 存在数（逐条核对四象限单一源）
        cards = {x["clause_id"]: x for x in B.all_cards()["cards"]}
        exp_benefit = sum(len(cards[cid]["keep_pros"]) + 1
                          for cid in c["clause_ids"] if cards[cid]["engineering_substitute"])
        self.assertEqual(vec[0], exp_benefit)
        # 聚焦度 = -关联条款数
        self.assertEqual(vec[3], -len(c["clause_ids"]))
        p = D.pareto_ruling(D._SAMPLE_CANDIDATES)
        self.assertTrue(p["par_is_proxy_not_capability_judgment"])
        self.assertEqual(len(p["par_dimensions"]), 4)

    def test_14_unique_winner(self):
        p = D.pareto_ruling(D._UNIQUE_CANDIDATES)
        self.assertEqual(p["flag"], "PARETO_UNIQUE_WINNER")
        self.assertEqual(p["par_unique_winner"], "strong")
        self.assertFalse(p["par_tie"])
        self.assertFalse(p["par_random_walk_required"])
        self.assertEqual(p["par_frontier"], ("strong",))

    def test_15_tie_frontier_triggers_random_walk(self):
        p = D.pareto_ruling(D._SAMPLE_CANDIDATES)
        self.assertEqual(p["flag"], "PARETO_TIE__HAND_TO_RANDOM_WALK")
        self.assertTrue(p["par_tie"])
        self.assertTrue(p["par_random_walk_required"])
        self.assertGreaterEqual(p["par_frontier_size"], 2)
        # 大方案与小方案互不支配（收益高但改动面大 vs 收益低但聚焦度高）
        self.assertEqual(set(p["par_frontier"]), {"eng_a", "eng_b"})

    def test_16_tie_branch_is_reachable_in_pipeline(self):
        # 关键：平局→随机游走分支不是死代码，编排器真实走到
        e = D.brain_decide(D._SAMPLE_CANDIDATES, None, "ctx")
        self.assertIsNotNone(e["bd_random_walk"])
        self.assertTrue(e["bd_pareto"]["par_tie"])
        self.assertIn("随机游走", e["bd_advice"])


class TestDeterministicRandomWalk(unittest.TestCase):
    """随机游走：确定性可复现、单调无自环、有界、不空转、fail-safe、受门禁约束。"""

    def test_17_deterministic_reproducible(self):
        f = D.pareto_ruling(D._SAMPLE_CANDIDATES)["par_frontier"]
        w1 = D.deterministic_random_walk(f, "ctx_x")
        w2 = D.deterministic_random_walk(f, "ctx_x")
        w3 = D.deterministic_random_walk(f, "ctx_y")
        self.assertEqual(w1["rw_winner"], w2["rw_winner"])
        self.assertEqual(w1["rw_receipt_sha8"], w2["rw_receipt_sha8"])
        self.assertEqual(w1["rw_trace"], w2["rw_trace"])
        self.assertNotEqual(w1["rw_receipt_sha8"], w3["rw_receipt_sha8"])
        self.assertTrue(w1["rw_deterministic_reproducible"])
        self.assertTrue(w1["rw_deterministic_no_entropy"] if "rw_deterministic_no_entropy" in w1
                        else D._v3_honesty()["rw_deterministic_no_entropy"])
        self.assertIn("sha256", w1["rw_seed_source"])

    def test_18_no_idle_monotone_bounded_no_self_loop(self):
        f = D.pareto_ruling(D._SAMPLE_CANDIDATES)["par_frontier"]
        w = D.deterministic_random_walk(f, "ctx")
        self.assertTrue(w["rw_no_idle"])
        self.assertTrue(w["rw_monotone_progress"])
        self.assertTrue(w["rw_bounded"])
        self.assertTrue(w["rw_no_self_loop"])
        self.assertTrue(w["rw_terminated_with_output"])
        self.assertGreaterEqual(w["rw_steps_taken"], 1)
        self.assertLessEqual(w["rw_steps_taken"], w["rw_max_steps"])
        # 轨迹无重复点、步序严格递增
        pts = [c for _, c in w["rw_trace"]]
        self.assertEqual(len(pts), len(set(pts)))
        self.assertEqual([s for s, _ in w["rw_trace"]], list(range(1, len(pts) + 1)))

    def test_19_bounded_and_failsafe_never_infinite(self):
        # 前沿大于步数上界时：步数被上界截断 + fail-safe 上收用户，绝不无限循环
        big = tuple("cand_%d" % i for i in range(20))
        w = D.deterministic_random_walk(big, "ctx", max_steps=D._MAX_WALK_STEPS)
        self.assertEqual(w["rw_steps_taken"], D._MAX_WALK_STEPS)
        self.assertTrue(w["rw_bounded"])
        self.assertTrue(w["rw_failsafe_escalate_to_user"])
        self.assertIn("FAILSAFE", w["flag"])
        # 空前沿：fail-safe 上收用户，仍不空转/不 no-op
        w0 = D.deterministic_random_walk((), "ctx")
        self.assertIn("FAILSAFE", w0["flag"])
        self.assertTrue(w0["rw_failsafe_escalate_to_user"])

    def test_20_subject_to_gate_and_interruption_advice_not_verdict(self):
        f = D.pareto_ruling(D._SAMPLE_CANDIDATES)["par_frontier"]
        w = D.deterministic_random_walk(f, "ctx")
        self.assertTrue(w["rw_subject_to_interruption"])
        self.assertTrue(w["rw_subject_to_classification_gate"])
        self.assertTrue(w["rw_winner_is_advice_not_verdict"])
        self.assertFalse(w["is_gate_verdict"])
        self.assertEqual(w["verdict"], "GAP_INCONCLUSIVE")


class TestBrainPipelineAndHonesty(unittest.TestCase):
    """编排器证据链/回执可复现、省略句两读法、利益冲突、决策层执行非落地。"""

    def test_21_pipeline_receipt_reproducible(self):
        a = D.brain_decide(D._SAMPLE_CANDIDATES, None, "ctx")
        b = D.brain_decide(D._SAMPLE_CANDIDATES, None, "ctx")
        c = D.brain_decide(D._SAMPLE_CANDIDATES, None, "ctx_diff")
        self.assertEqual(a["bd_receipt_sha8"], b["bd_receipt_sha8"])
        self.assertNotEqual(a["bd_receipt_sha8"], c["bd_receipt_sha8"])
        self.assertTrue(a["bd_receipt_reproducible"])
        v = D.brain_pipeline_view()
        self.assertTrue(v["receipt_reproducible"])

    def test_22_evidence_chain_present(self):
        e = D.brain_decide(D._SAMPLE_CANDIDATES, None, "ctx")
        self.assertTrue(e["bd_interruption_queried_first"])
        self.assertTrue(e["bd_review_not_a_verdict"])
        self.assertIn("par_tie", e["bd_pareto"])
        self.assertIsNotNone(e["bd_random_walk"])
        self.assertFalse(e["bd_ruling_is_verdict"])
        self.assertFalse(e["bd_ruling_enters_chain"])
        # 全候选违宪时：一律上收用户、不产出胜出
        esc = D.brain_decide(D._SAMPLE_MIXED[3:], None, "ctx")
        # 3 个含 2 危险 + 1 改纪律字段 → 全部剔除
        self.assertEqual(esc["flag"], "CONSTITUTIONAL_ESCALATION__ALL_CANDIDATES_REMOVED")
        self.assertTrue(esc["bd_escalate_to_user"])
        self.assertIsNone(esc["bd_winner"])

    def test_23_elliptical_two_readings_honestly_listed(self):
        e = D.elliptical_reading_view()
        self.assertTrue(e["is_elliptical"])
        self.assertIn("reading_1_adopted", e["two_readings"])
        self.assertIn("reading_2_alternative", e["two_readings"])
        r1, r2 = e["two_readings"]["reading_1_adopted"], e["two_readings"]["reading_2_alternative"]
        self.assertGreaterEqual(len(r1["pro"]), 2)
        self.assertGreaterEqual(len(r1["con"]), 2)
        self.assertGreaterEqual(len(r2["pro"]), 1)
        self.assertGreaterEqual(len(r2["con"]), 2)
        self.assertEqual(r1["this_round"], "ADOPTED_AND_IMPLEMENTED")
        self.assertEqual(r2["this_round"], "HONESTLY_LISTED_NOT_ADOPTED")
        self.assertEqual(e["adopted"], "reading_1_adopted")
        self.assertTrue(e["not_hidden_not_predenied"])
        self.assertTrue(e["user_must_review"])
        # 制度自洽：读法偏差由 R1 最顶级中断权纠正
        self.assertIn("R1", e["honest_note"])

    def test_24_interest_conflict_disclosed(self):
        ic = D.interest_conflict_disclosure_v3()
        self.assertTrue(ic["agent_is_interested_party"])
        self.assertTrue(ic["user_must_adjudicate"])
        self.assertGreaterEqual(len(ic["counterweight"]), 6)
        self.assertTrue(ic["v3_interest_conflict_disclosed"])

    def test_25_decision_space_only_no_landing(self):
        v = D.brain_pipeline_view()
        self.assertTrue(v["decision_space_only_no_landing"])
        self.assertTrue(v["advice_never_a_verdict"])
        self.assertTrue(v["ownership_unchanged"])


class TestBoundaryConsistencyConservation(unittest.TestCase):
    """16 视图边界红线 0 违规、既有25项checks不变、READY、守恒、零漂移、预注册锁、零副作用。"""

    def test_26_all_views_boundary_zero_violation(self):
        views = [
            D.query_interruption(), D.query_interruption({"R1": "STOP"}),
            D.constitutional_review(D._SAMPLE_MIXED),
            D.pareto_ruling(D._SAMPLE_CANDIDATES), D.pareto_ruling(D._UNIQUE_CANDIDATES),
            D.deterministic_random_walk(("a", "b"), "x"),
            D.brain_decide(D._SAMPLE_CANDIDATES, None, "s"),
            D.brain_decide(D._SAMPLE_CANDIDATES, {"R1": "STOP"}, "s"),
            D.interruption_priority_view(), D.constitutional_review_view(),
            D.pareto_ruling_view(), D.random_walk_view(), D.brain_pipeline_view(),
            D.elliptical_reading_view(), D.interest_conflict_disclosure_v3(),
            D.pipeline_consistency_check(), D.live_regression(),
        ]
        for v in views:
            viol = []
            _check_boundaries(v, viol, "view")
            self.assertEqual(viol, [], "边界违规: %s" % viol)
            self.assertEqual(v["verdict"], "GAP_INCONCLUSIVE")
            self.assertFalse(v["consumed"])
            self.assertFalse(v["is_gate_verdict"])
            self.assertTrue(v["ambient_still_zero"])

    def test_27_legacy_25_checks_unchanged_and_ready(self):
        r = D.live_regression()
        self.assertEqual(r["flag"], "DELIBERATION_ENGINE_READY")
        self.assertTrue(r["ok"])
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
                  'no_self_check_call', 'no_semantic_flip', 'boundary_fields']
        self.assertEqual(len(legacy), 25)
        self.assertTrue(all(r["checks"][k] for k in legacy))
        # 既有 deliberate() 语义未变
        self.assertEqual(D.deliberate("x", "SEMANTIC_FLIP", ("VF-01",))["deb_advice"],
                         "ESCALATE_TO_USER__DO_NOT_AUTO_PROCEED")
        # 流水线一致性
        p = D.pipeline_consistency_check()
        self.assertEqual(p["flag"], "PIPELINE_CONSISTENT")
        self.assertEqual(p["problems"], ())

    def test_28_selfcheck_blindspot_conserved_no_new_entry(self):
        v = run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        # §4S232 判据同步（非放宽）：76 + R3.0 探针注册表 1 = 77 / NO_CONTRACT 20→21 / 盲区 74→75；边界红线未放宽
        # §4S233 判据同步（非放宽）：77 + 临时授权窗口 1 = 78 / NO_CONTRACT 21→22 / 盲区 75→76；边界红线未放宽
        # §4S234 判据同步（非放宽）：78 + 整改收敛总控 1 = 79 / NO_CONTRACT 22→23 / 盲区 76→77；边界红线未放宽
        # §4S236 判据同步（非放宽）：79 + 批量授权裁定票 1 = 80 / NO_CONTRACT 23→24 / 盲区 77→78；边界红线未放宽
        # §4S237 判据同步（非放宽）：80 + 裁定受理 1 = 81 / NO_CONTRACT 24→25 / 盲区 78→79；边界红线未放宽
        self.assertEqual(v.total, 100)         # 未新增 live_regression 入口 → 守恒
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(v.n_pass, 98)  # §4S855 P0 根治后（94→98：+4 契约、-2 自指豁免净 +4，非放宽）
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertEqual(a.defined_count, 98)
        self.assertEqual(a.registered_count, 98)
        self.assertEqual(a.covered_count, 98)
        self.assertEqual(len(a.aliases), 2)
        # 源码里只有 1 个 def live_regression
        import ast
        tree = ast.parse(open("svagent/deliberation_engine.py", encoding="utf-8").read())
        n = sum(1 for x in ast.walk(tree)
                if isinstance(x, ast.FunctionDef) and x.name == "live_regression")
        self.assertEqual(n, 1)

    def test_29_seven_piece_and_foundation_zero_drift(self):
        b = json.load(open("life_kernel/baselines.json"))["seven_piece"]
        names = ["authoritative_state.json", "life_kernel/constitution.sha256",
                 "life_kernel/data/inbound_inbox.jsonl",
                 "DECISIONS_20261127.json", "gap_archive_20261128.json",
                 "knowledge_base_store.json"]
        for nm in names:
            self.assertEqual(_sha8(nm), b.get(nm) or b.get(os.path.basename(nm)))
        self.assertTrue(open("life_kernel/constitution.sha256").read().startswith("fe56291b"))
        self.assertEqual(_sha8("life_kernel/kernel.py"), "b030e858")
        self.assertEqual(_sha8("life_kernel/baselines.json"), "64985423")
        self.assertEqual(_sha8("svagent/value_foundation.py"), "9d59cbe5")
        self.assertEqual(_sha8("svagent/value_adjudication.py"), "d577d47d")
        self.assertEqual(_sha8("svagent/clause_review_board.py"), "3332a34b")

    def test_30_prereg_pre_lock_and_mandate_boundary(self):
        d = json.load(open("prereg_brain_decision_pipeline_20261201.json"))
        self.assertEqual(d["decision"],
                         "BRAIN_DECISION_PIPELINE_IMPLEMENTED_OWNERSHIP_UNCHANGED_SEMANTIC_A_STILL_GATED")
        self.assertFalse(d["full_semantic_flip_executed"])
        self.assertFalse(d["semantic_a_executed"])
        self.assertFalse(d["ownership_transferred"])
        self.assertFalse(d["autonomous_landing_execution_granted"])
        self.assertFalse(d["any_clause_released_this_round"])
        self.assertTrue(d["remote_sync_pending_user_authorization"])
        pre = d["locked_pre_sha256"]
        self.assertEqual(pre["svagent/deliberation_engine.py"], "2d1c593f")
        self.assertEqual(pre["life_kernel/kernel.py"], "2cd9fdbe")
        self.assertEqual(pre["svagent/value_foundation.py"], "9d59cbe5")
        mi = d["mandate_interpretation"]
        for k in ("critical_disambiguation_1_execution", "critical_disambiguation_2_adjudication",
                  "critical_disambiguation_3_constitutional_review", "critical_disambiguation_4_interruption",
                  "elliptical_sentence_two_readings", "random_walk_determinism",
                  "design_choice_no_new_live_regression_entry", "interest_conflict_disclosure"):
            self.assertIn(k, mi)
        self.assertGreaterEqual(len(mi["not_executed_this_round"]), 6)
        ell = mi["elliptical_sentence_two_readings"]
        for k in ("reading_1_pro", "reading_1_con", "reading_2_pro", "reading_2_con"):
            self.assertIn(k, ell)

    def test_31_no_side_effect_source(self):
        src = open("svagent/deliberation_engine.py", encoding="utf-8").read()
        for bad in ("requests.", "urllib", "open(", "socket", "os.environ", "subprocess"):
            self.assertNotIn(bad, src, "源码出现疑似副作用调用: %s" % bad)


if __name__ == "__main__":
    unittest.main()
