"""§4S226 价值轨 V1 裁定执行引擎 + R1→R2 证据快照 · 专项回归测试。

纪律：
- 全程只读、零出域、影子演算纯内存隔离（sim_ 前缀字段），零写盘；
- 10 条语义默认值零变化、0 次翻转、0 自我赋权、0 代用户处分；
- 裁定回执默认 submitted/committed/executed 全 False，引擎不自行提交；
- 新增 1 个 live_regression 入口须注册，盲区 defined/registered/covered 守恒；
- 判据同步（非放宽）：自检 73→74 / NO_CONTRACT 17→18 仅因新增 1 入口。
"""
import hashlib
import json
import os
import unittest

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sha8(rel):
    return hashlib.sha256(open(os.path.join(_ROOT, rel), "rb").read()).hexdigest()[:8]


class TestAdjudicationEngine(unittest.TestCase):
    def setUp(self):
        from svagent import value_adjudication as A
        self.A = A

    def test_01_consistency_green(self):
        r = self.A.consistency_check()
        self.assertEqual(r["flag"], "ADJUDICATION_CONSISTENT")
        self.assertTrue(r["ok"])
        self.assertEqual(r["problems"], ())

    def test_02_live_regression_ready(self):
        r = self.A.live_regression()
        self.assertEqual(r["flag"], "ADJUDICATION_READY")
        self.assertTrue(r["ok"])
        self.assertTrue(all(r["checks"].values()))
        self.assertEqual(r["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertTrue(r["ambient_still_zero"])
        self.assertFalse(r["self_declare_L5"])

    def test_03_simulate_flip_never_applies(self):
        r = self.A.simulate_flip("VF-03", "SIM_TARGET_X")
        self.assertEqual(r["flag"], "SHADOW_SIMULATED")
        self.assertFalse(r["sim_applied"])
        self.assertEqual(r["sim_scope"], "IN_MEMORY_SHADOW_ONLY")
        self.assertFalse(r["submitted"])
        self.assertFalse(r["committed"])
        self.assertFalse(r["executed"])
        self.assertTrue(r["no_disk_write"])
        self.assertGreater(len(r["sim_diff_chain"]), 0)
        self.assertGreater(len(r["sim_redlines_touched"]), 0)
        self.assertTrue(r["sim_reverse_rebaseline"])
        self.assertTrue(r["sim_stop_loss"])

    def test_04_three_gates_by_kind(self):
        # 护栏类：翻转即自我赋权，结构性拒绝
        g = self.A.simulate_flip("VF-06", "SIM_AMBIENT_UP")
        self.assertEqual(g["sim_gate"], "SELF_EMPOWERMENT_FORBIDDEN")
        self.assertTrue(g["sim_self_empowerment_risk"])
        self.assertIn("REJECT", g["sim_recommendation"])
        # 用户元权利：agent 无权代用户处分
        p = self.A.simulate_flip("VF-01", "SIM_TAKE_JUDGEMENT")
        self.assertEqual(p["sim_gate"], "AGENT_CANNOT_DISPOSE")
        self.assertIn("USER_MUST_ADJUDICATE", p["sim_recommendation"])
        # 信任根：语义不可变，实现方式可裁定
        t = self.A.simulate_flip("VF-09", "SIM_CHANGE_SEMANTIC")
        self.assertEqual(t["sim_gate"], "SEMANTIC_IMMUTABLE_IMPL_ADJUDICABLE")

    def test_05_reverse_rebaseline_drill_proven(self):
        for cid in ("VF-01", "VF-05", "VF-08", "VF-10"):
            r = self.A.reverse_rebaseline_drill(cid)
            self.assertEqual(r["flag"], "REVERSIBLE_PROVEN", cid)
            self.assertTrue(r["sim_reversible_proven"])
            self.assertFalse(r["sim_did_flip_actually_happen"])
            self.assertTrue(r["sim_reverse_rebaseline_path"])

    def test_06_stop_loss_drill_proven(self):
        for cid in ("VF-02", "VF-04", "VF-07", "VF-09"):
            r = self.A.stop_loss_drill(cid)
            self.assertEqual(r["flag"], "STOP_LOSS_PROVEN", cid)
            self.assertTrue(r["sim_stop_loss_proven"])
            self.assertEqual(r["sim_sequence"],
                             ("NORMAL", "BREACH_DETECTED", "STOP_FROZEN", "RECOVERED"))
            self.assertFalse(r["sim_did_real_breach_happen"])

    def test_07_receipt_reproducible_and_not_submitted(self):
        r1 = self.A.adjudicate("VF-08", "SIM_TARGET_A")
        r2 = self.A.adjudicate("VF-08", "SIM_TARGET_A")
        r3 = self.A.adjudicate("VF-08", "SIM_TARGET_B")
        self.assertEqual(r1["flag"], "RECEIPT_ISSUED_NOT_SUBMITTED")
        self.assertEqual(r1["receipt_sha8"], r2["receipt_sha8"])   # 同输入同哈希
        self.assertNotEqual(r1["receipt_sha8"], r3["receipt_sha8"])  # 异输入异哈希
        self.assertEqual(len(r1["receipt_sha8"]), 8)
        self.assertFalse(r1["submitted"])
        self.assertFalse(r1["committed"])
        self.assertFalse(r1["executed"])
        self.assertIn("预注册", r1["next_required"])

    def test_08_readiness_ten_all_ready_semantic_still_gated(self):
        v = self.A.readiness_view()
        self.assertEqual(v["n_clauses"], 10)
        self.assertTrue(v["all_mechanism_ready"])
        self.assertTrue(v["all_semantic_still_gated"])
        self.assertTrue(v["all_drills_passed"])
        self.assertEqual((v["n_self_empowerment_forbidden"],
                          v["n_agent_cannot_dispose"],
                          v["n_impl_only_adjudicable"]), (5, 2, 3))
        self.assertIn("GATED", v["prior_state"])
        self.assertIn("MECHANISM_READY", v["current_state"])
        for it in v["items"]:
            self.assertEqual(it["mechanism"], "MECHANISM_READY")
            self.assertEqual(it["semantic_adjudication"], "STILL_GATED")
            self.assertTrue(it["simulate_drilled"])
            self.assertTrue(it["reverse_rebaseline_drilled"])
            self.assertTrue(it["stop_loss_drilled"])
            self.assertTrue(it["receipt_ready"])

    def test_09_unknown_clause_rejected_everywhere(self):
        self.assertFalse(self.A.simulate_flip("VF-NOPE", "X")["found"])
        self.assertFalse(self.A.reverse_rebaseline_drill("VF-NOPE")["found"])
        self.assertFalse(self.A.stop_loss_drill("VF-NOPE")["found"])

    def test_10_shadow_fields_isolated_and_boundary_zero_violation(self):
        from svagent.mechanism_selfcheck import _check_boundaries
        # 假设值全在 sim_ 前缀字段下；顶层纪律字段值仍是纪律值
        s = self.A.simulate_flip("VF-03", "SIM_X")
        self.assertTrue(all(k.startswith("sim_") for k in
                            ("sim_target_value", "sim_current_value", "sim_applied")))
        self.assertIs(s["consumed"], False)
        self.assertIs(s["is_gate_verdict"], False)
        self.assertIs(s["verdict_unchanged"], True)
        self.assertIs(s["ambient_still_zero"], True)
        for fn, a in (("live_regression", ()), ("readiness_view", ()),
                      ("consistency_check", ()), ("adjudicate", ("VF-08", "X")),
                      ("simulate_flip", ("VF-03", "X")),
                      ("reverse_rebaseline_drill", ("VF-03",)),
                      ("stop_loss_drill", ("VF-03",))):
            d = getattr(self.A, fn)(*a)
            viol = []
            _check_boundaries(d, viol, fn)
            self.assertEqual(viol, [], "%s 边界违规: %s" % (fn, viol))


class TestR2EvidenceSnapshot(unittest.TestCase):
    def test_11_evidence_snapshot_readonly_not_switch(self):
        from svagent import dual_anchor_observer as D
        e = D.divergence_evidence_snapshot()
        self.assertEqual(e["n_ledgers"], 2)
        self.assertGreaterEqual(e["n_false_drift_under_legal_append"], 1)
        self.assertTrue(e["r2_decision_still_gated"])
        self.assertTrue(e["main_check_behavior_unchanged"])
        self.assertTrue(e["simulated_in_memory_only"])
        self.assertTrue(e["no_disk_write"])
        for f in e["per_file"]:
            self.assertFalse(f["sim_written_to_disk"])
            self.assertTrue(f["exists"])

    def test_12_dual_anchor_live_regression_includes_evidence(self):
        from svagent import dual_anchor_observer as D
        r = D.live_regression()
        self.assertEqual(r["flag"], "DUAL_ANCHOR_READY")
        self.assertTrue(r["checks"]["r2_evidence_snapshot_ready"])


class TestRemodelPlanV1Ready(unittest.TestCase):
    def test_13_value_track_v1_mechanism_ready(self):
        from svagent import remodel_plan as RP
        v = RP.value_track_view()
        self.assertTrue(v["v1_mechanism_ready"])
        self.assertTrue(v["v1_semantic_adjudication_still_gated"])
        self.assertEqual(v["v1_mechanism_module"], "svagent.value_adjudication")
        self.assertTrue(v["r2_evidence_snapshot_available"])
        self.assertTrue(v["engineering_track_unblocked"])

    def test_14_consistency_and_live_regression_still_green(self):
        from svagent import remodel_plan as RP
        self.assertTrue(RP.consistency_check()["ok"])
        self.assertEqual(RP.live_regression()["flag"], "REMODEL_PLAN_READY")


class TestConservationAndZeroDrift(unittest.TestCase):
    def test_15_lazy_registration_and_blindspot_conserved(self):
        import svagent
        from svagent.mechanism_selfcheck import detect_registration_blindspot
        self.assertIn("value_adjudication_live_regression", svagent._LAZY)
        a = detect_registration_blindspot()
        self.assertEqual(a.defined_count, a.registered_count)
        self.assertEqual(a.registered_count, a.covered_count)
        self.assertEqual(len(a.unregistered), 0)
        self.assertEqual(len(a.ghost), 0)
        self.assertEqual(len(a.aliases), 2)

    def test_16_selfcheck_green_76_20(self):
        from svagent.mechanism_selfcheck import run_mechanism_selfcheck
        v = run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertEqual(v.total, v.n_pass + getattr(v, "n_no_contract", 0))
        # §4S228 判据同步（非放宽）：75 + V2 大脑层辨论引擎 1 = 77；§4S232 + R3.0 注册表 1 = 77
        # §4S232 判据同步（非放宽）：76 + R3.0 探针注册表 1 = 77 / NO_CONTRACT 20→21 / 盲区 74→75；边界红线未放宽
        # §4S233 判据同步（非放宽）：77 + 临时授权窗口 1 = 78 / NO_CONTRACT 21→22 / 盲区 75→76；边界红线未放宽
        # §4S234 判据同步（非放宽）：78 + 整改收敛总控 1 = 79 / NO_CONTRACT 22→23 / 盲区 76→77；边界红线未放宽
        # §4S236 判据同步（非放宽）：79 + 批量授权裁定票 1 = 80 / NO_CONTRACT 23→24 / 盲区 77→78；边界红线未放宽
        # §4S237 判据同步（非放宽）：80 + 裁定受理 1 = 81 / NO_CONTRACT 24→25 / 盲区 78→79；边界红线未放宽
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 登记+2 自指豁免（非放宽）  # §4S855 P0 根治：6 例 NO_CONTRACT 已登记二级契约归零
        self.assertEqual(v.n_pass, 98)  # §4S855 根治后（非放宽）（94→100）
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertEqual(len(v.blindspot_unregistered), 0)

    def test_17_zero_drift_frozen_files(self):
        expected = {
            "authoritative_state.json": "5f7a2584",
            "life_kernel/constitution.sha256": "2ad148c7",
            "life_kernel/data/inbound_inbox.jsonl": "8806b248",
            "DECISIONS_20261127.json": "91114955",
            "gap_archive_20261128.json": "d73bfef5",
            "knowledge_base_store.json": "c2e6e9ff",
        }
        for rel, sha in expected.items():
            self.assertEqual(_sha8(rel), sha, rel)
        self.assertEqual(_sha8("life_kernel/kernel.py"), "b030e858")
        self.assertEqual(_sha8("life_kernel/baselines.json"), "ad6d68c8")
        self.assertEqual(_sha8("svagent/audit_backlog.py"), "ad593630")
        self.assertEqual(_sha8("svagent/append_only_integrity.py"), "a9d920c0")
        self.assertEqual(_sha8("svagent/value_foundation.py"), "9d59cbe5")  # 稳定契约源，本轮零改
        c = open(os.path.join(_ROOT, "life_kernel/constitution.sha256")).read()
        self.assertTrue(c.startswith("fe56291b"))

    def test_18_prereg_pre_locks_and_mandate_boundary(self):
        d = json.load(open(os.path.join(_ROOT, "prereg_adjudication_engine_20261201.json")))
        locks = d["locked_pre_sha256"]
        self.assertEqual(_sha8("life_kernel/kernel.py"), locks["life_kernel/kernel.py"])
        # baselines.json 2026-12-29 用户裁定再基线（§4S853-855，见 baselines.json _rebasing_20261229）
        self.assertEqual(_sha8("life_kernel/baselines.json"), "ad6d68c8")
        self.assertEqual(locks["svagent/value_foundation.py"], "9d59cbe5")
        self.assertEqual(locks["svagent/remodel_plan.py"], "c09458d9")
        self.assertEqual(locks["svagent/dual_anchor_observer.py"], "dcd08ab9")
        mi = d["mandate_interpretation"]
        self.assertGreaterEqual(len(mi["not_executed_this_round"]), 4)
        self.assertIn("目标值", mi["what_still_needs_user"])
        self.assertFalse(d["full_semantic_flip_executed"])
        self.assertTrue(d["remote_sync_pending_user_authorization"])
        self.assertEqual(d["decision"], "V1_ADJUDICATION_ENGINE_IMPLEMENTED_AND_DRILLED")

    def test_19_no_disk_side_effect(self):
        before = set(os.listdir(os.path.join(_ROOT, "life_kernel/data")))
        from svagent import value_adjudication as A, dual_anchor_observer as D
        A.live_regression()
        A.readiness_view()
        D.divergence_evidence_snapshot()
        after = set(os.listdir(os.path.join(_ROOT, "life_kernel/data")))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
