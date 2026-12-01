"""§4S217 P1-2 + P2 回归测试：遗留总账状态机 + evolution 防御性去重。

纪律：不改判定/KB字节；去重负向注入隔离 tmp_path；正常路径零改变。
"""
import json
import unittest
from pathlib import Path

from svagent import audit_backlog as AB
from svagent.evolution_closure import (
    _dedup_proposals, _existing_proposal_keys, _proposal_key,
)


class TestBacklogStateMachine(unittest.TestCase):
    def test_01_consistency_green(self):
        r = AB.consistency_check()
        self.assertEqual(r["flag"], "BACKLOG_CONSISTENT")
        self.assertTrue(r["ok"])
        self.assertEqual(r["problems"], ())

    def test_02_total_15_and_4_phases(self):
        self.assertEqual(len(AB.all_items()), 15)
        self.assertEqual(set(i.phase for i in AB.all_items()), {"P1", "P2", "P3", "P4"})

    def test_03_by_phase_and_by_id(self):
        self.assertEqual(len(AB.by_phase("P3")), 4)
        self.assertEqual(len(AB.by_phase("P4")), 6)
        self.assertIsNotNone(AB.by_id("P2-2"))
        self.assertIsNone(AB.by_id("NO_SUCH"))

    def test_04_no_change_and_scheduled_statuses(self):
        # P2-2 诚实标注已达标 → NO_CHANGE；
        # §4S224 用户全权授权「长期整改项必须下决心解决」，原 PROPOSAL/DEFERRED
        # 的 10 项状态机级解锁为 SCHEDULED（判据同步：仍严格校验具体状态值，
        # 且新增「10 项全部解锁」的更强守恒断言，不放宽任何一致性判据）。
        self.assertEqual(AB.by_id("P2-2").status, "NO_CHANGE")
        self.assertEqual(AB.by_id("P3-1").status, "SCHEDULED")
        self.assertEqual(AB.by_id("P4-1").status, "SCHEDULED")
        unlocked = [AB.by_id(i).status for i in
                    ("P3-1", "P3-2", "P3-3", "P3-4",
                     "P4-1", "P4-2", "P4-3", "P4-4", "P4-5", "P4-6")]
        self.assertEqual(unlocked, ["SCHEDULED"] * 10)
        self.assertEqual(AB.by_status("PROPOSAL"), ())
        self.assertEqual(AB.by_status("DEFERRED"), ())
        self.assertTrue(AB.consistency_check()["ok"])

    def test_05_immutable_items(self):
        items = AB.all_items()
        self.assertIsInstance(items, tuple)
        with self.assertRaises((AttributeError, TypeError)):
            items[0].status = "X"  # frozen dataclass
        with self.assertRaises((AttributeError, TypeError)):
            items[0] = items[1]   # tuple 原地不可变

    def test_06_boundary_fields(self):
        r = AB.live_regression()
        self.assertEqual(r["flag"], "BACKLOG_READY")
        self.assertTrue(r["ok"])
        self.assertTrue(r["verdict_unchanged"])
        self.assertFalse(r["consumed"])
        self.assertFalse(r["is_gate_verdict"])
        self.assertTrue(r["ambient_still_zero"])


class TestEvolutionDedup(unittest.TestCase):
    def test_07_same_run_dedup(self):
        rows = [
            {"item_id": "X1", "source_kind": "gap", "mechanism": "m"},
            {"item_id": "X1", "source_kind": "gap", "mechanism": "m"},
            {"item_id": "X2", "source_kind": "gap", "mechanism": "m"},
        ]
        kept, skipped = _dedup_proposals(rows, Path("/nonexistent/x.jsonl"))
        self.assertEqual(len(kept), 2)
        self.assertEqual(skipped, 1)

    def test_08_cross_run_dedup(self):
        tmp = Path(self.enterContext(__import__("tempfile").TemporaryDirectory()))
        log = tmp / "evolution_proposals.jsonl"
        log.write_text(json.dumps({"item_id": "X1", "source_kind": "gap"}) + "\n",
                       encoding="utf-8")
        self.assertEqual(_existing_proposal_keys(log), {("X1", "gap")})
        rows = [{"item_id": "X1", "source_kind": "gap"},
                {"item_id": "X2", "source_kind": "gap"}]
        kept, skipped = _dedup_proposals(rows, log)
        self.assertEqual([r["item_id"] for r in kept], ["X2"])
        self.assertEqual(skipped, 1)

    def test_09_blank_keys_not_deduped(self):
        rows = [{"item_id": "", "source_kind": ""}, {"item_id": "", "source_kind": ""}]
        kept, skipped = _dedup_proposals(rows, Path("/nonexistent/x.jsonl"))
        self.assertEqual(len(kept), 2)  # 双空键不误伤
        self.assertEqual(skipped, 0)

    def test_10_corrupt_line_skipped(self):
        tmp = Path(self.enterContext(__import__("tempfile").TemporaryDirectory()))
        log = tmp / "evolution_proposals.jsonl"
        log.write_text("{bad json\n" + json.dumps({"item_id": "X1", "source_kind": "gap"}) + "\n",
                       encoding="utf-8")
        self.assertEqual(_existing_proposal_keys(log), {("X1", "gap")})

    def test_11_key_extraction(self):
        self.assertEqual(_proposal_key({"item_id": "A", "source_kind": "B"}), ("A", "B"))
        self.assertEqual(_proposal_key({}), ("", ""))


if __name__ == "__main__":
    unittest.main()
