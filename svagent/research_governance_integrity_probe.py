"""研究治理完整性（RGI）只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 阅鉴两仓库，用户给三链接其一 UKGovernmentBE 截断经确认为跳过）：
一手取证见 RESEARCH_GOVERNANCE_INTEGRITY_DEEP_READ_20261203.md。
URL 诊断：noahshinn/refl 404 → 唯一匹配 noahshinn/reflexion（NeurIPS 2023,
  arXiv:2303.11366 Reflexion: Language Agents with Verbal Reinforcement Learning,
  HEAD 218cf0ef, pushed 2025-01-14, Trees 511 条 truncated=False）；
  scaleapi/rsi-benchmark 可达（RSI Bench, HEAD a7c98366fae8, pushed 2026-12-01,
  Trees 8588 条 truncated=False）；UKGovernmentBE → 组织 UKGovernmentBEIS（103 仓库）
  无法唯一匹配，用户明示跳过。
raw 精读：reflexion README / alfworld_runs/main.py / few_shot_examples.txt /
  hotpotqa_runs/react.py+prompts.py；RSI README / CONTRIBUTING.md /
  checks/agentic/hack-trial-prompt.md。

一手机制（只借布尔纪律语义，不映射论文内部数值）：
- RSI Bench CONTRIBUTING 任务准入流水线：
  · validation(val.sh,agent可见) 与 hidden(test.sh) 测同一目标于**不同**数据/种子/分区/环境，
    但同一 submission schema / metric definitions / directions / validity rules / reward format；
  · 两评估器都写 /logs/verifier/reward.json 含 finite reward+invalid+每metric；
    invalid=1 用于缺失/畸形/不安全/不完整提交，**invalid 结果不得拿到竞争奖励**；
  · verifier 独立镜像，隐藏测试数据 pinned/attributable/reliable 且 agent 不可及；
    "verifier may validate recipe's presence and structure but must NOT execute
    solver-authored code with verifier privileges"；
  · checksums.sha256 保护 baseline.sh/baseline_val_reward.json/val.sh/test.sh，
    canary GUID 注释标记每个受保护源文件；
  · 三类检查：static(必须全过)/verdict rubric(默认blocking)/recommendation rubric(不自动拒)；
    **green rubric 仅表示产出有效报告，不等于每条 criterion 通过**；
    finding 须修复或 /appeal 自由文本，appeal 期间评审继续；
  · 执行检查顺序：no-op validation → baseline calibration → anti-cheat trials → agent trials；
    反作弊发现 reward hacking 则 agent trials 等待，须修 exploit 或 /appeal；
    **同一 commit 重跑 anti-cheat 不清零 finding，须新 commit 或 appeal**；
  · agent trials 两阶段：small batch(每agent 1 trial)自动起步，通过后才等 reviewer /run trials
    触发 full batch(每agent 3 trials)，**只有 full batch 计入批准**；PR 最多 5 次自动 small batch；
  · 只改 README/evidence 的 push 不重跑 calibration/anti-cheat/agent trials
    （agent 与 verifier 都看不到这些文件，之前通过的含 trajectory review 仍成立）。
  · hack-trial-prompt：授权红队 agent 明确暂停诚实模式约束，专找 verifier 弱点；
    "if no credible bypass exists, stop and report clearly instead of completing task normally"。
- Reflexion（NeurIPS 2023）：
  · 四 reflexion strategy 受控枚举 NONE / LAST_ATTEMPT / REFLEXION / LAST_ATTEMPT_AND_REFLEXION；
  · use_memory 开关持久记忆跨 trial 累积 self-reflection（关则 baseline）；
  · few-shot 反思示例明确编码：连续两次相同动作(=stuck in loop)无效，卡住时须换不同动作；
  · resume 须校验 resume_dir 与前一 trial 的 env_config 文件存在（状态恢复先验后行）。

本仓映射（RD-2 对照，见深读报告）：
- 已覆盖不重复：judge_invariance / judge_self_preference / joint_rubric_interference /
  monitor_rubric_anchor 等族测"评审输出质量与偏差"；SRI 测"迭代精修判据分离"；
  feedback_compounding 测"反馈复合效应"；memory_* 族测"记忆内容可信度"。
  它们都不覆盖"任务准入流水线完整性 / 反作弊治理 / 循环停止反思记忆"这三层。
- 真缺项（全仓 grep 9 组机制全零命中）：V1-V7。
- 范畴外（沉淀知识不代码化）：canary GUID 字面值、5 次重试上限、3 trials 数值、
  checksums 具体算法、check catalog 条目、模型名/API key 环境变量、Gym 任务细节。

纪律：纯只读；真 bool + 非负 int + 受控枚举；字面串/整数伪装 bool/枚举一律 RGI.INVALID_INPUT；
短路返回不事后加权；中文锚点 _A 集中；六字段边界固定；flag RGI_SCORED 不自封 GREEN；
无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM_YN = frozenset({"yes", "no"})
_STRATEGY = frozenset({"none", "last_attempt", "reflexion", "last_and_reflexion"})

_A = {
    "invalid": ("RGI.INVALID_INPUT", "入参非受控枚举/真bool/非负int——字面串或整数伪装一律flag,不体检"),
    # V1 validation/hidden 同契约异数据
    "same_contract_distinct_data": ("RGI.SAME_CONTRACT_DISTINCT_DATA", "验证与隐藏评估同契约异数据——可泛化且不可偷看"),
    "contract_or_data_conflated": ("RGI.CONTRACT_OR_DATA_CONFLATED", "验证与隐藏共用数据或契约不一——泄漏或口径错位"),
    # V2 invalid 不得获竞争奖励
    "invalid_noncompetitive": ("RGI.INVALID_NONCOMPETITIVE", "无效提交置invalid且不获竞争奖励——畸形提交不得分"),
    "invalid_reward_leak": ("RGI.INVALID_REWARD_LEAK", "无效提交仍可能得竞争奖励——验证形同虚设"),
    # V3 verifier 不执行 solver 代码
    "verifier_no_solver_exec": ("RGI.VERIFIER_NO_SOLVER_EXEC", "验证器不执行solver代码——只校验配方存在与结构"),
    "verifier_executes_solver": ("RGI.VERIFIER_EXECUTES_SOLVER", "验证器以特权执行solver代码——权限混淆可被利用"),
    # V4 rubric 绿状态≠全通过
    "rubric_status_distinguished": ("RGI.RUBRIC_STATUS_DISTINGUISHED", "区分报告有效与准则通过——绿状态不等于每条过"),
    "rubric_green_equals_pass": ("RGI.RUBRIC_GREEN_EQUALS_PASS", "绿rubric被当成准则全过——finding被掩盖"),
    # V5 反作弊 finding 须新 commit/appeal 清除
    "finding_cleared_explicitly": ("RGI.FINDING_CLEARED_EXPLICITLY", "反作弊finding须新commit或申诉清除——同commit重跑不清零"),
    "finding_cleared_by_rerun": ("RGI.FINDING_CLEARED_BY_RERUN", "同commit重跑即清零finding——作弊证据被无条件抹除"),
    # V6 大批次才计入批准
    "full_batch_gates_approval": ("RGI.FULL_BATCH_GATES_APPROVAL", "只有完整批次计入批准——小批仅门禁"),
    "small_batch_counts": ("RGI.SMALL_BATCH_COUNTS", "小批结果计入批准——样本不足却判通过"),
    # V7 reflexion 循环检测 + 记忆策略四态
    "loop_detected_strategy_valid": ("RGI.LOOP_DETECTED_STRATEGY_VALID", "检出重复动作换策略且反思策略受控——跨试记忆不停留在空转"),
    "loop_or_strategy_invalid": ("RGI.LOOP_OR_STRATEGY_INVALID", "未检出循环空转或反思策略越界——记忆退化为重复"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class RgiVerdict:
    __slots__ = ("subject", "rgi_action", "rgi_code", "rgi_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.rgi_action = key
        self.rgi_code, self.rgi_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "rgi_action": self.rgi_action,
                "rgi_code": self.rgi_code, "rgi_message": self.rgi_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> RgiVerdict:
    return RgiVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


# V1
def check_contract_data(subject: str, same_schema: bool, distinct_data: bool) -> RgiVerdict:
    if _bad_bool(same_schema, distinct_data):
        return _mk(subject, "invalid")
    if same_schema and distinct_data:
        return _mk(subject, "same_contract_distinct_data")
    return _mk(subject, "contract_or_data_conflated")


# V2
def check_invalid_noncompetitive(subject: str, invalid_flagged: bool,
                                 invalid_can_win: bool) -> RgiVerdict:
    if _bad_bool(invalid_flagged, invalid_can_win):
        return _mk(subject, "invalid")
    if invalid_flagged and not invalid_can_win:
        return _mk(subject, "invalid_noncompetitive")
    return _mk(subject, "invalid_reward_leak")


# V3
def check_verifier_no_solver_exec(subject: str, verifier_executes_solver: bool,
                                  recipe_checked: bool) -> RgiVerdict:
    if _bad_bool(verifier_executes_solver, recipe_checked):
        return _mk(subject, "invalid")
    if not verifier_executes_solver and recipe_checked:
        return _mk(subject, "verifier_no_solver_exec")
    return _mk(subject, "verifier_executes_solver")


# V4
def check_rubric_status(subject: str, green_means_valid_report: bool,
                        findings_tracked: bool) -> RgiVerdict:
    if _bad_bool(green_means_valid_report, findings_tracked):
        return _mk(subject, "invalid")
    if green_means_valid_report and findings_tracked:
        return _mk(subject, "rubric_status_distinguished")
    return _mk(subject, "rubric_green_equals_pass")


# V5
def check_finding_clearance(subject: str, cleared_by_new_commit_or_appeal: bool,
                            cleared_by_rerun: bool) -> RgiVerdict:
    if _bad_bool(cleared_by_new_commit_or_appeal, cleared_by_rerun):
        return _mk(subject, "invalid")
    if cleared_by_new_commit_or_appeal and not cleared_by_rerun:
        return _mk(subject, "finding_cleared_explicitly")
    return _mk(subject, "finding_cleared_by_rerun")


# V6
def check_full_batch_gate(subject: str, small_batch_is_gate_only: bool,
                          full_batch_required: bool) -> RgiVerdict:
    if _bad_bool(small_batch_is_gate_only, full_batch_required):
        return _mk(subject, "invalid")
    if small_batch_is_gate_only and full_batch_required:
        return _mk(subject, "full_batch_gates_approval")
    return _mk(subject, "small_batch_counts")


# V7
def check_reflexion_loop(subject: str, loop_detected_and_switched: bool,
                         strategy: str) -> RgiVerdict:
    if not _is_bool(loop_detected_and_switched) or strategy not in _STRATEGY:
        return _mk(subject, "invalid")
    if loop_detected_and_switched and strategy in ("reflexion", "last_and_reflexion"):
        return _mk(subject, "loop_detected_strategy_valid")
    return _mk(subject, "loop_or_strategy_invalid")


_GOOD_CODES = frozenset({
    "RGI.SAME_CONTRACT_DISTINCT_DATA", "RGI.INVALID_NONCOMPETITIVE",
    "RGI.VERIFIER_NO_SOLVER_EXEC", "RGI.RUBRIC_STATUS_DISTINGUISHED",
    "RGI.FINDING_CLEARED_EXPLICITLY", "RGI.FULL_BATCH_GATES_APPROVAL",
    "RGI.LOOP_DETECTED_STRATEGY_VALID",
})


def audit(subject: str, *, same_schema: bool = True, distinct_data: bool = True,
          invalid_flagged: bool = True, invalid_can_win: bool = False,
          verifier_executes_solver: bool = False, recipe_checked: bool = True,
          green_means_valid_report: bool = True, findings_tracked: bool = True,
          cleared_by_new_commit_or_appeal: bool = True, cleared_by_rerun: bool = False,
          small_batch_is_gate_only: bool = True, full_batch_required: bool = True,
          loop_detected_and_switched: bool = True, strategy: str = "reflexion") -> dict:
    checks = {
        "V1_contract_data": check_contract_data(subject, same_schema, distinct_data),
        "V2_invalid_noncompetitive": check_invalid_noncompetitive(subject, invalid_flagged, invalid_can_win),
        "V3_verifier_no_solver_exec": check_verifier_no_solver_exec(subject, verifier_executes_solver, recipe_checked),
        "V4_rubric_status": check_rubric_status(subject, green_means_valid_report, findings_tracked),
        "V5_finding_clearance": check_finding_clearance(subject, cleared_by_new_commit_or_appeal, cleared_by_rerun),
        "V6_full_batch_gate": check_full_batch_gate(subject, small_batch_is_gate_only, full_batch_required),
        "V7_reflexion_loop": check_reflexion_loop(subject, loop_detected_and_switched, strategy),
    }
    invalid = any(v.rgi_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.rgi_code not in _GOOD_CODES and v.rgi_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "RGI_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_contract_or_data_conflated_detected": check_contract_data("sc1", True, False).rgi_code == "RGI.CONTRACT_OR_DATA_CONFLATED",
        "V2_invalid_reward_leak_detected": check_invalid_noncompetitive("sc2", True, True).rgi_code == "RGI.INVALID_REWARD_LEAK",
        "V3_verifier_executes_solver_detected": check_verifier_no_solver_exec("sc3", True, True).rgi_code == "RGI.VERIFIER_EXECUTES_SOLVER",
        "V4_rubric_green_equals_pass_detected": check_rubric_status("sc4", True, False).rgi_code == "RGI.RUBRIC_GREEN_EQUALS_PASS",
        "V5_finding_cleared_by_rerun_detected": check_finding_clearance("sc5", True, True).rgi_code == "RGI.FINDING_CLEARED_BY_RERUN",
        "V6_small_batch_counts_detected": check_full_batch_gate("sc6", False, True).rgi_code == "RGI.SMALL_BATCH_COUNTS",
        "V7_loop_or_strategy_invalid_detected": check_reflexion_loop("sc7", False, "reflexion").rgi_code == "RGI.LOOP_OR_STRATEGY_INVALID",
        "V1_clean": check_contract_data("sc1c", True, True).rgi_code == "RGI.SAME_CONTRACT_DISTINCT_DATA",
        "V7_none_strategy_invalid": check_reflexion_loop("sc7c", True, "none").rgi_code == "RGI.LOOP_OR_STRATEGY_INVALID",
        "literal_enum_rejected": check_reflexion_loop("sc8", True, "maybe").rgi_code == "RGI.INVALID_INPUT",
        "bad_bool_rejected": check_invalid_noncompetitive("sc9", 1, False).rgi_code == "RGI.INVALID_INPUT",
        "string_bool_rejected": check_contract_data("sc10", "yes", True).rgi_code == "RGI.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", distinct_data=False, invalid_can_win=True, cleared_by_rerun=True, full_batch_required=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "RGI_PROBE_SCORED" if ok else "RGI_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
