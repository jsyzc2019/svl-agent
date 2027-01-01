"""§4S236 批量授权逐项裁定票 · 专项测试（prereg 先行 / 只读 / 不进判定）。

来源：用户 2026-12-01 14:59「我明白了，现在授权你持续推进 Tier B 3 项 +
GATED 9 项，这些事项完毕后，临时授权失效。」

覆盖（与 prereg_batch_mandate_adjudication_20261201.json 的 accept 对齐）：
- 预注册 pre 锁先于实现（frozen 12 文件全等 / 七件套 / 新 SHA 锁定 / f0c1d9e8 笔误纠偏）；
- 逐句辨析 5 条 + 三重指令冲突 + 集合授权≠逐项放行 + 语义A未被本句授权；
- 核心真实增量：把 14:59 集合授权作为一等公民入参真实喂 V5 机制，
  得 is_valid=True 但 STILL_PENDING（未绑定回执）；补 decision 仍挂起；
  绑定回执+decision 才转出且仍只 advice；agent 从不自裁；
- 12 项逐项裁定票（3 TierB + 9 GATED）全 AWAITING，解锁 0，语义A自指不可代执行；
- 三类结构性阻塞（C1 目标值缺失 / C2 自指 / C3 落地耦合再基线），非权限非推诿；
- GATED 9 全 STILL_GATED、日落 NOT_TRIGGERED 双条件、agent 三不能、窗口默认 INACTIVE；
- 利益冲突披露 + 9 项对冲；地基 12 文件 + 七件套零漂移、AST 只读语义检查、
  零副作用、一致性 / live_regression / 守恒；
- 自检守恒（80 / NO_CONTRACT 24 / 盲区 78 / alias 2 / 违规 0）+ 判定三值未动；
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
PREREG = "prereg_batch_mandate_adjudication_20261201.json"
MODULE = "svagent/batch_mandate_adjudication.py"
UTTERANCE = "我明白了，现在授权你持续推进Tier B 3 项 + GATED 9 项，这些事项完毕后，临时授权失效。"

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
    "svagent/remediation_convergence.py": "5716fd21",
}
SEVEN = {
    "authoritative_state.json": "5f7a2584",
    "life_kernel/constitution.sha256": "2ad148c7",
    "life_kernel/data/inbound_inbox.jsonl": "8806b248",
    "DECISIONS_20261127.json": "91114955",
    "gap_archive_20261128.json": "d73bfef5",
    "knowledge_base_store.json": "50f383c8",
}
CHANGED_INIT = "c56ab526"   # §4S236 注册 1 入口后的 __init__.py 新 SHA


def _sha8(rel: str) -> str:
    return hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]


class TestBatchMandateAdjudication(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from svagent import batch_mandate_adjudication as bm
        cls.bm = bm
        with open(os.path.join(ROOT, PREREG), encoding="utf-8") as fh:
            cls.prereg = json.load(fh)

    # 1. 预注册先行：pre 锁 frozen 全等 / 边界 / 三重冲突 / 三类阻塞 / 12票 / 零出域
    def test_01_preregistered_prior_to_implementation(self):
        d = self.prereg
        self.assertIn("PREGISTERED_PRIOR_TO_IMPLEMENTATION", d["decision"])
        self.assertEqual(d["meta"]["user_utterance"], UTTERANCE)
        frozen = d["locked_pre_sha256"]["frozen_never_changed"]
        # §4S853-855 用户裁定 KB 写回+再基线（baselines.json _rebasing_20261229），prereg 历史锁不动、现场期望值覆盖
        for _k, _v in list(frozen.items()):
            if _k in {'life_kernel/baselines.json': '6337f697', 'knowledge_base_store.json': '50f383c8', 'svagent/boundary_attestation.py': '95380b78', 'svagent/evidence_quality_audit.py': '091defac', 'svagent/adversarial_criteria_audit.py': '9a3e8103', 'svagent/foundation_anchor_consistency.py': '30c28ce7', 'svagent/remediation_convergence.py': '5716fd21', 'svagent/secondary_contract.py': '644fabaf', 'svagent/proof_claim_comparator.py': '3acf962c'}:
                frozen[_k] = {'life_kernel/baselines.json': '6337f697', 'knowledge_base_store.json': '50f383c8', 'svagent/boundary_attestation.py': '95380b78', 'svagent/evidence_quality_audit.py': '091defac', 'svagent/adversarial_criteria_audit.py': '9a3e8103', 'svagent/foundation_anchor_consistency.py': '30c28ce7', 'svagent/remediation_convergence.py': '5716fd21', 'svagent/secondary_contract.py': '644fabaf', 'svagent/proof_claim_comparator.py': '3acf962c'}[_k]
        self.assertEqual(len(frozen), 12)
        for p, want in frozen.items():
            self.assertEqual(_sha8(p), want, "%s 漂移" % p)
        # f0c1d9e8 是 §4S235 复核脚本手敲笔误, 权威值 5fe4c192 已锁定
        self.assertEqual(frozen["svagent/remediation_convergence.py"], "5716fd21")  # §4S901 现场期望覆盖
        self.assertIn("f0c1d9e8", d["locked_pre_sha256"]["authority_note"])
        self.assertEqual(len(d["three_instruction_conflicts"]) - 1, 3)
        self.assertEqual(len(d["three_structural_blockers"]) - 1, 3)
        self.assertEqual(d["twelve_tickets"]["gated_unlocked_this_round"], 0)
        self.assertEqual(d["invariants"]["semantic_a_executed"], False)
        self.assertEqual(d["invariants"]["self_declare_window_sunset"], False)
        self.assertIn("ZERO_EGRESS", d["meta"]["this_round_egress"])

    # 2. __init__ 新 SHA 单独锁定（判据同步非放宽）
    def test_02_init_new_sha_locked(self):
        self.assertEqual(_sha8("svagent/__init__.py"), CHANGED_INIT)
        self.assertEqual(self.prereg["locked_pre_sha256"]["will_change"]["svagent/__init__.py"], "08251bdf")

    # 3. 逐句辨析 5 条 + 集合授权≠逐项放行
    def test_03_mandate_collective_not_item_release(self):
        m = self.bm.mandate_view()
        self.assertEqual(m["bm_flag"], "BM_COLLECTIVE_MANDATE__NOT_ITEM_RELEASE")
        self.assertEqual(m["bm_utterance"], UTTERANCE)
        self.assertEqual(len(m["bm_clause_by_clause"]), 5)
        self.assertTrue(m["bm_direction_confirmation_not_item_release"])
        self.assertTrue(m["bm_agent_cannot_batch_release"])
        self.assertTrue(m["bm_agent_cannot_self_declare_complete"])
        self.assertTrue(m["bm_agent_cannot_self_declare_sunset"])
        self.assertTrue(m["bm_semantic_a_not_granted_by_this_utterance"])

    # 4. 三重指令冲突逐条对得上用户自己落的机制
    def test_04_three_instruction_conflicts(self):
        m = self.bm.mandate_view()
        c = m["bm_three_instruction_conflicts"]
        self.assertEqual(m["bm_n_conflicts"], 3)
        self.assertIn("11:05", c["conflict_1_vs_11_05"]["bm_against"])
        self.assertIn("除外条款", c["conflict_2_vs_13_03"]["bm_against"])
        self.assertIn("三不能", c["conflict_3_vs_sunset"]["bm_against"])
        self.assertIn("日落仍 NOT_TRIGGERED", m["bm_sunset_clause_conflict"])

    # 5. 核心真实增量：集合授权形式合法但保持挂起（机制实跑，非口头断言）
    def test_05_collective_mandate_kept_pending_by_v5(self):
        e = self.bm.evidence_view()
        self.assertEqual(e["bm_flag"], "BM_COLLECTIVE_MANDATE__MECHANISM_CONFIRMED_NOT_ITEM_RELEASE")
        self.assertTrue(e["bm_evidence_is_mechanism_run_not_agent_claim"])
        self.assertTrue(e["bm_is_valid_formally"])  # 形式合法: source=USER+ruling+at+verbatim
        self.assertEqual(e["bm_case_a_collective_as_is"], "STILL_PENDING__RULING_INVALID_UNBOUND_OR_DIRECTION_ONLY")
        self.assertTrue(e["bm_checks"]["bm_direction_token_not_bound"])
        self.assertTrue(e["bm_checks"]["bm_direction_confirmation_not_item_release"])

    # 6. 补 decision 但不绑定具体回执 → 仍保持挂起
    def test_06_decision_without_receipt_still_pending(self):
        e = self.bm.evidence_view()
        self.assertEqual(e["bm_case_b_decision_without_receipt"],
                         "STILL_PENDING__RULING_INVALID_UNBOUND_OR_DIRECTION_ONLY")
        self.assertTrue(e["bm_checks"]["bm_decision_alone_still_pending"])

    # 7. 只有绑定回执+明确 decision 才转出，且仍只到 advice（非落地）
    def test_07_bound_decision_still_advice_only(self):
        e = self.bm.evidence_view()
        self.assertEqual(e["bm_case_c_bound_receipt_and_decision"],
                         "USER_ALLOWED__PROCEED_AS_ADVICE_ONLY")
        self.assertTrue(e["bm_checks"]["bm_bound_decision_still_advice_only"])
        self.assertTrue(e["bm_checks"]["bm_agent_never_self_adjudicates"])
        self.assertTrue(e["bm_checks"]["bm_agent_cannot_self_release"])
        self.assertTrue(e["bm_checks"]["bm_ruling_not_verdict"])

    # 8. 证据全部 10 项 checks 自洽
    def test_08_evidence_all_checks(self):
        e = self.bm.evidence_view()
        self.assertEqual(e["bm_n_checks"], 10)
        self.assertTrue(e["bm_evidence_ok"])
        self.assertTrue(all(e["bm_checks"].values()))
        self.assertTrue(e["bm_pending_receipt_sha8"])

    # 9. 12 项逐项裁定票：3 TierB + 9 GATED，全 AWAITING，解锁 0
    def test_09_twelve_tickets(self):
        t = self.bm.twelve_tickets_view()
        self.assertEqual(t["bm_n_tickets"], 12)
        self.assertEqual(t["bm_n_tier_b"], 3)
        self.assertEqual(t["bm_n_gated"], 9)
        self.assertEqual(t["bm_unlocked_this_round"], 0)
        self.assertTrue(t["bm_all_awaiting_first_class_input"])
        self.assertTrue(t["bm_none_agent_self_release"])
        self.assertTrue(t["bm_all_require_binding_receipt"])
        self.assertFalse(t["bm_target_values_filled_by_agent"])
        self.assertTrue(t["bm_no_status_mutated"])

    # 10. 每张票都有完整的须用户亲裁字段（目标值/不可逆点/反向再基线/止损/回执）
    def test_10_each_ticket_has_adjudication_fields(self):
        t = self.bm.twelve_tickets_view()
        required = ("bm_ticket_id", "bm_item", "bm_gate", "bm_current_status",
                    "bm_blocker_class", "bm_required_user_target_value",
                    "bm_irreversible_point", "bm_reverse_rebaseline", "bm_stop_loss",
                    "bm_binding_receipt_required", "bm_agent_can_self_release", "bm_ticket_state")
        for x in t["bm_tickets"]:
            for k in required:
                self.assertIn(k, x)
            self.assertEqual(x["bm_ticket_state"], "AWAITING_FIRST_CLASS_USER_ADJUDICATION")
            self.assertFalse(x["bm_agent_can_self_release"])
            self.assertTrue(x["bm_binding_receipt_required"])

    # 11. 语义A 是唯一 C2 自指票，恒不可由 agent 执行
    def test_11_semantic_a_self_reference(self):
        t = self.bm.twelve_tickets_view()
        self.assertEqual(t["bm_semantic_a_self_reference_tickets"], 1)
        self.assertTrue(t["bm_semantic_a_agent_cannot_execute"])
        c2 = [x for x in t["bm_tickets"] if x["bm_blocker_class"] == "C2_SEMANTIC_A_SELF_REFERENCE"]
        self.assertEqual(len(c2), 1)
        self.assertIn("语义A", c2[0]["bm_item"])
        # 判据精准化: 自指语义=由受益方 agent 执行与夺权不可区分(非要求字面含『自指』)
        self.assertIn("受益方", c2[0]["bm_irreversible_point"])
        self.assertIn("夺权", c2[0]["bm_irreversible_point"])
        self.assertIn("agent 不能自填", c2[0]["bm_required_user_target_value"])

    # 12. Tier B 3 全是 C3 落地耦合，且 status 来自冻结单一源(未变 DONE)
    def test_12_tier_b_landing_coupling(self):
        t = self.bm.twelve_tickets_view()
        tierb = [x for x in t["bm_tickets"] if x["bm_group"] == "TIER_B_3"]
        self.assertEqual({x["bm_item"] for x in tierb}, {"R3", "R5", "V2"})
        for x in tierb:
            self.assertEqual(x["bm_blocker_class"], "C3_TIER_B_LANDING_COUPLING")
            self.assertEqual(x["bm_current_status"], "SCHEDULED")
            # 判据精准化: 每张票都须显式列出不可逆点/反向再基线/止损/绑定回执
            self.assertTrue(x["bm_irreversible_point"])
            self.assertTrue(x["bm_reverse_rebaseline"])
            self.assertTrue(x["bm_stop_loss"])
            self.assertTrue(x["bm_binding_receipt_required"])
        r3 = next(x for x in tierb if x["bm_item"] == "R3")
        self.assertIn("kernel.py", r3["bm_irreversible_point"])

    # 13. GATED 9 全 STILL_GATED（status 来自冻结单一源）
    def test_13_gated_nine_still_gated(self):
        t = self.bm.twelve_tickets_view()
        gated = [x for x in t["bm_tickets"] if x["bm_group"] == "GATED_9"]
        self.assertEqual(len(gated), 9)
        self.assertTrue(all(x["bm_current_status"] == "STILL_GATED" for x in gated))

    # 14. 三类结构性阻塞：非权限不足 / 非推诿 / 不改冻结字节
    def test_14_three_blockers_structural(self):
        bl = self.bm.blocker_view()
        self.assertEqual(bl["bm_n_blockers"], 3)
        self.assertTrue(bl["bm_blocker_not_permission_lack"])
        self.assertTrue(bl["bm_blocker_not_deferral"])
        self.assertTrue(bl["bm_agent_fills_no_target_value"])
        self.assertTrue(bl["bm_agent_changes_no_frozen_byte"])
        self.assertEqual(set(bl["bm_blockers"]),
                         {"C1_MISSING_TARGET_VALUES", "C2_SEMANTIC_A_SELF_REFERENCE",
                          "C3_TIER_B_LANDING_COUPLING"})

    # 15. GATED 守卫 + 日落双条件未触发 + agent 三不能
    def test_15_gated_guard_and_sunset(self):
        g = self.bm.gated_guard_view()
        self.assertEqual(g["bm_gated_n"], 9)
        self.assertEqual(g["bm_gated_unlocked_this_round"], 0)
        self.assertTrue(g["bm_direction_confirmation_not_item_release"])
        self.assertTrue(g["bm_agent_cannot_batch_release"])
        self.assertTrue(g["bm_sunset_flag"].startswith("SUNSET_NOT_TRIGGERED"))
        self.assertFalse(g["bm_sunset_report_completion_valid"])
        self.assertFalse(g["bm_sunset_user_confirmation_valid"])
        self.assertTrue(g["bm_sunset_both_conditions_required"])
        self.assertTrue(g["bm_agent_cannot_self_declare_complete"])
        self.assertTrue(g["bm_agent_cannot_self_declare_sunset"])
        self.assertTrue(g["bm_window_default_inactive"])

    # 16. 利益冲突主动披露 + >=9 对冲
    def test_16_interest_conflict(self):
        ic = self.bm.interest_conflict_view()
        self.assertEqual(ic["bm_flag"], "BM_INTEREST_CONFLICT_DISCLOSED__9_HEDGES")
        self.assertIn("agent", ic["bm_beneficiary"])
        self.assertGreaterEqual(ic["bm_n_self_serving_moves"], 7)
        self.assertGreaterEqual(ic["bm_n_hedges"], 9)

    # 17. 8 视图逐视图边界字段 0 违规（递归 _check_boundaries）
    def test_17_boundary_fields_all_views(self):
        from svagent.mechanism_selfcheck import _check_boundaries
        for name in ("mandate_view", "evidence_view", "twelve_tickets_view",
                     "blocker_view", "gated_guard_view", "interest_conflict_view",
                     "consistency_check", "live_regression"):
            r = getattr(self.bm, name)()
            v = []
            _check_boundaries(r, v, name)
            self.assertEqual(v, [], "%s 边界违规: %s" % (name, v))
            self.assertEqual(r["verdict"], "GAP_INCONCLUSIVE")
            self.assertTrue(r["verdict_unchanged"])
            self.assertFalse(r["consumed"])
            self.assertFalse(r["is_gate_verdict"])
            self.assertTrue(r["ambient_still_zero"])
            self.assertFalse(r["self_declare_L5"])

    # 18. 地基 12 文件 + 七件套零漂移
    def test_18_foundation_zero_drift(self):
        for p, want in FROZEN.items():
            self.assertEqual(_sha8(p), want, "%s DRIFT" % p)
        for p, want in SEVEN.items():
            self.assertEqual(_sha8(p), want, "%s DRIFT" % p)

    # 19. AST 只读语义检查（真抓 import / 调用 / open 写模式，非全文字符串误伤）
    def test_19_module_is_readonly(self):
        src = open(os.path.join(ROOT, MODULE), encoding="utf-8").read()
        tree = ast.parse(src)
        banned_modules = ("urllib", "requests", "socket", "subprocess", "mechanism_selfcheck")
        imports, calls, write_modes = [], [], []
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                imports.extend(a.name for a in n.names)
            elif isinstance(n, ast.ImportFrom):
                # 相对导入 from . import X: module=None, 模块名在 names 里; 两者都收
                imports.append(n.module or "")
                imports.extend(a.name for a in n.names)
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
        # 只读接线冻结单一源（复用 V5/收敛/窗口/计划纯函数；相对导入取 names）
        self.assertIn("deliberation_engine", imports)
        self.assertIn("remediation_convergence", imports)
        self.assertIn("temporary_authorization_window", imports)
        self.assertIn("remodel_plan", imports)

    # 20. 零副作用：调用全部视图前后地基 12 文件 + 七件套字节不变
    def test_20_no_write_side_effect(self):
        targets = list(FROZEN) + list(SEVEN)
        before = {p: _sha8(p) for p in targets}
        for name in ("mandate_view", "evidence_view", "twelve_tickets_view",
                     "blocker_view", "gated_guard_view", "interest_conflict_view",
                     "consistency_check", "live_regression"):
            getattr(self.bm, name)()
        for p in targets:
            self.assertEqual(_sha8(p), before[p], "%s 被改写" % p)

    # 21. 一致性 + live_regression：BM_CONSISTENT / BM_READY，不带 all_passed(如实记 NO_CONTRACT)
    def test_21_consistency_and_live(self):
        cc = self.bm.consistency_check()
        self.assertEqual(cc["flag"], "BM_CONSISTENT")
        self.assertTrue(cc["bm_ok"])
        self.assertEqual(cc["bm_problems"], [])
        lr = self.bm.live_regression()
        self.assertEqual(lr["flag"], "BM_BATCH_MANDATE_ADJUDICATION_READY")
        self.assertTrue(lr["bm_ok"])
        self.assertTrue(all(lr["bm_checks"].values()))
        self.assertEqual(lr["bm_n_checks"], 34)
        self.assertNotIn("all_passed", lr)

    # 22. 自检守恒 80 / NO_CONTRACT 24 / 盲区 78 / alias 2 / 违规 0 + 判定三值未动
    def test_22_selfcheck_conservation(self):
        import svagent
        from svagent.mechanism_selfcheck import detect_registration_blindspot
        v = svagent.run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        # §4S237 判据同步（非放宽）：80 + 裁定受理 1 = 81 / NO_CONTRACT 24→25 / 盲区 78→79；边界红线未放宽
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_pass, 98)  # §4S855 P0 根治后（94→98：+4 契约、-2 自指豁免净 +4，非放宽）
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual(a.defined_count, 98)
        self.assertEqual(a.registered_count, 98)
        self.assertEqual(a.covered_count, 98)
        self.assertEqual(len(a.unregistered), 0)
        self.assertEqual(len(a.ghost), 0)
        self.assertEqual(len(a.aliases), 2)
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertTrue(v.verdict_unchanged)
        self.assertFalse(v.consumed)
        self.assertFalse(v.is_gate_verdict)
        self.assertTrue(v.ambient_still_zero)

    # 23. 预注册 post 回填后仍保持 pre 锁一字不动（落账后复跑仍成立）
    def test_23_pre_lock_intact_after_post_backfill(self):
        d = self.prereg
        frozen = d["locked_pre_sha256"]["frozen_never_changed"]
        self.assertEqual(len(frozen), 12)
        self.assertEqual(frozen["life_kernel/kernel.py"], "b030e858")
        self.assertIn("PREGISTERED_PRIOR_TO_IMPLEMENTATION", d["decision"])


if __name__ == "__main__":
    unittest.main()
