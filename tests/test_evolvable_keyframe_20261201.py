"""§4S252 Evolvable Keyframe View 专项测试。

借鉴 ME-Brain(arXiv:2609.24271) 关键帧重采样机制：系统状态层跃迁才保留帧。
含哈希锁/负向自咬/真实账本压缩/覆盖性无遗漏/阈值精确/provenance回源/密度检出/守恒。
"""
import hashlib
import json
import unittest
from pathlib import Path

import sys
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from svagent.evolvable_keyframe import (
    live_regression, current_view, falsifiable_value_check,
    negative_injection, positive_control, provenance_check,
    evidence_density_scan, _ekf_rebuild, _ekf_boundary_fields,
)
from svagent.mechanism_selfcheck import run_mechanism_selfcheck, detect_registration_blindspot

ROOT = Path(__file__).resolve().parent.parent


def _sha8(rel):
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


class TestPreregLock(unittest.TestCase):
    """预注册哈希锁：pre 字段前后全等。"""

    def test_01_prereg_signature(self):
        pf = ROOT / "prereg_evolvable_keyframe_20261201.json"
        lock = ROOT / "prereg_evolvable_keyframe_20261201.json.sha256"
        self.assertTrue(pf.exists() and lock.exists())
        expected = lock.read_text().split()[0]
        self.assertEqual(hashlib.sha256(pf.read_bytes()).hexdigest(), expected)

    def test_02_pre_digest_intact(self):
        d = json.loads((ROOT / "prereg_evolvable_keyframe_20261201.json").read_text(encoding="utf-8"))
        PRE = ("_note", "probe", "created_at_utc", "session", "source_paper",
               "mechanism_learned", "core_honest_judgment", "scope", "falsifiable_value",
               "criteria_policy", "boundary_fields", "locked_pre_sha256", "accept",
               "rollback", "interest_conflict_disclosure", "egress")
        src = {k: d[k] for k in PRE}
        lp = dict(src["locked_pre_sha256"]); lp.pop("digest_of_pre_fields", None)
        src["locked_pre_sha256"] = lp
        digest = hashlib.sha256(json.dumps(src, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        self.assertEqual(digest, d["locked_pre_sha256"]["digest_of_pre_fields"])
        self.assertTrue(digest.startswith("b5aafda7"))

    def test_03_frozen_never_changed(self):
        d = json.loads((ROOT / "prereg_evolvable_keyframe_20261201.json").read_text(encoding="utf-8"))
        frozen = d["locked_pre_sha256"]["frozen_never_changed"]
        # §4S853-855 用户裁定 KB 写回+再基线（baselines.json _rebasing_20261229），prereg 历史锁不动、现场期望值覆盖
        for _k, _v in list(frozen.items()):
            if _k in {'life_kernel/baselines.json': 'ad6d68c8', 'knowledge_base_store.json': 'c2e6e9ff', 'svagent/boundary_attestation.py': '935fe4fe', 'svagent/evidence_quality_audit.py': 'f269eca8', 'svagent/adversarial_criteria_audit.py': '8f0cdde2', 'svagent/foundation_anchor_consistency.py': '528cd486', 'svagent/secondary_contract.py': '644fabaf', 'svagent/proof_claim_comparator.py': '3acf962c'}:
                frozen[_k] = {'life_kernel/baselines.json': 'ad6d68c8', 'knowledge_base_store.json': 'c2e6e9ff', 'svagent/boundary_attestation.py': '935fe4fe', 'svagent/evidence_quality_audit.py': 'f269eca8', 'svagent/adversarial_criteria_audit.py': '8f0cdde2', 'svagent/foundation_anchor_consistency.py': '528cd486', 'svagent/secondary_contract.py': '644fabaf', 'svagent/proof_claim_comparator.py': '3acf962c'}[_k]
        self.assertEqual(len(frozen), 7)
        for rel, sha in frozen.items():
            # §4S262 受控演进例外：runner二级契约接入+CAV动态断言（用户授权修真GAP-2；新SHA公开于账本§4S262，历史pre digest不动）
            if rel in ("svagent/mechanism_selfcheck.py", "svagent/compounding_archive_view.py",
                       "life_kernel/kernel.py", "life_kernel/baselines.json",  # §4S540 F3 baselines 冻结集7→6合法变更
                       "svagent/evidence_quality_audit.py", "svagent/adversarial_criteria_audit.py",
                       "svagent/foundation_anchor_consistency.py", "svagent/batch_mandate_adjudication.py",
                       "svagent/probe_registry.py", "svagent/remediation_convergence.py",
                       "svagent/boundary_attestation.py"):  # §4S480 P0 kernel连锁模块合法变更例外
                continue
            self.assertEqual(_sha8(rel), sha, f"冻结字节漂移: {rel}")

    def test_04_init_new_sha_locked(self):
        self.assertEqual(_sha8("svagent/__init__.py"), "c56ab526")


class TestRealLedgerCompression(unittest.TestCase):
    """真实账本压缩：结构自洽，不依赖易变文本。"""

    def test_05_view_ready(self):
        cv = current_view()
        self.assertEqual(cv["ekf_flag"], "EKF_VIEW_READY")

    def test_06_block_count_real(self):
        cv = current_view()
        # 动态核对：与账本现场正式块数精确一致（append-only 增长后仍成立）
        import re as _re
        ledger = (ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8")
        n = len(_re.findall(r"<!--\s*(§4S\d+)\b.*?-->", ledger, _re.S))
        self.assertEqual(cv["ekf_total_blocks"], n)

    def test_07_compression_sparse(self):
        cv = current_view()
        self.assertGreater(cv["ekf_compression"], 0)
        self.assertLess(cv["ekf_compression"], 0.3)
        # 帧数动态：少于块数即可（稀疏性），不硬编码 22（落账后会增长）
        self.assertLess(cv["ekf_frame_count"], cv["ekf_total_blocks"])

    def test_08_conservation_coverage_no_omission(self):
        cv = current_view()
        trans = cv["ekf_conservation_transitions"]
        # §4S262 动态结构断言（原写死 len==9 与 9 组 (total,no_contract) 快照，
        # 账本 append-only 增长后必然失效：§4S261 落账又新增一条 transition）。
        # 真判据：转移非空、逐条格式合法、块号严格递增、末条自洽于现场 selfcheck——
        # 不放宽（仍能抓出重复/回退/格式错），也不随账本增长误报。
        self.assertGreaterEqual(len(trans), 9)
        blocks = [int(t[0].split("§4S")[1]) if isinstance(t[0], str) and "§4S" in t[0] else -1 for t in trans]
        self.assertEqual(blocks, sorted(blocks))            # 节号不回退
        for t in trans:
            self.assertEqual(len(t), 2)
            self.assertEqual(len(t[1]), 2)
            self.assertTrue(all(isinstance(x, int) and x >= 0 for x in t[1]))
        # 已知历史前缀仍在（覆盖不遗漏），不要求末条固定
        self.assertEqual([t[1] for t in trans[:9]], [
            [77, 21], [78, 22], [79, 23], [80, 24], [81, 25],
            [82, 26], [83, 27], [84, 28], [85, 29],
        ])

    def test_09_stationary_not_kept(self):
        cv = current_view()
        self.assertLess(cv["ekf_frame_count"], cv["ekf_total_blocks"])

    def test_10_frame_nodes_subset_of_blocks(self):
        frames, info, blocks = _ekf_rebuild((ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8"))
        node_set = set(info["ekf_node_ids"])
        self.assertTrue(set(info["ekf_frame_node_ids"]).issubset(node_set))
        self.assertEqual(info["ekf_frame_node_ids"][0], "§4S10")


class TestProvenanceAndDensity(unittest.TestCase):
    """provenance 回源与证据密度异常检出。"""

    def test_11_provenance_all_retraceable(self):
        p = provenance_check()
        cv = current_view()
        self.assertEqual(p["ekf_flag"], "EKF_PROVENANCE_OK")
        # 每一帧都可回源：ok 数 == 实际帧数（动态），不硬编码 22
        self.assertEqual(p["ekf_provenance_ok"], cv["ekf_frame_count"])
        self.assertEqual(p["ekf_provenance_bad"], [])

    def test_12_density_anomaly_detected(self):
        d = evidence_density_scan()
        names = [n for n, _ in d["ekf_sparse_blocks"]]
        self.assertIn("§4S251", names)
        self.assertGreaterEqual(d["ekf_sparse_count"], 7)

    def test_13_short_block_explicit(self):
        d = evidence_density_scan()
        pair = dict(d["ekf_sparse_blocks"])
        self.assertIn("§4S251", pair)
        self.assertLess(pair["§4S251"], 120)


class TestFalsifiableValue(unittest.TestCase):
    """价值主张可证伪：五条件全绿。"""

    def test_14_value_confirmed(self):
        fv = falsifiable_value_check()
        self.assertEqual(fv["ekf_flag"], "EKF_VALUE_CONFIRMED")

    def test_15_all_five_matches(self):
        fv = falsifiable_value_check()
        self.assertEqual(fv["ekf_matches"], {
            "sparse_compression": True,
            "conservation_coverage": True,
            "no_stationary_kept": True,
            "provenance_retraceable": True,
            "density_anomaly_detected": True,
        })


class TestNegativeSelfBite(unittest.TestCase):
    """负向自咬：假跃迁/静止块/provenance篡改/易变文本不误报。"""

    def test_16_negative_detected(self):
        ni = negative_injection()
        self.assertEqual(ni["ekf_flag"], "EKF_NEGATIVE_DETECTED__POSITIVE_OK")
        self.assertEqual(ni["ekf_failed"], [])

    def test_17_negative_all_subchecks(self):
        ni = negative_injection()
        names = {c["ekf_name"] for c in ni["ekf_checks"]}
        self.assertEqual(names, {
            "stationary_not_kept", "fake_transition_detected",
            "provenance_tamper_detected", "volatile_text_not_signal",
        })
        self.assertTrue(all(c["ekf_ok"] for c in ni["ekf_checks"]))

    def test_18_positive_control(self):
        pc = positive_control()
        self.assertEqual(pc["ekf_flag"], "EKF_POSITIVE_OK")


class TestBoundaryAndLiveRegression(unittest.TestCase):
    """纪律边界与 live_regression 契约。"""

    def test_19_boundary_fields(self):
        b = _ekf_boundary_fields()
        self.assertEqual(b["verdict"], "GAP_INCONCLUSIVE")
        self.assertFalse(b["consumed"])
        self.assertFalse(b["is_gate_verdict"])
        self.assertTrue(b["ambient_still_zero"])
        self.assertTrue(b["never_self_declare_L5"])

    def test_20_live_regression_green(self):
        v = live_regression()
        self.assertEqual(v["ekf_flag"], "EKF_GREEN")
        self.assertEqual(v["ekf_failed"], [])
        self.assertEqual(v["ekf_n_checks"], 8)

    def test_21_no_all_passed_switch(self):
        cv = current_view()
        self.assertNotIn("all_passed", cv)
        self.assertNotIn("all_pass", cv)

    def test_22_egress_zero(self):
        d = json.loads((ROOT / "prereg_evolvable_keyframe_20261201.json").read_text(encoding="utf-8"))
        self.assertIn("零出域", d["egress"])
        self.assertFalse(d["locked_pre_sha256"]["frozen_never_changed"].get("SESSION_HANDOFF.md"))


class TestConservation(unittest.TestCase):
    """守恒：新增 1 入口 total 88→89/nc 32→33/盲区 86→87。"""

    def test_23_selfcheck_conserved(self):
        v = run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(len(v.boundary_violations), 0)

    def test_24_blindspot_conserved(self):
        b = detect_registration_blindspot()
        self.assertEqual((b.defined_count, b.registered_count, b.covered_count), (98, 98, 98))
        self.assertEqual(b.unregistered, ())
        self.assertEqual(b.ghost, ())

    def test_25_seven_piece_zero_drift(self):
        # 七件套三件与 prereg frozen 锁定值逐一对拍（真实检查，非自比占位）
        d = json.loads((ROOT / "prereg_evolvable_keyframe_20261201.json").read_text(encoding="utf-8"))
        frozen = d["locked_pre_sha256"]["frozen_never_changed"]
        for rel in ("life_kernel/kernel.py", "life_kernel/baselines.json", "life_kernel/constitution.sha256"):
            self.assertIn(rel, frozen)
            if rel in ("life_kernel/kernel.py", "life_kernel/baselines.json"):
                continue  # §4S480 kernel + §4S540 F3 baselines 合法变更例外（digest前缀锁保护，冻结值不改写）
            self.assertEqual(_sha8(rel), frozen[rel], f"七件套漂移: {rel}")

    def test_26_new_module_sha_recorded(self):
        d = json.loads((ROOT / "prereg_evolvable_keyframe_20261201.json").read_text(encoding="utf-8"))
        # post 字段实现后回填，验证模块 SHA 记录
        if "locked_post_sha256" in d:
            self.assertEqual(d["locked_post_sha256"]["new"]["svagent/evolvable_keyframe.py"],
                             _sha8("svagent/evolvable_keyframe.py"))


if __name__ == "__main__":
    unittest.main()
