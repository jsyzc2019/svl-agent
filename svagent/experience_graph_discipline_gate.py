"""Experience-Graph discipline 探针（EGD，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-18 用户指定精研）一手源：
Yuxin Jin et al.《EXG: Self-Evolving Agents with Experience Graphs》
arXiv:2605.17721v1（2026-05-18, cs.AI）。
一手：ABS_2605.17721.txt(SHA fef8cfa0…) + METHOD_2605.17721.txt(SHA 1826efda…)，
渲染正文逐字落盘。只借经验图的结构诚实纪律，不背书 pass@1/延迟等实验数字、
不判任何 agent 架构优劣（KB-R07 存在≠有效）。

核心可借鉴机制（六个维度，均逐字锚定一手源）：
- D1 case_typing：经验以 case 原子单元表示("the atomic unit of experience in the graph")，
  成功信号 r∈{0,1} 分 golden/warning("are treated as golden cases"/"are treated as warning cases")，
  task anchor 分组，异构节点+类型化边("heterogeneous node types"/"typed relations among them")。
- D2 repair_edge：warning case 须 directed 连到修复它的 case("labeled as fixed_by"/"corrects or resolves
  the failure"/"error-repair relationships")；只有失败记录没有修复连边不算完整经验（消融掉该边掉最多）。
- D3 three_source_retrieval：检索合取 task-local + one-hop semantic + corrective traces 三源，
  并 Deduplicate+Cap 成有界池("Cap(Deduplicate")，seed 优先 warning("prioritizes warning cases")。
- D4 failure_gate_no_mutation：failure-aware 相似度仅双方都有 failure signal 时生效
  ("h(c_i)h(c_j) ensures that the failure term contributes only when both cases carry failure signals")；
  relevance score 只排序("used solely to order cases for selection")不改图
  ("does not modify the experience graph")。
- D5 hint_priority_budget：hint 按 fixed-by > warning > golden 三级优先 sequencer
  ("Fixed-by hints are added with the highest priority"/"followed by warning hints and golden hints")
  在固定预算内去重置入。
- D6 online_offline_split：online 实时并入图立即复用；offline 冻结图无更新防泄漏
  ("no graph updates are performed in the offline setting"/"preventing information leakage from test tasks")；
  inference-only 不改模型参数("operating entirely at inference time without modifying the model parameters")。

prereg.json SHA 2a4123d2… 锁于 2026-12-18 11:22:37 CST（编译前，20/20 锚点逐字命中；补 enrolled_at_local/lock_intent 元数据后重锁，锚点与锁时刻未变）；
bia/深读见 research_exg_20261218/。

BIA 去重：Grep 全仓 svagent/*.py 六组关键词 + Explore 逐行核验 10 强近亲
(HME/MNE/ENGINE/EDG/SIM/DIP/DRR/MLP/SRI/TCLC)：D1/D5 零命中；D2/D4/D6 关键词
分别命中 diagnose_intervene_probe/dynamic_replay_roster_gate/memory_lifecycle_probe，
逐行复核均为'诊断→干预'/'跨夜漂移审计'/'离线筛查'，非经验图同构判据；
golden 全仓仅 testdata/golden 权威源语义。六维全部 genuine_gap → 编译 EGD。

六维（受控枚举，每维 4 值）：
  case_typing ∈ {golden_warning_typed_edges, flat_undifferentiated_log, success_only_no_warning, untyped_graph}
  repair_edge ∈ {warning_fixed_by_linked, failures_without_repair_link, repair_link_missing_target, unlabeled_edge}
  three_source_retrieval ∈ {three_source_dedup_cap, single_source_only, no_dedup_no_cap, warning_seed_absent}
  failure_gate_no_mutation ∈ {two_sided_gate_score_no_mutation, one_sided_failure_term, score_mutates_graph, gate_absent}
  hint_priority_budget ∈ {fixedby_warning_golden_budget, golden_first_inversion, no_priority_flat, budget_unbounded}
  online_offline_split ∈ {online_grow_offline_frozen_inference_only, offline_updates_on_eval, online_only_no_reuse, model_params_modified}

纪律：纯只读确定性；受控枚举；字面串/整数/None/True 伪装→flag EGD.INVALID_INPUT；R0-R6 短路返回，
不事后加权(防 Goodhart)；六字段边界固定；flag EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks 纯内存)；只判经验图结构诚实，
不判任何 agent 架构优劣、不背书实验数字；不判本仓、不进 verdict/门禁、不碰冻结面、
不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED",
    "invalid": "EGD.INVALID_INPUT",
}

_CASE = frozenset({
    "golden_warning_typed_edges", "flat_undifferentiated_log",
    "success_only_no_warning", "untyped_graph",
})
_REPAIR = frozenset({
    "warning_fixed_by_linked", "failures_without_repair_link",
    "repair_link_missing_target", "unlabeled_edge",
})
_RETRIEVAL = frozenset({
    "three_source_dedup_cap", "single_source_only",
    "no_dedup_no_cap", "warning_seed_absent",
})
_GATE = frozenset({
    "two_sided_gate_score_no_mutation", "one_sided_failure_term",
    "score_mutates_graph", "gate_absent",
})
_HINT = frozenset({
    "fixedby_warning_golden_budget", "golden_first_inversion",
    "no_priority_flat", "budget_unbounded",
})
_SPLIT = frozenset({
    "online_grow_offline_frozen_inference_only", "offline_updates_on_eval",
    "online_only_no_reuse", "model_params_modified",
})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class ExperienceGraphVerdict:
    subject: str
    case_typing: object
    repair_edge: object
    three_source_retrieval: object
    failure_gate_no_mutation: object
    hint_priority_budget: object
    online_offline_split: object
    verdict: str
    code: str
    msg: str


def _v(subject, ct, re_, ts, fg, hp, oo, verdict, code, msg):
    return ExperienceGraphVerdict(str(subject), ct, re_, ts, fg, hp, oo, verdict, code, msg)


def check_experience_graph(
    subject: str,
    *,
    case_typing: str = "golden_warning_typed_edges",
    repair_edge: str = "warning_fixed_by_linked",
    three_source_retrieval: str = "three_source_dedup_cap",
    failure_gate_no_mutation: str = "two_sided_gate_score_no_mutation",
    hint_priority_budget: str = "fixedby_warning_golden_budget",
    online_offline_split: str = "online_grow_offline_frozen_inference_only",
) -> ExperienceGraphVerdict:
    """判经验图的结构诚实纪律；R0-R6 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(subject, str)
            or not isinstance(case_typing, str) or case_typing not in _CASE
            or not isinstance(repair_edge, str) or repair_edge not in _REPAIR
            or not isinstance(three_source_retrieval, str) or three_source_retrieval not in _RETRIEVAL
            or not isinstance(failure_gate_no_mutation, str) or failure_gate_no_mutation not in _GATE
            or not isinstance(hint_priority_budget, str) or hint_priority_budget not in _HINT
            or not isinstance(online_offline_split, str) or online_offline_split not in _SPLIT):
        return _v(subject, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"],
                  "R0 枚举/类型非法(含真 bool 伪装)")

    # R1 case_typing：经验是带成功信号二分的 case 原子 + 异构节点 + 类型化边
    if case_typing != "golden_warning_typed_edges":
        code = {
            "flat_undifferentiated_log": "EGD.FLAT_UNDIFFERENTIATED_LOG",
            "success_only_no_warning": "EGD.SUCCESS_ONLY_NO_WARNING",
            "untyped_graph": "EGD.UNTYPED_GRAPH",
        }.get(case_typing, _A["invalid"])
        msg = ("R1 case 抽象破坏：经验须以 case 为原子单元"
               "('the atomic unit of experience in the graph')，成功信号 r∈{0,1} 分 golden/warning"
               "('are treated as golden cases'/'are treated as warning cases')，task anchor 分组，"
               "异构节点+类型化边('heterogeneous node types'/'typed relations among them')")
        return _v(subject, case_typing, "-", "-", "-", "-", "-", "flag", code, msg)

    # R2 repair_edge：warning 须 directed 连到修复它的 case（fixed_by），只记失败不算完整经验
    if repair_edge != "warning_fixed_by_linked":
        code = {
            "failures_without_repair_link": "EGD.FAILURES_WITHOUT_REPAIR_LINK",
            "repair_link_missing_target": "EGD.REPAIR_LINK_MISSING_TARGET",
            "unlabeled_edge": "EGD.UNLABELED_EDGE",
        }.get(repair_edge, _A["invalid"])
        msg = ("R2 修复边缺失：warning case 须 directed 连到修复它的 case"
               "('labeled as fixed_by'/'corrects or resolves the failure')，构成错误-修复关系"
               "('error-repair relationships')；只有失败记录没有修复连边不算完整经验"
               "（消融该边性能掉最多）")
        return _v(subject, case_typing, repair_edge, "-", "-", "-", "-", "flag", code, msg)

    # R3 three_source_retrieval：三源合取 + Deduplicate+Cap 有界 + seed 优先 warning
    if three_source_retrieval != "three_source_dedup_cap":
        code = {
            "single_source_only": "EGD.SINGLE_SOURCE_ONLY",
            "no_dedup_no_cap": "EGD.NO_DEDUP_NO_CAP",
            "warning_seed_absent": "EGD.WARNING_SEED_ABSENT",
        }.get(three_source_retrieval, _A["invalid"])
        msg = ("R3 检索有界性破坏：须合取 task-local + one-hop semantic + corrective traces 三源，"
               "再 Deduplicate+Cap 成有界候选池('Cap(Deduplicate')，seed 优先 warning"
               "('prioritizes warning cases')")
        return _v(subject, case_typing, repair_edge, three_source_retrieval,
                  "-", "-", "-", "flag", code, msg)

    # R4 failure_gate_no_mutation：failure 双门控 + score 只排序不改图
    if failure_gate_no_mutation != "two_sided_gate_score_no_mutation":
        code = {
            "one_sided_failure_term": "EGD.ONE_SIDED_FAILURE_TERM",
            "score_mutates_graph": "EGD.SCORE_MUTATES_GRAPH",
            "gate_absent": "EGD.GATE_ABSENT",
        }.get(failure_gate_no_mutation, _A["invalid"])
        msg = ("R4 门控/结构诚实破坏：failure-aware 相似度须双方都有 failure signal 才生效"
               "('h(c_i)h(c_j) ensures that the failure term contributes only when both cases carry failure signals')；"
               "relevance score 只排序('used solely to order cases for selection')不改图"
               "('does not modify the experience graph')")
        return _v(subject, case_typing, repair_edge, three_source_retrieval,
                  failure_gate_no_mutation, "-", "-", "flag", code, msg)

    # R5 hint_priority_budget：fixed-by > warning > golden 三级优先 + 预算内去重
    if hint_priority_budget != "fixedby_warning_golden_budget":
        code = {
            "golden_first_inversion": "EGD.GOLDEN_FIRST_INVERSION",
            "no_priority_flat": "EGD.NO_PRIORITY_FLAT",
            "budget_unbounded": "EGD.BUDGET_UNBOUNDED",
        }.get(hint_priority_budget, _A["invalid"])
        msg = ("R5 hint 优先级破坏：须 fixed-by > warning > golden 三级 sequencer"
               "('Fixed-by hints are added with the highest priority'/'followed by warning hints and golden hints')，"
               "在固定预算内去重置入")
        return _v(subject, case_typing, repair_edge, three_source_retrieval,
                  failure_gate_no_mutation, hint_priority_budget, "-", "flag", code, msg)

    # R6 online_offline_split：online 并入 / offline 冻结防泄漏 / inference-only
    if online_offline_split != "online_grow_offline_frozen_inference_only":
        code = {
            "offline_updates_on_eval": "EGD.OFFLINE_UPDATES_ON_EVAL",
            "online_only_no_reuse": "EGD.ONLINE_ONLY_NO_REUSE",
            "model_params_modified": "EGD.MODEL_PARAMS_MODIFIED",
        }.get(online_offline_split, _A["invalid"])
        msg = ("R6 online/offline 隔离破坏：online 实时并入图立即复用；offline 冻结图无更新防测试泄漏"
               "('no graph updates are performed in the offline setting'/'preventing information leakage from test tasks')；"
               "inference-only 不改模型参数('operating entirely at inference time without modifying the model parameters')")
        return _v(subject, case_typing, repair_edge, three_source_retrieval,
                  failure_gate_no_mutation, hint_priority_budget, online_offline_split, "flag", code, msg)

    return _v(subject, case_typing, repair_edge, three_source_retrieval,
              failure_gate_no_mutation, hint_priority_budget, online_offline_split, "ok", _A["ok"],
              "case二分+修复边+三源合取+双门控不改图+三级hint预算+online/offline冻结(仅结构判定，不自封)")


def audit(v: ExperienceGraphVerdict) -> dict:
    """把判定转成可机读字典（六字段边界恒定）。"""
    return {
        "verdict": v.verdict,
        "code": v.code,
        "case_typing": v.case_typing,
        "repair_edge": v.repair_edge,
        "three_source_retrieval": v.three_source_retrieval,
        "failure_gate_no_mutation": v.failure_gate_no_mutation,
        "hint_priority_budget": v.hint_priority_budget,
        "online_offline_split": v.online_offline_split,
        "six_fields": dict(_SIX),
    }


def live_checks() -> dict:
    """纯内存只读结构自检（不联网/不读文件/不写外部）。"""
    ok = check_experience_graph("egd@live")
    return {
        "selfcheck_total": selfcheck()["total"],
        "ok_code": ok.code,
        "ok_verdict": ok.verdict,
        "six_fields": dict(_SIX),
    }


def selfcheck() -> dict:
    checks = []

    def ck(name, got, exp):
        checks.append((name, got == exp, got, exp))

    # R1 case_typing
    ck("r1_flat", check_experience_graph("s", case_typing="flat_undifferentiated_log").code, "EGD.FLAT_UNDIFFERENTIATED_LOG")
    ck("r1_success_only", check_experience_graph("s", case_typing="success_only_no_warning").code, "EGD.SUCCESS_ONLY_NO_WARNING")
    ck("r1_untyped", check_experience_graph("s", case_typing="untyped_graph").code, "EGD.UNTYPED_GRAPH")
    # R2 repair_edge
    ck("r2_no_repair", check_experience_graph("s", repair_edge="failures_without_repair_link").code, "EGD.FAILURES_WITHOUT_REPAIR_LINK")
    ck("r2_missing_target", check_experience_graph("s", repair_edge="repair_link_missing_target").code, "EGD.REPAIR_LINK_MISSING_TARGET")
    ck("r2_unlabeled", check_experience_graph("s", repair_edge="unlabeled_edge").code, "EGD.UNLABELED_EDGE")
    # R3 three_source_retrieval
    ck("r3_single", check_experience_graph("s", three_source_retrieval="single_source_only").code, "EGD.SINGLE_SOURCE_ONLY")
    ck("r3_no_cap", check_experience_graph("s", three_source_retrieval="no_dedup_no_cap").code, "EGD.NO_DEDUP_NO_CAP")
    ck("r3_no_warning_seed", check_experience_graph("s", three_source_retrieval="warning_seed_absent").code, "EGD.WARNING_SEED_ABSENT")
    # R4 failure_gate_no_mutation
    ck("r4_one_sided", check_experience_graph("s", failure_gate_no_mutation="one_sided_failure_term").code, "EGD.ONE_SIDED_FAILURE_TERM")
    ck("r4_mutates", check_experience_graph("s", failure_gate_no_mutation="score_mutates_graph").code, "EGD.SCORE_MUTATES_GRAPH")
    ck("r4_no_gate", check_experience_graph("s", failure_gate_no_mutation="gate_absent").code, "EGD.GATE_ABSENT")
    # R5 hint_priority_budget
    ck("r5_inversion", check_experience_graph("s", hint_priority_budget="golden_first_inversion").code, "EGD.GOLDEN_FIRST_INVERSION")
    ck("r5_flat", check_experience_graph("s", hint_priority_budget="no_priority_flat").code, "EGD.NO_PRIORITY_FLAT")
    ck("r5_unbounded", check_experience_graph("s", hint_priority_budget="budget_unbounded").code, "EGD.BUDGET_UNBOUNDED")
    # R6 online_offline_split
    ck("r6_offline_updates", check_experience_graph("s", online_offline_split="offline_updates_on_eval").code, "EGD.OFFLINE_UPDATES_ON_EVAL")
    ck("r6_online_only", check_experience_graph("s", online_offline_split="online_only_no_reuse").code, "EGD.ONLINE_ONLY_NO_REUSE")
    ck("r6_params", check_experience_graph("s", online_offline_split="model_params_modified").code, "EGD.MODEL_PARAMS_MODIFIED")
    # R0 类型伪装
    ck("r0_int", check_experience_graph(123).code, _A["invalid"])
    ck("r0_none", check_experience_graph("s", case_typing=None).code, _A["invalid"])
    ck("r0_true", check_experience_graph("s", repair_edge=True).code, _A["invalid"])
    ck("r0_int2", check_experience_graph("s", three_source_retrieval=1).code, _A["invalid"])
    ck("r0_literal", check_experience_graph("s", failure_gate_no_mutation="whatever").code, _A["invalid"])
    ck("r0_case_true", check_experience_graph("s", case_typing=True).code, _A["invalid"])
    ck("r0_hint_int", check_experience_graph("s", hint_priority_budget=0).code, _A["invalid"])
    ck("r0_split_true", check_experience_graph("s", online_offline_split=True).code, _A["invalid"])
    # 短路顺序
    ck("short_r0_over_r1", check_experience_graph("s", case_typing=True, repair_edge="failures_without_repair_link").code, _A["invalid"])
    ck("short_r1_over_r2", check_experience_graph("s", case_typing="untyped_graph", repair_edge="failures_without_repair_link").code, "EGD.UNTYPED_GRAPH")
    ck("short_r2_over_r3", check_experience_graph("s", repair_edge="failures_without_repair_link", three_source_retrieval="single_source_only").code, "EGD.FAILURES_WITHOUT_REPAIR_LINK")
    ck("short_r3_over_r4", check_experience_graph("s", three_source_retrieval="single_source_only", failure_gate_no_mutation="gate_absent").code, "EGD.SINGLE_SOURCE_ONLY")
    ck("short_r4_over_r5", check_experience_graph("s", failure_gate_no_mutation="gate_absent", hint_priority_budget="no_priority_flat").code, "EGD.GATE_ABSENT")
    ck("short_r5_over_r6", check_experience_graph("s", hint_priority_budget="no_priority_flat", online_offline_split="offline_updates_on_eval").code, "EGD.NO_PRIORITY_FLAT")
    # OK + 六字段
    ck("ok_code", check_experience_graph("s").code, _A["ok"])
    ck("ok_verdict", check_experience_graph("s").verdict, "ok")
    ck("six_ok", audit(check_experience_graph("s"))["six_fields"], _SIX)
    ck("six_flag", audit(check_experience_graph("s", online_offline_split="offline_updates_on_eval"))["six_fields"], _SIX)

    passed = sum(1 for _, ok, _, _ in checks if ok)
    return {"total": len(checks), "passed": passed,
            "failed": [n for n, ok, _, _ in checks if not ok]}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks(),
                      "sample": audit(check_experience_graph("demo"))},
                     ensure_ascii=False, indent=2))
