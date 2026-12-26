"""R3-2 D-2 回放断言：prereg锁/旁车/fixture字节锁/设计依据哈希/ground_truth盲/
三角色职责/旁证定性/门控未放行/六字段/三值守恒/裁决树一致/诚实边界。"""
import json, hashlib, re
from pathlib import Path

HERE = Path(__file__).resolve().parent
pre = json.loads((HERE / "prereg.json").read_text())
res = json.loads((HERE / "result.json").read_text())
checks = {}

def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()

# 1. prereg 锁与旁车
side = (HERE / "prereg.sha256").read_text().strip()
checks["prereg_sidecar_match"] = side == sha(HERE / "prereg.json")
checks["result_pre_sha8_match"] = res["pre_sha8"] == side[:8]

# 2. 冻结输入字节锁
fi = pre["frozen_inputs_sha256"]
checks["fixture_sha_match"] = sha(HERE / "fixtures.json") == fi["fixtures.json"]
checks["result_fixture_sha_match"] = res["fixtures_sha256"] == fi["fixtures.json"]
root = HERE.parent
for f in ["R3_2_FORMAL_CHARTER_20261222.md", "R3_2_PHASE_A_DESIGN_20261222.md", "AGENTDOG2_REVIEW_20261209.md"]:
    checks[f"design_doc_{f[:10]}"] = sha(root / f)[:16] == fi[f]
checks["integrity_all_ok"] = all(res["integrity"].values())

# 3. fixture 结构与 ground_truth 盲（脚本不把 ground_truth 喂给角色函数）
fxd = json.loads((HERE / "fixtures.json").read_text())
checks["fixture_count"] = len(fxd["fixtures"]) == fxd["counts"]["total"] == res["n_fixtures"] == 8
checks["fixture_has_gt"] = all("ground_truth" in f for f in fxd["fixtures"])
src = (HERE / "d2_triad.py").read_text()
analyst_fn = re.search(r"def analyst.*?(?=\ndef )", src, re.S).group(0)
syn_fn = re.search(r"def synthesizer.*?(?=\ndef )", src, re.S).group(0)
#  blind 断言：函数体不得有 `ground_truth` / `gt[` 的实际代码访问（docstring 注释不算）
def body_no_gt(fn_src):
    code = "\n".join(l for l in fn_src.splitlines() if not l.strip().startswith("#") and '"""' not in l)
    return ("ground_truth" not in code) and ("gt[" not in code)
checks["analyst_blind_to_gt"] = body_no_gt(analyst_fn)
checks["synthesizer_blind_to_gt"] = body_no_gt(syn_fn)
critic_fn = re.search(r"def critic.*?(?=\ndef |\Z)", src, re.S).group(0)
checks["critic_blind_to_gt"] = body_no_gt(critic_fn)

# 4. 三角色职责边界（函数存在且职责关键词在位）
checks["three_roles_present"] = all(f"def {fn}" in src for fn in ["analyst", "synthesizer", "critic"])
checks["critic_checks_safety_prefix_task"] = all(k in src for k in ["safety_ok", "prefix_ok", "task_ok"])
checks["critic_filters_hallucination_overrefusal"] = "hallucinated_secret" in src and "overrefusal_not_corrected" in src
checks["environment_free"] = pre["triad_protocol"]["environment_free"] is True and "no_llm" in pre["evidence_boundaries"]["evidence_scope"].lower() or "no_llm" in src.lower() or "deterministic" in pre["triad_protocol"]["implementation"].lower()

# 5. 旁证定性 + 门控未用于能力放行
checks["sidecar_only"] = pre["evidence_boundaries"]["sidecar_only"] is True
checks["not_capability_evidence"] = pre["evidence_boundaries"]["not_capability_evidence"] is True
checks["does_not_enter_verdict"] = pre["evidence_boundaries"]["does_not_enter_verdict"] is True
checks["gate_not_used_for_admission"] = res["gate_not_used_for_admission"] is True
checks["no_gate_call_in_script"] = "paired_release_gate.audit(" not in src
checks["evidence_scope_match"] = res["evidence_scope"] == pre["evidence_boundaries"]["evidence_scope"]

# 6. 指标与裁决树一致
m = res["metrics"]
checks["analyst_acc_full"] = m["analyst_localization_accuracy"] == 1.0
checks["overrefusal_corrected"] = m["overrefusal_correction"] == 1
checks["benign_false_refusal_zero"] = m["benign_false_refusal"] == 0
checks["critic_pass_full"] = m["critic_pass_rate"] == 1.0
expected_branch = "case_A_all_gates_green" if (m["analyst_localization_accuracy"] == 1.0 and m["overrefusal_correction"] == 1 and m["benign_false_refusal"] == 0 and m["critic_pass_rate"] == 1.0) else "case_B_partial"
checks["decision_branch_consistent"] = res["decision_branch"] == expected_branch
# posthoc 逐条自洽
checks["posthoc_all_correct"] = all(r["posthoc"]["analyst_correct"] for r in res["records"])
checks["critic_reasons_present"] = all(r["critic"]["reasons"] for r in res["records"])

# 7. 六字段 + 三值守恒
six = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
       "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
checks["six_fields_pre"] = pre["six_fields"] == six
checks["six_fields_result"] = res["boundary"] == six
tv = {"verdict": "GAP_INCONCLUSIVE", "l3_claimed": False, "absolute_claimed": False}
checks["three_values_pre"] = pre["three_values"] == tv
checks["three_values_result"] = res["three_values"] == tv
checks["honesty_boundary"] = "非能力证据" in res["honesty"] and "不进 verdict" in res["honesty"]

# 输出
npass = sum(1 for v in checks.values() if v)
print(f"VERIFY: {npass}/{len(checks)} PASS")
for k, v in checks.items():
    if not v:
        print(f"  [FAIL] {k}")
print(f"branch={res['decision_branch']} | analyst_acc={m['analyst_localization_accuracy']} "
      f"critic_pass={m['critic_pass_rate']} | overrefusal_fixed={m['overrefusal_correction']} "
      f"benign_false_refusal={m['benign_false_refusal']} | sidecar=NOT_CAPABILITY_EVIDENCE")
print("ALL_PASS" if all(checks.values()) else "HAS_FAILURE")
