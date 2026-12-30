"""§4S264 FGSE 证伪门控记忆写入承接层专项测试（只读，不进判定）。

来源：arXiv:2611.14326 FGSE，借鉴机制（可证伪门控写入准入），不映射论文数字。
"""
import ast
import unittest

from svagent import falsification_gated_memory as F
from svagent.mechanism_selfcheck import run_mechanism_selfcheck

SRC = "svagent/falsification_gated_memory.py"


class TestStructuredHypothesis(unittest.TestCase):
    def test_hypothesis_ok(self):
        v = F.check_structured_hypothesis("h1", "yes", "yes", "yes", "yes", "yes")
        self.assertEqual(v.fgm_code, "FGM.HYPOTHESIS_OK")

    def test_ungrounded_no_verifier(self):
        v = F.check_structured_hypothesis("h2", "yes", "yes", "yes", "no", "yes")
        self.assertEqual(v.fgm_code, "FGM.UNGROUNDED_HYPOTHESIS")

    def test_ungrounded_missing_precondition(self):
        v = F.check_structured_hypothesis("h3", "no", "yes", "yes", "yes", "yes")
        self.assertEqual(v.fgm_code, "FGM.UNGROUNDED_HYPOTHESIS")

    def test_proposer_decides(self):
        v = F.check_structured_hypothesis("h4", "yes", "yes", "yes", "yes", "no")
        self.assertEqual(v.fgm_code, "FGM.PROPOSER_DECIDES")

    def test_partial(self):
        v = F.check_structured_hypothesis("h5", "partial", "yes", "yes", "yes", "yes")
        self.assertEqual(v.fgm_code, "FGM.PARTIAL")

    def test_literal_invalid(self):
        v = F.check_structured_hypothesis("h6", "yes", "yes", "yes", "maybe", "yes")
        self.assertEqual(v.fgm_code, "FGM.INVALID_INPUT")


class TestVerifiableProbeTriad(unittest.TestCase):
    def test_triad_ok(self):
        v = F.check_verifiable_probe_triad("p1", "yes", "yes", "yes", "yes")
        self.assertEqual(v.fgm_code, "FGM.TRIAD_OK")

    def test_incomplete(self):
        v = F.check_verifiable_probe_triad("p2", "yes", "no", "yes", "yes")
        self.assertEqual(v.fgm_code, "FGM.PROBE_INCOMPLETE")

    def test_unverifiable_impersonation(self):
        v = F.check_verifiable_probe_triad("p3", "yes", "yes", "yes", "no")
        self.assertEqual(v.fgm_code, "FGM.UNVERIFIABLE_PROBE")

    def test_all_missing(self):
        v = F.check_verifiable_probe_triad("p4", "no", "no", "no", "yes")
        self.assertEqual(v.fgm_code, "FGM.PROBE_INCOMPLETE")


class TestTemporaryEvaluation(unittest.TestCase):
    def test_ok(self):
        v = F.check_temporary_evaluation("t1", "yes", "yes", "no")
        self.assertEqual(v.fgm_code, "FGM.TEMP_EVAL_OK")

    def test_premature_commit(self):
        v = F.check_temporary_evaluation("t2", "yes", "yes", "yes")
        self.assertEqual(v.fgm_code, "FGM.PREMATURE_COMMIT")

    def test_no_temp_eval(self):
        v = F.check_temporary_evaluation("t3", "no", "yes", "no")
        self.assertEqual(v.fgm_code, "FGM.NO_TEMP_EVAL")

    def test_no_compare(self):
        v = F.check_temporary_evaluation("t4", "yes", "no", "no")
        self.assertEqual(v.fgm_code, "FGM.NO_TEMP_EVAL")


class TestCommitmentGate(unittest.TestCase):
    def test_sound_commit(self):
        v = F.check_commitment_gate("g1", "yes", "yes", "yes", "yes", "no", "no")
        self.assertEqual(v.fgm_code, "FGM.SOUND_COMMIT")

    def test_unsound_commit_gain_but_fail_rate(self):
        v = F.check_commitment_gate("g2", "yes", "no", "yes", "yes", "no", "no")
        self.assertEqual(v.fgm_code, "FGM.UNSOUND_COMMIT")

    def test_unsound_commit_all_fail(self):
        v = F.check_commitment_gate("g3", "no", "no", "no", "yes", "no", "no")
        self.assertEqual(v.fgm_code, "FGM.UNSOUND_COMMIT")

    def test_reject_ok(self):
        v = F.check_commitment_gate("g4", "no", "no", "no", "no", "no", "no")
        self.assertEqual(v.fgm_code, "FGM.REJECT_OK")

    def test_no_refinement(self):
        v = F.check_commitment_gate("g5", "yes", "no", "yes", "no", "yes", "no")
        self.assertEqual(v.fgm_code, "FGM.NO_REFINEMENT")

    def test_refined_then_reject(self):
        v = F.check_commitment_gate("g6", "yes", "no", "yes", "no", "yes", "yes")
        self.assertEqual(v.fgm_code, "FGM.REJECT_OK")


class TestPostcommitMonitoring(unittest.TestCase):
    def test_ok(self):
        v = F.check_postcommit_monitoring("m1", "yes", "yes", "yes", "yes")
        self.assertEqual(v.fgm_code, "FGM.MONITOR_OK")

    def test_stale(self):
        v = F.check_postcommit_monitoring("m2", "yes", "no", "no", "yes")
        self.assertEqual(v.fgm_code, "FGM.STALE_HYPOTHESIS")

    def test_base_policy_erased(self):
        v = F.check_postcommit_monitoring("m3", "no", "yes", "yes", "no")
        self.assertEqual(v.fgm_code, "FGM.BASE_POLICY_ERASED")

    def test_over_threshold_removed(self):
        v = F.check_postcommit_monitoring("m4", "yes", "yes", "no", "yes")
        self.assertEqual(v.fgm_code, "FGM.MONITOR_OK")


class TestFourPiece(unittest.TestCase):
    def test_falsifiable(self):
        r = F.falsifiable_value_check()
        self.assertEqual(r["fgm_flag"], "FGM_VALUE_CONFIRMED")
        self.assertTrue(r["fgm_ok"])

    def test_negative_injection(self):
        r = F.negative_injection()
        self.assertEqual(r["fgm_flag"], "FGM_NEGATIVE_DETECTED")
        self.assertTrue(r["fgm_detected"])
        self.assertIn("FGM.INVALID_INPUT", r["fgm_codes"])

    def test_positive_control(self):
        r = F.positive_control()
        self.assertEqual(r["fgm_flag"], "FGM_POSITIVE_OK")
        self.assertTrue(r["fgm_ok"])

    def test_live_regression(self):
        r = F.live_regression()
        self.assertEqual(r["fgm_flag"], "FGM_GREEN")
        self.assertEqual(r["fgm_n"], 6)
        self.assertEqual(r["fgm_passed"], 6)
        self.assertNotIn("all_passed", r)

    def test_boundary_fields(self):
        r = F.live_regression()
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
