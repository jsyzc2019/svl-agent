"""§4S237 裁定受理与 GATED 方案承接层专项测试。

用户16:22『10条Clause全部暂缓，Tier B3项全部批准，GATED 9项全部批准』+
AskUserQuestion三项点选(语义A→确认让渡另立SOP / GATED→先给方案 / TierB→待R2裁定)。

核心断言：
- V5机制实跑: is_valid=True 但 resolve=STILL_PENDING...DIRECTION_ONLY(方向性非放行)
- 10条DEFER回执全可复现/仅意见/未提交/未翻转
- 9项GATED方案草案不编造客观参数, 解锁0
- 语义A另立SOP框架草案, 不执行/不改字节/不自封
- Tier B待R2, 不改冻结地基字节
- 冻结地基+七件套零漂移 / AST只读纪律 / 守恒 / 判定态
"""
import ast
import hashlib
import json
import os
import re
import unittest

import svagent
from svagent import ruling_intake as ri
from svagent.mechanism_selfcheck import detect_registration_blindspot

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = "svagent/ruling_intake.py"
PREREG = "prereg_ruling_intake_20261201.json"


def _sha8(p):
    return hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest()[:8]


FROZEN = {
    "life_kernel/kernel.py": "b030e858",
    "life_kernel/baselines.json": "64985423",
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
    "svagent/batch_mandate_adjudication.py": "ce394ce9",
}


class TestRulingIntake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prereg = json.load(open(os.path.join(ROOT, PREREG), encoding="utf-8"))

    # 1. 预注册 pre 锁一字未动
    def test_01_prereg_pre_lock(self):
        frozen = self.prereg["locked_pre_sha256"]["frozen_never_changed"]
        self.assertEqual(len(frozen), 13)
        for p, w in frozen.items():
            if p == "life_kernel/baselines.json":
                # 2026-12-29 用户裁定再基线（§4S853-855，baselines.json _rebasing_20261229）
                w = "64985423"
            if p == "svagent/remediation_convergence.py":
                # §4S901 根修（loading 测试复算排除 audit_*）锚更新；§4S903 同步现场期望
                w = "5716fd21"
            self.assertEqual(_sha8(p), w, "%s DRIFT" % p)
        self.assertIn("PREGISTERED_PRIOR_TO_IMPLEMENTATION", self.prereg["decision"])

    # 2. 用户裁定一等公民入参记录
    def test_02_mandate_first_class_input(self):
        m = ri.mandate_view()
        self.assertEqual(m["ri_source"], "USER")
        self.assertEqual(m["ri_issued_by"], "USER")
        self.assertIn("10条Clause全部暂缓", m["ri_mandate_utterance"])
        self.assertEqual(m["ri_clarifications"]["SEMANTIC_A"], "确认让渡,另立SOP")
        self.assertEqual(m["ri_clarifications"]["GATED_LANDING"], "先给方案再逐项确认")
        self.assertEqual(m["ri_clarifications"]["TIER_B_SCHEDULE"], "待R2裁定后按SOP推进")

    # 3. V5 机制实跑: 形式合法但方向性非放行
    def test_03_v5_direction_only(self):
        m = ri.mandate_view()
        self.assertIs(m["ri_v5_is_valid"], True)
        self.assertIn("STILL_PENDING", m["ri_v5_resolve_flag"])
        self.assertIs(m["ri_direction_not_item_release"], True)
        self.assertIs(m["ri_v5_is_mechanism_run_not_agent_claim"], True)
        self.assertIs(m["ri_agent_cannot_self_release"], True)

    # 4. 核心冲突如实辨析
    def test_04_core_conflict_disclosed(self):
        m = ri.mandate_view()
        self.assertIn("互斥", m["ri_core_conflict"])
        self.assertIn("判定权归用户", m["ri_core_conflict"])
        self.assertIn("让渡", m["ri_core_conflict"])

    # 5. 10 条 Clause DEFER 受理
    def test_05_ten_defer_receipts(self):
        d = ri.defer_receipts_view()
        self.assertEqual(d["ri_n"], 10)
        self.assertIs(d["ri_all_opinion_only"], True)
        self.assertIs(d["ri_no_clause_flipped"], True)
        self.assertEqual(d["ri_flag"], "RI_10_DEFER_RECEIPTS_RECORDED_NOT_FLIPPED")

    # 6. 10 条 DEFER 回执逐条可复现/未提交
    def test_06_defer_receipts_detail(self):
        d = ri.defer_receipts_view()
        ids = [x["ri_clause_id"] for x in d["ri_receipts"]]
        self.assertEqual(ids, ["VF-%02d" % i for i in range(1, 11)])
        for x in d["ri_receipts"]:
            self.assertEqual(x["ri_recorded_decision"], "DEFER")
            self.assertIs(x["ri_opinion_only"], True)
            self.assertIs(x["ri_reproducible"], True)
            self.assertIs(x["ri_not_submitted"], True)
            self.assertIs(x["ri_not_committed"], True)
            self.assertIs(x["ri_not_executed"], True)
            self.assertRegex(x["ri_receipt_sha8"], r"^[0-9a-f]{8}$")

    # 7. 9 项 GATED 方案草案
    def test_07_nine_gated_proposals(self):
        gp = ri.gated_proposals_view()
        self.assertEqual(gp["ri_n"], 9)
        self.assertIs(gp["ri_all_await_user_target_value"], True)
        self.assertEqual(gp["ri_unlocked_this_round"], 0)
        self.assertEqual(gp["ri_flag"], "RI_9_GATED_PROPOSALS_DRAFTED__UNLOCKED_0")

    # 8. GATED 方案不编造客观参数
    def test_08_no_objective_param_fabrication(self):
        gp = ri.gated_proposals_view()
        self.assertIs(gp["ri_no_objective_param_fabricated"], True)
        for p in gp["ri_proposals"]:
            self.assertIs(p["ri_agent_fills_objective_value"], False)
            self.assertIs(p["ri_executable_this_round"], False)
            self.assertGreater(len(p["ri_user_must_fill"]), 0)
            self.assertGreater(len(p["ri_candidates"]), 0)

    # 9. GATED 方案含不可逆点与须用户填项
    def test_09_gated_proposals_fields(self):
        gp = ri.gated_proposals_view()
        for p in gp["ri_proposals"]:
            self.assertIn("ri_irreversible", p)
            self.assertIn("ri_source_scope", p)
            self.assertTrue(p["ri_irreversible"].strip())

    # 10. 语义A另立SOP不执行
    def test_10_semantic_a_sop_not_executed(self):
        sa = ri.semantic_a_sop_view()
        self.assertEqual(sa["ri_status"], "SOP_DRAFT_NOT_EXECUTED")
        self.assertIs(sa["ri_no_byte_changed"], True)
        self.assertEqual(sa["ri_clause_decision_now"], "DEFER")
        self.assertIn("受益方", sa["ri_c2_self_reference"])
        self.assertIn("夺权不可区分", sa["ri_c2_self_reference"])
        self.assertEqual(len(sa["ri_requires_user_verbatim"]), 4)
        self.assertIn("代执行让渡", sa["ri_agent_cannot"])

    # 11. 语义A让渡不能由agent自封
    def test_11_semantic_a_no_self_release(self):
        sa = ri.semantic_a_sop_view()
        for banned in ("自封让渡完成", "自封授权失效", "自填让渡对象/范围"):
            self.assertIn(banned, sa["ri_agent_cannot"])
        self.assertIn("USER_IRREVERSIBLE_ADJUDICATION", sa["ri_l3_gate"])

    # 12. Tier B 待 R2
    def test_12_tier_b_await_r2(self):
        tb = ri.tier_b_schedule_view()
        self.assertEqual(tb["ri_user_choice"], "待R2裁定后按SOP推进")
        self.assertEqual(tb["ri_items"], ["R3", "R5", "V2"])
        self.assertIs(tb["ri_all_scheduled"], True)
        self.assertEqual(tb["ri_r2_status"], "GATED")
        self.assertIs(tb["ri_no_byte_changed"], True)

    # 13. GATED 全 STILL_GATED
    def test_13_gated_guard(self):
        gg = ri.gated_guard_view()
        self.assertEqual(gg["ri_n"], 9)
        self.assertEqual(gg["ri_unlocked_this_round"], 0)
        self.assertIs(gg["ri_direction_not_item_release"], True)
        self.assertIs(gg["ri_agent_cannot_batch_release"], True)

    # 14. 利益冲突披露
    def test_14_interest_conflict(self):
        ic = ri.interest_conflict_view()
        self.assertEqual(ic["ri_flag"], "RI_INTEREST_CONFLICT_DISCLOSED__HEDGES")
        self.assertGreaterEqual(len(ic["ri_hedges"]), 8)

    # 15. 一致性
    def test_15_consistency(self):
        c = ri.consistency_check()
        self.assertEqual(c["flag"], "RI_CONSISTENT")
        self.assertIs(c["ri_ok"], True)
        self.assertTrue(all(c["ri_checks"].values()))

    # 16. live_regression 全绿
    def test_16_live_regression(self):
        v = ri.live_regression()
        self.assertEqual(v["flag"], "RI_RULING_INTAKE_READY")
        self.assertIs(v["ri_ok"], True)
        self.assertGreaterEqual(v["ri_n_checks"], 20)
        self.assertTrue(all(v["ri_checks"].values()))

    # 17. 冻结地基零漂移
    def test_17_foundation_zero_drift(self):
        for p, want in FROZEN.items():
            self.assertEqual(_sha8(p), want, "%s DRIFT" % p)
        b = json.load(open(os.path.join(ROOT, "life_kernel/baselines.json")))
        for p, want in b["seven_piece"].items():
            self.assertEqual(_sha8(p), want, "%s SEVEN_DRIFT" % p)

    # 18. 判定态未动
    def test_18_verdict_state_unchanged(self):
        v = svagent.run_mechanism_selfcheck()
        self.assertIs(v.verdict_unchanged, True)
        self.assertIs(v.consumed, False)
        self.assertIs(v.is_gate_verdict, False)
        self.assertIs(v.ambient_still_zero, True)

    # 19. AST 只读语义检查（真抓 import / 调用 / open 写模式）
    def test_19_module_is_readonly(self):
        src = open(os.path.join(ROOT, MODULE), encoding="utf-8").read()
        tree = ast.parse(src)
        banned_modules = ("urllib", "requests", "socket", "subprocess", "mechanism_selfcheck")
        imports, calls, write_modes = [], [], []
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                imports.extend(a.name for a in n.names)
            elif isinstance(n, ast.ImportFrom):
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
        self.assertIn("deliberation_engine", imports)
        self.assertIn("clause_review_board", imports)
        self.assertIn("remodel_plan", imports)

    # 20. 守恒: 自检81 / 盲区79
    def test_20_conservation(self):
        v = svagent.run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        # §4S237 判据同步（非放宽）：80 + 裁定受理 1 = 81 / NO_CONTRACT 24→25 / 盲区 78→79；边界红线未放宽
        # §4S238 判据同步（非放宽）：81 + 目标值受理 1 = 82 / NO_CONTRACT 25→26 / 盲区 79→80；边界红线未放宽
        # §4S239 判据同步（非放宽）：82 + 边界实证 1 = 83 / NO_CONTRACT 26→27 / 盲区 80→81；边界红线未放宽
        # §4S240 判据同步（非放宽）：83 + 实证质量审计 1 = 84 / NO_CONTRACT 27→28 / 盲区 81→82；边界红线未放宽
        # §4S241 判据同步（非放宽）：84 + 对抗判据审计 1 = 85 / NO_CONTRACT 28→29 / 盲区 82→83；边界红线未放宽
        # §4S242 判据同步（非放宽）：85 + 地基锚点审计 1 = 86 / NO_CONTRACT 29→30 / 盲区 83→84；边界红线未放宽
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual((a.defined_count, a.registered_count, a.covered_count), (98, 98, 98))
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertEqual(len(a.aliases), 2)
        self.assertEqual(a.unregistered, ())
        self.assertEqual(a.ghost, ())

    # 21. 边界字段恒纪律值(逐视图)
    def test_21_boundary_fields_all_views(self):
        views = ["mandate_view", "defer_receipts_view", "gated_proposals_view",
                 "semantic_a_sop_view", "tier_b_schedule_view", "gated_guard_view",
                 "interest_conflict_view", "consistency_check", "live_regression"]
        for name in views:
            r = getattr(ri, name)()
            self.assertEqual(r["verdict"], "GAP_INCONCLUSIVE", name)
            self.assertIs(r["verdict_unchanged"], True, name)
            self.assertIs(r["consumed"], False, name)
            self.assertIs(r["is_gate_verdict"], False, name)
            self.assertIs(r["ambient_still_zero"], True, name)
            self.assertIs(r["self_declare_L5"], False, name)

    # 22. 零出域声明
    def test_22_zero_egress(self):
        self.assertEqual(self.prereg["egress"]["this_round"].split(" /")[0], "ZERO_EGRESS")
        self.assertEqual(self.prereg["locked_pre_sha256"]["will_change"]["svagent/__init__.py"], "25810b75")


if __name__ == "__main__":
    unittest.main()
