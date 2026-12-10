#!/usr/bin/env python3
"""知识命名空间审计 KNA（Knowledge Namespace Audit）—— 自组织第一步（v1.0，2026-12-10）。

背景：用户建议「强化内在的自学习→自进化→自组织能力，把沉淀的知识和技能高效自循环起来」。
v1.0 已做索引+召回，v1.1 已做增量入库+知识卡，但 375 探针仍平铺无结构。本工具把本仓
TNG 探针（术语命名空间门控）自己讲的语义——"分歧术语未映射共享框架就横比→不可比"——
反用到本仓自身沉淀，检出指代歧义与别名分裂，产出候选清单供人工裁定。

定位（诚实边界，遵守负面断言覆盖律）：
- 只产出**候选清单 + 证据路径（file:line）**，不自动合并/改名/删除任何探针，终裁权在用户；
- 代号冲突危害是**引用指代歧义**（报告/卡片写"CRG"无法唯一定位探针），不是召回歧义——
  已实测 `knowledge_cycle.py --recall CRG` 命中 0（recall 用 name/summary，不依赖 code），
  本工具如实声明这一点，不夸大危害；
- 一源多探针（同 arXiv 多篇）**可能是正交机制，不判冗余**，只标注供人工确认；
- summary 高相似（Jaccard>=0.5）实测多为同来源模板噪声（BCG/VOG/CWL 同开头不同机制），
  **只统计不判冗余**，避免误报；
- 纯只读、不联网、不碰冻结面/三值/六字段、不注册 _LAZY、不自封等级、不写产物（仅 stdout）。

用法：
  python3.11 tools/knowledge_namespace_audit.py            # 输出 JSON 审计报告
  python3.11 tools/knowledge_namespace_audit.py --codes     # 只看代号冲突
  python3.11 tools/knowledge_namespace_audit.py --anchors   # 只看锚点别名
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = ROOT / "knowledge_index.json"

# 真机制代号：首行形如 "CRG — Capability Release Gate ..."（代号 + 破折号 + 空格 + 英文名）
CODE_CLAIM_RE = re.compile(r"^\s*([A-Z][A-Z0-9]{1,7})\s*[—–]\s+[A-Z]")
# 阶段编号前缀：首行形如 "P0-4 外部..." / "P4-5 外部..."（数字-数字，非机制代号）
PHASE_CODE_RE = re.compile(r"^\s*([A-Z]\d+)-(\d+)\s")
DOCSTRIP_RE = re.compile(r'^\s*"""\s*')


def classify_code_line(line: str) -> tuple[str, str]:
    """判定首行的代号声明类型。返回 (类型, 代号)。

    类型：'mechanism'（真机制代号，参与冲突检测）/ 'phase'（阶段编号，排除）/
    'none'（无代号声明）。
    """
    s = DOCSTRIP_RE.sub("", line or "").strip()
    m = PHASE_CODE_RE.match(s)
    if m:
        return "phase", m.group(1)
    m = CODE_CLAIM_RE.match(s)
    if m:
        return "mechanism", m.group(1)
    return "none", ""


def norm_anchor(anchor: str) -> str:
    """锚点别名归一化：去来源前缀/标点、词序排序，使字面异写归到同一簇。

    例：'本仓 ERROR.md 自洽≠有效' → '有效≠自洽'（去本仓/ERROR.md，按 token 排序）；
        'R3-2/E1 paired' 与 'E1/R3-2 paired' → 同一归一串。
    """
    s = anchor or ""
    s = re.sub(r"本仓\s*", "", s)
    s = re.sub(r"[A-Za-z0-9_]+\.md\s*", "", s)
    s = re.sub(r"[、，,（）()]", "/", s)
    tokens = [t for t in re.split(r"[\s/]+", s) if t]
    return "/".join(sorted(tokens))


def _first_line(path: Path) -> str:
    try:
        with path.open("r", encoding="utf-8") as fh:
            return fh.readline().rstrip("\n")
    except (OSError, UnicodeDecodeError):
        return ""


def _bigrams(s: str) -> set[str]:
    s = re.sub(r"\s+", "", s)
    return {s[i:i + 2] for i in range(len(s) - 1)} or {s}


def audit(idx: dict, root: Path = ROOT) -> dict:
    """对知识索引做命名空间审计，返回候选清单（全部只读）。"""
    probes = idx.get("probes", [])
    cards = idx.get("cards", [])

    # 1) 代号硬冲突：一手读源码首行（不依赖派生的 idx.code，避免编号前缀误入）
    code_map: dict[str, list[dict]] = defaultdict(list)
    phase_codes: dict[str, list[str]] = defaultdict(list)
    for p in probes:
        line = _first_line(root / "svagent" / f"{p['name']}.py")
        kind, code = classify_code_line(line)
        if kind == "mechanism":
            code_map[code].append({"probe": p["name"], "evidence": line.strip()[:100]})
        elif kind == "phase":
            phase_codes[code].append(p["name"])
    collisions = [
        {"code": c, "n": len(v), "probes": v}
        for c, v in sorted(code_map.items()) if len(v) > 1
    ]

    # 2) 锚点别名簇：归一化后多字面写法
    alias_map: dict[str, dict] = defaultdict(lambda: {"variants": set(), "cards": set()})
    for c in cards:
        a = c.get("anchor", "")
        if not a:
            continue
        key = norm_anchor(a)
        alias_map[key]["variants"].add(a)
        alias_map[key]["cards"].add(c["id"])
    aliases = [
        {"normalized": k, "variants": sorted(v["variants"]), "cards": sorted(v["cards"]), "n": len(v["variants"])}
        for k, v in sorted(alias_map.items()) if len(v["variants"]) > 1
    ]
    missing_anchor = [c["id"] for c in cards if not c.get("anchor")]

    # 3) 一源多探针：标注（不判冗余）
    aid_map: dict[str, list[str]] = defaultdict(list)
    for p in probes:
        for a in p.get("arxiv_ids", []):
            aid_map[a].append(p["name"])
    shared_sources = [
        {"arxiv_id": a, "probes": sorted(v), "n": len(v)}
        for a, v in sorted(aid_map.items()) if len(v) > 1
    ]

    # 4) summary 模板相似：只统计数量，不判冗余（避免误报）
    bgs = [(p["name"], _bigrams(p.get("summary", ""))) for p in probes if p.get("summary")]
    sim_pairs = 0
    for i in range(len(bgs)):
        a = bgs[i][1]
        for j in range(i + 1, len(bgs)):
            b = bgs[j][1]
            if not a or not b:
                continue
            if len(a & b) / len(a | b) >= 0.5:
                sim_pairs += 1

    return {
        "schema": "knowledge-namespace-audit/v1",
        "counts": {
            "probes": len(probes), "cards": len(cards),
            "mechanism_codes": len(code_map), "code_collisions": len(collisions),
            "anchor_aliases": len(aliases), "cards_missing_anchor": len(missing_anchor),
            "shared_sources": len(shared_sources), "template_similar_pairs": sim_pairs,
        },
        "code_collisions": collisions,
        "anchor_aliases": aliases,
        "cards_missing_anchor": missing_anchor,
        "shared_sources": shared_sources,
        "notes": {
            "code_collision_harm": "引用指代歧义（报告/卡片写代号无法唯一定位）；实测 --recall CRG 命中0，recall 不依赖 code，非召回歧义",
            "phase_codes_excluded": dict(phase_codes),
            "shared_sources": "同一 arXiv 被多探针引用，可能正交机制，仅标注不判冗余",
            "template_similar": "Jaccard>=0.5 多为同来源模板噪声（如 BCG/VOG/CWL），只统计不判冗余",
            "anchor_missing": "卡无 '→ 锚点' 结构，属显式文本事实，不臆造补锚点",
        },
        "boundary": "只读候选清单，不自动合并/改名/删除；终裁权在用户；不碰冻结面/三值/六字段；不注册_LAZY",
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="知识命名空间审计（自组织第一步）")
    ap.add_argument("--codes", action="store_true", help="只看代号冲突")
    ap.add_argument("--anchors", action="store_true", help="只看锚点别名")
    args = ap.parse_args()

    if not INDEX_PATH.exists():
        print("索引不存在，请先 knowledge_cycle.py --build", file=sys.stderr)
        return 2
    idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))
    r = audit(idx)
    if args.codes:
        out = {"counts": r["counts"], "code_collisions": r["code_collisions"],
               "notes": {"code_collision_harm": r["notes"]["code_collision_harm"],
                         "phase_codes_excluded": r["notes"]["phase_codes_excluded"]}}
    elif args.anchors:
        out = {"counts": r["counts"], "anchor_aliases": r["anchor_aliases"],
               "cards_missing_anchor": r["cards_missing_anchor"]}
    else:
        out = r
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
