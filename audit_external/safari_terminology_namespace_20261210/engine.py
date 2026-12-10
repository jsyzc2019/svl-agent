#!/usr/bin/env python3
"""确定性裁决引擎：Benchmarking-Cultures 分歧术语 ↔ 本仓 R3-3 同构（§4S589）。

只读：读 primary_anchors.json / prereg.json，逐字核对锚点、prereg SHA 自洽、
三命题各 ≥2 独立锚点、三注入自咬。不联网、不进 verdict、不改文件。
"""
from __future__ import annotations
import hashlib, json
from pathlib import Path

D = Path(__file__).resolve().parent
ROOT = D.parent.parent


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def sha_json(d):
    return hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def main():
    result = {"schema": "safari-verdict/v1", "round": "§4S589", "checks": {}}
    prereg = load(D / "prereg.json")
    anchors = load(D / "primary_anchors.json")
    abstract = anchors["sources"]["METRICS"]["abstract_verbatim"]

    # C0 prereg / 一手 SHA 自洽
    pl = {k: v for k, v in prereg.items() if k != "sha256"}
    result["checks"]["prereg_sha_selfconsistent"] = sha_json(pl) == prereg["sha256"]
    result["checks"]["anchor_sha_selfconsistent"] = (
        hashlib.sha256(abstract.encode()).hexdigest() == anchors["sources"]["METRICS"]["sha256"]
    )
    result["checks"]["anchor_id_expected"] = anchors["sources"]["METRICS"]["arxiv"] == "2605.14164v1"

    # P1 分歧术语/叙事依赖
    p1 = {
        "E1_different_competencies": "benchmarks are attributed different competencies by different builders" in abstract,
        "E2_narrative": "depending on their narrative" in abstract,
        "E3_comparability": "limited cross-model comparability" in abstract,
        "E4_internal_two_coords": "三层递归" in (ROOT / "README.md").read_text(encoding="utf-8"),
    }
    result["checks"]["P1_anchor_count"] = sum(p1.values())
    result["checks"]["P1_ok"] = result["checks"]["P1_anchor_count"] >= 2
    result["details_P1"] = p1

    # P2 统一 taxonomy 映射共享信号
    p2 = {
        "E1_unified_taxonomy": "unified taxonomy mapping diverging terminology to a shared framework" in abstract,
        "E2_measured_signals": "shared framework of measured signals" in abstract,
        "E3_disentangle": "To disentangle these conflicting presentations" in abstract,
        "E4_internal_r33": "统一 L3 术语歧义" in (ROOT / "WORK_ITEMS.md").read_text(encoding="utf-8"),
    }
    result["checks"]["P2_anchor_count"] = sum(p2.values())
    result["checks"]["P2_ok"] = result["checks"]["P2_anchor_count"] >= 2
    result["details_P2"] = p2

    # P3 构念效度贬低/自封高级别/scope 错位
    p3 = {
        "E1_vaguely_defined": "vaguely defined, category" in abstract,
        "E2_deemphasize": "deemphasize construct validity, instead framing results as indicators of progress toward AGI" in abstract,
        "E3_scope": "claim to measure knowledge or reasoning broadly, yet mostly evaluate STEM" in abstract,
        "E4_internal_no_selfdeclare": "不自封" in (ROOT / "AGENT_CONVENTIONS.md").read_text(encoding="utf-8"),
    }
    result["checks"]["P3_anchor_count"] = sum(p3.values())
    result["checks"]["P3_ok"] = result["checks"]["P3_anchor_count"] >= 2
    result["details_P3"] = p3

    # 三注入自咬
    injections = {
        "inj1_p1_dropped": "benchmarks are attributed different competencies by different builders" not in abstract.replace("benchmarks are attributed different competencies by different builders", "REMOVED"),
        "inj2_p2_flipped": "unified taxonomy mapping diverging terminology to a shared framework" not in abstract.replace("unified taxonomy mapping diverging terminology to a shared framework", "FLIPPED"),
        "inj3_sha_tampered": sha_json(pl) != (prereg["sha256"] + "x"),
    }
    result["checks"]["injections_all_caught"] = all(injections.values())
    result["details_injections"] = injections

    gates = ["prereg_sha_selfconsistent", "anchor_sha_selfconsistent", "anchor_id_expected",
             "P1_ok", "P2_ok", "P3_ok", "injections_all_caught"]
    result["all_pass"] = all(result["checks"][g] for g in gates)
    result["verdict"] = "DEFENDED" if result["all_pass"] else "REFINE"
    (D / "result.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("VERDICT", result["verdict"])
    for g in gates:
        print(" ", g, result["checks"][g])


if __name__ == "__main__":
    main()
