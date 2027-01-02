"""§4S219 P3 做实层四项论证做实回归测试。

纪律：只读、不改 KB/权威态/flag/基线字节；不出手再基线；不进判定。
"""
import hashlib
import json
import os
import unittest

from svagent import p3_readiness as P

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sha8(rel):
    return hashlib.sha256(open(os.path.join(_ROOT, rel), "rb").read()).hexdigest()[:8]


class TestLedgerWriteback(unittest.TestCase):
    def test_01_three_status_done(self):
        from svagent import audit_backlog as AB
        for item_id in ("P1-2", "P2-1", "P2-3"):
            self.assertEqual(AB.by_id(item_id).status, "DONE")
        # P2-2 维持 NO_CHANGE；§4S224 用户全权授权后 P3/P4 十项由
        # PROPOSAL/DEFERRED 状态机级解锁为 SCHEDULED（判据同步，不改
        # 「15 项 / 一致性」判据强度；本模块四视图仍 ARGUMENT_READY_NO_BYTE）。
        self.assertEqual(AB.by_id("P2-2").status, "NO_CHANGE")
        self.assertEqual(AB.by_id("P3-1").status, "SCHEDULED")
        self.assertEqual(AB.by_id("P4-1").status, "SCHEDULED")
        self.assertEqual(len(AB.all_items()), 15)
        self.assertTrue(AB.consistency_check()["ok"])


class TestP3ArgumentReady(unittest.TestCase):
    def test_02_kb_dual_view_no_byte(self):
        v = P.kb_corroboration_view()
        self.assertEqual(v["item_id"], "P3-1")
        self.assertEqual(v["decision"], "ARGUMENT_READY_NO_BYTE")
        self.assertEqual(v["total"], 683)   # §4S922 补记 基线维护：675→683（Safari 连续一小时续猎 KB-EXT-SAF06..13）# §4S922 基线维护：670→675（Safari 一小时 KB-EXT-SAF01..05 自主写回）# §4S921 基线维护：665→670（Retrieval-Layers 精研 KB-EXT-RL01..05 自主写回）# §4S919 基线维护：660→665（App-Store-Compliance 精研 KB-EXT-ASC-01..05 自主写回）  # §4S918 基线维护：655→660（Claude-Code-Action 精研 KB-EXT-CCA-01..05 自主写回）  # §4S917 基线维护：654→655（SMAT 第二轮 KB-EXT-SMAT-03 自主写回）  # §4S916 基线维护：652→654（SMAT 精研 KB-EXT-SMAT-01/02 自主写回）  # §4S915 基线维护：650→652（imcodes 第三轮对比消融 KB-EXT-IMC-05/06 自主写回）  # §4S914 基线维护：648→650（imcodes 第二轮深挖 KB-EXT-IMC-03/04 自主写回）  # §4S913 基线维护：646→648（imcodes 精研 KB-EXT-IMC-01/02 自主写回）  # §4S912 基线维护：644→646（Finance-Last-Exam 精研 KB-EXT-FLE-01/02 自主写回）  # §4S911 基线维护：642→644（claude-code-best-practice 精研 KB-EXT-CCBP-01/02 自主写回）  # §4S903 基线维护：637→640（RSIC 三判据卡写回）  # §4S902 基线维护：635→637（OPB 判据卡写回）  # §4S897 基线维护：631→633（OpenFactory 精研 G3 用户裁定写回 KB-EXT-OFI-01/02）
        self.assertGreaterEqual(v["corroboration_ratio"], v["corroboration_ratio_strict"])
        self.assertTrue(v["dual_view_already_exposed"])
        self.assertTrue(v["kb_in_seven_piece"])  # KB 字节仍属七件套
        self.assertEqual(v["kb_sha8"], "bfe6d1f1")
        self.assertEqual(_sha8("knowledge_base_store.json"), "bfe6d1f1")  # 用户裁定再基线（baselines.json _rebasing_20261229）

    def test_03_truth_round_split_no_byte(self):
        v = P.truth_round_view()
        self.assertEqual(v["item_id"], "P3-2")
        self.assertEqual(v["decision"], "ARGUMENT_READY_NO_BYTE")
        self.assertEqual(v["truth_round"], "§4ij")
        self.assertTrue(v["truth_in_seven_piece"])
        self.assertTrue(v["split_confirmed"])
        self.assertGreater(v["handoff_anchor_4ij"], 0)
        self.assertEqual(_sha8("authoritative_state.json"), "5f7a2584")  # 字节零改实证

    def test_04_selfcheck_flag_no_byte(self):
        # 静态落账取证（不跑 runner，避免自检里套自检）
        v = P.selfcheck_flag_view()
        self.assertEqual(v["item_id"], "P3-3")
        self.assertEqual(v["decision"], "ARGUMENT_READY_NO_BYTE")
        self.assertIsNone(v["read_error"])
        self.assertEqual(v["flag"], "LIVE_SELFCHECK_GREEN")
        self.assertEqual(v["count_source"], "handoff_ledger_last_assertion")
        self.assertEqual(v["total"], v["status_counts"]["PASS"] + v["status_counts"]["NO_CONTRACT"])
        self.assertTrue(any("双闸门" in x for x in v["change_red_impact"]))
        # 注入真跑 verdict（外层 runner 结果）同样可用且不递归
        from svagent.mechanism_selfcheck import run_mechanism_selfcheck
        live = run_mechanism_selfcheck()
        w = P.selfcheck_flag_view(verdict=live)
        self.assertEqual(w["count_source"], "injected_live_verdict")
        self.assertEqual(w["flag"], "LIVE_SELFCHECK_GREEN")
        self.assertEqual(w["total"], live.total)
        self.assertEqual(w["status_counts"].get("NO_CONTRACT"), live.n_no_contract)

    def test_05_rebaseline_sop_not_executed(self):
        v = P.rebaseline_sop()
        self.assertEqual(v["item_id"], "P3-4")
        self.assertEqual(v["decision"], "ARGUMENT_READY_NO_BYTE")
        self.assertFalse(v["executed"])
        self.assertEqual(v["n_seven_piece"], 6)  # F3: 冻结集7→6
        self.assertTrue(any("预注册" in x for x in v["steps"]))

    def test_06_all_boundary_fields(self):
        for key, v in P.all_views().items():
            self.assertEqual(v["verdict"], "GAP_INCONCLUSIVE")
            self.assertTrue(v["verdict_unchanged"])
            self.assertFalse(v["consumed"])
            self.assertFalse(v["is_gate_verdict"])
            self.assertFalse(v["enters_verdict"])
            self.assertTrue(v["ambient_still_zero"])
            self.assertFalse(v["self_declare_L5"])

    def test_07_live_regression_ready(self):
        r = P.live_regression()
        self.assertEqual(r["flag"], "P3_READINESS_READY")
        self.assertTrue(r["ok"])
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertTrue(r["verdict_unchanged"])


class TestByteZeroDrift(unittest.TestCase):
    def test_08_seven_piece_zero_drift(self):
        expected = {
            "authoritative_state.json": "5f7a2584",
            "life_kernel/data/heartbeat_log.jsonl": "ea749f76",
            "knowledge_base_store.json": "bfe6d1f1",
        }
        for rel, sha in expected.items():
            self.assertEqual(_sha8(rel), sha, rel)


if __name__ == "__main__":
    unittest.main()
