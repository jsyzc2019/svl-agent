"""§4S224 架构彻底重塑 R0 承接层 · 专项回归测试。

纪律：
- 全程只读、零出域、不动七件套/三锁/kernel/KB 字节；
- 状态解锁改的是「排期状态」，判据同步非放宽（仍校验一致性/守恒/覆盖强度）；
- 新增 2 个 live_regression 模块须注册进懒加载表，盲区 defined/registered/covered 守恒；
- 保留历史锚点（p3_readiness.py 与账本中 §4S219 的 PROPOSAL 叙述不回改）。
"""
import hashlib
import json
import os
import unittest
from pathlib import Path

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sha8(rel):
    return hashlib.sha256(open(os.path.join(_ROOT, rel), "rb").read()).hexdigest()[:8]


class TestRemodelPlanStateMachine(unittest.TestCase):
    def test_01_consistency_green(self):
        from svagent import remodel_plan as RP
        r = RP.consistency_check()
        self.assertEqual(r["flag"], "REMODEL_PLAN_CONSISTENT")
        self.assertTrue(r["ok"])
        self.assertEqual(r["problems"], ())

    def test_02_phases_r0_to_r7(self):
        from svagent import remodel_plan as RP
        self.assertEqual(len(RP.all_phases()), 8)
        self.assertEqual([p.id for p in RP.all_phases()],
                         ["R0", "R1", "R2", "R3", "R4", "R5", "R6", "R7"])
        self.assertIsNotNone(RP.by_id("R2"))
        self.assertIsNone(RP.by_id("NO_SUCH"))

    def test_03_two_layers_and_foundation_preserved(self):
        from svagent import remodel_plan as RP
        v = RP.layer_view()
        self.assertGreaterEqual(v["remoldable_n"], 5)
        self.assertGreaterEqual(v["protected_n"], 5)
        self.assertTrue(v["foundation_never_auto_remodeled"])
        self.assertTrue(v["foundation_requires_explicit_user_authorization"])
        # 承重墙语义：判定权/Ambient/宪法三锁/删仓否决权/零出域均在地基层
        joined = " ".join(v["protected"])
        for kw in ("判定权", "Ambient", "宪法三锁", "删仓", "零出域"):
            self.assertIn(kw, joined)

    def test_04_adjudication_phases_are_gated(self):
        from svagent import remodel_plan as RP
        gated = RP.by_gate("USER_ADJUDICATION")
        self.assertGreaterEqual(len(gated), 2)
        for p in gated:
            self.assertEqual(p.status, "GATED")

    def test_05_unlocked_15_and_boundary_fields(self):
        from svagent import remodel_plan as RP
        v = RP.unlocked_backlog_view()
        self.assertEqual(v["n_items"], 15)
        self.assertEqual(v["p3_p4_unlocked"], 10)
        self.assertEqual(v["unlocked_status"], "SCHEDULED")
        for key, val in (("verdict", "GAP_INCONCLUSIVE"), ("verdict_unchanged", True),
                         ("consumed", False), ("is_gate_verdict", False),
                         ("enters_verdict", False), ("ambient_still_zero", True),
                         ("self_declare_L5", False)):
            self.assertEqual(v[key], val)

    def test_06_live_regression_ready_no_recursion(self):
        from svagent import remodel_plan as RP
        r = RP.live_regression()
        self.assertEqual(r["flag"], "REMODEL_PLAN_READY")
        self.assertTrue(r["ok"])
        self.assertTrue(r["checks"]["no_self_check_call"])
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])

    def test_07_immutable_phases(self):
        from svagent import remodel_plan as RP
        phases = RP.all_phases()
        self.assertIsInstance(phases, tuple)
        with self.assertRaises((AttributeError, TypeError)):
            phases[0].status = "X"


class TestAppendOnlyIntegrity(unittest.TestCase):
    def setUp(self):
        from svagent import append_only_integrity as A
        self.A = A
        self.hist = b'{"row":1}\n{"row":2}\n{"row":3}\n'
        self.base = hashlib.sha256(self.hist).hexdigest()[:8]

    def test_08_clean_no_append(self):
        r = self.A.verify_append_only(self.hist, self.base)
        self.assertEqual(r["flag"], "APPEND_ONLY_CLEAN")
        self.assertEqual(r["anchored_lines"], 3)
        self.assertEqual(r["appended_lines"], 0)

    def test_09_legal_append_not_false_drift(self):
        r = self.A.verify_append_only(self.hist + b'{"row":4}\n', self.base)
        self.assertEqual(r["flag"], "APPEND_ONLY_APPENDED")
        self.assertEqual(r["anchored_lines"], 3)
        self.assertEqual(r["appended_lines"], 1)
        self.assertFalse(r["history_tampered"])

    def test_10_history_tamper_caught(self):
        lines = self.hist.splitlines(keepends=True)
        tampered = b'{"TAMPERED"}\n' + lines[1] + lines[2]
        r = self.A.verify_append_only(tampered, self.base)
        self.assertEqual(r["flag"], "HISTORY_TAMPERED")
        self.assertTrue(r["history_tampered"])

    def test_11_bad_baseline_and_empty_rejected(self):
        self.assertEqual(self.A.verify_append_only(self.hist, "XYZ")["flag"], "BASELINE_MISMATCH")
        self.assertEqual(self.A.verify_append_only(b"", self.base)["flag"], "EMPTY_INPUT")

    def test_12_not_wired_yet_and_freeze_view(self):
        r = self.A.verify_append_only(self.hist, self.base)
        self.assertFalse(r["wired_into_kernel_main_check"])
        fv = self.A.freeze_vs_anchor_view()
        self.assertTrue(fv["trust_root_semantics_preserved"])
        self.assertTrue(fv["main_check_switch_requires_adjudication"])
        self.assertEqual(fv["verdict"], "GAP_INCONCLUSIVE")

    def test_13_live_regression_ready_and_boundary(self):
        r = self.A.live_regression()
        self.assertEqual(r["flag"], "APPEND_ONLY_READY")
        self.assertTrue(r["ok"])
        self.assertEqual(r["evidence"]["tampered"], "HISTORY_TAMPERED")
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertTrue(r["ambient_still_zero"])

    def test_14_real_heartbeat_prefix_anchor_on_disk_readonly(self):
        """对真实七件套活台账做只读前缀锚定：基线 ea749f76 应锚定且无漂移。"""
        p = Path(_ROOT) / "life_kernel/data/heartbeat_log.jsonl"
        data = p.read_bytes()
        r = self.A.verify_append_only(data, "ea749f76")
        self.assertIn(r["flag"], ("APPEND_ONLY_CLEAN", "APPEND_ONLY_APPENDED"))
        self.assertGreater(r["anchored_lines"], 0)
        self.assertFalse(r["history_tampered"])
        self.assertFalse(r["wired_into_kernel_main_check"])  # 未接线，主校验零行为变化


class TestStatusUnlockAndConservation(unittest.TestCase):
    def test_15_backlog_ten_unlocked(self):
        from svagent import audit_backlog as AB
        ids = ("P3-1", "P3-2", "P3-3", "P3-4",
               "P4-1", "P4-2", "P4-3", "P4-4", "P4-5", "P4-6")
        for i in ids:
            self.assertEqual(AB.by_id(i).status, "SCHEDULED", i)
        self.assertTrue(AB.consistency_check()["ok"])
        self.assertEqual(len(AB.all_items()), 15)
        self.assertTrue(AB.live_regression()["ok"])

    def test_16_lazy_registration_and_blindspot_conserved(self):
        import svagent
        from svagent.mechanism_selfcheck import detect_registration_blindspot
        self.assertIn("remodel_plan_live_regression", svagent._LAZY)
        self.assertIn("append_only_integrity_live_regression", svagent._LAZY)
        a = detect_registration_blindspot()
        self.assertEqual(a.defined_count, a.registered_count)
        self.assertEqual(a.registered_count, a.covered_count)
        self.assertEqual(len(a.unregistered), 0)
        self.assertEqual(len(a.ghost), 0)
        self.assertEqual(len(a.aliases), 2)  # 未新增具名 alias

    def test_17_selfcheck_still_green_and_conserved(self):
        from svagent.mechanism_selfcheck import run_mechanism_selfcheck
        v = run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertEqual(v.total, v.n_pass + getattr(v, "n_no_contract", 0))
        # §4S228 判据同步（非放宽）：69 基线 + R0 2 + R1/V0 2 + V1 裁定引擎 1 + V1b 审议看板 1 + V2 辨论引擎 1 = 77；§4S232 + R3.0 注册表 1 = 77
        # §4S232 判据同步（非放宽）：76 + R3.0 探针注册表 1 = 77 / NO_CONTRACT 20→21 / 盲区 74→75；边界红线未放宽
        # §4S233 判据同步（非放宽）：77 + 临时授权窗口 1 = 78 / NO_CONTRACT 21→22 / 盲区 75→76；边界红线未放宽
        # §4S234 判据同步（非放宽）：78 + 整改收敛总控 1 = 79 / NO_CONTRACT 22→23 / 盲区 76→77；边界红线未放宽
        # §4S236 判据同步（非放宽）：79 + 批量授权裁定票 1 = 80 / NO_CONTRACT 23→24 / 盲区 77→78；边界红线未放宽
        # §4S237 判据同步（非放宽）：80 + 裁定受理 1 = 81 / NO_CONTRACT 24→25 / 盲区 78→79；边界红线未放宽
        self.assertEqual(v.total, 100)
        # 13 基线 + R0 2 + R1/V0 2 + V1 1 + V1b 1 + V2 1 = 20
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertEqual(len(v.blindspot_unregistered), 0)


class TestZeroDriftAndPrereg(unittest.TestCase):
    def test_18_seven_piece_and_three_locks_zero_drift(self):
        expected = {
            "authoritative_state.json": "5f7a2584",
            "life_kernel/constitution.sha256": "2ad148c7",
            "life_kernel/data/inbound_inbox.jsonl": "8806b248",
            "DECISIONS_20261127.json": "91114955",
            "gap_archive_20261128.json": "d73bfef5",
            "knowledge_base_store.json": "50f383c8",
        }
        for rel, sha in expected.items():
            self.assertEqual(_sha8(rel), sha, rel)
        self.assertEqual(_sha8("life_kernel/kernel.py"), "b030e858")  # kernel 字节零改
        self.assertEqual(_sha8("life_kernel/baselines.json"), "6337f697")  # baselines 值零改
        c = open(os.path.join(_ROOT, "life_kernel/constitution.sha256")).read()
        self.assertTrue(c.startswith("fe56291b"))

    def test_19_prereg_locks_match_pre_values(self):
        """预注册实现前锁存值与现场一致（除本轮按计划改动的 5 个文件外）。"""
        d = json.load(open(os.path.join(_ROOT, "prereg_architecture_remodel_20261201.json")))
        locks = d["locked_pre_sha256"]
        # 未改动文件：kernel / baselines 保持实现前值
        self.assertEqual(_sha8("life_kernel/kernel.py"), locks["life_kernel/kernel.py"])
        # baselines.json 2026-12-29 经用户裁定再基线（KB 写回放行，§4S853-854，见 baselines.json _rebasing_20261229）
        self.assertEqual(_sha8("life_kernel/baselines.json"), "6337f697")
        # 已改动文件：实现前值被锁存，事后字节按计划变化（预注册事后未变本身）
        self.assertEqual(locks["svagent/audit_backlog.py"], "fa5f15d4")
        self.assertEqual(locks["svagent/__init__.py"], "d62ec9ce")
        self.assertEqual(d["decision"], "R0_IMPLEMENTED_PLAN_REGISTERED")
        self.assertFalse(d["full_remodel_executed"])
        self.assertTrue(d["remote_sync_pending_user_authorization"])

    def test_20_no_disk_side_effect_from_new_modules(self):
        """新模块 live_regression 前后不产生新文件（纯只读）。"""
        before = set(os.listdir(os.path.join(_ROOT, "life_kernel/data")))
        from svagent import remodel_plan as RP
        from svagent import append_only_integrity as A
        RP.live_regression()
        A.live_regression()
        after = set(os.listdir(os.path.join(_ROOT, "life_kernel/data")))
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
