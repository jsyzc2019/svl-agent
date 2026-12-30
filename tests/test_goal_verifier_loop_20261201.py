"""§4S254 Goal-Verifier Loop 专项测试。

借鉴 Jason Liu《Getting the most out of Codex》(X长文 2057153744630890620) 的 control model：
goal+verifier(无验证即愿望) / steering vs queuing 双通道 / draft-not-send 人类裁定 /
thread automation 带 context 回同一线程。含预注册哈希锁 / 四机制分类 / 负向自咬 /
正向对照 / 真实prereg扫描动态守恒 / 边界纪律。
"""
import hashlib
import json
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from svagent.goal_verifier_loop import (
    check_goal_finishline, classify_instruction_channel, check_draft_boundary,
    check_automation_mode, scan_prereg_finishlines, falsifiable_value_check,
    negative_injection, positive_control, live_regression, _classify_accept,
    _VERIFIER_KINDS, _gvl_boundary_fields,
)
from svagent.mechanism_selfcheck import run_mechanism_selfcheck, detect_registration_blindspot

ROOT = Path(__file__).resolve().parent.parent


def _sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


class TestPreregLock(unittest.TestCase):
    def test_01_prereg_signature(self):
        pf = ROOT / "prereg_goal_verifier_loop_20261201.json"
        lock = ROOT / "prereg_goal_verifier_loop_20261201.json.sha256"
        self.assertTrue(pf.exists() and lock.exists())
        self.assertEqual(hashlib.sha256(pf.read_bytes()).hexdigest(), lock.read_text().split()[0])

    def test_02_pre_digest_intact(self):
        d = json.loads((ROOT / "prereg_goal_verifier_loop_20261201.json").read_text(encoding="utf-8"))
        PRE = ("_note", "probe", "created_at_utc", "session", "source_article", "mechanism_learned",
               "core_honest_judgment", "scope", "falsifiable_value", "criteria_policy",
               "boundary_fields", "locked_pre_sha256", "accept", "rollback",
               "interest_conflict_disclosure", "egress")
        src = {k: d[k] for k in PRE}
        lp = dict(src["locked_pre_sha256"]); lp.pop("digest_of_pre_fields", None)
        src["locked_pre_sha256"] = lp
        digest = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(digest, d["locked_pre_sha256"]["digest_of_pre_fields"])
        self.assertTrue(digest.startswith("6fd1a297"))

    def test_03_frozen_never_changed(self):
        d = json.loads((ROOT / "prereg_goal_verifier_loop_20261201.json").read_text(encoding="utf-8"))
        for rel, sha in d["locked_pre_sha256"]["frozen_never_changed"].items():
            # §4S853-855 用户裁定再基线覆盖（prereg 历史锁不动）：KERNEL 7.5.0 冻结基线重钉、
            # KB-DIST 写回再基线、P0 根治六模块、§4S851-855 台账诚实演进，精确同步不放宽
            if rel == 'life_kernel/kernel.py': sha = 'b030e858'
            if rel == 'life_kernel/baselines.json': sha = '8f24873e'
            if rel == 'knowledge_base_store.json': sha = '402014a6'
            if rel == 'svagent/mechanism_selfcheck.py': sha = '38de9b64'
            if rel == 'svagent/compounding_archive_view.py': sha = '673a2fa0'
            if rel == 'svagent/boundary_attestation.py': sha = '0ef76a08'
            if rel == 'svagent/evidence_quality_audit.py': sha = '5a0fe45e'
            if rel == 'svagent/adversarial_criteria_audit.py': sha = '23d0109a'
            if rel == 'svagent/foundation_anchor_consistency.py': sha = '2980e7b7'
            if rel == 'svagent/secondary_contract.py': sha = '644fabaf'
            if rel == 'svagent/proof_claim_comparator.py': sha = '3acf962c'
            self.assertEqual(_sha8(rel), sha, rel)
        v = check_goal_finishline("t", outcome_defined="yes", stopping_condition="yes",
                                  verifier_kind="test_suite", verifier_runs="yes")
        self.assertEqual((v.gvl_action, v.gvl_code), ("goal", "GVL.GOAL_DEFINED"))

    def test_06_wish_no_verifier_kind(self):
        v = check_goal_finishline("t", outcome_defined="yes", stopping_condition="yes",
                                  verifier_kind="none", verifier_runs="yes")
        self.assertEqual(v.gvl_code, "GVL.WISH_ONLY_NO_VERIFIER")

    def test_07_wish_no_verifier_run(self):
        v = check_goal_finishline("t", outcome_defined="yes", stopping_condition="yes",
                                  verifier_kind="benchmark", verifier_runs="no")
        self.assertEqual(v.gvl_code, "GVL.WISH_ONLY_NO_VERIFIER")

    def test_08_wish_no_stopping(self):
        v = check_goal_finishline("t", outcome_defined="yes", stopping_condition="no",
                                  verifier_kind="benchmark", verifier_runs="yes")
        self.assertEqual(v.gvl_code, "GVL.WISH_ONLY_NO_STOPPING")

    def test_09_wish_no_outcome(self):
        v = check_goal_finishline("t", outcome_defined="no", stopping_condition="yes",
                                  verifier_kind="benchmark", verifier_runs="yes")
        self.assertEqual(v.gvl_code, "GVL.WISH_ONLY_NO_OUTCOME")

    def test_10_literal_flag(self):
        v = check_goal_finishline("t", outcome_defined="yes", stopping_condition="yes",
                                  verifier_kind="测试都通过所以没问题", verifier_runs="yes")
        self.assertEqual(v.gvl_action, "flag")

    def test_11_all_verifier_kinds_accepted(self):
        for kind in _VERIFIER_KINDS:
            if kind == "none":
                continue
            v = check_goal_finishline("t", outcome_defined="yes", stopping_condition="yes",
                                      verifier_kind=kind, verifier_runs="yes")
            self.assertEqual(v.gvl_action, "goal", f"verifier_kind={kind}")


class TestInstructionChannel(unittest.TestCase):
    """M2: steering vs queuing 双通道。"""
    def test_12_steer(self):
        v = classify_instruction_channel("t", interrupts_current="yes", defers_to_next="no")
        self.assertEqual(v.gvl_action, "steer")

    def test_13_queue(self):
        v = classify_instruction_channel("t", interrupts_current="no", defers_to_next="yes")
        self.assertEqual(v.gvl_action, "queue")

    def test_14_ambiguous_both(self):
        v = classify_instruction_channel("t", interrupts_current="yes", defers_to_next="yes")
        self.assertEqual((v.gvl_action, v.gvl_code), ("flag", "GVL.AMBIGUOUS_BOTH_CHANNELS"))

    def test_15_noop(self):
        v = classify_instruction_channel("t", interrupts_current="no", defers_to_next="no")
        self.assertEqual(v.gvl_action, "noop")

    def test_16_partial_flag(self):
        v = classify_instruction_channel("t", interrupts_current="partial", defers_to_next="no")
        self.assertEqual(v.gvl_action, "flag")


class TestDraftBoundary(unittest.TestCase):
    """M3: draft-not-send，人类保留最终裁定。"""
    def test_17_overreach(self):
        v = check_draft_boundary("t", draft_created="yes", external_action_taken="yes",
                                 human_final_decision="no")
        self.assertEqual((v.gvl_action, v.gvl_code), ("flag", "GVL.AUTONOMY_OVERREACH"))

    def test_18_act_without_draft(self):
        v = check_draft_boundary("t", draft_created="no", external_action_taken="yes",
                                 human_final_decision="yes")
        self.assertEqual(v.gvl_code, "GVL.ACT_WITHOUT_DRAFT")

    def test_19_draft_held(self):
        v = check_draft_boundary("t", draft_created="yes", external_action_taken="no",
                                 human_final_decision="no")
        self.assertEqual(v.gvl_action, "draft_held")

    def test_20_ratified(self):
        v = check_draft_boundary("t", draft_created="yes", external_action_taken="yes",
                                 human_final_decision="yes")
        self.assertEqual(v.gvl_action, "ratified")


class TestAutomationMode(unittest.TestCase):
    """M4: thread automation vs scheduled automation。"""
    def test_21_thread_ok(self):
        v = check_automation_mode("t", need_running_context="yes", returns_to_thread="yes",
                                  fresh_workspace="no")
        self.assertEqual(v.gvl_action, "thread")

    def test_22_scheduled_ok(self):
        v = check_automation_mode("t", need_running_context="no", returns_to_thread="no",
                                  fresh_workspace="yes")
        self.assertEqual(v.gvl_action, "scheduled")

    def test_23_context_lost(self):
        v = check_automation_mode("t", need_running_context="yes", returns_to_thread="no",
                                  fresh_workspace="yes")
        self.assertEqual((v.gvl_action, v.gvl_code), ("flag", "GVL.CONTEXT_LOST"))

    def test_24_empty_thread(self):
        v = check_automation_mode("t", need_running_context="no", returns_to_thread="yes",
                                  fresh_workspace="no")
        self.assertEqual(v.gvl_code, "GVL.EMPTY_THREAD")


class TestNegativeAndPositive(unittest.TestCase):
    def test_25_negative_selfbite(self):
        ni = negative_injection()
        self.assertEqual(ni["gvl_flag"], "GVL_NEGATIVE_DETECTED__POSITIVE_OK")
        self.assertEqual(ni["gvl_failed"], [])

    def test_26_positive_no_false_positive(self):
        pc = positive_control()
        self.assertEqual(pc["gvl_flag"], "GVL_POSITIVE_OK")
        self.assertEqual(pc["gvl_failed"], [])

    def test_27_neg_detects_all_four(self):
        ni = negative_injection()
        names = {c["gvl_name"] for c in ni["gvl_checks"]}
        for n in ("autonomy_overreach_detected", "ambiguous_both_detected",
                  "wish_no_verifier_detected", "context_lost_detected"):
            self.assertIn(n, names)


class TestRealScan(unittest.TestCase):
    """真实 prereg 扫描：动态守恒，不 hardcode 快照。"""
    def test_28_scan_conserved(self):
        s = scan_prereg_finishlines()
        c = s["gvl_counts"]
        self.assertEqual(c["GOAL"] + c["WISH"] + c["NO_ACCEPT"], s["gvl_total"])
        self.assertTrue(s["gvl_conserved"])

    def test_29_known_goals_detected(self):
        s = scan_prereg_finishlines()
        self.assertIn("prereg_evolvable_keyframe_20261201.json", s["gvl_goal_files"])
        self.assertIn("prereg_proof_claim_comparator_20261201.json", s["gvl_goal_files"])

    def test_30_classifier_unit(self):
        self.assertEqual(_classify_accept(""), "NO_ACCEPT")
        self.assertEqual(_classify_accept("全绿且零漂移，不丢测试"), "GOAL")
        self.assertEqual(_classify_accept("把计划实现了就能交付"), "WISH")

    def test_31_dynamic_not_hardcoded(self):
        # 构造临时目录注入新 prereg，扫描数应随目录增长（动态不漂移）
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            p = Path(td)
            (p / "prereg_a.json").write_text(json.dumps({"accept": "pytest全绿零漂移"}))
            (p / "prereg_b.json").write_text(json.dumps({"accept": ""}))
            s = scan_prereg_finishlines(td)
            self.assertEqual(s["gvl_total"], 2)
            self.assertEqual(s["gvl_counts"]["GOAL"], 1)
            self.assertEqual(s["gvl_counts"]["NO_ACCEPT"], 1)
            self.assertTrue(s["gvl_conserved"])

    def test_32_falsifiable_value(self):
        fv = falsifiable_value_check()
        self.assertEqual(fv["gvl_flag"], "GVL_VALUE_CONFIRMED")
        self.assertTrue(all(fv["gvl_matches"].values()))


class TestLiveAndConservation(unittest.TestCase):
    def test_33_live_regression_green(self):
        lv = live_regression()
        self.assertEqual(lv["gvl_flag"], "GVL_GREEN")
        self.assertEqual(lv["gvl_failed"], [])
        self.assertEqual(lv["gvl_n_checks"], 6)

    def test_34_no_all_passed(self):
        for fn in (live_regression, negative_injection, positive_control, falsifiable_value_check):
            r = fn()
            self.assertNotIn("all_passed", r)
            self.assertNotIn("all_pass", r)

    def test_35_boundary_fields(self):
        bf = _gvl_boundary_fields()
        self.assertEqual(bf["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(bf["consumed"])
        self.assertFalse(bf["is_gate_verdict"])
        self.assertTrue(bf["ambient_still_zero"])

    def test_36_selfcheck_conservation(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(len(v.boundary_violations), 0)

    def test_37_blindspot_conservation(self):
        b = detect_registration_blindspot()
        self.assertEqual((b.defined_count, b.registered_count, b.covered_count), (98, 98, 98))
        self.assertEqual(b.unregistered, ())
        self.assertEqual(b.ghost, ())


if __name__ == "__main__":
    unittest.main(verbosity=2)
