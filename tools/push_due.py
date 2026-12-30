#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""推送账期守卫（只读）：把 PUSH_POLICY §1/§2/§9i 的攒批上限机器化。

用法：
    python3.11 tools/push_due.py            # 一屏账期
    python3.11 tools/push_due.py --json     # 机器可读
    python3.11 tools/push_due.py --check    # 到期/超期返回 1，否则 0（巡检用）

为什么存在：§4S809 现场核实 B45（2026-12-22 `322ddd5f4556`）之后累积
§4S771–§4S808 共 38 批一般性借鉴从未推送，远超 PUSH_POLICY §2「最长不超过
3 批必推一次」的上限。账期此前只靠散文记忆，没有只读机器守卫；本工具从
PUSH_POLICY.md 末批记账与 SESSION_HANDOFF.md 章节标记现场抽取，不凭散文断言。

边界：纯只读，不联网、不推、不改冻结面/三值六字段；token 不接触。
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DUE_BATCHES = 2       # §1：攒 2∽3 批即推一次
MAX_BATCHES = 3       # §2：最长不超过 3 批必须推一次
BATCH_RE = re.compile(r"\*\*B(\d+)\s+推送结果补记")
COMMIT_RE = re.compile(r"commit `([0-9a-f]{12})`")
SECTION_RE = re.compile(r"§4S(\d+)")
MARKER_RE = re.compile(r"<!--\s*§4S(\d+)")  # §4S855：容忍同轮多标记后缀（补记/权威行更新）


def _boundary() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def parse_push_policy(text: str) -> dict:
    """从 PUSH_POLICY.md 现场抽取末批编号、末批 commit 与末批覆盖章号。"""
    matches = sorted(BATCH_RE.finditer(text), key=lambda m: int(m.group(1)), reverse=True)
    for last in matches:
        seg = text[last.start():]
        # 末批补记段截至下一批补记或下一个二级标题（避免把 §9 治理元数据里的 §4S790 算进末批）
        end = re.search(r"\n(?=>\s*\*\*B\d+\s+推送结果补记|\|\s*B\d+\s*\||## )", seg)
        if end:
            seg = seg[:end.start()]
        m_commit = COMMIT_RE.search(seg)
        if m_commit is None:
            # 尚无推送结果的「待推」批次不计入已推末批，继续向前找真实已推批次
            continue
        # 优先取"账本 §4Sxxx–§4Syyy"覆盖区间的右端，避免段内无关章节引用误计
        ranges = re.findall(r"§4S(\d+)\s*[–\-—]\s*§4S(\d+)", seg)
        if ranges:
            pushed = max(int(hi) for _, hi in ranges)
        else:
            sections = [int(x) for x in SECTION_RE.findall(seg)]
            pushed = max(sections) if sections else None
        return {
            "last_batch": "B" + str(last.group(1)),
            "last_commit": m_commit.group(1),
            "last_section_pushed": pushed,
        }
    # 兼容早期仅在表格中记账的批次（B1..B45 补记行已齐全，此处作降级）
    rows = list(re.finditer(r"^\|\s*B(\d+)\s*\|", text, re.M))
    if not rows:
        return {"last_batch": None, "last_commit": None, "last_section_pushed": None}
    last = rows[-1]
    seg = text[last.start():]
    m_commit = COMMIT_RE.search(seg)
    sections = [int(x) for x in SECTION_RE.findall(seg)]
    return {
        "last_batch": "B" + str(last.group(1)),
        "last_commit": m_commit.group(1) if m_commit else None,
        "last_section_pushed": max(sections) if sections else None,
    }


def parse_ledger_sections(text: str) -> list[int]:
    # §4S855：同一轮次的多个标记（补记/权威行更新）只算一章——去重后返回
    return sorted({int(x) for x in MARKER_RE.findall(text)})


def compute_push_due(policy_text: str, handoff_text: str, *,
                     due: int = DUE_BATCHES, max_batches: int = MAX_BATCHES) -> dict:
    """纯函数：末批覆盖章号 → 当前账本章号，计算待推批次数与账期状态。"""
    last = parse_push_policy(policy_text)
    sections = parse_ledger_sections(handoff_text)
    current = max(sections) if sections else None
    pushed = last["last_section_pushed"]
    if current is None or pushed is None:
        pending = []
    else:
        pending = [n for n in sections if n > pushed]
    # 去重：账本 append-only，章节号严格递增，len 即批次数
    n = len(pending)
    if n > max_batches:
        status, should_push = "PUSH_OVERDUE", True
    elif n >= due:
        status, should_push = "PUSH_DUE", True
    else:
        status, should_push = "PUSH_NOT_DUE", False
    return {
        "schema": "push-due/v1",
        "last_batch": last["last_batch"],
        "last_commit": last["last_commit"],
        "last_section_pushed": pushed,
        "current_section": current,
        "pending_sections": pending,
        "pending_batch_count": n,
        "due_batches": due,
        "max_batches": max_batches,
        "status": status,
        "should_push": should_push,
        "policy_basis": "PUSH_POLICY.md §1/§2 + AGENT_CONVENTIONS.md §9i：一般增量攒 2∽3 批必推、最长不超过 3 批",
        **_boundary(),
    }


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="推送账期守卫（只读，现场抽取）")
    ap.add_argument("--json", action="store_true", help="机器可读 JSON")
    ap.add_argument("--check", action="store_true", help="到期/超期返回退出码 1")
    ap.add_argument("--policy", default=os.path.join(ROOT, "PUSH_POLICY.md"))
    ap.add_argument("--handoff", default=os.path.join(ROOT, "SESSION_HANDOFF.md"))
    args = ap.parse_args(argv)
    with open(args.policy, encoding="utf-8") as fh:
        policy_text = fh.read()
    with open(args.handoff, encoding="utf-8") as fh:
        handoff_text = fh.read()
    out = compute_push_due(policy_text, handoff_text)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print(f"[{out['status']}] 末推 {out['last_batch']} "
              f"({out['last_commit']} / 覆盖至 §4S{out['last_section_pushed']}) → "
              f"当前 §4S{out['current_section']} · 待推 {out['pending_batch_count']} 批 "
              f"(上限 {out['max_batches']})")
        if out["should_push"]:
            print("  应依 PUSH_POLICY §1/§2/§9i 自主执行双闸门推送，不无限拖延。")
    return 1 if (args.check and out["should_push"]) else 0


if __name__ == "__main__":
    sys.exit(main())
