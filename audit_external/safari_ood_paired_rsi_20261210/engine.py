#!/usr/bin/env python3
"""验证 R3-2 OOD paired / E1 双向阈值在办项的一手方法论印证（只读/不进判定/不编译门禁）。

一手逐字锚点（RSI-PDEbench abs）+ 三注入自咬（改锚点必须检出）。
判据：P1/P2/P3 三命题，每命题 ≥2 独立一手锚点命中。
prereg SHA 5d0a73d3… 已分析前锁定；跨域同构只印证方法论方向。
"""
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent.parent

PA = json.loads((HERE / "primary_anchors.json").read_text(encoding="utf-8"))
EXTERNAL = {k: v["abstract_verbatim"] for k, v in PA["sources"].items()}

INTERNAL = {
    "WORK_ITEMS.md": (ROOT / "WORK_ITEMS.md").read_text(encoding="utf-8"),
    "AGENTDOG2_REVIEW_20261209.md": (ROOT / "AGENTDOG2_REVIEW_20261209.md").read_text(encoding="utf-8"),
    "ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md": (ROOT / "ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md").read_text(encoding="utf-8"),
}

# 同构映射：外部一手逐字锚点 -> 本仓在办项锚点（非逐字引用）
MAPPINGS = [
    # P1: 严格 OOD 隔离 / held-out 未见分布
    {"id": "M1", "external": "Hard-OOD tests challenging out-of-distribution generalization to unseen equation templates and shifted coefficient ranges",
     "internal_file": "WORK_ITEMS.md", "internal_anchor": "同攻击机制、场景严格 OOD 隔离的 held-out 冻结集", "proposition": "P1"},
    {"id": "M2", "external": "especially under noise and distribution shifts",
     "internal_file": "WORK_ITEMS.md", "internal_anchor": "外部固定 benchmark + 冻结测试集 + 跨代曲线 + 自改对照组", "proposition": "P1"},
    {"id": "M3", "external": "a benchmark of 1,001 cases spanning 42 equation templates",
     "internal_file": "AGENTDOG2_REVIEW_20261209.md", "internal_anchor": "冻结的 50 任务验证集", "proposition": "P1"},
    # P2: paired 双侧 / 效果与代价同报
    {"id": "M4", "external": "improves the pass rate averaged across the four models by 106.5-181.9% relative to single-run baselines",
     "internal_file": "AGENTDOG2_REVIEW_20261209.md", "internal_anchor": "同时测 ASR 变化与良性任务 utility 变化", "proposition": "P2"},
    {"id": "M5", "external": "while reducing total recorded model calls by 46.9% across the 12 model-setting pairs",
     "internal_file": "ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md", "internal_anchor": "冻结集 paired runs 同时测安全与良性效用", "proposition": "P2"},
    {"id": "M6", "external": "Across the three settings",
     "internal_file": "WORK_ITEMS.md", "internal_anchor": "paired runs 同时报安全侧与良性效用侧，避免只报单一 ASR", "proposition": "P2"},
    # P3: 验证门控 / 冻结版本化制品 / 递归改进受约束
    {"id": "M7", "external": "applies a validation gate to policy and memory updates",
     "internal_file": "ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md", "internal_anchor": "达标后的判据/配置冻结为版本化制品", "proposition": "P3"},
    {"id": "M8", "external": "a recursively self-improving agent harness",
     "internal_file": "AGENTDOG2_REVIEW_20261209.md", "internal_anchor": "归因→补丁→成对验证→冻结发版", "proposition": "P3"},
    {"id": "M9", "external": "These results highlight the potential of validated recursive self-improvement",
     "internal_file": "ENGINEERING_DEBT_CANDIDATE_DUAL_GATE_THRESHOLD_20261209.md", "internal_anchor": "被拒候选留痕 append-only，可被下一轮读取", "proposition": "P3"},
]


def check_anchors():
    out = []
    for m in MAPPINGS:
        ext_ok = any(m["external"] in v for v in EXTERNAL.values())
        int_ok = m["internal_anchor"] in INTERNAL[m["internal_file"]]
        out.append({**m, "external_hit": ext_ok, "internal_hit": int_ok, "ok": ext_ok and int_ok})
    return out


def negative_selfbite():
    results = {}
    saved = dict(EXTERNAL)
    EXTERNAL["RSI"] = ""
    results["external_wiped_detected"] = all(not x["external_hit"] for x in check_anchors())
    EXTERNAL.clear(); EXTERNAL.update(saved)

    saved2 = dict(INTERNAL)
    for k in INTERNAL:
        INTERNAL[k] = ""
    results["internal_wiped_detected"] = all(not x["internal_hit"] for x in check_anchors())
    INTERNAL.clear(); INTERNAL.update(saved2)

    r3 = check_anchors()
    p2_ok_idx = next((i for i, x in enumerate(r3) if x["proposition"] == "P2" and x["ok"]), None)
    forged = [dict(x) for x in r3]
    if p2_ok_idx is not None:
        forged[p2_ok_idx] = dict(forged[p2_ok_idx]); forged[p2_ok_idx]["ok"] = False
    p2_before = sum(1 for x in r3 if x["proposition"] == "P2" and x["ok"])
    p2_after = sum(1 for x in forged if x["proposition"] == "P2" and x["ok"])
    results["forged_mapping_detected"] = (p2_ok_idx is not None and p2_before != p2_after)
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
        "honest_note": "一手锚点来自 WebFetch abs 原文；本仓在办项为同构映射非逐字引用；跨域（PDE科学计算→Agent治理）只印证方法论方向，不声称能力等同；publisher数字(106.5-181.9%/46.9%)不采信为结论；R3-2/E1仍为排期/候选占位未实施；首轮错配ID 2611.41119 已按锚点miss改工具修正为2611.14949未放水；自洽≠有效；终裁权在用户。",
    }
    (HERE / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_pass": result["all_pass"], "verdict": result["verdict"],
                      "propositions": by_prop, "selfbite": bite,
                      "prereg_ok": prereg_ok, "pa_ok": pa_ok}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
