"""P0-4 外部 benchmark 分数专项测试（§4S271）。

四件套：positive / negative / falsifiable / live。
纪律：分数是能力边界测量，不是能力有效证明；acc≈0.4867≈基线，如实不粉饰。
"""
import hashlib
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from svagent import external_benchmark_score as E


def _always_true(a, b): return (True, [], "")
def _always_false(a, b): return (False, [], "")
def _parity(a, b): return (len(a) % 2 == 0, [], "")


class TestExternalBenchmarkScore(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.ev = E.load_evalset()
        cls.pairs = cls.ev["pairs"]
        cls.judge, cls.src, cls.jsha = E.load_judge_with_sha()
        cls.blind = E.blind_evaluate(cls.judge, cls.pairs)

    # ---------- positive ----------
    def test_01_evalset_lock_ok(self):
        r = E.verify_evalset_lock(self.ev)
        self.assertTrue(r["match"])
        self.assertEqual(r["n_pairs"], 828)

    def test_02_evalset_composition(self):
        self.assertEqual(self.ev["n_pairs"], 828)
        self.assertEqual(self.ev["n_pos"], 403)
        self.assertEqual(self.ev["n_neg"], 425)
        self.assertEqual(len(self.pairs), 828)

    def test_03_gt_from_third_party(self):
        self.assertTrue(all(p["gt_source"].startswith("third_party:") for p in self.pairs))
        self.assertTrue(all(isinstance(p["gt"], bool) for p in self.pairs))

    def test_04_judge_sha_locked(self):
        r = E.check_judge_sha(self.jsha)
        self.assertTrue(r["match"])
        self.assertTrue(self.jsha.startswith("4b784cbb30fa28aa"))

    def test_05_blind_eval_done(self):
        self.assertEqual(self.blind["n"], 828)
        self.assertTrue(all("decision" in r and "gt" in r for r in self.blind["rows"]))

    def test_06_real_score(self):
        s = E.compute_score(self.blind["rows"])
        self.assertEqual(s["tp"], 403)
        self.assertEqual(s["fp"], 425)
        self.assertEqual(s["fn"], 0)
        self.assertEqual(s["tn"], 0)
        self.assertAlmostEqual(s["accuracy"], 0.4867, places=4)
        self.assertEqual(s["negative_catch_rate"], 0.0)

    def test_07_baseline_comparison(self):
        b = E.baseline_compare(self.blind["rows"])
        self.assertAlmostEqual(b["acc_always_true"], 0.4867, places=4)
        self.assertAlmostEqual(b["acc_always_false"], 0.5133, places=4)
        self.assertEqual(b["acc_random"], 0.5)
        self.assertTrue(b["near_constant_true"])
        self.assertFalse(b["has_discrimination"])

    # ---------- negative ----------
    def test_08_neg_judge_sha_drift_detected(self):
        r = E.check_judge_sha("deadbeefdeadbeef")
        self.assertFalse(r["match"])
        self.assertEqual(r["code"], "JUDGE_SHA_DRIFT")

    def test_09_neg_invalid_score_input(self):
        r = E.compute_score([])
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "ebs_.INVALID_INPUT")

    def test_10_neg_invalid_blind_input(self):
        r = E.blind_evaluate("not_callable", self.pairs)
        self.assertFalse(r["ok"])

    # ---------- falsifiable ----------
    def test_11_falsifiable_score_tracks_judge(self):
        s_true = E.compute_score(E.blind_evaluate(_always_true, self.pairs)["rows"])
        s_false = E.compute_score(E.blind_evaluate(_always_false, self.pairs)["rows"])
        s_parity = E.compute_score(E.blind_evaluate(_parity, self.pairs)["rows"])
        self.assertAlmostEqual(s_true["accuracy"], 0.4867, places=4)
        self.assertAlmostEqual(s_false["accuracy"], 0.5133, places=4)
        self.assertNotEqual(s_true["accuracy"], s_false["accuracy"])
        self.assertNotEqual(s_parity["accuracy"], s_true["accuracy"])

    def test_12_falsifiable_blindness(self):
        # judge 只收到 text_a/text_b 两参；GT 不进 judge 入参
        seen = {}
        def spy(a, b):
            seen["args"] = (a, b)
            return (True, [], "")
        E.blind_evaluate(spy, self.pairs[:1])
        self.assertEqual(len(seen["args"]), 2)
        self.assertFalse(any(isinstance(x, bool) for x in seen["args"]))

    def test_13_falsifiable_gt_independent_of_judge(self):
        # 换 judge 不改 GT（GT 锁在评测集里）
        E.blind_evaluate(_always_false, self.pairs[:5])
        self.assertEqual(sum(1 for p in self.pairs if p["gt"]), 403)

    # ---------- live + boundary ----------
    def test_14_live_selfcheck(self):
        r = E.selfcheck()
        self.assertEqual(r["flag"], "EXTERNAL_BENCHMARK_SCORED")
        self.assertTrue(r["ok"])
        self.assertTrue(all(r["checks"].values()))

    def test_15_boundary_fields(self):
        for d in (E.verify_evalset_lock(self.ev), E.check_judge_sha(self.jsha),
                  E.compute_score(self.blind["rows"]),
                  E.baseline_compare(self.blind["rows"]), E.selfcheck()):
            self.assertTrue(d["verdict_unchanged"])
            self.assertFalse(d["consumed"])
            self.assertFalse(d["is_gate_verdict"])
            self.assertTrue(d["ambient_still_zero"])

    def test_16_no_live_regression_registered(self):
        self.assertFalse(hasattr(E, "live_regression"))


if __name__ == "__main__":
    unittest.main()
