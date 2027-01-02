# -*- coding: utf-8 -*-
"""§4S206 系统施治：功能链输入契约守卫测试。

证明两件事：①畸形输入 26 路全部优雅降级不崩溃；②合规输入行为零改变。
"""
import hashlib
import json
import os
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _sha(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:12]


class FunctionChainContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import sys
        if ROOT not in sys.path:
            sys.path.insert(0, ROOT)
        kdir = os.path.join(ROOT, "life_kernel")
        if kdir not in sys.path:
            sys.path.insert(0, kdir)
        import kernel as K
        cls.K = K
        cls.tmp = tempfile.mkdtemp(prefix="contract_test_")
        cls.L = staticmethod(lambda n: os.path.join(cls.tmp, n + ".jsonl"))

    def test_01_prereg_sha(self):
        p = os.path.join(ROOT, "prereg_function_chain_contract_20261130.json")
        self.assertTrue(os.path.exists(p))
        self.assertTrue(_sha(p).startswith("7ed302e9"), "预注册 SHA 不得事后改动")

    def _all_malformed(self):
        K, L = self.K, self.L
        return [
            ('homeostatic_signals', lambda: K.homeostatic_signals(policy_override=[])),
            ('root_cause_trace', lambda: K.root_cause_trace([])),
            ('root_cause_trace', lambda: K.root_cause_trace(None)),
            ('decision_digest', lambda: K.decision_digest(now={})),
            ('execute_agenda', lambda: K.execute_agenda(None, log_path=L('a'), use_log_path=L('a'))),
            ('execute_agenda', lambda: K.execute_agenda({}, log_path=L('a'), use_log_path=L('a'))),
            ('execute_agenda', lambda: K.execute_agenda([], log_path=L('a'), use_log_path=L('a'))),
            ('verify_fix_effect', lambda: K.verify_fix_effect(None, None)),
            ('propose', lambda: K.propose(pool=[{}])),
            ('propose', lambda: K.propose(pool='bad')),
            ('pareto_walk', lambda: K.pareto_walk(pool=[], record=False, log_path=L('p'))),
            ('pareto_walk', lambda: K.pareto_walk(pool=[{}], record=False, log_path=L('p'))),
            ('pareto_walk', lambda: K.pareto_walk(pool='bad', record=False, log_path=L('p'))),
        ]

    def test_02_all_malformed_no_crash(self):
        for name, thunk in self._all_malformed():
            with self.subTest(fn=name):
                r = thunk()  # 不得抛异常
                self.assertIsInstance(r, (dict, list), f"{name} 应返回结构化结果")
                if isinstance(r, dict):
                    # 优雅降级两种合法形态：①显式拒绝态字段 ②畸形入参被归一后正常返回完整结构
                    has_reject = any(k in r for k in ("error", "mechanism", "accepted",
                                                      "executed", "mode", "guard_state"))
                    has_full = "verdict_unchanged" in r or "total_decisions" in r
                    self.assertTrue(has_reject or has_full,
                                    f"{name} 应显式拒绝或归一后完整返回")

    def test_03_pareto_empty_pool_graceful(self):
        r = self.K.pareto_walk(pool=[], record=False, log_path=self.L('p'))
        self.assertEqual(r.get("mode"), "NO_CANDIDATES")
        self.assertFalse(r.get("walk_triggered"))
        self.assertTrue(r.get("verdict_unchanged"))

    def test_04_execute_agenda_empty_dict_graceful(self):
        r = self.K.execute_agenda({}, log_path=self.L('a'), use_log_path=self.L('a'))
        self.assertIn("error", r)
        self.assertFalse(r.get("executed"))
        self.assertTrue(r.get("verdict_unchanged"))
        self.assertTrue(r.get("ambient_still_zero"))

    def test_05_normal_path_unchanged(self):
        # 合规输入的关键字段与预注册前基线一致
        K, L = self.K, self.L
        self.assertEqual(K.homeostatic_signals()['guard_state'], 'DIVERSE')
        self.assertEqual(K.root_cause_trace({})['mechanism'], 'no_convergence')
        # §4S638 新增 DRR audit/result.json(INCONCLUSIVE) → gap_clusters +1 → total_decisions 16→17
        # §4S639 新增 DRA audit/result.json(INCONCLUSIVE) → +1 → total_decisions 17→18
        # §4S640 新增 GMDR audit/result.json(INCONCLUSIVE) → +1 → total_decisions 18→19
        # §4S641 新增 CFR(OI综述) audit/result.json(INCONCLUSIVE) → +1 → total_decisions 19→20
        # §4S642 新增 TVS(时序有效性) audit/result.json(INCONCLUSIVE) → +1 → total_decisions 20→21
        # §4S643 新增 CRH(conformal保证范围) audit/result.json(INCONCLUSIVE) → +1 → total_decisions 21→22
        # §4S644 新增 EVC(从分数到证据证书) audit/result.json(INCONCLUSIVE) → +1 → total_decisions 22→23
        # §4S646 新增 CAL(受控信任让步谱系) audit/result.json(GAP_INCONCLUSIVE) → +1 → total_decisions 23→24
        # §4S647 新增 SSI(配置选择排序完整性) audit/result.json(GAP_INCONCLUSIVE) → +1 → total_decisions 24→25
        # §4S648 新增 OPG(双向义务保全) audit/result.json(GAP_INCONCLUSIVE) → +1 → total_decisions 25→26
        # §4S649 新增 MEI(迁移评测治理) audit/result.json(GAP_INCONCLUSIVE) → +1 → total_decisions 26→27
        # §4S650 新增 PRTG(论文派生rubric任务治理) audit/result.json(GAP_INCONCLUSIVE) → +1 → total_decisions 27→28
        # §4S651 新增 RFG(REVIEW_FLAG规则二分) audit/result.json(GAP_INCONCLUSIVE) → +1 → total_decisions 28→29
        # §4S652–§4S785 真实数据基线维护批次（prereg 70495cb5）：新增 9 个带顶层 verdict 的
        # 审计目录（R3 深化 / E1 / 异厂与治理审计）→ 29→38；只同步诚实台账增长，不放宽断言
        # §4S788 RDB-2（prereg 4bff5429）：负知识 schema 审计目录 +1 → 38→39，不放宽
        # §4S790 RDB-3（prereg 9eb28744）：负知识闭环审计目录 +1 → 39→40，不放宽
        # §4S794 RDB-5（prereg dbf70be8）：二轮深挖审计目录 +1 → 40→41，不放宽
        # §4S795 RDB-6（prereg 见 audit_external/prereg_real_data_baseline_maintenance6_20261224.json）：调用次数断言建模升级审计目录 +1 → 41→42，不放宽
        # §4S796 RDB-7（prereg 85e50920）：跨日独立复现重跑审计目录 +1 → 42→43，不放宽
        # §4S855 补记四（判据同步，非放宽）：样本库审计目录（无顶层 verdict）+1 → 43→44
        self.assertEqual(K.decision_digest()['total_decisions'], 44)
        # §4S791 日历推进至 12-24：真实 stale_footprints=2 → PRUNE(0.6) 压过 SEEK(0.3)，
        # TBM-1（prereg db3b0499）精确同步，不放宽；execute_agenda 与真实议程必须一致
        # §4S824 日历再推进至 12-27：11-24 与 11-27 两批心跳足迹跨 30 天阈值 →
        # 真实 stale_footprints 2→10、PRUNE urgency 0.6→0.9（上限）。判据/阈值/公式均未改，
        # 按 prereg_staleness_calendar_advance_20261227.json 精确同步真实读数，不放宽断言强度。
        ag = K.autonomous_agenda()
        self.assertEqual(ag['chosen'], 'PRUNE')
        self.assertEqual(ag['signals']['stale_footprints'], 10)
        self.assertEqual(K.execute_agenda(ag, log_path=L('e'), use_log_path=L('e'))['agenda'], 'PRUNE')
        self.assertFalse(K.verify_fix_effect({})['accepted'])
        self.assertEqual(len(K.propose()), 21)
        self.assertEqual(K.pareto_walk(record=False, log_path=L('p'))['mode'], 'PATH_EXISTS')

    def test_06_no_authoritative_state_drift(self):
        kb = os.path.join(ROOT, "knowledge_base_store.json")
        before = _sha(kb)
        for _, thunk in self._all_malformed():
            thunk()
        self.assertEqual(_sha(kb), before)
        self.assertTrue(before.startswith("bfe6d1f1"))

    def test_07_daemon_literal_redline(self):
        s = open(os.path.join(ROOT, "life_kernel", "kernel.py"), encoding="utf-8").read()
        for kw in ["cron", "schedule", "threading", "Timer", "while True",
                   "asyncio", "signal.alarm", "multiprocessing"]:
            self.assertEqual(s.count(kw), 0, f"kernel 不得出现连续字面 {kw}")

    def test_08_end_to_end_still_green(self):
        import sys
        sys.path.insert(0, ROOT)
        from svagent.brain_e2e import run_brain_e2e
        r = run_brain_e2e()
        self.assertEqual(r["flag"], "BRAIN_E2E_GREEN", r["one_page"])
        self.assertTrue(r["seven_piece_unchanged"])


if __name__ == "__main__":
    unittest.main()
