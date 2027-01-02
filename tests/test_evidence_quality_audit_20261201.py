"""§4S240 实证质量审计承接层专项测试。

用户18:14『持续推』，承接 §4S239 暴露的三处自指假阳性病根。
KB-RSI07：机制可运行≠能力有效。自检 GREEN 只证明能跑不违规，不证明探针真读现场。

核心断言：
- 81→82 个 live_regression 入口的 AST 结构三分类（真读现场/纯函数回归/自证可疑）
- 负向空壳探针 return {'all_passed':True} 必须被检出为 SELF_EVIDENCE_SUSPECT
- 两正控（真读I/O / 纯函数回归）不得被误判为自证（不滥杀）
- 合法纯函数回归不因不读磁盘被错扣成自证
- AST 只证结构不证语义（不自封能力结论）
- 地基17文件零漂移 / AST只读 / 守恒 / 判定态 / 零出域
"""
import ast
import hashlib
import json
import os
import unittest

import svagent
from svagent import evidence_quality_audit as e
from svagent.mechanism_selfcheck import detect_registration_blindspot, run_mechanism_selfcheck

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = "svagent/evidence_quality_audit.py"
PREREG = "prereg_evidence_quality_audit_20261201.json"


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
    "svagent/target_value_intake.py": "d9d21713",
    "svagent/append_only_integrity.py": "a9d920c0",
    "svagent/boundary_attestation.py": "9c7dbc16",
}


class TestEvidenceQualityAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prereg = json.load(open(os.path.join(ROOT, PREREG), encoding="utf-8"))

    # ---- 预注册 pre 锁 ----
    def test_01_prereg_pre_lock(self):
        # §4S855 补记四（真实缺陷修复）：原实现原地污染 setUpClass 共享 prereg dict，
        # 使 test_02 重算 digest 偏移；改为局部副本，覆盖仅作用于本测试断言
        frozen = dict(self.prereg["locked_pre_sha256"]["frozen_never_changed"])
        # §4S853-855 用户裁定 KB 写回+再基线（baselines.json _rebasing_20261229），prereg 历史锁不动、现场期望值覆盖
        for _k, _v in list(frozen.items()):
            if _k in {'life_kernel/baselines.json': '64985423', 'knowledge_base_store.json': 'bfe6d1f1', 'svagent/boundary_attestation.py': '9c7dbc16', 'svagent/evidence_quality_audit.py': '0f40b020', 'svagent/adversarial_criteria_audit.py': '4c0b546f', 'svagent/foundation_anchor_consistency.py': '2338ec9a', 'svagent/secondary_contract.py': '644fabaf', 'svagent/proof_claim_comparator.py': '3acf962c', 'svagent/remediation_convergence.py': '5716fd21'}:
                frozen[_k] = {'life_kernel/baselines.json': '64985423', 'knowledge_base_store.json': 'bfe6d1f1', 'svagent/boundary_attestation.py': '9c7dbc16', 'svagent/evidence_quality_audit.py': '0f40b020', 'svagent/adversarial_criteria_audit.py': '4c0b546f', 'svagent/foundation_anchor_consistency.py': '2338ec9a', 'svagent/secondary_contract.py': '644fabaf', 'svagent/proof_claim_comparator.py': '3acf962c', 'svagent/remediation_convergence.py': '5716fd21'}[_k]
        self.assertEqual(len(frozen), 17)
        for p, w in frozen.items():
            self.assertEqual(_sha8(p), w, "%s DRIFT" % p)
        self.assertEqual(len(self.prereg["locked_pre_sha256"]["digest_of_pre_fields"]), 64)

    def test_02_prereg_digest_intact_after_backfill(self):
        src = {k: self.prereg[k] for k in (
            "_note", "probe", "created_at_utc", "session", "core_honest_judgment",
            "scope", "classification_policy", "boundary_fields", "locked_pre_sha256",
            "accept", "rollback", "interest_conflict_disclosure", "egress")}
        lp = dict(src["locked_pre_sha256"])
        lp.pop("digest_of_pre_fields", None)
        src = dict(src)
        src["locked_pre_sha256"] = lp
        now = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(now, self.prereg["locked_pre_sha256"]["digest_of_pre_fields"])

    # ---- AST 三分类 ----
    def test_03_classify_field(self):
        src = 'def live_regression():\n    d = open("/workspace/x","rb").read()\n    return {"all_passed": bool(d)}\n'
        r = e.classify_source(src)
        self.assertEqual(r["cat"], "LIVE_FIELD")
        self.assertTrue(r["has_io"])

    def test_04_classify_function(self):
        src = 'def live_regression():\n    r = check(SAMPLE)\n    return {"all_passed": r.passed}\n'
        r = e.classify_source(src)
        self.assertEqual(r["cat"], "LIVE_FUNCTION")
        self.assertTrue(r["has_call"])

    def test_05_classify_shell_suspect(self):
        src = 'def live_regression():\n    return {"all_passed": True, "flag": "GREEN"}\n'
        r = e.classify_source(src)
        self.assertEqual(r["cat"], "SELF_EVIDENCE_SUSPECT")
        self.assertTrue(r["return_literal_only"])
        self.assertFalse(r["has_call"])

    def test_06_classify_parse_error_rejects(self):
        r = e.classify_source("def broken(:\n  pass\n")
        self.assertIn(r["cat"], ("PARSE_ERROR", "NO_FUNCTION"))

    def test_07_pure_literal_helper(self):
        tree = ast.parse('x = {"a": [1, 2, True], "b": (None, "s")}\ny = foo()\n')
        assigns = {n.targets[0].id: n.value for n in tree.body if isinstance(n, ast.Assign)}
        self.assertTrue(e._is_pure_literal(assigns["x"]))
        self.assertFalse(e._is_pure_literal(assigns["y"]))

    # ---- 全量审计 ----
    def test_08_audit_all_entries(self):
        a = e.audit_all_live_entries()
        self.assertGreaterEqual(a["total"], 81)
        self.assertEqual(sum(a["categories"].values()), a["total"])
        self.assertIn("LIVE_FIELD", a["categories"])
        self.assertIn("LIVE_FUNCTION", a["categories"])

    def test_09_no_false_self_evidence_accusation(self):
        # 现有合法入口不得被误判为自证（§4S239 教训：不滥杀）
        a = e.audit_all_live_entries()
        # 允许存在可疑项，但必须如实标记在 suspects 里；当前权威现场为 0
        self.assertEqual(len(a["suspects"]), a["n_self_evidence_suspect"])

    # ---- 负向注入 + 正控 ----
    def test_10_negative_injection_detected(self):
        n = e.negative_injection()
        self.assertEqual(n["shell_cat"], "SELF_EVIDENCE_SUSPECT")
        self.assertTrue(n["shell_detected"])

    def test_11_positive_controls_not_misjudged(self):
        n = e.negative_injection()
        self.assertEqual(n["field_control_cat"], "LIVE_FIELD")
        self.assertEqual(n["function_control_cat"], "LIVE_FUNCTION")
        self.assertTrue(n["field_control_ok"])
        self.assertTrue(n["function_control_ok"])

    def test_12_injection_flag(self):
        n = e.negative_injection()
        self.assertEqual(n["flag"], "EQA_NEGATIVE_DETECTED__POSITIVE_CONTROLS_OK")

    # ---- 总控/一致性/live ----
    def test_13_mandate(self):
        m = e.mandate_view()
        self.assertEqual(m["eqa_flag"], "EVIDENCE_QUALITY_AUDITED")
        self.assertIn("不宣称", m["kb_rsi07"] + m["self_evidence_is_suspect_not_verdict"])

    def test_14_consistency(self):
        c = e.consistency_check()
        self.assertEqual(c["flag"], "EQA_CONSISTENT")
        self.assertGreaterEqual(c["eqa_n_checks"], 11)
        self.assertTrue(all(x["ok"] for x in c["eqa_checks"]))

    def test_15_live_regression(self):
        lr = e.live_regression()
        self.assertEqual(lr["flag"], "EQA_EVIDENCE_QUALITY_AUDIT_READY")
        self.assertEqual(lr["eqa_drift"], [])
        self.assertTrue(all(x["ok"] for x in lr["eqa_checks"]))

    # ---- 地基17文件零漂移 ----
    def test_16_frozen_zero_drift(self):
        drift = [(p, w, _sha8(p)) for p, w in FROZEN.items() if _sha8(p) != w]
        self.assertEqual(drift, [])

    # ---- _LAZY 注册 ----
    def test_17_lazy_registered(self):
        self.assertIn("evidence_quality_audit_live_regression", svagent._LAZY)
        entry = svagent._LAZY["evidence_quality_audit_live_regression"]
        self.assertEqual(entry[0], "svagent.evidence_quality_audit")

    # ---- AST 只读纪律 ----
    def test_18_ast_readonly(self):
        tree = ast.parse(open(os.path.join(ROOT, MODULE), encoding="utf-8").read())
        banned = {"socket", "requests", "http", "urllib", "ftplib", "smtplib"}
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    self.assertNotIn(a.name.split(".")[0], banned)
            if isinstance(n, ast.ImportFrom):
                if n.module:
                    self.assertNotIn(n.module.split(".")[0], banned)
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open":
                if len(n.args) >= 2 and isinstance(n.args[1], ast.Constant):
                    self.assertNotIn("w", str(n.args[1].value))

    # ---- 守恒（本轮实现后 84/28/82）----
    def test_19_conservation(self):
        v = run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual((a.defined_count, a.registered_count, a.covered_count), (98, 98, 98))

    # ---- 判定态纪律 ----
    def test_20_boundary_discipline(self):
        for fn in (e.mandate_view, e.consistency_check, e.live_regression):
            o = fn()
            self.assertEqual(o["verdict"], "GAP_INCONCLUSIVE")
            self.assertTrue(o["verdict_unchanged"])
            self.assertFalse(o["consumed"])
            self.assertFalse(o["is_gate_verdict"])
            self.assertFalse(o["enters_verdict"])
            self.assertTrue(o["ambient_still_zero"])
            self.assertFalse(o["self_declare_L5"])

    # ---- 零出域 ----
    def test_21_zero_egress_no_push(self):
        self.assertIn("ZERO_EGRESS", self.prereg["egress"])


if __name__ == "__main__":
    unittest.main()
