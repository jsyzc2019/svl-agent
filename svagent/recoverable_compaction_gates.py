# -*- coding: utf-8 -*-
"""§4S838 可恢复压缩与缺口触发机制门（FishWoWaterA 万字长文深研借鉴）。

一手源与分析前锁：audit_context_compaction_20261228/prereg.json（SHA256 见旁车）、
audit_context_compaction_20261228/anchors.json（29 条逐字唯一锚点，全部 count=1）。
一手文章：《Context Engineering：从拆解 Codex 与 Claude Code Compaction 讲起》
（https://x.com/i/article/2137101490087149568，经 https://x.com/FishWoWaterA/status/2137102686830899375 发布）。
并交叉核验 openai/codex@bf070786 的 compact_token_budget.rs / compact prompt /
summary_prefix.md 与 badlogic/pi-mono 的 compaction.md 一手源码。

严格去重（不重造既有只读探针）：
  - governance_compaction_integrity_probe：只判约束钉住的结构诚实，不实现分层选择器；
  - context_collapse_guard / incremental_context_merge_gate：只判不整块重写与条目稳定；
  - prefix_recovery_boundary / decision_critical_memory_probe / no_replay_recovery：
    分别只判前缀连续命中、决策关键记忆、检查点续跑。
  本模块补的是文章核心主张的真实空白：**索引 + 触发 + 检索**可执行闭环。

五个确定性纯函数门（stdlib-only，不联网、不写盘、不 spawn）：
  1. tiered_compaction_selector —— 按成本分级（清理旧工具结果→复用会话笔记→结构化摘要），
     三次连续失败熔断，并显式校验 cache-safe 前缀稳定；
  2. handoff_summary_contract —— 固定栏目交接摘要，用户约束原文不摘要原样写回，
     强制显式标注“本次省略了什么及其地址”；
  3. build_pointer_index / lookup_by_id / literal_search / retrieve_with_budget ——
     稳定 window/item ID、字面区分大小写搜索（无 embedding）、先索引后片段、检索预算；
  4. gap_triggered_action_gate —— 关键动作前四步（识别缺口→逐项检索 notes/history/env→
     冲突核对以环境为准→决定行动/确认用户/可逆动作），只绑定高代价触发时机；
  5. compaction_quality_metrics / portable_record_split —— 五项评估指标与
     模型无关基础记录 / 厂商派生数据分层。

边界：只读纯函数，不进判定链、不自动采纳、不消费配额、不自封 L3/L5；终局裁定权归用户。
"""
from __future__ import annotations

from collections import Counter
import hashlib
import json

EXPECTED_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 对应 pi 一手 Compaction Summary Format + 文章 §3.3「信息缺口应当显式标注」
HANDOFF_SECTIONS = (
    "Goal",
    "Constraints & Preferences",
    "Progress",
    "Key Decisions",
    "Next Steps",
    "Critical Context",
    "Omitted & Pointers",
)

TIER_OBSERVATION_MASKING = "observation_masking"
TIER_REUSE_SESSION_NOTES = "reuse_session_notes"
TIER_STRUCTURED_HANDOFF = "structured_handoff_summary"
TIER_CIRCUIT_OPEN = "circuit_open"

MAX_CONSECUTIVE_FAILURES = 3
# 文章 §3.3：绑定高代价时机，不每一步都询问模型
GAP_TRIGGER_TIMINGS = frozenset({
    "window_replaced",
    "irreversible_action",
    "overturning_prior_decision",
    "same_error_second_time",
    "missing_live_input",
})
RETRIEVAL_ORDER = ("notes", "history", "environment")
DEFAULT_RETRIEVAL_BUDGET = 3
# 对应 pi 一手实现：Tool results are truncated to 2000 characters during serialization
DEFAULT_TOOL_RESULT_TRUNCATE_CHARS = 2000


def _boundary() -> dict:
    return dict(EXPECTED_SIX)


def _non_adopt() -> dict:
    return {"auto_accepted": False, "auto_adopt_allowed": False, **_boundary()}


def _sha16(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()[:16]


def _estimate_tokens(text: str) -> int:
    """确定性保守估算：ASCII 4 字符≈1 token，CJK 1 字符≈1 token（仅用于纯函数对照）。"""
    if not text:
        return 0
    cjk = sum(1 for c in text if "\u4e00" <= c <= "\u9fff")
    other = len(text) - cjk
    return cjk + (other + 3) // 4


def _item_tokens(item: dict) -> int:
    if isinstance(item.get("tokens"), int) and item["tokens"] >= 0:
        return item["tokens"]
    return _estimate_tokens(json.dumps(item, ensure_ascii=False, sort_keys=True))


# ---------------------------------------------------------------------------
# M1 分层压缩成本选择器（tiered compaction + circuit breaker + cache-safe）
# ---------------------------------------------------------------------------
def tiered_compaction_selector(
    *,
    context_items: list[dict],
    budget: int,
    recent_observation_keep: int = 2,
    session_notes_available: bool = False,
    session_notes_tokens: int = 0,
    consecutive_failures: int = 0,
    prefix_unchanged: bool = True,
) -> dict:
    """按成本递增选择压缩层；能通过低成本处理解决时不调用模型。

    context_items 每项：{"id", "kind": "observation"|"user"|"assistant"|"tool_def"|
    "system"|"note", "tokens": int, "pinned": bool, "age": int}
    """
    if budget <= 0:
        raise ValueError("budget must be positive")
    if consecutive_failures >= MAX_CONSECUTIVE_FAILURES:
        return {
            "tier": TIER_CIRCUIT_OPEN,
            "action": "STOP_AND_REPORT",
            "reason": "consecutive_compaction_failures_reached_limit",
            "consecutive_failures": consecutive_failures,
            "limit": MAX_CONSECUTIVE_FAILURES,
            "cache_prefix_preserved": bool(prefix_unchanged),
            "estimated_tokens_after": None,
            **_non_adopt(),
        }

    total = sum(_item_tokens(i) for i in context_items)
    pinned_tokens = sum(_item_tokens(i) for i in context_items if i.get("pinned"))
    if total <= budget:
        return {
            "tier": "none",
            "action": "NO_COMPACTION_NEEDED",
            "reason": "within_budget",
            "estimated_tokens_after": total,
            "cache_prefix_preserved": bool(prefix_unchanged),
            **_non_adopt(),
        }

    observations = [i for i in context_items if i.get("kind") == "observation"]
    # 从后向前保留最近若干条 observation，其余用占位符替换且保留调用记录
    keep_ids = {i["id"] for i in observations[-recent_observation_keep:]}
    masked = [i for i in observations if i["id"] not in keep_ids and not i.get("pinned")]
    masked_ids = [i["id"] for i in masked]
    after_mask = total - sum(_item_tokens(i) for i in masked) + len(masked) * 12
    if after_mask <= budget:
        return {
            "tier": TIER_OBSERVATION_MASKING,
            "action": "MASK_OLD_OBSERVATIONS",
            "masked_ids": masked_ids,
            "kept_observation_ids": sorted(keep_ids),
            "estimated_tokens_after": after_mask,
            "cache_prefix_preserved": bool(prefix_unchanged),
            "model_invocation_avoided": True,
            **_non_adopt(),
        }

    # 第二层：复用已有会话笔记替换较早历史（几乎不产生等待）
    after_notes = pinned_tokens + session_notes_tokens + sum(
        _item_tokens(i) for i in context_items
        if i.get("kind") in ("system", "tool_def", "user") and not i.get("pinned")
    )
    if session_notes_available and after_notes <= budget:
        return {
            "tier": TIER_REUSE_SESSION_NOTES,
            "action": "REPLACE_EARLY_HISTORY_WITH_SESSION_NOTES",
            "session_notes_tokens": session_notes_tokens,
            "estimated_tokens_after": after_notes,
            "cache_prefix_preserved": bool(prefix_unchanged),
            "model_invocation_avoided": True,
            **_non_adopt(),
        }

    return {
        "tier": TIER_STRUCTURED_HANDOFF,
        "action": "GENERATE_STRUCTURED_HANDOFF_SUMMARY",
        "estimated_tokens_after": pinned_tokens + session_notes_tokens,
        "cache_prefix_preserved": bool(prefix_unchanged),
        "cache_safe_append_required": bool(prefix_unchanged),
        "model_invocation_avoided": False,
        **_non_adopt(),
    }


# ---------------------------------------------------------------------------
# M2 交接摘要契约（用户约束原文不摘要 + 省略显式标注 + 指针）
# ---------------------------------------------------------------------------
def handoff_summary_contract(
    *,
    goal: str,
    constraints: list[str],
    progress: list[str],
    decisions: list[dict],
    next_steps: list[str],
    critical_context: list[str],
    omitted: list[dict],
    user_messages_verbatim: list[str],
    user_message_budget: int = 20000,
) -> dict:
    """构造并校验交接摘要；违反契约一律 fail-closed，不放宽判据。

    omitted 每项：{"item": str, "pointer": str}
    decisions 每项：{"decision": str, "reason": str, "pointer": str|None}
    """
    violations = []
    if not goal.strip():
        violations.append("missing_goal")
    if not constraints:
        violations.append("missing_user_constraints")
    if not omitted:
        violations.append("missing_explicit_omissions")
    for idx, o in enumerate(omitted):
        if not str(o.get("item", "")).strip() or not str(o.get("pointer", "")).strip():
            violations.append(f"omission_{idx}_without_pointer")
    for idx, d in enumerate(decisions):
        if not str(d.get("reason", "")).strip():
            violations.append(f"decision_{idx}_without_reason")

    verbatim_kept = []
    used = 0
    for msg in user_messages_verbatim:
        cost = _estimate_tokens(msg)
        if used + cost <= user_message_budget:
            verbatim_kept.append(msg)
            used += cost
        else:
            violations.append("user_message_budget_exceeded")
            break

    parts = [f"## {HANDOFF_SECTIONS[0]}", goal.strip(), ""]
    parts += [f"## {HANDOFF_SECTIONS[1]}"]
    parts += [f"- {c}" for c in constraints]
    parts += ["", f"## {HANDOFF_SECTIONS[2]}"]
    parts += [f"- {p}" for p in progress] or ["- (none)"]
    parts += ["", f"## {HANDOFF_SECTIONS[3]}"]
    parts += [f"- {d.get('decision','')} | reason: {d.get('reason','')} | pointer: {d.get('pointer','none')}"
              for d in decisions] or ["- (none)"]
    parts += ["", f"## {HANDOFF_SECTIONS[4]}"]
    parts += [f"- {s}" for s in next_steps] or ["- (none)"]
    parts += ["", f"## {HANDOFF_SECTIONS[5]}"]
    parts += [f"- {c}" for c in critical_context] or ["- (none)"]
    parts += ["", f"## {HANDOFF_SECTIONS[6]}"]
    parts += [f"- OMITTED: {o.get('item','')} -> {o.get('pointer','')}" for o in omitted]
    text = "\n".join(parts) + "\n"

    # 约束原文逐字回写校验：不接受被摘要改写后的约束
    for c in constraints:
        if c not in text:
            violations.append("constraint_not_verbatim")

    return {
        "valid": not violations,
        "violations": violations,
        "sections": list(HANDOFF_SECTIONS),
        "summary": text,
        "summary_sha256": hashlib.sha256(text.encode("utf-8")).hexdigest(),
        "constraints_verbatim": list(constraints),
        "user_messages_verbatim_kept": verbatim_kept,
        "user_messages_verbatim_tokens": used,
        "omission_count": len(omitted),
        **_non_adopt(),
    }


# ---------------------------------------------------------------------------
# M3 可恢复指针索引（稳定 ID + 字面搜索 + 先索引后片段 + 检索预算）
# ---------------------------------------------------------------------------
def _entry_key(entry: dict) -> str:
    return f"{entry['window_id']}:{entry['item_id']}"


def build_pointer_index(entries: list[dict]) -> dict:
    """构建 append-only 轨迹的可恢复索引；键为稳定 (window_id, item_id)。"""
    by_key = {}
    for e in entries:
        k = _entry_key(e)
        if k in by_key:
            raise ValueError(f"duplicate stable pointer: {k}")
        by_key[k] = dict(e)
    return {
        "schema": "recoverable-pointer-index/v1",
        "count": len(by_key),
        "keys": sorted(by_key),
        "by_key": by_key,
    }


def lookup_by_id(index: dict, window_id: str, item_id: str) -> dict:
    """按稳定 ID 直接取回原文片段；有地址时优先于搜索。"""
    key = f"{window_id}:{item_id}"
    entry = index.get("by_key", {}).get(key)
    if entry is None:
        return {"found": False, "pointer": key, "reason": "pointer_not_found", **_non_adopt()}
    return {"found": True, "pointer": key, "entry": entry,
            "retrieval_cost_tokens": _item_tokens(entry), **_non_adopt()}


def literal_search(
    index: dict,
    needle: str,
    *,
    budget: int = DEFAULT_RETRIEVAL_BUDGET,
    role: str | None = None,
) -> dict:
    """区分大小写字面子串检索（对应 Codex search_contents，无 embedding）。"""
    if not needle:
        raise ValueError("needle must be non-empty")
    if budget <= 0:
        raise ValueError("budget must be positive")
    hits = []
    for key in index.get("keys", []):
        e = index["by_key"][key]
        if role and e.get("role") != role:
            continue
        text = e.get("text", "")
        if needle in text:
            pos = text.find(needle)
            snippet = text[max(0, pos - 60):pos + len(needle) + 120]
            hits.append({"pointer": key, "snippet": snippet,
                         "retrieval_cost_tokens": _estimate_tokens(snippet)})
    capped = hits[:budget]
    return {
        "needle": needle,
        "case_sensitive": True,
        "embedding_used": False,
        "total_hits": len(hits),
        "returned_hits": capped,
        "truncated": len(hits) > budget,
        "retrieval_cost_tokens": sum(h["retrieval_cost_tokens"] for h in capped),
        **_non_adopt(),
    }


def notes_with_addresses(notes: list[dict]) -> dict:
    """笔记须兼具摘要与索引两项功能：每条重要结论带 window_id 与 item_id。"""
    valid = []
    missing = []
    for idx, n in enumerate(notes):
        if str(n.get("window_id", "")).strip() and str(n.get("item_id", "")).strip():
            valid.append(n)
        else:
            missing.append(idx)
    return {
        "valid": not missing,
        "addressed_count": len(valid),
        "missing_address_indices": missing,
        "pointer_rule": "every_note_carries_window_id_and_item_id",
        **_non_adopt(),
    }


def retrieve_with_budget(
    index: dict,
    *,
    pointers: list[tuple[str, str]] | None = None,
    needles: list[str] | None = None,
    token_budget: int = 2000,
    max_fragments: int = DEFAULT_RETRIEVAL_BUDGET,
) -> dict:
    """先按地址读取、无地址再字面搜索；严格受 token 与片段预算约束，不静默超额。"""
    if token_budget <= 0 or max_fragments <= 0:
        raise ValueError("budgets must be positive")
    fragments = []
    spent = 0
    blocked = []
    for w, i in (pointers or []):
        r = lookup_by_id(index, w, i)
        if not r["found"]:
            blocked.append({"pointer": r["pointer"], "reason": "pointer_not_found"})
            continue
        cost = r["retrieval_cost_tokens"]
        if len(fragments) >= max_fragments or spent + cost > token_budget:
            blocked.append({"pointer": r["pointer"], "reason": "retrieval_budget_exceeded"})
            continue
        fragments.append({"source": "by_id", "pointer": r["pointer"], "entry": r["entry"],
                          "retrieval_cost_tokens": cost})
        spent += cost
    for needle in (needles or []):
        r = literal_search(index, needle, budget=max_fragments)
        for h in r["returned_hits"]:
            cost = h["retrieval_cost_tokens"]
            if len(fragments) >= max_fragments or spent + cost > token_budget:
                blocked.append({"needle": needle, "pointer": h["pointer"],
                                "reason": "retrieval_budget_exceeded"})
                continue
            fragments.append({"source": "literal_search", "needle": needle,
                              "pointer": h["pointer"], "snippet": h["snippet"],
                              "retrieval_cost_tokens": cost})
            spent += cost
    return {
        "order": ["by_id", "literal_search"],
        "fragments": fragments,
        "blocked": blocked,
        "token_budget": token_budget,
        "tokens_spent": spent,
        "within_budget": True,
        **_non_adopt(),
    }


# ---------------------------------------------------------------------------
# M4 信息缺口触发的关键动作门（gap detection → retrieve → verify env → act）
# ---------------------------------------------------------------------------
def gap_triggered_action_gate(
    *,
    trigger: str,
    required_facts: list[dict],
    context_known: set[str] | list[str],
    notes: list[dict],
    history_index: dict,
    environment: dict,
    retrieval_budget: int = DEFAULT_RETRIEVAL_BUDGET,
    reversible: bool = False,
    user_confirmed: bool = False,
) -> dict:
    """关键动作前的四步门；容量与完备性解耦，真实环境优先于历史记录。

    required_facts 每项：{"fact_id", "needle", "env_key", "pointer": (w,i)|None}
    context_known：当前窗口已有依据的 fact_id 集合。
    """
    if trigger not in GAP_TRIGGER_TIMINGS:
        return {
            "status": "NO_GAP_CHECK_TRIGGER",
            "reason": "trigger_not_high_cost_timing",
            "trigger": trigger,
            "allowed_timings": sorted(GAP_TRIGGER_TIMINGS),
            **_non_adopt(),
        }
    known = set(context_known)
    steps = []
    gaps = [f for f in required_facts if f["fact_id"] not in known]
    steps.append({"step": "gap_detection", "gaps": [f["fact_id"] for f in gaps]})

    retrieved = {}
    conflicts = []
    remaining = []
    for fact in required_facts:
        fid = fact["fact_id"]
        if fid in known:
            retrieved[fid] = {"source": "context", "value": True}
            continue
        found = None
        # 逐项检索：notes → history → environment
        ptr = fact.get("pointer")
        note_hit = next((n for n in notes if n.get("fact_id") == fid and ptr
                         and n.get("window_id") == ptr[0] and n.get("item_id") == ptr[1]), None)
        if note_hit is not None:
            found = {"source": "notes", "value": note_hit.get("value"), "pointer": ptr}
        elif ptr is not None:
            r = lookup_by_id(history_index, ptr[0], ptr[1])
            if r["found"]:
                found = {"source": "history", "value": r["entry"].get("text"), "pointer": ptr}
        elif fact.get("needle"):
            r = literal_search(history_index, fact["needle"], budget=1)
            if r["returned_hits"]:
                found = {"source": "history", "value": r["returned_hits"][0]["snippet"],
                         "pointer": r["returned_hits"][0]["pointer"]}
        if found is None and fact.get("env_key") in environment:
            found = {"source": "environment", "value": environment[fact["env_key"]]}
        # 冲突核对：真实环境优先于历史记录
        env_key = fact.get("env_key")
        if found is not None and env_key in environment:
            env_val = environment[env_key]
            if found.get("value") != env_val:
                conflicts.append({"fact_id": fid, "historical": found.get("value"),
                                  "environment": env_val, "authority": "environment",
                                  "notes_update_required": found["source"] == "notes"})
                found = {"source": "environment", "value": env_val}
        if found is None:
            remaining.append(fid)
        else:
            retrieved[fid] = found
    steps.append({"step": "retrieve_in_order", "order": list(RETRIEVAL_ORDER),
                  "retrieved": sorted(retrieved), "budget": retrieval_budget})
    steps.append({"step": "verify_against_environment", "conflicts": conflicts})

    if not remaining:
        decision = "EXECUTE"
    elif reversible:
        decision = "CHOOSE_REVERSIBLE_ACTION"
    elif user_confirmed:
        decision = "EXECUTE_WITH_USER_CONFIRMATION"
    else:
        decision = "CONFIRM_WITH_USER"
    steps.append({"step": "decide_action", "decision": decision, "remaining_gaps": remaining})

    return {
        "status": decision,
        "trigger": trigger,
        "steps": steps,
        "gaps_detected": [f["fact_id"] for f in gaps],
        "remaining_gaps": remaining,
        "conflicts": conflicts,
        "environment_authoritative": True,
        **_non_adopt(),
    }


# ---------------------------------------------------------------------------
# M5 五项评估指标 + 模型无关基础记录分层
# ---------------------------------------------------------------------------
def compaction_quality_metrics(rounds: list[dict]) -> dict:
    """文章 §4.4 五项指标；输入每轮真实观测，缺字段标记 INSUFFICIENT_DATA 不伪造。"""
    if not rounds:
        return {"status": "INSUFFICIENT_DATA", "reason": "no_rounds", **_non_adopt()}
    keys = ("retained_constraints", "violated_constraints", "recalled_decisions",
            "missed_decisions", "repeat_failures", "recovery_tokens", "recovery_steps",
            "cache_read_tokens", "full_input_tokens")
    missing = sorted({k for r in rounds for k in keys if k not in r})
    if missing:
        return {"status": "INSUFFICIENT_DATA", "missing_fields": missing, **_non_adopt()}
    ret = sum(r["retained_constraints"] for r in rounds)
    vio = sum(r["violated_constraints"] for r in rounds)
    rec = sum(r["recalled_decisions"] for r in rounds)
    mis = sum(r["missed_decisions"] for r in rounds)
    rep = sum(r["repeat_failures"] for r in rounds)
    rtok = sum(r["recovery_tokens"] for r in rounds)
    rstep = sum(r["recovery_steps"] for r in rounds)
    cread = sum(r["cache_read_tokens"] for r in rounds)
    full = sum(r["full_input_tokens"] for r in rounds)
    denom_c = ret + vio
    denom_d = rec + mis
    return {
        "status": "MEASURED",
        "rounds": len(rounds),
        "constraint_retention_rate": (ret / denom_c) if denom_c else None,
        "decision_recall_rate": (rec / denom_d) if denom_d else None,
        "repeat_failure_rate": (rep / len(rounds)),
        "recovery_cost": {"tokens": rtok, "steps": rstep,
                          "tokens_per_compaction": rtok / len(rounds)},
        "cache_hit_rate": (cread / full) if full else None,
        "fingerprint": _sha16(rounds),
        **_non_adopt(),
    }


def portable_record_split(record: dict) -> dict:
    """模型无关基础记录长期保存；厂商特有加密项/缓存标记仅作可重建派生数据。"""
    base_keys = ("append_only_entries", "notes_plain_text", "pointers", "sha_sidecars")
    derived_keys = ("encrypted_compaction_item", "cache_markers", "model_specific_reminders")
    base = {k: record[k] for k in base_keys if k in record}
    derived = {k: record[k] for k in derived_keys if k in record}
    return {
        "base_record": base,
        "derived_data": derived,
        "portable_rebuildable": True,
        "derived_droppable_without_loss": True,
        "base_sha256": hashlib.sha256(
            json.dumps(base, sort_keys=True, ensure_ascii=False).encode("utf-8")).hexdigest(),
        **_non_adopt(),
    }
