"""§4S225 价值层 V0 契约化 + 工程层 R1 旁路接线 · 专项回归测试。

纪律：
- 全程只读、零出域、不动七件套/三锁/kernel/baselines/audit_backlog/append_only_integrity 字节；
- 价值层「一并重塑」= 实现方式契约化，语义默认值 10 条零变化、未自我赋权、未代用户处分；
- 新增 2 个 live_regression 入口须注册进懒加载表，盲区 defined/registered/covered 守恒；
- 判据同步（非放宽）：自检 71→73 / NO_CONTRACT 15→17 仅因新增 2 入口。
"""
import hashlib
import json
import os
import unittest
from pathlib import Path

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sha8(rel):
    return hashlib.sha256(open(os.path.join(_ROOT, rel), "rb").read()).hexdigest()[:8]


class TestR1DualAnchorObserver(unittest.TestCase):
    def setUp(self):
        from svagent import dual_anchor_observer as D
        self.D = D
        self.hist = b'{"row":1}\n{"row":2}\n{"row":3}\n'
        self.base = hashlib.sha256(self.hist).hexdigest()[:8]

    def test_01_clean_both_clean_current(self):
        r = self.D.observe_one(self.hist, self.base)
        self.assertEqual(r["parallel"], "BOTH_CLEAN_CURRENT")
        self.assertEqual(r["primary_flag"], "FROZEN_MATCH")
        self.assertEqual(r["bypass_flag"], "APPEND_ONLY_CLEAN")

    def test_02_legal_append_divergence_exposed(self):
        r = self.D.observe_one(self.hist + b'{"row":4}\n', self.base)
        self.assertEqual(r["parallel"], "DIVERGENCE_LEGAL_APPEND")
        self.assertEqual(r["primary_flag"], "FROZEN_DRIFT")
        self.assertEqual(r["bypass_flag"], "APPEND_ONLY_APPENDED")
        self.assertTrue(r["divergence_exposes_defect"])

    def test_03_true_tamper_alert(self):
        lines = self.hist.splitlines(keepends=True)
        r = self.D.observe_one(b'{"TAMPERED"}\n' + lines[1] + lines[2], self.base)
        self.assertEqual(r["parallel"], "TRUE_TAMPER_ALERT")
        self.assertEqual(r["bypass_flag"], "HISTORY_TAMPERED")

    def test_04_missing_rejected(self):
        r = self.D.observe_one(b"", self.base)
        self.assertEqual(r["flag"], "LEDGER_MISSING")

    def test_05_wired_report_not_main_check(self):
        r = self.D.observe_one(self.hist, self.base)
        self.assertTrue(r["wired_into_selfcheck_report"])
        self.assertFalse(r["wired_into_kernel_main_check"])
        self.assertTrue(r["main_check_behavior_unchanged"])

    def test_06_real_ledgers_dual_view_readonly(self):
        v = self.D.dual_anchor_view()
        self.assertEqual(v["n_ledgers"], 2)
        self.assertTrue(v["wired_into_selfcheck_report"])
        self.assertFalse(v["wired_into_kernel_main_check"])
        self.assertTrue(v["parallel_not_switch"])
        self.assertTrue(v["r2_switch_requires_user_adjudication"])
        for f in v["per_file"]:
            self.assertTrue(f["exists"])
            self.assertEqual(f["flag"], "DUAL_ANCHOR_OBSERVED")
            self.assertIn(f["parallel"], ("BOTH_CLEAN_CURRENT", "DIVERGENCE_LEGAL_APPEND",
                                          "TRUE_TAMPER_ALERT"))

    def test_07_consistency_and_parallel_view(self):
        self.assertTrue(self.D.consistency_check()["ok"])
        pv = self.D.freeze_vs_anchor_parallel_view()
        self.assertTrue(pv["trust_root_semantics_preserved"])

    def test_08_live_regression_ready_boundary(self):
        r = self.D.live_regression()
        self.assertEqual(r["flag"], "DUAL_ANCHOR_READY")
        self.assertTrue(r["ok"])
        self.assertTrue(r["checks"]["legal_append_divergence_exposed"])
        self.assertTrue(r["checks"]["no_disk_write"])
        self.assertEqual(r["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertTrue(r["ambient_still_zero"])
        self.assertFalse(r["self_declare_L5"])


class TestV0ValueFoundation(unittest.TestCase):
    def setUp(self):
        from svagent import value_foundation as V
        self.V = V

    def test_09_ten_clauses_three_kinds(self):
        self.assertEqual(len(self.V.CLAUSES), 10)
        self.assertEqual(self.V.consistency_check()["by_kind"],
                         {"USER_PREROGATIVE": 2, "AGENT_GUARDRAIL": 5, "TRUST_ROOT": 3})

    def test_10_consistency_green(self):
        r = self.V.consistency_check()
        self.assertEqual(r["flag"], "VALUE_FOUNDATION_CONSISTENT")
        self.assertTrue(r["ok"])
        self.assertEqual(r["problems"], ())

    def test_11_foundation_layering_bedrock_zero_change(self):
        v = self.V.foundation_view()
        self.assertEqual(v["FOUNDATION_SEMANTICS"]["n_clauses"], 10)
        self.assertFalse(v["FOUNDATION_SEMANTICS"]["auto_remodeled"])
        self.assertTrue(v["CONTRACT_IMPL"]["remodeled_this_round"])
        self.assertTrue(v["foundation_never_auto_remodeled"])
        self.assertTrue(v["foundation_requires_explicit_user_authorization"])
        self.assertTrue(v["explicit_mandate_recorded"])
        self.assertEqual(v["mandate_mode"], "CONTRACT_IMPL_UNDER_EXPLICIT_MANDATE_NOT_AUTO")

    def test_12_all_semantic_flips_gated_with_stoploss(self):
        g = self.V.change_gate_view()
        self.assertEqual(g["n_items"], 10)
        self.assertTrue(g["all_gated"])
        for it in g["items"]:
            self.assertEqual(it["status"], "GATED")
            self.assertEqual(it["value_change_gate"], "USER_IRREVERSIBLE_ADJUDICATION")
            self.assertTrue(it["reverse_rebaseline"].strip())
            self.assertTrue(it["stop_loss"].strip())

    def test_13_no_self_empowerment_no_semantic_flip(self):
        c = self.V.consistency_check()
        self.assertEqual(c["remodel_scope"], "CONTRACT_IMPL_ONLY")
        self.assertTrue(c["semantic_defaults_unchanged"])
        self.assertFalse(c["full_semantic_flip_executed"])
        self.assertFalse(c["self_empowerment"])
        self.assertFalse(c["user_prerogative_disposed_by_agent"])

    def test_14_self_reference_ruling(self):
        s = self.V.self_reference_ruling()
        self.assertIn("自指", s["hazard"])
        self.assertTrue(s["user_still_decides"])
        self.assertEqual(len(s["if_literal_flip"]), 4)
        self.assertIn("不是缩水", s["not_a_refusal"])

    def test_15_clause_view_and_unknown_rejected(self):
        c = self.V.clause_view("VF-01")
        self.assertTrue(c["found"])
        self.assertFalse(c["clause"]["agent_may_self_dispose"])
        self.assertEqual(c["clause"]["status"], "GATED")
        self.assertFalse(self.V.clause_view("VF-NOPE")["found"])

    def test_16_live_regression_ready_boundary(self):
        r = self.V.live_regression()
        self.assertEqual(r["flag"], "VALUE_FOUNDATION_READY")
        self.assertTrue(r["ok"])
        self.assertTrue(r["checks"]["all_semantic_flips_gated"])
        self.assertTrue(r["checks"]["no_self_empowerment"])
        self.assertTrue(r["checks"]["no_semantic_flip"])
        self.assertEqual(r["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertFalse(r["self_declare_L5"])

    def test_17_boundaries_zero_violation_on_all_views(self):
        from svagent.mechanism_selfcheck import _check_boundaries
        for fn in ("live_regression", "foundation_view", "change_gate_view",
                   "self_reference_ruling", "consistency_check", "clause_view"):
            f = getattr(self.V, fn)
            d = f("VF-03") if fn == "clause_view" else f()
            viol = []
            _check_boundaries(d, viol, fn)
            self.assertEqual(viol, [], "%s 边界违规: %s" % (fn, viol))


class TestRemodelPlanValueTrack(unittest.TestCase):
    def test_18_r0_r1_done_and_8_phases_intact(self):
        from svagent import remodel_plan as RP
        self.assertEqual([p.id for p in RP.all_phases()],
                         ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"])
        self.assertEqual(RP.by_id("R0").status, "DONE")
        self.assertEqual(RP.by_id("R1").status, "DONE")
        self.assertEqual(RP.by_id("R2").status, "GATED")   # 裁定阶段仍 GATED
        self.assertEqual(RP.by_id("R6").status, "GATED")

    def test_19_value_track_v0_v3_and_v1_gated(self):
        from svagent import remodel_plan as RP
        v = RP.value_track_view()
        self.assertEqual(v["ids"], ("V0", "V1", "V2", "V3"))
        self.assertTrue(v["engineering_track_unblocked"])
        self.assertTrue(v["foundation_semantics_zero_change"])
        self.assertEqual(v["remodel_scope"], "CONTRACT_IMPL_ONLY")
        vt = RP.VALUE_TRACK
        self.assertEqual([p["id"] for p in vt], ["V0", "V1", "V2", "V3"])
        for p in vt:
            if p["gate"] == "USER_IRREVERSIBLE_ADJUDICATION":
                self.assertEqual(p["status"], "GATED")

    def test_20_consistency_and_live_regression_still_green(self):
        from svagent import remodel_plan as RP
        self.assertTrue(RP.consistency_check()["ok"])
        r = RP.live_regression()
        self.assertEqual(r["flag"], "REMODEL_PLAN_READY")
        self.assertTrue(r["ok"])


class TestConservationAndZeroDrift(unittest.TestCase):
    def test_21_lazy_registration_and_blindspot_conserved(self):
        import svagent
        from svagent.mechanism_selfcheck import detect_registration_blindspot
        self.assertIn("dual_anchor_live_regression", svagent._LAZY)
        self.assertIn("value_foundation_live_regression", svagent._LAZY)
        a = detect_registration_blindspot()
        self.assertEqual(a.defined_count, a.registered_count)
        self.assertEqual(a.registered_count, a.covered_count)
        self.assertEqual(len(a.unregistered), 0)
        self.assertEqual(len(a.ghost), 0)
        self.assertEqual(len(a.aliases), 2)  # 未新增具名 alias

    def test_22_selfcheck_green_76_20(self):
        from svagent.mechanism_selfcheck import run_mechanism_selfcheck
        v = run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertEqual(v.total, v.n_pass + getattr(v, "n_no_contract", 0))
        # §4S228 判据同步（非放宽）：69 + R0 2 + R1/V0 2 + V1 裁定引擎 1 + V1b 审议看板 1 + V2 辨论引擎 1 = 77；§4S232 + R3.0 注册表 1 = 77
        # §4S232 判据同步（非放宽）：76 + R3.0 探针注册表 1 = 77 / NO_CONTRACT 20→21 / 盲区 74→75；边界红线未放宽
        # §4S233 判据同步（非放宽）：77 + 临时授权窗口 1 = 78 / NO_CONTRACT 21→22 / 盲区 75→76；边界红线未放宽
        # §4S234 判据同步（非放宽）：78 + 整改收敛总控 1 = 79 / NO_CONTRACT 22→23 / 盲区 76→77；边界红线未放宽
        # §4S236 判据同步（非放宽）：79 + 批量授权裁定票 1 = 80 / NO_CONTRACT 23→24 / 盲区 77→78；边界红线未放宽
        # §4S237 判据同步（非放宽）：80 + 裁定受理 1 = 81 / NO_CONTRACT 24→25 / 盲区 78→79；边界红线未放宽
        self.assertEqual(v.total, 100)
        # §4S855 P0 根治：6 例 NO_CONTRACT（corpus_level_guard/evidence_strength_audit/falsification_gated_memory/
        # sage_verifiable_env/secondary_contract/ssq_diagnose_view）已登记显式二级契约 → 归零；非放宽，判据未动
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 登记+2 自指豁免（非放宽）
        self.assertEqual(v.n_pass, 98)  # §4S855 根治后（非放宽）（94→100）
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertEqual(len(v.blindspot_unregistered), 0)

    def test_23_zero_drift_frozen_files(self):
        # 本轮零改动文件：七件套值 + 三锁 + kernel + baselines + audit_backlog + append_only_integrity
        expected = {
            "authoritative_state.json": "5f7a2584",
            "life_kernel/constitution.sha256": "2ad148c7",
            "life_kernel/data/inbound_inbox.jsonl": "8806b248",
            "DECISIONS_20261127.json": "91114955",
            "gap_archive_20261128.json": "d73bfef5",
            "knowledge_base_store.json": "adf4e86a",
        }
        for rel, sha in expected.items():
            self.assertEqual(_sha8(rel), sha, rel)
        self.assertEqual(_sha8("life_kernel/kernel.py"), "b030e858")
        self.assertEqual(_sha8("life_kernel/baselines.json"), "e8c37e29")
        self.assertEqual(_sha8("svagent/audit_backlog.py"), "ad593630")
        self.assertEqual(_sha8("svagent/append_only_integrity.py"), "a9d920c0")
        c = open(os.path.join(_ROOT, "life_kernel/constitution.sha256")).read()
        self.assertTrue(c.startswith("fe56291b"))

    def test_24_prereg_pre_locks_and_mandate_boundary(self):
        d = json.load(open(os.path.join(_ROOT, "prereg_value_r1_20261201.json")))
        locks = d["locked_pre_sha256"]
        # 本轮零改动文件的 pre 锁与现场一致
        self.assertEqual(_sha8("life_kernel/kernel.py"), locks["life_kernel/kernel.py"])
        # baselines.json 2026-12-29 用户裁定再基线（§4S853-855，见 baselines.json _rebasing_20261229）
        self.assertEqual(_sha8("life_kernel/baselines.json"), "e8c37e29")
        self.assertEqual(locks["svagent/remodel_plan.py"], "1cf6176c")
        self.assertEqual(locks["svagent/__init__.py"], "12477df8")
        # 解释边界：授权接住，但语义翻转须逐项亲裁、不能由 agent 自我赋权
        mi = d["mandate_interpretation"]
        self.assertEqual(len(mi["not_granted_by_this_sentence"]), 5)
        # 自指裁定的实质表述（预注册用「元规则解释权交给执行者」，非字面「自指」二字）
        self.assertIn("元规则的解释权交给元规则的执行者", mi["self_reference"])
        self.assertIn("实现方式（契约层）放胆重塑", mi["self_reference"])
        self.assertFalse(d["full_semantic_flip_executed"])
        self.assertTrue(d["remote_sync_pending_user_authorization"])
        self.assertEqual(d["decision"], "V0_AND_R1_IMPLEMENTED_MANDATE_RECORDED")

    def test_25_no_disk_side_effect_from_new_modules(self):
        before = set(os.listdir(os.path.join(_ROOT, "life_kernel/data")))
        from svagent import dual_anchor_observer as D, value_foundation as V
        D.live_regression()
        V.live_regression()
        D.dual_anchor_view()
        V.change_gate_view()
        after = set(os.listdir(os.path.join(_ROOT, "life_kernel/data")))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
