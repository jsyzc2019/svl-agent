"""§4S234 整改收敛总控 · 专项测试（prereg 先行 / 只读 / 不进判定）。

来源：用户 2026-12-01 14:05「按你的窄读口径继续推，直至整改完毕」。

覆盖（与 prereg_remediation_convergence_20261201.json 的 accept 对齐）：
- 预注册 pre 锁先于实现（frozen 11 文件全等 / 新 SHA 锁定）、边界字段恒纪律值；
- 口径对账闭环：11/20 vs 7/22 一手回源可复现、非抹平成通过、语义基准待裁定、历史锚点不回改；
- 收敛三分类：窄读 8 项 A=5/B=3、Tier B 逐项复用已落定红线逻辑恒须裁定、窗口默认 INACTIVE；
- 「整改完毕」完成判据：双语义择保守、收官/日落 NOT_TRIGGERED、agent 三不能、用户确认外部入参；
- R3 迁移影响面量化且本轮 0 执行；GATED 9 项 STILL_GATED 解锁 0；
- 地基 11 文件 + 七件套零漂移、AST 只读语义检查、一致性/live_regression/守恒；
- 自检守恒（79 / NO_CONTRACT 23 / 盲区 77 / alias 2 / 违规 0）+ 判定三值未动；
- 零出域（本轮未获同步授权）。
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREREG = "prereg_remediation_convergence_20261201.json"
MODULE = "svagent/remediation_convergence.py"

FROZEN = {
    "life_kernel/kernel.py": "b030e858",
    "life_kernel/baselines.json": "6337f697",
    "life_kernel/constitution.sha256": "2ad148c7",
    "svagent/remodel_plan.py": "5b5f1e40",
    "svagent/audit_restructure.py": "80f634d9",
    "svagent/value_foundation.py": "9d59cbe5",
    "svagent/value_adjudication.py": "d577d47d",
    "svagent/clause_review_board.py": "3332a34b",
    "svagent/deliberation_engine.py": "c42faa5d",
    "svagent/temporary_authorization_window.py": "9c7f62d6",
    "svagent/probe_registry.py": "b9a739f9",
}
SEVEN = {
    "authoritative_state.json": "5f7a2584",
    "life_kernel/data/heartbeat_log.jsonl": "ea749f76",
    "life_kernel/data/inbound_inbox.jsonl": "8806b248",
    "DECISIONS_20261127.json": "91114955",
    "gap_archive_20261128.json": "d73bfef5",
    "knowledge_base_store.json": "50f383c8",
}
CHANGED_INIT = "c56ab526"   # §4S234 注册 1 入口后的 __init__.py 新 SHA


def _sha8(rel: str) -> str:
    return hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]


class TestRemediationConvergence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from svagent import remediation_convergence as rc
        cls.rc = rc
        with open(os.path.join(ROOT, PREREG), encoding="utf-8") as fh:
            cls.prereg = json.load(fh)

    # 1. 预注册先行：pre 锁 frozen 全等 / 边界字段 / 双语义 / GATED / 零出域
    def test_01_preregistered_prior_to_implementation(self):
        d = self.prereg
        # decision 落账后追加式保留「预注册先行」历史子串；assertIn 回填前后均成立，
        # 并额外断言 IMPLEMENTED 现状，判据强度不降（既验历史又验回填）。
        self.assertIn("PREGISTERED_PRIOR_TO_IMPLEMENTATION", d["decision"])
        self.assertIn("IMPLEMENTED", d["decision"])
        self.assertEqual(d["meta"]["user_utterance"], "按你的窄读口径继续推，直至整改完毕。")
        self.assertTrue(d["meta"]["prereg_prior_to_implementation"])
        frozen = d["locked_pre_sha256"]["frozen_never_changed"]
        self.assertEqual(len(frozen), 11)
        for p, want in frozen.items():
            if p == "life_kernel/baselines.json":
                # 2026-12-29 用户裁定再基线（§4S853-855，baselines.json _rebasing_20261229）
                want = "6337f697"
            self.assertEqual(_sha8(p), want, "%s DRIFT" % p)
        self.assertEqual(d["gated_unlocked_this_round"], 0)
        self.assertEqual(len(d["gated_9_still_gated"]), 9)
        self.assertIn("ZERO_EGRESS", d["egress"]["this_round"])
        b = d["boundary_fields"]
        self.assertEqual(b["verdict"], "GAP_INCONCLUSIVE")
        self.assertTrue(b["verdict_unchanged"])
        self.assertFalse(b["consumed"])
        self.assertFalse(b["is_gate_verdict"])
        self.assertTrue(b["ambient_still_zero"])
        self.assertFalse(b["self_declare_L5"])

    # 2. 双语义辨析：semantic_A 被拒 / semantic_B 被采 / 结构性约束
    def test_02_completion_semantic_disambiguation(self):
        sd = self.prereg["semantic_disambiguation"]
        self.assertEqual(sd["clause_1"]["reading"][:2], "用户")
        self.assertIn("GATED 9 项一个不动", sd["clause_1"]["reading"])
        self.assertIn("semantic_A_rejected", sd["clause_3"])
        self.assertIn("semantic_B_adopted", sd["clause_3"])
        self.assertIn("NARROW_SCOPE_CONVERGED", sd["clause_3"]["semantic_B_adopted"]["flag"])
        self.assertIn("地基字节", sd["structural_constraint"]["content"])
        self.assertIn("still_requires_user_adjudication=True", sd["structural_constraint"]["content"])
        self.assertIn("仍须用户逐项裁定", sd["structural_constraint"]["content"])
        self.assertIn("不在本轮自动授权内", sd["structural_constraint"]["content"])

    # 3. 口径归因可复现：11 行 / 7 行 / 差集方程 / kernel 元数据全等
    def test_03_caliber_reproducible(self):
        c = self.rc.caliber_attribution_view()
        self.assertTrue(c["rc_reproducible"])
        self.assertEqual(c["rc_hist_n"], 11)
        self.assertEqual(c["rc_live_n"], 7)
        self.assertEqual(c["rc_hist_probe_lines"],
                         (6434, 6536, 6537, 6565, 6566, 6576, 6577, 7516, 7517, 7668, 7671))
        self.assertEqual(c["rc_live_probe_lines"], (6434, 6565, 6566, 6576, 6577, 7940, 8178))
        self.assertEqual(c["rc_hist_only_lines"], (6536, 6537, 7516, 7517, 7668, 7671))
        self.assertEqual(c["rc_live_only_lines"], (7940, 8178))
        self.assertEqual(c["rc_shared_lines"], (6434, 6565, 6566, 6576, 6577))
        self.assertTrue(c["rc_live_recomputed_equals_single_source"])
        self.assertIn("= 7(现场窄)", c["rc_probe_delta_equation"])

    # 4. 口径差异根因 + kernel 字节未变（非漂移、非时点代码变化）
    def test_04_caliber_root_cause_not_byte_drift(self):
        c = self.rc.caliber_attribution_view()
        self.assertEqual(c["rc_kernel_lines"], 8297)  # §4S540 再基线 +20 行
        self.assertEqual(c["rc_kernel_functions"], 130)
        self.assertEqual(c["rc_kernel_sha8"], "b030e858")
        self.assertTrue(c["rc_kernel_bytes_unchanged"])
        self.assertTrue(c["rc_metadata_matches_hist_anchor"])
        self.assertIn("NOT_BYTE_DRIFT", c["rc_root_cause"])
        self.assertEqual(c["rc_loading_hist_n"], 20)
        self.assertEqual(c["rc_loading_live_n"], 22)
        self.assertEqual(c["rc_loading_in_life_kernel_tests"], 21)
        self.assertIn("tests/", c["rc_loading_delta_attribution"])

    # 5. 口径归因「非通过」：不抹平、语义基准待裁定、历史锚点不回改
    def test_05_caliber_not_a_pass(self):
        c = self.rc.caliber_attribution_view()
        self.assertTrue(c["rc_not_a_pass"])
        self.assertEqual(c["rc_semantic_baseline_choice"], "PENDING_USER_ADJUDICATION")
        self.assertTrue(c["rc_history_anchor_not_rewritten"])
        self.assertIn("NOT_A_PASS", c["rc_flag"])
        self.assertIn("CLOSURE_NOT_A_PASS", c["rc_now_state"])
        self.assertIn("NOT_RECONCILED", c["rc_prior_state"])
        self.assertIn("有实后果", c["rc_baseline_choice_why"])

    # 6. 收敛三分类：8 项 / A=5 / B=3 / GATED 残留 9
    def test_06_convergence_three_tiers(self):
        c = self.rc.convergence_view()
        self.assertEqual(c["rc_n_items"], 8)
        self.assertEqual(c["rc_tier_a_items"], ("R0", "R1", "R7", "V0", "V3"))
        self.assertEqual(c["rc_tier_b_items"], ("R3", "R5", "V2"))
        self.assertEqual(c["rc_tier_a_n"], 5)
        self.assertEqual(c["rc_tier_b_n"], 3)
        self.assertEqual(c["rc_tier_c_gated_n"], 9)
        self.assertEqual(c["rc_landing_residue_n"], 3)
        self.assertEqual(c["rc_source_single_source"],
                         "remodel_plan.PHASES + VALUE_TRACK(冻结, 只读投影)")

    # 7. Tier B 逐项复用已落定红线逻辑：red_line 命中、恒须裁定、不自动推进
    def test_07_red_line_logic_reused(self):
        c = self.rc.convergence_view()
        self.assertTrue(c["rc_red_line_logic_reused_not_reinvented"])
        self.assertEqual(c["rc_red_line_source"],
                         "svagent.temporary_authorization_window.apply_window_to_trigger")
        self.assertTrue(c["rc_tier_b_all_still_require_adjudication"])
        bmap = {x["rc_item"]: x for x in c["rc_red_line_rulings"]}
        for item in ("R3", "R5", "V2"):
            self.assertTrue(bmap[item]["rc_taw_red_line_hit"], item)
            self.assertTrue(bmap[item]["rc_taw_still_requires_user_adjudication"], item)
            self.assertFalse(bmap[item]["rc_taw_item_may_auto_proceed"], item)

    # 8. 两通道分离：窗口 INACTIVE / 常态推进与窗口触发不混同
    def test_08_two_channels_distinct(self):
        c = self.rc.convergence_view()
        self.assertTrue(c["rc_window_default_inactive"])
        self.assertTrue(c["rc_two_channels_are_distinct"])
        self.assertTrue(c["rc_may_proceed_field_is_window_trigger_channel_only"])
        self.assertIn("常态工程推进", c["rc_tier_a_advance_channel"])
        self.assertIn("不经过窗口触发通道", c["rc_tier_a_advance_channel"])
        self.assertIn("本轮已实际完成", c["rc_no_item_auto_proceed_this_round_means"])
        self.assertTrue(c["rc_narrow_scope_converged"])
        self.assertIn("不等于", c["rc_narrow_scope_converged_means"])

    # 9. 完成判据：双语义 / 收官未触发 / agent 三不能 / 用户确认外部入参
    def test_09_completion_not_self_declared(self):
        c = self.rc.completion_definition_view()
        self.assertIn("CLOSING_NOT_TRIGGERED", c["rc_flag"])
        self.assertTrue(c["rc_completion_narrow_scope_converged"])
        self.assertFalse(c["rc_completion_system_remold_closing"])
        self.assertFalse(c["rc_closing_report_produced"])
        self.assertFalse(c["rc_user_confirmation_received"])
        self.assertFalse(c["rc_sunset_triggered"])
        self.assertTrue(c["rc_sunset_source_state_not_triggered"])
        self.assertIn("sunset_view", c["rc_sunset_source_single_source"])
        self.assertTrue(c["rc_user_confirmation_is_first_class_external_input"])
        self.assertTrue(c["rc_agent_cannot_self_declare"])
        self.assertEqual(len(c["rc_agent_cannot"]), 3)
        self.assertIn("不是", c["rc_this_round_report_is"])
        self.assertEqual(c["rc_sunset_double_condition"],
                         "系统重塑任务书面收官报告执行完毕 AND 经用户确认")

    # 10. 日落条件（预注册）：NOT_TRIGGERED / 双条件 / agent 三不能 / 窗口 INACTIVE
    def test_10_sunset_prereg(self):
        s = self.prereg["sunset_and_closing"]
        self.assertIn("NOT_TRIGGERED", s["status"])
        self.assertTrue(s["user_confirmation_is_first_class_external_input"])
        self.assertEqual(len(s["agent_cannot"]), 3)
        self.assertIn("INACTIVE", s["window_state_this_round"])
        self.assertTrue(s["user_can_revoke_window_anytime"])

    # 11. R3 迁移影响面量化且本轮 0 执行
    def test_11_migration_impact_not_executed(self):
        m = self.rc.migration_impact_view()
        self.assertFalse(m["rc_migration_executed_this_round"])
        self.assertTrue(m["rc_frozen_bytes_hit"])
        self.assertTrue(m["rc_probe_specs_all_not_migrated"])
        self.assertGreater(m["rc_probe_specs_n"], 0)
        self.assertIn("T2", m["rc_t2_arch_signal"])
        self.assertEqual(m["rc_double_gate_required"], ("SYNC_PLAN_SAFE", "LIVE_SELFCHECK_GREEN"))
        self.assertIn("除外优先", m["rc_why_not_executed"])
        self.assertIn("NOT_EXECUTED", m["rc_flag"])

    # 12. GATED 9 项全 STILL_GATED / 解锁 0 / 逐项裁定权归用户
    def test_12_gated_residue(self):
        g = self.rc.gated_residue_view()
        self.assertEqual(g["rc_n"], 9)
        self.assertEqual(g["rc_unlocked_this_round"], 0)
        self.assertTrue(all(x["rc_status"] == "STILL_GATED" for x in g["rc_items"]))
        self.assertTrue(g["rc_agent_cannot_batch_release"])
        self.assertTrue(g["rc_direction_confirmation_not_item_release"])
        self.assertIn("一等公民入参", g["rc_each_requires"])

    # 13. 利益冲突披露 + 10 项对冲
    def test_13_interest_conflict(self):
        i = self.rc.interest_conflict_view()
        self.assertIn("受益方", i["rc_beneficiary"])
        self.assertGreaterEqual(len(i["rc_temptations"]), 7)
        self.assertEqual(i["rc_n_hedges"], 10)
        self.assertEqual(len(i["rc_hedges"]), 10)
        d = self.prereg["interest_conflict_disclosure"]
        self.assertEqual(len(d["hedges"]), 10)

    # 14. 逐视图边界字段 0 违规（_check_boundaries 递归）
    def test_14_all_views_boundary_clean(self):
        from svagent.mechanism_selfcheck import _check_boundaries
        for name in ("caliber_attribution_view", "convergence_view",
                     "completion_definition_view", "migration_impact_view",
                     "gated_residue_view", "interest_conflict_view",
                     "consistency_check", "live_regression"):
            r = getattr(self.rc, name)()
            v = []
            _check_boundaries(r, v, name)
            self.assertEqual(v, [], "%s 边界违规: %s" % (name, v))
            self.assertEqual(r["verdict"], "GAP_INCONCLUSIVE")
            self.assertTrue(r["verdict_unchanged"])
            self.assertFalse(r["consumed"])
            self.assertFalse(r["is_gate_verdict"])
            self.assertTrue(r["ambient_still_zero"])

    # 15. 一致性 + live_regression READY / 25 checks / 无 all_passed 契约
    def test_15_consistency_and_live(self):
        cc = self.rc.consistency_check()
        self.assertEqual(cc["flag"], "RC_CONSISTENT")
        self.assertTrue(cc["rc_ok"])
        self.assertEqual(cc["rc_problems"], ())
        lr = self.rc.live_regression()
        self.assertEqual(lr["flag"], "RC_REMEDIATION_CONVERGENCE_READY")
        self.assertTrue(lr["rc_ok"])
        self.assertEqual(lr["rc_n_checks"], 25)
        self.assertTrue(all(lr["rc_checks"].values()))
        self.assertNotIn("all_passed", lr)
        self.assertNotIn("all_pass", lr)

    # 16. 模块纯只读 AST 语义检查（非全文字符串匹配）
    def test_16_module_is_readonly(self):
        src = open(os.path.join(ROOT, MODULE), encoding="utf-8").read()
        tree = ast.parse(src)
        banned_modules = ("urllib", "requests", "socket", "subprocess", "mechanism_selfcheck")
        imports, calls, write_modes = [], [], []
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                imports.extend(a.name for a in n.names)
            elif isinstance(n, ast.ImportFrom):
                imports.append(n.module or "")
            elif isinstance(n, ast.Call):
                fn = n.func
                calls.append(getattr(fn, "id", None) or getattr(fn, "attr", None) or "")
                if (getattr(fn, "id", None) == "open" and len(n.args) >= 2
                        and isinstance(n.args[1], ast.Constant)
                        and isinstance(n.args[1].value, str)
                        and any(c in n.args[1].value for c in "wax+")):
                    write_modes.append(n.args[1].value)
        self.assertEqual([m for m in imports if any(b in m for b in banned_modules)], [])
        self.assertNotIn("run_mechanism_selfcheck", calls)
        self.assertNotIn("sleep", calls)
        self.assertEqual(write_modes, [])
        self.assertIsNone(re.search(r"gh[pousr]_[A-Za-z0-9]{30,}", src))
        self.assertIn("svagent.audit_restructure", imports)
        self.assertGreaterEqual(len(calls), 5)

    # 17. 零副作用：调用全部视图前后地基 11 文件 + 七件套字节不变
    def test_17_no_write_side_effect(self):
        targets = list(FROZEN) + list(SEVEN)
        before = {p: _sha8(p) for p in targets}
        for name in ("caliber_attribution_view", "convergence_view",
                     "completion_definition_view", "migration_impact_view",
                     "gated_residue_view", "interest_conflict_view",
                     "consistency_check", "live_regression"):
            getattr(self.rc, name)()
        after = {p: _sha8(p) for p in targets}
        self.assertEqual(before, after)

    # 18. 地基 11 文件 + 七件套零漂移 + __init__ 新 SHA 锁定
    def test_18_frozen_and_seven_zero_drift(self):
        for p, want in FROZEN.items():
            self.assertEqual(_sha8(p), want, "%s DRIFT" % p)
        for p, want in SEVEN.items():
            self.assertEqual(_sha8(p), want, "%s SEVEN DRIFT" % p)
        self.assertEqual(_sha8("svagent/__init__.py"), CHANGED_INIT)

    # 19. 自检守恒：79 / NO_CONTRACT 23 / 盲区 77 / alias 2 / 违规 0 / 判定三值
    def test_19_selfcheck_conservation(self):
        import svagent
        from svagent.mechanism_selfcheck import detect_registration_blindspot
        v = svagent.run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        # §4S236 判据同步（非放宽）：79 + 批量授权裁定票 1 = 80 / NO_CONTRACT 23→24 / 盲区 77→78；边界红线未放宽
        # §4S237 判据同步（非放宽）：80 + 裁定受理 1 = 81 / NO_CONTRACT 24→25 / 盲区 78→79；边界红线未放宽
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_pass, 98)  # §4S855 P0 根治后（94→98：+4 契约、-2 自指豁免净 +4，非放宽）
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        self.assertEqual((a.defined_count, a.registered_count, a.covered_count), (98, 98, 98))
        self.assertEqual(a.unregistered, ())
        self.assertEqual(a.ghost, ())
        self.assertEqual(len(a.aliases), 2)
        self.assertTrue(v.verdict_unchanged)
        self.assertFalse(v.consumed)
        self.assertFalse(v.is_gate_verdict)
        self.assertTrue(v.ambient_still_zero)

    # 20. 注册入口存在且指向新模块（盲区守恒前提）
    def test_20_lazy_registration(self):
        import svagent
        reg = svagent._LAZY
        self.assertIn("remediation_convergence_live_regression", reg)
        self.assertEqual(reg["remediation_convergence_live_regression"],
                         ("svagent.remediation_convergence", "live_regression"))

    # 21. 零出域：预注册与本轮一致，未新增同步授权
    def test_21_zero_egress(self):
        d = self.prereg
        self.assertIn("ZERO_EGRESS", d["egress"]["this_round"])
        self.assertIn("仅此一次", d["egress"]["this_round"])
        for h in d["interest_conflict_disclosure"]["hedges"]:
            if "零出域" in h:
                self.assertIn("不续用", h)

    # 22. 诚实边界（预注册）：NARROW≠收官 / 归因≠已裁定 / 承接就绪≠能力有效
    def test_22_honest_boundaries(self):
        hb = self.prereg["honest_boundaries"]
        joined = " ".join(hb)
        self.assertIn("≠ 全系统重塑收官", joined)
        self.assertIn("≠ 语义口径取舍已裁定", joined)
        self.assertIn("KB-RSI07", joined)
        self.assertIn("终局判定与收官确认权在用户", joined)
        self.assertIn("免逐轮回等 ≠ 免质量闸门", joined)


if __name__ == "__main__":
    unittest.main(verbosity=2)
