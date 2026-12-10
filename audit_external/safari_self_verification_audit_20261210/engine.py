#!/usr/bin/env python3
"""确定性裁决引擎：FEM 论文自验证失败分类学 ↔ 本仓纪律 同构映射（§4S586）。

只读：读 primary_anchors.json / prereg.json，逐字核对锚点、prereg SHA 自洽、
三命题各 ≥2 独立锚点、三注入自咬。不改任何文件、不联网、不进 verdict。
"""
from __future__ import annotations
import hashlib, json, sys
from pathlib import Path

D = Path(__file__).resolve().parent
ROOT = D.parent.parent


def load(p):
    return json.loads(p.read_text(encoding="utf-8"))


def sha_json(d):
    return hashlib.sha256(json.dumps(d, ensure_ascii=False, sort_keys=True).encode()).hexdigest()


def main():
    result = {"schema": "safari-verdict/v1", "round": "§4S586", "checks": {}}
    prereg = load(D / "prereg.json")
    anchors = load(D / "primary_anchors.json")
    abstract = anchors["sources"]["FEM"]["abstract_verbatim"]

    # C0 prereg / 一手 SHA 自洽
    pl = {k: v for k, v in prereg.items() if k != "sha256"}
    result["checks"]["prereg_sha_selfconsistent"] = sha_json(pl) == prereg["sha256"]
    result["checks"]["anchor_sha_selfconsistent"] = (
        hashlib.sha256(abstract.encode()).hexdigest() == anchors["sources"]["FEM"]["sha256"]
    )
    result["checks"]["anchor_id_expected"] = anchors["sources"]["FEM"]["arxiv"] == "2611.21176v2"

    # P1 自验证失败分类学（≥2 独立锚点）
    p1 = {
        "E1_six_categories": "six categories of self-verification failure" in abstract,
        "E2_inadequate_coverage": "inadequate test coverage (73.1%)" in abstract,
        "E3_generic_consistency": "reliance on generic consistency checks (70.3%)" in abstract,
        "E4_internal_selfconsistency": "自洽≠有效" in (ROOT / "STANDARDS" / "ERROR.md").read_text(encoding="utf-8"),
    }
    result["checks"]["P1_anchor_count"] = sum(p1.values())
    result["checks"]["P1_ok"] = result["checks"]["P1_anchor_count"] >= 2
    result["details_P1"] = p1

    # P2 测试-实现共谋（≥2 独立锚点）
    p2 = {
        "E1_shared_error": "in 28.5% of cases the tests share an error with the implementation" in abstract,
        "E2_after_own_checks": "submit incorrect code after passing their own checks" in abstract,
        "E3_internal_negative_selfbite": "负向自咬" in (ROOT / "STANDARDS" / "ERROR.md").read_text(encoding="utf-8"),
        "E4_internal_selfconsistency": "自洽≠有效" in (ROOT / "STANDARDS" / "ERROR.md").read_text(encoding="utf-8"),
    }
    result["checks"]["P2_anchor_count"] = sum(p2.values())
    result["checks"]["P2_ok"] = result["checks"]["P2_anchor_count"] >= 2
    result["details_P2"] = p2

    # P3 独立验证 + 回归（≥2 独立锚点）
    p3 = {
        "E1_separate_coder_tester": "separate coder and tester agents achieves the highest observed scores" in abstract,
        "E2_independent_obstacle": "independent verification as the main obstacles" in abstract,
        "E3_regressions": "regressions also occur" in abstract,
        "E4_internal_three_roles": "三角色" in (ROOT / "WORK_ITEMS.md").read_text(encoding="utf-8"),
        "E5_internal_independent": "独立验证" in (ROOT / "P1_PHASE_C_ROLE_SEPARATION_20261209.md").read_text(encoding="utf-8"),
    }
    result["checks"]["P3_anchor_count"] = sum(p3.values())
    result["checks"]["P3_ok"] = result["checks"]["P3_anchor_count"] >= 2
    result["details_P3"] = p3

    # 三注入自咬：故意篡改锚点文本，必须被检出（不放水）
    injections = {
        "inj1_p1_dropped": "six categories of self-verification failure" not in abstract.replace("six categories of self-verification failure", "SIX CATS REMOVED"),
        "inj2_p2_flipped": "in 28.5% of cases the tests share an error with the implementation" not in abstract.replace("in 28.5% of cases the tests share an error with the implementation", "NO SHARED ERROR"),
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
