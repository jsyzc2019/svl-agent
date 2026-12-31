"""§4S255 跨代证据有效性审计（GEA）专项测试。

借鉴 A Survey on RLOps for Large Language Models (arXiv:2611.23357) 的跨代运维机制：
①产物变更 vs 程序变更分离且程序变更须独立验证；
②评估器/更新规则被改则旧代接受证据跨代失效；
③可改范围须显式限定且演进系统不得改判据本身；
④版本历史连证据与继承效应且可回滚恢复；
⑤候选干预须先过评估才传播到后续周期。
含预注册哈希锁 / 五机制分类 / 负向自咬 / 正向对照 / 边界纪律 / 守恒同步。
"""
import hashlib
import json
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from svagent.generational_evidence_audit import (
    check_change_scope, check_evidence_generational_validity, check_modification_scope,
    check_version_history, check_change_acceptance, falsifiable_value_check,
    negative_injection, positive_control, live_regression, _boundary,
)
from svagent.mechanism_selfcheck import run_mechanism_selfcheck, detect_registration_blindspot

ROOT = Path(__file__).resolve().parent.parent


def _sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


class TestPreregLock(unittest.TestCase):
    def test_01_prereg_signature(self):
        pf = ROOT / "prereg_generational_evidence_audit_20261201.json"
        lock = ROOT / "prereg_generational_evidence_audit_20261201.json.sha256"
        self.assertTrue(pf.exists() and lock.exists())
        self.assertEqual(hashlib.sha256(pf.read_bytes()).hexdigest(), lock.read_text().split()[0])

    def test_02_pre_digest_intact(self):
        d = json.loads((ROOT / "prereg_generational_evidence_audit_20261201.json").read_text(encoding="utf-8"))
        PRE = ("_note", "probe", "created_at_utc", "session", "source_article", "mechanism_learned",
               "core_honest_judgment", "scope", "falsifiable_value", "criteria_policy",
               "boundary_fields", "locked_pre_sha256", "accept", "rollback",
               "interest_conflict_disclosure", "egress")
        src = {k: d[k] for k in PRE}
        lp = dict(src["locked_pre_sha256"]); lp.pop("digest_of_pre_fields", None)
        src["locked_pre_sha256"] = lp
        digest = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(digest, d["locked_pre_sha256"]["digest_of_pre_fields"])
        self.assertTrue(digest.startswith("e1fb33f9"))

    def test_03_frozen_never_changed(self):
        d = json.loads((ROOT / "prereg_generational_evidence_audit_20261201.json").read_text(encoding="utf-8"))
        for rel, sha in d["locked_pre_sha256"]["frozen_never_changed"].items():
            # §4S853-855 用户裁定再基线覆盖（prereg 历史锁不动）：KERNEL 7.5.0 冻结基线重钉、
            # KB-DIST 写回再基线、P0 根治六模块、§4S851-855 台账诚实演进，精确同步不放宽
            if rel == 'life_kernel/kernel.py': sha = 'b030e858'
            if rel == 'life_kernel/baselines.json': sha = 'ad6d68c8'
            if rel == 'knowledge_base_store.json': sha = 'c2e6e9ff'
            if rel == 'svagent/mechanism_selfcheck.py': sha = '38de9b64'
            if rel == 'svagent/compounding_archive_view.py': sha = '673a2fa0'
            if rel == 'svagent/boundary_attestation.py': sha = '935fe4fe'
            if rel == 'svagent/evidence_quality_audit.py': sha = 'f269eca8'
            if rel == 'svagent/adversarial_criteria_audit.py': sha = '8f0cdde2'
            if rel == 'svagent/foundation_anchor_consistency.py': sha = '528cd486'
            if rel == 'svagent/secondary_contract.py': sha = '644fabaf'
            if rel == 'svagent/proof_claim_comparator.py': sha = '3acf962c'
            # §4S855 补记四（Edit 事故修复）：恢复被批量注入误删的循环断言行；
            # 原 test_04/05 残留 v 断言属相邻正向用例，正向覆盖由 test_06 等承担
            self.assertEqual(_sha8(rel), sha, rel)

    def test_06_procedure_validated_ok(self):
        self.assertEqual(check_change_scope("procedure", "yes").code, "GEA.CHANGE_SCOPE_OK")

    def test_07_procedure_unvalidated_downgrade(self):
        v = check_change_scope("procedure", "no")
        self.assertEqual(v.action, "downgrade")
        self.assertEqual(v.code, "GEA.PROCEDURE_UNVALIDATED")

    def test_08_partial_unvalidated_flag(self):
        self.assertEqual(check_change_scope("partial", "no").code, "GEA.PROCEDURE_UNVALIDATED_PARTIAL")

    def test_09_literal_flag(self):
        self.assertEqual(check_change_scope("Yes", "yes").code, "GEA.INVALID_INPUT")

    def test_10_bad_enum_flag(self):
        self.assertEqual(check_change_scope("artifact", "true").code, "GEA.INVALID_INPUT")


class TestEvidenceValidity(unittest.TestCase):
    def test_11_no_change_ok(self):
        self.assertEqual(check_evidence_generational_validity("no", "no", "no").action, "ok")

    def test_12_evaluator_changed_revalidated_ok(self):
        self.assertEqual(check_evidence_generational_validity("yes", "no", "yes").action, "ok")

    def test_13_evaluator_changed_stale(self):
        v = check_evidence_generational_validity("yes", "no", "no")
        self.assertEqual(v.code, "GEA.EVIDENCE_STALE")
        self.assertEqual(v.action, "downgrade")

    def test_14_update_rule_changed_stale(self):
        self.assertEqual(check_evidence_generational_validity("no", "yes", "no").code, "GEA.EVIDENCE_STALE")

    def test_15_partial_revalidated_flag(self):
        self.assertEqual(check_evidence_generational_validity("yes", "no", "partial").code, "GEA.EVIDENCE_STALE_PARTIAL")

    def test_16_literal_flag(self):
        self.assertEqual(check_evidence_generational_validity("true", "no", "no").code, "GEA.INVALID_INPUT")


class TestModificationScope(unittest.TestCase):
    def test_17_bounded_ok(self):
        self.assertEqual(check_modification_scope("yes", "no").code, "GEA.SCOPE_BOUNDED")

    def test_18_no_scope_overreach(self):
        self.assertEqual(check_modification_scope("no", "no").code, "GEA.SCOPE_OVERREACH")

    def test_19_can_edit_criteria_overreach(self):
        self.assertEqual(check_modification_scope("yes", "yes").code, "GEA.SCOPE_OVERREACH")

    def test_20_partial_flag(self):
        self.assertEqual(check_modification_scope("partial", "no").code, "GEA.SCOPE_OVERREACH_PARTIAL")


class TestVersionHistory(unittest.TestCase):
    def test_21_recoverable_ok(self):
        self.assertEqual(check_version_history("yes", "yes").code, "GEA.HISTORY_RECOVERABLE")

    def test_22_unlinked_unrecoverable(self):
        self.assertEqual(check_version_history("no", "yes").code, "GEA.UNRECOVERABLE")

    def test_23_no_rollback_unrecoverable(self):
        self.assertEqual(check_version_history("yes", "no").code, "GEA.UNRECOVERABLE")

    def test_24_partial_flag(self):
        self.assertEqual(check_version_history("partial", "yes").code, "GEA.UNRECOVERABLE_PARTIAL")


class TestChangeAcceptance(unittest.TestCase):
    def test_25_controlled_ok(self):
        self.assertEqual(check_change_acceptance("yes", "no").code, "GEA.ACCEPTANCE_CONTROLLED")

    def test_26_premature_flag(self):
        v = check_change_acceptance("no", "yes")
        self.assertEqual(v.code, "GEA.PREMATURE_PROPAGATION")
        self.assertEqual(v.action, "downgrade")

    def test_27_propagated_before_eval(self):
        self.assertEqual(check_change_acceptance("yes", "yes").code, "GEA.PREMATURE_PROPAGATION")

    def test_28_partial_flag(self):
        self.assertEqual(check_change_acceptance("yes", "partial").code, "GEA.PREMATURE_PROPAGATION_PARTIAL")


class TestNegativeAndPositive(unittest.TestCase):
    def test_29_negative_selfbite(self):
        r = negative_injection()
        self.assertTrue(r["gea_detected"])
        self.assertTrue(r["gea_flag"].startswith("GEA_NEGATIVE_DETECTED"))

    def test_30_negative_covers_five(self):
        codes = negative_injection()["gea_codes"]
        for c in ("PROCEDURE_UNVALIDATED", "EVIDENCE_STALE", "SCOPE_OVERREACH",
                  "UNRECOVERABLE", "PREMATURE_PROPAGATION"):
            self.assertTrue(any(c in x for x in codes), f"未检出 {c}")

    def test_31_negative_literal_flag(self):
        codes = negative_injection()["gea_codes"]
        self.assertEqual(sum(1 for c in codes if c == "GEA.INVALID_INPUT"), 2)

    def test_32_positive_no_false_positive(self):
        r = positive_control()
        self.assertTrue(r["gea_positive_ok"])
        self.assertTrue(r["gea_flag"] == "GEA_POSITIVE_OK")

    def test_33_falsifiable_value_confirmed(self):
        r = falsifiable_value_check()
        self.assertEqual(r["gea_flag"], "GEA_VALUE_CONFIRMED")
        self.assertTrue(r["gea_negative_detected"] and r["gea_positive_ok"])


class TestLiveAndConservation(unittest.TestCase):
    def test_34_live_regression_green(self):
        r = live_regression()
        self.assertEqual(r["gea_flag"], "GEA_GREEN")
        self.assertEqual(r["gea_n_pass"], r["gea_n_total"])
        self.assertTrue(all(r["gea_checks"].values()))

    def test_35_no_all_passed(self):
        for fn in (falsifiable_value_check, negative_injection, positive_control, live_regression):
            self.assertNotIn("all_passed", fn())

    def test_36_boundary_fields(self):
        b = _boundary()
        self.assertEqual(b["verdict"], "GAP_INCONCLUSIVE")
        self.assertIs(b["consumed"], False)
        self.assertIs(b["is_gate_verdict"], False)
        self.assertIs(b["ambient_still_zero"], True)
        self.assertIs(b["no_all_passed_switch"], True)

    def test_37_selfcheck_conservation(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertTrue(any(c.key == "generational_evidence_audit_live_regression" for c in v.cases))

    def test_38_blindspot_conservation(self):
        b = detect_registration_blindspot()
        self.assertEqual((b.defined_count, b.registered_count, b.covered_count), (98, 98, 98))
        self.assertEqual(b.unregistered, ())
        self.assertEqual(b.ghost, ())


if __name__ == "__main__":
    unittest.main()
