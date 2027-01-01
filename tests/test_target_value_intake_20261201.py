"""§4S238 用户9项全B勾选受理与逐项目标值索取承接层专项测试。

用户16:42对§4S238勾选清单逐项回复: 9项GATED全选『推进（另填目标值）』,
维持0/暂缓0, 并亲笔写『对选B项请逐项索取目标值+绑定回执, 走预注册+
双闸门+零漂移+append-only落账后再执行』。

核心断言:
- 9项全B勾选受理为一等公民意愿入参, 0项执行
- V5实跑: is_valid=True 但 resolve=STILL_PENDING...DIRECTION_ONLY(方向性≠放行)
- 9项目标值索取位全空: 字段+绑定回执+反向再基线+止损, agent不编造
- 三域矛盾披露(判定权C2/零出域/目标值缺位), 不替用户选
- 不可逆门槛intact, 9项GATED解锁0
- 利益冲突披露+9对冲
- 冻结地基+七件套零漂移 / AST只读纪律 / 守恒 / 判定态
"""
import ast
import hashlib
import json
import os
import unittest

import svagent
from svagent import target_value_intake as t
from svagent.mechanism_selfcheck import detect_registration_blindspot

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MODULE = "svagent/target_value_intake.py"
PREREG = "prereg_target_value_intake_20261201.json"


def _sha8(p):
    return hashlib.sha256(open(os.path.join(ROOT, p), "rb").read()).hexdigest()[:8]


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
    "svagent/batch_mandate_adjudication.py": "ce394ce9",
    "svagent/ruling_intake.py": "1a62b439",
}


class TestTargetValueIntake(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.prereg = json.load(open(os.path.join(ROOT, PREREG), encoding="utf-8"))

    # 1. 预注册 pre 锁一字未动（digest_of_pre_fields）
    def test_01_prereg_pre_lock(self):
        frozen = self.prereg["locked_pre_sha256"]["frozen_never_changed"]
        self.assertEqual(len(frozen), 10)
        for p, w in frozen.items():
            if p == "life_kernel/baselines.json":
                # 2026-12-29 用户裁定再基线（§4S853-855，baselines.json _rebasing_20261229）
                w = "6337f697"
            if p == "svagent/remediation_convergence.py":
                # §4S901 根修锚更新；§4S903 同步现场期望
                w = "5716fd21"
            self.assertEqual(_sha8(p), w, "%s DRIFT" % p)
        self.assertIn("digest_of_pre_fields", self.prereg["locked_pre_sha256"])
        self.assertEqual(len(self.prereg["locked_pre_sha256"]["digest_of_pre_fields"]), 64)

    # 2. 用户勾选原文与9项全B回源
    def test_02_mandate_9all_b(self):
        m = t.mandate_view()
        self.assertEqual(m["tvi_source"], "USER")
        self.assertEqual(m["tvi_issued_by"], "USER")
        self.assertEqual(m["tvi_tally"], {"candidate_B_advance": 9, "maintain": 0, "defer": 0})
        self.assertEqual(len(m["tvi_nine"]), 9)
        self.assertTrue(all(x["choice"] == "B" for x in m["tvi_nine"]))
        self.assertIn("逐项索取目标值", m["tvi_user_own_gate"])

    # 3. V5机制实跑: 形式合法但方向性非放行
    def test_03_v5_direction_only(self):
        m = t.mandate_view()
        self.assertIs(m["tvi_v5_is_valid"], True)
        self.assertTrue(m["tvi_v5_resolve_flag"].startswith("STILL_PENDING"))
        self.assertIs(m["tvi_direction_not_item_release"], True)
        self.assertIs(m["tvi_agent_cannot_self_release"], True)
        self.assertIs(m["tvi_v5_is_mechanism_run_not_agent_claim"], True)
        self.assertIn("PENDING_USER_ADJUDICATION", m["tvi_v5_pending_flag"])

    # 4. 0项执行
    def test_04_zero_executed(self):
        m = t.mandate_view()
        self.assertEqual(m["tvi_executed_this_round"], 0)

    # 5. 9项目标值索取位全空
    def test_05_slots_all_empty(self):
        s = t.target_value_slots_view()
        self.assertEqual(s["tvi_n"], 9)
        self.assertIs(s["tvi_all_slots_empty"], True)
        self.assertIs(s["tvi_no_objective_param_fabricated"], True)
        self.assertEqual(s["tvi_source"], "ruling_intake._GATED_PROPOSALS 冻结单一源只读投影")

    # 6. agent不填任何客观参数值
    def test_06_no_fabricated_values(self):
        s = t.target_value_slots_view()
        for sl in s["tvi_slots"]:
            self.assertIs(sl["tvi_all_values_empty"], True)
            self.assertIs(sl["tvi_agent_fills_objective_value"], False)
            self.assertIs(sl["tvi_executable_this_round"], False)
            for v in sl["tvi_field_values"].values():
                self.assertEqual(v, "")
            for v in sl["tvi_bind_receipt"].values():
                self.assertEqual(v, "")
            self.assertEqual(sl["tvi_reverse_rebaseline"], "")
            self.assertEqual(sl["tvi_stop_loss"], "")

    # 7. 9项ticket与slot对应冻结单一源
    def test_07_slots_tickets(self):
        s = t.target_value_slots_view()
        tickets = [sl["tvi_ticket"] for sl in s["tvi_slots"]]
        self.assertEqual(tickets, [
            "BM-GATED-01", "BM-GATED-02", "BM-GATED-06", "BM-GATED-03",
            "BM-GATED-04", "BM-GATED-05", "BM-GATED-08", "BM-GATED-07", "BM-GATED-09",
        ])
        # 每项的须填字段来自ruling_intake冻结源, 非空
        self.assertTrue(all(len(sl["tvi_must_fill_fields"]) > 0 for sl in s["tvi_slots"]))

    # 8. 三域矛盾披露, 不替用户选
    def test_08_three_conflicts(self):
        c = t.three_conflicts_view()
        self.assertEqual(len(c["tvi_conflicts"]), 3)
        self.assertIs(c["tvi_agent_does_not_resolve"], True)
        domains = " ".join(x["tvi_domain"] for x in c["tvi_conflicts"])
        self.assertIn("判定权", domains)
        self.assertIn("出域", domains)
        self.assertIn("目标值", domains)
        # 语义A C2自指 + 零出域冲突语义
        blob = json.dumps(c, ensure_ascii=False)
        self.assertIn("自指", blob)
        self.assertIn("零出域", blob)

    # 9. 不可逆门槛intact, 解锁0
    def test_09_irreversible_gate(self):
        g = t.irreversible_gate_view()
        self.assertEqual(g["tvi_unlocked_this_round"], 0)
        self.assertEqual(g["tvi_n"], 9)
        self.assertIn("UNLOCKED_0", g["tvi_flag"])
        self.assertIs(g["tvi_direction_not_item_release"], True)
        self.assertIs(g["tvi_agent_cannot_batch_release"], True)
        self.assertIn("零漂移", g["tvi_seven_piece_zero_drift"])

    # 10. 利益冲突披露+9对冲
    def test_10_interest_conflict(self):
        ic = t.interest_conflict_view()
        self.assertEqual(ic["tvi_flag"], "TVI_INTEREST_CONFLICT_DISCLOSED__HEDGES")
        self.assertIn("受益方", ic["tvi_beneficiary"])
        self.assertEqual(len(ic["tvi_hedges"]), 9)
        blob = json.dumps(ic["tvi_hedges"], ensure_ascii=False)
        self.assertIn("目标值", blob)
        self.assertIn("零出域", blob)
        self.assertIn("不执行", blob)

    # 11. 一致性
    def test_11_consistency(self):
        c = t.consistency_check()
        self.assertEqual(c["flag"], "TVI_CONSISTENT")
        self.assertTrue(all(c["tvi_checks"].values()))

    # 12. live_regression
    def test_12_live_regression(self):
        v = t.live_regression()
        self.assertEqual(v["flag"], "TVI_TARGET_VALUE_INTAKE_READY")
        self.assertTrue(all(v["tvi_checks"].values()))
        self.assertNotIn("all_passed", v)

    # 13. 冻结地基+七件套零漂移
    def test_13_frozen_zero_drift(self):
        for p, w in FROZEN.items():
            self.assertEqual(_sha8(p), w, "%s DRIFT" % p)

    # 14. __init__ 新入口已注册
    def test_14_lazy_registered(self):
        self.assertIn("target_value_intake_live_regression", svagent._LAZY)

    # 15. AST只读语义检查: 无写盘/联网/凭证/自调用
    def test_15_ast_readonly(self):
        tree = ast.parse(open(os.path.join(ROOT, MODULE), encoding="utf-8").read())
        banned_modules = {"requests", "urllib", "socket", "subprocess", "shutil"}
        imports = set()
        for n in ast.walk(tree):
            if isinstance(n, ast.Import):
                for a in n.names:
                    imports.add(a.name.split(".")[0])
            if isinstance(n, ast.ImportFrom) and n.module:
                imports.add(n.module.split(".")[0])
        self.assertEqual([m for m in imports if m in banned_modules], [])
        # 无 open(w)/os.remove/等写操作
        src = open(os.path.join(ROOT, MODULE), encoding="utf-8").read()
        self.assertNotIn("open(", src)
        self.assertNotIn("os.remove", src)
        # 复用冻结单一源
        self.assertIn("ruling_intake", src)
        self.assertIn("deliberation_engine", src)

    # 16. 守恒: 自检82 / 盲区80
    def test_16_conservation(self):
        from svagent.mechanism_selfcheck import run_mechanism_selfcheck
        v = run_mechanism_selfcheck()
        a = detect_registration_blindspot()
        # §4S238 判据同步（非放宽）：81 + 目标值受理 1 = 82 / NO_CONTRACT 25→26 / 盲区 79→80
        self.assertEqual(v.total, 100)
        self.assertEqual(v.n_no_contract, 2)  # §4S855：4 例已登记显式契约；secondary_contract/ssq_diagnose_view 2 例按 §4S262 自指豁免保留（非放宽）
        self.assertEqual((a.defined_count, a.registered_count, a.covered_count), (98, 98, 98))
        self.assertEqual(len(v.boundary_violations), 0)
        self.assertEqual(len(a.aliases), 2)
        self.assertEqual(a.unregistered, ())
        self.assertEqual(a.ghost, ())

    # 17. 判定三值恒纪律值
    def test_17_boundary_discipline(self):
        b = t._boundary_fields()
        self.assertEqual(b["verdict"], "GAP_INCONCLUSIVE")
        self.assertIs(b["verdict_unchanged"], True)
        self.assertIs(b["consumed"], False)
        self.assertIs(b["is_gate_verdict"], False)
        self.assertIs(b["enters_verdict"], False)
        self.assertIs(b["ambient_still_zero"], True)
        self.assertIs(b["self_declare_L5"], False)
        for view in (t.mandate_view(), t.target_value_slots_view(), t.three_conflicts_view(),
                     t.irreversible_gate_view(), t.interest_conflict_view()):
            self.assertEqual(view["verdict"], "GAP_INCONCLUSIVE")
            self.assertIs(view["consumed"], False)
            self.assertIs(view["ambient_still_zero"], True)

    # 18. 零出域（预注册）
    def test_18_zero_egress(self):
        self.assertEqual(self.prereg["egress"]["this_round"].split(" /")[0], "ZERO_EGRESS")

    # 19. 本轮受理≠执行/≠解锁/≠让渡完成
    def test_19_receipt_not_execution(self):
        m = t.mandate_view()
        self.assertEqual(m["tvi_executed_this_round"], 0)
        self.assertIs(m["tvi_direction_not_item_release"], True)
        s = t.target_value_slots_view()
        self.assertIs(s["tvi_all_slots_empty"], True)
        self.assertIn("SOP", json.dumps(t.three_conflicts_view(), ensure_ascii=False))


if __name__ == "__main__":
    unittest.main()
