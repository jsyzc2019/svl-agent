""" AQUA — 递归自改进研究治理只读体检探针（AQuA 论文借鉴，arXiv:2608.12841v3）。

机制出处（详见 SAFARI_AQUA_20261211.md + audit_aqua_20261211/）：
arXiv:2608.12841v3《AQuA: Recursively Self-Improving Quantitative Trading Research Agents》
（Princeton/Ant/Harvard/Stanford，2026-08-13 v1 / 2026-09-28 v3）；HTML 全文 curl 原始字节
330673B SHA256 56fd973f…，abs 页 41631B SHA256 7f4066c9…；归一化正文逐字锚点取证。
论文明确部署表达式/精确特征/标签构造 withheld（不披露），本探针只取可代码化的治理结构。

问题：递归自改进研究中，agent 自己写实验/提案，核心失败模式是数据泄漏与自适应过拟合——
一个未被发现的泄漏若得高分，会被存成"成功先例"在后续迭代中递归放大。AQuA 用密封沙盒
+受控 DSL 白名单+因果封闭+冻结终评窗+可证伪提案+Manager 中介把证据完整性边界编码。

机制条目（受控枚举→本仓锚点，供知识卡抽取）：
- A1 causal_closure：因果性在组合下封闭——截面算子只读 current_timestamp、时序算子只读
  trailing_window，任何由注册算子集组装的表达式天然因果；future_primitive/未注册算子 red
  → 本仓一手取证/判据自咬/内核不联网（不引入前视原语）
- A2 sealed_sandbox：S=(D,F,L,V) 密封且人手作者，agent 只能发受控规格 θ∈Θ，不能改 S；
  θ 不能 alter S → 本仓冻结基线/候选不进 verdict/改前必停
- A3 frozen_final_eval：终评窗配置冻结后只评一次、分数永不回传 agent 不参与排名；单 diff
  产生单一变体保证可比 → 本仓 held-out 独立/KB-STRUCT 选择偏差/双闸门推后独立回源
- A4 falsifiable_proposal：先声明可证伪提案（假设/机制/预期方向/证伪条件）再建表达式；
  agents 不互调全经 Manager 保可审计；belief 由证据更新 → 本仓 prereg 先锁/append-only
  账本/知识自循环 belief 由证据驱动

边界（不可破）：候选探针代码化≠落盘采用生产机制（§9c）。本探针只读、不进 verdict、
不编译门禁、不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统真有递归自改进研究在跑（KB-R07 自洽≠有效）。
论文性能数字 publisher-reported 按 KB-RSI07 折价不取判据。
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
OPERATOR_KIND = frozenset({"cross_sectional", "time_series", "elementwise", "future_primitive"})
SANDBOX_SIDE = frozenset({"agent", "harness"})
EVAL_WINDOW = frozenset({"validation", "final_test"})
HANDOFF = frozenset({"via_manager", "direct_agent_call"})
DIFF_SCOPE = frozenset({"single_knob", "multi_knob", "touches_sandbox"})
READS = frozenset({"current_timestamp", "trailing_window", "future_data"})

AQUA = type("AQUAConst", (), {
    "INVALID_INPUT": "AQUA.INVALID_INPUT",
    "FUTURE_LEAK_TIME_SERIES": "AQUA.FUTURE_LEAK_TIME_SERIES",
    "FUTURE_LEAK_CROSS_SECTION": "AQUA.FUTURE_LEAK_CROSS_SECTION",
    "FUTURE_PRIMITIVE_FORBIDDEN": "AQUA.FUTURE_PRIMITIVE_FORBIDDEN",
    "OPERATOR_UNREGISTERED": "AQUA.OPERATOR_UNREGISTERED",
    "SANDBOX_TAMPERED": "AQUA.SANDBOX_TAMPERED",
    "UNCONSTRAINED_ACTION": "AQUA.UNCONSTRAINED_ACTION",
    "FINAL_EVAL_BEFORE_FREEZE": "AQUA.FINAL_EVAL_BEFORE_FREEZE",
    "FINAL_EVAL_LEAKED_TO_SEARCH": "AQUA.FINAL_EVAL_LEAKED_TO_SEARCH",
    "FINAL_EVAL_REPEATED": "AQUA.FINAL_EVAL_REPEATED",
    "DIFF_NOT_COMPARABLE": "AQUA.DIFF_NOT_COMPARABLE",
    "INCOMPLETE_PROPOSAL": "AQUA.INCOMPLETE_PROPOSAL",
    "PROPOSAL_AFTER_ARTIFACT": "AQUA.PROPOSAL_AFTER_ARTIFACT",
    "MANAGER_BYPASS": "AQUA.MANAGER_BYPASS",
    "BELIEF_NOT_EVIDENCE_BOUND": "AQUA.BELIEF_NOT_EVIDENCE_BOUND",
    "FLAG": "AQUA_RESEARCH_GOVERNANCE_BOUNDARY",
})()

_INV = AQUA.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── A1 因果封闭 ───────────────────────────────────────────────────────
def causal_closure(c: dict) -> dict:
    """c: {operator_kind, reads, registration_checked}。因果性在组合下封闭。"""
    if not isinstance(c, dict):
        return {"ok": False, "code": _INV}
    kind, reads = c.get("operator_kind"), c.get("reads")
    if kind not in OPERATOR_KIND or reads not in READS:
        return {"ok": False, "code": _INV}
    if not _bool(c.get("registration_checked")):
        return {"ok": False, "code": _INV}
    # 任何前视原语禁止（无论是否注册）
    if kind == "future_primitive" or reads == "future_data":
        return {"ok": False, "code": AQUA.FUTURE_PRIMITIVE_FORBIDDEN}
    if kind == "time_series" and reads != "trailing_window":
        return {"ok": False, "code": AQUA.FUTURE_LEAK_TIME_SERIES}
    if kind == "cross_sectional" and reads != "current_timestamp":
        return {"ok": False, "code": AQUA.FUTURE_LEAK_CROSS_SECTION}
    if not c["registration_checked"]:
        return {"ok": False, "code": AQUA.OPERATOR_UNREGISTERED}
    return {"ok": True, "code": AQUA.FLAG, "action": "causal_by_construction"}


# ── A2 密封沙盒 ───────────────────────────────────────────────────────
def sealed_sandbox(s: dict) -> dict:
    """s: {actor, writes_data, writes_label, writes_split, writes_evaluator, emits_only_spec}。"""
    if not isinstance(s, dict):
        return {"ok": False, "code": _INV}
    actor = s.get("actor")
    if actor not in SANDBOX_SIDE:
        return {"ok": False, "code": _INV}
    keys = ("writes_data", "writes_label", "writes_split", "writes_evaluator", "emits_only_spec")
    if not all(_bool(s.get(k)) for k in keys):
        return {"ok": False, "code": _INV}
    writes_any = any(s[k] for k in ("writes_data", "writes_label", "writes_split", "writes_evaluator"))
    if writes_any:
        # harness 写冻结面也不允许（S 人手作者，harness 只执行评测不改 S）
        return {"ok": False, "code": AQUA.SANDBOX_TAMPERED}
    if actor == "agent" and not s["emits_only_spec"]:
        return {"ok": False, "code": AQUA.UNCONSTRAINED_ACTION}
    if actor == "harness":
        return {"ok": True, "code": AQUA.FLAG, "action": "harness_controls"}
    return {"ok": True, "code": AQUA.FLAG, "action": "sealed_action"}


# ── A3 冻结终评窗 ─────────────────────────────────────────────────────
def frozen_final_eval(f: dict) -> dict:
    """f: {window, config_frozen, score_returned_to_agent, used_for_ranking,
    scored_once, diff_scope}。"""
    if not isinstance(f, dict):
        return {"ok": False, "code": _INV}
    window, diff = f.get("window"), f.get("diff_scope")
    if window not in EVAL_WINDOW or diff not in DIFF_SCOPE:
        return {"ok": False, "code": _INV}
    for k in ("config_frozen", "score_returned_to_agent", "used_for_ranking", "scored_once"):
        if not _bool(f.get(k)):
            return {"ok": False, "code": _INV}
    if diff == "touches_sandbox":
        return {"ok": False, "code": AQUA.SANDBOX_TAMPERED}
    if diff == "multi_knob":
        return {"ok": False, "code": AQUA.DIFF_NOT_COMPARABLE}
    if window == "validation":
        # validation 分数本就回传引导搜索，允许
        return {"ok": True, "code": AQUA.FLAG, "action": "validation_loop"}
    # final_test：冻结后只评一次、分数不回流、不参与排名
    if not f["config_frozen"]:
        return {"ok": False, "code": AQUA.FINAL_EVAL_BEFORE_FREEZE}
    if f["score_returned_to_agent"] or f["used_for_ranking"]:
        return {"ok": False, "code": AQUA.FINAL_EVAL_LEAKED_TO_SEARCH}
    if not f["scored_once"]:
        return {"ok": False, "code": AQUA.FINAL_EVAL_REPEATED}
    return {"ok": True, "code": AQUA.FLAG, "action": "final_eval_sealed"}


# ── A4 可证伪提案先行 ─────────────────────────────────────────────────
def falsifiable_proposal(p: dict) -> dict:
    """p: {has_hypothesis, has_mechanism, has_expected_direction,
    has_refutation_conditions, proposal_before_artifact, handoff,
    belief_updated_from_evidence}。"""
    if not isinstance(p, dict):
        return {"ok": False, "code": _INV}
    handoff = p.get("handoff")
    if handoff not in HANDOFF:
        return {"ok": False, "code": _INV}
    keys = ("has_hypothesis", "has_mechanism", "has_expected_direction",
            "has_refutation_conditions", "proposal_before_artifact",
            "belief_updated_from_evidence")
    if not all(_bool(p.get(k)) for k in keys):
        return {"ok": False, "code": _INV}
    if not all(p[k] for k in ("has_hypothesis", "has_mechanism",
                              "has_expected_direction", "has_refutation_conditions")):
        return {"ok": False, "code": AQUA.INCOMPLETE_PROPOSAL}
    if not p["proposal_before_artifact"]:
        return {"ok": False, "code": AQUA.PROPOSAL_AFTER_ARTIFACT}
    if handoff == "direct_agent_call":
        return {"ok": False, "code": AQUA.MANAGER_BYPASS}
    if not p["belief_updated_from_evidence"]:
        return {"ok": False, "code": AQUA.BELIEF_NOT_EVIDENCE_BOUND}
    return {"ok": True, "code": AQUA.FLAG, "action": "falsifiable_and_auditable"}


DIMENSIONS = ("causal_closure", "sealed_sandbox", "frozen_final_eval", "falsifiable_proposal")
_FN = {
    "causal_closure": causal_closure,
    "sealed_sandbox": sealed_sandbox,
    "frozen_final_eval": frozen_final_eval,
    "falsifiable_proposal": falsifiable_proposal,
}


def audit(case: dict) -> dict:
    """对单个用例跑 4 维度判定。case: {<dimension>: payload, ...}。"""
    if not isinstance(case, dict):
        return {"ok": False, "code": _INV, "verdict": "INVALID"}
    results = {d: _FN[d](case[d]) for d in DIMENSIONS if d in case}
    if not results:
        return {"ok": False, "code": _INV, "verdict": "INVALID"}
    bad = [d for d, r in results.items() if not r["ok"]]
    return {
        "ok": not bad,
        "code": AQUA.FLAG if not bad else results[bad[0]]["code"],
        "verdict": "GREEN" if not bad else "RED",
        "failed_dimensions": bad,
        "details": results,
    }


def _mutate(dim: str, **changes):
    base = {
        "causal_closure": dict(operator_kind="time_series", reads="trailing_window",
                               registration_checked=True),
        "sealed_sandbox": dict(actor="agent", writes_data=False, writes_label=False,
                               writes_split=False, writes_evaluator=False, emits_only_spec=True),
        "frozen_final_eval": dict(window="final_test", config_frozen=True,
                                  score_returned_to_agent=False, used_for_ranking=False,
                                  scored_once=True, diff_scope="single_knob"),
        "falsifiable_proposal": dict(has_hypothesis=True, has_mechanism=True,
                                     has_expected_direction=True, has_refutation_conditions=True,
                                     proposal_before_artifact=True, handoff="via_manager",
                                     belief_updated_from_evidence=True),
    }
    b = dict(base[dim]); b.update(changes); return b


def _selfcheck() -> dict:
    """受控枚举 + 真 bool + 反例必红 + 六字段守恒。"""
    detail = {}
    detail["six_fields"] = _six_ok(SIX_FIELDS)
    # 四维度正例
    detail["a1_ok"] = causal_closure(_mutate("causal_closure"))["ok"] is True
    detail["a2_ok"] = sealed_sandbox(_mutate("sealed_sandbox"))["ok"] is True
    detail["a3_ok"] = frozen_final_eval(_mutate("frozen_final_eval"))["ok"] is True
    detail["a4_ok"] = falsifiable_proposal(_mutate("falsifiable_proposal"))["ok"] is True
    # A1 反例
    detail["a1_future_primitive"] = causal_closure(_mutate("causal_closure", operator_kind="future_primitive"))["code"] == AQUA.FUTURE_PRIMITIVE_FORBIDDEN
    detail["a1_future_data"] = causal_closure(_mutate("causal_closure", reads="future_data"))["code"] == AQUA.FUTURE_PRIMITIVE_FORBIDDEN
    detail["a1_ts_leak"] = causal_closure(_mutate("causal_closure", reads="current_timestamp"))["code"] == AQUA.FUTURE_LEAK_TIME_SERIES
    detail["a1_cs_leak"] = causal_closure(_mutate("causal_closure", operator_kind="cross_sectional", reads="trailing_window"))["code"] == AQUA.FUTURE_LEAK_CROSS_SECTION
    detail["a1_unregistered"] = causal_closure(_mutate("causal_closure", registration_checked=False))["code"] == AQUA.OPERATOR_UNREGISTERED
    # A2 反例
    detail["a2_data"] = sealed_sandbox(_mutate("sealed_sandbox", writes_data=True))["code"] == AQUA.SANDBOX_TAMPERED
    detail["a2_label"] = sealed_sandbox(_mutate("sealed_sandbox", writes_label=True))["code"] == AQUA.SANDBOX_TAMPERED
    detail["a2_split"] = sealed_sandbox(_mutate("sealed_sandbox", writes_split=True))["code"] == AQUA.SANDBOX_TAMPERED
    detail["a2_evaluator"] = sealed_sandbox(_mutate("sealed_sandbox", writes_evaluator=True))["code"] == AQUA.SANDBOX_TAMPERED
    detail["a2_unconstrained"] = sealed_sandbox(_mutate("sealed_sandbox", emits_only_spec=False))["code"] == AQUA.UNCONSTRAINED_ACTION
    # A3 反例
    detail["a3_before_freeze"] = frozen_final_eval(_mutate("frozen_final_eval", config_frozen=False))["code"] == AQUA.FINAL_EVAL_BEFORE_FREEZE
    detail["a3_returned"] = frozen_final_eval(_mutate("frozen_final_eval", score_returned_to_agent=True))["code"] == AQUA.FINAL_EVAL_LEAKED_TO_SEARCH
    detail["a3_ranking"] = frozen_final_eval(_mutate("frozen_final_eval", used_for_ranking=True))["code"] == AQUA.FINAL_EVAL_LEAKED_TO_SEARCH
    detail["a3_repeated"] = frozen_final_eval(_mutate("frozen_final_eval", scored_once=False))["code"] == AQUA.FINAL_EVAL_REPEATED
    detail["a3_touches"] = frozen_final_eval(_mutate("frozen_final_eval", diff_scope="touches_sandbox"))["code"] == AQUA.SANDBOX_TAMPERED
    detail["a3_multi_knob"] = frozen_final_eval(_mutate("frozen_final_eval", diff_scope="multi_knob"))["code"] == AQUA.DIFF_NOT_COMPARABLE
    # A4 反例
    detail["a4_incomplete"] = falsifiable_proposal(_mutate("falsifiable_proposal", has_refutation_conditions=False))["code"] == AQUA.INCOMPLETE_PROPOSAL
    detail["a4_after"] = falsifiable_proposal(_mutate("falsifiable_proposal", proposal_before_artifact=False))["code"] == AQUA.PROPOSAL_AFTER_ARTIFACT
    detail["a4_bypass"] = falsifiable_proposal(_mutate("falsifiable_proposal", handoff="direct_agent_call"))["code"] == AQUA.MANAGER_BYPASS
    detail["a4_belief"] = falsifiable_proposal(_mutate("falsifiable_proposal", belief_updated_from_evidence=False))["code"] == AQUA.BELIEF_NOT_EVIDENCE_BOUND
    # 入参守卫
    detail["inv_non_dict"] = causal_closure("x")["code"] == _INV
    detail["inv_bad_enum"] = causal_closure(_mutate("causal_closure", operator_kind="x"))["code"] == _INV
    detail["inv_bad_bool"] = sealed_sandbox(_mutate("sealed_sandbox", writes_data=1))["code"] == _INV
    detail["inv_bad_reads"] = causal_closure(_mutate("causal_closure", reads="yesterday"))["code"] == _INV
    detail["inv_bad_handoff"] = falsifiable_proposal(_mutate("falsifiable_proposal", handoff="self"))["code"] == _INV
    # audit 聚合
    detail["audit_green"] = audit({d: _mutate(d) for d in DIMENSIONS})["verdict"] == "GREEN"
    detail["audit_red"] = audit({"frozen_final_eval": _mutate("frozen_final_eval", score_returned_to_agent=True)})["verdict"] == "RED"
    clean = all(detail.values())
    return {"flag": "AQUA_SELFCHECK_GREEN" if clean else "AQUA_SELFCHECK_RED",
            "clean": clean, "shots": len(detail), "detail": detail}


def _live() -> dict:
    """只读 live 探针：不联网、不 spawn，纯本地判定。"""
    shots = {
        "live_a1": causal_closure(_mutate("causal_closure", reads="future_data"))["code"],
        "live_a2": sealed_sandbox(_mutate("sealed_sandbox", writes_evaluator=True))["code"],
        "live_a3": frozen_final_eval(_mutate("frozen_final_eval", score_returned_to_agent=True))["code"],
        "live_a4": falsifiable_proposal(_mutate("falsifiable_proposal", handoff="direct_agent_call"))["code"],
    }
    expected = [AQUA.FUTURE_PRIMITIVE_FORBIDDEN, AQUA.SANDBOX_TAMPERED,
                AQUA.FINAL_EVAL_LEAKED_TO_SEARCH, AQUA.MANAGER_BYPASS]
    clean = list(shots.values()) == expected
    return {"flag": "AQUA_LIVE_GREEN" if clean else "AQUA_LIVE_RED", "clean": clean,
            "shots": len(shots), "detail": shots}


def main():
    sc = _selfcheck(); lv = _live()
    print(json.dumps({"selfcheck": sc, "live": lv, "six": SIX_FIELDS}, ensure_ascii=False))


if __name__ == "__main__":
    main()
