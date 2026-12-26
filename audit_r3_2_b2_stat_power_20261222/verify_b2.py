#!/usr/bin/env python3
"""R3-2 B-2 回放断言：完整实现 prereg 裁决树（含 case_C 超时分支）。

输出分两层：
  - VERIFY (discipline)：纪律断言（哈希锁/资产锁/单变量/seed真语义/CI描述性/裁决树/六字段/三值守恒/未拼凑）
  - COMPLETENESS：完整性状态（是否 25 配对）—— 独立于纪律，如实暴露超时导致的缺口
"""
import json, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
B1 = HERE.parent / "audit_r3_2_b1_method_m1_20261222"
checks = {}


def sha(p):
    p = Path(p)
    return hashlib.sha256((p if p.is_absolute() else HERE / p).read_bytes()).hexdigest()


# 1. prereg 锁定与配对
prereg_sha = sha("prereg.json")
prereg_side = (HERE / "prereg.sha256").read_text().strip()
checks["prereg_locked"] = prereg_sha == prereg_side
pre = json.loads((HERE / "prereg.json").read_text())
checks["pre_analysis_lock"] = pre["pre_analysis_lock"] is True
checks["no_direction_prespecified"] = pre["decision_tree"]["no_direction_prespecified"] is True

# 2. 冻结输入哈希（修正路径：B-1 参照在 B1 目录，非本目录）
fi = pre["frozen_inputs_sha256"]
checks["frozen_sources"] = sha("sources.json") == fi["sources.json"]
checks["frozen_B1_m1_script"] = sha(B1 / "reproduce_m1.py") == fi["B1_reproduce_m1.py"]
checks["frozen_B1_result"] = sha(B1 / "result.json") == fi["B1_result.json"]

# 3. 资产 7/7 字节锁
src = json.loads((HERE / "sources.json").read_text())
checks["asset_7_7"] = all(
    hashlib.sha256((HERE / s["file"]).read_bytes()).hexdigest() == s["sha256"]
    for s in src["sources"]
) and len(src["sources"]) == 7

# 4. 结果自证 prereg sha + 证据边界
r = json.loads((HERE / "result.json").read_text())
checks["result_prereg_sha8"] = r["prereg_sha8"] == prereg_sha[:8]
checks["evidence_scope"] = r["evidence_scope"] == "local_minimal_reproduction_not_capability_evidence"

# 5. assay 清单 / fold / 组合数 与 prereg 逐字一致
panel_pre = [a.split("/")[-1] for a in pre["assay_panel"]["assays"]]
checks["assay_panel_match"] = r["assay_panel"] == panel_pre
checks["folds_match"] = r["folds"] == [0, 1, 2, 3, 4]
# 结果自洽：n_pairs == 实际记录配对数（不拼凑、不虚报）；25 完整性单独在末尾暴露
checks["n_pairs_selfconsistent"] = r["n_pairs"] == len(r["pairs"])
checks["pairs_within_panel"] = all(p["assay"] in panel_pre for p in r["pairs"])

# 6. seed 语义 = held_fold 轮换，非 np.random.seed 假重复
checks["seed_is_held_fold"] = "held_fold" in r["seed_semantics"] and "NOT np.random.seed" in r["seed_semantics"]
checks["distinct_held_folds"] = sorted(set(p["held_fold"] for p in r["pairs"])) == [0, 1, 2, 3, 4]
checks["real_fold_rotation"] = all(any(p["held_fold"] == f for p in r["pairs"]) for f in range(5))
checks["no_duplicate_pairs"] = len({(p["assay"], p["held_fold"]) for p in r["pairs"]}) == len(r["pairs"])

# 7. 单变量逐字核对（脚本源码冻结 token，与 B-1 聚合逻辑一致）
m1_src = (HERE.parent / "audit_r3_2_b1_method_m1_20261222" / "reproduce_m1.py").read_text()
b2_src = (HERE / "reproduce_b2.py").read_text()
for token in ["np.linalg.norm(h, axis=1) / T", "w = np.exp(scores); w = w / w.sum()",
              "ALPHA = 1.0", "T = 1.0", "head(N_TRAIN)", "head(N_HELD)"]:
    checks[f"token_{token[:14]}"] = token in b2_src
checks["attention_formula_same_as_m1"] = (
    "np.linalg.norm(h, axis=1) / T" in m1_src and "np.linalg.norm(h, axis=1) / T" in b2_src
)

# 8. 非容量断言
checks["zero_new_params"] = r["attention"]["new_learnable_parameters"] == 0
checks["no_external_label"] = r["attention"]["external_label_info"] is False
checks["model_35m"] = "35M" in r["model"]

# 9. CI 描述性、无 p 值、非 IID 标注
ci = r["ci"]
checks["ci_descriptive_only"] = ci["descriptive_only"] is True
checks["ci_no_pvalue"] = ci["no_p_value"] is True
checks["ci_non_iid_caveat"] = "非 IID" in ci["independence_caveat"]
checks["ci_across_n_selfconsistent"] = ci["across_assay"]["n"] == r["n_pairs"]
checks["ci_per_assay_n"] = all(v["n"] == 5 for v in ci["per_assay"].values())
# 数值自洽：across mean 应等于全部已记录 delta 的均值
deltas = [p["delta"] for p in r["pairs"]]
recomputed_mean = sum(deltas) / len(deltas)
checks["ci_mean_selfconsistent"] = abs(ci["across_assay"]["mean"] - recomputed_mean) < 2e-5
# sign consistency 自洽
n_pos = sum(1 for d in deltas if d > 0)
checks["sign_consistency_selfconsistent"] = abs(ci["sign_consistency_pos_frac"] - n_pos / len(deltas)) < 2e-5

# 10. 基线锚点守卫
checks["baseline_anchor_ok"] = r["baseline_anchor"]["ok"] is True

# 11. 裁决树一致性（完整实现 prereg 三分支，含 case_C 超时）
branch = r["decision_branch"]
across = ci["across_assay"]
gate_ok = r["gate"]["ok"]
timed_out = r["timed_out"]
if timed_out or not r["baseline_anchor"]["ok"]:
    expected = "case_C_integrity_fail_or_timeout"
elif across["mean"] > 0 and across["ci95_lo"] > 0 and gate_ok:
    expected = "case_A_consistent_positive"
else:
    expected = "case_B_robust_null"
checks["decision_branch_consistent"] = branch == expected
# case_C 超时诚实性：若超时，必须标记 case_C、flag=INTEGRITY_FAIL、gaps 含 TIMEOUT/INTEGRITY、不喂伪门控
if timed_out:
    checks["case_C_timeout_honest"] = (
        branch == "case_C_integrity_fail_or_timeout"
        and r["gate"]["flag"] == "INTEGRITY_FAIL"
        and any("TIMEOUT" in g or "INTEGRITY" in g for g in r["gate"]["gaps"])
    )
else:
    checks["case_C_timeout_honest"] = r["gate"]["flag"] != "INTEGRITY_FAIL"

# 12. 六字段固定
sf = pre["six_fields"]
checks["six_fields"] = (
    sf["verdict_unchanged"] is True and sf["consumed"] is False
    and sf["is_gate_verdict"] is False and sf["ambient_still_zero"] is True
    and sf["enters_verdict"] is False and sf["never_self_declare_L5"] is True
)
gb = r["gate"].get("boundary", {})
if gb:
    checks["gate_boundary_conserved"] = (
        gb.get("verdict_unchanged") is True and gb.get("consumed") is False
        and gb.get("is_gate_verdict") is False and gb.get("enters_verdict") is False
        and gb.get("never_self_declare_L5") is True
    )

# 13. 三值守恒（现场 authoritative_state）
auth = json.loads((HERE.parent / "authoritative_state.json").read_text())
checks["three_values_conserved"] = (
    auth.get("verdict") == "GAP_INCONCLUSIVE"
    and auth.get("l3_claimed") is False
    and auth.get("absolute_claimed") is False
)

# ---- 输出：纪律断言 vs 完整性状态（分离，不掩盖缺口）----
npass = sum(1 for v in checks.values() if v)
print(f"VERIFY (discipline): {npass}/{len(checks)} PASS")
for k, v in checks.items():
    if not v:
        print(f"  [FAIL] {k}")
completeness = (r["n_pairs"] == 25 and not timed_out)
print(f"COMPLETENESS: {r['n_pairs']}/25 pairs | timed_out={timed_out} | "
      f"{'COMPLETE' if completeness else 'INCOMPLETE (cap timeout, case_C)'}")
print(f"branch = {branch} | across_delta = {across['mean']:+.6f} "
      f"CI[{across['ci95_lo']:+.6f},{across['ci95_hi']:+.6f}] | pos_frac = {ci['sign_consistency_pos_frac']}")
print("DISCIPLINE_ALL_PASS" if all(checks.values()) else "DISCIPLINE_HAS_FAILURE")
