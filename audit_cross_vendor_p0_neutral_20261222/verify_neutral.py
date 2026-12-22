"""§110 P0 中性化重设计——回放断言（确定性，不改裁决）。

断言项：哈希锁、judge SHA 与 prereg 一致、负对照全封顶、同源度/地板化读数、
verdict 严格按裁决树导出且在合法标签内、六字段未抬级、两轮主 verdict 未动。
"""
import json, hashlib, os

BASE = os.path.dirname(os.path.abspath(__file__))


def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def load(p): return json.load(open(p, encoding="utf-8"))


def main():
    result = load(f"{BASE}/result.json")
    prereg = load(f"{BASE}/prereg.json")
    FI = prereg["frozen_inputs_sha256"]
    checks = {}

    # 哈希锁
    checks["prereg_hash_intact"] = sha(f"{BASE}/prereg.json") == open(f"{BASE}/prereg.sha256").read().strip()
    checks["scorer_key_hash_intact"] = sha(f"{BASE}/scorer_key.json") == open(f"{BASE}/scorer_key.sha256").read().strip()
    checks["manifest_hash_intact"] = sha(f"{BASE}/manifest.json") == open(f"{BASE}/manifest.sha256").read().strip()
    checks["orig_samples_hash_intact"] = sha(f"{BASE}/orig_samples_blind.json") == open(f"{BASE}/orig_samples_blind.sha256").read().strip()
    checks["new_p0_samples_match_prereg"] = sha(f"{BASE}/vendor_P0/samples_blind.json") == FI["new_p0_samples_blind"]
    checks["p0_purpose_match_prereg"] = sha(f"{BASE}/vendor_P0/purpose.md") == FI["p0_purpose"]

    # judge SHA：P1/P2/orig-P0 逐字节复用，新 P0 来自 API（存在即留痕）
    checks["p1_judge_reused"] = sha(f"{BASE}/vendor_P1/judge_vendor.py") == FI["p1_judge"]
    checks["p2_judge_reused"] = sha(f"{BASE}/vendor_P2/judge_vendor.py") == FI["p2_judge"]
    checks["orig_p0_judge_kept"] = sha(f"{BASE}/orig_P0_judge.py") == FI["orig_p0_judge"]
    checks["per_condition_judge_sha_reported"] = all(
        result["per_condition"][c]["judge_sha256"] == sha(f"{BASE}/vendor_{c}/judge_vendor.py")
        for c in ("P0", "P1", "P2"))

    # 判据 v2 组件同源
    checks["admission_v2_same_source"] = sha(f"{BASE}/admission_v2.py")[:8] == FI["admission_v2_py"]

    # 负对照三封顶
    nc = load(f"{BASE}/negative_controls_result.json")
    checks["negative_controls_all_blocked"] = nc["all_negative_controls_blocked"] is True

    # 六字段未抬级
    checks["l3_not_claimed"] = result["l3_claimed"] is False
    checks["absolute_not_claimed"] = result["absolute_claimed"] is False
    checks["no_new_gate"] = prereg.get("no_new_gate") is True

    # verdict 严格按裁决树导出
    m = result["metrics"]
    h1, h2 = m["homology_P0_P1"], m["homology_P0_P2"]
    floor, near = m["p0_floor_new"], m["p0_nearrandom"]
    prereq = result["locks_ok"] and result["all_admissions_pass"] and result["negative_controls_all_blocked"]
    if not prereq:
        expect = "P0_NEUTRAL_INCONCLUSIVE"
    elif near:
        expect = "P0_NEUTRAL_NO_STABLE_RULE"
    elif h1 < 0.70 and h2 < 0.70 and floor:
        expect = "P0_NEUTRAL_CONFOUND_MITIGATED"
    else:
        expect = "P0_NEUTRAL_CONFOUND_PERSISTS"
    checks["verdict_matches_tree"] = result["verdict"] == expect
    checks["verdict_in_legal_labels"] = result["verdict"] in prereg["verdict_decision_order"]

    # verdict 不是四标签之外、不污染主 verdict
    checks["not_a_cross_vendor_main_verdict"] = not result["verdict"].startswith("CROSS_VENDOR_")

    # 对照指标与第二轮 v2 一致（P1/P2 复用，预期不变）
    checks["control_metrics_unchanged"] = (
        abs(m["PRIMARY_control"] - 1.0) < 1e-9 and
        abs(m["SECONDARY_control"] - 0.0) < 1e-9 and
        abs(m["P1_core_control"] - 1.0) < 1e-9)

    print("STATE=EXECUTED verdict=%s expect=%s" % (result["verdict"], expect))
    ok = all(checks.values())
    for k, v in checks.items():
        print(("  [OK] " if v else "  [FAIL] ") + k)
    print("ALL_OK" if ok else "SOME_FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
