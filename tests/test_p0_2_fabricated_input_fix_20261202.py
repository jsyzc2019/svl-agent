# -*- coding: utf-8 -*-
"""§4S269 P0-2 编造输入修复专项测试。

审计 INDEPENDENT_AUDIT 4.1 坐实：brain_e2e.py 第7步喂 verify_fix_effect
编造 {"applied":True}，内核走 NO_GENE_ACQUIRED 却被 step() 当"不抛异常"计入绿。
本轮改成喂 execute_agenda 真实返回体，去掉编造输入，A1 flag 承诺不变。
四件套（可证伪/负向/正向/live）证明修复非恒绿、非文本伪装。
"""
import ast
import hashlib
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _seg_run_brain_e2e():
    p = os.path.join(ROOT, "svagent", "brain_e2e.py")
    src = open(p, encoding="utf-8").read()
    tree = ast.parse(src)
    fn = next(n for n in tree.body
              if isinstance(n, ast.FunctionDef) and n.name == "run_brain_e2e")
    return ast.get_source_segment(src, fn), src


class P02FixTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sys
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        from svagent import evidence_strength_audit as E
        from svagent.brain_e2e import run_brain_e2e
        cls.E = E
        cls.e2e = run_brain_e2e
        cls.seg, cls.src = _seg_run_brain_e2e()

    # ---------- 可证伪：四件套核心，结论随源码变化 ----------
    def test_01_falsifiable_detects_old_not_new(self):
        old = ('def run_brain_e2e():\n'
               '    step("verify_fix_effect", lambda: K.verify_fix_effect(\n'
               '        {"applied": True, "target": "e2e"}, {"evidence": "selfcheck"}))')
        old_code = self.E.check_smoke_green("p02-old", old)["esa_code"]
        new_code = self.E.check_smoke_green("p02-new", self.seg)["esa_code"]
        self.assertEqual(old_code, "SMOKE_FABRICATED_INPUT")
        self.assertEqual(new_code, "PATTERN_ABSENT")

    def test_02_no_fabricated_literal_in_source(self):
        # 源码层无编造 applied 字面量喂 verify_fix_effect
        self.assertNotIn('"applied": True', self.src)
        self.assertNotIn("'applied': True", self.src)
        self.assertNotIn('"evidence": "selfcheck"', self.src)

    def test_03_step7_feeds_real_execute_result(self):
        # 静态：第7步调用 verify_fix_effect 的实参来自 execute_result（真实返回体）
        m = re.search(r'verify_result\s*=\s*step\("verify_fix_effect".*?verify_fix_effect\(\s*(\w+)',
                      self.seg, re.DOTALL)
        self.assertIsNotNone(m, "第7步应保存 verify_result 且实参为具名变量")
        self.assertEqual(m.group(1), "execute_result")

    # ---------- 负向：编造输入仍被 ESA 检出，真输入不误报 ----------
    def test_04_negative_fabricated_variants_detected(self):
        variants = [
            'def f():\n    return g({"applied": True})\n',
            'def f():\n    d = {"applied": True, "x": 1}\n    return g(d)\n',
            'def f():\n    return g({"applied": True}, {"evidence": "x"})\n',
        ]
        for i, v in enumerate(variants):
            self.assertTrue(self.E.check_smoke_green("p02-neg-%d" % i, v)["esa_smoke_detected"], v)

    def test_05_positive_real_result_not_flagged(self):
        good = ('def run_brain_e2e():\n'
                '    execute_result = step("execute_agenda", lambda: K.execute_agenda(decision))\n'
                '    verify_result = step("verify_fix_effect", lambda: K.verify_fix_effect(execute_result))\n')
        self.assertFalse(self.E.check_smoke_green("p02-pos", good)["esa_smoke_detected"])

    # ---------- live：真跑端到端 + A1 承诺 + 诚实字段 ----------
    def test_06_live_e2e_green_unchanged(self):
        r = self.e2e()
        self.assertEqual(r["flag"], "BRAIN_E2E_GREEN", r["one_page"])
        self.assertEqual(r["n_ok"], r["n_total"])
        self.assertEqual(r["n_total"], 14)
        self.assertTrue(r["seven_piece_unchanged"])

    def test_07_real_verify_evidence_exposed(self):
        r = self.e2e()
        ev = r["verify_fix_effect_evidence"]
        self.assertIn("execute_agenda", ev["source"])
        self.assertEqual(ev["verdict"], "NO_GENE_ACQUIRED")   # 内核真实未接受
        self.assertIs(ev["verified"], False)
        self.assertIs(ev["accepted"], False)

    def test_08_a1_non_substantive_still_listed(self):
        r = self.e2e()
        self.assertIn("verify_fix_effect", r["non_substantive_steps"])
        v = [s for s in r["steps"] if s["step"] == "verify_fix_effect"][0]
        self.assertIn(v["effect"], ("unverified", "rejected"))

    def test_09_negative_injection_flag_gap(self):
        r = self.e2e(_inject_fail={"sense"})
        self.assertEqual(r["flag"], "BRAIN_E2E_GAP")
        self.assertLess(r["n_ok"], r["n_total"])

    def test_10_boundary_and_no_pollution(self):
        kb = os.path.join(ROOT, "knowledge_base_store.json")
        before = hashlib.sha256(open(kb, "rb").read()).hexdigest()[:12]
        r = self.e2e()
        self.assertEqual(hashlib.sha256(open(kb, "rb").read()).hexdigest()[:12], before)
        self.assertTrue(before.startswith("0938b3df"))
        self.assertTrue(r["verdict_unchanged"])
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertTrue(r["ambient_still_zero"])

    # ---------- 预注册完整性（本轮新锁 + 既有锁不漂移）----------
    def test_11_prereg_pre_digest_intact(self):
        p = os.path.join(ROOT, "prereg_p0_2_fabricated_input_fix_20261202.json")
        self.assertTrue(os.path.exists(p))
        d = json.load(open(p, encoding="utf-8"))
        pre = {k: d[k] for k in ("id", "authorization", "classification", "diagnosis", "design", "verification")}
        canon = json.dumps(pre, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        self.assertEqual(hashlib.sha256(canon.encode()).hexdigest(), d["digest_of_pre_fields"])

    def test_12_historical_prereg_sha_untouched(self):
        p = os.path.join(ROOT, "prereg_brain_e2e_20261130.json")
        self.assertEqual(hashlib.sha256(open(p, "rb").read()).hexdigest()[:12], "b40f1042a3a3")


if __name__ == "__main__":
    unittest.main()
