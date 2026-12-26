#!/usr/bin/env python3
"""C-1 回放断言：prereg 锁/旁车/字节锁/冻结输入/重新定性/跨代口径/唯一变量/双锚点/裁决树/六字段/三值守恒。"""
import json, hashlib, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
checks = {}
MAP = {
    "B1/reproduce_m1.py": ROOT / "audit_r3_2_b1_method_m1_20261222/reproduce_m1.py",
    "B1/result.json": ROOT / "audit_r3_2_b1_method_m1_20261222/result.json",
    "cap150m/reproduce_pair_150m.py": ROOT / "research_rsicompass_20261222/real_run_probe/reproduce_pair_150m.py",
    "cap150m/result_150m.json": ROOT / "research_rsicompass_20261222/real_run_probe/result_150m.json",
    "paired_release_gate.py": ROOT / "svagent/paired_release_gate.py",
    "C1_plan.md": ROOT / "R3_C1_NEGATIVE_STABILITY_PLAN_20261222.md",
}


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


pre = json.loads((HERE / "prereg.json").read_text())
res = json.loads((HERE / "result.json").read_text())
src = json.loads((HERE / "sources.json").read_text())

# 1. prereg 锁 + 旁车
pre_hash = sha(HERE / "prereg.json")
sidecar = (HERE / "prereg.sha256").read_text().strip()
checks["prereg_sidecar_match"] = pre_hash == sidecar
checks["result_prereg_sha8_match"] = res["prereg_sha8"] == pre_hash[:8]

# 2. 冻结输入哈希
for k, v in pre["frozen_inputs_sha256"].items():
    p = HERE / k if k == "sources.json" else MAP.get(k)
    checks[f"frozen_{k[:20]}"] = (p is not None and p.exists() and sha(p) == v)

# 3. 资产字节锁 5/5
lock_ok = all(sha(HERE / s["file"]) == s["sha256"] for s in src["sources"])
checks["asset_5of5_lock"] = lock_ok and res["sources_byte_lock"] == "5/5 match"

# 4. 重新定性声明（核心）
rd = pre["redesign_declaration"]
checks["redesign_not_evolution"] = rd["is_cross_generational_evolution_validation"] is False
checks["redesign_is_negative_stability"] = rd["is_negative_stability_validation"] is True
rdr = res["redesign_declaration"]
checks["result_redesign_consistent"] = (rdr["is_cross_generational_evolution_validation"] is False
                                        and rdr["is_negative_stability_validation"] is True)

# 5. 跨代口径：gen1 复用值正确、gen2 本轮实测
cg = res["cross_generation"]
checks["gen1_delta_reused"] = abs(cg["gen1_35M"]["m1_delta"] - (-0.001632)) < 1e-6
checks["gen1_25pair_reused"] = (abs(cg["gen1_35M"]["m1_25pair_delta"] - (-0.000561)) < 1e-6
                                and cg["gen1_35M"]["m1_25pair_ci95"] == [-0.004136, 0.003014])
checks["gen2_measured"] = cg["gen2_150M"]["m1_delta"] is not None

# 6. 唯一变量：attention 公式与 M1 逐字一致、无 PCA/无新增参数/不更新底座
m1_src = MAP["B1/reproduce_m1.py"].read_text()
c1_src = (HERE / "reproduce_c1.py").read_text()
def body(s, name):
    m = re.search(rf"def {name}\(.*?\n(.*?)(?=\ndef |\Z)", s, re.S)
    return m.group(0) if m else ""
for fn in ["pool_attention", "pool_mean", "spearman", "embed_residue_hidden", "load_assay", "ridge_predict", "load_model"]:
    checks[f"fn_identical_{fn}"] = body(c1_src, fn) == body(m1_src, fn)
# 唯一跨代差异 = 模型目录常量：C-1 指 150M，M1 指 35M
checks["model_dir_is_150m"] = 'esm2_150m' in c1_src and 'ESM_DIR = HERE / "assets" / "esm2_150m"' in c1_src
checks["no_pca_in_c1"] = "pca" not in c1_src.lower()
att = res["attention"]
checks["attention_zero_params"] = att["new_learnable_parameters"] == 0
checks["attention_no_label_no_update"] = (att["external_label_info"] is False and att["updates_backbone"] is False)
checks["same_forward_shared"] = "shared_forward" in pre["single_variable_in_gen2"] and "共用" in pre["single_variable_in_gen2"]["shared_forward"]

# 7. 双锚点：gen2 B 复现 0.288694
br = res["baseline_reproduction"]
checks["gen2_anchor_ok"] = br["ok"] is True and abs(br["got"] - 0.288694) <= 0.0005

# 8. 非 IID / 描述性 / 无 p 值
ns = pre["no_significance_claim"]
checks["descriptive_no_p"] = ns["descriptive_only"] and ns["non_iid"] and ns["no_p_value"]

# 9. 裁决树一致（机械导出）
sp = res["spearman"]
delta = sp["delta"]
g2_stable = delta is not None and delta <= 0
g1_stable = -0.001632 <= 0
gate_ok = res["gate"]["ok"]
if g1_stable and g2_stable and not gate_ok:
    expected = "case_A_negative_stable"
elif delta is not None and delta > 0 and gate_ok:
    expected = "case_B_positive_in_one_gen"
else:
    expected = "case_C_integrity_fail"
checks["decision_branch_consistent"] = res["decision_branch"] == expected
checks["delta_self_consistent"] = (delta is not None and abs((sp["A_150m_attention"] - sp["B_150m_mean"]) - delta) < 1e-4)

# 10. 六字段 + 三值守恒
tv = pre["three_values_conservation"]
checks["three_values"] = (tv["verdict"] == "GAP_INCONCLUSIVE" and tv["l3_claimed"] is False
                          and tv["absolute_claimed"] is False)
sf = tv["six_fields"]
checks["six_fields"] = (sf == {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                               "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True})
gb = res["gate"]["boundary"]
checks["gate_boundary_six"] = all(gb.get(k) == v for k, v in sf.items())

# 输出
np_ = sum(1 for v in checks.values() if v)
print(f"VERIFY: {np_}/{len(checks)} PASS")
for k, v in checks.items():
    if not v:
        print(f"  [FAIL] {k}")
print(f"branch={res['decision_branch']} | gen1_delta={cg['gen1_35M']['m1_delta']:+.6f} "
      f"gen2_delta={delta:+.6f} | B={sp['B_150m_mean']:.6f} A={sp['A_150m_attention']:.6f} "
      f"| gate_ok={gate_ok} | timed_out={res['timed_out']}")
print("ALL_PASS" if all(checks.values()) else "HAS_FAILURE")
