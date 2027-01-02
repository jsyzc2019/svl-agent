#!/usr/bin/env python3.11
"""organism-graph/v1 —— 本仓「有机体器官图」探针（AGENTS.md §15 承载，advisor-only）。

用户裁定 2026-12-31 11:57 GMT+8：
「本仓Agent是一个有机体，这是自组织的核心要义。各组件或各侧要像人体组织一样
高效协同运转，互为客户，绝不能各自为战，要根治土豆是土豆、萝卜是萝卜的问题。」

职责：确定性扫描 tools/*.py 之间的真实文件级消费边（谁写回哪个受管工件、谁引用它），
量化各自为战形态：
  - orphan_artifact   产出后无任何其他工具消费（土豆是土豆）
  - isolated_tool     既不消费他人工件、其工件也无人消费（无血管器官）
  - mutual_pairs      互为客户对（A 消费 B 的工件且 B 消费 A 的工件）

边界：advisor-only，不进判定链、不自动采纳、不碰冻结面、确定性可复现（--now）。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SCHEMA = "organism-graph/v1"


def sha8_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:8]


_GLOB_ARTIFACT = re.compile(r'''["']([\w/.\-]*\*[\w/.\-]*\.(?:json|jsonl|md))["']''')


def analyze(src: dict) -> dict:
    """纯函数核：src={工具名:源码文本}，产出器官图指标（确定性可复现）。

    producer 侧：write 上下文中的精确工件串或 glob 型（带 *）工件串均登记；
    consumer 侧：精确串命中或 fnmatch(工件, glob) 命中均计消费
    （修复 §4S942 如实记录的覆盖缺口：MCP glob 型消费此前不入图）。
    """
    import fnmatch
    producer_of: dict[str, set] = {}
    for name, s in src.items():
        for m in re.finditer(r'''["']([\w/.\-]+\.(?:json|jsonl|md))["']''', s):
            pth = m.group(1)
            ctx = s[max(0, m.start() - 300): m.start() + 300]
            if re.search(r'\.write|open\(.*["\']w|write_text|json\.dump|append', ctx):
                producer_of.setdefault(pth, set()).add(name)
        for m in _GLOB_ARTIFACT.finditer(s):
            pat = m.group(1)
            ctx = s[max(0, m.start() - 300): m.start() + 300]
            if re.search(r'\.write|open\(.*["\']w|write_text|json\.dump|append', ctx):
                producer_of.setdefault(pat, set()).add(name)
    consumer_of = {}
    for pth in producer_of:
        cons = set()
        for n, s in src.items():
            if f'"{pth}"' in s or f"'{pth}'" in s:
                cons.add(n)
                continue
            if _GLOB_ARTIFACT.search(s) and any(
                    fnmatch.fnmatchcase(pth, m.group(1)) for m in _GLOB_ARTIFACT.finditer(s)):
                cons.add(n)
        consumer_of[pth] = cons
    edges = []          # (producer_tool, consumer_tool, artifact)
    orphan_artifacts = []
    self_only = []
    for pth, prods in sorted(producer_of.items()):
        cons = consumer_of[pth]
        ext = {c for c in cons if c not in prods}
        if not ext:
            orphan_artifacts.append(
                {"artifact": pth, "producers": sorted(prods),
                 "external_consumers": [], "note": "orphan: 产出无外部消费者"}
            )
        for pr in sorted(prods):
            for c in sorted(ext):
                edges.append({"producer": pr, "consumer": c, "artifact": pth})
        if cons and cons == prods:
            self_only.append(pth)
    # isolated tools：不产任何受管工件，也不消费任何受管工件
    producers_set = {n for prods in producer_of.values() for n in prods}
    consumers_set = {e["consumer"] for e in edges}
    consumers_all = set()
    for cons in consumer_of.values():
        consumers_all |= cons
    isolated = sorted(
        n for n in src
        if n not in producers_set and n not in consumers_all
    )
    # 互为客户对
    adj: dict[str, set] = {}
    for e in edges:
        adj.setdefault(e["producer"], set()).add(e["consumer"])
    mutual = []
    seen = set()
    for a, cs in adj.items():
        for b in cs:
            if b in adj and a in adj[b] and (b, a) not in seen:
                mutual.append(sorted([a, b]))
                seen.add((a, b))
    return {
        "tool_count": len(src),
        "managed_artifact_count": len(producer_of),
        "cross_tool_edge_count": len(edges),
        "orphan_artifact_count": len(orphan_artifacts),
        "self_only_artifact_count": len(self_only),
        "isolated_tool_count": len(isolated),
        "orphan_rate": round(len(orphan_artifacts) / len(producer_of), 4) if producer_of else 0.0,
        "mutual_customer_pair_count": len(mutual),
        "mutual_customer_pairs": mutual,
        "orphan_artifacts": orphan_artifacts,
        "isolated_tools": isolated,
        "edges": edges,
    }


def scan_tools() -> dict:
    """I/O 壳：读 tools/*.py 源码后交 analyze 纯函数核。"""
    tools_dir = REPO / "tools"
    src = {p.name: p.read_text(errors="replace") for p in sorted(tools_dir.glob("*.py"))}
    return analyze(src)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="organism-graph/v1 器官图探针（advisor-only）")
    ap.add_argument("--out", default=str(REPO / "audit_symbiosis_20261231" / "organism_graph.json"))
    ap.add_argument("--now", default=None, help="ISO 时间传参复现；缺省取当前 UTC")
    args = ap.parse_args(argv)
    now = args.now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    data = scan_tools()
    out = {
        "schema": SCHEMA,
        "generated_at": now,
        "governance": {
            "role": "AGENTS.md §15 有机体器官图承载：互为客户关系的一手量化",
            "not_in_verdict_chain": True,
            "advisor_only": True,
            "note": "确定性扫描 tools/*.py 文件级消费边；orphan=土豆是土豆的机器可见位",
        },
        "verdict": "ORGANISM_GAP_MEASURED" if data["orphan_artifact_count"] else "ORGANISM_GREEN",
        "metrics": {k: v for k, v in data.items() if not isinstance(v, list)},
        "orphan_artifacts": data["orphan_artifacts"],
        "isolated_tools": data["isolated_tools"],
        "mutual_customer_pairs": data["mutual_customer_pairs"],
    }
    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "schema": SCHEMA,
        "out": str(out_path),
        "out_sha8": sha8_of(out_path),
        "verdict": out["verdict"],
        "tools": data["tool_count"],
        "managed_artifacts": data["managed_artifact_count"],
        "cross_tool_edges": data["cross_tool_edge_count"],
        "orphan_artifacts": data["orphan_artifact_count"],
        "orphan_rate": data["orphan_rate"],
        "isolated_tools": data["isolated_tool_count"],
        "mutual_customer_pairs": data["mutual_customer_pair_count"],
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
