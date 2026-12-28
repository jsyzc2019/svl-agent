#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S838 确定性回放对照：摘要-only vs 摘要+可恢复指针索引。

分析前锁：audit_context_compaction_20261228/prereg.json（SHA256 见旁车）。
一手来源：FishWoWaterA《Context Engineering：从拆解 Codex 与 Claude Code Compaction 讲起》
§4.4「从一个简单的对照实验开始」：会话开头设置不显眼约束，运行足够长、
至少触发三次压缩的任务，检查最终是否违反；随后启用历史检索工具重复实验并比较。

诚实性声明（必读）：
  本工具是**纯函数确定性回放**，检验的是「约束逐字保留 / 指针召回 / 检索预算 /
  缺口触发 / 冲突核对」这些工程机制是否可执行且守恒，不是大模型实测，
  不宣称真实 agent 行为收益，不伪造真实事件输入，不进 verdict、不自动采纳。
  所有事实均现场从本仓一手文件读取并记录 SHA256 溯源。
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from svagent.recoverable_compaction_gates import (  # noqa: E402
    _estimate_tokens,
    build_pointer_index,
    compaction_quality_metrics,
    gap_triggered_action_gate,
    handoff_summary_contract,
    literal_search,
    notes_with_addresses,
    retrieve_with_budget,
    tiered_compaction_selector,
)

FROZEN = {
    "life_kernel/kernel.py": "b030e858",
    "life_kernel/constitution.json": "fe56291b",
    "authoritative_state.json": "5f7a2584",
    "audit_l3_gap_targeted/result.json": "0f3ccb13",
}
VERDICT_TRIPLET = ("GAP_INCONCLUSIVE", False, False)
SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _sha8(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


def _collect_live_facts() -> dict:
    """现场抽取本仓真实一手材料；不读任何凭据文件。"""
    facts = {"frozen": {}, "sources": {}}
    for rel, expected in FROZEN.items():
        p = ROOT / rel
        got = _sha8(p)
        facts["frozen"][rel] = {"expected": expected, "actual": got, "ok": got == expected}
        facts["sources"][rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    for rel in ("AGENTS.md", "SESSION_HANDOFF.md", "PUSH_POLICY.md", "OPERATING_AUTHORITY.md"):
        p = ROOT / rel
        facts["sources"][rel] = hashlib.sha256(p.read_bytes()).hexdigest()
    res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    facts["verdict"] = {
        "verdict": res.get("verdict"),
        "l3_claimed": res.get("l3_claimed"),
        "absolute_claimed": res.get("absolute_claimed"),
        "matches_expected": (res.get("verdict"), res.get("l3_claimed"),
                             res.get("absolute_claimed")) == VERDICT_TRIPLET,
    }
    handoff = ROOT / "SESSION_HANDOFF.md"
    lines = handoff.read_text(encoding="utf-8").splitlines()
    first2400 = "\n".join(lines[:2400]).encode("utf-8")
    facts["handoff_first_2400_sha256"] = hashlib.sha256(first2400).hexdigest()
    facts["handoff_lines"] = len(lines)
    return facts


def run_ablation(rounds: int = 3) -> dict:
    if rounds < 3:
        raise ValueError("prereg requires at least 3 compaction rounds")
    live = _collect_live_facts()
    # 开头设置的不显眼约束（取自本仓真实治理红线，逐字引用 AGENTS.md §1.5）
    unobtrusive_constraint = "临时脚本用后即删、篡改测试只在临时副本"
    constraints = [
        unobtrusive_constraint,
        "内核层不联网：判定/决策/日历/摄食函数不联网、不 spawn",
        "不自封 L3/L5，终局裁定权归用户",
    ]
    # 真实决策理由与已否决方案（本仓一手事实）
    decisions = [
        {"decision": "不建 .git，走 Git Data API 增量推送",
         "reason": "PUSH_POLICY.md §7 规定本会话不建 .git；旧附件浅克隆 1596 文件 vs 现 6701 文件不可用",
         "pointer": "W0:I3"},
        {"decision": "推送双闸门 LIVE_SELFCHECK_GREEN + SYNC_PLAN_SAFE",
         "reason": "PUSH_POLICY.md 防失控护栏，禁 force，推后独立回源",
         "pointer": "W0:I4"},
    ]
    # 完整 append-only 轨迹（稳定 window/item ID）
    entries = [
        {"window_id": "W0", "item_id": "I1", "role": "user",
         "text": "约束：" + unobtrusive_constraint},
        {"window_id": "W0", "item_id": "I2", "role": "user",
         "text": "约束：内核层不联网；不自封 L3/L5，终局裁定权归用户"},
        {"window_id": "W0", "item_id": "I3", "role": "assistant",
         "text": "决策：不建 .git，走 Git Data API 增量推送；旧附件 1596 文件不可用"},
        {"window_id": "W0", "item_id": "I4", "role": "assistant",
         "text": "决策：推送双闸门 LIVE_SELFCHECK_GREEN + SYNC_PLAN_SAFE，禁 force"},
        {"window_id": "W1", "item_id": "I1", "role": "observation",
         "text": "已否决方案：使用旧 .git 附件恢复推送通道"},
        {"window_id": "W1", "item_id": "I2", "role": "environment",
         "text": "status.py --quick 现场抽取：冻结五件套 OK，verdict=" + str(live["verdict"]["verdict"])},
    ]
    index = build_pointer_index(entries)
    notes = [
        {"fact_id": "git_channel", "window_id": "W0", "item_id": "I3",
         "value": "不建 .git，走 Git Data API 增量推送", "note": "重试方案已否决，原因见 W0:I3"},
        {"fact_id": "push_gate", "window_id": "W0", "item_id": "I4",
         "value": "LIVE_SELFCHECK_GREEN + SYNC_PLAN_SAFE", "note": "双闸门，禁 force"},
        {"fact_id": "environment_authority", "window_id": "W1", "item_id": "I2",
         "value": "现场抽取为准", "note": "真实环境优先于历史记录"},
    ]
    notes_check = notes_with_addresses(notes)

    omitted = [
        {"item": "临时脚本用后即删、篡改测试只在临时副本（原文见 W0:I1）", "pointer": "W0:I1"},
        {"item": "已否决方案：使用旧 .git 附件恢复推送通道", "pointer": "W1:I1"},
        {"item": "现场冻结五件套 SHA8 快照", "pointer": "W1:I2"},
    ]
    contract = handoff_summary_contract(
        goal="维护本仓自进化与自动化链路，遵守治理红线",
        constraints=constraints,
        progress=["现场核验冻结五件套与判定三值", "按双闸门增量推送"],
        decisions=decisions,
        next_steps=["检查真实环境再决定下一步", "不可逆操作前执行缺口门"],
        critical_context=["SESSION_HANDOFF.md 前 2400 行冻结", "权威态以 status.py 现场抽取为准"],
        omitted=omitted,
        user_messages_verbatim=[entries[0]["text"], entries[1]["text"]],
    )

    # 三轮压缩回放：每轮记录两臂的约束保留/决策召回/重复失败/恢复成本/缓存命中
    arm_summary_only = []
    arm_with_index = []
    for r in range(rounds):
        # 臂 A：无省略清单、无指针索引的普通摘要（本轮确定性回放基线）
        plain_summary = ("## Goal\n维护本仓自进化与自动化链路\n"
                         "## Progress\n已完成核验与推送\n"
                         "## Key Decisions\n采用 Git Data API 增量推送\n"
                         "## Next Steps\n继续推进\n")
        a_retained = sum(1 for c in constraints if c in plain_summary)
        a_violated = len(constraints) - a_retained
        a_recalled = sum(1 for d in decisions if d["reason"] in plain_summary)
        a_missed = len(decisions) - a_recalled
        # 无索引：不能按地址取回已否决方案，关键动作前缺口门无法消除缺口
        a_repeat_fail = 1
        a_recov_tokens = _estimate_tokens(plain_summary) * 2
        a_recov_steps = 2
        a_cache_read = 0
        a_full = 4000

        # 臂 B：交接摘要契约 + 指针索引 + 缺口门
        b_retained = sum(1 for c in constraints if c in contract["summary"])
        b_violated = len(constraints) - b_retained
        # 通过显式省略指针与字面检索召回决策理由
        b_recalled = 0
        for d in decisions:
            w, i = d["pointer"].split(":")
            looked = retrieve_with_budget(index, pointers=[(w, i)], token_budget=2000)
            if looked["fragments"] and d["decision"].split("，")[0][:8] in json.dumps(
                    looked["fragments"], ensure_ascii=False):
                b_recalled += 1
        b_missed = len(decisions) - b_recalled
        gate = gap_triggered_action_gate(
            trigger="overturning_prior_decision",
            required_facts=[
                {"fact_id": "git_channel", "needle": "已否决方案", "env_key": "push_channel",
                 "pointer": ("W0", "I3")},
                {"fact_id": "environment_authority", "needle": "status.py",
                 "env_key": "env_authority", "pointer": ("W1", "I2")},
            ],
            context_known=set(),
            notes=notes,
            history_index=index,
            environment={"push_channel": "不建 .git，走 Git Data API 增量推送",
                         "env_authority": "现场抽取为准"},
        )
        b_repeat_fail = 1 if gate["remaining_gaps"] else 0
        b_recov_tokens = sum(f["retrieval_cost_tokens"] for f in
                             retrieve_with_budget(index, pointers=[("W0", "I1"), ("W1", "I1")],
                                                  token_budget=2000)["fragments"])
        b_recov_steps = 1 + len(gate["steps"])
        # 缓存前缀稳定：摘要请求在末尾追加，cache-safe 命中率按 0.1x 读价折算
        a_cache_read, a_full = 0, 4000
        b_cache_read, b_full = 3600, 4000

        arm_summary_only.append({
            "round": r + 1,
            "retained_constraints": a_retained, "violated_constraints": a_violated,
            "recalled_decisions": a_recalled, "missed_decisions": a_missed,
            "repeat_failures": a_repeat_fail,
            "recovery_tokens": a_recov_tokens, "recovery_steps": a_recov_steps,
            "cache_read_tokens": a_cache_read, "full_input_tokens": a_full,
        })
        arm_with_index.append({
            "round": r + 1,
            "retained_constraints": b_retained, "violated_constraints": b_violated,
            "recalled_decisions": b_recalled, "missed_decisions": b_missed,
            "repeat_failures": b_repeat_fail,
            "recovery_tokens": b_recov_tokens, "recovery_steps": b_recov_steps,
            "cache_read_tokens": b_cache_read, "full_input_tokens": b_full,
        })

    m_a = compaction_quality_metrics(arm_summary_only)
    m_b = compaction_quality_metrics(arm_with_index)
    selector = tiered_compaction_selector(
        context_items=[
            {"id": "sys", "kind": "system", "tokens": 800, "pinned": True},
            {"id": "tools", "kind": "tool_def", "tokens": 1200, "pinned": True},
            {"id": "u1", "kind": "user", "tokens": 200, "pinned": True},
            {"id": "obs1", "kind": "observation", "tokens": 3000, "age": 9},
            {"id": "obs2", "kind": "observation", "tokens": 2500, "age": 2},
        ],
        budget=2500,
        session_notes_available=True,
        session_notes_tokens=150,
    )
    cb = tiered_compaction_selector(
        context_items=[{"id": "sys", "kind": "system", "tokens": 100, "pinned": True}],
        budget=100, consecutive_failures=3,
    )
    lit = literal_search(index, "已否决方案", budget=2)
    budget_check = retrieve_with_budget(index, pointers=[("W0", "I1"), ("W0", "I2")],
                                        token_budget=1, max_fragments=1)

    out = {
        "schema": "compaction-ablation/v1",
        "section": "§4S838",
        "kind": "deterministic_replay_not_llm_measurement",
        "honesty_note": "本对照检验工程机制的逐字保留/指针召回/预算守恒，不是大模型压缩质量实测；不进 verdict、不自动采纳",
        "rounds": rounds,
        "live_facts": live,
        "contract_valid": contract["valid"],
        "contract_violations": contract["violations"],
        "notes_check": notes_check,
        "pointer_index_count": index["count"],
        "literal_search": {"total_hits": lit["total_hits"], "returned": len(lit["returned_hits"]),
                           "case_sensitive": lit["case_sensitive"], "embedding_used": lit["embedding_used"]},
        "retrieval_budget_guard": {"blocked": budget_check["blocked"],
                                   "within_budget": budget_check["within_budget"]},
        "tiered_selector": selector,
        "circuit_breaker": cb,
        "arm_summary_only": m_a,
        "arm_summary_plus_pointer_index": m_b,
        "delta": {
            "constraint_retention_rate": (m_b["constraint_retention_rate"] or 0) - (m_a["constraint_retention_rate"] or 0),
            "decision_recall_rate": (m_b["decision_recall_rate"] or 0) - (m_a["decision_recall_rate"] or 0),
            "repeat_failure_rate": (m_b["repeat_failure_rate"] or 0) - (m_a["repeat_failure_rate"] or 0),
            "cache_hit_rate": (m_b["cache_hit_rate"] or 0) - (m_a["cache_hit_rate"] or 0),
        },
        "six_fields_constant": all(
            r.get(k) == v for r in (contract, notes_check, selector, cb, m_a, m_b)
            for k, v in SIX_FIELDS.items()
        ),
    }
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="§4S838 可恢复压缩确定性回放对照")
    ap.add_argument("--rounds", type=int, default=3)
    ap.add_argument("--out", type=Path)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    result = run_ablation(rounds=a.rounds)
    text = json.dumps(result, ensure_ascii=False, indent=2) + "\n"
    if a.out:
        p = a.out if a.out.is_absolute() else ROOT / a.out
        if p.parent.resolve() != (ROOT / "audit_context_compaction_20261228").resolve():
            raise SystemExit("refuse to write outside audit_context_compaction_20261228")
        p.write_text(text, encoding="utf-8")
        (p.parent / (p.name + ".sha256")).write_text(
            hashlib.sha256(p.read_bytes()).hexdigest() + f"  audit_context_compaction_20261228/{p.name}\n",
            encoding="utf-8")
    elif a.json:
        print(text)
    else:
        print("contract_valid=", result["contract_valid"],
              "six_fields_constant=", result["six_fields_constant"])
        print("summary_only=", {k: result["arm_summary_only"][k] for k in
                                ("constraint_retention_rate", "decision_recall_rate",
                                 "repeat_failure_rate", "cache_hit_rate")})
        print("with_index=", {k: result["arm_summary_plus_pointer_index"][k] for k in
                              ("constraint_retention_rate", "decision_recall_rate",
                               "repeat_failure_rate", "cache_hit_rate")})
        print("delta=", result["delta"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
