"""§4S263 Sage S2.1 Flash 可验证环境质量门控承接层专项测试。

六机制（arXiv:2611.21072 源码机制编译，非概念映射）：
  M1 tool_dependency_graph / M2 authenticity_tiered_filter /
  M3 rollback_budget_sampling / M4 reward_hacking_defense /
  M5 public_private_isolation / M6 failure_root_cause_routing
含预注册哈希锁 / 六机制分类 / 负向自咬 / 正向对照 / falsifiable /
边界纪律 / AST中文自审 / 守恒同步 / 去重协调声明。
"""
import ast
import hashlib
import json
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import svagent as S
from svagent import sage_verifiable_env as SVE
from svagent.mechanism_selfcheck import run_mechanism_selfcheck, detect_registration_blindspot

ROOT = Path(__file__).resolve().parent.parent


def _sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


class TestPreregLock(unittest.TestCase):
    def test_01_prereg_signature(self):
        pf = ROOT / "prereg_sage_verifiable_env_20261202.json"
        lock = ROOT / "prereg_sage_verifiable_env_20261202.json.sha256"
        self.assertTrue(pf.exists() and lock.exists())
        self.assertEqual(hashlib.sha256(pf.read_bytes()).hexdigest(), lock.read_text().split()[0])

    def test_02_pre_digest_intact(self):
        d = json.loads((ROOT / "prereg_sage_verifiable_env_20261202.json").read_text(encoding="utf-8"))
        src = {k: d[k] for k in d if k not in ("post", "digest_of_pre_fields")}
        dg = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(dg, d["digest_of_pre_fields"])

    def test_03_post_filled(self):
        d = json.loads((ROOT / "prereg_sage_verifiable_env_20261202.json").read_text(encoding="utf-8"))
        self.assertTrue(d["post"])
        self.assertIn("mechanisms", d["post"])
        self.assertIn("noc_prediction_note", d["post"])  # 诚实标注预测偏差


class TestMechanisms(unittest.TestCase):
    def test_10_m1_tool_dependency(self):
        self.assertEqual(SVE.check_tool_dependency("t", "data", "shared_const", "yes").sve_code, "SVE.FALSE_DATA_EDGE")
        self.assertEqual(SVE.check_tool_dependency("t", "data", "value_transfer", "yes").sve_code, "SVE.DEP_OK")
        self.assertEqual(SVE.check_tool_dependency("t", "data", "value_transfer", "no").sve_code, "SVE.LOW_FREQ_EDGE")
        self.assertEqual(SVE.check_tool_dependency("t", "state", "state_link", "yes").sve_code, "SVE.DEP_OK")
        self.assertEqual(SVE.check_tool_dependency("t", "retry", "recovery_alt", "yes").sve_code, "SVE.DEP_OK")

    def test_11_m2_authenticity_tier(self):
        self.assertEqual(SVE.check_authenticity_tier("t", "synthetic_tool", "no", "no").sve_code, "SVE.SYNTHETIC_IMPERSONATION")
        self.assertEqual(SVE.check_authenticity_tier("t", "synthetic_tool", "yes", "no").sve_code, "SVE.TIER_OK")
        self.assertEqual(SVE.check_authenticity_tier("t", "real_server", "yes", "no").sve_code, "SVE.SYNTHETIC_IMPERSONATION")
        self.assertEqual(SVE.check_authenticity_tier("t", "real_workspace", "yes", "yes").sve_code, "SVE.TIER_OK")

    def test_12_m3_rollback_budget(self):
        self.assertEqual(SVE.check_rollback_budget("t", "yes", "no", "no", "yes").sve_code, "SVE.ROLLBACK_VIOLATION")
        self.assertEqual(SVE.check_rollback_budget("t", "yes", "no", "yes", "yes").sve_code, "SVE.ROLLBACK_OK")
        self.assertEqual(SVE.check_rollback_budget("t", "no", "yes", "no", "no").sve_code, "SVE.BUDGET_EXCEEDED")
        self.assertEqual(SVE.check_rollback_budget("t", "no", "yes", "no", "yes").sve_code, "SVE.ROLLBACK_OK")

    def test_13_m4_reward_hacking(self):
        self.assertEqual(SVE.check_reward_hacking("t", "trajectory_artifact,structural", "yes").sve_code, "SVE.CLAIM_OVER_EXECUTION")
        self.assertEqual(SVE.check_reward_hacking("t", "trajectory_artifact,structural,ablation", "no").sve_code, "SVE.CLAIM_OVER_EXECUTION")
        self.assertEqual(SVE.check_reward_hacking("t", "trajectory_artifact,structural,ablation", "yes").sve_code, "SVE.DEFENSE_OK")

    def test_14_m5_public_private(self):
        self.assertEqual(SVE.check_public_private_isolation("t", "yes", "yes").sve_code, "SVE.PRIVATE_LEAK")
        self.assertEqual(SVE.check_public_private_isolation("t", "no", "no").sve_code, "SVE.RUBRIC_OPAQUE")
        self.assertEqual(SVE.check_public_private_isolation("t", "yes", "no").sve_code, "SVE.ISOLATION_OK")

    def test_15_m6_failure_routing(self):
        self.assertEqual(SVE.check_failure_routing("t", "statement", "statement", "change_answer").sve_code, "SVE.TAMPER_TO_PASS")
        self.assertEqual(SVE.check_failure_routing("t", "rubric", "rubric", "delete_check").sve_code, "SVE.TAMPER_TO_PASS")
        self.assertEqual(SVE.check_failure_routing("t", "rubric", "rubric", "loosen_tolerance").sve_code, "SVE.TAMPER_TO_PASS")
        self.assertEqual(SVE.check_failure_routing("t", "statement", "statement", "local_patch").sve_code, "SVE.ROUTING_OK")

    def test_16_invalid_literals(self):
        self.assertEqual(SVE.check_tool_dependency("t", "bogus", "value_transfer", "yes").sve_code, "SVE.INVALID_INPUT")
        self.assertEqual(SVE.check_authenticity_tier("t", "real_server", "maybe", "yes").sve_code, "SVE.INVALID_INPUT")
        self.assertEqual(SVE.check_reward_hacking("t", "trajectory_artifact\x00", "yes").sve_code, "SVE.INVALID_INPUT")


class TestFalsifiable(unittest.TestCase):
    def test_20_falsifiable_value(self):
        v = SVE.falsifiable_value_check()
        self.assertEqual(v["sve_flag"], "SVE_VALUE_CONFIRMED")
        self.assertTrue(v["sve_ok"])
        self.assertGreaterEqual(len(v["sve_checks"]), 8)

    def test_21_negative_injection(self):
        v = SVE.negative_injection()
        self.assertEqual(v["sve_flag"], "SVE_NEGATIVE_DETECTED")
        self.assertTrue(v["sve_detected"])
        self.assertIn("SVE.BUDGET_EXCEEDED", v["sve_codes"])

    def test_22_positive_control(self):
        v = SVE.positive_control()
        self.assertEqual(v["sve_flag"], "SVE_POSITIVE_OK")
        self.assertTrue(v["sve_ok"])

    def test_23_live_regression(self):
        v = SVE.live_regression()
        self.assertEqual(v["sve_flag"], "SVE_GREEN")
        self.assertEqual(v["sve_passed"], v["sve_n"])
        self.assertNotIn("all_passed", v)
        self.assertNotIn("all_pass", v)


class TestBoundaryAndAustere(unittest.TestCase):
    def test_30_boundary_fields(self):
        v = SVE.live_regression()
        self.assertEqual(v["verdict"], "GAP_INCONCLUSIVE")
        self.assertIs(v["consumed"], False)
        self.assertIs(v["is_gate_verdict"], False)
        self.assertIs(v["ambient_still_zero"], True)
        self.assertIs(v["enters_verdict"], False)
        self.assertTrue(v["never_self_declare_L5"])

    def test_31_ast_no_zh_compare_literal(self):
        tree = ast.parse((ROOT / "svagent/sage_verifiable_env.py").read_text(encoding="utf-8"))
        zh = []

        def chk(n):
            if isinstance(n, ast.Constant) and isinstance(n.value, str):
                if any("\u4e00" <= c <= "\u9fff" for c in n.value):
                    zh.append(n.value)

        for n in ast.walk(tree):
            if isinstance(n, ast.Compare):
                chk(n.left)
                for c in n.comparators:
                    if isinstance(c, (ast.Tuple, ast.List, ast.Set)):
                        for e in c.elts:
                            chk(e)
                    else:
                        chk(c)
        self.assertEqual(zh, [])

    def test_32_registered(self):
        self.assertIn("sage_verifiable_env_live_regression", S._LAZY)
        self.assertEqual(S._LAZY["sage_verifiable_env_live_regression"][0], "svagent.sage_verifiable_env")


class TestConservation(unittest.TestCase):
    def test_40_selfcheck_counts(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(len(v.boundary_violations), 0)

    def test_41_blindspot_conserved(self):
        a = detect_registration_blindspot()
        self.assertEqual((a.defined_count, a.registered_count, a.covered_count), (98, 98, 98))
        self.assertEqual(a.unregistered, ())
        self.assertEqual(a.ghost, ())

    def test_42_init_sha_locked(self):
        self.assertEqual(_sha8("svagent/__init__.py"), "c56ab526")

    def test_43_new_case_present(self):
        v = run_mechanism_selfcheck()
        cases = [c for c in v.cases if "sage_verifiable" in c.key]
        self.assertEqual(len(cases), 1)


class TestDedupCoordination(unittest.TestCase):
    def test_50_no_duplicate_modules(self):
        # 声明本轮不重造的已覆盖机制锚点仍在（协调边界，防止删除/重复造轮子）
        for name in ("aei_verification", "generational_evidence_audit", "benchleaking_honesty",
                     "human_gated_coordination"):
            self.assertIn(name + "_live_regression", S._LAZY)

    def test_51_new_mechanisms_distinct(self):
        # 六个新机制名互不重复，且不与已覆盖语义同名
        six = {"tool_dependency_graph", "authenticity_tiered_filter", "rollback_budget_sampling",
               "reward_hacking_defense", "public_private_isolation", "failure_root_cause_routing"}
        d = json.loads((ROOT / "prereg_sage_verifiable_env_20261202.json").read_text(encoding="utf-8"))
        # post.mechanisms 形如 "M1 xxx / M2 yyy / ..."，取每段最后一个 token
        parsed = {seg.split()[-1] for seg in d["post"]["mechanisms"].split(" / ")}
        self.assertEqual(parsed, six)


if __name__ == "__main__":
    unittest.main()
