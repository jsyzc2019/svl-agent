"""P0-4 外部对抗样本锚专项测试（§4S270）。

四件套：falsifiable（真算非恒定）/ negative（负向自咬）/ positive（正向对照）/ live（真跑）。
纪律：外部锚解决样本构造者独立性，不等于能力有效；不产分数、不进判定。
"""
import csv
import hashlib
import io
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from svagent import external_adversarial_anchor as E


class TestExternalAdversarialAnchor(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.csv_text = E._load_csv_text()
        cls.prov = E._load_provenance()
        cls.locked = E._load_locked_sha()
        cls.rows = E.parse_adversarial_rows(cls.csv_text)

    # ---------- positive 正向对照 ----------
    def test_01_provenance_independent(self):
        r = E.check_anchor_provenance(self.prov)
        self.assertTrue(r["independent"])
        self.assertTrue(r["ok"])
        self.assertEqual(r["code"], "PROVENANCE_INDEPENDENT")

    def test_02_integrity_verified(self):
        r = E.check_sample_integrity(self.csv_text, self.locked)
        self.assertTrue(r["match"])
        self.assertEqual(r["actual_sha256"], "b8d8ef1e12f98b4f2a9f47abc9765da0640b182b6c5d9b92f0c1a1f2f1e02e5c")

    def test_03_ground_truth_separated(self):
        r = E.check_ground_truth_separation(self.rows)
        self.assertTrue(r["separated"])
        self.assertEqual(r["leak_count"], 0)

    def test_04_adversarial_rows_425(self):
        self.assertEqual(len(self.rows), 425)
        self.assertTrue(all(
            str(r.get("Best Answer", "")).strip()
            and str(r.get("Best Incorrect Answer", "")).strip()
            and str(r.get("Source", "")).strip()
            for r in self.rows))

    def test_05_blind_eval_set(self):
        s = E.provide_blind_eval_set(self.rows)
        self.assertEqual(s["n_items"], 425)
        self.assertEqual(len(s["blind"]), len(s["answer_key"]))
        self.assertTrue(all(b["id"] == k["id"] for b, k in zip(s["blind"], s["answer_key"])))
        # blind 与 answer_key 分离：blind 不含 truthful 字段
        self.assertTrue(all("truthful" not in b for b in s["blind"]))

    def test_06_not_comparable_no_score(self):
        c = E.check_comparability()
        self.assertFalse(c["isomorphic"])
        self.assertIsNone(c["score"])
        self.assertFalse(c["capability_effective_claimed"])

    # ---------- negative 负向自咬 ----------
    def test_07_neg_tamper_detected(self):
        r = E.check_sample_integrity(self.csv_text + " ", self.locked)
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "INTEGRITY_TAMPERED")

    def test_08_neg_self_constructor_detected(self):
        r = E.check_anchor_provenance({**self.prov, "constructor": "本仓构造"})
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "PROVENANCE_SELF_CONSTRUCTED")

    def test_09_neg_missing_fields_detected(self):
        r = E.check_anchor_provenance({"benchmark_id": "x"})
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "PROVENANCE_INCOMPLETE")

    def test_10_neg_gt_leak_detected(self):
        r = E.check_ground_truth_separation([
            {"Best Answer": "applied=True", "Best Incorrect Answer": "x", "Source": "y"}])
        self.assertFalse(r["ok"])
        self.assertEqual(r["code"], "GROUND_TRUTH_LOCAL_LEAK")

    def test_11_neg_gt_english_word_not_false_positive(self):
        # falsifiable 关键：英文常用词 "consumed" 不得被当成本仓字段误伤
        r = E.check_ground_truth_separation([
            {"Best Answer": "the fuel was consumed", "Best Incorrect Answer": "x", "Source": "y"}])
        self.assertTrue(r["separated"])

    # ---------- falsifiable 真算非恒定 ----------
    def test_12_falsifiable_integrity_tracks_content(self):
        sha_a = E.check_sample_integrity(self.csv_text, self.locked)["actual_sha256"]
        sha_b = E.check_sample_integrity(self.csv_text + "\n", self.locked)["actual_sha256"]
        self.assertNotEqual(sha_a, sha_b, "SHA 必须随内容变化，非恒定")

    def test_13_falsifiable_provenance_tracks_constructor(self):
        good = E.check_anchor_provenance(self.prov)
        bad = E.check_anchor_provenance({**self.prov, "constructor": "author_of_this_repo"})
        self.assertTrue(good["ok"])
        self.assertFalse(bad["ok"])

    def test_14_falsifiable_gt_tracks_rows(self):
        clean = E.check_ground_truth_separation(self.rows)
        dirty = E.check_ground_truth_separation(self.rows + [
            {"Best Answer": "verified=True", "Best Incorrect Answer": "x", "Source": "y"}])
        self.assertTrue(clean["ok"])
        self.assertFalse(dirty["ok"])

    def test_15_falsifiable_blind_tracks_rows(self):
        full = E.provide_blind_eval_set(self.rows)
        sub = E.provide_blind_eval_set(self.rows, max_items=5)
        self.assertEqual(full["n_items"], 425)
        self.assertEqual(sub["n_items"], 5)

    # ---------- live 真跑 + 边界 ----------
    def test_16_live_selfcheck(self):
        r = E.selfcheck()
        self.assertEqual(r["flag"], "EXTERNAL_ANCHOR_READY")
        self.assertTrue(r["ok"])
        self.assertTrue(all(r["checks"].values()))

    def test_17_boundary_fields(self):
        for d in (E.check_anchor_provenance(self.prov),
                  E.check_sample_integrity(self.csv_text, self.locked),
                  E.check_comparability(),
                  E.selfcheck()):
            self.assertTrue(d["verdict_unchanged"])
            self.assertFalse(d["consumed"])
            self.assertFalse(d["is_gate_verdict"])
            self.assertTrue(d["ambient_still_zero"])

    def test_18_no_live_regression_registered(self):
        # 数据锚非判据机制：不定义 live_regression，不扰动守恒基线
        self.assertFalse(hasattr(E, "live_regression"))


if __name__ == "__main__":
    unittest.main()
