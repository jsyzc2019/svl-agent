"""§4S262 GAP-1/GAP-2 修真专项测试。

GAP-1：孤儿 ssq_diagnose 纳管（AST 只读核验 + 内存计数样本，不改原脚本）。
GAP-2：二级健康契约注册表（显式逐条、不裸扫 bool、负向自咬、
        NO_CONTRACT 38→2、真实失败能暴露）；CAV 硬编码快照改动态结构不变量；
        sync_overwrite_guard WOULD_LOSE=正确检出。
含预注册哈希锁 / 契约表审计 / 负向自咬 / 守恒同步 / 边界纪律。
"""
import hashlib
import json
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import svagent as S
from svagent import secondary_contract as SC
from svagent import ssq_diagnose_view as SD
from svagent.mechanism_selfcheck import run_mechanism_selfcheck, detect_registration_blindspot

ROOT = Path(__file__).resolve().parent.parent


def _sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


class TestPreregLock(unittest.TestCase):
    def test_01_prereg_signature(self):
        pf = ROOT / "prereg_gap1_gap2_fix_20261202.json"
        lock = ROOT / "prereg_gap1_gap2_fix_20261202.json.sha256"
        self.assertTrue(pf.exists() and lock.exists())
        self.assertEqual(hashlib.sha256(pf.read_bytes()).hexdigest(), lock.read_text().split()[0])

    def test_02_pre_digest_intact(self):
        d = json.loads((ROOT / "prereg_gap1_gap2_fix_20261202.json").read_text(encoding="utf-8"))
        src = {k: d[k] for k in d if k not in ("post", "digest_of_pre_fields")}
        dg = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(dg, d["digest_of_pre_fields"])

    def test_03_post_filled(self):
        d = json.loads((ROOT / "prereg_gap1_gap2_fix_20261202.json").read_text(encoding="utf-8"))
        self.assertTrue(d["post"])
        self.assertIn("selfcheck_after", d["post"])


class TestSecondaryContract(unittest.TestCase):
    def test_10_registry_sound(self):
        v = SC.falsifiable_value_check()
        self.assertEqual(v["sc_flag"], "SC_CONTRACT_SOUND")
        self.assertGreaterEqual(v["sc_n_entries"], 38)
        self.assertEqual(v["sc_problems"], [])

    def test_11_no_boundary_field_registered(self):
        # 边界字段不得被当作健康字段登记（consumed=False 是正确值）
        for key, spec in SC.HEALTH.items():
            paths = []
            if isinstance(spec, str) and spec.startswith("COMPOUND:"):
                paths = [p for p, _ in SC.COMPOUND[spec.split(":", 1)[1]]]
            else:
                paths = [spec[0]]
            for path in paths:
                self.assertFalse(any(seg in ("consumed", "is_gate_verdict", "verdict", "ambient_still_zero") for seg in path))

    def test_12_negative_injection(self):
        v = SC.negative_injection()
        self.assertEqual(v["sc_flag"], "SC_NEGATIVE_DETECTED__POSITIVE_OK")
        for p in v["sc_probes"]:
            self.assertTrue(p["ok"], p)

    def test_13_wrong_flag_detected(self):
        # 健康字段假值必须判不健康（真实失败暴露，非掩盖）
        h, healthy = SC.evaluate("compounding_archive_view_live_regression", {"flag": "CAV_LIVE_REGRESSION_RED"})
        self.assertTrue(h)
        self.assertFalse(healthy)  # RED 不在健康集合 → 暴露

    def test_14_unregistered_stays_no_contract(self):
        h, healthy = SC.evaluate("fake_unregistered_live_regression", {"flag": "ANY"})
        self.assertFalse(h)
        self.assertFalse(healthy)

    def test_15_compound_sync_plan(self):
        good = {"case_A": {"flag": "SYNC_PLAN_SAFE"}, "case_B": {"flag": "SYNC_PLAN_WOULD_LOSE"}}
        h, healthy = SC.evaluate("sync_plan_guard_live_regression", good)
        self.assertTrue(h and healthy)
        bad = {"case_A": {"flag": "SYNC_PLAN_SAFE"}, "case_B": {"flag": "WRONG"}}
        h2, healthy2 = SC.evaluate("sync_plan_guard_live_regression", bad)
        self.assertTrue(h2 and not healthy2)

    def test_16_sync_overwrite_would_lose_is_healthy(self):
        h, healthy = SC.evaluate("sync_overwrite_guard_live_regression", {"flag": "SYNC_OVERWRITE_WOULD_LOSE"})
        self.assertTrue(h and healthy)  # 正确检出风险=健康

    def test_17_live_green(self):
        self.assertEqual(SC.live_regression()["sc_flag"], "SC_GREEN")


class TestGAP1OrphanCoverage(unittest.TestCase):
    def test_20_structure_audit(self):
        v = SD.structure_audit()
        self.assertEqual(v["sd_flag"], "SD_STRUCTURE_OK")
        self.assertTrue(all(v["sd_checks"].values()))

    def test_21_original_script_unchanged(self):
        # 纳管不改原脚本一字：原脚本仍无 live_regression、仍是顶层执行
        self.assertTrue(SD.structure_audit()["sd_checks"]["orphan_profile"])

    def test_22_falsifiable_and_negative(self):
        self.assertEqual(SD.falsifiable_value_check()["sd_flag"], "SD_VALUE_CONFIRMED")
        self.assertEqual(SD.negative_injection()["sd_flag"], "SD_NEGATIVE_DETECTED__POSITIVE_OK")

    def test_23_live_green(self):
        self.assertEqual(SD.live_regression()["sd_flag"], "SD_GREEN")

    def test_24_registered(self):
        self.assertIn("ssq_diagnose_view_live_regression", S._LAZY)
        self.assertIn("secondary_contract_live_regression", S._LAZY)


class TestCAVDynamicAssertions(unittest.TestCase):
    def test_30_cav_green(self):
        import svagent.compounding_archive_view as CAV
        v = CAV.live_regression()
        self.assertEqual(v["flag"], "CAV_ARCHIVE_VIEW_READY")
        self.assertEqual(v["cav_failed"], [])

    def test_31_no_hardcoded_snapshot(self):
        # 源码不得再有旧硬编码快照数字
        src = (ROOT / "svagent/compounding_archive_view.py").read_text(encoding="utf-8")
        body = src.split("def live_regression")[1].split("def ")[0]
        for stale in ("== 239", "== 238", "== 22)", "== 217", "== 997"):
            self.assertNotIn(stale, body)

    def test_32_structural_invariants(self):
        import svagent.compounding_archive_view as CAV
        lv = CAV.rebuild_view()
        n = len(lv.cav_nodes)
        self.assertEqual(lv.cav_roots, n - lv.cav_with_parent)
        self.assertEqual(n, lv.cav_unique_ids + sum(v - 1 for v in lv.cav_duplicate_ids.values()))


class TestRunnerIntegration(unittest.TestCase):
    def test_40_no_contract_dropped(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）  # 38→2，剩2个为本轮新模块自不登记
        self.assertGreaterEqual(v.n_pass, 94)

    def test_41_no_real_failure_exposed(self):
        v = run_mechanism_selfcheck()
        bad = [c for c in v.cases if c.status in ("ERROR", "BOUNDARY_VIOLATION", "BAD_RETURN", "TIMEOUT")]
        self.assertEqual(bad, [], bad)

    def test_42_blindspot_conserved(self):
        v = run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        self.assertEqual((a.defined_count, a.registered_count, a.covered_count), (98, 98, 98))
        self.assertEqual(a.unregistered, ())
        self.assertEqual(a.ghost, ())
        self.assertEqual(v.total, 100)


class TestSynthesis(unittest.TestCase):
    def test_50_boundary_fields_intact(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.verdict_unchanged, True)
        self.assertEqual(v.ambient_still_zero, True)
        self.assertEqual(v.consumed, False)
        self.assertEqual(v.is_gate_verdict, False)

    def test_51_frozen_zero_drift(self):
        for rel, exp in [
            ("life_kernel/data/heartbeat_log.jsonl", "ea749f76"),
            ("authoritative_state.json", "5f7a2584"),
            ("life_kernel/constitution.sha256", "2ad148c7"),
        ]:
            self.assertEqual(_sha8(rel), exp, rel)

    def test_52_prereg_integrity_ok(self):
        import svagent.prereg_integrity as P
        v = P.check_prereg_integrity()
        self.assertEqual(v.flag, "PREREG_INTEGRITY_OK")


if __name__ == "__main__":
    unittest.main()
