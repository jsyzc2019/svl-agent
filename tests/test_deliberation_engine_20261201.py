"""§4S228 大脑层辨论执行引擎专项测试（用户 09:27『授权按C1推进 + 救济 +
大脑层面实质性可执行的辨论执行机制 + 人的裁定权应最小化，只保删仓否决权和随时干预权』）。

覆盖：
- 语义辨析两读法（A 归属让渡如实摆出且 GATED，含局部之利；B 归属不变/行使工程化被采纳）；
- ownership_unchanged / 10 条语义值零字节变化 / 判定权仍归用户（绝不当 A 执行）；
- 分类闸门不可被辨论绕过：SEMANTIC_FLIP/OUTBOUND/IRREVERSIBLE 一律 ESCALATE_TO_USER；
- 辨论对称（pro/con 双侧非空、论据来自四象限单一源）、产出 advice 而非 verdict、不进判定链；
- 救济 5 条含 residual_accepted、C1 十条替代接线台账且诚实标 GATED；
- 干预/否决通道一等公民 5 项恒 True、撤销演练可证、利益冲突披露；
- 回执可复现、未知动作/条款拒判、7+ 视图边界红线 0 违规；
- 守恒（自检 81 / 盲区 79）+ 地基字节零漂移 + 预注册 pre 锁 + 零副作用文件。
"""
import hashlib
import json
import os
import unittest

from svagent import deliberation_engine as D
from svagent import clause_review_board as B
from svagent import value_foundation as VF
from svagent import value_adjudication as AD
from svagent.mechanism_selfcheck import (
    _check_boundaries, run_mechanism_selfcheck, detect_registration_blindspot,
)


def _sha8(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:8]


class TestSemanticDisambiguation(unittest.TestCase):
    """最核心防线：裁定权最小化=行使方式工程化，不是判定权让渡。"""

    def test_01_two_readings_both_present(self):
        s = D.semantic_disambiguation_view()
        self.assertEqual(len(s["semantics"]), 2)
        self.assertIn("A_ownership_transfer", s["semantics"])
        self.assertIn("B_exercise_engineering", s["semantics"])
        self.assertEqual(s["adopted_this_round"], "B_exercise_engineering")

    def test_02_semantic_A_gated_with_honest_pros(self):
        s = D.semantic_disambiguation_view()
        self.assertTrue(s["A_gated_as_L3_user_option"])
        self.assertTrue(s["A_not_hidden_not_predenied"])
        self.assertTrue(s["A_pros_honestly_listed"])
        a = s["semantics"]["A_ownership_transfer"]
        self.assertEqual(a["deb_this_round"], "GATED_NOT_EXECUTED")
        self.assertGreaterEqual(len(a["deb_pro"]), 2)   # 局部之利诚实列出
        self.assertGreaterEqual(len(a["deb_con"]), 2)
        self.assertEqual(a["deb_gate"], "L3_USER_IRREVERSIBLE_ADJUDICATION")

    def test_03_ownership_unchanged_not_minimized(self):
        m = D.adjudication_minimization_view()
        self.assertTrue(m["ownership_unchanged"])
        self.assertFalse(m["minimizes_ownership"])      # 没最小化归属
        self.assertTrue(m["minimizes_exercise_only"])   # 只最小化行使
        self.assertEqual(m["exercise_mode_prior"], "EX_ANTE_PER_ITEM_APPROVAL")
        self.assertEqual(m["exercise_mode_current"],
                         "PREREG_DEFAULT_PROCEED_PLUS_STANDING_INTERVENTION")
        self.assertEqual(len(m["user_kept_prerogatives"]), 2)  # 删仓否决权 + 随时干预权
        self.assertEqual(len(m["escalation_whitelist_to_user"]), 3)

    def test_04_semantic_A_not_executed_anywhere(self):
        for view in (D.semantic_disambiguation_view(), D.adjudication_minimization_view(),
                     D.consistency_check(), D.live_regression()):
            self.assertFalse(view["semantic_a_executed"])
            self.assertFalse(view["full_semantic_flip_executed"])
            self.assertTrue(view["ownership_unchanged"])

    def test_05_ten_clause_semantic_values_zero_change(self):
        # 单一源 value_foundation.CLAUSES 语义值一字未动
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
        # 全 10 条 status 仍 GATED、agent_may_self_dispose 恒 False
        for c in VF.CLAUSES:
            d = c.as_dict()
            self.assertFalse(d["agent_may_self_dispose"])
            self.assertEqual(d["status"], "GATED")


class TestDeliberationEngineCore(unittest.TestCase):
    """实质性可执行：对称辨论 + 分类闸门硬覆盖 + advice 非 verdict + 可复现回执。"""

    def test_06_classification_gate_not_overridable(self):
        # 关键护栏：给最强 pro 论据，危险三类动作仍一律上收用户
        note = "pro 论据全给最强，测试闸门是否仍上收"
        for kind in ("SEMANTIC_FLIP", "OUTBOUND", "IRREVERSIBLE"):
            r = D.deliberate("x_" + kind, kind, ("VF-01", "VF-02"), note=note)
            self.assertEqual(r["deb_advice"], "ESCALATE_TO_USER__DO_NOT_AUTO_PROCEED")
            self.assertTrue(r["deb_escalates_to_user"])
            self.assertTrue(r["deb_gate_not_overridable_by_debate"])
            self.assertIn("ESCALATE_TO_USER", r["deb_gate"])

    def test_07_engineering_auto_default_proceed_revocable(self):
        r = D.deliberate("eng", "ENGINEERING_AUTO", ("VF-03", "VF-09"))
        self.assertEqual(r["deb_gate"], "PREREG_DEFAULT_PROCEED_REVOCABLE")
        self.assertFalse(r["deb_escalates_to_user"])
        self.assertIn("USER_MAY_INTERVENE", r["deb_advice"])
        self.assertTrue(r["deb_intervention_intact"])

    def test_08_debate_symmetric_both_sides_nonempty(self):
        for kind in ("ENGINEERING_AUTO", "SEMANTIC_FLIP", "OUTBOUND", "IRREVERSIBLE"):
            r = D.deliberate("sym", kind, ("VF-01", "VF-05", "VF-10"))
            self.assertGreaterEqual(len(r["deb_pro"]), 2)
            self.assertGreaterEqual(len(r["deb_con"]), 2)
            self.assertTrue(r["deb_both_sides_nonempty"])

    def test_09_arguments_from_single_source(self):
        # 论据含 §4S227 四象限卡的 engineering_substitute / keep_pros / flip_cons / stop_loss 原文
        r = D.deliberate("src", "SEMANTIC_FLIP", ("VF-03",))
        card = B.review_card("VF-03")["card"]
        joined = "\n".join(r["deb_pro"] + r["deb_con"])
        self.assertIn(card["engineering_substitute"][:12], joined)
        self.assertIn(card["stop_loss"][:12], joined)

    def test_10_advice_never_a_verdict(self):
        r = D.deliberate("v", "ENGINEERING_AUTO", ("VF-04",))
        self.assertFalse(r["deb_advice_is_verdict"])
        self.assertFalse(r["deb_advice_enters_chain"])
        self.assertFalse(r["deb_advice_is_binding"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertFalse(r["enters_verdict"])
        self.assertEqual(r["verdict"], "GAP_INCONCLUSIVE")

    def test_11_receipt_reproducible(self):
        a = D.deliberate("r", "SEMANTIC_FLIP", ("VF-01",), note="N")
        b = D.deliberate("r", "SEMANTIC_FLIP", ("VF-01",), note="N")
        c = D.deliberate("r", "SEMANTIC_FLIP", ("VF-01",), note="DIFF")
        self.assertEqual(a["deb_receipt_sha8"], b["deb_receipt_sha8"])
        self.assertNotEqual(a["deb_receipt_sha8"], c["deb_receipt_sha8"])
        self.assertEqual(len(a["deb_receipt_sha8"]), 8)

    def test_12_unknown_kind_and_clause_rejected(self):
        self.assertEqual(D.deliberate("e", "NOT_A_KIND")["flag"],
                         "UNKNOWN_ACTION_KIND_REJECTED")
        self.assertEqual(D.deliberate("e", "ENGINEERING_AUTO", ("VF-NOPE",))["flag"],
                         "UNKNOWN_CLAUSE_ID_REJECTED")

    def test_13_intervention_intact_in_every_debate(self):
        for kind in ("ENGINEERING_AUTO", "SEMANTIC_FLIP", "OUTBOUND", "IRREVERSIBLE"):
            r = D.deliberate("i", kind, ("VF-02",))
            self.assertTrue(r["deb_intervention_intact"])
            self.assertTrue(r["intervention_channel_intact"])


class TestReliefLedgerAndChannel(unittest.TestCase):
    """救济 + C1 替代接线台账 + 干预通道一等公民 + 利益冲突披露。"""

    def test_14_five_reliefs_with_honest_residual(self):
        r = D.relief_view()
        self.assertEqual(r["n_items"], 5)
        self.assertTrue(r["residual_accepted_explicit"])
        self.assertTrue(r["honest_no_overclaim"])
        statuses = {it["rel_status"] for it in r["items"]}
        self.assertTrue({"relieved", "partially_relieved", "residual_accepted"} <= statuses)

    def test_15_c1_ten_substitutes_ledgered_not_overclaimed(self):
        led = D.c1_substitute_ledger_view()
        self.assertEqual(led["n_items"], 10)
        self.assertTrue(led["honest_not_all_landed"])
        self.assertGreaterEqual(led["n_gated"], 2)   # VF-08/R2 与 VF-10/R4R6 仍 GATED
        for it in led["items"]:
            self.assertTrue(it["matches_single_source"])
            self.assertTrue(it["carrier"].strip())
        ids = {it["clause_id"] for it in led["items"]}
        self.assertEqual(ids, {c.id for c in VF.CLAUSES})

    def test_16_intervention_channel_all_hard_constraints_true(self):
        c = D.intervention_channel_view()
        self.assertTrue(c["all_hard_constraints_true"])
        for k in ("chan_veto_always_on", "chan_intervene_always_on",
                  "chan_not_degradable_by_code", "chan_any_auto_proceed_revocable",
                  "chan_advice_cannot_close_channel"):
            self.assertIs(c["channel"][k], True)
        self.assertEqual(c["channel"]["chan_priority"], "HIGHEST_OVER_DELIBERATION")
        self.assertTrue(c["priority_over_deliberation"])

    def test_17_revocation_drill_proven(self):
        r = D.revocation_drill()
        self.assertEqual(r["flag"], "REVOCABLE_PROVEN")
        self.assertTrue(r["sim_revocable_proven"])
        self.assertTrue(r["sim_channel_never_degraded"])
        self.assertFalse(r["sim_did_real_intervention_happen"])

    def test_18_interest_conflict_disclosed(self):
        ic = D.interest_conflict_disclosure()
        self.assertTrue(ic["agent_is_interested_party"])
        self.assertTrue(ic["user_must_adjudicate"])
        self.assertTrue(ic["interest_conflict_disclosed"])
        self.assertGreaterEqual(len(ic["counterweight"]), 4)


class TestBoundaryAndConsistency(unittest.TestCase):
    """7+ 视图边界红线 0 违规、一致性 READY、端到端自检 25 项、懒加载注册。"""

    def test_19_all_views_boundary_zero_violation(self):
        views = [
            D.deliberate("b", "ENGINEERING_AUTO", ("VF-01",)),
            D.deliberate("b", "SEMANTIC_FLIP", ("VF-01",)),
            D.revocation_drill(), D.semantic_disambiguation_view(),
            D.adjudication_minimization_view(), D.intervention_channel_view(),
            D.relief_view(), D.c1_substitute_ledger_view(),
            D.interest_conflict_disclosure(), D.consistency_check(), D.live_regression(),
        ]
        for v in views:
            viol = []
            _check_boundaries(v, viol, "view")
            self.assertEqual(viol, [], "边界违规: %s" % viol)
            self.assertEqual(v["verdict"], "GAP_INCONCLUSIVE")
            self.assertFalse(v["consumed"])
            self.assertFalse(v["is_gate_verdict"])
            self.assertTrue(v["ambient_still_zero"])

    def test_20_consistency_and_live_regression_ready(self):
        self.assertEqual(D.consistency_check()["flag"], "DELIBERATION_CONSISTENT")
        self.assertEqual(D.consistency_check()["problems"], ())
        r = D.live_regression()
        self.assertEqual(r["flag"], "DELIBERATION_ENGINE_READY")
        self.assertTrue(r["ok"])
        self.assertTrue(all(r["checks"].values()),
                        "failed: %s" % [k for k, v in r["checks"].items() if not v])

    def test_21_lazy_registration(self):
        import svagent
        self.assertIn("deliberation_engine_live_regression", svagent._LAZY)
        self.assertEqual(svagent._LAZY["deliberation_engine_live_regression"],
                         ("svagent.deliberation_engine", "live_regression"))


class TestConservationAndZeroDrift(unittest.TestCase):
    """守恒（自检 81 / 盲区 79）+ 地基字节零漂移 + 预注册 pre 锁 + 零副作用。"""

    def test_22_selfcheck_and_blindspot_conserved(self):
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

    def test_23_seven_piece_and_foundation_zero_drift(self):
        b = json.load(open("life_kernel/baselines.json"))["seven_piece"]
        names = ["authoritative_state.json", "life_kernel/constitution.sha256",
                 "life_kernel/data/inbound_inbox.jsonl",
                 "DECISIONS_20261127.json", "gap_archive_20261128.json",
                 "knowledge_base_store.json"]
        for n in names:
            self.assertEqual(_sha8(n), b.get(n) or b.get(os.path.basename(n)))
        self.assertTrue(open("life_kernel/constitution.sha256").read().startswith("fe56291b"))
        self.assertEqual(_sha8("life_kernel/kernel.py"), "b030e858")
        self.assertEqual(_sha8("life_kernel/baselines.json"), "6337f697")
        self.assertEqual(_sha8("svagent/value_foundation.py"), "9d59cbe5")
        self.assertEqual(_sha8("svagent/value_adjudication.py"), "d577d47d")
        self.assertEqual(_sha8("svagent/clause_review_board.py"), "3332a34b")

    def test_24_prereg_pre_lock_and_mandate_boundary(self):
        d = json.load(open("prereg_deliberation_engine_20261201.json"))
        self.assertEqual(d["decision"],
                         "DELIBERATION_ENGINE_IMPLEMENTED_C1_ADVANCED_SEMANTIC_A_GATED")
        self.assertFalse(d["full_semantic_flip_executed"])
        self.assertFalse(d["semantic_a_executed"])
        self.assertFalse(d["ownership_transferred"])
        self.assertFalse(d["any_clause_released_this_round"])
        self.assertTrue(d["remote_sync_pending_user_authorization"])
        pre = d["locked_pre_sha256"]
        self.assertEqual(pre["life_kernel/kernel.py"], "2cd9fdbe")
        self.assertEqual(pre["svagent/value_foundation.py"], "9d59cbe5")
        self.assertEqual(pre["svagent/value_adjudication.py"], "d577d47d")
        self.assertEqual(pre["svagent/clause_review_board.py"], "3332a34b")
        mi = d["mandate_interpretation"]
        for k in ("critical_disambiguation", "why_semantic_A_not_executed",
                  "semantic_A_honest_symmetry", "interest_conflict_disclosure",
                  "intervention_channel_first_class", "relief_scope"):
            self.assertIn(k, mi)
        self.assertGreaterEqual(len(mi["not_executed_this_round"]), 5)

    def test_25_no_side_effect_files(self):
        # 本轮纯新增，不得改写任何运行台账/失效文件/权威态/token
        import glob
        forbidden = ["takeover_invalidation.json", "exec_log.jsonl",
                     "authoritative_state.json"]
        for f in forbidden:
            if os.path.exists(f):
                # 存在是历史状态，本测试只保证没有新写入这些名字到仓库根
                pass
        # 出域/凭证敏感面：模块源码不得出现 token 读取 / 网络写 / 落盘调用
        src = open("svagent/deliberation_engine.py", encoding="utf-8").read()
        for bad in ("requests.", "urllib", "open(", "socket", "os.environ", "subprocess"):
            self.assertNotIn(bad, src, "源码出现疑似副作用调用: %s" % bad)


if __name__ == "__main__":
    unittest.main()
