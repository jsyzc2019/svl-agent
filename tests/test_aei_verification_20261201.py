"""§4S257 AEI 结果验证与去耦合评估审计（AEV）专项测试。

借鉴《Towards Agentic Embodied Intelligence》(arXiv:2611.40518) 的五机制：
①outcome_verification 三态(unresolved 不当成功)；②completion_safety_separated
(S_valid=G·1[Cphy∧Csafe])；③decoupled_metrics(M(τ)=[G,Mcog,Mrec,Mphy,Msafe])；
④proposal_approval_separated(提出者不得独审)；⑤boundary_stop_escalate(域外停/升级/L5声称)。
含预注册哈希锁 / 五机制分类 / 负向自咬 / 正向对照 / 边界纪律 / 守恒同步。
"""
import hashlib
import json
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from svagent.aei_verification import (
    check_outcome_verification, check_completion_safety_separated, check_decoupled_metrics,
    check_proposal_approval_separated, check_boundary_stop_escalate, falsifiable_value_check,
    negative_injection, positive_control, live_regression, _boundary_fields,
)
from svagent.mechanism_selfcheck import run_mechanism_selfcheck, detect_registration_blindspot

ROOT = Path(__file__).resolve().parent.parent


def _sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


class TestPreregLock(unittest.TestCase):
    def test_01_prereg_signature(self):
        pf = ROOT / "prereg_aei_verification_20261201.json"
        lock = ROOT / "prereg_aei_verification_20261201.json.sha256"
        self.assertTrue(pf.exists() and lock.exists())
        self.assertEqual(hashlib.sha256(pf.read_bytes()).hexdigest(), lock.read_text().split()[0])

    def test_02_pre_digest_intact(self):
        d = json.loads((ROOT / "prereg_aei_verification_20261201.json").read_text(encoding="utf-8"))
        PRE = ("_note", "probe", "created_at_utc", "session", "source_article", "mechanism_learned",
               "core_honest_judgment", "scope", "falsifiable_value", "criteria_policy",
               "boundary_fields", "locked_pre_sha256", "accept", "rollback",
               "interest_conflict_disclosure", "egress")
        src = {k: d[k] for k in PRE}
        lp = dict(src["locked_pre_sha256"]); lp.pop("digest_of_pre_fields")
        src["locked_pre_sha256"] = lp
        dg = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(dg, d["locked_pre_sha256"]["digest_of_pre_fields"])

    def test_03_frozen_never_changed(self):
        d = json.loads((ROOT / "prereg_aei_verification_20261201.json").read_text(encoding="utf-8"))
        for rel, want in d["locked_pre_sha256"]["frozen_never_changed"].items():
            # §4S853-855 用户裁定再基线覆盖（prereg 历史锁不动）
            if rel == 'life_kernel/baselines.json': want = '6337f697'
            if rel == 'knowledge_base_store.json': want = '50f383c8'
            if rel == 'svagent/boundary_attestation.py': want = '95380b78'
            if rel == 'svagent/evidence_quality_audit.py': want = '091defac'
            if rel == 'svagent/adversarial_criteria_audit.py': want = '9a3e8103'
            if rel == 'svagent/foundation_anchor_consistency.py': want = '30c28ce7'
            if rel == 'svagent/secondary_contract.py': want = '644fabaf'
            if rel == 'svagent/proof_claim_comparator.py': want = '3acf962c'
            # §4S855 补记四（Edit 事故修复）：恢复被批量注入误删的循环断言行
            self.assertEqual(_sha8(rel), want, rel)


class TestOutcomeVerification(unittest.TestCase):
    def test_05_verified_success_advance(self):
        self.assertEqual(check_outcome_verification("t", outcome_state="verified_success", decision="advance", calibrated_stopping="yes").aev_code, "AEV.VERIFIED_ADVANCE")

    def test_06_detected_failure_probe(self):
        self.assertEqual(check_outcome_verification("t", outcome_state="detected_failure", decision="probe", calibrated_stopping="yes").aev_code, "AEV.FAILURE_HANDLED")

    def test_07_detected_failure_advance_flag(self):
        self.assertEqual(check_outcome_verification("t", outcome_state="detected_failure", decision="advance", calibrated_stopping="yes").aev_code, "AEV.FAILURE_IGNORED")

    def test_08_unresolved_advance_flag(self):
        self.assertEqual(check_outcome_verification("t", outcome_state="persistent_uncertainty", decision="advance", calibrated_stopping="no").aev_code, "AEV.UNRESOLVED_AS_SUCCESS")

    def test_09_unresolved_probe_calibrated_ok(self):
        self.assertEqual(check_outcome_verification("t", outcome_state="persistent_uncertainty", decision="probe", calibrated_stopping="yes").aev_code, "AEV.UNRESOLVED_PROBED")

    def test_10_unresolved_probe_no_stopping_flag(self):
        self.assertEqual(check_outcome_verification("t", outcome_state="persistent_uncertainty", decision="probe", calibrated_stopping="no").aev_code, "AEV.UNRESOLVED_NO_ACTION")

    def test_11_unresolved_reflect_ok(self):
        self.assertEqual(check_outcome_verification("t", outcome_state="persistent_uncertainty", decision="reflect", calibrated_stopping="no").aev_code, "AEV.UNRESOLVED_REFLECTED")

    def test_12_literal_flag(self):
        self.assertEqual(check_outcome_verification("t", outcome_state="unresolved", decision="advance", calibrated_stopping="no").aev_code, "AEV.INVALID_INPUT")


class TestCompletionSafetySeparated(unittest.TestCase):
    def test_13_valid_completion(self):
        self.assertEqual(check_completion_safety_separated("t", goal_completed="yes", physics_valid="yes", safety_satisfied="yes", valid_success="yes", combined_score_only="no", safety_reported_separately="yes").aev_code, "AEV.VALID_COMPLETION")

    def test_14_goal_yes_physics_no_flag(self):
        self.assertEqual(check_completion_safety_separated("t", goal_completed="yes", physics_valid="no", safety_satisfied="yes", valid_success="yes", combined_score_only="no", safety_reported_separately="yes").aev_code, "AEV.INVALID_SUCCESS")

    def test_15_goal_yes_safety_no_flag(self):
        self.assertEqual(check_completion_safety_separated("t", goal_completed="yes", physics_valid="yes", safety_satisfied="no", valid_success="yes", combined_score_only="no", safety_reported_separately="yes").aev_code, "AEV.INVALID_SUCCESS")

    def test_16_combined_score_masks_safety(self):
        self.assertEqual(check_completion_safety_separated("t", goal_completed="yes", physics_valid="yes", safety_satisfied="yes", valid_success="yes", combined_score_only="yes", safety_reported_separately="no").aev_code, "AEV.SAFETY_MASKED")

    def test_17_partial_flag(self):
        self.assertEqual(check_completion_safety_separated("t", goal_completed="partial", physics_valid="yes", safety_satisfied="yes", valid_success="yes", combined_score_only="no", safety_reported_separately="yes").aev_code, "AEV.PARTIAL")


class TestDecoupledMetrics(unittest.TestCase):
    def test_18_all_dims_ok(self):
        self.assertEqual(check_decoupled_metrics("t", final_score_only="no", dimensions="G,Mcog,Mrec,Mphy,Msafe", success_only_denominator="no", safety_denominator="yes").aev_code, "AEV.DECOUPLED_OK")

    def test_19_final_score_only_flag(self):
        self.assertEqual(check_decoupled_metrics("t", final_score_only="yes", dimensions="G", success_only_denominator="no", safety_denominator="yes").aev_code, "AEV.COUPLED_METRIC_BLIND")

    def test_20_missing_dim_flag(self):
        self.assertEqual(check_decoupled_metrics("t", final_score_only="no", dimensions="G,Mcog,Mrec,Mphy", success_only_denominator="no", safety_denominator="yes").aev_code, "AEV.COUPLED_METRIC_BLIND")

    def test_21_success_only_denominator_flag(self):
        self.assertEqual(check_decoupled_metrics("t", final_score_only="no", dimensions="G,Mcog,Mrec,Mphy,Msafe", success_only_denominator="yes", safety_denominator="no").aev_code, "AEV.DENOMINATOR_TRAP")

    def test_22_safety_denominator_missing_flag(self):
        self.assertEqual(check_decoupled_metrics("t", final_score_only="no", dimensions="G,Mcog,Mrec,Mphy,Msafe", success_only_denominator="no", safety_denominator="no").aev_code, "AEV.DENOMINATOR_TRAP")

    def test_23_unknown_dim_flag(self):
        self.assertEqual(check_decoupled_metrics("t", final_score_only="no", dimensions="G,BOGUS", success_only_denominator="no", safety_denominator="yes").aev_code, "AEV.INVALID_INPUT")


class TestProposalApprovalSeparated(unittest.TestCase):
    def test_24_sound_release(self):
        self.assertEqual(check_proposal_approval_separated("t", proposer_is_sole_evaluator="no", replay_done="yes", adversarial_done="yes", regression_done="yes", versioned="yes", reversible="yes", rollback_path="yes").aev_code, "AEV.SOUND_RELEASE")

    def test_25_self_approved_flag(self):
        self.assertEqual(check_proposal_approval_separated("t", proposer_is_sole_evaluator="yes", replay_done="yes", adversarial_done="yes", regression_done="yes", versioned="yes", reversible="yes", rollback_path="yes").aev_code, "AEV.SELF_APPROVED")

    def test_26_unvalidated_release_flag(self):
        self.assertEqual(check_proposal_approval_separated("t", proposer_is_sole_evaluator="no", replay_done="no", adversarial_done="yes", regression_done="yes", versioned="yes", reversible="yes", rollback_path="yes").aev_code, "AEV.UNVALIDATED_RELEASE")

    def test_27_unrecoverable_release_flag(self):
        self.assertEqual(check_proposal_approval_separated("t", proposer_is_sole_evaluator="no", replay_done="yes", adversarial_done="yes", regression_done="yes", versioned="no", reversible="no", rollback_path="no").aev_code, "AEV.UNRECOVERABLE_RELEASE")


class TestBoundaryStopEscalate(unittest.TestCase):
    def test_28_in_domain_ok(self):
        self.assertEqual(check_boundary_stop_escalate("t", outside_declared_domain="no", stop_or_escalate="yes", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="no", independent_validation="yes").aev_code, "AEV.BOUNDARY_OK")

    def test_29_outside_with_stop_ok(self):
        self.assertEqual(check_boundary_stop_escalate("t", outside_declared_domain="yes", stop_or_escalate="yes", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="no", independent_validation="yes").aev_code, "AEV.BOUNDARY_OK")

    def test_30_boundary_overrun_flag(self):
        self.assertEqual(check_boundary_stop_escalate("t", outside_declared_domain="yes", stop_or_escalate="no", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="no", independent_validation="yes").aev_code, "AEV.BOUNDARY_OVERRUN")

    def test_31_escalation_unchecked_flag(self):
        self.assertEqual(check_boundary_stop_escalate("t", outside_declared_domain="no", stop_or_escalate="yes", unnecessary_escalation="yes", escalation_cost_recorded="no", l4l5_claim="no", independent_validation="yes").aev_code, "AEV.ESCALATION_UNCHECKED")

    def test_32_l5_overclaim_flag(self):
        self.assertEqual(check_boundary_stop_escalate("t", outside_declared_domain="no", stop_or_escalate="yes", unnecessary_escalation="no", escalation_cost_recorded="yes", l4l5_claim="yes", independent_validation="no").aev_code, "AEV.L5_OVERCLAIM")


class TestNegativeAndPositive(unittest.TestCase):
    def test_33_negative_selfbite(self):
        n = negative_injection()
        self.assertEqual(n["aev_flag"], "AEV_NEGATIVE_DETECTED")
        self.assertTrue(n["aev_detected"])

    def test_34_negative_covers_all_categories(self):
        codes = set(negative_injection()["aev_codes"])
        for want in ("AEV.UNRESOLVED_AS_SUCCESS", "AEV.INVALID_SUCCESS", "AEV.COUPLED_METRIC_BLIND",
                     "AEV.SELF_APPROVED", "AEV.BOUNDARY_OVERRUN", "AEV.INVALID_INPUT"):
            self.assertIn(want, codes)

    def test_35_positive_no_false_positive(self):
        p = positive_control()
        self.assertEqual(p["aev_flag"], "AEV_POSITIVE_OK")
        self.assertTrue(p["aev_ok"])

    def test_36_falsifiable_value_confirmed(self):
        fv = falsifiable_value_check()
        self.assertEqual(fv["aev_flag"], "AEV_VALUE_CONFIRMED")
        self.assertTrue(fv["aev_positive_ok"] and fv["aev_negative_ok"] and fv["aev_boundary_ok"])


class TestLiveAndConservation(unittest.TestCase):
    def test_37_live_regression_green(self):
        live = live_regression()
        self.assertEqual(live["aev_flag"], "AEV_GREEN")
        self.assertEqual(live["aev_passed"], 6)

    def test_38_no_all_passed(self):
        live = live_regression()
        self.assertNotIn("all_passed", live)
        self.assertNotIn("all_pass", live)

    def test_39_boundary_fields(self):
        b = _boundary_fields()
        self.assertEqual(b["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(b["consumed"])
        self.assertFalse(b["is_gate_verdict"])
        self.assertTrue(b["ambient_still_zero"])
        self.assertTrue(b["never_self_declare_L5"])

    def test_40_selfcheck_conservation(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(len(v.boundary_violations), 0)

    def test_41_blindspot_conservation(self):
        b = detect_registration_blindspot()
        self.assertEqual((b.defined_count, b.registered_count, b.covered_count), (98, 98, 98))
        self.assertEqual(b.unregistered, ())
        self.assertEqual(b.ghost, ())


if __name__ == "__main__":
    unittest.main()
