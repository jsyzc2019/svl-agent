"""§4S259 心跳写回链守卫（HWG）专项测试。

把 2026-12-01 真实写回故障编译成五机制判据：①白名单 commit-only；
②非白名单 unstaged 阻塞 rebase；③冻结七件套不随心跳落盘；
④checkout 单文件守卫不足须 stash 全量；⑤push 失败 salvage 可追溯。
含预注册哈希锁 / 五机制分类 / 负向自咬 / 正向对照 / 边界纪律 / 守恒同步。
"""
import hashlib
import json
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from svagent.heartbeat_writeback_guard import (
    check_whitelist_commit, check_unstaged_blocks_rebase, check_frozen_never_committed,
    check_guard_sufficiency, check_salvage_traceability, falsifiable_value_check,
    negative_injection, positive_control, live_regression, _boundary_fields,
)
from svagent.mechanism_selfcheck import run_mechanism_selfcheck, detect_registration_blindspot

ROOT = Path(__file__).resolve().parent.parent


def _sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


class TestPreregLock(unittest.TestCase):
    def test_01_prereg_signature(self):
        pf = ROOT / "prereg_heartbeat_writeback_guard_20261202.json"
        lock = ROOT / "prereg_heartbeat_writeback_guard_20261202.json.sha256"
        self.assertTrue(pf.exists() and lock.exists())
        self.assertEqual(hashlib.sha256(pf.read_bytes()).hexdigest(), lock.read_text().split()[0])

    def test_02_pre_digest_intact(self):
        d = json.loads((ROOT / "prereg_heartbeat_writeback_guard_20261202.json").read_text(encoding="utf-8"))
        src = {k: d[k] for k in d if k not in ("post", "digest_of_pre_fields")}
        dg = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(dg, d["digest_of_pre_fields"])

    def test_03_post_filled(self):
        d = json.loads((ROOT / "prereg_heartbeat_writeback_guard_20261202.json").read_text(encoding="utf-8"))
        self.assertTrue(d["post"])
        self.assertEqual(d["post"]["success_run"].split()[0], "46765466176")


class TestMechanisms(unittest.TestCase):
    def test_04_whitelist(self):
        self.assertEqual(check_whitelist_commit("t", "base_beat_log.jsonl,circadian_log.jsonl").hwg_code, "HWG.WHITELIST_OK")
        self.assertEqual(check_whitelist_commit("t", "agenda_log.jsonl").hwg_code, "HWG.NONWHITELIST_COMMITTED")

    def test_05_unstaged(self):
        self.assertEqual(check_unstaged_blocks_rebase("t", "heartbeat_log.jsonl", "yes").hwg_code, "HWG.UNSTAGED_BLOCKS_REBASE")
        self.assertEqual(check_unstaged_blocks_rebase("t", "", "yes").hwg_code, "HWG.WORKTREE_CLEAN")

    def test_06_frozen(self):
        self.assertEqual(check_frozen_never_committed("t", "heartbeat_log.jsonl").hwg_code, "HWG.FROZEN_COMMITTED")
        self.assertEqual(check_frozen_never_committed("t", "base_beat_log.jsonl").hwg_code, "HWG.FROZEN_INTACT")

    def test_07_guard(self):
        # checkout 单文件对 heartbeat_log+agenda_log 不充分（真实 v1 失败）
        self.assertEqual(check_guard_sufficiency("t", "heartbeat_log.jsonl,agenda_log.jsonl", "checkout_frozen_only").hwg_code, "HWG.PARTIAL_GUARD")
        # stash 全量充分（真实 v2 成功）
        self.assertEqual(check_guard_sufficiency("t", "heartbeat_log.jsonl,agenda_log.jsonl", "stash_all_unstaged").hwg_code, "HWG.GUARD_OK")

    def test_08_salvage(self):
        self.assertEqual(check_salvage_traceability("t", "no", "no").hwg_code, "HWG.SILENT_LOSS")
        self.assertEqual(check_salvage_traceability("t", "no", "yes").hwg_code, "HWG.SALVAGE_OK")
        self.assertEqual(check_salvage_traceability("t", "yes", "no").hwg_code, "HWG.NO_FAILURE_NO_SALVAGE")

    def test_09_literal_invalid(self):
        self.assertEqual(check_whitelist_commit("t", "base_beat_log.jsonl\x00").hwg_code, "HWG.INVALID_INPUT")
        self.assertEqual(check_guard_sufficiency("t", "", "bogus").hwg_code, "HWG.INVALID_INPUT")
        self.assertEqual(check_unstaged_blocks_rebase("t", "", "maybe").hwg_code, "HWG.INVALID_INPUT")


class TestClosure(unittest.TestCase):
    def test_10_falsifiable(self):
        self.assertEqual(falsifiable_value_check()["hwg_flag"], "HWG_VALUE_CONFIRMED")

    def test_11_negative(self):
        self.assertEqual(negative_injection()["hwg_flag"], "HWG_NEGATIVE_DETECTED")

    def test_12_positive(self):
        self.assertEqual(positive_control()["hwg_flag"], "HWG_POSITIVE_OK")

    def test_13_live_no_all_passed(self):
        lr = live_regression()
        self.assertEqual(lr["hwg_flag"], "HWG_GREEN")
        self.assertEqual(lr["hwg_n"], 6)
        self.assertNotIn("all_passed", lr)
        self.assertNotIn("all_pass", lr)

    def test_14_boundary(self):
        b = _boundary_fields()
        self.assertEqual(b["verdict"], "GAP_INCONCLUSIVE")
        self.assertIs(b["consumed"], False)
        self.assertIs(b["is_gate_verdict"], False)
        self.assertIs(b["ambient_still_zero"], True)


class TestConservation(unittest.TestCase):
    def test_15_selfcheck_counts(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(v.boundary_violations, ())

    def test_16_blindspot_dynamic(self):
        a = detect_registration_blindspot()
        self.assertEqual(a.defined_count, a.registered_count)
        self.assertEqual(a.registered_count, a.covered_count)
        self.assertEqual(a.unregistered, ())
        self.assertEqual(a.ghost, ())

    def test_17_init_sha_locked(self):
        self.assertEqual(_sha8("svagent/__init__.py"), "c56ab526")


if __name__ == "__main__":
    unittest.main()
