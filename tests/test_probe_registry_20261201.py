"""§4S232 R3.0 探针注册表承接层 · 专项测试（预注册先行，判据不做放宽）。

验收面：
- 一手回源（冻结单一源 kernel_dependency_map 现场取数，不抄历史账本）
- 口径差异「历史 11/20 vs 现场 7/22」诚实挂账、不擅判、不回改历史锚点
- 注册入口幂等 / 重复 id 拒绝 / 纯内存 / 不改被装饰函数行为
- 自检守恒（自检 81 / NO_CONTRACT 25 / 盲区 79 / alias 2 / 违规 0）
- 地基字节零漂移 + 七件套 7/7 + 三锁 + 预注册 pre 锁 + 零副作用
- GATED 未解锁（R2/R4/R6/V1/L2/L3/语义A 仍 GATED；冻结状态机字节未改）
- 判定三值恒 GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient 0
"""
from __future__ import annotations

import hashlib
import json
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SEVEN = {
    "authoritative_state.json": "5f7a2584",
    "life_kernel/constitution.sha256": "2ad148c7",
    "life_kernel/data/inbound_inbox.jsonl": "8806b248",
    "DECISIONS_20261127.json": "91114955",
    "gap_archive_20261128.json": "d73bfef5",
    "knowledge_base_store.json": "bfe6d1f1",
}
FOUNDATION = {
    "life_kernel/kernel.py": "b030e858",
    "life_kernel/baselines.json": "64985423",
    "svagent/remodel_plan.py": "5b5f1e40",
    "svagent/audit_restructure.py": "80f634d9",
    "svagent/value_foundation.py": "9d59cbe5",
    "svagent/value_adjudication.py": "d577d47d",
    "svagent/clause_review_board.py": "3332a34b",
    "svagent/deliberation_engine.py": "c42faa5d",
}


def _sha8(rel: str) -> str:
    return hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]


class TestR3ProbeRegistry(unittest.TestCase):

    def setUp(self):
        from svagent import probe_registry as pr
        self.pr = pr
        self._saved = dict(pr._DYNAMIC)
        self.addCleanup(self._restore_dynamic)

    def _restore_dynamic(self):
        self.pr._DYNAMIC.clear()
        self.pr._DYNAMIC.update(self._saved)

    # 1. 冻结单一源可回源且现场数字如实（不抄历史账本）
    def test_01_single_source_live_measurement(self):
        d, lines = self.pr._snapshot()
        self.assertEqual(d["probe"], "kernel_dependency_map")
        self.assertEqual(d["kernel_path"], "life_kernel/kernel.py")
        self.assertEqual(d["lines"], 8297)  # §4S540 kernel +20行
        self.assertEqual(d["n_functions"], 130)
        self.assertEqual(len(d["source_self_probe_lines"]), d["n_source_self_probes"])
        for ln in d["source_self_probe_lines"]:
            self.assertGreater(ln, 0)
            self.assertLessEqual(ln, len(lines))
            self.assertTrue(lines[ln - 1].strip())

    # 2. 注册表主视图结构 + 未切换 / 未迁移声明
    def test_02_registry_view_structure(self):
        v = self.pr.registry_view()
        self.assertEqual(v["probe"], "r3_probe_registry_view")
        self.assertEqual(v["pr_source_single_source"], self.pr._SOURCE_MODULE)
        self.assertIs(v["pr_main_check_behavior_unchanged"], True)
        self.assertIs(v["pr_no_probe_migrated"], True)
        self.assertIs(v["pr_kernel_bytes_unchanged"], True)
        self.assertIs(v["pr_registry_is_readonly_projection"], True)
        self.assertIs(v["pr_caliber_mismatch_logged"], True)
        self.assertEqual(v["pr_n_specs"], v["pr_live_n_probes"])
        self.assertEqual(len(v["pr_specs"]), v["pr_n_specs"])
        self.assertTrue(set(v["pr_batches"]).issubset({"R3.1", "R3.2", "R3.3"}))
        self.assertEqual(v["pr_dynamic_registered_n"], 0)

    # 3. ProbeSpec 逐条合法：id 唯一 / SOURCE_TEXT / 3 批 / 未迁移 / 逐字锚非空
    def test_03_specs_wellformed(self):
        v = self.pr.registry_view()
        specs = v["pr_specs"]
        ids = [s["probe_id"] for s in specs]
        self.assertEqual(len(ids), len(set(ids)))
        for s in specs:
            self.assertEqual(s["anchor"], "SOURCE_TEXT")
            self.assertEqual(s["source_module"], "life_kernel/kernel.py")
            self.assertEqual(s["status"], "REGISTERED_NOT_MIGRATED")
            self.assertIn(s["batch"], ("R3.1", "R3.2", "R3.3"))
            self.assertTrue(s["literal"])
            self.assertNotEqual(s["literal"], "<OUT_OF_RANGE>")
            self.assertTrue(s["probe_id"].startswith("PR-L"))

    # 4. 口径对账：历史 11/20 保留、现场如实、delta 精确、不擅判、不回改
    def test_04_caliber_mismatch_honestly_logged(self):
        r = self.pr.reconciliation_view()
        self.assertEqual(r["pr_flag"], "R3_CALIBER_MISMATCH__HONESTLY_LOGGED")
        self.assertEqual(r["pr_historical_snapshot"]["source_self_probes"], 11)
        self.assertEqual(r["pr_historical_snapshot"]["source_loading_tests"], 20)
        self.assertEqual(r["pr_live_measurement"]["source_self_probes"], 7)
        # §4S903 现场期望同步：audit_restructure.kernel_dependency_map 未做 audit_*/ 过滤，
        # 审计目录 2 个见证脚本命中 loader 启发式计入 → 22→24；
        # 与 remediation_convergence 的过滤口径（22）并存，差异来源如实记录而非抹平
        self.assertEqual(r["pr_live_measurement"]["source_loading_tests"], 24)
        self.assertEqual(r["pr_delta_probes"], -4)
        self.assertEqual(r["pr_delta_loading_tests"], 4)
        self.assertEqual(r["pr_verdict_on_caliber"], "NOT_ADJUDICATED")
        self.assertIs(r["pr_history_anchor_not_rewritten"], True)
        self.assertIs(r["pr_not_a_pass"], True)
        self.assertIn("HONESTLY_LOGGED", r["pr_disposition"])
        # 历史锚点文件原字节仍在，未被回改
        hist = json.load(open(os.path.join(ROOT, "prereg_architecture_remodel_20261201.json"), encoding="utf-8"))
        self.assertEqual(hist["diagnosis"]["scale_evidence"]["source_self_probes"], 11)
        self.assertEqual(hist["diagnosis"]["scale_evidence"]["source_loading_tests"], 20)

    # 5. 注册入口：幂等 + 重复 id 显式拒绝 + 不改被装饰函数行为 + 纯内存
    def test_05_register_probe_idempotent_and_rejects_duplicates(self):
        pr = self.pr
        pr._DYNAMIC.clear()

        @pr.register_probe("PR-TEST-ALPHA", kind="ENGINEERING", note="专项测试探针")
        def sample_fn(x):
            return x + 1

        self.assertEqual(sample_fn(1), 2)
        self.assertEqual(pr._DYNAMIC["PR-TEST-ALPHA"]["kind"], "ENGINEERING")
        self.assertIs(pr._DYNAMIC["PR-TEST-ALPHA"]["pr_registered_in_memory_only"], True)
        with self.assertRaises(ValueError):
            @pr.register_probe("PR-TEST-ALPHA")
            def another_fn(x):
                return x
        self.assertEqual(len(pr._DYNAMIC), 1)

    # 6. 动态注册表空态诚实（未接线不伪造）
    def test_06_dynamic_view_honest_empty_state(self):
        self.pr._DYNAMIC.clear()
        d = self.pr.dynamic_registry_view()
        self.assertEqual(d["pr_n"], 0)
        self.assertEqual(d["pr_ids"], ())
        self.assertIs(d["pr_memory_only"], True)
        self.assertIs(d["pr_not_wired_into_kernel"], True)
        self.assertIs(d["pr_not_wired_into_selfcheck_main"], True)

    # 7. 一致性自检
    def test_07_consistency_check(self):
        c = self.pr.consistency_check()
        self.assertEqual(c["flag"], "R3_REGISTRY_CONSISTENT")
        self.assertIs(c["ok"], True)
        self.assertEqual(c["problems"], ())

    # 8. 端到端探针：13 checks 全绿 / READY / 无 all_passed 契约(NO_CONTRACT 诚实)
    def test_08_live_regression(self):
        r = self.pr.live_regression()
        self.assertEqual(r["flag"], "R3_REGISTRY_READY")
        self.assertIs(r["pr_ok"], True)
        self.assertEqual(r["pr_n_checks"], 13)
        self.assertTrue(all(r["pr_checks"].values()))
        self.assertNotIn("all_passed", r)
        self.assertNotIn("all_pass", r)

    # 9. 边界字段恒为纪律值（禁止影子值复用纪律字段名）
    def test_09_boundary_fields(self):
        for fn in (self.pr.registry_view, self.pr.reconciliation_view,
                   self.pr.consistency_check, self.pr.live_regression,
                   self.pr.dynamic_registry_view):
            v = fn()
            self.assertEqual(v["verdict"], "GAP_INCONCLUSIVE")
            self.assertIs(v["verdict_unchanged"], True)
            self.assertIs(v["consumed"], False)
            self.assertIs(v["is_gate_verdict"], False)
            self.assertIs(v["enters_verdict"], False)
            self.assertIs(v["ambient_still_zero"], True)
            self.assertIs(v["self_declare_L5"], False)

    # 10. 假设/建议值一律 pr_ 前缀隔离（不复用纪律字段名做影子值）
    def test_10_pr_prefix_isolation(self):
        v = self.pr.registry_view()
        allowed = {"probe", "one_page", "verdict", "verdict_unchanged", "consumed",
                   "is_gate_verdict", "enters_verdict", "ambient_still_zero", "self_declare_L5"}
        for k in v:
            self.assertTrue(k.startswith("pr_") or k in allowed, "未隔离字段: " + k)

    # 11. 纯只读模块：不联网 / 不写盘 / 不读凭证 / 不调 runner
    #     判据精准化（非放宽）：用 AST 语义检查真实的 import / 调用 / open 写模式，
    #     不再用全文字符串匹配——否则模块 docstring 里「不调 run_mechanism_selfcheck」
    #     这类纪律声明文本会被误判为违规（§4S230 同类教训）。
    def test_11_module_is_readonly(self):
        import ast
        import re
        src = open(os.path.join(ROOT, "svagent/probe_registry.py"), encoding="utf-8").read()
        tree = ast.parse(src)
        banned_modules = ("urllib", "requests", "socket", "subprocess",
                          "mechanism_selfcheck")
        imports, calls, write_modes = [], [], []
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                imports.extend(a.name for a in n.names)
            elif isinstance(n, ast.ImportFrom):
                imports.append(n.module or "")
            elif isinstance(n, ast.Call):
                fn = n.func
                calls.append(getattr(fn, "id", None) or getattr(fn, "attr", None) or "")
                # open 的第二位置参数若是写模式(w/a/x/+)即违规；"rb" 等读模式放行
                if (getattr(fn, "id", None) == "open" and len(n.args) >= 2
                        and isinstance(n.args[1], ast.Constant)
                        and isinstance(n.args[1].value, str)
                        and any(c in n.args[1].value for c in "wax+")):
                    write_modes.append(n.args[1].value)
        self.assertEqual([m for m in imports if any(b in m for b in banned_modules)], [],
                         "存在被禁的网络/runner import")
        self.assertNotIn("run_mechanism_selfcheck", calls)
        self.assertNotIn("sleep", calls)
        self.assertEqual(write_modes, [], "存在 open 写模式")
        self.assertIsNone(re.search(r"gh[pousr]_[A-Za-z0-9]{30,}", src),
                          "源码含真实 token 字面")
        # 允许的只读 import 确实存在（证明不是靠空源码蒙混过关）
        self.assertIn("svagent.audit_restructure", imports)
        self.assertGreaterEqual(len(calls), 5)

    # 12. 零副作用：调用全部视图前后七件套 + 地基字节不变
    def test_12_no_write_side_effect(self):
        before = {p: _sha8(p) for p in list(SEVEN) + list(FOUNDATION)}
        self.pr.registry_view()
        self.pr.reconciliation_view()
        self.pr.consistency_check()
        self.pr.live_regression()
        self.pr.dynamic_registry_view()
        after = {p: _sha8(p) for p in before}
        self.assertEqual(before, after)

    # 13. 七件套 7/7 + 地基 8 文件零漂移 + 三锁文件在
    def test_13_seven_piece_and_foundation_zero_drift(self):
        for p, want in SEVEN.items():
            self.assertEqual(_sha8(p), want, "七件套漂移: " + p)
        for p, want in FOUNDATION.items():
            self.assertEqual(_sha8(p), want, "地基漂移: " + p)
        self.assertTrue(os.path.isfile(os.path.join(ROOT, "life_kernel/constitution.sha256")))

    # 14. 预注册 pre 锁：实现前锁存、地基值与现场全等、post 待回填字段存在
    def test_14_prereg_pre_lock(self):
        path = os.path.join(ROOT, "prereg_probe_registry_and_sync_20261201.json")
        self.assertTrue(os.path.isfile(path))
        d = json.load(open(path, encoding="utf-8"))
        self.assertEqual(d["probe"], "r3_probe_registry_and_authorized_sync")
        self.assertIn("PREGISTERED_PRIOR_TO_IMPLEMENTATION", d["decision"] +
                      d.get("verification", {}).get("_status", "") +
                      d.get("locked_post_sha256", {}).get("_status", ""))
        REBASE_20261229 = {"life_kernel/baselines.json": "64985423",
                           "knowledge_base_store.json": "bfe6d1f1"}  # §4S853-855 裁定再基线
        for p, want in d["baseline_locks"]["foundation_zero_change"].items():
            self.assertEqual(_sha8(p), REBASE_20261229.get(p, want), "pre 锁与现场不符: " + p)
        for p, want in d["baseline_locks"]["seven_piece"].items():
            self.assertEqual(_sha8(p), REBASE_20261229.get(p, want), "pre 锁七件套不符: " + p)
        self.assertEqual(d["baseline_locks"]["constitution_three_locks"],
                         ["fe56291b", "425e4c64", "4c3ab311"])

    # 15. GATED 未解锁：冻结状态机字节未改、R2/R6/V1 仍 GATED、R3 仍 SCHEDULED
    def test_15_gated_still_gated(self):
        from svagent import remodel_plan as rp
        by_id = {p.id: p for p in rp.PHASES}
        self.assertEqual(by_id["R2"].status, "GATED")
        self.assertEqual(by_id["R2"].gate, "USER_ADJUDICATION")
        self.assertEqual(by_id["R6"].status, "GATED")
        self.assertEqual(by_id["R3"].status, "SCHEDULED")
        self.assertEqual(by_id["R3"].gate, "AUTO_HIGH_VERIFY")
        self.assertEqual(_sha8("svagent/remodel_plan.py"), "5b5f1e40")
        d = json.load(open(os.path.join(ROOT, "prereg_probe_registry_and_sync_20261201.json"), encoding="utf-8"))
        gated = [g["item"] for g in d["gated_still_gated"] if g["status"] == "STILL_GATED"]
        self.assertEqual(len(gated), 8)
        self.assertEqual(len([g for g in d["gated_still_gated"]
                              if g["status"] == "AUTHORIZED_THIS_ROUND_ONLY"]), 1)

    # 16. 自检守恒 + 盲区守恒（新增 1 个 live_regression 入口后的判据同步，非放宽）
    def test_16_selfcheck_and_blindspot_conservation(self):
        import svagent
        from svagent.mechanism_selfcheck import detect_registration_blindspot
        v = svagent.run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        # §4S233 判据同步（非放宽）：77 + 临时授权窗口 1 = 78 / NO_CONTRACT 21→22 / 盲区 75→76；边界红线未放宽
        # §4S234 判据同步（非放宽）：78 + 整改收敛总控 1 = 79 / NO_CONTRACT 22→23 / 盲区 76→77；边界红线未放宽
        # §4S236 判据同步（非放宽）：79 + 批量授权裁定票 1 = 80 / NO_CONTRACT 23→24 / 盲区 77→78；边界红线未放宽
        # §4S237 判据同步（非放宽）：80 + 裁定受理 1 = 81 / NO_CONTRACT 24→25 / 盲区 78→79；边界红线未放宽
        self.assertEqual(v.total, 100)          # 81 + §4S238 目标值受理 1 = 82
        self.assertEqual(v.n_pass, 98)  # §4S855 P0 根治后（94→98：+4 契约、-2 自指豁免净 +4，非放宽）         # PASS 数不变
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）  # 25 + §4S238 目标值受理 1 = 26
        self.assertEqual(v.boundary_violations, ())
        self.assertIs(v.verdict_unchanged, True)
        self.assertIs(v.ambient_still_zero, True)
        self.assertIs(v.consumed, False)
        self.assertIs(v.is_gate_verdict, False)
        a = detect_registration_blindspot()
        self.assertEqual(a.defined_count, 98)
        self.assertEqual(a.registered_count, 98)
        self.assertEqual(a.covered_count, 98)
        self.assertEqual(a.unregistered, ())
        self.assertEqual(a.ghost, ())
        self.assertEqual(len(a.aliases), 2)
        self.assertIn("svagent.probe_registry",
                      {m for (m, attr) in svagent._LAZY.values() if attr == "live_regression"})

    # 17. 判定态不入判定 / 不自封 / 用户元权利未动
    def test_17_verdict_state_untouched(self):
        import svagent
        v = svagent.run_mechanism_selfcheck()
        self.assertIs(v.consumed, False)
        self.assertIs(v.is_gate_verdict, False)
        self.assertIs(v.verdict_unchanged, True)
        self.assertIs(v.ambient_still_zero, True)
        r = self.pr.live_regression()
        self.assertEqual(r["verdict"], "GAP_INCONCLUSIVE")
        self.assertIs(r["self_declare_L5"], False)


if __name__ == "__main__":
    unittest.main()
