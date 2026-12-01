"""§4S249 CompoundingKernel archive 机制借鉴 — 专项测试。

承接 §4S248 论文深度研读，把 archive 六机制编译为纯只读承接层。
判据：预注册 pre 锁 + 现场重建 + 数字过时机械检出 + 负向自咬 + 信号隔离 + 守恒 + 判定态不变。
"""
import ast
import hashlib
import json
import os
import unittest

from svagent.compounding_archive_view import (
    CavNode, CavLineageView, CavStatsCheck,
    _boundary_fields, _extract_nodes, _build_lineage, rebuild_view,
    check_guide_staleness, negative_injection, current_view,
    falsifiable_value_check, live_regression,
    _attempt_mutation, _attempt_mapping_mutation,
)
from svagent.mechanism_selfcheck import (
    detect_registration_blindspot, run_mechanism_selfcheck,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREREG = "prereg_compounding_archive_view_20261201.json"


def _sha8(rel):
    return hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]


def _prereg():
    return json.load(open(os.path.join(ROOT, PREREG), encoding="utf-8"))


def _digest_of_pre(p):
    pre_keys = (
        "_note", "probe", "created_at_utc", "session", "core_honest_judgment",
        "scope", "mechanism_mapping", "falsifiable_value", "criteria_policy",
        "boundary_fields", "locked_pre_sha256", "accept", "rollback",
        "interest_conflict_disclosure", "egress",
    )
    src = {k: p[k] for k in pre_keys}
    lp = dict(src["locked_pre_sha256"])
    lp.pop("digest_of_pre_fields", None)
    src["locked_pre_sha256"] = lp
    return hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


class TestCompoundingArchiveView(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = _prereg()

    # ---- 预注册 pre 锁 ----
    def test_01_prereg_sha_lock(self):
        self.assertEqual(
            hashlib.sha256(open(os.path.join(ROOT, PREREG), "rb").read()).hexdigest(),
            open(os.path.join(ROOT, PREREG + ".sha256")).read().split()[0],
        )

    def test_02_digest_pre_intact_after_backfill(self):
        self.assertEqual(_digest_of_pre(self.p), self.p["locked_pre_sha256"]["digest_of_pre_fields"])

    def test_03_frozen_anchors_zero_drift(self):
        for rel, sha in self.p["locked_pre_sha256"]["frozen_never_changed"].items():
            self.assertEqual(_sha8(rel), sha, rel)

    def test_04_known_facts_locked_no_tbd(self):
        kf = self.p["falsifiable_value"]["known_facts_locked"]
        self.assertEqual(kf["formal_nodes"], 239)
        self.assertEqual(kf["readme_stats_tests"], 1773)
        self.assertEqual(kf["ledger_max_passed"], 2770)

    # ---- M1/M4：正式节点抽取（正文提及不算） ----
    def test_05_formal_nodes_exact(self):
        cv = current_view()
        self.assertEqual(cv["cav_nodes_count"], 239)
        self.assertEqual(cv["cav_unique_ids"], 238)

    def test_06_body_mention_not_node(self):
        # 只认 <!-- §4S\d+ -->，正文里的 §4S 提及不算节点
        nodes = _extract_nodes("正文提到 §4S999 但不是节点\n<!-- §4S10 承接§4S9 -->")
        self.assertEqual(len(nodes), 1)
        self.assertEqual(nodes[0].cav_id, "§4S10")

    def test_07_parent_links_exact(self):
        cv = current_view()
        self.assertEqual(cv["cav_with_parent"], 22)
        self.assertEqual(cv["cav_roots"], 217)

    def test_08_duplicate_and_selfref_disclosed(self):
        cv = current_view()
        self.assertEqual(cv["cav_duplicate_ids"], {"§4S84": 2})
        self.assertEqual(cv["cav_self_refs"], [])

    # ---- M5：lineage 树 + 慢节点垫脚石 ----
    def test_09_lineage_parent_link(self):
        v = _build_lineage(_extract_nodes(
            "<!-- §4S1 root -->\n<!-- §4S2 承接§4S1 -->\n<!-- §4S3 承接§4S1 -->"
        ))
        self.assertEqual(v.cav_with_parent, 2)
        self.assertEqual(v.cav_roots, 1)
        self.assertEqual(dict(v.cav_duplicate_ids), {})

    def test_10_stepping_stone_detected(self):
        # 被 >=2 子节点引用的旧节点 = M5 垫脚石候选
        v = _build_lineage(_extract_nodes(
            "<!-- §4S1 root -->\n<!-- §4S2 承接§4S1 -->\n<!-- §4S3 承接§4S1 -->"
        ))
        self.assertIn(("§4S1", 2), v.cav_stepping_stones)

    # ---- 数字过时机械检出（可证伪价值主张） ----
    def test_11_stale_detected_real(self):
        sc = check_guide_staleness()
        self.assertTrue(sc.cav_stale)
        self.assertEqual(sc.cav_readme_tests, 1773)
        self.assertEqual(sc.cav_ledger_max_passed, 2770)
        self.assertEqual(sc.cav_gap, 997)
        self.assertEqual(sc.cav_flag, "CAV_STALE_DETECTED")

    def test_12_consistent_no_false_positive(self):
        sc = check_guide_staleness(
            ledger_text="2770 passed\n", guide_text="| 测试项 | 2770 | x |"
        )
        self.assertFalse(sc.cav_stale)
        self.assertEqual(sc.cav_flag, "CAV_NO_STALE")

    def test_13_fake_stale_detected(self):
        sc = check_guide_staleness(
            ledger_text="800 passed\n2770 passed\n", guide_text="| 测试项 | 9999 | x |"
        )
        self.assertTrue(sc.cav_stale)

    # ---- M3：拒写（frozen + MappingProxyType） ----
    def test_14_frozen_denies_write(self):
        v = rebuild_view()
        self.assertTrue(_attempt_mutation(v))
        self.assertTrue(_attempt_mapping_mutation(v))
        with self.assertRaises(Exception):
            v.cav_unique_ids = -1  # type: ignore[misc]

    # ---- 负向自咬 ----
    def test_15_negative_injection(self):
        ni = negative_injection()
        self.assertEqual(ni["cav_flag"], "CAV_NEGATIVE_DETECTED__POSITIVE_OK")
        self.assertEqual(ni["cav_failed"], [])
        self.assertGreaterEqual(len(ni["cav_checks"]), 7)

    def test_16_selfref_orphan_detected(self):
        v = _build_lineage(_extract_nodes(
            "<!-- §4S999 承接§4S999 -->\n<!-- §4S1000 承接§4S777 -->"
        ))
        self.assertIn("§4S999", v.cav_self_refs)
        self.assertTrue(any("§4S777" in o for o in v.cav_orphans))

    # ---- 价值主张可证伪核对 ----
    def test_17_falsifiable_value_confirmed(self):
        fv = falsifiable_value_check()
        self.assertEqual(fv["cav_flag"], "CAV_VALUE_CONFIRMED")
        self.assertTrue(fv["cav_matches"])

    # ---- live_regression ----
    def test_18_live_regression(self):
        v = live_regression()
        self.assertEqual(v["flag"], "CAV_ARCHIVE_VIEW_READY")
        self.assertEqual(v["cav_failed"], [])
        self.assertNotIn("all_passed", v)
        self.assertNotIn("all_pass", v)

    # ---- 判定态与边界字段 ----
    def test_19_boundary_fields(self):
        b = _boundary_fields()
        self.assertEqual(b["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(b["consumed"])
        self.assertFalse(b["is_gate_verdict"])
        self.assertFalse(b["enters_verdict"])
        self.assertTrue(b["ambient_still_zero"])
        self.assertFalse(b["self_declare_L5"])

    def test_20_decision_state_bytes_unchanged(self):
        v = live_regression()
        for k, expect in _boundary_fields().items():
            self.assertEqual(v[k], expect)

    def test_21_frozen_core_bytes_unchanged(self):
        self.assertEqual(_sha8("life_kernel/kernel.py"), "b8a24ac6")
        self.assertEqual(_sha8("life_kernel/baselines.json"), "46a99d2c")
        self.assertEqual(_sha8("svagent/evidence_quality_audit.py"), "272d43a4")
        self.assertEqual(_sha8("svagent/adversarial_criteria_audit.py"), "65ccd4d7")
        self.assertEqual(_sha8("svagent/mechanism_selfcheck.py"), "1b8dbbfd")

    # ---- 守恒（新增1入口：86→87 / 30→31 / 盲区85） ----
    def test_22_conservation(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.total, 87)
        self.assertEqual(v.n_no_contract, 31)
        b = detect_registration_blindspot()
        self.assertEqual((b.defined_count, b.registered_count, b.covered_count), (85, 85, 85))
        self.assertEqual(b.unregistered, ())

    def test_23_lazy_registered(self):
        import svagent
        self.assertIn("compounding_archive_view_live_regression", svagent._LAZY)

    # ---- 只读 / 零出域 ----
    def test_24_ast_readonly_no_network_no_exec(self):
        tree = ast.parse(open(os.path.join(ROOT, "svagent", "compounding_archive_view.py"), encoding="utf-8").read())
        mods = []
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                mods += [a.name for a in n.names]
            elif isinstance(n, ast.ImportFrom):
                mods.append(n.module or "")
        banned = ("requests", "urllib", "socket", "subprocess", "http", "runner")
        self.assertFalse([m for m in mods if m and any(b in m for b in banned)], mods)

    def test_25_no_false_compliance_claim(self):
        cv = current_view()
        sc = cv["cav_stats"]
        # 只报 stale 事实，绝不宣称测试真跑过/基线正确/已判定
        self.assertIn("cav_flag", sc)
        self.assertFalse(any("正确=True" in str(x) or "已判定=True" in str(x) for x in cv.values()))

    def test_26_zero_egress_no_push(self):
        src = open(os.path.join(ROOT, "svagent", "compounding_archive_view.py"), encoding="utf-8").read()
        # 无推送/上传/出域 API 调用
        self.assertFalse(any(x in src for x in ("git push", "requests.post", "urlopen", "PUT /contents")))


if __name__ == "__main__":
    unittest.main()
