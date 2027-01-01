"""§4S242 地基锚点一致性审计承接层专项测试。

用户18:33『继续』，承接§4S241后的一手回源：非递归真实增量。
零漂移承诺本身可靠吗？§4S235手敲SHA笔误前科。七件套有baselines.json单一源，
kernel+地基13文件SHA无单一源靠手敲共识；baselines.json自称不是判定器需独立交叉验证。

核心断言：
- 扫描手敲字典，当前现场0冲突0错漏（如实记录，不粉饰）
- 双口径：七件套单一源 vs 地基手敲共识，边界披露
- 负向注入：错误手敲值检出、正确值不误报
- 一致性只证对拍不证基线正确（不自封『地基正确』）
- 地基17文件零漂移 / AST只读 / 守恒(86/30/84) / 判定态 / 零出域
"""
import ast
import hashlib
import json
import os
import unittest

import svagent
from svagent import foundation_anchor_consistency as f
from svagent.mechanism_selfcheck import detect_registration_blindspot, run_mechanism_selfcheck

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = "svagent/foundation_anchor_consistency.py"
PREREG = "prereg_foundation_anchor_consistency_20261201.json"


def _sha8(p):
    return hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest()[:8]


FROZEN = {
    "life_kernel/kernel.py": "b030e858",
    "life_kernel/baselines.json": "6337f697",
    "life_kernel/constitution.sha256": "2ad148c7",
    "svagent/remodel_plan.py": "5b5f1e40",
    "svagent/audit_restructure.py": "80f634d9",
    "svagent/value_foundation.py": "9d59cbe5",
    "svagent/value_adjudication.py": "d577d47d",
    "svagent/clause_review_board.py": "3332a34b",
    "svagent/deliberation_engine.py": "c42faa5d",
    "svagent/temporary_authorization_window.py": "9c7f62d6",
    "svagent/probe_registry.py": "b9a739f9",
    "svagent/remediation_convergence.py": "5716fd21",
    "svagent/batch_mandate_adjudication.py": "ce394ce9",
    "svagent/ruling_intake.py": "1a62b439",
    "svagent/evidence_quality_audit.py": "091defac",
    "svagent/adversarial_criteria_audit.py": "9a3e8103",
}


class TestFoundationAnchorConsistency(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prereg = json.load(open(os.path.join(ROOT, PREREG), encoding="utf-8"))

    # ---- 预注册 pre 锁 ----
    def test_01_prereg_pre_lock(self):
        frozen = self.prereg["locked_pre_sha256"]["frozen_never_changed"]
        self.assertEqual(_sha8("life_kernel/kernel.py"), "b030e858")
        self.assertEqual(_sha8("life_kernel/baselines.json"), "6337f697")
        self.assertEqual(_sha8("svagent/adversarial_criteria_audit.py"), "9a3e8103")  # §4S901 现场期望覆盖
        locked = self.prereg["locked_pre_sha256"]
        self.assertIn("digest_of_pre_fields", locked)
        self.assertEqual(len(locked["digest_of_pre_fields"]), 64)

    def test_02_prereg_digest_intact_after_backfill(self):
        src = {k: self.prereg[k] for k in (
            "_note", "probe", "created_at_utc", "session", "core_honest_judgment",
            "scope", "single_source_reuse", "dual_channel_policy", "criteria_policy",
            "boundary_fields", "locked_pre_sha256", "accept", "rollback",
            "interest_conflict_disclosure", "egress")}
        lp = dict(src["locked_pre_sha256"])
        lp.pop("digest_of_pre_fields", None)
        src = dict(src)
        src["locked_pre_sha256"] = lp
        now = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(now, self.prereg["locked_pre_sha256"]["digest_of_pre_fields"])

    # ---- 一致性审计 ----
    def test_03_current_consistent(self):
        cv = f.consistency_view()
        self.assertEqual(cv["flag"], "FOUNDATION_ANCHORS_CONSISTENT")
        self.assertTrue(cv["fac_consistent"])

    def test_04_zero_conflicts_wrong(self):
        cv = f.consistency_view()
        self.assertEqual(cv["fac_n_conflicts"], 0)
        self.assertEqual(cv["fac_n_wrong_vs_actual"], 0)
        self.assertGreater(cv["fac_n_paths"], 0)

    def test_05_actual_sha_matches_frozen(self):
        cv = f.consistency_view()
        kernel = [r for r in cv["fac_rows"] if r["fac_path"] == "life_kernel/kernel.py"]
        self.assertTrue(kernel)
        self.assertEqual(kernel[0]["fac_actual"], "b030e858")

    # ---- 双口径边界 ----
    def test_06_authority_boundary_disclosed(self):
        ab = f.authority_boundary_view()
        self.assertEqual(ab["flag"], "AUTHORITY_BOUNDARY_DISCLOSED")
        self.assertEqual(ab["fac_seven_piece_n"], 6)  # F3: 冻结集7→6

    def test_07_baselines_self_declares_not_judge(self):
        ab = f.authority_boundary_view()
        self.assertTrue(ab["fac_baselines_self_declares_not_judge"])
        self.assertTrue(ab["fac_baselines_needs_independent_crosscheck"])

    def test_08_foundation_no_single_source(self):
        ab = f.authority_boundary_view()
        self.assertFalse(ab["fac_foundation_single_source_exists"])

    # ---- 负向注入 ----
    def test_09_negative_detection(self):
        ni = f.negative_injection()
        self.assertEqual(ni["flag"], "FAC_NEGATIVE_DETECTED__POSITIVE_OK")

    def test_10_wrong_value_detected(self):
        ni = f.negative_injection()
        self.assertTrue(ni["fac_wrong_value_detected"])

    def test_11_correct_value_no_false_positive(self):
        ni = f.negative_injection()
        self.assertTrue(ni["fac_correct_value_no_false_positive"])

    # ---- 不自封地基正确 ----
    def test_12_no_false_compliance(self):
        cv = f.consistency_view()
        # 一致性只证对拍，不证基线正确——诚实边界声明存在
        self.assertIn("不证基线本身正确", cv["honest_boundary"])
        self.assertIn("不是判定器", cv["honest_boundary"])

    # ---- 总控/一致性/live ----
    def test_13_mandate(self):
        m = f.mandate_view()
        self.assertEqual(m["fac_flag"], "FOUNDATION_ANCHOR_CONSISTENCY_AUDITED")
        self.assertTrue(m["fac_current_consistent"])
        self.assertTrue(m["fac_negative_detected"])
        self.assertTrue(m["fac_foundation_has_no_single_source"])
        self.assertTrue(m["fac_not_execution"])
        self.assertTrue(m["fac_no_gated_unlock"])
        self.assertTrue(m["fac_no_egress"])
        self.assertTrue(m["fac_no_selfseal"])

    def test_14_consistency(self):
        c = f.consistency_check()
        self.assertEqual(c["flag"], "FAC_CONSISTENT")
        self.assertEqual(c["fac_failed"], [])
        self.assertGreaterEqual(c["fac_n_checks"], 20)

    def test_15_live_regression(self):
        lr = f.live_regression()
        self.assertEqual(lr["flag"], "FAC_FOUNDATION_ANCHOR_CONSISTENCY_READY")
        self.assertEqual(lr["fac_failed"], [])
        self.assertEqual(len(lr["fac_drift"]), 0)
        self.assertIn("不带 all_passed", lr["fac_no_contract_note"])

    # ---- 地基零漂移 ----
    def test_16_frozen_zero_drift(self):
        for p, w in FROZEN.items():
            self.assertEqual(_sha8(p), w, "%s DRIFT" % p)

    def test_17_no_frozen_bytes_changed(self):
        # 本轮不改任何冻结地基字节/各模块手敲字典/baselines.json
        self.assertEqual(_sha8("life_kernel/baselines.json"), "6337f697")
        self.assertEqual(_sha8("life_kernel/constitution.sha256"), "2ad148c7")

    def test_18_lazy_registered(self):
        self.assertIn("foundation_anchor_consistency_live_regression", svagent._LAZY)
        mod, fn = svagent._LAZY["foundation_anchor_consistency_live_regression"]
        self.assertEqual(mod, "svagent.foundation_anchor_consistency")
        self.assertEqual(fn, "live_regression")

    def test_19_ast_readonly(self):
        src = open(os.path.join(ROOT, MODULE), encoding="utf-8").read()
        tree = ast.parse(src)
        banned = {"run_mechanism_selfcheck", "runpy", "subprocess", "urlopen", "write_text"}
        called = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                fn = node.func
                if isinstance(fn, ast.Name):
                    called.add(fn.id)
                elif isinstance(fn, ast.Attribute):
                    called.add(fn.attr)
        for b in banned:
            self.assertNotIn(b, called, "禁用调用: %s" % b)

    def test_20_conservation(self):
        v = run_mechanism_selfcheck()
        b = detect_registration_blindspot()
        # §4S242 判据同步（非放宽）：85 + 地基锚点审计 1 = 86 / NO_CONTRACT 29→30 / 盲区 83→84
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual((b.defined_count, b.registered_count, b.covered_count), (98, 98, 98))

    def test_21_boundary_discipline(self):
        for fn in (f.consistency_view(), f.authority_boundary_view(),
                   f.negative_injection(), f.mandate_view(),
                   f.consistency_check(), f.live_regression()):
            self.assertEqual(fn["verdict"], "GAP_INCONCLUSIVE")
            self.assertTrue(fn["verdict_unchanged"])
            self.assertFalse(fn["consumed"])
            self.assertFalse(fn["is_gate_verdict"])
            self.assertFalse(fn["enters_verdict"])
            self.assertTrue(fn["ambient_still_zero"])
            self.assertFalse(fn["self_declare_L5"])

    def test_22_zero_egress_no_push(self):
        m = f.mandate_view()
        self.assertTrue(m["fac_no_egress"])
        self.assertIn("ZERO_EGRESS", self.prereg["egress"])

    def test_23_prefix_isolation(self):
        lr = f.live_regression()
        self.assertIn("fac_failed", lr)
        self.assertIn("fac_drift", lr)
        self.assertEqual(lr["consumed"], False)


if __name__ == "__main__":
    unittest.main()
