#!/usr/bin/env python3
"""元原则凝炼器（Knowledge Distill）—— 知识自进化第一步（v1.0，2026-12-10）。

背景：用户 2026-12-10 指出"光审视不够，要自动化运行的基础上，总结凝炼出更基础更
泛化的东西"。§4S597 的 KNA 只审视命名（候选清单），本工具把散落在 375 探针显式文本
里的重复治理纪律，**归纳凝炼**成少数几条基础泛化元原则——让知识从"一个个具体探针"
升华为"可复用的底层纪律谱"。

凝炼方法（诚实口径）：
- 词表**双重来源**：每条元原则的 regex 对应 AGENTS.md §1 不可破红线 + 探针高频纪律；
  词表是**预设的**，不是从文本无监督学出的——声明局限：可能有未覆盖的原则（负面断言覆盖律）。
- 统计口径：逐探针扫源文件前 4000 字，判"该原则词是否在该探针出现"（按探针计数，
  非按出现次数，避免单探针刷频）；覆盖率 = 命中探针数 / 有文本探针数。
- 输出：knowledge_principles.json（派生产物，入 manifest），含元原则谱（降序）、
  每条的代表探针与证据路径、覆盖统计、诚实边界。

定位：
- **归纳不是理解**：词频归纳出的"基础纪律"是显式文本事实，不臆造语义、不宣称已"理解"探针；
- 纯只读（除 --build 写 knowledge_principles.json 派生产物）、不联网、不碰冻结面/三值/六字段、
  不注册 _LAZY、不自封等级、终裁权在用户；
- 凝炼出的元原则**不是新判据、不进 verdict、不编译门禁**，只是可复用的知识凝炼。

用法：
  python3.11 tools/knowledge_distill.py              # 从 knowledge_index.json 读探针，输出凝炼报告
  python3.11 tools/knowledge_distill.py --build      # 写 knowledge_principles.json 派生产物
  python3.11 tools/knowledge_distill.py --top 5      # 只看前 N 条元原则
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
OUT_PATH = ROOT / "knowledge_principles.json"
PROBE_DIR = ROOT / "svagent"

# 元原则词表：双重来源（治理层红线锚定 + 探针高频显式纪律）
# 每条：(原则名, regex, AGENTS.md §1 对应红线编号, 凝炼来源说明)
PRINCIPLES = [
    ("只读不越界", r"纯只读|只读|不写外部|不联网|不发网络", "L1内核不联网/L5系统安全", "探针 docstring 高频纪律"),
    ("不自封等级", r"不自封|never_self_declare|不自封L3|不自封L5|不封L3|不封L5", "L3判定边界", "探针 docstring 高频纪律"),
    ("终裁权归用户", r"终裁权|裁定权.{0,4}用户|终局裁定|裁定权在用户", "L3判定边界", "探针 docstring 高频纪律"),
    ("不进verdict/不编译门禁", r"不进 verdict|不进verdict|不进判据|不编译.{0,4}门禁|不进判定", "L3判定边界", "探针 docstring 高频纪律"),
    ("六字段固定", r"六字段|verdict_unchanged|ambient_still_zero", "L3判定边界", "探针 docstring 高频纪律"),
    ("一手出处/证据链", r"一手出处|一手来源|一手取证|abs逐字|逐字原文|SHA.{0,3}落盘", "L7证据链", "探针 docstring 高频纪律"),
    ("严格去重", r"严格去重|零命中|非同构|全仓.{0,4}grep", "L7证据链", "探针 docstring 高频纪律"),
    ("自洽≠有效", r"自洽.{0,2}有效|self.consistent.{0,20}valid", "L7证据链", "探针 docstring 高频纪律"),
    ("paired双侧/双向", r"paired|双侧|双向|net gain.{0,10}no lost", "L7证据链/L3边界", "探针 docstring 高频纪律"),
    ("负向自咬/可证伪", r"负向自咬|可证伪|自咬|盲区", "L8判据自咬", "探针 docstring 高频纪律"),
    ("数字折价", r"数字折价|不采信|publisher.{0,8}折价|百分比仅背景", "L7证据链", "探针 docstring 高频纪律"),
]

SCAN_CHARS = 4000


def _text_of(name: str) -> str:
    p = PROBE_DIR / f"{name}.py"
    try:
        return p.read_text(encoding="utf-8")[:SCAN_CHARS]
    except (OSError, UnicodeDecodeError):
        return ""


def _sha16(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()[:16]
    except OSError:
        return ""


def distill(idx: dict | None = None) -> dict:
    """从探针显式文本归纳凝炼元原则谱。idx 缺省时现场读 knowledge_index.json。"""
    if idx is None:
        if not INDEX_PATH.exists():
            print("索引不存在，请先 knowledge_cycle.py --build", file=sys.stderr)
            sys.exit(2)
        idx = json.loads(INDEX_PATH.read_text(encoding="utf-8"))

    probe_names = [p["name"] for p in idx.get("probes", [])]
    texts = {n: _text_of(n) for n in probe_names}
    scanned = [n for n in probe_names if texts[n]]  # 有文本的探针（分母）

    spectrum = []
    for name, pattern, redline, source in PRINCIPLES:
        rx = re.compile(pattern)
        hits = [n for n in scanned if rx.search(texts[n])]
        # 代表探针：取前 5 个（按索引顺序），附证据路径
        reps = [{"probe": n, "evidence": f"svagent/{n}.py"} for n in hits[:5]]
        spectrum.append({
            "principle": name,
            "redline_anchor": redline,
            "source_note": source,
            "regex": pattern,
            "n_probes": len(hits),
            "coverage": round(len(hits) / len(scanned), 4) if scanned else 0.0,
            "representative_probes": reps,
        })
    spectrum.sort(key=lambda x: -x["n_probes"])

    # 凝炼总结：高频元原则（>=30% 探针覆盖）视为"基础泛化纪律"
    core = [s["principle"] for s in spectrum if s["coverage"] >= 0.30]
    return {
        "schema": "knowledge-principles/v1",
        "method": "词频归纳（预设词表，双重来源=治理红线+探针高频显式纪律）；非无监督语义理解",
        "counts": {
            "probes_total": len(probe_names),
            "probes_scanned": len(scanned),
            "principles_checked": len(PRINCIPLES),
            "core_principles": len(core),
        },
        "core_principles": core,
        "spectrum": spectrum,
        "boundary": {
            "not_verdict": "凝炼元原则不是新判据、不进 verdict、不编译门禁、不翻三值/六字段",
            "predefined_vocab": "词表预设，可能未覆盖全部治理纪律；未命中不等于不存在（负面断言覆盖律）",
            "inductive_not_semantic": "词频归纳显式文本事实，不宣称已语义理解探针",
            "readonly": "只读（--build 仅写派生产物 knowledge_principles.json）；不联网、不碰冻结面、不注册_LAZY",
            "autonomy": "终裁权在用户，不自封等级",
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="元原则凝炼器（知识自进化第一步）")
    ap.add_argument("--build", action="store_true", help="写 knowledge_principles.json 派生产物")
    ap.add_argument("--top", type=int, default=0, help="只看前 N 条元原则")
    args = ap.parse_args()

    r = distill()
    if args.top:
        r = dict(r)
        r["spectrum"] = r["spectrum"][:args.top]
    if args.build:
        OUT_PATH.write_text(json.dumps(r, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({"built": True, "counts": r["counts"],
                          "core_principles": r["core_principles"],
                          "sha256_16": _sha16(OUT_PATH)}, ensure_ascii=False))
    else:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
