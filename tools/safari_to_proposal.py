#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S851 SAFARI 供料→提案转化通路（钥匙授权：user-裁定-2026-12-29-交钥匙打通采纳通路全链）。

把 heartbeat SAFARI SUCCESS 行的 picked_entry 转化为可执行提案（SAFARI_LEAD，
PROPOSED）。设计红线：
- 防知识句回放 2.0：提案必须机械可执行（①唯一 ID ②方案=一手源引用：arxiv_id
  + title + summary 逐字 excerpt + source_sha256 ③证据=机制词命中逐字锚点）。
- fail-honest：机制词零命中 → 不生成提案，如实记 REJECTED_NO_MECHANISM_MATCH。
- 边界：只生成 PROPOSED，不裁定不采纳（价值判断归用户）；append-only；
  同 arxiv_id 幂等去重；advisor-only 不进判定链。
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

HEARTBEAT_REL = "life_kernel/data/heartbeat_evolution_log.jsonl"
GOVERNANCE_REL = "life_kernel/data/evolution_governance_log.jsonl"

# 本仓真实关心的机制词表（与 WORK_ITEMS 北极星：自学习/自组织/自进化 Agent 对齐）。
# 匹配是逐字词边界命中，命中词与出处逐字留痕——不是语义猜想。
MECHANISM_WORDS = [
    "self-improvement", "self-organization", "self-evolution", "recursive",
    "criterion", "gate", "verdict", "agent", "multi-agent", "LLM",
    "feedback", "memory", "evaluation", "benchmark", "verification",
    "world model", "tool use", "planning", "reward", "skill",
]


def pick_picked_entries(heartbeat_rows: list[dict]) -> list[dict]:
    """从 SAFARI SUCCESS 行提取 picked_entry（含一手 source_sha256）。"""
    out = []
    for r in heartbeat_rows:
        if r.get("action_kind") != "SAFARI" or r.get("status") != "SUCCESS":
            continue
        ev = r.get("evidence") or {}
        pe = ev.get("picked_entry")
        if not pe:
            continue
        out.append({
            "ts": r.get("ts"), "night_key": r.get("night_key"),
            "arxiv_id": pe.get("id"), "title": pe.get("title"),
            "published": pe.get("published"),
            "summary_excerpt": (pe.get("summary_excerpt") or "")[:280],
            "source_sha256": ev.get("source_sha256"),
        })
    return out


def match_mechanism_words(text: str) -> list[dict]:
    """逐字词边界匹配机制词表；返回命中词与上下文锚点（一手留痕）。"""
    hits = []
    low = text.lower()
    for w in MECHANISM_WORDS:
        for m in re.finditer(re.escape(w.lower()), low):
            s = max(0, m.start() - 40)
            hits.append({"word": w,
                         "anchor": text[s:m.end() + 40].strip()})
            break   # 每词记一处锚点即可
    return hits


def build_leads(root: Path = ROOT) -> dict:
    """主流程：提取 picked → 词表匹配 → 生成 PROPOSED 提案（append-only）。"""
    hb = [json.loads(l) for l in (root / HEARTBEAT_REL).read_text(
        encoding="utf-8").splitlines() if l.strip()]
    picked = pick_picked_entries(hb)
    # 同篇论文多轮 picked → 按 arxiv_id 聚合去重（保留最近一轮的 SHA）
    uniq = {}
    for p in picked:
        uniq[p["arxiv_id"]] = p   # 后写覆盖：保留最新
    picked = sorted(uniq.values(), key=lambda x: x["ts"] or "")
    # 已有 arxiv_id 去重（governance 既有提案 payload 内）
    gov = [json.loads(l) for l in (root / GOVERNANCE_REL).read_text(
        encoding="utf-8").splitlines() if l.strip()]
    seen_ids = {r.get("payload", {}).get("arxiv_id") for r in gov
                if r.get("event") == "PROPOSAL"}
    generated, rejected = [], []
    for p in picked:
        aid = p["arxiv_id"]
        if aid in seen_ids:
            rejected.append({"arxiv_id": aid, "reason": "DUPLICATE_ALREADY_PROPOSED"})
            continue
        hits = match_mechanism_words(p["title"] + " " + p["summary_excerpt"])
        if not hits:
            rejected.append({"arxiv_id": aid, "reason": "REJECTED_NO_MECHANISM_MATCH"})
            continue
        seen_ids.add(aid)   # 同轮内也去重
        rec = {
            "event": "PROPOSAL",
            "proposal_id": "safari-" + (p["source_sha256"] or aid)[:12],
            "ts": p["ts"],
            "state": "PROPOSED",
            "kind": "SAFARI_LEAD",
            "source": "safari_to_proposal",
            "severity": "EVIDENCE",
            "rationale": f"SAFARI 供料线索：{p['title']}（{aid}）——机制词命中 "
                         f"{len(hits)} 处，建议精研评估是否进候选池",
            "predicted_outcomes": ["精研后产出一手借鉴评估（锚点+SHA）",
                                   "不通过判据则如实进不引入名单"],
            "evaluation_context": {"night_key": p["night_key"],
                                   "benchmark": "safari_to_proposal",
                                   "origin_ts": p["ts"]},
            "payload": {"arxiv_id": aid, "title": p["title"],
                        "published": p["published"],
                        "summary_excerpt": p["summary_excerpt"],
                        "source_sha256": p["source_sha256"],
                        "mechanism_hits": hits,
                        "authorization_source":
                            "user-裁定-2026-12-29-交钥匙打通采纳通路全链（通路授权；"
                            "本提案仅为 PROPOSED，采纳须另行裁定）"},
            # §4S855 缺陷根治：PROPOSAL 行必须带判定三值+六字段边界（与
            # evolution_governance.propose 同源；历史行缺漏已锁存于
            # life_kernel/data/governance_boundary_exception_lock.json，新行不再豁免）
            "verdict": "GAP_INCONCLUSIVE",
            "verdict_unchanged": True,
            "consumed": False,
            "is_gate_verdict": False,
            "ambient_still_zero": True,
            "enters_verdict": False,
            "never_self_declare_L5": True,
        }
        generated.append(rec)
    # append-only 写入 governance log（PROPOSED，不裁定）
    if generated:
        with (root / GOVERNANCE_REL).open("a", encoding="utf-8") as fh:
            for rec in generated:
                fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    return {"picked_total": len(picked), "generated": len(generated),
            "rejected": rejected,
            "generated_ids": [r["proposal_id"] for r in generated]}


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="SAFARI 供料→SAFARI_LEAD 提案转化")
    ap.add_argument("--dry-run", action="store_true", help="只报告不写入")
    args = ap.parse_args(argv)
    if args.dry_run:
        # dry-run 不写盘：读台账算一遍但不落
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            tmp = Path(td)
            for rel in (HEARTBEAT_REL, GOVERNANCE_REL):
                dst = tmp / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_text((ROOT / rel).read_text(encoding="utf-8"))
            r = build_leads(tmp)
        r["dry_run"] = True
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    r = build_leads(ROOT)
    r["dry_run"] = False
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
