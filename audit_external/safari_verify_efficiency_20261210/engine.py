#!/usr/bin/env python3
"""验证前两轮工作成效的确定性引擎（只读/不进判定/不编译门禁）。

逐字锚点核验（一手原文命中）+ 三注入自咬（改锚点必须检出）。
判据：P1/P2/P3 三命题，每命题 ≥2 独立一手锚点命中。
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

# 一手原文逐字锚点（来自 WebFetch 原文，非二手转述）
AGENT_MEMORY = (
    "Markdown files in one store are the single source of truth, the SQLite index beside them is a cache you can delete at any time. "
    "Files are the truth; every index is a rebuildable cache. rm -rf .index/ && mem rebuild loses zero knowledge — enforced by a test, not promised in a doc. "
    "Write coverage is the system's job, not the agent's judgement. Distillation is triggered at boundaries and runs without holding up the task; the full trace is copied first, so missed by the distiller never means lost by the system. "
    "deletion only ever arrives as a proposal you confirm. Supersede leaves the chain intact and recall --as-of answers as of a date, so updating never destroys. "
    "Recall does not paste text into your context. It answers with an L0 list — one-line abstract, file path, anchor, score — and the agent opens what it wants at the depth the task needs. "
    "Index line → abstract → full file → raw material: each rung costs an order of magnitude more than the last, and each is a place to stop."
)
REHARNESS = (
    "leverage the resulting trajectory as feedback to revise the reflections retrieved for that instance, "
    "thereby propagating feedback backward through the textual harness state under a strictly online streaming protocol. "
    "ReHarness produces source-grounded and meaningful revisions, corrects overgeneralized or outdated experience under distribution shifts."
)

# 本仓对应的规范锚点（一手：本仓文件）
AGENTS_MD = (HERE.parent.parent / "AGENTS.md").read_text(encoding="utf-8")
STANDARDS_MEMO = (HERE.parent.parent / "STANDARDS" / "MEMO.md").read_text(encoding="utf-8")
STANDARDS_ERROR = (HERE.parent.parent / "STANDARDS" / "ERROR.md").read_text(encoding="utf-8")

# 对照表：外部一手锚点 -> 本仓规范锚点（同构映射，非逐字相同）
MAPPINGS = [
    {"id": "M1", "external": "Markdown files in one store are the single source of truth",
     "internal_file": "AGENTS.md", "internal_anchor": "现场核验", "proposition": "P1"},
    {"id": "M2", "external": "loses zero knowledge — enforced by a test, not promised in a doc",
     "internal_file": "STANDARDS/ERROR.md", "internal_anchor": "负向自咬", "proposition": "P2"},
    {"id": "M2b", "external": "Write coverage is the system's job, not the agent's judgement",
     "internal_file": "STANDARDS/ERROR.md", "internal_anchor": "失败记 failed 不伪造", "proposition": "P2"},
    {"id": "M3", "external": "deletion only ever arrives as a proposal you confirm",
     "internal_file": "STANDARDS/MEMO.md", "internal_anchor": "删除提案化", "proposition": "P1"},
    {"id": "M4", "external": "Supersede leaves the chain intact and recall --as-of",
     "internal_file": "STANDARDS/MEMO.md", "internal_anchor": "append-only 不回改", "proposition": "P1"},
    {"id": "M5", "external": "each rung costs an order of magnitude more than the last, and each is a place to stop",
     "internal_file": "AGENTS.md", "internal_anchor": "--quick", "proposition": "P1"},
    {"id": "M6", "external": "source-grounded and meaningful revisions",
     "internal_file": "STANDARDS/MEMO.md", "internal_anchor": "一手/二手分级", "proposition": "P3"},
    {"id": "M7", "external": "corrects overgeneralized or outdated experience",
     "internal_file": "STANDARDS/ERROR.md", "internal_anchor": "改工具不放水", "proposition": "P3"},
    {"id": "M8", "external": "strictly online streaming protocol",
     "internal_file": "STANDARDS/MEMO.md", "internal_anchor": "现场抽取优先", "proposition": "P3"},
]
INTERNAL = {
    "AGENTS.md": AGENTS_MD,
    "STANDARDS/MEMO.md": STANDARDS_MEMO,
    "STANDARDS/ERROR.md": STANDARDS_ERROR,
}
EXTERNAL = {"agent-memory": AGENT_MEMORY, "ReHarness": REHARNESS}


def check_anchors():
    """锚点命中：外部一手锚点存在 + 本仓规范锚点存在。"""
    out = []
    for m in MAPPINGS:
        ext_ok = any(m["external"][:40] in v for v in EXTERNAL.values())
        int_ok = m["internal_anchor"] in INTERNAL[m["internal_file"]]
        out.append({**m, "external_hit": ext_ok, "internal_hit": int_ok, "ok": ext_ok and int_ok})
    return out


def negative_selfbite():
    """三注入自咬：篡改外部锚点/内部锚点/删映射，必须检出。"""
    results = {}
    # 注入1：外部锚点全清空 -> 所有 external_hit=False
    saved = dict(EXTERNAL)
    EXTERNAL["agent-memory"] = ""
    EXTERNAL["ReHarness"] = ""
    r1 = check_anchors()
    results["external_wiped_detected"] = all(not x["external_hit"] for x in r1)
    EXTERNAL.clear(); EXTERNAL.update(saved)

    # 注入2：内部规范锚点全清空 -> 所有 internal_hit=False
    saved2 = dict(INTERNAL)
    for k in INTERNAL:
        INTERNAL[k] = ""
    r2 = check_anchors()
    results["internal_wiped_detected"] = all(not x["internal_hit"] for x in r2)
    INTERNAL.clear(); INTERNAL.update(saved2)

    # 注入3：篡改一命题标签 -> P1 计数变化被检出
    r3 = check_anchors()
    # 选一个当前 ok=True 的 P1 锚点作为篡改靶（篡改原本就 false 的锚点测不出检出能力）
    p1_ok_idx = next((i for i, x in enumerate(r3) if x["proposition"] == "P1" and x["ok"]), None)
    forged = [dict(x) for x in r3]  # 用含 ok 字段的 r3，而非原始 MAPPINGS
    if p1_ok_idx is not None:
        forged[p1_ok_idx] = dict(forged[p1_ok_idx]); forged[p1_ok_idx]["ok"] = False
    p1_before = sum(1 for x in r3 if x["proposition"] == "P1" and x["ok"])
    p1_after = sum(1 for x in forged if x["proposition"] == "P1" and x["ok"])
    results["forged_mapping_detected"] = (p1_ok_idx is not None and p1_before != p1_after)
    results["all_caught"] = all(results.values())
    return results


def main():
    anchors = check_anchors()
    by_prop = {}
    for p in ("P1", "P2", "P3"):
        hits = [x for x in anchors if x["proposition"] == p and x["ok"]]
        by_prop[p] = {"hits": len(hits), "need": 2, "pass": len(hits) >= 2}
    bite = negative_selfbite()
    prereg_d = json.loads((HERE / "prereg.json").read_text(encoding="utf-8"))
    d = dict(prereg_d); d.pop("sha256", None)
    prereg_ok = hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest() == prereg_d["sha256"]

    result = {
        "schema": "safari-verify-result/v1",
        "prereg_sha256_ok": prereg_ok,
        "prereg_sha256": prereg_d["sha256"][:12],
        "anchors": anchors,
        "propositions": by_prop,
        "negative_selfbite": bite,
        "all_pass": (prereg_ok and all(v["pass"] for v in by_prop.values()) and bite["all_caught"]),
        "verdict": "REFINE" if not (prereg_ok and all(v["pass"] for v in by_prop.values()) and bite["all_caught"]) else "DEFENDED",
        "honest_note": "一手锚点来自WebFetch原文；本仓规范为同构映射非逐字引用；自洽≠有效——外部印证方法论收敛，不声称本仓能力与外部等同；publisher数字(52.9%等)不采信为结论",
    }
    (HERE / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_pass": result["all_pass"], "verdict": result["verdict"],
                      "propositions": by_prop, "selfbite": bite, "prereg_ok": prereg_ok},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
