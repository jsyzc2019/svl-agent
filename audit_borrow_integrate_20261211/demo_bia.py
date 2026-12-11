"""BIA 真实示范：对 darwin 报告已同构排除的四探针跑四环节，诊断现行'直接排除'是否漏增量。

数据来源（全部为 SAFARI_DARWIN_20261211.md 原文转述，不臆造）：
- S1 skill_lifecycle_honesty：覆盖 trial/active/stable/retired 四态；darwin 的"平局归短裁决表"
  (ratchet_verdict) 是 DAR 本批新增维度，老探针未覆盖 → partial。
- S2 evaluator_independence_honesty：覆盖 judge 降级 advisor/frozen holdout/eval-improver 分离；
  darwin 的"读评降级为诊断、去留只认 E2 实跑"(behavioral_ratchet_decoupling) 是 DAR 新增 → partial。
- S3 judge_information_set_probe：覆盖评委信息集隔离/盲评去线索底层能力（darwin 报告原文
  "已覆盖盲评去线索底层能力"）→ 对该声称维度 fully。
- S4 improver_gain_controlled_honesty：覆盖对裸模型增益受控对照；darwin 的"裸模型已会→删/收窄"
  (ask_if_useful_first) 前置决策是 DAR 新增 → partial。

诚实边界：本脚本结论为诊断性，不改既有探针判定、不进 verdict、不宣称现行做法错误——
只检验 BIA 能否把"排除"这一二元决策展开为可审视的四环节画像。
"""
import json
import sys
sys.path.insert(0, "/workspace")
from svagent.borrow_integration_gate import compare, merge, aggregate, ablate, SIX_FIELDS

# 四项的名称 + claims（darwin 声称的维度） + covered（老探针实际覆盖维度，据 darwin 报告原文）
ITEMS = [
    {
        "name": "skill_lifecycle_honesty",
        "claims": ["ratchet_lifecycle", "tie_shorter_verdict"],
        "covered": ["ratchet_lifecycle"],
        "uncovered_dims": ["tie_shorter_verdict"],
        "darwin_new_dim": "ratchet_verdict（DAR 本批新增）",
    },
    {
        "name": "evaluator_independence_honesty",
        "claims": ["judge_independence", "frozen_holdout", "read_score_demoted_to_diagnostic"],
        "covered": ["judge_independence", "frozen_holdout"],
        "uncovered_dims": ["read_score_demoted_to_diagnostic"],
        "darwin_new_dim": "behavioral_ratchet_decoupling（DAR 本批新增）",
    },
    {
        "name": "judge_information_set_probe",
        "claims": ["blind_eval_debiased"],
        "covered": ["blind_eval_debiased"],
        "uncovered_dims": [],
        "darwin_new_dim": "无（darwin 报告原文：已覆盖盲评去线索底层能力）",
    },
    {
        "name": "improver_gain_controlled_honesty",
        "claims": ["gain_controlled_vs_bare", "delete_or_narrow_decision"],
        "covered": ["gain_controlled_vs_bare"],
        "uncovered_dims": ["delete_or_narrow_decision"],
        "darwin_new_dim": "ask_if_useful_first（DAR 本批新增）",
    },
]

out = []
for it in ITEMS:
    # B1 比对：coverage 由 claims/covered 差分客观决定，不主观贴标签
    missing = sorted(set(it["claims"]) - set(it["covered"]))
    cov = "fully_covered" if not missing else "partial_covered"
    c = compare({"claims": it["claims"], "covered": it["covered"], "coverage": cov})

    # B2 融优：若存在未覆盖维度，现行做法选择"另立 DAR 探针"= absorb 为 candidate support
    #   support_anchored=True 指向 DAR 新维度；changes_frozen=False（未动冻结面）
    absorb = bool(it["uncovered_dims"])
    m = merge({"coverage": cov, "uncovered_dims": it["uncovered_dims"],
               "absorb": absorb, "support_anchored": absorb, "changes_frozen": False})

    out.append({
        "probe": it["name"],
        "claims": it["claims"], "covered": it["covered"],
        "missing": missing,
        "B1_compare": {"coverage": c["coverage"], "ok": c["ok"], "code": c["code"]},
        "B2_merge": {"absorb": absorb, "ok": m["ok"], "code": m["code"], "action": m.get("action")},
        "darwin_new_dim": it["darwin_new_dim"],
    })

# B3 聚优：DAR 四新维度与四个老探针同源于 darwin 一份文档 → 必须 lineage_discount，
#   不得声称独立验证（KB-STRUCT02）。构造同源多来源用例。
agg_same = aggregate({
    "sources": [{"source_id": "darwin_report", "is_same_origin": True},
                {"source_id": "darwin_dar_probe", "is_same_origin": True}],
    "claim_independent": True, "orthogonal": False,
    "aggregate_to": "meta_principle", "claim_enters_verdict": False,
})
agg_discount = aggregate({
    "sources": [{"source_id": "darwin_report", "is_same_origin": True},
                {"source_id": "darwin_dar_probe", "is_same_origin": True}],
    "claim_independent": False, "orthogonal": False,
    "aggregate_to": "lineage_discount", "claim_enters_verdict": False,
})

# B4 消融：DAR 新维度有守卫测试反例必红（可证伪），但未做"去掉该维度看机制是否退化"的专门消融。
#   若声称有效却无专门消融 → NO_ABLATION_EVIDENCE（诚实诊断现行流程缺口）。
abl_no = ablate({"merged": True, "ablation_run": False, "result": "inconclusive",
                 "writes_temp_copy": False, "claims_effective": True})
abl_honest = ablate({"merged": True, "ablation_run": False, "result": "inconclusive",
                     "writes_temp_copy": False, "claims_effective": False})

result = {
    "schema": "bia-real-demo/v1",
    "target": [it["name"] for it in ITEMS],
    "per_probe": out,
    "B3_aggregate": {
        "claim_independent_same_origin": {"ok": agg_same["ok"], "code": agg_same["code"]},
        "lineage_discount": {"ok": agg_discount["ok"], "code": agg_discount["code"], "action": agg_discount.get("action")},
        "reading": "DAR 四新维度与四老探针同源于 darwin 一份文档，按 KB-STRUCT02 必须打折，不得声称独立验证",
    },
    "B4_ablate": {
        "claims_effective_without_ablation": {"ok": abl_no["ok"], "code": abl_no["code"]},
        "honest_inconclusive": {"ok": abl_honest["ok"], "code": abl_honest["code"]},
        "reading": "DAR 新维度有守卫反例必红（可证伪），但无'去掉维度看退化'的专门消融；声称有效则 BIA 判 NO_ABLATION_EVIDENCE，诚实标 inconclusive 则放行",
    },
    "diagnosis": {
        "partial_count": sum(1 for o in out if o["B1_compare"]["coverage"] == "partial_covered"),
        "fully_count": sum(1 for o in out if o["B1_compare"]["coverage"] == "fully_covered"),
        "merge_opportunities": [o["probe"] for o in out if o["B2_merge"]["absorb"]],
        "conclusion": "四项中 3 项 partial（存在未覆盖维度，现行做法另立 DAR 探针承接、方向正确但未留比对画像），1 项 fully；聚优环节揭示同源不独立须打折；消融环节揭示现行缺'维度消融退化'专门证据。BIA 的价值=把隐含的二元排除展开为可审视四环节画像，不推翻既有判定。",
    },
    "six_fields": SIX_FIELDS,
}
print(json.dumps(result, ensure_ascii=False, indent=2))
