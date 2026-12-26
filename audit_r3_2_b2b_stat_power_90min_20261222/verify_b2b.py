#!/usr/bin/env python3
"""R3-2 B-2b 回放断言：纪律 + 完整性（必须 25/25）。

相对 B-2 verify 的升级：
  - 完整性必须 25/25、timed_out=False、逐 assay 各 5 配对齐备；缺一即 INCOMPLETE
  - 断言 cap=5400（用户裁定）、prereg 独立（39c1a5e0≠04318c1d）
  - 断言主脚本相对 B-2 仅 cap/prereg_sha8/描述性元数据变化，实验变量 token 逐字一致
  - 断言不拼接 B-2 旧数据（n_pairs==25 且无 B-2 result 引用）
输出分两层：VERIFY (discipline) / COMPLETENESS。
"""
import json, hashlib, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
B1 = HERE.parent / "audit_r3_2_b1_method_m1_20261222"
B2 = HERE.parent / "audit_r3_2_b2_stat_power_20261222"
checks = {}


def sha(p):
    p = Path(p)
    return hashlib.sha256((p if p.is_absolute() else HERE / p).read_bytes()).hexdigest()


# 1. prereg 锁定与配对独立
prereg_sha = sha("prereg.json")
prereg_side = (HERE / "prereg.sha256").read_text().strip()
checks["prereg_locked"] = prereg_sha == prereg_side
checks["prereg_sha8_expected"] = prereg_sha[:8] == "39c1a5e0"
pre = json.loads((HERE / "prereg.json").read_text())
checks["pre_analysis_lock"] = pre["pre_analysis_lock"] is True
checks["no_direction_prespecified"] = pre["decision_tree"]["no_direction_prespecified"] is True
checks["prereg_independent_of_b2"] = prereg_sha[:8] != "04318c1d"

# 2. 冻结输入哈希（B-2 prereg/result 作为参照锁定，B-1 参照）
fi = pre["frozen_inputs_sha256"]
checks["frozen_sources"] = sha("sources.json") == fi["sources.json"]
checks["frozen_B2_prereg"] = sha(B2 / "prereg.json") == fi["B2_prereg.json"]
checks["frozen_B2_result"] = sha(B2 / "result.json") == fi["B2_result.json"]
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

# 5. cap=5400（用户裁定扩容）
checks["cap_5400"] = r.get("wall_cap_sec") == 5400 and pre["compute_budget"]["wall_cap_sec"] == 5400

# 6. assay 清单 / fold / 组合数 与 prereg 逐字一致
panel_pre = [a.split("/")[-1] for a in pre["assay_panel"]["assays"]]
checks["assay_panel_match"] = r["assay_panel"] == panel_pre
checks["folds_match"] = r["folds"] == [0, 1, 2, 3, 4]
checks["n_pairs_selfconsistent"] = r["n_pairs"] == len(r["pairs"])
checks["pairs_within_panel"] = all(p["assay"] in panel_pre for p in r["pairs"])

# 7. 完整性：必须 25/25、逐 assay 各 5 折、无重复、无超时
checks["n_pairs_25"] = r["n_pairs"] == 25
checks["not_timed_out"] = r["timed_out"] is False
per_assay_counts = {a: sum(1 for p in r["pairs"] if p["assay"] == a) for a in panel_pre}
checks["each_assay_5_folds"] = all(v == 5 for v in per_assay_counts.values())
checks["distinct_assays_5"] = len(set(p["assay"] for p in r["pairs"])) == 5
checks["distinct_held_folds"] = sorted(set(p["held_fold"] for p in r["pairs"])) == [0, 1, 2, 3, 4]
checks["no_duplicate_pairs"] = len({(p["assay"], p["held_fold"]) for p in r["pairs"]}) == len(r["pairs"])

# 8. seed 语义 = held_fold 轮换，非 np.random.seed 假重复
checks["seed_is_held_fold"] = "held_fold" in r["seed_semantics"] and "NOT np.random.seed" in r["seed_semantics"]
# 每 (assay,fold) 的 held-out 样本集真实不同：n_held 均为正且组合唯一
checks["real_fold_rotation"] = all(p.get("n_held", 0) > 0 for p in r["pairs"])

# 9. 单变量逐字核对 + 相对 B-2 仅执行参数变化
m1_src = (B1 / "reproduce_m1.py").read_text()
b2_src = (B2 / "reproduce_b2.py").read_text()
b2b_src = (HERE / "reproduce_b2b.py").read_text()
for token in ["np.linalg.norm(h, axis=1) / T", "w = np.exp(scores); w = w / w.sum()",
              "ALPHA = 1.0", "T = 1.0", "head(N_TRAIN)", "head(N_HELD)"]:
    checks[f"token_{token[:14]}"] = token in b2b_src
checks["attention_formula_same_as_m1"] = (
    "np.linalg.norm(h, axis=1) / T" in m1_src and "np.linalg.norm(h, axis=1) / T" in b2b_src
)
# 实验变量零变化：顶层实验常量（除 cap）与关键函数源码逐字一致
const_names = ["ALPHA", "T", "MAX_LEN", "N_TRAIN", "N_HELD", "T_CRIT_DF4", "T_CRIT_DF24", "FOLDS"]
def const_lines(s):
    return {n: next((l for l in s.splitlines() if l.startswith(n + " =")), None) for n in const_names}
checks["experiment_constants_identical"] = const_lines(b2b_src) == const_lines(b2_src)
def func_body(s, name):
    m = re.search(rf"^def {name}\b.*?(?=^def |\Z)", s, re.M | re.S)
    return m.group(0) if m else None
for fn in ["pool_mean", "pool_attention", "ridge_predict", "load_assay_fold", "spearman", "mean_ci"]:
    checks[f"func_{fn}_identical"] = func_body(b2b_src, fn) == func_body(b2_src, fn)
# assay 清单逐字一致
checks["assays_list_identical"] = (
    re.search(r"^ASSAYS = \[.*?^\]", b2b_src, re.M | re.S).group(0)
    == re.search(r"^ASSAYS = \[.*?^\]", b2_src, re.M | re.S).group(0)
)
# 不拼接 B-2 旧数据：脚本不读取 B-2 result.json
checks["no_b2_result_concat"] = "B2/result.json" not in b2b_src and "b2_result" not in b2b_src.lower()

# 10. 非容量断言
checks["zero_new_params"] = r["attention"]["new_learnable_parameters"] == 0
checks["no_external_label"] = r["attention"]["external_label_info"] is False
checks["model_35m"] = "35M" in r["model"]

# 11. CI 描述性、无 p 值、非 IID 标注 + 数值自洽
ci = r["ci"]
checks["ci_descriptive_only"] = ci["descriptive_only"] is True
checks["ci_no_pvalue"] = ci["no_p_value"] is True
checks["ci_non_iid_caveat"] = "非 IID" in ci["independence_caveat"]
checks["ci_across_n_25"] = ci["across_assay"]["n"] == 25
checks["ci_per_assay_n"] = all(v["n"] == 5 for v in ci["per_assay"].values())
deltas = [p["delta"] for p in r["pairs"]]
recomputed_mean = sum(deltas) / len(deltas)
checks["ci_mean_selfconsistent"] = abs(ci["across_assay"]["mean"] - recomputed_mean) < 2e-5
n_pos = sum(1 for d in deltas if d > 0)
checks["sign_consistency_selfconsistent"] = abs(ci["sign_consistency_pos_frac"] - n_pos / len(deltas)) < 2e-5

# 12. 基线锚点守卫
checks["baseline_anchor_ok"] = r["baseline_anchor"]["ok"] is True

# 13. 裁决树一致性（完整三分支）
branch = r["decision_branch"]
across = ci["across_assay"]
gate_ok = r["gate"]["ok"]
timed_out = r["timed_out"]
if timed_out or not r["baseline_anchor"]["ok"] or r["n_pairs"] != 25:
    expected = "case_C_integrity_fail_or_timeout"
elif across["mean"] > 0 and across["ci95_lo"] > 0 and gate_ok:
    expected = "case_A_consistent_positive"
else:
    expected = "case_B_robust_null"
checks["decision_branch_consistent"] = branch == expected
if timed_out or r["n_pairs"] != 25:
    checks["case_C_honest"] = (
        branch == "case_C_integrity_fail_or_timeout"
        and r["gate"]["flag"] == "INTEGRITY_FAIL"
    )
else:
    checks["case_C_honest"] = r["gate"]["flag"] != "INTEGRITY_FAIL"

# 14. 六字段固定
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

# 15. 三值守恒（现场 authoritative_state）
auth = json.loads((HERE.parent / "authoritative_state.json").read_text())
checks["three_values_conserved"] = (
    auth.get("verdict") == "GAP_INCONCLUSIVE"
    and auth.get("l3_claimed") is False
    and auth.get("absolute_claimed") is False
)

# ---- 输出 ----
npass = sum(1 for v in checks.values() if v)
print(f"VERIFY (discipline): {npass}/{len(checks)} PASS")
for k, v in checks.items():
    if not v:
        print(f"  [FAIL] {k}")
completeness = (r["n_pairs"] == 25 and not timed_out
                and all(v == 5 for v in per_assay_counts.values()))
print(f"COMPLETENESS: {r['n_pairs']}/25 pairs | timed_out={timed_out} | "
      f"per_assay={per_assay_counts} | {'COMPLETE' if completeness else 'INCOMPLETE'}")
print(f"branch = {branch} | across_delta = {across['mean']:+.6f} "
      f"CI[{across['ci95_lo']:+.6f},{across['ci95_hi']:+.6f}] | pos_frac = {ci['sign_consistency_pos_frac']}")
print("ALL_PASS" if all(checks.values()) and completeness else "HAS_FAILURE_OR_INCOMPLETE")
