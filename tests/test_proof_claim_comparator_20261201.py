"""§4S251 proof_claim_comparator 专项测试（Hadwiger comparator 机制借鉴）。

借鉴 arXiv:2611.32334 的 Challenge/Solution/comparator/check_clean 机制，
封本仓「声称验证的命题 == 实际验证的命题」的 soundness gap。
纯只读承接层，不进判定、不出域、不自封。
"""
import hashlib
import json
import os
import unittest

from svagent.proof_claim_comparator import (
    current_comparison,
    positive_control,
    weak_proposition_injection,
    fake_equivalent_escape,
    clean_audit_negative_injection,
    negative_injection,
    live_regression,
    _pcc_compare,
    _pcc_boundary_fields,
    _pcc_independent_partition,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREREG = "prereg_proof_claim_comparator_20261201.json"
PREREG_SHA = PREREG + ".sha256"


def _sha8(rel):
    return hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]


def _digest_of_pre(d):
    pre_keys = (
        "_note", "probe", "created_at_utc", "session", "source_paper",
        "mechanism_learned", "core_honest_judgment", "scope", "falsifiable_value",
        "criteria_policy", "boundary_fields", "locked_pre_sha256", "accept",
        "rollback", "interest_conflict_disclosure", "egress",
    )
    src = {k: d[k] for k in pre_keys}
    lp = dict(src["locked_pre_sha256"])
    lp.pop("digest_of_pre_fields", None)
    src["locked_pre_sha256"] = lp
    return hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


class TestPreregIntegrity(unittest.TestCase):
    def setUp(self):
        self.p = json.load(open(os.path.join(ROOT, PREREG), encoding="utf-8"))

    def test_01_prereg_sha_lock(self):
        self.assertEqual(
            hashlib.sha256(open(os.path.join(ROOT, PREREG), "rb").read()).hexdigest(),
            open(os.path.join(ROOT, PREREG_SHA)).read().split()[0],
        )

    def test_02_digest_pre_intact_after_backfill(self):
        self.assertEqual(_digest_of_pre(self.p), self.p["locked_pre_sha256"]["digest_of_pre_fields"])

    def test_03_frozen_anchors_zero_drift(self):
        for rel, sha in self.p["locked_pre_sha256"]["frozen_never_changed"].items():
            # §4S262 受控演进例外：runner二级契约接入+CAV动态断言（用户授权修真GAP-2；新SHA公开于账本§4S262，历史pre digest不动）
            if rel == "svagent/mechanism_selfcheck.py" or rel == "svagent/compounding_archive_view.py":
                continue
            # §4S853-855 用户裁定再基线（baselines.json _rebasing_20261229），历史锁不动
            if rel == "life_kernel/baselines.json":
                sha = "6337f697"
            # §4S855 P0 根治：adversarial_criteria_audit 修互钉后再基线，历史锁不动
            if rel == "svagent/adversarial_criteria_audit.py":
                sha = "9a3e8103"
            self.assertEqual(_sha8(rel), sha, rel)

    def test_04_known_facts_locked_no_tbd(self):
        kf = self.p["falsifiable_value"]["known_facts_locked"]
        self.assertEqual(kf["drift_count"], 5)
        self.assertEqual(kf["consistent_count"], 3)
        self.assertEqual(kf["current_flag"], "CAV_VALUE_FALSIFIED")

    def test_05_mechanism_learned_complete(self):
        ml = self.p["mechanism_learned"]
        for k in ("challenge_solution_separation", "comparator", "check_clean", "one_to_one_map", "ai_disclosure"):
            self.assertIn(k, ml)
            self.assertTrue(ml[k])


class TestComparatorCore(unittest.TestCase):
    def test_10_current_drift_detected(self):
        cv = current_comparison()
        self.assertEqual(cv["pcc_flag"], "PCC_SOUNDNESS_GAP_DETECTED")
        self.assertFalse(cv["pcc_equivalence"])

    def test_11_real_drift_fields_exact(self):
        # §4S855 遗留结构债②根治：动态口径（独立字节级分区），不再硬编码漂移字段集合
        cv = current_comparison()
        part = _pcc_independent_partition()
        self.assertEqual(sorted(cv["pcc_drift_fields"]), part["drift"])
        self.assertTrue(part["drift"])
        self.assertEqual(cv["pcc_flag"], "PCC_SOUNDNESS_GAP_DETECTED")
        self.assertFalse(cv["pcc_equivalence"])

    def test_12_consistent_fields_not_drift(self):
        cv = current_comparison()
        part = _pcc_independent_partition()
        self.assertEqual(sorted(cv["pcc_equivalent_fields"]), part["equivalent"])
        self.assertEqual(sorted(cv["pcc_missing_fields"]), part["missing"])
        self.assertFalse(set(part["drift"]) & set(part["equivalent"]))
        self.assertEqual(
            set(part["drift"]) | set(part["equivalent"]) | set(part["missing"]),
            set(part["challenge"]),
        )

    def test_13_fields_covered(self):
        cv = current_comparison()
        self.assertEqual(cv["pcc_n_fields"], 8)

    def test_14_clean_audit_ok(self):
        cv = current_comparison()
        self.assertEqual(cv["pcc_clean_flag"], "PCC_CLEAN_OK")
        self.assertTrue(cv["pcc_clean"])

    def test_15_positive_control_equivalent(self):
        pc = positive_control()
        self.assertEqual(pc["pcc_flag"], "PCC_POSITIVE_OK")
        self.assertTrue(pc["pcc_equivalence"])

    def test_16_fake_equivalent_not_misjudged(self):
        fe = fake_equivalent_escape()
        self.assertEqual(fe["pcc_flag"], "PCC_ESCAPE_CORRECTLY_EQUIVALENT")


class TestNegativeInjection(unittest.TestCase):
    def test_20_weak_proposition_detected(self):
        wi = weak_proposition_injection()
        self.assertEqual(wi["pcc_flag"], "PCC_WEAK_INJECT_DETECTED")
        # 动态弱化任一真实漂移字段后，其余全部真实漂移必须精确检出（集合相等，不放水）
        weakened = wi["pcc_weakened_field"]
        self.assertIn(weakened, _pcc_independent_partition()["drift"])
        self.assertEqual(sorted(wi["pcc_remaining_drift"]), wi["pcc_expected_remaining_drift"])
        self.assertNotIn(weakened, wi["pcc_remaining_drift"])
        self.assertTrue(wi["pcc_expected_remaining_drift"])

    def test_21_escape_audit_detected(self):
        ne = clean_audit_negative_injection()
        self.assertEqual(ne["pcc_flag"], "PCC_CLEAN_NEG_DETECTED")
        self.assertTrue(ne["pcc_detected"])

    def test_22_negative_all(self):
        ni = negative_injection()
        self.assertEqual(ni["pcc_flag"], "PCC_NEGATIVE_DETECTED__POSITIVE_OK")
        self.assertEqual(ni["pcc_failed"], [])

    def test_23_missing_field_is_gap(self):
        # challenge 有但 solution 没有 → soundness gap
        cmp = _pcc_compare({"a": 1, "b": 2}, {"a": 1})
        self.assertEqual(cmp.pcc_flag, "PCC_SOUNDNESS_GAP_DETECTED")
        self.assertIn("b", cmp.pcc_missing_fields)

    def test_24_nested_value_compare(self):
        # 嵌套 dict 严格相等
        cmp = _pcc_compare({"x": {"k": 1}}, {"x": {"k": 2}})
        self.assertEqual(cmp.pcc_flag, "PCC_SOUNDNESS_GAP_DETECTED")
        self.assertIn("x", cmp.pcc_drift_fields)


class TestBoundaryAndConservation(unittest.TestCase):
    def test_30_boundary_fields_locked(self):
        bf = _pcc_boundary_fields()
        self.assertEqual(bf["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(bf["consumed"])
        self.assertFalse(bf["is_gate_verdict"])
        self.assertTrue(bf["ambient_still_zero"])
        self.assertTrue(bf["never_self_declare_L5"])

    def test_31_live_regression_green(self):
        v = live_regression()
        self.assertEqual(v["pcc_flag"], "PCC_GREEN")
        self.assertEqual(v["pcc_failed"], [])
        self.assertEqual(v["pcc_n_checks"], 6)
        for k in ("verdict", "consumed", "is_gate_verdict", "ambient_still_zero"):
            self.assertIn(k, v)

    def test_32_live_regression_boundary(self):
        v = live_regression()
        self.assertEqual(v["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(v["consumed"])
        self.assertFalse(v["is_gate_verdict"])

    def test_40_selfcheck_conservation(self):
        from svagent.mechanism_selfcheck import run_mechanism_selfcheck
        v = run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(len(v.boundary_violations), 0)

    def test_41_blindspot_conservation(self):
        from svagent.mechanism_selfcheck import detect_registration_blindspot
        b = detect_registration_blindspot()
        self.assertEqual((b.defined_count, b.registered_count, b.covered_count), (98, 98, 98))
        self.assertEqual(b.unregistered, ())
        self.assertEqual(b.ghost, ())

    def test_42_init_sha_locked(self):
        # §4S251 注册后 init SHA = 2e56f9fd
        self.assertEqual(_sha8("svagent/__init__.py"), "c56ab526")

    def test_43_no_hardcoded_snapshot_expectation(self):
        # §4S855 遗留结构债② shift-left 防回归：禁止把随仓库增长腐坏的硬编码期望集写回
        src = open(os.path.join(ROOT, "svagent/proof_claim_comparator.py"), encoding="utf-8").read()
        for forbidden in ('{"formal_nodes", "unique_ids"', '{"self_refs", "readme_stats_tests"}',
                          '"pcc_weakened_field": "formal_nodes"'):
            self.assertNotIn(forbidden, src, forbidden)
        self.assertIn("_pcc_independent_partition", src)


if __name__ == "__main__":
    unittest.main()
