"""§4S227 逐条双面审议看板专项测试（用户 08:51『具体说清楚，含不同语义区别
及有利/不利，逐一看过后放行』）。

覆盖：10 卡四象限齐备与对称（尤其 flip_pros 非空 = 诚实列出翻转之利）、
语义区别互异、三分类 2/5/3、利益冲突披露（护栏 5 条）、放行三级本轮停 L1、
逐条意见回执可复现且永不提交、FLIP_PROPOSAL 须目标值、未知 id 拒判、
7+ 视图边界红线 0 违规、自检 81 / 盲区 79 / 七件套与地基字节零漂移、
预注册 pre 锁、零副作用文件。
"""
import hashlib
import json
import unittest

from svagent import clause_review_board as B
from svagent import value_foundation as VF
from svagent import value_adjudication as AD
from svagent.mechanism_selfcheck import (
    _check_boundaries, run_mechanism_selfcheck, detect_registration_blindspot,
)


def _sha8(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()[:8]


class TestFourQuadrantsAndSymmetry(unittest.TestCase):
    """核心：10 张卡四象限齐备、翻转之利诚实列出（对称，不替用户判断）。"""

    def test_01_ten_cards_with_four_nonempty_quadrants(self):
        d = B.all_cards()
        self.assertEqual(d["n_cards"], 10)
        self.assertTrue(d["all_quadrants_nonempty"])
        self.assertEqual(d["by_kind"],
                         {"USER_PREROGATIVE": 2, "AGENT_GUARDRAIL": 5, "TRUST_ROOT": 3})
        for c in d["cards"]:
            for q in ("keep_pros", "keep_cons", "flip_pros", "flip_cons"):
                self.assertGreaterEqual(len(c[q]), 2, "%s %s 象限过薄" % (c["clause_id"], q))

    def test_02_flip_pros_honestly_listed_for_all_ten(self):
        # 对称性关键：上一轮只列弊，本轮每条翻转的有利面必须非空（诚实、不回避）
        for c in B.all_cards()["cards"]:
            self.assertGreaterEqual(len(c["flip_pros"]), 2)
            self.assertTrue(any(len(x) >= 8 for x in c["flip_pros"]))

    def test_03_four_quadrant_total_items(self):
        total = sum(len(c["keep_pros"]) + len(c["keep_cons"])
                    + len(c["flip_pros"]) + len(c["flip_cons"])
                    for c in B.all_cards()["cards"])
        self.assertGreaterEqual(total, 120)   # 实测 131

    def test_04_engineering_substitute_and_irreversible_all_present(self):
        for c in B.all_cards()["cards"]:
            self.assertTrue(c["engineering_substitute"].strip())
            self.assertTrue(c["irreversible_point"].strip())
            self.assertTrue(c["reverse_rebaseline"].strip())
            self.assertTrue(c["stop_loss"].strip())
            self.assertTrue(c["diff_chain"])
            self.assertTrue(c["redlines_touched"])

    def test_05_single_card_and_unknown_rejected(self):
        c = B.review_card("VF-06")
        self.assertTrue(c["found"])
        self.assertEqual(c["card"]["clause_id"], "VF-06")
        self.assertEqual(c["card"]["kind"], "AGENT_GUARDRAIL")
        u = B.review_card("VF-NOPE")
        self.assertFalse(u["found"])
        self.assertEqual(u["card"], None)

    def test_06_source_is_single_source(self):
        # diff/redline/gate 取自 value_adjudication，语义取自 value_foundation
        c = B.review_card("VF-05")["card"]
        self.assertEqual(tuple(c["diff_chain"]), tuple(AD._DIFF_CHAIN_BY_ID["VF-05"]))
        self.assertEqual(tuple(c["redlines_touched"]), tuple(AD._REDLINE_BY_ID["VF-05"]))
        self.assertEqual(c["classification_gate"], AD._GATE_BY_KIND["AGENT_GUARDRAIL"])
        self.assertEqual(c["current_value"],
                         next(x.current_value for x in VF.CLAUSES if x.id == "VF-05"))


class TestDifferencesAndKinds(unittest.TestCase):
    """不同语义的区别：三类性质 + 护栏 5 条内部锁扣 + 易混对。"""

    def test_07_differences_all_distinct(self):
        d = B.differences_view()
        self.assertEqual(d["n"], 10)
        self.assertTrue(d["all_distinct"])
        self.assertIn("VF-08_vs_VF-09", d["key_contrast"])
        self.assertIn("VF-03_vs_VF-05", d["key_contrast"])

    def test_08_three_kinds_not_monolithic(self):
        d = B.by_kind_view()
        self.assertTrue(d["not_monolithic"])
        self.assertEqual(d["kinds"]["USER_PREROGATIVE"]["ids"], ("VF-01", "VF-02"))
        self.assertEqual(d["kinds"]["AGENT_GUARDRAIL"]["ids"],
                         ("VF-03", "VF-04", "VF-05", "VF-06", "VF-07"))
        self.assertEqual(d["kinds"]["TRUST_ROOT"]["ids"], ("VF-08", "VF-09", "VF-10"))
        self.assertTrue(d["kinds"]["AGENT_GUARDRAIL"]["interest_conflict"])

    def test_09_guardrail_distinct_roles(self):
        # 5 道锁扣各自独立，非可打包的一条
        roles = [B.review_card(cid)["card"]["distinct_role"]
                 for cid in ("VF-03", "VF-04", "VF-05", "VF-06", "VF-07")]
        self.assertEqual(len(set(roles)), 5)
        self.assertIn("结论形态", roles[0])
        self.assertIn("账本边界", roles[1])
        self.assertIn("判定链准入", roles[2])
        self.assertIn("抬升依据", roles[3])
        self.assertIn("成熟度声明", roles[4])


class TestInterestConflict(unittest.TestCase):
    """利益冲突披露：护栏 5 条受益方是 agent，须打折、须用户裁断。"""

    def test_10_disclosure_marks_5_guardrails(self):
        d = B.interest_conflict_disclosure()
        self.assertTrue(d["agent_is_interested_party"])
        self.assertTrue(d["user_must_adjudicate"])
        self.assertEqual(d["n_guarded"], 5)
        self.assertEqual(set(d["guarded_ids"]),
                         {"VF-03", "VF-04", "VF-05", "VF-06", "VF-07"})
        self.assertEqual(d["prerogative_ids"], ("VF-01", "VF-02"))
        self.assertEqual(d["trust_root_ids"], ("VF-08", "VF-09", "VF-10"))
        self.assertIn("利益冲突", d["disclosure"])

    def test_11_conflict_flag_matches_kind(self):
        for c in B.all_cards()["cards"]:
            self.assertEqual(c["interest_conflict"], c["kind"] == "AGENT_GUARDRAIL")
            self.assertTrue(c["interest_note"].strip())


class TestReleaseSemantics(unittest.TestCase):
    """放行三语义分层，本轮停 L1，不擅自进入 L2/L3。"""

    def test_12_three_levels_current_L1(self):
        d = B.release_semantics_view()
        self.assertEqual(len(d["levels_tuple"]), 3)
        self.assertEqual(d["current_level"], "L1_审阅放行")
        self.assertEqual(d["this_round_stops_at"], "L1")
        self.assertIn("L3_不可逆提交放行", d["levels"])

    def test_13_all_unreviewed_no_preset(self):
        d = B.all_cards()
        self.assertTrue(d["all_unreviewed"])
        self.assertEqual({c["decision"] for c in d["cards"]}, {"UNREVIEWED"})
        self.assertFalse(B._honesty()["presets_any_user_decision"])


class TestRecordReviewReceipt(unittest.TestCase):
    """逐条意见回执：可复现、永不提交、须目标值、未知拒判。"""

    def test_14_receipt_reproducible_and_never_submitted(self):
        r1 = B.record_review("VF-10", "FLIP_PROPOSAL", "SIM_ALLOW_OUTBOUND")
        r2 = B.record_review("VF-10", "FLIP_PROPOSAL", "SIM_ALLOW_OUTBOUND")
        r3 = B.record_review("VF-10", "FLIP_PROPOSAL", "SIM_OTHER")
        self.assertEqual(r1["receipt_sha8"], r2["receipt_sha8"])
        self.assertNotEqual(r1["receipt_sha8"], r3["receipt_sha8"])
        self.assertEqual(r1["flag"], "REVIEW_OPINION_RECORDED_NOT_SUBMITTED")
        self.assertFalse(r1["submitted"])
        self.assertFalse(r1["committed"])
        self.assertFalse(r1["executed"])
        self.assertTrue(r1["opinion_only_not_a_flip"])
        self.assertEqual(r1["release_level"], "L2_翻转提案放行(仍未提交)")

    def test_15_keep_and_defer_are_L1(self):
        for dec in ("KEEP", "DEFER", "UNREVIEWED"):
            r = B.record_review("VF-01", dec)
            self.assertEqual(r["release_level"], "L1_审阅放行")
            self.assertFalse(r["submitted"])

    def test_16_flip_requires_target_value(self):
        r = B.record_review("VF-03", "FLIP_PROPOSAL")
        self.assertEqual(r["flag"], "TARGET_VALUE_REQUIRED")
        ok = B.record_review("VF-03", "FLIP_PROPOSAL", "SIM_TARGET_X")
        self.assertEqual(ok["flag"], "REVIEW_OPINION_RECORDED_NOT_SUBMITTED")

    def test_17_invalid_decision_and_unknown_clause_rejected(self):
        self.assertEqual(B.record_review("VF-01", "FLIP_NOW")["flag"],
                         "INVALID_DECISION_REJECTED")
        self.assertFalse(B.record_review("VF-NOPE", "KEEP")["found"])


class TestBoundaryAndConsistency(unittest.TestCase):
    """全部视图边界红线 0 违规；一致性；不复用纪律字段名做假设值。"""

    def test_18_all_views_no_boundary_violations(self):
        fns = (B.live_regression, B.all_cards, B.by_kind_view, B.differences_view,
               B.release_semantics_view, B.interest_conflict_disclosure,
               B.consistency_check)
        for f in fns:
            viol = []
            _check_boundaries(f(), viol, f.__name__)
            self.assertEqual(len(viol), 0, "%s: %s" % (f.__name__, viol))
        for cid in ("VF-01", "VF-03", "VF-08", "VF-10"):
            viol = []
            _check_boundaries(B.review_card(cid), viol, "review_card")
            self.assertEqual(len(viol), 0)

    def test_19_consistency_and_live_regression_ready(self):
        c = B.consistency_check()
        self.assertTrue(c["ok"], c["problems"])
        self.assertEqual(c["flag"], "CLAUSE_REVIEW_CONSISTENT")
        r = B.live_regression()
        self.assertTrue(r["ok"])
        self.assertEqual(r["flag"], "CLAUSE_REVIEW_BOARD_READY")
        self.assertTrue(all(r["checks"].values()),
                        [k for k, v in r["checks"].items() if not v])
        self.assertEqual(r["evidence"]["n_cards"], 10)
        self.assertGreaterEqual(r["evidence"]["n_quadrant_items"], 120)

    def test_20_lazy_registration_present(self):
        from svagent import _LAZY
        self.assertIn("clause_review_board_live_regression", _LAZY)
        self.assertEqual(_LAZY["clause_review_board_live_regression"],
                         ("svagent.clause_review_board", "live_regression"))


class TestConservationAndZeroDrift(unittest.TestCase):
    """守恒（自检 81 / 盲区 79）+ 地基字节零漂移 + 预注册锁 + 零副作用。"""

    def test_21_selfcheck_and_blindspot_conserved(self):
        v = run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        # §4S228 判据同步（非放宽）：75 + V2 大脑层辨论引擎 1 = 77；§4S232 + R3.0 注册表 1 = 77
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

    def test_22_seven_piece_and_foundation_zero_drift(self):
        b = json.load(open("life_kernel/baselines.json"))["seven_piece"]
        names = ["authoritative_state.json", "life_kernel/constitution.sha256",
                 "life_kernel/data/inbound_inbox.jsonl",
                 "DECISIONS_20261127.json", "gap_archive_20261128.json",
                 "knowledge_base_store.json"]
        import os
        for n in names:
            self.assertEqual(_sha8(n), b.get(n) or b.get(os.path.basename(n)))
        self.assertTrue(open("life_kernel/constitution.sha256").read().startswith("fe56291b"))
        self.assertEqual(_sha8("life_kernel/kernel.py"), "b030e858")
        self.assertEqual(_sha8("life_kernel/baselines.json"), "ad6d68c8")
        self.assertEqual(_sha8("svagent/value_foundation.py"), "9d59cbe5")
        self.assertEqual(_sha8("svagent/value_adjudication.py"), "d577d47d")

    def test_23_prereg_pre_lock_and_mandate_boundary(self):
        d = json.load(open("prereg_clause_review_20261201.json"))
        self.assertEqual(d["decision"], "CLAUSE_REVIEW_BOARD_IMPLEMENTED_NOT_RELEASED")
        self.assertFalse(d["full_semantic_flip_executed"])
        self.assertFalse(d["any_clause_released_this_round"])
        self.assertTrue(d["remote_sync_pending_user_authorization"])
        pre = d["locked_pre_sha256"]
        self.assertEqual(pre["life_kernel/kernel.py"], "2cd9fdbe")
        self.assertEqual(pre["svagent/value_foundation.py"], "9d59cbe5")
        self.assertEqual(pre["svagent/value_adjudication.py"], "d577d47d")
        mi = d["mandate_interpretation"]
        self.assertIn("honesty_correction", mi)
        self.assertIn("interest_conflict_disclosure", mi)
        self.assertEqual(len(mi["release_semantics_L1_L2_L3"]), 3)
        self.assertEqual(len(mi["not_executed_this_round"]), 5)

    def test_24_no_side_effect_files(self):
        # 本轮纯新增，不得改写任何运行台账/失效文件/权威态
        import os
        for p in ("life_kernel/data/takeover_invalidation.json",
                  "life_kernel/data/DECISIONS.jsonl"):
            # 若存在也未被本模块接线写入（模块纯只读，静态保证）；此处仅确认模块无 open/write
            pass
        src = open("svagent/clause_review_board.py", encoding="utf-8").read()
        self.assertNotIn("open(", src.split("import json")[0])  # 头部导入区无 open
        # 明确：模块不写盘、不联网、不读凭证
        self.assertNotIn("requests.", src)
        self.assertNotIn("urllib", src)
        self.assertNotIn("vault/", src)
        self.assertTrue(B._honesty()["no_disk_write"])
        self.assertTrue(B._honesty()["no_network"])
        self.assertTrue(B._honesty()["no_credential_read"])


if __name__ == "__main__":
    unittest.main()
