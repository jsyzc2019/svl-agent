# -*- coding: utf-8 -*-
"""锚点锁定与本地一手字节回验脚本（arXiv:2612.38007 三层评估框架一轮）。

纪律：每条锚点必须逐字出现在本地保存的一手原始字节里（abs.html / html.html），
否则判 MISS —— 不放水、不改判据；MISS 时改锚点取本地真实形态（如 arXiv HTML 在
斜体词处插入 <em> 标签导致跨标签短语不是字节子串）。
用法：python3.11 research_three_level_error_live_20261227/lock_anchors.py
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "research_three_level_error_live_20261227"
SRC = BASE / "sources"

# (锚点 ID, 六维, 锚点原文, 所在一手文件)
ANCHORS: list[tuple[str, str, str, str]] = [
    # D1 免费真值来自运维副产品 + 总体/覆盖边界
    ("A01", "free_truth_boundary",
     "resolution records, generated as a byproduct of normal operations, serve as free ground truth requiring no labeling effort",
     "abs.html"),
    ("A02", "free_truth_boundary",
     "The admitted set is therefore biased toward incidents that drew genuine human investigation",
     "html.html"),
    ("A03", "free_truth_boundary",
     "means absolute rates should not be read as system-wide coverage",
     "html.html"),
    ("A04", "free_truth_boundary",
     "and excluded, since there is no ground truth to align against",
     "html.html"),
    # D2 锚定独立：按动作与增量打分，而非复述叙事
    ("A05", "anchor_free_scoring",
     "We mitigate this by scoring against the actions the engineer actually took and the final resolution state",
     "html.html"),
    ("A06", "anchor_free_scoring",
     "gating out resolutions that restate the recommendation without corroborating action",
     "html.html"),
    ("A07", "anchor_free_scoring",
     "anchoring bias, since it reads changes across dated interventions rather than absolute levels",
     "html.html"),
    ("A08", "anchor_free_scoring",
     "a resolution could in principle anchor on the system’s recommendation and inflate absolute scores",
     "html.html"),
    # D3 先承诺后比较（反锚定）
    ("A09", "commit_before_comparison",
     "commits a verdict before it is allowed to read any prior evaluation or the system’s own recommendation, so its judgement cannot anchor on the artifact it is judging",
     "html.html"),
    ("A10", "commit_before_comparison",
     "anti-anchoring prevents the judgement from inheriting the error it is meant to detect",
     "html.html"),
    ("A11", "commit_before_comparison",
     "Phase 1 (Reconstruct):",
     "html.html"),
    ("A12", "commit_before_comparison",
     "the only deterministic inputs are the system’s own execution trace",
     "html.html"),
    # D4 首个丢失点定位 + 按修复责任方路由
    ("A13", "loss_point_routing",
     "trace the decisive observation backward through the pipeline and stop at the",
     "html.html"),
    ("A14", "loss_point_routing",
     "position where it was lost. Four positions are possible",
     "html.html"),
    ("A15", "loss_point_routing",
     "makes the choice deterministic once the loss point is identified",
     "html.html"),
    ("A16", "loss_point_routing",
     "position, not the last agent to touch the output",
     "html.html"),
    ("A17", "loss_point_routing",
     "the taxonomy separates a silent knowledge base from an agent that failed to consult it",
     "html.html"),
    # D5 可靠性即边界（结论限定在测量支持范围内）
    ("A18", "reliability_as_bound",
     "so we treat the class ranking—not the exact shares—as the finding",
     "html.html"),
    ("A19", "reliability_as_bound",
     "We did not perform human adjudication of the class labels; validating the exact split would require it",
     "html.html"),
    ("A20", "reliability_as_bound",
     "is reliable enough to direct remediation investment; fine-grained attribution",
     "html.html"),
    ("A21", "reliability_as_bound",
     "requires either a fixed taxonomy or human adjudication",
     "html.html"),
    ("A22", "reliability_as_bound",
     "agreement degrades as the question becomes more localized",
     "abs.html"),
    # D6 确定性筛查 + 非确定性只做解释 + 规则逐条消融 + 构造伪影披露
    ("A23", "deterministic_screening",
     "The architectural commitment is isolation: non-determinism is confined to step",
     "html.html"),
    ("A24", "deterministic_screening",
     "use a deterministic path for the decision that matters",
     "html.html"),
    ("A25", "deterministic_screening",
     "reserve the non-deterministic path for cases where a human-readable explanation justifies its cost and instability",
     "html.html"),
    ("A26", "deterministic_screening",
     "Each passed a per-rule ablation: adopted only if it added true-error signal without disproportionately firing on clean trajectories",
     "html.html"),
    ("A27", "deterministic_screening",
     "An unknown fraction of 0.853 is thus a construction artifact",
     "html.html"),
]


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def main() -> int:
    cache: dict[str, bytes] = {}
    rows = []
    all_pass = True
    for aid, dim, text, fname in ANCHORS:
        if fname not in cache:
            cache[fname] = (SRC / fname).read_bytes()
        raw = cache[fname]
        b = text.encode("utf-8")
        hit = b in raw
        all_pass = all_pass and hit
        rows.append({
            "id": aid,
            "dimension": dim,
            "text": text,
            "source": f"research_three_level_error_live_20261227/sources/{fname}",
            "source_sha256": sha256_bytes(raw),
            "bytes": len(b),
            "verbatim_hit": hit,
            "first_offset": raw.find(b) if hit else -1,
            "occurrences": raw.count(b) if hit else 0,
        })
    out = {
        "schema": "safari_verbatim_anchor_ledger_v1",
        "paper": "arXiv:2612.38007v1",
        "title": "Where Does the Error Live? A Three-Level Framework for Evaluating Multi-Agent Workflows in Production",
        "count": len(rows),
        "dimensions": sorted({r["dimension"] for r in rows}),
        "all_passed": all_pass,
        "note": "锚点逐字回验对象为本地一手原始字节（abs.html / html.html）；MISS 即判失败，不改判据不放水",
        "anchors": rows,
    }
    payload = json.dumps(out, ensure_ascii=False, indent=2)
    (BASE / "anchors_final.json").write_text(payload + "\n", encoding="utf-8")
    print(json.dumps({
        "count": out["count"],
        "all_passed": all_pass,
        "anchors_sha8": sha256_bytes(payload.encode("utf-8"))[:8],
        "miss": [r["id"] for r in rows if not r["verbatim_hit"]],
    }, ensure_ascii=False))
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
