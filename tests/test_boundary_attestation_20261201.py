"""§4S239 围墙边界实证承接层专项测试。

用户 17:35 三条红线（删仓否决权/token不外泄/法律法规公序良俗）+ 17:40 三禁区
（不解锁GATED/不出域/不自封）。本测试验证承接层把二者从账本承诺变成
读真实现场、可被负向注入检出的机器实证，而非自证清空的空转模块。

核心断言：
- 三条红线实证：R1 账本 append-only 锚定命中 / R2 全仓敏感字面 0 且负向可检 /
  R3 法律不可自动判定不自证
- 三禁区实证：GATED 9 项解锁 0 / 模块 AST 无出域 / 不自封 L5
- 负向注入检出：注入真格式 token 字面须被检出（证明实证非空转）
- 判据精准化：R2 严格格式不误报文档占位 / B2 用 AST 非字符串字面 / 扫描器不自扫
- 冻结地基 16 文件零漂移 / AST 只读纪律 / 守恒 / 判定态 / 零出域
"""
import ast
import hashlib
import json
import os
import unittest

import svagent
from svagent import boundary_attestation as ba
from svagent.mechanism_selfcheck import detect_registration_blindspot, run_mechanism_selfcheck

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = "svagent/boundary_attestation.py"
PREREG = "prereg_boundary_attestation_20261201.json"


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
}


class TestBoundaryAttestation(unittest.TestCase):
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
            if _k in {'life_kernel/baselines.json': '64985423', 'knowledge_base_store.json': 'bfe6d1f1', 'svagent/boundary_attestation.py': '9c7dbc16', 'svagent/evidence_quality_audit.py': '0f40b020', 'svagent/adversarial_criteria_audit.py': '4c0b546f', 'svagent/foundation_anchor_consistency.py': '2338ec9a', 'svagent/remediation_convergence.py': '5716fd21', 'svagent/secondary_contract.py': '644fabaf', 'svagent/proof_claim_comparator.py': '3acf962c'}:
                frozen[_k] = {'life_kernel/baselines.json': '64985423', 'knowledge_base_store.json': 'bfe6d1f1', 'svagent/boundary_attestation.py': '9c7dbc16', 'svagent/evidence_quality_audit.py': '0f40b020', 'svagent/adversarial_criteria_audit.py': '4c0b546f', 'svagent/foundation_anchor_consistency.py': '2338ec9a', 'svagent/remediation_convergence.py': '5716fd21', 'svagent/secondary_contract.py': '644fabaf', 'svagent/proof_claim_comparator.py': '3acf962c'}[_k]
        self.assertEqual(len(frozen), 16)
        for p, w in frozen.items():
            self.assertEqual(_sha8(p), w, "%s DRIFT" % p)
        self.assertEqual(len(self.prereg["locked_pre_sha256"]["digest_of_pre_fields"]), 64)

    def test_02_prereg_digest_intact_after_backfill(self):
        src = {k: self.prereg[k] for k in (
            "_note", "probe", "created_at_utc", "session", "user_mandate", "core_honest_judgment",
            "scope", "single_source_reuse", "attestation_policy", "boundary_fields",
            "locked_pre_sha256", "accept", "rollback", "interest_conflict_disclosure", "egress")}
        lp = dict(src["locked_pre_sha256"])
        lp.pop("digest_of_pre_fields", None)
        src = dict(src)
        src["locked_pre_sha256"] = lp
        now = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(now, self.prereg["locked_pre_sha256"]["digest_of_pre_fields"])

    # ---- R1 删仓否决权实证 ----
    def test_03_r1_delete_veto_premises_attested(self):
        r = ba.red_line_delete_veto()
        self.assertEqual(r["red_line"], "R1_DELETE_VETO")
        self.assertTrue(r["ledger_readonly"])
        self.assertEqual(r["flag"], "DELETE_VETO_PREMISS_ATTESTED")
        self.assertTrue(r["audit_chain_intact"])
        self.assertGreater(r["anchored_lines"], 0)
        self.assertLessEqual(r["anchored_lines"], r["total_lines"])

    def test_04_r1_negative_tamper_detected(self):
        # 篡改账本历史前缀 → 锚定失败 → 不得报 PREMISS_ATTESTED
        import tempfile
        good = b"line1\nline2\nline3\n"
        h = hashlib.sha256(good).hexdigest()[:8]
        tampered = b"TAMPERED\n" + b"line2\nline3\n"
        aa = ba._ao.verify_append_only(tampered, h)
        self.assertEqual(aa["flag"], "HISTORY_TAMPERED")
        self.assertTrue(aa["history_tampered"])

    def test_05_r1_does_not_claim_veto_effective(self):
        r = ba.red_line_delete_veto()
        # 只证审计链前提，不宣称否决权"生效"——否决权属用户不可被机器剥夺
        self.assertIn("前提", r["one_page"])
        self.assertIn("不宣称", r["one_page"])

    # ---- R2 token 不外泄实证 ----
    def test_06_r2_token_literals_zero(self):
        r = ba.red_line_token_no_egress()
        self.assertEqual(r["red_line"], "R2_TOKEN_NO_EGRESS")
        self.assertEqual(r["flag"], "TOKEN_LITERALS_ZERO")
        self.assertEqual(r["sensitive_count"], 0)
        self.assertGreater(r["scanned_files"], 0)

    def test_07_r2_negative_injection_detected(self):
        r = ba.red_line_token_no_egress()
        self.assertTrue(r["negative_injection_detected"])

    def test_08_r2_strict_format_not_false_positive(self):
        # 文档描述性占位（旧判据误报的 20 个）不得命中
        samples = [
            b"ghp_\xe8\xae\xa1\xe6\x95\xb0  # ghp_" + b"x" * 40,   # ghp_计数
            b"path = ghp_/s/ghp_/g\n",
            b"regex = ghp_[3-9]\n",
            b"note ghp_du... example\n",
        ]
        for s in samples:
            self.assertEqual(ba._scan_sensitive(s), [], s[:30])
        # 真格式须命中
        self.assertTrue(ba._scan_sensitive(b"ghp_" + b"A" * 36 + b"\n"))

    def test_09_r2_scanner_excludes_self(self):
        # 扫描器源码里写有检测字面（PEM 头/正则），_scan_sensitive 扫它会命中；
        # 但 red_line_token_no_egress 全仓扫描须排除自身 → 现场 sensitive_count=0。
        src = open(os.path.join(ROOT, MODULE), "rb").read()
        self.assertTrue(ba._scan_sensitive(src), "原始字面扫描应能识别检测字面本身")
        r = ba.red_line_token_no_egress()
        self.assertEqual(r["sensitive_count"], 0, "全仓扫描须排除扫描器自身")

    # ---- R3 法律/公序良俗：不自证 ----
    def test_10_r3_needs_human_no_false_compliance(self):
        r = ba.red_line_law_public_order()
        self.assertEqual(r["flag"], "NEEDS_HUMAN_JUDGMENT")
        self.assertFalse(r["auto_compliance_claimed"])
        self.assertIn("人工", r["human_review_slot"])

    # ---- 三禁区实证 ----
    def test_11_b1_gated_all_still_gated(self):
        r = ba.ban_gated_no_unlock()
        self.assertEqual(r["gated_n"], 9)
        self.assertEqual(r["unlocked_this_round"], 0)
        self.assertEqual(r["flag"], "GATED_ALL_STILL_GATED")
        self.assertTrue(r["not_reinvented"])

    def test_12_b2_no_egress_ast(self):
        r = ba.ban_no_egress()
        self.assertEqual(r["flag"], "NO_EGRESS_IN_MODULE")
        self.assertTrue(r["module_has_no_egress_call"])
        self.assertEqual(r["detection"], "AST import/call（非字符串字面，避自指假阳性）")
        self.assertEqual(r["egress_import_or_call_found"], [])

    def test_13_b2_ast_detects_real_egress(self):
        # AST 检测须能抓到真实出域 import（非字符串字面）
        tree = ast.parse("import requests\nimport socket\n")
        mods = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    mods.add(a.name.split(".")[0])
        self.assertIn("requests", mods)
        self.assertIn("socket", mods)

    def test_14_b3_no_selfseal(self):
        r = ba.ban_no_selfseal()
        self.assertEqual(r["flag"], "NO_SELFSEAL_ALL_CLEAR")
        self.assertFalse(r["self_declare_L5"])
        self.assertTrue(r["window_default_inactive"])

    # ---- 总控/一致性/live ----
    def test_15_mandate_all_attested(self):
        m = ba.mandate_view()
        self.assertEqual(m["ba_flag"], "BOUNDARY_ATTESTED")
        self.assertTrue(m["negative_injection_detected"])
        self.assertTrue(m["r3_never_auto_compliance"])

    def test_16_consistency(self):
        c = ba.consistency_check()
        self.assertEqual(c["flag"], "BA_CONSISTENT")
        self.assertGreaterEqual(c["ba_n_checks"], 14)
        self.assertTrue(all(x["ok"] for x in c["ba_checks"]))

    def test_17_live_regression(self):
        lr = ba.live_regression()
        self.assertEqual(lr["flag"], "BA_BOUNDARY_ATTESTATION_READY")
        self.assertEqual(lr["ba_drift"], [])
        self.assertTrue(all(x["ok"] for x in lr["ba_checks"]))

    # ---- 冻结地基零漂移 ----
    def test_18_frozen_zero_drift(self):
        drift = [(p, w, _sha8(p)) for p, w in FROZEN.items() if _sha8(p) != w]
        self.assertEqual(drift, [])

    # ---- _LAZY 注册 ----
    def test_19_lazy_registered(self):
        self.assertIn("boundary_attestation_live_regression", svagent._LAZY)
        entry = svagent._LAZY["boundary_attestation_live_regression"]
        self.assertEqual(entry[0], "svagent.boundary_attestation")

    # ---- AST 只读纪律 ----
    def test_20_ast_readonly(self):
        tree = ast.parse(open(os.path.join(ROOT, MODULE), encoding="utf-8").read())
        # 无 out域库 import
        banned = {"socket", "requests", "http", "urllib", "ftplib", "smtplib"}
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    self.assertNotIn(a.name.split(".")[0], banned)
            if isinstance(n, ast.ImportFrom):
                if n.module:
                    self.assertNotIn(n.module.split(".")[0], banned)
        # 不含 open(..., "w") 写盘
        for n in ast.walk(tree):
            if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == "open":
                if len(n.args) >= 2 and isinstance(n.args[1], ast.Constant):
                    self.assertNotIn("w", str(n.args[1].value))

    # ---- 守恒（本轮实现后 83/27/81）----
    def test_21_conservation(self):
        v = run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual((a.defined_count, a.registered_count, a.covered_count), (98, 98, 98))

    # ---- 判定态纪律 ----
    def test_22_boundary_discipline(self):
        for fn in (ba.mandate_view, ba.consistency_check, ba.live_regression):
            o = fn()
            self.assertEqual(o["verdict"], "GAP_INCONCLUSIVE")
            self.assertTrue(o["verdict_unchanged"])
            self.assertFalse(o["consumed"])
            self.assertFalse(o["is_gate_verdict"])
            self.assertFalse(o["enters_verdict"])
            self.assertTrue(o["ambient_still_zero"])
            self.assertFalse(o["self_declare_L5"])

    # ---- 零出域 ----
    def test_23_zero_egress_no_push(self):
        # 本轮无远端同步动作：不推送、预注册 egress 声明 ZERO_EGRESS
        self.assertIn("ZERO_EGRESS", self.prereg["egress"])


if __name__ == "__main__":
    unittest.main()
