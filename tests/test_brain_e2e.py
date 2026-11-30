# -*- coding: utf-8 -*-
"""§4S205 常驻端到端验证器测试：真跑绿、零污染、负向注入、不递归。"""
import hashlib
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


class BrainE2ETests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sys
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        from svagent.brain_e2e import run_brain_e2e
        cls.e2e = run_brain_e2e

    def test_01_prereg_sha(self):
        p = os.path.join(ROOT, "prereg_brain_e2e_20261130.json")
        self.assertTrue(os.path.exists(p))
        self.assertEqual(_sha(p), "b40f1042a3a3", "预注册 SHA 不得事后改动")

    def test_02_real_run_green(self):
        r = self.e2e()
        self.assertEqual(r["flag"], "BRAIN_E2E_GREEN", r["one_page"])
        self.assertEqual(r["n_ok"], r["n_total"])
        self.assertEqual(r["n_total"], 14)
        self.assertTrue(r["seven_piece_unchanged"])

    def test_03_honesty_boundary_fields(self):
        r = self.e2e()
        self.assertTrue(r["verdict_unchanged"])
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertTrue(r["ambient_still_zero"])

    def test_04_zero_pollution(self):
        kb = os.path.join(ROOT, "knowledge_base_store.json")
        before = _sha(kb)
        self.e2e()
        self.assertEqual(_sha(kb), before, "端到端跑不得改写 KB 权威态")
        self.assertTrue(before.startswith("0938b3df"))

    def test_05_negative_injection_flag_gap(self):
        r = self.e2e(_inject_fail={"sense"})
        self.assertEqual(r["flag"], "BRAIN_E2E_GAP")
        self.assertLess(r["n_ok"], r["n_total"])
        hit = [s for s in r["steps"] if s["step"] == "sense"][0]
        self.assertFalse(hit["ok"])
        self.assertEqual(hit["error"], "INJECTED_FAIL")

    def test_06_all_14_steps_present(self):
        r = self.e2e()
        names = [s["step"] for s in r["steps"]]
        expect = ["sense", "homeostatic_signals", "root_cause_trace", "autonomous_agenda",
                  "decision_digest", "execute_agenda", "verify_fix_effect", "digest",
                  "propose", "pareto_walk", "evolution_closure", "base_beat",
                  "execute_takeover", "mechanism_selfcheck"]
        self.assertEqual(names, expect)

    def test_07_no_self_registration_no_recursion(self):
        # e2e 未注册进 _LAZY、无 live_regression：自检计数与盲区不受影响
        import svagent
        import sys
        sys.path.insert(0, ROOT)
        self.assertNotIn("brain_e2e", getattr(svagent, "_LAZY", {}))
        from svagent.mechanism_selfcheck import run_mechanism_selfcheck, detect_registration_blindspot
        v = run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        # §4S217 新增 audit_backlog 入口：63 -> 64；用守恒关系避免魔法数
        self.assertEqual(v.total, v.n_pass + getattr(v, "n_no_contract", 0))
        self.assertGreaterEqual(v.total, 63)
        self.assertEqual(len(a.unregistered), 0)
        # 真跑一次不递归（若能返回即未无限递归）
        r = self.e2e()
        self.assertTrue(r["seven_piece_unchanged"])


if __name__ == "__main__":
    unittest.main()
