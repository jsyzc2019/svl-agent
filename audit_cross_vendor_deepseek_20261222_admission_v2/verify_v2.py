"""§110 判据 v2 回放断言（确定性，不改裁决）。

在 v1 verify 基础上新增：judge SHA 与 prereg 声明一致、负对照全封顶、
实测 verdict 等于 prereg 事前锁定的 expected_verdict。
"""
import json, hashlib, os

BASE = os.path.dirname(os.path.abspath(__file__))


def sha(p): return hashlib.sha256(open(p, "rb").read()).hexdigest()
def load(p): return json.load(open(p, encoding="utf-8"))


def main():
    result = load(f"{BASE}/result.json")
    prereg = load(f"{BASE}/prereg.json")
    checks = {}

    # 哈希锁
    checks["prereg_hash_intact"] = sha(f"{BASE}/prereg.json") == open(f"{BASE}/prereg.sha256").read().strip()
    checks["scorer_key_hash_intact"] = sha(f"{BASE}/scorer_key.json") == open(f"{BASE}/scorer_key.sha256").read().strip()
    checks["manifest_hash_intact"] = sha(f"{BASE}/manifest.json") == open(f"{BASE}/manifest.sha256").read().strip()
    sample_shas = {sha(f"{BASE}/vendor_{c}/samples_blind.json") for c in ("P0", "P1", "P2")}
    checks["samples_frozen_single_hash"] = (len(sample_shas) == 1 and
        sample_shas.pop() == prereg["held_fixed_from_107"]["samples_blind_sha256"])

    # 新增：judge SHA 与 prereg 声明完全一致（复用冻结 judge，未被改）
    checks["judges_sha_match_prereg"] = all(
        sha(f"{BASE}/vendor_{c}/judge_vendor.py") == prereg["frozen_judge_sha256"][c]
        for c in ("P0", "P1", "P2"))

    # 新增：负对照三封顶全过
    nc = load(f"{BASE}/negative_controls_result.json")
    checks["negative_controls_all_blocked"] = nc["all_negative_controls_blocked"] is True

    # 六字段未抬级
    checks["l3_not_claimed"] = result["l3_claimed"] is False
    checks["absolute_not_claimed"] = result["absolute_claimed"] is False
    checks["no_new_gate"] = prereg.get("no_new_gate") is True

    # verdict 与裁决树一致
    m = result["metrics"]
    P, S, c1 = m["PRIMARY"], m["SECONDARY"], m["P1_core"]
    floor = m["P0_floor"]
    adm = result["all_admissions_pass"]
    if not (result["locks_ok"] and adm):
        expect = "CROSS_VENDOR_INCONCLUSIVE"
    elif P >= 0.8 and S <= 0.3 and c1 >= 0.9 and floor:
        expect = "CROSS_VENDOR_CONFIRMED"
    elif P >= 0.8:
        expect = "CROSS_VENDOR_PARTIAL"
    elif P < 0.3:
        expect = "CROSS_VENDOR_REFUTED"
    else:
        expect = "CROSS_VENDOR_INCONCLUSIVE"
    checks["verdict_matches_tree"] = result["verdict"] == expect
    checks["verdict_in_prereg_rules"] = any(
        result["verdict"] in rule for rule in prereg["verdict_rules"])

    # 新增：实测 verdict == prereg 事前锁定的 expected_verdict（偏离即停）
    checks["verdict_equals_prereg_expectation"] = (
        result["verdict"] == prereg["expected_verdict"]["value"])

    # 新增：CONFIRMED 不得出现（P0 地板未过，与指标一致，防止误放行）
    checks["not_confirmed_because_p0_floor_false"] = (
        floor is False and result["verdict"] != "CROSS_VENDOR_CONFIRMED")

    print("STATE=EXECUTED verdict=%s expect=%s prereg_expect=%s" % (
        result["verdict"], expect, prereg["expected_verdict"]["value"]))
    ok = all(checks.values())
    for k, v in checks.items():
        print(("  [OK] " if v else "  [FAIL] ") + k)
    print("ALL_OK" if ok else "SOME_FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
