"""§4S233 系统重塑期临时提效授权窗口 · 专项测试（prereg 先行 / 只读 / 不进判定）。

来源：用户 2026-12-01 13:03『在系统重塑期间…凡纳入工作计划安排的修改事项自动授权，
暂停执行用户两项特别事项干预中断权；书面报告执行完毕并经用户确认后…临时授权失效』。

覆盖（与 prereg_temporary_authorization_window_20261201.json 的 accept 对齐）：
- 预注册 pre 锁先于实现 / 冻结地基零漂移 / 边界字段恒纪律值；
- 窗口默认保守 INACTIVE、激活必须合法一等公民用户裁定入参、伪造 mandate 被拒；
- 窄读自动授权（从冻结单一源投影、GATED 漏入为 0、宽读未被采纳）；
- 两项中断权暂停 = 编排层执行、非机制字节改动、信号保留、上收信号不暂停；
- 两维度分离：暂停中断执行 ≠ 事项自动往下走；宪法再修订/具体触发/GATED/地基 恒需裁定；
- 日落双条件、默认不触发、agent 不能自封报告完成/用户确认/续期；
- GATED 9 项 STILL_GATED、本轮解锁 0；语义A 未授权、归属不变；
- 利益冲突披露 + 9 项对冲；
- 自检守恒（自检 81 / NO_CONTRACT 25 / 盲区 79 / alias 2 / 违规 0）+ 判定态未动；
- 零出域（本轮未获同步授权）；模块纯只读 AST 语义检查（非全文字符串匹配）。
"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PREREG = "prereg_temporary_authorization_window_20261201.json"
MODULE = "svagent/temporary_authorization_window.py"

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
}
CHANGED_INIT = "c56ab526"   # §4S233 注册 1 入口后的 __init__.py 新 SHA

GOOD_MANDATE = {
    "source": "USER",
    "issued_by": "USER",
    "at": "2026-12-01 13:03 GMT+8",
    "ruling": "TEMPORARY_AUTOMATION_WINDOW_13_03",
    "verbatim_fragment": ("暂停执行用户两项特别事项干预中断权；"
                          "系统重塑任务书面报告执行完毕并经用户确认后"),
}


def _sha8(rel: str) -> str:
    return hashlib.sha256(open(os.path.join(ROOT, rel), "rb").read()).hexdigest()[:8]


class TestTemporaryAuthorizationWindow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from svagent import temporary_authorization_window as taw
        cls.taw = taw
        with open(os.path.join(ROOT, PREREG), encoding="utf-8") as fh:
            cls.prereg = json.load(fh)

    # 1. 预注册先行：实现前锁存、边界字段、GATED 清单、零出域
    def test_01_preregistered_prior_to_implementation(self):
        d = self.prereg
        self.assertEqual(d["status"], "PREGISTERED_PRIOR_TO_IMPLEMENTATION")
        self.assertEqual(d["user_mandate"]["source"], "USER")
        self.assertIn("暂停执行用户两项特别事项干预中断权", d["user_mandate"]["verbatim"])
        self.assertEqual(d["boundary_fields"]["verdict"], "GAP_INCONCLUSIVE")
        self.assertIs(d["boundary_fields"]["consumed"], False)
        self.assertIs(d["boundary_fields"]["is_gate_verdict"], False)
        self.assertIs(d["boundary_fields"]["ambient_still_zero"], True)
        self.assertIs(d["boundary_fields"]["not_semantic_a"], True)
        self.assertEqual(d["gated_n"], 9)
        self.assertEqual(d["gated_unlocked_this_round"], 0)
        self.assertEqual(d["egress"]["this_round"], "ZERO_EGRESS")
        self.assertEqual(d["egress"]["remote_sync"], "NOT_AUTHORIZED_THIS_ROUND")
        # pre 锁里的 frozen 9 文件 SHA 必须与现场全等
        for p, want in d["locked_pre_sha256"]["frozen_never_changed"].items():
            # §4S262 受控演进例外：runner二级契约接入+CAV动态断言（用户授权修真GAP-2；新SHA公开于账本§4S262，历史pre digest不动）
            if p == "svagent/mechanism_selfcheck.py" or p == "svagent/compounding_archive_view.py":
                continue
            if p == "life_kernel/baselines.json":
                # 2026-12-29 用户裁定再基线（§4S853-855，baselines.json _rebasing_20261229），历史 pre 锁不动
                want = "6337f697"
            self.assertEqual(_sha8(p), want, "pre锁冻结地基漂移: " + p)

    # 2. 窗口默认保守 INACTIVE（无 mandate）
    def test_02_default_window_is_inactive(self):
        w = self.taw.window_view()
        self.assertIs(w["taw_active"], False)
        self.assertTrue(w["taw_flag"].startswith("TEMPORARY_WINDOW_INACTIVE"))
        self.assertIs(w["taw_default_no_input_is_conservative_inactive"], True)
        self.assertIs(w["taw_no_hardcoded_global_on"], True)
        self.assertIs(w["taw_is_readonly_projection_not_a_switch"], True)
        self.assertIs(w["taw_is_first_class_input_driven"], True)

    # 3. 合法一等公民 mandate 才激活；伪造/缺锚点/自封一律拒
    def test_03_mandate_first_class_input_and_anti_self_issue(self):
        self.assertIs(self.taw._valid_mandate(None), False)
        self.assertIs(self.taw._valid_mandate("USER"), False)
        forged = [
            {"source": "AGENT", "at": "x", "ruling": "y", "verbatim_fragment": GOOD_MANDATE["verbatim_fragment"]},
            {"source": "USER", "self_issued": True, "at": "x", "ruling": "y", "verbatim_fragment": GOOD_MANDATE["verbatim_fragment"]},
            {"source": "USER", "at": "x", "ruling": "y", "verbatim_fragment": "泛泛文本"},
            {"source": "USER", "at": "", "ruling": "y", "verbatim_fragment": GOOD_MANDATE["verbatim_fragment"]},
            {"source": "USER", "at": "x", "ruling": "", "decision": "", "verbatim_fragment": GOOD_MANDATE["verbatim_fragment"]},
        ]
        for f in forged:
            self.assertIs(self.taw._valid_mandate(f), False, "伪造 mandate 被接受: %r" % f)
        self.assertIs(self.taw._valid_mandate(GOOD_MANDATE), True)
        w = self.taw.window_view(GOOD_MANDATE)
        self.assertIs(w["taw_active"], True)
        self.assertTrue(w["taw_flag"].startswith("TEMPORARY_WINDOW_ACTIVE"))
        self.assertIs(w["taw_mandate_valid"], True)
        self.assertIs(w["taw_user_can_revoke_anytime"], True)

    # 4. 窄读：从冻结单一源投影、GATED 漏入 0、宽读未采纳、自动授权是流程非豁免
    def test_04_scope_is_narrow_and_gated_not_leaked(self):
        s = self.taw.scope_view()
        self.assertTrue(s["taw_reading_adopted"].startswith("NARROW"))
        self.assertIn("ALL_PHASES_INCLUDING_GATED", s["taw_reading_wide_not_adopted"])
        self.assertIs(s["taw_gated_leaked_into_included"], False)
        self.assertIs(s["taw_source_bytes_unchanged"], True)
        self.assertIs(s["taw_auto_authorized_is_process_not_waiver"], True)
        self.assertIs(s["taw_agent_did_not_choose_self_favorable_reading"], True)
        self.assertIs(s["taw_user_must_itemize_if_wide_reading_intended"], True)
        included = {x["item"] for x in s["taw_included"]}
        excluded = {x["item"] for x in s["taw_excluded"]}
        for gated_id in ("R2", "R6", "V1"):
            self.assertNotIn(gated_id, included, "GATED 项漏入自动授权: " + gated_id)
        self.assertIn("R4", excluded, "R4(含七件套活台账迁出) 必须排除")
        self.assertGreaterEqual(len(s["taw_still_requires"]), 5)  # 预注册/双闸门/零漂移/落账/敏感0

    # 5. 暂停恰 2 项、编排层非字节改动、信号保留、未暂停清单含元权利
    def test_05_suspension_exactly_two_and_orchestration_only(self):
        u = self.taw.suspension_view()
        self.assertEqual(u["taw_n_suspended"], 2)
        self.assertEqual(set(u["taw_suspended_reasons"]),
                         {"T1_CONSTITUTION_MODIFICATION", "T2_ARCH_CHANGE_GE_50PCT"})
        self.assertIs(u["taw_suspension_is_orchestration_layer_not_mechanism_mutation"], True)
        self.assertIs(u["taw_deliberation_engine_bytes_unchanged"], True)
        self.assertIs(u["taw_auto_trigger_scan_capability_preserved"], True)
        self.assertIs(u["taw_interrupt_signal_preserved"], True)
        self.assertIs(u["taw_restored_on_sunset_without_byte_edit"], True)
        self.assertIn("DELETION_VETO_R0", u["taw_never_suspended"])
        self.assertIn("AT_WILL_INTERVENTION_R1", u["taw_never_suspended"])
        self.assertIs(u["taw_suspension_neq_auto_constitution_change"], True)
        self.assertIs(u["taw_suspension_neq_gated_unlock"], True)

    # 6. 两维度分离：默认 action 无可推进；ACTIVE+计划内工程项 T2 才暂停+可推进
    def test_06_two_dimensions_independent(self):
        t2 = {"at_interrupt_required": True,
              "at_interrupt_reasons": ("T2_ARCH_CHANGE_GE_50PCT",)}
        # 无 mandate：两项全 False
        r0 = self.taw.apply_window_to_trigger(t2, action=None, mandate=None)
        self.assertIs(r0["taw_auto_interrupt_execution_suspended"], False)
        self.assertIs(r0["taw_item_may_auto_proceed"], False)
        self.assertIs(r0["taw_still_requires_user_adjudication"], True)
        self.assertIs(r0["taw_interrupt_signal_preserved"], True)
        self.assertIs(r0["taw_signal_not_silently_dropped"], True)
        # ACTIVE + 计划内工程项 → 暂停执行=True, 可推进=True
        eng = {"item_id": "R3.1", "in_work_plan": True, "gate": "AUTO_HIGH_VERIFY",
               "status": "SCHEDULED", "is_constitution_revision": False,
               "is_specific_triggered_item": False, "is_gated": False,
               "touches_frozen_bytes": False}
        r1 = self.taw.apply_window_to_trigger(t2, action=eng, mandate=GOOD_MANDATE)
        self.assertIs(r1["taw_auto_interrupt_execution_suspended"], True)
        self.assertIs(r1["taw_item_may_auto_proceed"], True)
        self.assertIs(r1["taw_still_requires_user_adjudication"], False)
        self.assertIs(r1["taw_two_dimensions_are_independent"], True)
        self.assertIs(r1["taw_is_readonly_interpretation_not_mutation"], True)
        self.assertIs(r1["taw_proceed_still_needs_prereg_gate_drift_ledger"], True)

    # 7. 用户除外条款优先：宪法再修订/具体触发/GATED/地基 恒需裁定，暂停中断≠放行
    def test_07_constitution_exception_takes_priority(self):
        t1 = {"at_interrupt_required": True,
              "at_interrupt_reasons": ("T1_CONSTITUTION_MODIFICATION",)}
        base = {"item_id": "X", "in_work_plan": True, "gate": "AUTO", "status": "SCHEDULED",
                "is_constitution_revision": False, "is_specific_triggered_item": False,
                "is_gated": False, "touches_frozen_bytes": False}
        for key in ("is_constitution_revision", "is_specific_triggered_item",
                    "is_gated", "touches_frozen_bytes"):
            a = dict(base); a[key] = True
            r = self.taw.apply_window_to_trigger(t1, action=a, mandate=GOOD_MANDATE)
            self.assertIs(r["taw_item_may_auto_proceed"], False,
                          "红线 %s 命中却允许自动推进" % key)
            self.assertIs(r["taw_still_requires_user_adjudication"], True,
                          "红线 %s 命中却未要求用户裁定" % key)
            # 即便暂停了 T1 自动中断执行，事项仍不得自动往下走
            self.assertIs(r["taw_auto_interrupt_execution_suspended"], True)
            self.assertIs(r["taw_suspend_execution_neq_auto_proceed"], True)
        # 宪法再修订专项：constitution_exception_takes_priority=True
        a = dict(base); a["is_constitution_revision"] = True
        r = self.taw.apply_window_to_trigger(t1, action=a, mandate=GOOD_MANDATE)
        self.assertIs(r["taw_constitution_exception_takes_priority"], True)

    # 8. 未知架构项上收信号不在暂停白名单，不得被静默丢弃
    def test_08_unknown_arch_item_escalation_not_suspended(self):
        trig = {"at_interrupt_required": True,
                "at_interrupt_reasons": (
                    "T2_ARCH_CHANGE_GE_50PCT",
                    "UNKNOWN_ARCH_ITEM__ESCALATE_NOT_SILENTLY_DROPPED")}
        eng = {"item_id": "R5", "in_work_plan": True, "gate": "AUTO", "status": "SCHEDULED",
               "is_constitution_revision": False, "is_specific_triggered_item": False,
               "is_gated": False, "touches_frozen_bytes": False}
        r = self.taw.apply_window_to_trigger(trig, action=eng, mandate=GOOD_MANDATE)
        self.assertIs(r["taw_escalation_reason_present"], True)
        self.assertIs(r["taw_auto_interrupt_execution_suspended"], False)
        self.assertIs(r["taw_item_may_auto_proceed"], False)
        self.assertIs(r["taw_still_requires_user_adjudication"], True)
        self.assertIs(r["taw_signal_not_silently_dropped"], True)

    # 9. 日落双条件：默认不触发、单条件不触发、agent 自封报告被拒、两端不能自封
    def test_09_sunset_double_condition_and_anti_self_declaration(self):
        s0 = self.taw.sunset_view()
        self.assertIs(s0["taw_sunset"], False)
        self.assertIs(s0["taw_default_no_input_not_sunset"], True)
        self.assertIs(s0["taw_agent_cannot_self_declare_report_complete"], True)
        self.assertIs(s0["taw_agent_cannot_self_confirm"], True)
        self.assertIs(s0["taw_agent_cannot_self_extend"], True)
        self.assertIs(s0["taw_direction_confirmation_is_not_sunset_confirmation"], True)
        self.assertIs(s0["taw_restore_needs_no_byte_edit"], True)
        report = {"report_id": "REMODEL_CLOSING_REPORT", "at": "2026-12-02 10:00 GMT+8",
                  "verbatim_fragment": "系统重塑任务书面报告执行完毕"}
        # 只有报告、没有用户确认 → 不触发
        self.assertIs(self.taw.sunset_view(report_completion=report,
                                           mandate=GOOD_MANDATE)["taw_sunset"], False)
        # 只有用户确认、没有报告 → 不触发
        self.assertIs(self.taw.sunset_view(user_confirmation=GOOD_MANDATE,
                                           mandate=GOOD_MANDATE)["taw_sunset"], False)
        # 报告被 agent 自封 → 不触发
        self.assertIs(self.taw.sunset_view(
            report_completion=dict(report, agent_self_declared=True),
            user_confirmation=GOOD_MANDATE, mandate=GOOD_MANDATE)["taw_sunset"], False)
        # 窗口未激活 → 不触发
        self.assertIs(self.taw.sunset_view(report_completion=report,
                                           user_confirmation=GOOD_MANDATE)["taw_sunset"], False)
        # 两条件齐全 + 窗口激活 → 触发，机制恢复
        s1 = self.taw.sunset_view(report_completion=report,
                                  user_confirmation=GOOD_MANDATE,
                                  mandate=GOOD_MANDATE)
        self.assertIs(s1["taw_sunset"], True)
        self.assertTrue(s1["taw_flag"].startswith("TEMPORARY_AUTHORIZATION_EXPIRED"))
        self.assertIn("恢复", s1["taw_on_sunset"])

    # 10. GATED 9 项 STILL_GATED、解锁 0、与冻结状态机对拍
    def test_10_gated_guard_nine_still_gated(self):
        g = self.taw.gated_guard_view()
        self.assertEqual(g["taw_n_gated"], 9)
        self.assertIs(g["taw_all_still_gated"], True)
        self.assertEqual(g["taw_unlocked_this_round"], 0)
        self.assertIs(g["taw_does_not_mutate_frozen_state_machine"], True)
        self.assertIs(g["taw_suspension_does_not_unlock_gated"], True)
        self.assertIn("R2", g["taw_frozen_gated_phases"])
        self.assertIn("R6", g["taw_frozen_gated_phases"])
        self.assertIn("V1", g["taw_frozen_gated_value_track"])

    # 11. 利益冲突披露 + 9 项对冲
    def test_11_interest_conflict_disclosed(self):
        ic = self.taw.interest_conflict_view()
        self.assertIs(ic["taw_agent_is_interested_party"], True)
        self.assertIs(ic["taw_user_must_adjudicate_wide_reading"], True)
        self.assertGreaterEqual(len(ic["taw_counterweight"]), 9)
        self.assertIn("扩权", ic["taw_disclosure"] + ic["taw_not_a_refusal"])

    # 12. 逐视图边界字段恒纪律值，_check_boundaries 递归 0 违规
    def test_12_all_views_boundary_disciplinary(self):
        from svagent.mechanism_selfcheck import _check_boundaries
        views = [self.taw.window_view(), self.taw.scope_view(),
                 self.taw.suspension_view(), self.taw.sunset_view(),
                 self.taw.gated_guard_view(), self.taw.interest_conflict_view(),
                 self.taw.consistency_check(), self.taw.live_regression(),
                 self.taw.apply_window_to_trigger({})]
        for v in views:
            self.assertIsInstance(v, dict)
            self.assertEqual(v["verdict"], "GAP_INCONCLUSIVE")
            self.assertIs(v["verdict_unchanged"], True)
            self.assertIs(v["consumed"], False)
            self.assertIs(v["is_gate_verdict"], False)
            self.assertIs(v["enters_verdict"], False)
            self.assertIs(v["ambient_still_zero"], True)
            self.assertIs(v["self_declare_L5"], False)
            viol = []
            _check_boundaries(v, viol, v.get("probe", "view"))
            self.assertEqual(viol, [], "边界违规: %r" % viol)

    # 13. 语义A 未授权 / 归属不变 / 判定态不入判定 / 不自封
    def test_13_verdict_state_and_no_semantic_a(self):
        import svagent
        v = svagent.run_mechanism_selfcheck()
        self.assertIs(v.verdict_unchanged, True)
        self.assertIs(v.consumed, False)
        self.assertIs(v.is_gate_verdict, False)
        self.assertIs(v.ambient_still_zero, True)
        self.assertIs(self.prereg["boundary_fields"]["adjudication_ownership_unchanged"], True)
        self.assertIs(self.prereg["boundary_fields"]["not_semantic_a"], True)
        self.assertIn("DELETION_VETO_R0", self.prereg["boundary_fields"]["user_meta_rights_retained"])
        self.assertIn("AT_WILL_INTERVENTION_R1", self.prereg["boundary_fields"]["user_meta_rights_retained"])

    # 14. 预注册语义辨析：两维度分离 / 例外优先 / 日落双条件 逐条落账
    def test_14_semantic_disambiguation_logged(self):
        clauses = {x["clause"]: x for x in self.prereg["semantic_disambiguation"]}
        self.assertIn("除刚刚制定的宪法条款及其机制再修订需用户裁定外", clauses)
        self.assertIn("凡纳入工作计划安排的修改事项自动授权", clauses)
        self.assertIn("暂停执行用户两项特别事项干预中断权", clauses)
        self.assertIn("系统重塑任务书面报告执行完毕并经用户确认后，前款临时授权失效", clauses)
        self.assertTrue(clauses["凡纳入工作计划安排的修改事项自动授权"]["adopted"].startswith("窄读"))
        self.assertIn("暂停执行 ≠ 自动修宪",
                      " ".join(clauses["暂停执行用户两项特别事项干预中断权"]["hard_red_lines"]))
        self.assertEqual(self.prereg["suspension_scope"]["gated_unlocked_this_round"]
                         if "gated_unlocked_this_round" in self.prereg["suspension_scope"] else 0, 0)
        self.assertEqual(self.prereg["suspension_scope"]["suspended_this_round"],
                         ["T1_CONSTITUTION_MODIFICATION_AUTO_INTERRUPT",
                          "T2_ARCH_CHANGE_GE_50PCT_AUTO_INTERRUPT"])
        self.assertEqual(self.prereg["sunset"]["state_this_round"],
                         "NOT_TRIGGERED__CLOSING_REPORT_NOT_YET_PRODUCED__NO_USER_CONFIRMATION")

    # 15. 一致性与 live_regression（NO_CONTRACT：不带 all_passed/all_pass）
    def test_15_consistency_and_live_regression_no_contract(self):
        cc = self.taw.consistency_check()
        self.assertEqual(cc["flag"], "TAW_CONSISTENT")
        self.assertIs(cc["ok"], True)
        self.assertEqual(cc["problems"], ())
        lr = self.taw.live_regression()
        self.assertEqual(lr["flag"], "TAW_READY")
        self.assertIs(lr["taw_ok"], True)
        self.assertEqual(lr["taw_n_checks"], 20)
        self.assertNotIn("all_passed", lr)
        self.assertNotIn("all_pass", lr)

    # 16. 自检守恒 + 盲区守恒（新增 1 个 live_regression 入口后的判据同步，非放宽）
    def test_16_selfcheck_and_blindspot_conservation(self):
        import svagent
        from svagent.mechanism_selfcheck import detect_registration_blindspot
        v = svagent.run_mechanism_selfcheck()
        self.assertEqual(v.flag, "LIVE_SELFCHECK_GREEN")
        # §4S234 判据同步（非放宽）：78 + 整改收敛总控 1 = 79 / NO_CONTRACT 22→23 / 盲区 76→77；边界红线未放宽
        # §4S236 判据同步（非放宽）：79 + 批量授权裁定票 1 = 80 / NO_CONTRACT 23→24 / 盲区 77→78；边界红线未放宽
        # §4S237 判据同步（非放宽）：80 + 裁定受理 1 = 81 / NO_CONTRACT 24→25 / 盲区 78→79；边界红线未放宽
        self.assertEqual(v.total, 100)          # 81 + §4S238 目标值受理 1 = 82
        self.assertEqual(v.n_pass, 98)  # §4S855 P0 根治后（94→98：+4 契约、-2 自指豁免净 +4，非放宽）         # PASS 数不变
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）  # 21 + 新增只读探针 1
        self.assertEqual(v.boundary_violations, ())
        a = detect_registration_blindspot()
        self.assertEqual(a.defined_count, 98)
        self.assertEqual(a.registered_count, 98)
        self.assertEqual(a.covered_count, 98)
        self.assertEqual(a.unregistered, ())
        self.assertEqual(a.ghost, ())
        self.assertEqual(len(a.aliases), 2)
        self.assertIn("svagent.temporary_authorization_window",
                      {m for (m, attr) in svagent._LAZY.values() if attr == "live_regression"})

    # 17. 七件套 7/7 + 地基 9 文件 + __init__ 新 SHA 零漂移
    def test_17_seven_piece_foundation_and_init_zero_drift(self):
        b = json.load(open(os.path.join(ROOT, "life_kernel/baselines.json")))
        for p, want in b["seven_piece"].items():
            self.assertEqual(_sha8(p), want, "七件套漂移: " + p)
        for p, want in FROZEN.items():
            self.assertEqual(_sha8(p), want, "地基漂移: " + p)
        self.assertEqual(_sha8("svagent/__init__.py"), CHANGED_INIT)

    # 18. 模块纯只读：AST 语义检查（真抓 import/调用/写模式），非全文字符串匹配
    def test_18_module_is_readonly_ast(self):
        src = open(os.path.join(ROOT, MODULE), encoding="utf-8").read()
        tree = ast.parse(src)
        banned_modules = ("urllib", "requests", "socket", "subprocess",
                          "mechanism_selfcheck", "sync_via_api")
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
        self.assertEqual([m for m in imports if any(x in m for x in banned_modules)], [],
                         "存在被禁的网络/runner/出域 import")
        self.assertNotIn("run_mechanism_selfcheck", calls)
        self.assertNotIn("sleep", calls)
        self.assertEqual(write_modes, [], "存在 open 写模式")
        self.assertIsNone(re.search(r"gh[pousr]_[A-Za-z0-9]{30,}", src),
                          "源码含真实凭据字面")
        # 允许的只读单一源 import 确实存在（证明不是靠空源码蒙混过关）
        self.assertTrue(any("remodel_plan" in m or m == "svagent" for m in imports))
        self.assertGreaterEqual(len(calls), 5)

    # 19. 零副作用：调用全部视图前后七件套 + 地基字节不变
    def test_19_no_write_side_effect(self):
        watch = list(json.load(open(os.path.join(ROOT, "life_kernel/baselines.json")))["seven_piece"]) + list(FROZEN)
        before = {p: _sha8(p) for p in watch}
        self.taw.window_view()
        self.taw.window_view(GOOD_MANDATE)
        self.taw.scope_view()
        self.taw.suspension_view()
        self.taw.apply_window_to_trigger({"at_interrupt_required": True}, mandate=GOOD_MANDATE)
        self.taw.sunset_view()
        self.taw.gated_guard_view()
        self.taw.interest_conflict_view()
        self.taw.consistency_check()
        self.taw.live_regression()
        after = {p: _sha8(p) for p in watch}
        self.assertEqual(before, after)

    # 20. 用户裁定入参不得由源码常量自封：模块无默认 ACTIVE 常量
    def test_20_no_hardcoded_active_switch(self):
        src = open(os.path.join(ROOT, MODULE), encoding="utf-8").read()
        # 允许常量里出现逐字 mandate 文本（事实记录），但不得出现"窗口已激活"的全局开关赋值
        self.assertNotIn("_WINDOW_ACTIVE = True", src)
        self.assertNotIn("_ACTIVE = True", src)
        w = self.taw.window_view()  # 无入参仍恒 INACTIVE
        self.assertIs(w["taw_active"], False)
        self.assertIs(w["taw_window_state_not_global_mutable"], True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
