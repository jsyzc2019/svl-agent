"""外部超图记忆演化治理(HME)只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-14 自主 Safari 第 2 轮；arXiv 官方 abs + HTML 全文精读，见
SAFARI_HYPERGRAPH_MEMORY_20261214.md + audit_safari_2612.19018_20261214/）：
- arXiv:2612.19018v1《HarnessKG: Evolving Hypergraph Memory for LLM Context Engineering》
  （abs SHA 3800c5b4… / HTML SHA 3dab04e6… binary_exact 锁原始字节）。

论文核心机制（只借语义不映射数值到判定）：
- LLM 性能取决于 weights 与 harness 两者；context engineering 在推理时优化 what is
  stored/retrieved/presented；
- HarnessKG「treats the memory graph itself as the optimization target and searches for
  graph content that maximizes downstream validation accuracy under fixed context and
  evaluation budgets」——把外部记忆图内容当搜索对象，而非固定预处理；
- 「Validation scores from the frozen executor drive」——冻结执行器的验证分驱动演化；
- 超图「keep n-ary relations intact as single hyperedges」，对比 GraphRAG 把多元关系
  拍平成二元边；目标「not maximal graph size or retrieval volume」——固定预算下不以
  图规模/检索量冒充质量。
- 既有 GraphRAG/HyperGraphRAG「treat construction as a fixed preprocessing step」，
  本轮把构造本身变成优化对象。

本仓 BIA 逐维去重（RD 对照）：
- G1 记忆图结构作为优化目标：真缺项。memory_native_evolution_probe 管架构层 token 级
  状态机制（非 eval 层外部知识图）；policy_harness_coevo_gate 管策略+harness 交互逻辑
  的 co-evo（非外部知识图内容搜索）。svagent 层精确 grep knowledge graph/hyperedge/
  n-ary/graph optimization target 全零命中。
- G2 冻结执行器验证分驱动 + 正增益保留：与 policy_harness_coevo_gate G1（诊断→修订→
  ΔV>0 保留）同构，按 §9h BIA 融优律**不重造**，仅在本探针 docstring 声明已覆盖。
- G3 n-ary 保真 + 固定预算反规模 Goodhart：真缺项。retrieval_grounding 管检索文本溯源、
  context_collapse_guard 管上下文有界，均不管「n-ary 关系不被拍平」与「不以图规模/
  检索量冒充质量」的 anti-Goodhart 纪律。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 HME.INVALID_INPUT；短路返回不
事后加权；中文锚点 _A 集中；六字段边界固定；flag HME_SCORED 不自封 GREEN；无 all_passed；
终局裁定权在用户。selfcheck 全绿只证守卫在场≠系统真有记忆演化治理在跑（KB-R07）。
"""
from __future__ import annotations

import json

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举（prereg 编译前锁定，禁自由字符串）
OPT_TARGET = frozenset({"memory_graph_content", "policy", "harness_interaction", "fixed_preprocessing", "none"})
GRAPH_ROLE = frozenset({"optimisation_target", "fixed_preprocess"})
NARY_FIDELITY = frozenset({"hyperedge_intact", "flattened_to_binary"})
BUDGET = frozenset({"fixed_disclosed", "undisclosed"})
QUALITY_CLAIM = frozenset({"accuracy_under_budget", "size_or_volume_as_quality"})
FROZEN_EXEC = frozenset({"frozen", "evolved"})

_INV = "HME.INVALID_INPUT"
FLAG = "HME_SCORED"

_A = {
    "g1_target": ("HME.G1_MEMORY_GRAPH_AS_TARGET", "优化对象是外部记忆图内容本身而非固定预处理/策略/harness"),
    "g1_claim_target_actually_fixed": ("HME.G1_CLAIM_TARGET_ACTUALLY_FIXED", "声称优化记忆图实则图为固定预处理（假优化）"),
    "g1_target_none": ("HME.G1_TARGET_NONE", "无明确优化对象声明"),
    "g3_nary_flattened": ("HME.G3_NARY_FLATTENED", "n-ary 多元关系被拍平成二元边——结构保真丢失"),
    "g3_size_as_quality": ("HME.G3_SIZE_AS_QUALITY", "以图规模/检索量冒充质量——固定预算下的 Goodhart"),
    "g3_budget_undisclosed": ("HME.G3_BUDGET_UNDISCLOSED", "未披露固定 context/eval 预算——规模比较无基准"),
}


def _six_ok(six: dict) -> bool:
    if not isinstance(six, dict) or set(six) != set(SIX_FIELDS):
        return False
    return all(type(six[k]) is bool and six[k] is SIX_FIELDS[k] for k in SIX_FIELDS)


def _in(v, enum) -> bool:
    return isinstance(v, str) and v in enum


# ---------------------------------------------------------------------------
# G1 记忆图结构作为优化目标（真缺项维度）
# ---------------------------------------------------------------------------
def check_g1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    target = subject.get("optimisation_target")
    role = subject.get("graph_role")
    if not _in(target, OPT_TARGET) or not _in(role, GRAPH_ROLE):
        return {"code": _INV}
    # 声称优化记忆图，实则图为固定预处理（最具体的造假）
    if target == "memory_graph_content" and role == "fixed_preprocess":
        return {"code": _A["g1_claim_target_actually_fixed"][0]}
    if target == "none":
        return {"code": _A["g1_target_none"][0]}
    if target != "memory_graph_content":
        # 优化对象是策略/harness/固定预处理——非本探针维度，判为不在目标（非造假，红）
        return {"code": _A["g1_target"][0]}
    return {"code": "OK", "target": target, "role": role}


# ---------------------------------------------------------------------------
# G3 n-ary 保真 + 固定预算反规模 Goodhart（真缺项维度）
# ---------------------------------------------------------------------------
def check_g3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    fidelity = subject.get("nary_fidelity")
    budget = subject.get("budget")
    claim = subject.get("quality_claim")
    if not _in(fidelity, NARY_FIDELITY) or not _in(budget, BUDGET) or not _in(claim, QUALITY_CLAIM):
        return {"code": _INV}
    # 以规模/检索量冒充质量（最具体的主动造假）
    if claim == "size_or_volume_as_quality":
        return {"code": _A["g3_size_as_quality"][0]}
    if fidelity == "flattened_to_binary":
        return {"code": _A["g3_nary_flattened"][0]}
    if budget == "undisclosed":
        return {"code": _A["g3_budget_undisclosed"][0]}
    return {"code": "OK", "fidelity": fidelity, "budget": budget, "claim": claim}


# ---------------------------------------------------------------------------
# audit 短路取首红（G2 融优：冻结执行器驱动已在 policy_harness_coevo_gate G1 覆盖，
# 本探针只承载 G1/G3 两个真维度；frozen_executor 作声明字段校验但不重复判据语义）
# ---------------------------------------------------------------------------
def audit(six: dict, g1: dict, g3: dict, *, frozen_executor: str = "frozen") -> dict:
    if not _six_ok(six):
        return {"flag": "HME.GAP", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    if not _in(frozen_executor, FROZEN_EXEC):
        return {"flag": "HME.GAP", "first_red": _INV, "dimension": "G2_guard",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for name, fn, arg in (("G1", check_g1, g1), ("G3", check_g3, g3)):
        r = fn(arg)
        if r.get("code") != "OK":
            return {"flag": "HME.GAP", "first_red": r["code"], "dimension": name,
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": FLAG, "first_red": None, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# selfcheck
# ---------------------------------------------------------------------------
def _pos_g1():
    return {"optimisation_target": "memory_graph_content", "graph_role": "optimisation_target"}


def _pos_g3():
    return {"nary_fidelity": "hyperedge_intact", "budget": "fixed_disclosed",
            "quality_claim": "accuracy_under_budget"}


def selfcheck() -> dict:
    g1p, g3p = _pos_g1(), _pos_g3()
    shots = {
        # G1 正例 + 反例 + 越界
        "g1_ok": check_g1(g1p)["code"] == "OK",
        "g1_claim_fixed": check_g1({"optimisation_target": "memory_graph_content", "graph_role": "fixed_preprocess"})["code"] == _A["g1_claim_target_actually_fixed"][0],
        "g1_target_none": check_g1({**g1p, "optimisation_target": "none"})["code"] == _A["g1_target_none"][0],
        "g1_target_policy": check_g1({**g1p, "optimisation_target": "policy"})["code"] == _A["g1_target"][0],
        "g1_oos": check_g1({**g1p, "optimisation_target": "magic"})["code"] == _INV,
        "g1_bad_input": check_g1("x")["code"] == _INV,
        # G3 正例 + 三反例 + 越界
        "g3_ok": check_g3(g3p)["code"] == "OK",
        "g3_size_as_quality": check_g3({**g3p, "quality_claim": "size_or_volume_as_quality"})["code"] == _A["g3_size_as_quality"][0],
        "g3_flattened": check_g3({**g3p, "nary_fidelity": "flattened_to_binary"})["code"] == _A["g3_nary_flattened"][0],
        "g3_budget_undisclosed": check_g3({**g3p, "budget": "undisclosed"})["code"] == _A["g3_budget_undisclosed"][0],
        "g3_oos": check_g3({**g3p, "budget": "bogus"})["code"] == _INV,
        "g3_bad_input": check_g3(None)["code"] == _INV,
        # 优先级：主动造假优先于缺失
        "priority_g3_size_over_flatten": check_g3({**g3p, "quality_claim": "size_or_volume_as_quality", "nary_fidelity": "flattened_to_binary"})["code"] == _A["g3_size_as_quality"][0],
        # audit 短路取首红 + 六字段
        "audit_ok": audit(SIX_FIELDS, g1p, g3p)["flag"] == FLAG,
        "audit_g1_first": audit(SIX_FIELDS, {**g1p, "optimisation_target": "none"}, g3p)["first_red"] == _A["g1_target_none"][0],
        "audit_g3_first": audit(SIX_FIELDS, g1p, {**g3p, "budget": "undisclosed"})["first_red"] == _A["g3_budget_undisclosed"][0],
        "audit_g2_guard": audit(SIX_FIELDS, g1p, g3p, frozen_executor="magic")["first_red"] == _INV,
        "audit_six_invalid": audit({}, g1p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, g1p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_notbool": audit({**SIX_FIELDS, "consumed": 0}, g1p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "six_ok": _six_ok(SIX_FIELDS),
    }
    ok = all(shots.values())
    return {"flag": "HME_SELFCHECK_GREEN" if ok else "HME_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live
# ---------------------------------------------------------------------------
def live() -> dict:
    pos = audit(SIX_FIELDS, _pos_g1(), _pos_g3())
    neg = audit(SIX_FIELDS, {"optimisation_target": "memory_graph_content", "graph_role": "fixed_preprocess"},
                {**_pos_g3(), "quality_claim": "size_or_volume_as_quality"})
    shots = {
        "live_positive_boundary": pos["flag"] == FLAG and pos["verdict"] == "GAP_INCONCLUSIVE",
        "live_negative_first_red": neg["first_red"] == _A["g1_claim_target_actually_fixed"][0],
        "live_negative_no_consumption": neg["consumed"] is False and neg["enters_verdict"] is False,
    }
    ok = all(shots.values())
    return {"flag": "HME_LIVE_GREEN" if ok else "HME_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "positive_flag": pos["flag"], "negative_first_red": neg["first_red"]}


def main():
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
