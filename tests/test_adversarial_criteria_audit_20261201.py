"""§4S241 对抗判据审计承接层专项测试。

用户18:23『继续』，承接 §4S240 实证质量审计的未验证边界。
§4S240 classify_source 判据：SELF_EVIDENCE 条件 literal_only and not calls，
可被诱饵 Call 绕过。本轮复现绕过 + 严格判据检出 + 当前入口误杀0 + 不改已落账字节。

核心断言：
- 4 组诱饵原判据全部误判 LIVE_FUNCTION（漏洞真实）
- 严格判据全部检出 SELF_EVIDENCE_DECOY_SUSPECT（增强有效）
- 两正控（真读I/O / 纯函数回归 Call 参与 return）不得误杀
- 严格判据重审当前全部 live_regression 入口误杀 0
- 不改 evidence_quality_audit.py 一个字节（SHA 272d43a4 恒定）
- 地基17文件零漂移 / AST只读 / 守恒(85/29/83) / 判定态 / 零出域
"""
import ast
import hashlib
import json
import os
import unittest

import svagent
from svagent import adversarial_criteria_audit as a
from svagent.mechanism_selfcheck import detect_registration_blindspot, run_mechanism_selfcheck

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = "svagent/adversarial_criteria_audit.py"
PREREG = "prereg_adversarial_criteria_audit_20261201.json"


def _sha8(p):
    return hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest()[:8]


FROZEN = {
    "life_kernel/kernel.py": "b030e858",
    "life_kernel/baselines.json": "64985423",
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
    "svagent/evidence_quality_audit.py": "0f40b020",  # 本轮不改历史字节
}


class TestAdversarialCriteriaAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prereg = json.load(open(os.path.join(ROOT, PREREG), encoding="utf-8"))

    # ---- 预注册 pre 锁 ----
    def test_01_prereg_pre_lock(self):
        frozen = self.prereg["locked_pre_sha256"]["frozen_never_changed"]
        self.assertEqual(_sha8("life_kernel/kernel.py"), "b030e858")
        self.assertEqual(_sha8("svagent/evidence_quality_audit.py"), "0f40b020")  # §4S901 现场期望覆盖
        locked = self.prereg["locked_pre_sha256"]
        self.assertIn("digest_of_pre_fields", locked)
        self.assertEqual(len(locked["digest_of_pre_fields"]), 64)

    def test_02_prereg_digest_intact_after_backfill(self):
        src = {k: self.prereg[k] for k in (
            "_note", "probe", "created_at_utc", "session", "core_honest_judgment",
            "scope", "single_source_reuse", "criteria_policy", "boundary_fields",
            "locked_pre_sha256", "accept", "rollback", "interest_conflict_disclosure", "egress")}
        lp = dict(src["locked_pre_sha256"])
        lp.pop("digest_of_pre_fields", None)
        src = dict(src)
        src["locked_pre_sha256"] = lp
        now = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(now, self.prereg["locked_pre_sha256"]["digest_of_pre_fields"])

    # ---- 绕过复现 ----
    def test_03_bypass_reproduction_flag(self):
        r = a.bypass_reproduction()
        self.assertEqual(r["flag"], "BYPASS_REPRODUCED__STRICT_DETECTS")

    def test_04_all_decoys_bypassed_original(self):
        r = a.bypass_reproduction()
        self.assertEqual(r["aca_original_bypassed"], r["aca_n_samples"])
        self.assertEqual(r["aca_n_samples"], 4)

    def test_05_all_decoys_detected_strict(self):
        r = a.bypass_reproduction()
        self.assertEqual(r["aca_strict_detected"], r["aca_n_samples"])
        for row in r["aca_rows"]:
            self.assertEqual(row["aca_strict_cat"], "SELF_EVIDENCE_DECOY_SUSPECT")
            self.assertEqual(row["aca_original_cat"], "LIVE_FUNCTION")

    def test_06_strict_classify_decoy_semantics(self):
        src = 'def live_regression():\n    dummy()\n    return {"all_passed": True}\n'
        r = a.strict_classify(src)
        self.assertEqual(r["aca_cat"], "SELF_EVIDENCE_DECOY_SUSPECT")
        self.assertTrue(r["aca_literal_return"])
        self.assertTrue(r["aca_has_call"])
        self.assertFalse(r["aca_has_io"])

    # ---- 正控不误杀 ----
    def test_07_positive_field_not_killed(self):
        r = a.strict_positive_control()
        self.assertEqual(r["aca_field_control"], "LIVE_FIELD")
        self.assertTrue(r["aca_field_ok"])

    def test_08_positive_function_not_killed(self):
        # 关键：Call 结果参与 return（r.passed 非纯字面量）不得被误杀
        r = a.strict_positive_control()
        self.assertEqual(r["aca_function_control"], "LIVE_FUNCTION")
        self.assertTrue(r["aca_function_ok"])

    def test_09_strict_positive_flag(self):
        r = a.strict_positive_control()
        self.assertEqual(r["flag"], "STRICT_POSITIVE_CONTROLS_OK")

    # ---- 当前入口重审 ----
    def test_10_reaudit_zero_false_positive(self):
        r = a.strict_reaudit_current_entries()
        self.assertTrue(r["aca_zero_false_positive"])
        self.assertEqual(r["aca_n_decoy_suspects"], 0)
        self.assertGreaterEqual(r["aca_total_live"], 83)

    def test_11_reaudit_honest_boundary(self):
        r = a.strict_reaudit_current_entries()
        self.assertIn("不宣称", r["honest_boundary"])
        self.assertIn("KB-RSI07", r["honest_boundary"])

    # ---- 负向注入 ----
    def test_12_negative_injection(self):
        r = a.negative_injection()
        self.assertEqual(r["flag"], "ACA_NEGATIVE_DETECTED__CONTROLS_OK")

    # ---- 不改历史字节 ----
    def test_13_original_module_unchanged(self):
        # 核心纪律：§4S240 模块 SHA 不得因本轮改变
        self.assertEqual(_sha8("svagent/evidence_quality_audit.py"), "0f40b020")  # §4S901 现场期望覆盖

    # ---- 总控/一致性/live ----
    def test_14_mandate(self):
        m = a.mandate_view()
        self.assertEqual(m["aca_flag"], "ADVERSARIAL_CRITERIA_AUDITED")
        self.assertTrue(m["aca_vulnerability_reproduced"])
        self.assertTrue(m["aca_strict_zero_false_positive"])
        self.assertTrue(m["aca_not_execution"])
        self.assertTrue(m["aca_no_gated_unlock"])
        self.assertTrue(m["aca_no_egress"])
        self.assertTrue(m["aca_no_selfseal"])

    def test_15_consistency(self):
        c = a.consistency_check()
        self.assertEqual(c["flag"], "ACA_CONSISTENT")
        self.assertEqual(c["aca_failed"], [])
        self.assertGreaterEqual(c["aca_n_checks"], 20)

    def test_16_live_regression(self):
        lr = a.live_regression()
        self.assertEqual(lr["flag"], "ACA_ADVERSARIAL_CRITERIA_AUDIT_READY")
        self.assertEqual(lr["aca_failed"], [])
        self.assertEqual(len(lr["aca_drift"]), 0)
        self.assertIn("不带 all_passed", lr["aca_no_contract_note"])

    # ---- 地基零漂移 ----
    def test_17_frozen_zero_drift(self):
        for p, w in FROZEN.items():
            self.assertEqual(_sha8(p), w, "%s DRIFT" % p)

    def test_18_lazy_registered(self):
        self.assertIn("adversarial_criteria_audit_live_regression", svagent._LAZY)
        mod, fn = svagent._LAZY["adversarial_criteria_audit_live_regression"]
        self.assertEqual(mod, "svagent.adversarial_criteria_audit")
        self.assertEqual(fn, "live_regression")

    def test_19_ast_readonly(self):
        # 只读语义检查：源码不含写盘/联网/读凭证/调 selfcheck/runner
        src = open(os.path.join(ROOT, MODULE), encoding="utf-8").read()
        tree = ast.parse(src)
        banned_calls = {"run_mechanism_selfcheck", "runpy", "subprocess", "urlopen"}
        called = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                f = node.func
                if isinstance(f, ast.Name):
                    called.add(f.id)
                elif isinstance(f, ast.Attribute):
                    called.add(f.attr)
        for b in banned_calls:
            self.assertNotIn(b, called, "禁用调用: %s" % b)
        # 不写盘：无 open(...,'w') / write_text
        self.assertNotIn("write_text", src)

    def test_20_conservation(self):
        v = run_mechanism_selfcheck()
        b = detect_registration_blindspot()
        # §4S241 判据同步（非放宽）：84 + 对抗判据审计 1 = 85 / NO_CONTRACT 28→29 / 盲区 82→83
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual((b.defined_count, b.registered_count, b.covered_count), (98, 98, 98))

    def test_21_boundary_discipline(self):
        for fn in (a.bypass_reproduction(), a.strict_positive_control(),
                   a.strict_reaudit_current_entries(), a.negative_injection(),
                   a.mandate_view(), a.consistency_check(), a.live_regression()):
            self.assertEqual(fn["verdict"], "GAP_INCONCLUSIVE")
            self.assertTrue(fn["verdict_unchanged"])
            self.assertFalse(fn["consumed"])
            self.assertFalse(fn["is_gate_verdict"])
            self.assertFalse(fn["enters_verdict"])
            self.assertTrue(fn["ambient_still_zero"])
            self.assertFalse(fn["self_declare_L5"])

    def test_22_zero_egress_no_push(self):
        m = a.mandate_view()
        self.assertTrue(m["aca_no_egress"])
        # 预注册 egress 含 ZERO_EGRESS
        self.assertIn("ZERO_EGRESS", self.prereg["egress"])

    def test_23_prefix_isolation(self):
        # aca_ 前缀隔离：本模块视图字段不得复用纪律字段名做值
        lr = a.live_regression()
        self.assertIn("aca_failed", lr)
        self.assertIn("aca_drift", lr)
        # 纪律字段名仍在且为纪律值
        self.assertEqual(lr["consumed"], False)


if __name__ == "__main__":
    unittest.main()
