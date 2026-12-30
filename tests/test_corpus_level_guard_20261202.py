"""§4S266 corpus级守卫承接层专项测试（只读，不进判定）。

来源：arXiv:2609.24130 RQ4，借鉴机制（candidate-level准入≠corpus-level监督），不映射论文数字。
"""
import ast
import unittest

from svagent import corpus_level_guard as C
from svagent.mechanism_selfcheck import run_mechanism_selfcheck

SRC = "svagent/corpus_level_guard.py"


class TestCandidateVsCorpus(unittest.TestCase):
    def test_separation_ok(self):
        v = C.check_candidate_vs_corpus("s1", "yes", "yes", "no")
        self.assertEqual(v.clg_code, "CLG.SEPARATION_OK")

    def test_corpus_only_ok(self):
        v = C.check_candidate_vs_corpus("s2", "no", "yes", "no")
        self.assertEqual(v.clg_code, "CLG.SEPARATION_OK")

    def test_corpus_conflated(self):
        v = C.check_candidate_vs_corpus("s3", "yes", "yes", "yes")
        self.assertEqual(v.clg_code, "CLG.CORPUS_CONFLATED")

    def test_candidate_only(self):
        v = C.check_candidate_vs_corpus("s4", "yes", "no", "no")
        self.assertEqual(v.clg_code, "CLG.CANDIDATE_ONLY")

    def test_partial(self):
        v = C.check_candidate_vs_corpus("s5", "partial", "yes", "no")
        self.assertEqual(v.clg_code, "CLG.PARTIAL")

    def test_literal_invalid(self):
        v = C.check_candidate_vs_corpus("s6", "yes", "yes", "maybe")
        self.assertEqual(v.clg_code, "CLG.INVALID_INPUT")


class TestCorpusRereview(unittest.TestCase):
    def test_ok(self):
        v = C.check_corpus_rereview("r1", "yes", "yes", "yes", "no")
        self.assertEqual(v.clg_code, "CLG.REREVIEW_OK")

    def test_ok_no_growth(self):
        v = C.check_corpus_rereview("r2", "no", "yes", "yes", "no")
        self.assertEqual(v.clg_code, "CLG.REREVIEW_OK")

    def test_aggregate_drift_blind(self):
        v = C.check_corpus_rereview("r3", "yes", "yes", "no", "yes")
        self.assertEqual(v.clg_code, "CLG.AGGREGATE_DRIFT_BLIND")

    def test_no_corpus_retest(self):
        v = C.check_corpus_rereview("r4", "yes", "no", "no", "no")
        self.assertEqual(v.clg_code, "CLG.NO_CORPUS_RETEST")

    def test_drift_blind_no_retest_priority(self):
        # 三条件漂移盲优先于无重测（更重的语义失守）
        v = C.check_corpus_rereview("r5", "yes", "no", "no", "yes")
        self.assertEqual(v.clg_code, "CLG.AGGREGATE_DRIFT_BLIND")


class TestGuardBlindspots(unittest.TestCase):
    def test_ok_all_disclosed(self):
        v = C.check_guard_blindspots("g1", "yes", "yes", "yes", "yes")
        self.assertEqual(v.clg_code, "CLG.BLINDSPOT_OK")

    def test_ok_no_blindspots(self):
        v = C.check_guard_blindspots("g2", "no", "no", "no", "no")
        self.assertEqual(v.clg_code, "CLG.BLINDSPOT_OK")

    def test_hidden_coverage(self):
        v = C.check_guard_blindspots("g3", "yes", "no", "no", "no")
        self.assertEqual(v.clg_code, "CLG.GUARD_BLINDSPOT_HIDDEN")

    def test_hidden_mechanism(self):
        v = C.check_guard_blindspots("g4", "no", "no", "yes", "no")
        self.assertEqual(v.clg_code, "CLG.GUARD_BLINDSPOT_HIDDEN")


class TestFourPiece(unittest.TestCase):
    def test_falsifiable(self):
        r = C.falsifiable_value_check()
        self.assertEqual(r["clg_flag"], "CLG_VALUE_CONFIRMED")
        self.assertTrue(r["clg_ok"])

    def test_negative_injection(self):
        r = C.negative_injection()
        self.assertEqual(r["clg_flag"], "CLG_NEGATIVE_DETECTED")
        self.assertIn("CLG.INVALID_INPUT", r["clg_codes"])

    def test_positive_control(self):
        r = C.positive_control()
        self.assertEqual(r["clg_flag"], "CLG_POSITIVE_OK")
        self.assertTrue(r["clg_ok"])

    def test_live_regression(self):
        r = C.live_regression()
        self.assertEqual(r["clg_flag"], "CLG_GREEN")
        self.assertEqual(r["clg_n"], 4)
        self.assertEqual(r["clg_passed"], 4)
        self.assertNotIn("all_passed", r)

    def test_boundary_fields(self):
        r = C.live_regression()
        self.assertEqual(r["verdict"], "GAP_INCONCLUSIVE")
        self.assertIs(r["consumed"], False)
        self.assertIs(r["is_gate_verdict"], False)
        self.assertTrue(r["ambient_still_zero"])
        self.assertTrue(r["never_self_declare_L5"])


class TestAstSelfAudit(unittest.TestCase):
    def test_no_chinese_literal_in_compare(self):
        tree = ast.parse(open(SRC, encoding="utf-8").read())
        hits = []
        for n in ast.walk(tree):
            if isinstance(n, ast.Compare):
                for c in [n.left] + n.comparators:
                    if isinstance(c, ast.Constant) and isinstance(c.value, str):
                        if any("\u4e00" <= ch <= "\u9fff" for ch in c.value):
                            hits.append(c.value)
        self.assertEqual(hits, [])


class TestConservation(unittest.TestCase):
    def test_selfcheck_totals(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(v.boundary_violations, ())

    def test_blindspot_conservation(self):
        v = run_mechanism_selfcheck()
        self.assertEqual((v.blindspot_defined_count, v.blindspot_registered_count, v.blindspot_covered_count), (98, 98, 98))
        self.assertEqual(v.blindspot_unregistered, ())
        self.assertEqual(v.blindspot_ghost, ())


if __name__ == "__main__":
    unittest.main()
