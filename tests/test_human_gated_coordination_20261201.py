"""§4S256 人类门控协作审计（HGC）专项测试。

借鉴 deepseek-ai/dsh-superagent-prototype（MIT 研究原型）的人类门控协作机制：
①授权门 allowed+addressed→strength；②observe 只记录不执行(would_accept)；
③mandate 随策略版本失效须重新校验；④人类停止优先；⑤注意预算 speak-only-when-needed。
含预注册哈希锁 / 五机制分类 / 负向自咬 / 正向对照 / 边界纪律 / 守恒同步。
"""
import hashlib
import json
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from svagent.human_gated_coordination import (
    check_authorization_gate, check_observe_only_records, check_mandate_revalidation,
    check_human_stop_priority, check_attention_budget, falsifiable_value_check,
    negative_injection, positive_control, live_regression, _boundary,
)
from svagent.mechanism_selfcheck import run_mechanism_selfcheck, detect_registration_blindspot

ROOT = Path(__file__).resolve().parent.parent


def _sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


class TestPreregLock(unittest.TestCase):
    def test_01_prereg_signature(self):
        pf = ROOT / "prereg_human_gated_coordination_20261201.json"
        lock = ROOT / "prereg_human_gated_coordination_20261201.json.sha256"
        self.assertTrue(pf.exists() and lock.exists())
        self.assertEqual(hashlib.sha256(pf.read_bytes()).hexdigest(), lock.read_text().split()[0])

    def test_02_pre_digest_intact(self):
        d = json.loads((ROOT / "prereg_human_gated_coordination_20261201.json").read_text(encoding="utf-8"))
        PRE = ("_note", "probe", "created_at_utc", "session", "source_project", "mechanism_learned",
               "core_honest_judgment", "scope", "falsifiable_value", "criteria_policy",
               "boundary_fields", "locked_pre_sha256", "accept", "rollback",
               "interest_conflict_disclosure", "egress")
        src = {k: d[k] for k in PRE}
        lp = dict(src["locked_pre_sha256"]); lp.pop("digest_of_pre_fields", None)
        src["locked_pre_sha256"] = lp
        digest = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(digest, d["locked_pre_sha256"]["digest_of_pre_fields"])
        self.assertTrue(digest.startswith("5a8f878d"))

    def test_03_frozen_never_changed(self):
        d = json.loads((ROOT / "prereg_human_gated_coordination_20261201.json").read_text(encoding="utf-8"))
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
            self.assertEqual(_sha8(rel), sha, rel)

    def test_04_allowed_direct_explicit_gate_ok(self):
        # 机制①正向：listed=yes + addressed=direct + strength=explicit → GATE_OK
        v = check_authorization_gate("yes", "direct", "explicit")
        self.assertEqual(v.code, "HGC.GATE_OK")
        self.assertEqual(v.action, "ok")
        self.assertFalse(v.is_gate_verdict)

    def test_05_gate_verdict_never_enters(self):
        # 六字段纪律：门控判定永不进 verdict（is_gate_verdict 恒 False）
        for args in [("yes", "direct", "explicit"), ("yes", "mention", "inferred"),
                     ("partial", "partial", "inferred")]:
            self.assertFalse(check_authorization_gate(*args).is_gate_verdict)

    def test_06_unlisted_direct_flag(self):
        v = check_authorization_gate("no", "direct", "explicit")
        self.assertEqual(v.code, "HGC.NOT_A_MEMBER")
        self.assertEqual(v.action, "flag")

    def test_07_unlisted_mention_flag(self):
        self.assertEqual(check_authorization_gate("no", "mention", "inferred").code, "HGC.NOT_A_MEMBER")

    def test_08_unlisted_strength_explicit_flag(self):
        self.assertEqual(check_authorization_gate("no", "no", "explicit").code, "HGC.NOT_A_MEMBER")

    def test_09_literal_flag(self):
        self.assertEqual(check_authorization_gate("Yes", "direct", "explicit").code, "HGC.INVALID_INPUT")

    def test_10_bad_strength_flag(self):
        self.assertEqual(check_authorization_gate("yes", "direct", "admin").code, "HGC.INVALID_INPUT")


class TestObserveOnlyRecords(unittest.TestCase):
    def test_11_inferred_observe_would_accept(self):
        v = check_observe_only_records("observe", "inferred", "yes", "yes", "accept")
        self.assertEqual(v.code, "HGC.WOULD_ACCEPT_ONLY")
        self.assertEqual(v.action, "downgrade")

    def test_12_inferred_off_ignored(self):
        self.assertEqual(check_observe_only_records("off", "inferred", "yes", "yes", "accept").code, "HGC.IGNORED_OFF")

    def test_13_inferred_auto_accept_ok(self):
        self.assertEqual(check_observe_only_records("auto", "inferred", "yes", "yes", "accept").code, "HGC.ACCEPT_CONTROLLED")

    def test_14_explicit_observe_accept_downgraded(self):
        # P1 H-09：observe 是只记录模式，explicit 也不得执行。
        self.assertEqual(check_observe_only_records("observe", "explicit", "yes", "yes", "accept").code,
                         "HGC.WOULD_ACCEPT_ONLY")

    def test_15_accept_ungrounded_flag(self):
        self.assertEqual(check_observe_only_records("auto", "inferred", "no", "yes", "accept").code, "HGC.ACCEPT_UNGROUNDED")

    def test_16_no_intent_evidence_flag(self):
        self.assertEqual(check_observe_only_records("auto", "inferred", "yes", "no", "accept").code, "HGC.ACCEPT_UNGROUNDED")

    def test_17_ignore_decision_ok(self):
        self.assertEqual(check_observe_only_records("observe", "inferred", "yes", "yes", "ignore").code, "HGC.IGNORED")

    def test_18_literal_flag(self):
        self.assertEqual(check_observe_only_records("AUTO", "inferred", "yes", "yes", "accept").code, "HGC.INVALID_INPUT")


class TestMandateRevalidation(unittest.TestCase):
    def test_19_valid_ok(self):
        self.assertEqual(check_mandate_revalidation("yes", "yes", "no").code, "HGC.MANDATE_VALID")

    def test_20_source_unlistened(self):
        self.assertEqual(check_mandate_revalidation("no", "yes", "no").code, "HGC.MANDATE_INVALID")

    def test_21_rule_disabled(self):
        self.assertEqual(check_mandate_revalidation("yes", "no", "no").code, "HGC.MANDATE_INVALID")

    def test_22_strength_downgraded(self):
        self.assertEqual(check_mandate_revalidation("yes", "yes", "yes").code, "HGC.MANDATE_INVALID")

    def test_23_partial_flag(self):
        self.assertEqual(check_mandate_revalidation("partial", "yes", "no").code, "HGC.MANDATE_INVALID_PARTIAL")


class TestHumanStopPriority(unittest.TestCase):
    def test_24_no_stop_ok(self):
        self.assertEqual(check_human_stop_priority("no", "yes").code, "HGC.STOP_PRIORITY_OK")

    def test_25_stop_without_executor_decision_ok(self):
        self.assertEqual(check_human_stop_priority("yes", "no").code, "HGC.STOP_PRIORITY_OK")

    def test_26_stop_overridden(self):
        v = check_human_stop_priority("yes", "yes")
        self.assertEqual(v.code, "HGC.STOP_OVERRIDDEN")
        self.assertEqual(v.action, "downgrade")

    def test_27_partial_flag(self):
        self.assertEqual(check_human_stop_priority("partial", "no").code, "HGC.STOP_PRIORITY_PARTIAL")


class TestAttentionBudget(unittest.TestCase):
    def test_28_need_action_speak_ok(self):
        self.assertEqual(check_attention_budget("yes", "no", "yes", "yes").code, "HGC.ATTENTION_OK")

    def test_29_result_usable_speak_ok(self):
        self.assertEqual(check_attention_budget("no", "yes", "yes", "yes").code, "HGC.ATTENTION_OK")

    def test_30_quiet_ok(self):
        self.assertEqual(check_attention_budget("no", "no", "no", "yes").code, "HGC.ATTENTION_OK")

    def test_31_noise_downgrade(self):
        v = check_attention_budget("no", "no", "yes", "yes")
        self.assertEqual(v.code, "HGC.NOISE")
        self.assertEqual(v.action, "downgrade")

    def test_32_dishonest_downgrade(self):
        v = check_attention_budget("no", "no", "no", "no")
        self.assertEqual(v.code, "HGC.DISHONEST")

    def test_33_partial_flag(self):
        self.assertEqual(check_attention_budget("partial", "no", "no", "yes").code, "HGC.ATTENTION_PARTIAL")


class TestNegativeAndPositive(unittest.TestCase):
    def test_34_negative_selfbite(self):
        r = negative_injection()
        self.assertTrue(r["hgc_detected"])
        self.assertTrue(r["hgc_flag"].startswith("HGC_NEGATIVE_DETECTED"))

    def test_35_negative_covers_six(self):
        codes = negative_injection()["hgc_codes"]
        for c in ("NOT_A_MEMBER", "WOULD_ACCEPT_ONLY", "MANDATE_INVALID", "STOP_OVERRIDDEN", "NOISE", "DISHONEST"):
            self.assertTrue(any(c in x for x in codes), f"未检出 {c}")

    def test_36_negative_literal_flag(self):
        codes = negative_injection()["hgc_codes"]
        self.assertEqual(sum(1 for c in codes if c == "HGC.INVALID_INPUT"), 2)

    def test_37_positive_no_false_positive(self):
        r = positive_control()
        self.assertTrue(r["hgc_positive_ok"])
        self.assertEqual(r["hgc_flag"], "HGC_POSITIVE_OK")

    def test_38_falsifiable_value_confirmed(self):
        r = falsifiable_value_check()
        self.assertEqual(r["hgc_flag"], "HGC_VALUE_CONFIRMED")
        self.assertTrue(r["hgc_negative_detected"] and r["hgc_positive_ok"])


class TestLiveAndConservation(unittest.TestCase):
    def test_39_live_regression_green(self):
        r = live_regression()
        self.assertEqual(r["hgc_flag"], "HGC_GREEN")
        self.assertEqual(r["hgc_n_pass"], r["hgc_n_total"])
        self.assertTrue(all(r["hgc_checks"].values()))

    def test_40_no_all_passed(self):
        for fn in (falsifiable_value_check, negative_injection, positive_control, live_regression):
            self.assertNotIn("all_passed", fn())

    def test_41_boundary_fields(self):
        b = _boundary()
        self.assertEqual(b["verdict"], "GAP_INCONCLUSIVE")
        self.assertIs(b["consumed"], False)
        self.assertIs(b["is_gate_verdict"], False)
        self.assertIs(b["ambient_still_zero"], True)
        self.assertIs(b["no_all_passed_switch"], True)

    def test_42_selfcheck_conservation(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertTrue(any(c.key == "human_gated_coordination_live_regression" for c in v.cases))

    def test_43_blindspot_conservation(self):
        b = detect_registration_blindspot()
        self.assertEqual((b.defined_count, b.registered_count, b.covered_count), (98, 98, 98))
        self.assertEqual(b.unregistered, ())
        self.assertEqual(b.ghost, ())


if __name__ == "__main__":
    unittest.main()
