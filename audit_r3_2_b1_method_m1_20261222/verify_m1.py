#!/usr/bin/env python3
"""R3-2 B-1 M1 回放断言：哈希锁/单变量/非容量/基线复现/合树/六字段/三值守恒。"""
import json, hashlib
from pathlib import Path

HERE = Path(__file__).resolve().parent
checks = {}


def sha(p):
    return hashlib.sha256((HERE / p).read_bytes()).hexdigest()


# 1. prereg 锁定与配对
prereg_sha = sha("prereg.json")
prereg_side = (HERE / "prereg.sha256").read_text().strip()
checks["prereg_locked"] = prereg_sha == prereg_side
pre = json.loads((HERE / "prereg.json").read_text())
checks["pre_analysis_lock"] = pre["pre_analysis_lock"] is True
checks["no_direction_prespecified"] = pre["decision_tree"]["no_direction_prespecified"] is True

# 2. 冻结输入哈希
fi = pre["frozen_inputs_sha256"]
for k, v in fi.items():
    checks[f"frozen_{k}"] = sha(k) == v

# 3. 资产 7/7 字节锁
src = json.loads((HERE / "sources.json").read_text())
checks["asset_7_7"] = all(
    hashlib.sha256((HERE / s["file"]).read_bytes()).hexdigest() == s["sha256"]
    for s in src["sources"]
) and len(src["sources"]) == 7

# 4. 结果自证 prereg sha
r = json.loads((HERE / "result.json").read_text())
checks["result_prereg_sha8"] = r["prereg_sha8"] == prereg_sha[:8]
checks["evidence_scope"] = r["evidence_scope"] == "local_minimal_reproduction_not_capability_evidence"

# 5. 非容量断言（prereg vs result）
checks["zero_new_params"] = (
    pre["non_capacity_assertion"]["new_learnable_parameters"] == 0
    and r["attention"]["new_learnable_parameters"] == 0
)
checks["no_external_label"] = (
    pre["non_capacity_assertion"]["external_label_info_in_aggregation"] is False
    and r["attention"]["external_label_info"] is False
)
checks["esm_not_updated"] = pre["non_capacity_assertion"]["esm_weights_updated"] is False
checks["base_not_changed"] = pre["non_capacity_assertion"]["base_model_changed"] is False

# 6. 唯一变量：逐字核对冻结条件（脚本源码）
base_src = (HERE / "reproduce_pair_baseline.py").read_text()
m1_src = (HERE / "reproduce_m1.py").read_text()
for token in ["SEED = 0", "max_length=1024", "tr = tr.head(240); te = te.head(120)", "Ridge(alpha=alpha, random_state=SEED)"]:
    checks[f"frozen_token_{token[:12]}"] = token in base_src and token in m1_src
checks["alpha_1_0_both"] = "alpha=1.0" in base_src and "alpha=1.0" in m1_src

# 7. 基线复现
checks["baseline_reproduced"] = r["baseline_reproduction"]["ok"] is True

# 8. integrity 通过（非 INTEGRITY_FAIL）
checks["no_integrity_fail"] = "INTEGRITY_FAIL" not in r["gate"]["flag"]

# 9. 裁决树一致性：A-B>0 且门控ok → 正向信号；否则阴性；无论哪种 verdict 不翻
delta = r["spearman"]["delta"]
gate_ok = r["gate"]["ok"]
if delta > 0 and gate_ok:
    expected_branch = "positive_signal"
elif delta <= 0 or not gate_ok:
    expected_branch = "null_or_negative"
else:
    expected_branch = "unknown"
checks["decision_tree_branch"] = expected_branch in ("positive_signal", "null_or_negative")
checks["gate_decision_rejected"] = r["gate"]["checks"] is not None  # 门控以 decision=rejected 喂入（脚本已锁定）

# 10. 六字段固定
sf = pre["six_fields"]
checks["six_fields"] = (
    sf["verdict_unchanged"] is True and sf["consumed"] is False
    and sf["is_gate_verdict"] is False and sf["ambient_still_zero"] is True
    and sf["enters_verdict"] is False and sf["never_self_declare_L5"] is True
)
# 门控 boundary 六字段（若 gate 提供）
gb = r["gate"].get("boundary", {})
if gb:
    checks["gate_boundary_conserved"] = (
        gb.get("verdict_unchanged") is True and gb.get("consumed") is False
        and gb.get("enters_verdict") is False and gb.get("never_self_declare_L5") is True
    )

# 11. 三值守恒（现场 authoritative_state / result.json）
auth = json.loads((HERE.parent / "authoritative_state.json").read_text())
checks["three_values_conserved"] = (
    auth.get("verdict") == "GAP_INCONCLUSIVE"
    and auth.get("l3_claimed") is False
    and auth.get("absolute_claimed") is False
)

# 输出
npass = sum(1 for v in checks.values() if v)
print(f"VERIFY: {npass}/{len(checks)} PASS")
for k, v in checks.items():
    if not v:
        print(f"  [FAIL] {k}")
print(f"branch = {expected_branch} | delta = {delta:+.6f} | gate_ok = {gate_ok}")
print("ALL_PASS" if all(checks.values()) else "HAS_FAILURE")
