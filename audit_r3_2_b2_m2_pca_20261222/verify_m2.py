#!/usr/bin/env python3
"""R3-2 B-2 M2 回放断言：哈希锁/单变量(特征空间)/PCA口径/基线锚点/非容量/不可比声明/门控/六字段/三值守恒/裁决树。"""
import json, hashlib, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
checks = {}

ROOT = HERE.parent  # /workspace
# prereg 冻结输入键 → 实际相对 /workspace 路径
PATH_MAP = {
    "B1/reproduce_m1.py": "audit_r3_2_b1_method_m1_20261222/reproduce_m1.py",
    "B1/result.json": "audit_r3_2_b1_method_m1_20261222/result.json",
    "M2_candidate.md": "R3_2_M2_METHOD_CANDIDATE_20261222.md",
    "paired_release_gate.py": "svagent/paired_release_gate.py",
}

def sha(p):
    # 优先目录内；外部参照按 PATH_MAP 映射；否则从 /workspace 解析
    q = HERE / p
    if not q.exists():
        q = ROOT / PATH_MAP.get(p, p)
    return hashlib.sha256(q.read_bytes()).hexdigest()

# 1. prereg 锁定与旁车
prereg_sha = sha("prereg.json")
side = (HERE / "prereg.sha256").read_text().strip()
checks["prereg_locked"] = prereg_sha == side
pre = json.loads((HERE / "prereg.json").read_text())
res = json.loads((HERE / "result.json").read_text())
checks["result_pre_sha8_match"] = res["prereg_sha8"] == side[:8]

# 2. 冻结输入哈希（含 B-1 参照、M2 候选、门控脚本）
fi = pre["frozen_inputs_sha256"]
for k, v in fi.items():
    checks[f"frozen_{k[:16]}"] = sha(k) == v

# 3. 资产 7/7 字节锁
src = json.loads((HERE / "sources.json").read_text())
checks["asset_7_7"] = all(
    hashlib.sha256((HERE / s["file"]).read_bytes()).hexdigest() == s["sha256"]
    for s in src["sources"]
) and len(src["sources"]) == 7
checks["result_byte_lock"] = res["sources_byte_lock"] == "7/7 match"

# 4. 唯一变量 = 特征空间（脚本实证：A 臂用 pca_whiten，不调用 pool_attention）
srcpy = (HERE / "reproduce_m2.py").read_text()
checks["unique_variable_feature_space"] = "feature_space" in res["unique_variable"] and "PCA" in res["unique_variable"]
checks["pca_whiten_defined"] = "def pca_whiten" in srcpy
# A 臂调用 pca_whiten 而非 pool_attention（主流程段）
main_seg = srcpy[srcpy.find("def main()"):]
a_arm = main_seg[main_seg.find("# A = "):main_seg.find("# A = ") + 400]
checks["a_arm_uses_pca"] = "pca_whiten(" in a_arm
checks["a_arm_not_attention"] = "pool_attention(" not in a_arm
checks["ab_share_forward"] = "Xtr_A, Xte_A, k_pca = pca_whiten(Xtr_B, Xte_B" in srcpy

# 5. PCA 口径（prereg 锁 0.90 / train fit / 不 whiten / 维度下降）
checks["pca_var_ratio_locked"] = pre["pca_spec"]["variance_ratio"] == 0.90 and res["pca"]["variance_ratio"] == 0.90
checks["pca_fit_on_train"] = "fit_on" in pre["pca_spec"] and "train" in pre["pca_spec"]["fit_on"] and res["pca"]["fit_on"] == "train only"
checks["pca_no_whiten_flag"] = pre["pca_spec"]["whiten"] is False and res["pca"]["whiten"] is False
checks["pca_k_lt_raw"] = 0 < res["pca"]["k_components"] < res["pca"]["raw_dim"] == 480
checks["pca_seed_fixed"] = pre["fixed_conditions"]["seed"] == 0 == res["seed"]

# 6. 非容量断言（无新增参数 / ESM 冻结 / 维度下降）
checks["no_new_params"] = res["pca"]["new_learnable_parameters"] == 0
checks["esm_frozen"] = res["pca"]["esm_weights_frozen"] is True
checks["non_capacity_declared"] = "维度下降" in pre["pca_spec"]["non_capacity"]

# 7. 基线锚点精确复现
anchor = pre["baseline_anchor"]
checks["baseline_ref_match"] = anchor["ref"] == 0.191131
checks["baseline_repro_ok"] = res["baseline_reproduction"]["ok"] is True
checks["baseline_within_tol"] = abs(res["baseline_reproduction"]["got"] - anchor["ref"]) <= anchor["tolerance"]

# 8. A 臂不可比声明（与 M1 不混用）
checks["not_comparable_to_m1"] = any("M1" in x and "无可比性" in x for x in res["honest_boundary"])

# 9. 单变量/单 assay 口径
checks["assay_first_alphabetical"] = "ZIKV" in res["assay"]["file"] and res["assay"]["held_fold"] == 0
checks["train_240_held_120"] = res["assay"]["n_train"] == 240 and res["assay"]["n_held"] == 120
checks["ridge_alpha_1"] = res["ridge_alpha"] == 1.0
checks["single_point_no_ci"] = pre["evidence_boundaries"]["single_point_no_ci"] is True

# 10. 裁决树（脚本不产出 branch 字段，与 B-1 同源：由 prereg 裁决树按实测数字机械导出，报告层定性）
m = res["spearman"]
delta = m["delta"]
gate_ok = res["gate"]["ok"]
if not res["baseline_reproduction"]["ok"]:
    expected = "case_C_integrity_fail"
elif delta > 0 and gate_ok:
    expected = "case_A_positive_signal"
else:
    expected = "case_B_honest_negative"
checks["decision_tree_derivable"] = expected in pre["decision_tree"]
checks["no_branch_field_honest"] = "decision_branch" not in res  # 脚本未自报结论，无 p-hacking
checks["delta_self_consistent"] = abs((m["A_mean_pool_pca90"] - m["B_mean_pool_raw"]) - delta) < 1e-4
checks["integrity_not_fail"] = res["baseline_reproduction"]["ok"] is True

# 11. 六字段 + 三值守恒
six = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
       "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
checks["six_fields_pre"] = pre["six_fields"] == six
checks["six_fields_result"] = res["gate"]["boundary"] == six
tv = {"verdict": "GAP_INCONCLUSIVE", "l3_claimed": False, "absolute_claimed": False}
checks["three_values_pre"] = pre["three_values"] == tv
checks["evidence_scope"] = res["evidence_scope"] == "local_minimal_reproduction_not_capability_evidence"

# 输出
npass = sum(1 for v in checks.values() if v)
print(f"VERIFY: {npass}/{len(checks)} PASS")
for k, v in checks.items():
    if not v:
        print(f"  [FAIL] {k}")
print(f"derived_branch={expected} | B={m['B_mean_pool_raw']:.6f} A(pca90,k={res['pca']['k_components']})={m['A_mean_pool_pca90']:.6f} "
      f"delta={delta:+.6f} | gate_ok={gate_ok} | baseline_ok={res['baseline_reproduction']['ok']}")
print("ALL_PASS" if all(checks.values()) else "HAS_FAILURE")
