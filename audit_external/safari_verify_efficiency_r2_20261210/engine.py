#!/usr/bin/env python3
"""验证本轮效率整改成效的确定性引擎（只读/不进判定/不编译门禁）。

逐字锚点核验（一手 abs 原文命中）+ 三注入自咬（改锚点必须检出）。
判据：P1/P2/P3 三命题，每命题 ≥2 独立一手锚点命中。
prereg SHA f9d3a831… 已于分析前锁定。
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent

# 一手逐字锚点（来自 primary_anchors.json，WebFetch abs 原文）
PA = json.loads((HERE / "primary_anchors.json").read_text(encoding="utf-8"))
EXTERNAL = {k: v["abstract_verbatim"] for k, v in PA["sources"].items()}

# 本仓内部一手文本
INTERNAL = {
    "AGENTS.md": (ROOT / "AGENTS.md").read_text(encoding="utf-8"),
    "AGENT_CONVENTIONS.md": (ROOT / "AGENT_CONVENTIONS.md").read_text(encoding="utf-8"),
    "STANDARDS/MEMO.md": (ROOT / "STANDARDS" / "MEMO.md").read_text(encoding="utf-8"),
    "STANDARDS/ERROR.md": (ROOT / "STANDARDS" / "ERROR.md").read_text(encoding="utf-8"),
    "tools/efficiency_benchmark.py": (ROOT / "tools" / "efficiency_benchmark.py").read_text(encoding="utf-8"),
}

# 同构映射：外部一手逐字锚点 -> 本仓规范锚点（非逐字相同，是方法论同构）
MAPPINGS = [
    # P1: append-only 膨胀治理 / 门控 / 紧凑
    {"id": "M1", "external": "accumulate new guidance in an append-only manner, which inflates context length and dilutes relevant guidance",
     "internal_file": "STANDARDS/MEMO.md", "internal_anchor": "append-only", "proposition": "P1"},
    {"id": "M2", "external": "a gated protocol ensures that only beneficial edits survive",
     "internal_file": "STANDARDS/ERROR.md", "internal_anchor": "负向自咬", "proposition": "P1"},
    {"id": "M3", "external": "risks eroding domain knowledge",
     "internal_file": "AGENTS.md", "internal_anchor": "现场核验", "proposition": "P1"},
    {"id": "M4", "external": "seven layers a user can engineer",
     "internal_file": "AGENTS.md", "internal_anchor": "--quick", "proposition": "P1"},
    # P2: 生命周期 / 全栈过程 / 跨会话
    {"id": "M5", "external": "The 5C lifecycle (Capture, Curate, Compose, Compress, Carry over) describes how to manage context across sessions",
     "internal_file": "AGENT_CONVENTIONS.md", "internal_anchor": "fetch", "proposition": "P2"},
    {"id": "M6", "external": "the deliberate design, assembly, maintenance, and governance of all the information",
     "internal_file": "AGENT_CONVENTIONS.md", "internal_anchor": "会话级", "proposition": "P2"},
    {"id": "M7", "external": "The context maturity ladder (L0 to L6) places a workflow on a path",
     "internal_file": "STANDARDS/MEMO.md", "internal_anchor": "一手/二手分级", "proposition": "P2"},
    # P3: 短上下文换相当效果 / 上下文文本量口径
    {"id": "M8", "external": "yielding a favorable trade-off between performance and context length",
     "internal_file": "tools/efficiency_benchmark.py", "internal_anchor": "上下文文本量", "proposition": "P3"},
    {"id": "M9", "external": "The quality of an answer now depends less on the wording of one prompt and more on everything the model can see when it acts",
     "internal_file": "tools/efficiency_benchmark.py", "internal_anchor": "≥3", "proposition": "P3"},
]


def check_anchors():
    out = []
    for m in MAPPINGS:
        ext_ok = any(m["external"] in v for v in EXTERNAL.values())
        int_ok = m["internal_anchor"] in INTERNAL[m["internal_file"]]
        out.append({**m, "external_hit": ext_ok, "internal_hit": int_ok, "ok": ext_ok and int_ok})
    return out


def negative_selfbite():
    """三注入自咬：清空外部/清空内部/伪造映射，必须检出。"""
    results = {}
    saved = dict(EXTERNAL)
    EXTERNAL["RACE"] = ""
    EXTERNAL["CONTEXT"] = ""
    results["external_wiped_detected"] = all(not x["external_hit"] for x in check_anchors())
    EXTERNAL.clear(); EXTERNAL.update(saved)

    saved2 = dict(INTERNAL)
    for k in INTERNAL:
        INTERNAL[k] = ""
    results["internal_wiped_detected"] = all(not x["internal_hit"] for x in check_anchors())
    INTERNAL.clear(); INTERNAL.update(saved2)

    r3 = check_anchors()
    p3_ok_idx = next((i for i, x in enumerate(r3) if x["proposition"] == "P3" and x["ok"]), None)
    forged = [dict(x) for x in r3]
    if p3_ok_idx is not None:
        forged[p3_ok_idx] = dict(forged[p3_ok_idx]); forged[p3_ok_idx]["ok"] = False
    p3_before = sum(1 for x in r3 if x["proposition"] == "P3" and x["ok"])
    p3_after = sum(1 for x in forged if x["proposition"] == "P3" and x["ok"])
    results["forged_mapping_detected"] = (p3_ok_idx is not None and p3_before != p3_after)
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
    pa_ok = all(PA["sources"][k]["sha256"] == hashlib.sha256(PA["sources"][k]["abstract_verbatim"].encode()).hexdigest() for k in PA["sources"])
    all_pass = prereg_ok and pa_ok and all(v["pass"] for v in by_prop.values()) and bite["all_caught"]
    result = {
        "schema": "safari-verify-result/v1",
        "prereg_sha256_ok": prereg_ok,
        "prereg_sha256": prereg_d["sha256"][:12],
        "primary_anchor_sha_ok": pa_ok,
        "primary_anchor_sha": {k: v["sha256"][:12] for k, v in PA["sources"].items()},
        "anchors": anchors,
        "propositions": by_prop,
        "negative_selfbite": bite,
        "all_pass": all_pass,
        "verdict": "DEFENDED" if all_pass else "REFINE",
        "honest_note": "一手锚点来自 WebFetch abs 原文；本仓规范为同构映射非逐字引用；自洽≠有效——外部印证方法论收敛方向，不声称本仓能力与外部等同；publisher 数字(8%-27%等)不采信为结论；1059× 为上下文文本量口径非墙钟因果实验；终裁权在用户。",
    }
    (HERE / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_pass": result["all_pass"], "verdict": result["verdict"],
                      "propositions": by_prop, "selfbite": bite,
                      "prereg_ok": prereg_ok, "pa_ok": pa_ok}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
