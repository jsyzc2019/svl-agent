#!/usr/bin/env python3
"""知识自循环索引 + 召回 + 去重 + 真空检测 + 增量入库 + 知识卡（基础设施 v1.1，2026-12-10）。

背景：用户 2026-12-10 建议「强化内在的自学习→自进化→自组织能力，把沉淀的知识和
技能高效自循环起来」。本仓已沉淀 375 探针 / 347 篇一手 / 12 取证目录 / 2620 行账本，
但没有任何机器可读索引——每一轮选题开头都要手工 grep 去重、找同构、查锚点、查在办项，
沉淀是"死的"。本工具把这些重复动作收敛为一条命令，是知识自循环的第一步（索引+召回）。

v1.1 增量（2026-12-10，用户"赞成你的倾向"，承接自学习环节）：
- `--sync` 增量入库：现场 SHA 与索引缓存对比，分 added/changed/removed；未变条目沿用
  索引缓存（真正跳过重解析），只有变更条目才重解析；`--sync --apply` 才写回产物。
- 知识卡抽取：从探针 docstring 显式"机制"段抽 `- X1 方法：适用条件 → 本仓锚点`，
  形成顶层 `cards`（方法→适用条件→锚点→出处），`--cards` 按方法/条件/锚点检索。
- 抽出单源解析函数 `_parse_probe/_parse_report/_parse_forensic`，build 与 sync 共用，
  避免两套口径。

定位（诚实边界）：
- 这是**索引与召回 + 增量入库基础设施**，不是自学习/自进化/自组织的完整闭环；
- 抽取的是 docstring/报告中已显式写出的结构化信息（arXiv ID/出处/机制条目），不臆造；
- 知识卡只来自显式"机制"段且匹配 `代号+序号` 的条目，无该结构的探针不产卡；
- 纯只读（除 --build / --sync --apply 写 knowledge_index.json 产物）、不联网、不碰冻结面、
  不翻三值；不注册 _LAZY、不定义 live_regression、不自封等级；终裁权在用户。

模式：
  python3.11 tools/knowledge_cycle.py --build     # 全量重建 knowledge_index.json（写产物）
  python3.11 tools/knowledge_cycle.py --auto      # 自动运行：增量入库→KNA审计→凝炼→gaps→元原则反哺预检（只读预览）
  python3.11 tools/knowledge_cycle.py --auto --apply  # 自动运行并写回索引+凝炼产物
  python3.11 tools/knowledge_cycle.py --sync      # 增量入库预览（只读，输出 added/changed/removed）
  python3.11 tools/knowledge_cycle.py --sync --apply  # 增量入库写回（只更新变更条目）
  python3.11 tools/knowledge_cycle.py --cards 谦逊   # 按方法/条件/锚点检索知识卡
  python3.11 tools/knowledge_cycle.py --dedup 2610.12360   # 查某论文ID是否已沉淀、在哪
  python3.11 tools/knowledge_cycle.py --recall 谦逊        # 关键词召回相关探针/报告/取证
  python3.11 tools/knowledge_cycle.py --gaps               # 在办项 vs 探针覆盖，标真空
  python3.11 tools/knowledge_cycle.py --stats             # 沉淀资产统计
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
INDEX_PATH = ROOT / "knowledge_index.json"

ARXIV_RE = re.compile(r"arXiv:(\d{4}\.\d{4,5})")
# 机制代号：全大写下划线词，或形如 XXX.YYY 的代码
CODE_RE = re.compile(r"\b([A-Z][A-Z0-9]{2,}(?:_[A-Z0-9]+)*)\b")
# 知识卡：探针 docstring "机制"段内形如 "- S1 方法名：适用条件 → 本仓锚点" 的条目
MECH_HEADER_RE = re.compile(r"机制[（(]")
MECH_SECTION_END_RE = re.compile(r"^\s*(严格去重|纪律|一手出处|一手来源|边界|去重)[（(：:]")
MECH_ITEM_RE = re.compile(r"^\s*[-*•]\s+([A-Z]\d{1,2})\s+(.+?)\s*[：:]\s*(.+?)\s*$")
ANCHOR_RE = re.compile(r"（\s*→\s*(.+?)\s*）")

# 在办项关键词 → 探针覆盖关键词（用于 gaps 检测；一词多义用同义集合）
WORK_ITEM_PROBES = {
    "自组织生长/自运维": ["growth", "self_evolving", "self_sustain", "heartbeat", "daemon"],
    "递归自我改进RSI": ["self_evolving", "recursive", "rsi", "improvement_memory", "self_refine"],
    "记忆库/记忆治理": ["memory", "consolidation", "provenance", "scope", "curation"],
    "自我验证/知边界": ["verif", "self_verification", "proof", "boundary", "blindspot"],
    "技能演化/供需校准": ["skill", "admission", "calibration", "lifecycle", "retention"],
    "多智能体编排/异步": ["swarm", "orchestrat", "delegat", "async", "multi_agent"],
    "上下文/检索工程": ["context", "retriev", "ctx", "recall_recheck"],
    "OOD paired 验证": ["paired", "ood", "out_of_distribution", "held_out"],
    "双向阈值发版门槛": ["bidirectional", "release_gate", "threshold", "paired_release"],
    "术语消歧/构念效度": ["disambiguation", "terminology", "namespace", "construct_validity"],
}

# 三类源的键字段与 sha 字段（build/sync 共用口径）
SOURCE_META = {
    "probes": {"key": "name", "sha": "sha256_16"},
    "reports": {"key": "name", "sha": "sha256_16"},
    "forensics": {"key": "dir", "sha": "sha256_16"},
}


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except (UnicodeDecodeError, OSError):
        return ""


def _docstring_first_block(text: str) -> str:
    """取模块 docstring（三引号内）首 1400 字。"""
    m = re.search(r'"""(.{0,1400})', text, re.S)
    return m.group(1) if m else text[:1200]


def _extract_cards(text: str, source_probe: str, arxiv_ids: list[str]) -> list[dict]:
    """从探针 docstring 的显式"机制"段抽知识卡（方法→适用条件→锚点）。

    只收匹配 `代号+序号`（如 S1/A3/E12）且位于"机制（...）"段内的条目；
    段内遇到"严格去重/纪律/..."等段标题即停止。无该结构的探针返回空列表。
    """
    cards: list[dict] = []
    in_mech = False
    for ln in text.splitlines():
        if MECH_HEADER_RE.search(ln):
            in_mech = True
            continue
        if in_mech and MECH_SECTION_END_RE.match(ln):
            in_mech = False
        if not in_mech:
            continue
        m = MECH_ITEM_RE.match(ln)
        if not m:
            continue
        code, method, rest = m.groups()
        am = ANCHOR_RE.search(rest)
        anchor = am.group(1).strip() if am else ""
        body = ANCHOR_RE.sub("", rest).strip().rstrip("；;。,")
        if "→" in body:
            condition, action = (x.strip() for x in body.split("→", 1))
        else:
            condition, action = body, ""
        cards.append({
            "id": f"{source_probe}-{code}",
            "source_probe": source_probe,
            "method_code": code,
            "method": method.strip()[:60],
            "condition": condition[:160],
            "action": action[:160],
            "anchor": anchor[:80],
            "arxiv_ids": arxiv_ids,
            "raw": ln.strip()[:240],
        })
    return cards


def _parse_probe(p: Path) -> dict:
    text = _read_text(p)
    head = _docstring_first_block(text)
    ids = sorted(set(ARXIV_RE.findall(head)))
    has_source = bool(re.search(r"一手出处|一手来源|来源[（:]|出处[（:]", head))
    m = re.match(r"\s*([A-Z][A-Z0-9]{1,7})\s*[—\-]", head)
    code = m.group(1) if m else ""
    first_line = head.split("\n", 1)[0].strip()
    summary = re.sub(r"^[A-Z]{2,8}\s*[—\-]\s*", "", first_line)
    summary = re.sub(r"（[^）]*）", "", summary).strip()[:120]
    return {
        "name": p.stem, "arxiv_ids": ids, "has_primary_source": has_source,
        "code": code, "summary": summary, "sha256_16": _sha256(p)[:16],
    }


def _parse_report(p: Path) -> dict:
    text = _read_text(p)
    ids = sorted(set(ARXIV_RE.findall(text[:3000])))
    title = ""
    for line in text.splitlines():
        if line.startswith("# "):
            title = line[2:].strip()[:100]
            break
    return {"name": p.name, "title": title, "arxiv_ids": ids, "sha256_16": _sha256(p)[:16]}


def _parse_forensic(d: Path) -> dict:
    prereg = d / "prereg.json"
    meta = {}
    if prereg.exists():
        try:
            meta = json.loads(_read_text(prereg))
        except json.JSONDecodeError:
            meta = {}
    files = sorted(x.name for x in d.iterdir() if x.is_file())
    # 目录级 sha：对目录内每个文件的字节 sha 再取 sha，反映目录内容变化
    digest = hashlib.sha256()
    for name in files:
        digest.update(name.encode("utf-8"))
        digest.update(_sha256(d / name).encode("ascii"))
    return {
        "dir": d.name, "round": meta.get("round", ""), "task": meta.get("task", "")[:160],
        "prereg_sha": meta.get("sha256", "")[:16], "files": files,
        "sha256_16": digest.hexdigest()[:16],
    }


def _parse_work_items() -> list[str]:
    work = _read_text(ROOT / "WORK_ITEMS.md")
    items = []
    for line in work.splitlines():
        m = re.match(r"\|\s*\*\*(.+?)\*\*\s*\|", line)
        if m:
            items.append(m.group(1).strip())
    return items


def _scan_sources() -> dict[str, dict[str, str]]:
    """现场扫描三类源的 {key: sha16}（探针/报告/取证目录）。"""
    return {
        "probes": {p.stem: _sha256(p)[:16] for p in sorted((ROOT / "svagent").glob("*.py"))},
        "reports": {p.name: _sha256(p)[:16] for p in sorted(ROOT.glob("*.md"))},
        "forensics": {d.name: _parse_forensic(d)["sha256_16"]
                      for d in sorted((ROOT / "audit_external").iterdir()) if d.is_dir()},
    }


def _make_index(probes: list[dict], reports: list[dict], forensics: list[dict],
                work_items: list[str], cards: list[dict], note: str) -> dict:
    all_ids = sorted({i for p in probes for i in p["arxiv_ids"]} |
                     {i for r in reports for i in r["arxiv_ids"]} |
                     {i for c in cards for i in c["arxiv_ids"]})
    return {
        "schema": "knowledge-cycle-index/v1",
        "built_note": note,
        "counts": {
            "probes": len(probes), "reports": len(reports),
            "forensics": len(forensics), "work_items": len(work_items),
            "cards": len(cards), "unique_arxiv": len(all_ids),
            "probes_with_source": sum(1 for p in probes if p["has_primary_source"]),
            "probes_with_cards": len({c["source_probe"] for c in cards}),
        },
        "probes": probes, "reports": reports, "forensics": forensics,
        "cards": cards, "work_items": work_items, "all_arxiv_ids": all_ids,
    }


def build() -> dict:
    """全量扫描沉淀，生成知识索引（含知识卡）。"""
    probes = [_parse_probe(p) for p in sorted((ROOT / "svagent").glob("*.py"))]
    reports = [_parse_report(p) for p in sorted(ROOT.glob("*.md"))]
    forensics = [_parse_forensic(d) for d in sorted((ROOT / "audit_external").iterdir())
                 if d.is_dir()]
    work_items = _parse_work_items()
    cards: list[dict] = []
    for p in probes:
        cards.extend(_extract_cards(_read_text(ROOT / "svagent" / f"{p['name']}.py"),
                                    p["name"], p["arxiv_ids"]))
    return _make_index(probes, reports, forensics, work_items, cards,
                       "扫描探针docstring/报告/取证目录现场抽取；只读派生，--build 全量重建")


def _load_index() -> dict:
    if not INDEX_PATH.exists():
        print("索引不存在，请先 --build", file=sys.stderr)
        sys.exit(2)
    return json.loads(_read_text(INDEX_PATH))


def _parse_one(kind: str, key: str) -> dict:
    if kind == "probes":
        return _parse_probe(ROOT / "svagent" / f"{key}.py")
    if kind == "reports":
        return _parse_report(ROOT / key)
    return _parse_forensic(ROOT / "audit_external" / key)


def sync(apply: bool = False) -> dict:
    """增量入库：现场 SHA 对比索引缓存；未变沿用缓存，只重解析变更条目。

    默认只读（返回 diff 预览）；apply=True 才写回 knowledge_index.json。
    """
    idx = _load_index()
    current = _scan_sources()
    changes: dict[str, dict[str, list[str]]] = {}
    new_collections: dict[str, list[dict]] = {}
    unchanged_keys: dict[str, set[str]] = {}

    for kind, meta in SOURCE_META.items():
        kf, sf = meta["key"], meta["sha"]
        old_map = {e[kf]: e for e in idx.get(kind, [])}
        added: list[str] = []
        changed: list[str] = []
        merged: list[dict] = []
        unchanged: set[str] = set()
        for key in sorted(current[kind]):
            sha = current[kind][key]
            old = old_map.get(key)
            if old is not None and old.get(sf) == sha:
                merged.append(old)          # 未变：沿用缓存（真正增量，跳过重解析）
                unchanged.add(key)
            else:
                merged.append(_parse_one(kind, key))  # 新增/变更：只解析这一项
                (added if old is None else changed).append(key)
        removed = [k for k in old_map if k not in current[kind]]
        new_collections[kind] = merged
        unchanged_keys[kind] = unchanged
        changes[kind] = {"added": added, "changed": changed, "removed": removed}

    # 知识卡：未变探针沿用其旧卡（真增量），新增/变更探针才重抽
    old_cards = idx.get("cards", [])
    cards: list[dict] = []
    for p in new_collections["probes"]:
        if p["name"] in unchanged_keys["probes"]:
            cards.extend(c for c in old_cards if c["source_probe"] == p["name"])
        else:
            cards.extend(_extract_cards(
                _read_text(ROOT / "svagent" / f"{p['name']}.py"),
                p["name"], p["arxiv_ids"]))

    new_idx = _make_index(
        new_collections["probes"], new_collections["reports"], new_collections["forensics"],
        idx.get("work_items", _parse_work_items()), cards,
        "增量入库：未变条目沿用缓存、仅变更条目重解析；--sync --apply 写回（v1.1）")

    total_changed = sum(len(v["added"]) + len(v["changed"]) + len(v["removed"])
                        for v in changes.values())
    result = {
        "mode": "apply" if apply else "preview",
        "changed_entries": total_changed,
        "changes": changes,
        "counts": new_idx["counts"],
        "old_counts": idx.get("counts", {}),
    }
    if apply:
        INDEX_PATH.write_text(json.dumps(new_idx, ensure_ascii=False, indent=2) + "\n",
                              encoding="utf-8")
        result["written"] = True
        result["sha256_16"] = _sha256(INDEX_PATH)[:16]
    else:
        result["written"] = False
    return result


def auto_cycle(apply: bool = False) -> dict:
    """自动运行知识自循环：增量入库 → KNA 审计 → 凝炼 → gaps → 元原则反哺预检。

    一键自洽运行，让"审视 + 凝炼 + 反哺"成为机制而非人工逐步触发（用户 2026-12-10
    "自动化运行基础上凝炼更基础泛化东西" + 授权"让 8 条元原则反过来活起来"）。默认只读；
    apply=True 仅让增量入库写回索引并落 knowledge_principles.json。标准 import，不联网、不 spawn。
    """
    # 能力由独立模块实现，函数内 import 避免顶层耦合与循环依赖
    import knowledge_namespace_audit as kna
    import knowledge_distill as kd
    import principle_preflight as ppf

    sync_result = sync(apply=False)  # 编排中先只读预览，写盘由 apply 统一决定
    idx = INDEX_PATH.read_text(encoding="utf-8")
    idx = json.loads(idx)
    audit_result = kna.audit(idx)
    distill_result = kd.distill(idx)
    gaps_result = gaps(idx)

    # 元原则反哺：新探针（added/changed）才做覆盖画像；无增量则全量基线
    probe_delta = sync_result.get("changes", {}).get("probes", {})
    new_probes = list(probe_delta.get("added", [])) + list(probe_delta.get("changed", []))
    preflight_targets = new_probes if new_probes else None
    preflight_result = ppf.preflight(targets=preflight_targets, idx=idx)

    if apply:
        # 增量入库写回 + 凝炼产物落盘
        sync_result = sync(apply=True)
        kd.OUT_PATH.write_text(json.dumps(distill_result, ensure_ascii=False, indent=2) + "\n",
                               encoding="utf-8")
    return {
        "schema": "knowledge-auto-cycle/v1",
        "mode": "apply" if apply else "preview",
        "steps": ["sync", "audit(KNA)", "distill", "gaps", "preflight(PPF)"],
        "sync": {"changed_entries": sync_result["changed_entries"], "written": sync_result["written"]},
        "audit": {"counts": audit_result["counts"], "code_collisions": len(audit_result["code_collisions"]),
                  "anchor_aliases": len(audit_result["anchor_aliases"])},
        "distill": {"counts": distill_result["counts"], "core_principles": distill_result["core_principles"]},
        "gaps": {"blank": len(gaps_result["blank"]), "partial": len(gaps_result["partial"])},
        "preflight": {"scope": "delta" if new_probes else "baseline",
                      "probes_checked": preflight_result["counts"]["probes_checked"],
                      "rarely_exemplified": [g["principle"] for g in preflight_result["principle_coverage"]
                                             if g["rarely_exemplified"]]},
        "boundary": "只读预览；apply 仅写 knowledge_index.json + knowledge_principles.json 派生产物；不碰冻结面/三值、不注册_LAZY、不自封；预检只出覆盖画像不打分不进 verdict；终裁权在用户",
    }


def cards(query: str, idx: dict) -> dict:
    """按方法/适用条件/锚点/出处检索知识卡。"""
    low = query.strip().lower()
    hits = [c for c in idx.get("cards", [])
            if low in c["method"].lower() or low in c["condition"].lower()
            or low in c["anchor"].lower() or low in c["action"].lower()
            or low in c["source_probe"].lower()]
    return {"query": query, "n": len(hits), "cards": hits[:30],
            "note": "方法→适用条件→动作→本仓锚点，均抽自探针显式机制段；未命中不代表真空，可换关键词"}


def dedup(query: str, idx: dict) -> dict:
    """查论文ID/关键词是否已沉淀。"""
    q = query.strip()
    hits = []
    id_match = ARXIV_RE.fullmatch("arXiv:" + q) or ARXIV_RE.fullmatch(q)
    if id_match:
        aid = id_match.group(1)
        for p in idx["probes"]:
            if aid in p["arxiv_ids"]:
                hits.append({"type": "probe", "name": p["name"], "code": p["code"]})
        for r in idx["reports"]:
            if aid in r["arxiv_ids"]:
                hits.append({"type": "report", "name": r["name"]})
    else:
        low = q.lower()
        for p in idx["probes"]:
            if low in p["name"].lower() or low in p["summary"].lower():
                hits.append({"type": "probe", "name": p["name"], "code": p["code"]})
        for r in idx["reports"]:
            if low in r["name"].lower() or low in r["title"].lower():
                hits.append({"type": "report", "name": r["name"]})
    return {"query": q, "already_sedimented": bool(hits), "n_hits": len(hits), "hits": hits[:20]}


def recall(query: str, idx: dict) -> dict:
    """关键词召回相关探针/报告/取证。"""
    low = query.strip().lower()
    probes = [p for p in idx["probes"]
              if low in p["name"].lower() or low in p["summary"].lower()
              or low in " ".join(p["arxiv_ids"])]
    reports = [r for r in idx["reports"]
               if low in r["name"].lower() or low in r["title"].lower()
               or low in " ".join(r["arxiv_ids"])]
    forensics = [f for f in idx["forensics"]
                 if low in f["dir"].lower() or low in f["task"].lower()]
    return {"query": query, "probes": probes[:20], "reports": reports[:20],
            "forensics": forensics[:20], "n": len(probes) + len(reports) + len(forensics)}


def gaps(idx: dict) -> dict:
    """对照 WORK_ITEMS 在办项关键词与探针文件名/摘要，标出无覆盖的真空。"""
    corpus = " ".join(p["name"].lower() + " " + p["summary"].lower()
                      for p in idx["probes"])
    result = []
    for item, kws in WORK_ITEM_PROBES.items():
        covered = [k for k in kws if k.lower() in corpus]
        uncovered = [k for k in kws if k.lower() not in corpus]
        status = "full" if not uncovered else ("partial" if covered else "blank")
        result.append({
            "work_item": item, "covered_by": covered, "uncovered": uncovered,
            "has_probe": bool(covered), "status": status,
        })
    return {
        "checked": len(result),
        "blank": [r for r in result if r["status"] == "blank"],
        "partial": [r["work_item"] for r in result if r["status"] == "partial"],
        "items": result,
        "note": "blank=该在办项无探针覆盖；partial=部分子维度无专门探针（可选题真空）；full=全部子维度有覆盖",
    }


def stats(idx: dict) -> dict:
    c = idx["counts"]
    return {"counts": c,
            "dedup_ready_ids": len(idx["all_arxiv_ids"]),
            "index_sha256_16": _sha256(INDEX_PATH)[:16]}


def main() -> int:
    ap = argparse.ArgumentParser(description="知识自循环索引+召回+去重+真空+增量入库+知识卡")
    ap.add_argument("--build", action="store_true", help="全量重建 knowledge_index.json（写产物）")
    ap.add_argument("--sync", action="store_true", help="增量入库预览（只读，输出 added/changed/removed）")
    ap.add_argument("--apply", action="store_true", help="配合 --sync/--auto 写回索引与凝炼产物")
    ap.add_argument("--auto", action="store_true", help="自动运行知识自循环：增量入库→命名空间审计→元原则凝炼→gaps")
    ap.add_argument("--cards", metavar="关键词", help="按方法/条件/锚点检索知识卡")
    ap.add_argument("--dedup", metavar="论文ID/关键词")
    ap.add_argument("--recall", metavar="关键词")
    ap.add_argument("--gaps", action="store_true", help="在办项真空检测")
    ap.add_argument("--stats", action="store_true", help="沉淀资产统计")
    args = ap.parse_args()

    if args.apply and not (args.sync or args.auto):
        print("--apply 只能配合 --sync 或 --auto 使用", file=sys.stderr)
        return 2

    if args.build:
        idx = build()
        INDEX_PATH.write_text(json.dumps(idx, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"built": True, "counts": idx["counts"],
                          "sha256_16": _sha256(INDEX_PATH)[:16]}, ensure_ascii=False))
        return 0

    if args.sync:
        print(json.dumps(sync(apply=args.apply), ensure_ascii=False, indent=2))
        return 0

    if args.auto:
        print(json.dumps(auto_cycle(apply=args.apply), ensure_ascii=False, indent=2))
        return 0

    idx = _load_index()
    if args.cards:
        print(json.dumps(cards(args.cards, idx), ensure_ascii=False, indent=2))
    elif args.dedup:
        print(json.dumps(dedup(args.dedup, idx), ensure_ascii=False, indent=2))
    elif args.recall:
        print(json.dumps(recall(args.recall, idx), ensure_ascii=False, indent=2))
    elif args.gaps:
        print(json.dumps(gaps(idx), ensure_ascii=False, indent=2))
    elif args.stats:
        print(json.dumps(stats(idx), ensure_ascii=False, indent=2))
    else:
        ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
