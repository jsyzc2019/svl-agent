# -*- coding: utf-8 -*-
"""§4S211 独立审计整改回归测试。

覆盖五项机制层修复的负向场景与实测来源：
- B1 策略损坏拒绝覆写(数据丢失路径)
- B2 sync 守卫三类绕过(空覆盖/行内篡改/子目录)
- A1 e2e effect 四态 + 诚实字段实测(非空跑混入'通过'叙事)
- C1 enforce_chain=False 显式标记(消除静默关闭)
B3(workflow YAML 加固)为 CI 配置，由同步前结构校验覆盖，不入单测。
"""
import hashlib
import json
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sha12(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


class AuditRemediationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sys
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        kdir = os.path.join(ROOT, "life_kernel")
        if kdir not in sys.path:
            sys.path.insert(0, kdir)

    # ---------- B1 ----------
    def test_b1_prereg_sha(self):
        p = os.path.join(ROOT, "prereg_audit_remediation_20261130.json")
        self.assertTrue(os.path.exists(p))
        self.assertEqual(_sha12(p), "2e4f8351bc89", "预注册 SHA 不得事后改动")

    def test_b1_corrupt_policy_refused(self):
        import kernel as K
        d = tempfile.mkdtemp(prefix="b1_corrupt_")
        bad = os.path.join(d, "runtime_policy.json")
        open(bad, "w", encoding="utf-8").write("{ BROKEN JSON")
        before = open(bad, "rb").read()
        r = K.self_modify(reason="test:corrupt", policy_path=bad,
                          archive_dir=os.path.join(d, "arc"))
        self.assertEqual(r.get("error"), "POLICY_CORRUPTED")
        self.assertEqual(r.get("policy_corrupt_kind"), "CORRUPTED_JSON")
        self.assertFalse(r.get("accepted"))
        self.assertFalse(r.get("policy_written"))
        self.assertEqual(open(bad, "rb").read(), before, "损坏策略字节不得被覆写")

    def test_b1_schema_invalid_refused(self):
        import kernel as K
        d = tempfile.mkdtemp(prefix="b1_schema_")
        bad = os.path.join(d, "runtime_policy.json")
        json.dump({"unexpected": 1}, open(bad, "w", encoding="utf-8"))
        before = open(bad, "rb").read()
        r = K.self_modify(reason="test:schema", policy_path=bad,
                          archive_dir=os.path.join(d, "arc"))
        self.assertEqual(r.get("policy_corrupt_kind"), "SCHEMA_INVALID")
        self.assertEqual(open(bad, "rb").read(), before)

    def test_b1_absent_policy_initializes(self):
        import kernel as K
        d = tempfile.mkdtemp(prefix="b1_absent_")
        fresh = os.path.join(d, "fresh.json")
        r = K.self_modify(reason="test:fresh", policy_path=fresh,
                          archive_dir=os.path.join(d, "arc"))
        self.assertNotIn("error", r)  # 合法初始化不视为损坏

    # ---------- B2 ----------
    def test_b2_empty_overwrite_detected(self):
        from svagent.heartbeat_observable_crosscheck import check_sync_plan_guard
        p = "life_kernel/data/heartbeat_log.jsonl"
        remote = "\n".join(['{"at":"1"}', '{"at":"2"}', '{"at":"3"}'])
        v = check_sync_plan_guard([{"path": p, "content": ""}], {p: remote})
        self.assertEqual(v.flag, "SYNC_PLAN_WOULD_LOSE")
        self.assertGreater(v.counts["LINE_LOST_TOTAL"], 0)

    def test_b2_inline_tamper_detected(self):
        from svagent.heartbeat_observable_crosscheck import check_sync_plan_guard
        p = "life_kernel/data/base_beat_log.jsonl"
        remote = '\n'.join(['{"woken_by":"github_actions:run=1"}',
                            '{"woken_by":"github_actions:run=2"}'])
        tampered = '\n'.join(['{"woken_by":"github_actions:run=1"}',
                              '{"woken_by":"github_actions:run=2","constitution_ok":false}'])
        v = check_sync_plan_guard([{"path": p, "content": tampered}], {p: remote})
        self.assertEqual(v.flag, "SYNC_PLAN_WOULD_LOSE")
        self.assertIn(p, v.line_lost_by_path)

    def test_b2_subdirectory_detected(self):
        from svagent.heartbeat_observable_crosscheck import check_sync_plan_guard
        p = "life_kernel/data/evolution_archive/proposals.jsonl"
        v = check_sync_plan_guard(
            [{"path": p, "content": '{"a":1}'}], {p: '{"a":1}\n{"b":2}'})
        self.assertEqual(v.flag, "SYNC_PLAN_WOULD_LOSE")
        self.assertEqual(v.counts["LEDGERS_IN_PUSH"], 1)

    def test_b2_no_double_count(self):
        # 现有 live B 负例：5 run-id + 5 行，不得双计为 10
        from svagent.heartbeat_observable_crosscheck import sync_plan_guard_live_regression
        b = sync_plan_guard_live_regression()["case_B"]
        self.assertEqual(b["counts"]["WOULD_LOSE_TOTAL"], 5)

    # ---------- A1 ----------
    def test_a1_effect_taxonomy_present(self):
        from svagent.brain_e2e import run_brain_e2e
        r = run_brain_e2e()
        self.assertEqual(r["flag"], "BRAIN_E2E_GREEN")
        self.assertEqual(r["n_total"], 14)
        self.assertIn("effect_summary", r)
        self.assertIn("non_substantive_steps", r)
        self.assertTrue(all("effect" in s for s in r["steps"]))
        # 空跑/未验证步骤被如实列出(审计实证：verify_fix_effect/execute_takeover 等)
        self.assertIn("verify_fix_effect", r["non_substantive_steps"])
        self.assertIn("execute_takeover", r["non_substantive_steps"])

    def test_a1_honesty_fields_measured(self):
        from svagent.brain_e2e import run_brain_e2e, _ambient_daemon_probe
        r = run_brain_e2e()
        self.assertIn("honesty_sources", r)
        self.assertTrue(r["verdict_unchanged"])
        self.assertTrue(r["ambient_still_zero"])
        self.assertEqual(_ambient_daemon_probe(ROOT)["daemon_hits"], 0)

    def test_a1_negative_injection_still_gap(self):
        from svagent.brain_e2e import run_brain_e2e
        r = run_brain_e2e(_inject_fail={"sense"})
        self.assertEqual(r["flag"], "BRAIN_E2E_GAP")
        hit = [s for s in r["steps"] if s["step"] == "sense"][0]
        self.assertEqual(hit["effect"], "injected_fail")

    # ---------- C1 ----------
    def test_c1_disabled_marker(self):
        from svagent.forensic_gates import _require_chain as m1
        from svagent.forensic_gates_ext10 import _require_chain as m10
        for fn, args in ((m1, ("criterion", False, [])), (m10, (False, []))):
            m = fn(*args)
            self.assertEqual(m.get("chain_enforcement"), "DISABLED")
            self.assertIn("不具备链完整性保证", m.get("chain_honesty", ""))

    def test_c1_default_enforced_no_marker(self):
        from svagent.forensic_gates import _require_chain
        # 默认 True 时若证据齐全返回 chain dict(无 DISABLED 标记)；
        # 若证据缺失则抛 ChainIntegrityError——两者都不应出现 DISABLED 标记。
        try:
            m = _require_chain("criterion", True, [])
            self.assertNotEqual(m.get("chain_enforcement"), "DISABLED")
        except Exception as e:
            self.assertNotIn("DISABLED", str(e))


if __name__ == "__main__":
    unittest.main()
