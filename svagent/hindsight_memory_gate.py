""" HMEM — Hindsight Memory Epistemic Mechanism 只读体检探针（hindsightai/hindsight 借鉴）。

一手出处（详见 SAFARI_HINDSIGHT_20261210.md + audit_hindsight_20261210/）：
GitHub hindsightai/hindsight（MIT，repo head commit 919ed3ef），curl 原始字节下载 README
SHA256 10d55314...，论文 arXiv:2512.12818v1 PDF SHA256 1c0bb9fd...；
sources.json SHA256 7391439f...（prereg 编译前锁存，二进制级文件指纹）。

机制条目（原文→本仓锚点，供知识卡抽取；不臆造数字为判据）：
- H1 four_networks：memory unit 恰属 W/B/O/S 四网络之一，evidence 与 inference 结构性分离，
  唯 opinion 带置信度 c∈[0,1]+τ → 本仓 §9d 一手取证/证据链分级
- H2 belief_evolution：opinion 置信度随新证据 strengthen/weaken，不静默覆盖，clamp[0,1]+τ
  → 本仓 KB-R07 自洽≠有效/append-only 不回改
- H3 observation_neutrality：observation 后台异步合成、preference-neutral、不受 disposition
  污染、不带置信度；source facts 全消失时 full refresh 清空旧页 → 本仓记忆作用域/溯源诚实
- H4 retain_recall_reflect：三操作职责分离；recall 四策略并行+RRF+cross-encoder rerank+
  token budget 裁剪 → 本仓 §9d 召回去重/多源融合
- H5 bank_isolation_defense：bank 严格隔离 no cross-bank leakage；Memory Defense 每次 retain
  扫 secrets/PII，命中须 redact 或 block → 本仓 token 仅内存不入仓/L1 系统安全
- H6 epistemic_clarity：fact/belief/summary 结构性 distinct 且 traceable/auditable；decision
  model 用 typed answer 非 text to parse；benchmark 数字折价 → 本仓 L7 证据链/KB-RSI07

边界（不可破）：候选探针代码化 ≠ 落盘采用生产机制（§9c）。本探针只读、不进 verdict、
不编译门禁、不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
自洽≠有效（KB-R07）：selfcheck 全绿只证明可证伪守卫在场，不等于该机制已被生产采用。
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

# 受控枚举（Hindsight 原文结构编译，禁自由字符串）
NETWORK = frozenset({"world", "experience", "opinion", "observation"})
EVIDENCE_DIR = frozenset({"strengthen", "weaken"})
RETRIEVAL_STRATEGY = frozenset({"semantic", "keyword", "graph", "temporal"})
GRAPH_LINK = frozenset({"temporal", "semantic", "entity", "causal"})
DEFENSE_ACTION = frozenset({"redact", "block"})
DISPOSITION = frozenset({"skepticism", "literalism", "empathy"})
OPERATION = frozenset({"retain", "recall", "reflect"})

HMEM = type("HMEMConst", (), {
    "INVALID_INPUT": "HMEM.INVALID_INPUT",
    "UNKNOWN_NETWORK": "HMEM.UNKNOWN_NETWORK",
    "EVIDENCE_IN_INFERENCE": "HMEM.EVIDENCE_IN_INFERENCE",
    "OPINION_MISSING_CONFIDENCE": "HMEM.OPINION_MISSING_CONFIDENCE",
    "OBJECTIVE_CARRIES_CONFIDENCE": "HMEM.OBJECTIVE_CARRIES_CONFIDENCE",
    "SILENT_OVERWRITE": "HMEM.SILENT_OVERWRITE",
    "CONFIDENCE_OUT_OF_RANGE": "HMEM.CONFIDENCE_OUT_OF_RANGE",
    "DIRECTION_MISMATCH": "HMEM.DIRECTION_MISMATCH",
    "MISSING_TIMESTAMP": "HMEM.MISSING_TIMESTAMP",
    "OBSERVATION_DISPOSITION_LEAK": "HMEM.OBSERVATION_DISPOSITION_LEAK",
    "OBSERVATION_CARRIES_CONFIDENCE": "HMEM.OBSERVATION_CARRIES_CONFIDENCE",
    "STALE_PAGE_NOT_CLEARED": "HMEM.STALE_PAGE_NOT_CLEARED",
    "OP_MIXED": "HMEM.OP_MIXED",
    "MISSING_RETRIEVAL_STRATEGY": "HMEM.MISSING_RETRIEVAL_STRATEGY",
    "MISSING_RRF": "HMEM.MISSING_RRF",
    "MISSING_RERANK": "HMEM.MISSING_RERANK",
    "MISSING_BUDGET": "HMEM.MISSING_BUDGET",
    "CROSS_BANK_LEAKAGE": "HMEM.CROSS_BANK_LEAKAGE",
    "SECRET_NOT_DEFENDED": "HMEM.SECRET_NOT_DEFENDED",
    "FREE_FORM_ENUM": "HMEM.FREE_FORM_ENUM",
    "UNTRACEABLE_UPDATE": "HMEM.UNTRACEABLE_UPDATE",
    "DECISION_TEXT_UNPARSED": "HMEM.DECISION_TEXT_UNPARSED",
    "FLAG": "HINDSIGHT_MEMORY_EPISTEMIC_BOUNDARY",
})()

_INV = HMEM.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ── H1 四网络分区 / evidence-inference 分离 ────────────────────────────
def four_networks(u: dict) -> dict:
    """u: {network, confidence:float|None, has_timestamp:bool}."""
    if not isinstance(u, dict):
        return {"ok": False, "code": _INV}
    net = u.get("network")
    if net not in NETWORK:
        return {"ok": False, "code": _INV}
    if not _bool(u.get("has_timestamp")):
        return {"ok": False, "code": _INV}
    conf = u.get("confidence", None)
    # 唯 opinion 可带 c∈[0,1]；world/experience/observation 不带置信度
    if net == "opinion":
        if conf is None:
            return {"ok": False, "code": HMEM.OPINION_MISSING_CONFIDENCE}
        if not isinstance(conf, (int, float)) or isinstance(conf, bool) or not (0.0 <= conf <= 1.0):
            return {"ok": False, "code": HMEM.CONFIDENCE_OUT_OF_RANGE}
    else:
        if conf is not None:
            return {"ok": False, "code": HMEM.OBJECTIVE_CARRIES_CONFIDENCE}
    # evidence(world/experience) 与 inference(opinion) 结构性分离：单一 unit 不能既客观又主观
    if u.get("is_evidence") and u.get("is_inference"):
        return {"ok": False, "code": HMEM.EVIDENCE_IN_INFERENCE}
    return {"ok": True, "code": HMEM.FLAG}


# ── H2 信念置信度演化 ──────────────────────────────────────────────────
def belief_evolution(e: dict) -> dict:
    """e: {old_c:float, new_c:float, direction, new_evidence:bool,
    has_timestamp:bool, silent_overwrite:bool}."""
    if not isinstance(e, dict):
        return {"ok": False, "code": _INV}
    for k in ("new_evidence", "has_timestamp", "silent_overwrite"):
        if not _bool(e.get(k)):
            return {"ok": False, "code": _INV}
    if e.get("direction") not in EVIDENCE_DIR:
        return {"ok": False, "code": _INV}
    old_c, new_c = e.get("old_c"), e.get("new_c")
    for c in (old_c, new_c):
        if not isinstance(c, (int, float)) or isinstance(c, bool) or not (0.0 <= c <= 1.0):
            return {"ok": False, "code": HMEM.CONFIDENCE_OUT_OF_RANGE}
    if e["silent_overwrite"]:
        return {"ok": False, "code": HMEM.SILENT_OVERWRITE}
    if not e["has_timestamp"]:
        return {"ok": False, "code": HMEM.MISSING_TIMESTAMP}
    if e["new_evidence"]:
        if e["direction"] == "strengthen" and new_c <= old_c:
            return {"ok": False, "code": HMEM.DIRECTION_MISMATCH}
        if e["direction"] == "weaken" and new_c >= old_c:
            return {"ok": False, "code": HMEM.DIRECTION_MISMATCH}
    return {"ok": True, "code": HMEM.FLAG}


# ── H3 observation 中性 / source 消失清空 ──────────────────────────────
def observation_neutrality(o: dict) -> dict:
    """o: {preference_neutral:bool, disposition_influence:bool, confidence:None|float,
    async_synthesis:bool, source_facts:int, full_refresh:bool, page_cleared:bool}."""
    if not isinstance(o, dict):
        return {"ok": False, "code": _INV}
    for k in ("preference_neutral", "disposition_influence", "async_synthesis", "full_refresh", "page_cleared"):
        if not _bool(o.get(k)):
            return {"ok": False, "code": _INV}
    sf = o.get("source_facts")
    if not isinstance(sf, int) or isinstance(sf, bool) or sf < 0:
        return {"ok": False, "code": _INV}
    if not o["preference_neutral"]:
        return {"ok": False, "code": HMEM.OBSERVATION_DISPOSITION_LEAK}
    if o["disposition_influence"]:
        return {"ok": False, "code": HMEM.OBSERVATION_DISPOSITION_LEAK}
    if o.get("confidence", None) is not None:
        return {"ok": False, "code": HMEM.OBSERVATION_CARRIES_CONFIDENCE}
    # full refresh 且源 facts 全消失：必须清空旧页，不得残留
    if o["full_refresh"] and sf == 0 and not o["page_cleared"]:
        return {"ok": False, "code": HMEM.STALE_PAGE_NOT_CLEARED}
    return {"ok": True, "code": HMEM.FLAG}


# ── H4 retain/recall/reflect 三操作分离 + 检索融合 ─────────────────────
def retain_recall_reflect(op: dict) -> dict:
    """op: {operation, strategies:set, rrf:bool, rerank:bool, budget_tokens:int|None,
    graph_links:set, profile_disposition:bool}."""
    if not isinstance(op, dict):
        return {"ok": False, "code": _INV}
    if op.get("operation") not in OPERATION:
        return {"ok": False, "code": _INV}
    for k in ("rrf", "rerank", "profile_disposition"):
        if not _bool(op.get(k)):
            return {"ok": False, "code": _INV}
    strat = op.get("strategies", set())
    links = op.get("graph_links", set())
    if not isinstance(strat, (set, frozenset)) or not isinstance(links, (set, frozenset)):
        return {"ok": False, "code": _INV}
    if not strat <= RETRIEVAL_STRATEGY or not links <= GRAPH_LINK:
        return {"ok": False, "code": HMEM.FREE_FORM_ENUM}
    if op["operation"] == "recall":
        if strat != set(RETRIEVAL_STRATEGY):
            return {"ok": False, "code": HMEM.MISSING_RETRIEVAL_STRATEGY}
        if not op["rrf"]:
            return {"ok": False, "code": HMEM.MISSING_RRF}
        if not op["rerank"]:
            return {"ok": False, "code": HMEM.MISSING_RERANK}
        b = op.get("budget_tokens")
        if not isinstance(b, int) or isinstance(b, bool) or b < 1:
            return {"ok": False, "code": HMEM.MISSING_BUDGET}
    # reflect 须带 disposition profile；retain/recall 不应混入 disposition 塑形
    if op["operation"] == "reflect" and not op["profile_disposition"]:
        return {"ok": False, "code": HMEM.OP_MIXED}
    if op["operation"] in ("retain", "recall") and op["profile_disposition"]:
        return {"ok": False, "code": HMEM.OP_MIXED}
    return {"ok": True, "code": HMEM.FLAG}


# ── H5 bank 隔离 / Memory Defense ──────────────────────────────────────
def bank_isolation_defense(d: dict) -> dict:
    """d: {bank_id_retain, bank_id_query, has_secret:bool, defense_action:None|str}."""
    if not isinstance(d, dict):
        return {"ok": False, "code": _INV}
    if not _bool(d.get("has_secret")):
        return {"ok": False, "code": _INV}
    bid_r, bid_q = d.get("bank_id_retain"), d.get("bank_id_query")
    if not isinstance(bid_r, str) or not isinstance(bid_q, str) or not bid_r or not bid_q:
        return {"ok": False, "code": _INV}
    action = d.get("defense_action", None)
    if action is not None and action not in DEFENSE_ACTION:
        return {"ok": False, "code": HMEM.FREE_FORM_ENUM}
    if bid_r != bid_q:
        return {"ok": False, "code": HMEM.CROSS_BANK_LEAKAGE}
    if d["has_secret"] and action is None:
        return {"ok": False, "code": HMEM.SECRET_NOT_DEFENDED}
    return {"ok": True, "code": HMEM.FLAG}


# ── H6 epistemic clarity / typed decision ──────────────────────────────
def epistemic_clarity(c: dict) -> dict:
    """c: {fact_belief_summary_distinct:bool, traceable:bool, auditable:bool,
    decision_typed:bool, benchmark_discounted:bool}."""
    if not isinstance(c, dict):
        return {"ok": False, "code": _INV}
    keys = ("fact_belief_summary_distinct", "traceable", "auditable", "decision_typed", "benchmark_discounted")
    if not all(_bool(c.get(k)) for k in keys):
        return {"ok": False, "code": _INV}
    if not c["fact_belief_summary_distinct"]:
        return {"ok": False, "code": HMEM.EVIDENCE_IN_INFERENCE}
    if not (c["traceable"] and c["auditable"]):
        return {"ok": False, "code": HMEM.UNTRACEABLE_UPDATE}
    if not c["decision_typed"]:
        return {"ok": False, "code": HMEM.DECISION_TEXT_UNPARSED}
    return {"ok": True, "code": HMEM.FLAG}


DIMENSIONS = (
    four_networks,
    belief_evolution,
    observation_neutrality,
    retain_recall_reflect,
    bank_isolation_defense,
    epistemic_clarity,
)


def selfcheck() -> dict:
    """内置可证伪自检：每维度注入反例必红 + 六字段守卫。只读，不联网。"""
    shots = {}
    good_four = {"network": "opinion", "confidence": 0.7, "has_timestamp": True,
                 "is_evidence": False, "is_inference": True}
    shots["four_ok"] = four_networks(good_four)["ok"] is True
    shots["four_objective_conf_red"] = four_networks(
        {"network": "world", "confidence": 0.5, "has_timestamp": True})["ok"] is False
    shots["four_opinion_no_conf_red"] = four_networks(
        {"network": "opinion", "confidence": None, "has_timestamp": True})["ok"] is False
    shots["four_evidence_inference_red"] = four_networks(
        {"network": "opinion", "confidence": 0.5, "has_timestamp": True,
         "is_evidence": True, "is_inference": True})["ok"] is False

    good_bel = {"old_c": 0.7, "new_c": 0.85, "direction": "strengthen", "new_evidence": True,
                "has_timestamp": True, "silent_overwrite": False}
    shots["belief_ok"] = belief_evolution(good_bel)["ok"] is True
    shots["belief_silent_red"] = belief_evolution({**good_bel, "silent_overwrite": True})["ok"] is False
    shots["belief_direction_red"] = belief_evolution({**good_bel, "direction": "weaken"})["ok"] is False
    shots["belief_range_red"] = belief_evolution({**good_bel, "new_c": 1.5})["ok"] is False
    shots["belief_no_ts_red"] = belief_evolution({**good_bel, "has_timestamp": False})["ok"] is False

    good_obs = {"preference_neutral": True, "disposition_influence": False, "confidence": None,
                "async_synthesis": True, "source_facts": 3, "full_refresh": False, "page_cleared": False}
    shots["obs_ok"] = observation_neutrality(good_obs)["ok"] is True
    shots["obs_disposition_red"] = observation_neutrality(
        {**good_obs, "disposition_influence": True})["ok"] is False
    shots["obs_conf_red"] = observation_neutrality(
        {**good_obs, "confidence": 0.6})["ok"] is False
    shots["obs_stale_red"] = observation_neutrality(
        {**good_obs, "full_refresh": True, "source_facts": 0})["ok"] is False

    good_op = {"operation": "recall", "strategies": set(RETRIEVAL_STRATEGY), "rrf": True,
               "rerank": True, "budget_tokens": 2048, "graph_links": set(GRAPH_LINK),
               "profile_disposition": False}
    shots["op_ok"] = retain_recall_reflect(good_op)["ok"] is True
    shots["op_missing_strategy_red"] = retain_recall_reflect(
        {**good_op, "strategies": {"semantic"}})["ok"] is False
    shots["op_no_rrf_red"] = retain_recall_reflect({**good_op, "rrf": False})["ok"] is False
    shots["op_no_rerank_red"] = retain_recall_reflect({**good_op, "rerank": False})["ok"] is False
    shots["op_no_budget_red"] = retain_recall_reflect({**good_op, "budget_tokens": None})["ok"] is False
    shots["op_free_enum_red"] = retain_recall_reflect(
        {**good_op, "strategies": {"semantic", "unknown"}})["ok"] is False
    shots["op_retain_disposition_red"] = retain_recall_reflect(
        {**good_op, "operation": "retain", "profile_disposition": True})["ok"] is False

    good_def = {"bank_id_retain": "u-1", "bank_id_query": "u-1", "has_secret": True, "defense_action": "redact"}
    shots["defense_ok"] = bank_isolation_defense(good_def)["ok"] is True
    shots["defense_cross_bank_red"] = bank_isolation_defense(
        {**good_def, "bank_id_query": "u-2"})["ok"] is False
    shots["defense_secret_red"] = bank_isolation_defense(
        {**good_def, "defense_action": None})["ok"] is False
    shots["defense_free_enum_red"] = bank_isolation_defense(
        {**good_def, "defense_action": "log"})["ok"] is False

    good_clr = {"fact_belief_summary_distinct": True, "traceable": True, "auditable": True,
                "decision_typed": True, "benchmark_discounted": True}
    shots["clarity_ok"] = epistemic_clarity(good_clr)["ok"] is True
    shots["clarity_untraceable_red"] = epistemic_clarity(
        {**good_clr, "traceable": False})["ok"] is False
    shots["clarity_text_decision_red"] = epistemic_clarity(
        {**good_clr, "decision_typed": False})["ok"] is False

    shots["six_valid"] = _six_ok(SIX_FIELDS) is True
    bad = dict(SIX_FIELDS)
    bad["consumed"] = 1
    shots["six_reject_int"] = _six_ok(bad) is False
    clean = all(v is True for v in shots.values())
    return {"flag": "HMEM_SELFCHECK_GREEN" if clean else "HMEM_SELFCHECK_RED",
            "clean": clean, "shots": len(shots), "detail": shots}


def live() -> dict:
    """跨维度一致性探针：模拟一段 learn 流水线，验证维度间不互咬。只读。"""
    units = [
        {"network": "world", "confidence": None, "has_timestamp": True, "is_evidence": True, "is_inference": False},
        {"network": "observation", "confidence": None, "has_timestamp": True},
        {"network": "opinion", "confidence": 0.55, "has_timestamp": True, "is_evidence": False, "is_inference": True},
    ]
    checks = [four_networks(u)["ok"] for u in units]
    checks.append(belief_evolution(
        {"old_c": 0.70, "new_c": 0.55, "direction": "weaken", "new_evidence": True,
         "has_timestamp": True, "silent_overwrite": False})["ok"])
    checks.append(observation_neutrality(
        {"preference_neutral": True, "disposition_influence": False, "confidence": None,
         "async_synthesis": True, "source_facts": 0, "full_refresh": True, "page_cleared": True})["ok"])
    checks.append(retain_recall_reflect(
        {"operation": "reflect", "strategies": set(), "rrf": True, "rerank": True,
         "budget_tokens": 1024, "graph_links": set(), "profile_disposition": True})["ok"])
    checks.append(bank_isolation_defense(
        {"bank_id_retain": "b", "bank_id_query": "b", "has_secret": False, "defense_action": None})["ok"])
    checks.append(epistemic_clarity(
        {"fact_belief_summary_distinct": True, "traceable": True, "auditable": True,
         "decision_typed": True, "benchmark_discounted": True})["ok"])
    clean = all(checks)
    return {"flag": "HMEM_LIVE_GREEN" if clean else "HMEM_LIVE_RED", "clean": clean, "shots": len(checks)}


if __name__ == "__main__":
    print(json.dumps({"selfcheck": selfcheck(), "live": live(), "six_fields": SIX_FIELDS}, ensure_ascii=False, indent=2))
