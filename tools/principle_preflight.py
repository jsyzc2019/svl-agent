#!/usr/bin/env python3
"""元原则反哺预检器（Principle Preflight, PPF）—— 知识自进化第二步（v1.0，2026-12-10）。

背景：用户 2026-12-10 授权"让凝炼出的 8 条元原则反过来活起来"。§4S598 的
knowledge_distill 把散落在探针显式文本里的重复治理纪律凝炼成 8 条核心元原则
（knowledge_principles.json）。但凝炼产物只是"结论"，躺在仓库里不产生作用。本工具
让元原则**反哺**：对探针（尤其增量新增/变更的探针）做纪律声明完整性预检，把凝炼出的
原则变成可复用的"体检表"。

诚实口径（关键，不可放水）：
- **单一词表源**：直接 import knowledge_distill.PRINCIPLES 与 SCAN_CHARS，core 原则
  取自 knowledge_principles.json 的 core_principles——绝不另造词表，避免与凝炼口径漂移
  （锚点 miss 教训：判据必须自洽于一手源）。
- **这是覆盖画像，不是合规体检**：8 条元原则是从全仓凝炼出的"基础纪律谱"，本就不是
  要求单个探针全部声明的检查表（能力研究探针如 ai_text_detect 讲的是判别机制、不含
  "不自封/终裁权"等治理词，是语义正确的）。因此输出"每个探针显式命中哪些原则"的
  声明画像（供归档/检索/对照），不打分、不排名优劣、不出"违规候选"。"未命中"仅表示
  显式文本未出现该原则词，不等于探针违反该纪律（负面断言覆盖律：声明工具与覆盖范围）。
- **元反馈才是核心价值**：principle_gap_freq 统计"哪条核心原则最少被探针显式体现"——
  极少被体现的原则可能是过度泛化的凝炼产物或本就该少数探针承载，这条反馈可回头修正
  凝炼词表/期望，形成"凝炼→预检→再凝炼"闭环。这是让元原则"活起来"的真正机制。

定位：
- 纯只读：不写任何文件、不联网、不 spawn、不碰冻结面/三值/六字段、不注册 _LAZY；
- 元原则不是新判据：预检结果**不进 verdict、不编译门禁、不翻三值/六字段、不自封等级**；
- 终裁权在用户：产出候选清单供人工审视，不自动合并/改名/删除/修补任何探针。

用法：
  python3.11 tools/principle_preflight.py                    # 全量探针预检（覆盖画像 + 元反馈）
  python3.11 tools/principle_preflight.py --probe <name>     # 单探针预检
  python3.11 tools/principle_preflight.py --targets-file f   # 批量（文件每行一个探针名，供 --auto 增量对接）
  python3.11 tools/principle_preflight.py --top 10           # 只看前 N 个探针（按命中原则数升序）
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

# 单一词表源：直接复用凝炼器词表与扫描口径，零漂移
import knowledge_distill as kd  # noqa: E402

INDEX_PATH = ROOT / "knowledge_index.json"
PRINCIPLES_PATH = ROOT / "knowledge_principles.json"

SCHEMA = "principle-preflight/v1"


def _load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def core_principles() -> list[dict]:
    """从凝炼产物 core_principles 取核心原则（覆盖≥30%），带 regex/红线锚定。

    若产物缺失则现场用 kd.distill 计算（同样单一词表源），保证口径始终一致。
    """
    if PRINCIPLES_PATH.exists():
        data = _load_json(PRINCIPLES_PATH)
        core_names = set(data.get("core_principles", []))
        spec = [s for s in data.get("spectrum", []) if s["principle"] in core_names]
        if spec:
            return spec
    # 兜底：现场凝炼（不写盘）
    data = kd.distill(_load_json(INDEX_PATH))
    core_names = set(data["core_principles"])
    return [s for s in data["spectrum"] if s["principle"] in core_names]


def preflight(targets: list[str] | None = None, idx: dict | None = None) -> dict:
    """对目标探针做核心元原则声明完整性预检（纯只读）。

    targets 缺省 = 索引全部探针；传入则只检指定探针（增量新增/变更对接）。
    """
    if idx is None:
        idx = _load_json(INDEX_PATH)
    all_probes = [p["name"] for p in idx.get("probes", [])]
    targets = list(dict.fromkeys(targets)) if targets else all_probes
    # 只检索引内存在的探针（不臆造未知探针的证据）
    targets = [n for n in targets if n in set(all_probes)]

    specs = core_principles()
    compiled = [(s["principle"], re.compile(s["regex"]), s["redline_anchor"]) for s in specs]

    checks = []
    gap_freq: dict[str, int] = {s["principle"]: 0 for s in specs}
    for name in targets:
        text = kd._text_of(name)  # 复用凝炼器同一扫描口径（前 4000 字）
        declared, undeclared = [], []
        for principle, rx, _anchor in compiled:
            (declared if rx.search(text) else undeclared).append(principle)
        for p in undeclared:
            gap_freq[p] += 1
        checks.append({
            "probe": name,
            "evidence": f"svagent/{name}.py",
            "declared": declared,
            "undeclared": undeclared,
            "n_undeclared": len(undeclared),
            "n_declared": len(declared),
        })

    # 按"显式命中原则数"升序排：命中少的在前（便于观察画像分布，非优劣排名）
    checks.sort(key=lambda x: (x["n_declared"], x["probe"]))
    all_hit = [c for c in checks if c["n_undeclared"] == 0]
    # 元反馈：最少被显式体现的原则（候选过度泛化 / 少数探针专承载）
    gap_ranked = sorted(gap_freq.items(), key=lambda x: x[1])

    return {
        "schema": SCHEMA,
        "method": "以凝炼出的核心元原则为对照表，输出每个探针显式命中哪些原则的覆盖画像；单一词表源=knowledge_distill.PRINCIPLES",
        "vocab_source": "knowledge_distill.PRINCIPLES + knowledge_principles.json:core_principles（零漂移）",
        "counts": {
            "probes_checked": len(targets),
            "core_principles": len(specs),
            "all_principles_hit": len(all_hit),
            "total_hits": sum(c["n_declared"] for c in checks),
        },
        "profile": checks,  # 覆盖画像（中性事实，非合规体检/非违规候选）
        "principle_coverage": [
            {"principle": p, "n_probes_hit": len(targets) - n, "n_probes": len(targets),
             "rarely_exemplified": (len(targets) - n) <= len(targets) * 0.25}
            for p, n in gap_ranked
        ],
        "boundary": {
            "profile_not_audit": "这是覆盖画像不是合规体检：8 条是全仓凝炼的基础纪律谱，本就不要求单探针全部声明；能力研究探针不含治理词是语义正确的",
            "undeclared_not_violation": "未显式声明≠违反：'未命中'仅表示显式文本未出现该原则词，不等于探针违反纪律",
            "coverage_tool": "检查工具=knowledge_distill.PRINCIPLES 预设正则扫探针源文件前4000字；词表预设，未覆盖的原则查不到（负面断言覆盖律）",
            "not_verdict": "预检结果不进 verdict、不编译门禁、不翻三值/六字段、不自封等级",
            "readonly": "纯只读，不写任何文件、不联网、不 spawn、不碰冻结面、不注册 _LAZY",
            "autonomy": "只输出画像供审视，不自动修补探针、不打分排名；终裁权在用户",
        },
    }


def main() -> int:
    ap = argparse.ArgumentParser(description="元原则反哺预检器（知识自进化第二步）")
    ap.add_argument("--probe", metavar="名称", help="只检单个探针")
    ap.add_argument("--targets-file", metavar="路径", help="批量：文件每行一个探针名（--auto 增量对接）")
    ap.add_argument("--top", type=int, default=0, help="只看前 N 个 gap 最多的探针")
    args = ap.parse_args()

    if not INDEX_PATH.exists():
        print("索引不存在，请先 knowledge_cycle.py --build", file=sys.stderr)
        return 2

    targets = None
    if args.probe:
        targets = [args.probe]
    elif args.targets_file:
        tf = Path(args.targets_file)
        targets = [ln.strip() for ln in tf.read_text(encoding="utf-8").splitlines() if ln.strip()]

    result = preflight(targets=targets)
    if args.top > 0:
        result["profile"] = result["profile"][:args.top]
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
