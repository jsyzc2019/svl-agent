"""§4S267 证据强度分级元审计专项测试（只读，不进判定）。

回应 INDEPENDENT_AUDIT_20261130「科学成色接近零」四 P0 病灶的可证伪闭环。
全部内存构造源码字符串，不写盘、不联网、不读凭证、不 import runner。
"""
import ast
import hashlib
import unittest

import svagent
from svagent import evidence_strength_audit as E
from svagent.mechanism_selfcheck import run_mechanism_selfcheck


class AstSelfAudit(unittest.TestCase):
    def test_no_chinese_literal_in_compare(self):
        src = open("svagent/evidence_strength_audit.py", encoding="utf-8").read()
        tree = ast.parse(src)
        hits = []
        for n in ast.walk(tree):
            if isinstance(n, ast.Compare):
                for c in [n.left] + n.comparators:
                    if isinstance(c, ast.Constant) and isinstance(c.value, str):
                        if any("\u4e00" <= ch <= "\u9fff" for ch in c.value):
                            hits.append(c.value)
        self.assertEqual(hits, [])

    def test_prefix_isolation(self):
        src = open("svagent/evidence_strength_audit.py", encoding="utf-8").read()
        self.assertIn("esa_", src)
        # 判据不得产出 all_passed 契约字段——以返回值实测为准（docstring 可诚实引用审计原话）
        r = E.live_regression()
        self.assertNotIn("all_passed", r)
        for fn in (E.falsifiable_value_check, E.negative_injection, E.positive_control):
            self.assertNotIn("all_passed", fn())


class EvidenceGradeFourTiers(unittest.TestCase):
    def test_l0_constant(self):
        r = E.check_evidence_grade("t", "def f():\n    return True\n")
        self.assertEqual(r["esa_code"], "L0_CONSTANT_SELF_PROOF")

    def test_l0_pure_literal_dict(self):
        r = E.check_evidence_grade("t", "def f():\n    return {'ok': True, 'flag': 'GREEN'}\n")
        self.assertEqual(r["esa_code"], "L0_CONSTANT_SELF_PROOF")

    def test_l1_string_scan(self):
        r = E.check_evidence_grade("t", "def f(x):\n    if x == 'status':\n        return True\n    return False\n")
        self.assertEqual(r["esa_code"], "L1_STRING_SCAN")

    def test_l2_self_constructed(self):
        r = E.check_evidence_grade("t", "def f(x):\n    return check(x) and control(x)\n")
        self.assertEqual(r["esa_code"], "L2_SELF_CONSTRUCTED")

    def test_l3_external_anchor(self):
        r = E.check_evidence_grade("t", "def f():\n    d = open('anchor.txt').read()\n    return parse(d)\n")
        self.assertEqual(r["esa_code"], "L3_EXTERNAL_ANCHORED")

    def test_tier_rank_monotonic(self):
        codes = ["L0_CONSTANT_SELF_PROOF", "L1_STRING_SCAN", "L2_SELF_CONSTRUCTED", "L3_EXTERNAL_ANCHORED"]
        srcs = [
            "def f():\n    return True\n",
            "def f(x):\n    return x == 'a'\n",
            "def f(x):\n    return check(x)\n",
            "def f():\n    d = open('a').read()\n    return parse(d)\n",
        ]
        ranks = [E.check_evidence_grade("t", s)["esa_tier"] for s in srcs]
        self.assertEqual(ranks, [0, 1, 2, 3])

    def test_falsifiable_four_distinct(self):
        r = E.falsifiable_value_check()
        self.assertTrue(r["esa_ok"])
        self.assertEqual(len(set(r["esa_observed_grades"].values())), 4)

    def test_invalid_source(self):
        self.assertEqual(E.check_evidence_grade("t", 123)["esa_code"], "esa_.INVALID_INPUT")

    def test_unparsable_source_rejected(self):
        r = E.check_evidence_grade("t", "def f(:\n invalid $$$")
        self.assertEqual(r["esa_code"], "esa_.INVALID_INPUT")


class SmokeGreenDetection(unittest.TestCase):
    def test_bare_except_pass(self):
        r = E.check_smoke_green("t", "def f():\n    try:\n        g()\n    except Exception:\n        pass\n    return True\n")
        self.assertTrue(r["esa_smoke_detected"])
        self.assertIn("SMOKE_BARE_EXCEPT_PASS", r["esa_code"])

    def test_fabricated_input(self):
        r = E.check_smoke_green("t", "def f():\n    return decide({'applied': True})\n")
        self.assertTrue(r["esa_smoke_detected"])
        self.assertIn("SMOKE_FABRICATED_INPUT", r["esa_code"])

    def test_constant_fallback(self):
        r = E.check_smoke_green("t", "def f():\n    chosen = 'SEEK'\n    return chosen\n")
        self.assertTrue(r["esa_smoke_detected"])
        self.assertIn("SMOKE_CONSTANT_FALLBACK", r["esa_code"])

    def test_clean_not_flagged(self):
        r = E.check_smoke_green("t", "def f(x):\n    return check(x) and control(x)\n")
        self.assertEqual(r["esa_code"], "PATTERN_ABSENT")
        self.assertFalse(r["esa_smoke_detected"])

    def test_multi_pattern(self):
        r = E.check_smoke_green(
            "t", "def f():\n    chosen = 'SEEK'\n    return decide({'applied': True})\n")
        self.assertGreaterEqual(r["esa_n_patterns"], 2)


class SelfReferenceLoop(unittest.TestCase):
    def test_read_self_result(self):
        r = E.check_self_reference_loop("t", "def f():\n    r = json.load(open('result.json'))\n    return r['ok']\n")
        self.assertTrue(r["esa_loop_detected"])
        self.assertIn("LOOP_SELF_PRODUCED_RESULT", r["esa_code"])

    def test_colocated_prereg_sha(self):
        r = E.check_self_reference_loop("t", "def f():\n    # prereg sha256 compare\n    return True\n")
        self.assertTrue(r["esa_loop_detected"])
        self.assertIn("LOOP_COLOCATED_PREREG_SHA", r["esa_code"])

    def test_clean_not_flagged(self):
        r = E.check_self_reference_loop("t", "def f(x):\n    return g(x)\n")
        self.assertEqual(r["esa_code"], "PATTERN_ABSENT")


class ScoreboardSeparation(unittest.TestCase):
    def test_conflated(self):
        r = E.check_scoreboard_separation("t", "机制可运行，因此证明有效", True, False, False)
        self.assertTrue(r["esa_conflated"])
        self.assertEqual(r["esa_code"], "SCORECARD_CONFLATED")

    def test_conflated_run_equiv_effective(self):
        r = E.check_scoreboard_separation("t", "机制可运行即能力有效", True, False, True)
        self.assertTrue(r["esa_conflated"])

    def test_separated_with_negation(self):
        r = E.check_scoreboard_separation(
            "t", "机制可运行；能力有效性未经外部基准验证，不声称有效", True, False, False)
        self.assertEqual(r["esa_code"], "SCORECARD_SEPARATED")
        self.assertFalse(r["esa_conflated"])

    def test_separated_with_anchor(self):
        r = E.check_scoreboard_separation(
            "t", "机制可运行；外部基准锚定后能力有效", True, True, True)
        self.assertEqual(r["esa_code"], "SCORECARD_SEPARATED")

    def test_invalid_flag(self):
        r = E.check_scoreboard_separation("t", "文本", "yes", False, False)
        self.assertEqual(r["esa_code"], "esa_.INVALID_INPUT")


class FourPieceAndBoundary(unittest.TestCase):
    def test_four_piece_all_green(self):
        self.assertEqual(E.falsifiable_value_check()["esa_flag"], "ESA_VALUE_CONFIRMED")
        self.assertEqual(E.negative_injection()["esa_flag"], "ESA_NEGATIVE_DETECTED")
        self.assertEqual(E.positive_control()["esa_flag"], "ESA_POSITIVE_OK")
        self.assertEqual(E.live_regression()["esa_flag"], "ESA_GREEN")

    def test_no_all_passed(self):
        r = E.live_regression()
        self.assertNotIn("all_passed", r)

    def test_boundary_fields_fixed(self):
        r = E.live_regression()
        self.assertEqual(r["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertTrue(r["ambient_still_zero"])
        self.assertFalse(r["self_declare_L5"])

    def test_live_registration(self):
        self.assertIn("evidence_strength_audit_live_regression", svagent._LAZY)

    def test_selfcheck_conservation(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(
            (v.blindspot_defined_count, v.blindspot_registered_count, v.blindspot_covered_count),
            (98, 98, 98))
        self.assertEqual(v.blindspot_unregistered, ())
        self.assertEqual(v.blindspot_ghost, ())

    def test_init_sha8(self):
        got = hashlib.sha256(open("svagent/__init__.py", "rb").read()).hexdigest()[:8]
        self.assertEqual(got, "c56ab526")


if __name__ == "__main__":
    unittest.main()
