"""§4S213 宪法层推进回归测试（exec SHA / 三锁入口 / 自检契约 / KB 严口径）。

纪律：只测机制层防御与诚实标注；不改七件套/宪法/KB 字节；不进判定；Ambient 恒 0。
"""
import os
import sys
import json
import hashlib
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "life_kernel"))

import life_kernel.kernel as K
from svagent.mechanism_selfcheck import run_mechanism_selfcheck
from svagent.knowledge_base import (
    KnowledgeBase, KnowledgeItem, KIND_REASONING, EVIDENCE_AUDIT,
)


class TestExecScriptSHA(unittest.TestCase):
    """C-EXEC：exec 目标脚本 SHA 锁常量就位且与实际字节一致。"""

    def test_sha_locks_present_and_correct(self):
        locks = K.EXEC_SCRIPT_LOCKS
        self.assertIn("diagnose_autorlbench_errors.py", locks)
        self.assertIn("diagnose_volition_aas.py", locks)
        for name, expected in locks.items():
            p = os.path.join(os.path.dirname(K.__file__), name)
            actual = hashlib.sha256(open(p, "rb").read()).hexdigest()
            self.assertEqual(actual, expected, name)

    def test_normal_live_conclusion_no_error(self):
        """正常脚本字节不变时，现场执行不报 SCRIPT_SHA_MISMATCH。"""
        r = K._autorl_live_conclusion()
        self.assertNotEqual(r.get("error"), "SCRIPT_SHA_MISMATCH")
        a = K._aas_live_conclusion()
        self.assertNotEqual(a.get("error"), "SCRIPT_SHA_MISMATCH")


class TestThreeLockGate(unittest.TestCase):
    """C-3LOCK：三锁统一校验 + 写路径结构化停机。"""

    def test_verify_three_locks_all_ok(self):
        v = K.verify_three_locks()
        self.assertTrue(v["ok"], v)
        self.assertEqual(v["broken"], ())

    def test_base_beat_halts_on_tampered_lock(self):
        bad = {"ok": False, "broken": ("body",), "detail": {"body": False}}
        r = K.base_beat("github_actions:run=1", three_lock_check=lambda: bad, record=False)
        self.assertEqual(r.get("error"), "CONSTITUTION_TAMPERED")
        self.assertTrue(r.get("halted"))
        self.assertTrue(r.get("verdict_unchanged"))

    def test_execute_takeover_halts_on_tampered_lock(self):
        bad = {"ok": False, "broken": ("veto_a2",), "detail": {"veto_a2": False}}
        r = K.execute_takeover(three_lock_check=lambda: bad, record=False)
        self.assertEqual(r.get("error"), "CONSTITUTION_TAMPERED")
        self.assertTrue(r.get("halted"))
        self.assertFalse(r.get("executed"))

    def test_normal_path_zero_change(self):
        """三锁完好时 base_beat 不因新增检查而拒绝（空 woken_by 仍走原校验）。"""
        good = {"ok": True, "broken": (), "detail": {}}
        r = K.base_beat("", three_lock_check=lambda: good, record=False)
        self.assertIn("woken_by required", r.get("error", ""))
        self.assertNotIn("CONSTITUTION_TAMPERED", r.get("error", ""))


class TestSelfCheckContract(unittest.TestCase):
    """C-SELFCHECK：无 pass 契约不再伪装成 PASS，flag 语义不变。"""

    def test_no_contract_count_visible(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertGreaterEqual(getattr(v, "n_no_contract", 0), 1)
        self.assertIn("no_contract=", v.one_page)
        no_contract_cases = [c for c in v.cases if c.status == "NO_CONTRACT"]
        self.assertEqual(len(no_contract_cases), getattr(v, "n_no_contract", 0))
        self.assertTrue(all(not c.has_pass_field for c in no_contract_cases))

    def test_verdict_boundary_intact(self):
        v = run_mechanism_selfcheck()
        self.assertTrue(v.verdict_unchanged)
        self.assertTrue(v.ambient_still_zero)
        self.assertFalse(v.consumed)
        self.assertFalse(v.is_gate_verdict)


class TestKBStrictCorroboration(unittest.TestCase):
    """C-KB：严口径只计可解析来源；现口径与 KB 字节不变。"""

    def _item(self, support):
        return KnowledgeItem(item_id="X", kind=KIND_REASONING, mechanism="测试机制",
                             provenance="commentary:§1", evidence=EVIDENCE_AUDIT,
                             support=support)

    def test_strict_rejects_free_text(self):
        it = self._item(["升级三要素"])
        self.assertTrue(it.corroborated)          # 现口径：字符串不等即算
        self.assertFalse(it.corroborated_strict)  # 严口径：自由文本不算

    def test_strict_accepts_namespaced_source(self):
        it = self._item(["commentary:§2", "https://example.org/paper"])
        self.assertTrue(it.corroborated_strict)

    def test_stats_exposes_both_ratios(self):
        kb = KnowledgeBase()
        s = kb.stats()
        self.assertIn("佐证占比", s)
        self.assertIn("佐证占比_严口径", s)
        self.assertLessEqual(s["佐证占比_严口径"], s["佐证占比"])


if __name__ == "__main__":
    unittest.main()
