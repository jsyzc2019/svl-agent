"""§4S218 P4 架构层受控骨架回归测试。

纪律：只读、不改 kernel/台账/判定/KB；不真拆不真迁；诚实标注未接入外部基准。
"""
import unittest

from svagent import audit_restructure as A
from svagent import external_monitor_probe as M
from svagent import external_benchmark_probe as B


class TestRestructureSkeleton(unittest.TestCase):
    def test_01_kernel_dependency_map_readonly(self):
        k = A.kernel_dependency_map()
        self.assertGreater(k["lines"], 0)
        self.assertGreater(k["n_functions"], 0)
        self.assertEqual(k["decision"], "SKELETON_ONLY")
        self.assertGreater(k["n_source_loading_tests"], 0)  # 真拆会断这些
        self.assertTrue(k["source_self_probe_lines"])

    def test_02_ledger_dependency_map_seven_piece(self):
        l = A.ledger_dependency_map()
        self.assertEqual(l["decision"], "SKELETON_ONLY")
        self.assertGreater(l["n_ledgers"], 0)
        self.assertEqual(l["seven_piece_ledgers"], 2)  # heartbeat_log + inbound_inbox
        self.assertGreater(l["kernel_jsonl_refs"], 0)

    def test_03_gate_registry_unique_corrects_audit(self):
        g = A.gate_registry()
        self.assertEqual(g["decision"], "IMPLEMENT")
        # 审计"重复引擎"为误判：内容全唯一
        self.assertEqual(g["n_gates"], g["n_unique_gates"])
        self.assertEqual(g["n_engines"], g["n_unique_engines"])
        self.assertEqual(g["gate_dup_groups"], 0)
        self.assertEqual(g["engine_dup_groups"], 0)

    def test_04_directory_map_skeleton(self):
        d = A.directory_map()
        self.assertEqual(d["decision"], "SKELETON_ONLY")
        self.assertEqual(set(d["target_layout"]), {"src/", "evidence/", "reports/"})

    def test_05_restructure_live_regression_boundary(self):
        r = A.live_regression()
        self.assertEqual(r["flag"], "RESTRUCTURE_READY")
        self.assertTrue(r["ok"])
        self.assertTrue(r["verdict_unchanged"])
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertTrue(r["ambient_still_zero"])


class TestExternalMonitorProbe(unittest.TestCase):
    def test_06_observe_not_external(self):
        o = M.observe()
        self.assertFalse(o["external_independent"])
        self.assertFalse(o["connected_to_real_monitor"])
        self.assertLessEqual(o["signal_count"], o["signal_total"])

    def test_07_contract_not_connected(self):
        c = M.interface_contract()
        self.assertEqual(c["status"], "NOT_CONNECTED")
        self.assertIsNone(c["external_anchor"])
        self.assertEqual(len(c["required_signals"]), 4)

    def test_08_monitor_live_regression(self):
        r = M.live_regression()
        self.assertEqual(r["flag"], "EXTERNAL_MONITOR_SKELETON_READY")
        self.assertTrue(r["ok"])
        self.assertFalse(r["consumed"])
        self.assertTrue(r["ambient_still_zero"])


class TestExternalBenchmarkProbe(unittest.TestCase):
    def test_09_no_score_no_claim(self):
        c, a = B.interface_contract(), B.assess()
        self.assertEqual(c["status"], "NOT_CONNECTED")
        self.assertIsNone(c["score"])
        self.assertIsNone(a["score"])
        self.assertFalse(a["capability_effective_claimed"])
        self.assertEqual(a["flag"], "NO_EXTERNAL_BENCHMARK")

    def test_10_benchmark_live_regression(self):
        r = B.live_regression()
        self.assertEqual(r["flag"], "EXTERNAL_BENCHMARK_SKELETON_READY")
        self.assertTrue(r["ok"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertTrue(r["verdict_unchanged"])


if __name__ == "__main__":
    unittest.main()
