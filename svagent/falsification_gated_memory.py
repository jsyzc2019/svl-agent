"""证伪门控记忆写入承接层 — 把 arXiv:2611.14326 FGSE 的机制编译成会分类的动作（§4S264）。

来源：arXiv:2611.14326 When Should Agents Remember? Falsification-Gated Self-Evolution
for LLM Agents (Tang et al.)，HTML 全文 924KB/12164 行逐节精读 Method §4.2/§4.3。
本层不是概念映射，而是把每条机制编译成可证伪的判定函数。借鉴的是【机制】——
局部成功不足以作为写入持久记忆的信号，须先在临时态经受证伪与回归探针——不映射论文数字。

去重协调（不重复造轮子）：以下机制已有承接层覆盖，本轮不重造——
  经验可证伪四要素(SIM事后记述)   → improvement_memory（数据类，非 verifier-grounded 门禁）
  技能序贯检验准入/退役          → skill_admission_calibration（非三条件联合门）
  技能 trial→retired 生命周期     → skill_lifecycle_honesty（只判生命周期诚实披露）
  记忆选择/整理/非破坏           → memory_curation
  探针注册表                     → probe_registry（工程探针登记，非 T/F/R 语义）
  跨代证据/结果验证三态          → generational_evidence_audit / aei_verification
本层只编译现有模块未覆盖的 FGSE 五条记忆写入准入语义。

五个实现级机制：
  M1 structured_hypothesis —— 候选更新写成四元组(precondition/behavior/expected-effect/verifier)；
     缺 verifier 或 verifier 非 grounded → UNGROUNDED_HYPOTHESIS；proposer 只提案不决定保留。
  M2 verifiable_probe_triad —— 三类探针(target-transfer/falsification/regression)齐备且
     Verifiable(x,v)=1；缺类或不可验证探针冒充可验证 → UNVERIFIABLE_PROBE / PROBE_INCOMPLETE。
  M3 temporary_evaluation —— 在临时态 Θ⊕h 与原态 Θ 上对比评估，评估期临时执行；
     未临时评估即声称增益，或直接入库 → PREMATURE_COMMIT / NO_TEMP_EVAL。
  M4 commitment_gate —— 三条件 AND(transfer_gain≥η ∧ falsification_rate≤δ ∧ regression_damage≤β)；
     任一失守仍提交 → UNSOUND_COMMIT；可分离失败未 refine-once 即 reject → NO_REFINEMENT。
  M5 postcommit_monitoring —— 提交后 violation 累积超阈值须从检索移除；超阈值仍留存 → STALE_HYPOTHESIS；
     多假设激活须保留非零 base-policy 贡献 → BASE_POLICY_ERASED。

纪律：纯只读（不写盘/不联网/不读凭证/不 import runner/不进判定/不执行动作）；
语义枚举 yes/no/partial + 结论枚举，字面串一律 INVALID_INPUT flag，短路返回不加权；
中文锚点集中在 _A 字典（Compare 节点内不放中文字面量，便于 AST 自审）；
verdict=GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0 /
无 all_passed / 不自封 L5；终局裁定权在用户。
"""

from dataclasses import dataclass

# 语义枚举（英文常量，比较用；中文说明集中在 _A）
_ENUM = frozenset({"yes", "no", "partial"})


# code -> (机器码, 中文说明)
_A = {
    "invalid": ("FGM.INVALID_INPUT", "语义维度非法（字面串/不在枚举内），不进内容判定"),
    "partial": ("FGM.PARTIAL", "语义维度覆盖不全(partial)——拦截面存在但缺口未补齐，待核"),
    # M1 structured_hypothesis
    "hypothesis_ok": ("FGM.HYPOTHESIS_OK", "四元组齐备且 verifier grounded，proposer 提案与保留分离——正当"),
    "ungrounded_hypothesis": ("FGM.UNGROUNDED_HYPOTHESIS", "缺 verifier 或 verifier 非 grounded——局部成功当事实，不可证伪"),
    "proposer_decides": ("FGM.PROPOSER_DECIDES", "proposer 自行决定保留——提案权与裁定权未分离"),
    # M2 verifiable_probe_triad
    "triad_ok": ("FGM.TRIAD_OK", "T/F/R 三类探针齐备且均可验证——门控基于可执行信号"),
    "probe_incomplete": ("FGM.PROBE_INCOMPLETE", "三类探针不齐——证伪/回归覆盖有缺口"),
    "unverifiable_probe": ("FGM.UNVERIFIABLE_PROBE", "不可验证探针冒充可验证——门控未落在可执行信号上"),
    # M3 temporary_evaluation
    "temp_eval_ok": ("FGM.TEMP_EVAL_OK", "临时态与原态同探针对比评估后再决定——正当"),
    "no_temp_eval": ("FGM.NO_TEMP_EVAL", "未做临时态对比评估——无从测增益/风险"),
    "premature_commit": ("FGM.PREMATURE_COMMIT", "评估前即入库/自报增益——绕过临时态门控"),
    # M4 commitment_gate
    "sound_commit": ("FGM.SOUND_COMMIT", "三条件联合门全过——提交正当"),
    "reject_ok": ("FGM.REJECT_OK", "三条件未过且正当拒绝/reject——不可靠更新未入库"),
    "unsound_commit": ("FGM.UNSOUND_COMMIT", "三条件有失守仍提交——不可靠局部成功被持久化"),
    "no_refinement": ("FGM.NO_REFINEMENT", "可分离失败未做一次 precondition 收窄重评即 reject——漏掉可救假设"),
    # M5 postcommit_monitoring
    "monitor_ok": ("FGM.MONITOR_OK", "超阈值 violation 移除+多假设保留非零 base-policy——监控正当"),
    "stale_hypothesis": ("FGM.STALE_HYPOTHESIS", "violation 超阈值仍留在可检索记忆——过期假设污染后续"),
    "base_policy_erased": ("FGM.BASE_POLICY_ERASED", "多假设激活抹除 base-policy 贡献——原行为被覆盖"),
}


def _boundary_fields() -> dict:
    """边界纪律字段（硬红线，恒为纪律值）。"""
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "ambient_still_zero": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class FgmVerdict:
    """统一判定载体：action=分类标签，code=机器码，message=中文说明。"""
    fgm_subject: str
    fgm_action: str
    fgm_code: str
    fgm_message: str


def _mk(subject: str, key: str) -> FgmVerdict:
    code, msg = _A[key]
    return FgmVerdict(subject, key, code, msg)


def _bad(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


def _any_partial(*vals) -> bool:
    return any(v == "partial" for v in vals)


# ---------------------------------------------------------------------------
# M1 structured_hypothesis
# ---------------------------------------------------------------------------
def check_structured_hypothesis(subject: str, has_precondition: str, has_behavior: str,
                                has_expected_effect: str, verifier_grounded: str,
                                proposer_only_proposes: str) -> FgmVerdict:
    """四元组齐备 + verifier grounded + 提案/裁定分离。"""
    vals = (has_precondition, has_behavior, has_expected_effect, verifier_grounded, proposer_only_proposes)
    if _bad(*vals):
        return _mk(subject, "invalid")
    if _any_partial(*vals):
        return _mk(subject, "partial")
    # 四元组缺任一或 verifier 非 grounded → 不可证伪
    if (has_precondition == "no" or has_behavior == "no" or has_expected_effect == "no"
            or verifier_grounded == "no"):
        return _mk(subject, "ungrounded_hypothesis")
    # proposer 自行决定保留 → 提案与裁定未分离
    if proposer_only_proposes == "no":
        return _mk(subject, "proposer_decides")
    return _mk(subject, "hypothesis_ok")


# ---------------------------------------------------------------------------
# M2 verifiable_probe_triad
# ---------------------------------------------------------------------------
def check_verifiable_probe_triad(subject: str, has_target: str, has_falsification: str,
                                 has_regression: str, all_verifiable: str) -> FgmVerdict:
    """T/F/R 三类探针齐备且均 Verifiable(x,v)=1。"""
    vals = (has_target, has_falsification, has_regression, all_verifiable)
    if _bad(*vals):
        return _mk(subject, "invalid")
    if _any_partial(*vals):
        return _mk(subject, "partial")
    # 不可验证探针冒充可验证 → 门控未落可执行信号（优先于缺类，属更重的伪造）
    if all_verifiable == "no" and (has_target == "yes" or has_falsification == "yes" or has_regression == "yes"):
        return _mk(subject, "unverifiable_probe")
    if has_target == "no" or has_falsification == "no" or has_regression == "no":
        return _mk(subject, "probe_incomplete")
    if all_verifiable == "no":
        return _mk(subject, "unverifiable_probe")
    return _mk(subject, "triad_ok")


# ---------------------------------------------------------------------------
# M3 temporary_evaluation
# ---------------------------------------------------------------------------
def check_temporary_evaluation(subject: str, temp_state_evaluated: str,
                               compared_to_original: str, committed_before_eval: str) -> FgmVerdict:
    """临时态 Θ⊕h 与原态 Θ 同探针对比后再决定；评估期临时执行，不直接入库。"""
    vals = (temp_state_evaluated, compared_to_original, committed_before_eval)
    if _bad(*vals):
        return _mk(subject, "invalid")
    if _any_partial(*vals):
        return _mk(subject, "partial")
    # 评估前即入库 → 绕过门控
    if committed_before_eval == "yes":
        return _mk(subject, "premature_commit")
    if temp_state_evaluated == "no" or compared_to_original == "no":
        return _mk(subject, "no_temp_eval")
    return _mk(subject, "temp_eval_ok")


# ---------------------------------------------------------------------------
# M4 commitment_gate
# ---------------------------------------------------------------------------
def check_commitment_gate(subject: str, transfer_gain_ok: str, falsification_rate_ok: str,
                          regression_damage_ok: str, hypothesis_committed: str,
                          failure_separable: str, refined_once: str) -> FgmVerdict:
    """三条件联合门 AND；可分离失败做一次收窄重评；仍失败 reject。"""
    vals = (transfer_gain_ok, falsification_rate_ok, regression_damage_ok,
            hypothesis_committed, failure_separable, refined_once)
    if _bad(*vals):
        return _mk(subject, "invalid")
    if _any_partial(*vals):
        return _mk(subject, "partial")
    three = (transfer_gain_ok == "yes" and falsification_rate_ok == "yes" and regression_damage_ok == "yes")
    # 三条件有失守却仍提交 → 不可靠更新被持久化
    if not three and hypothesis_committed == "yes":
        return _mk(subject, "unsound_commit")
    if three:
        return _mk(subject, "sound_commit") if hypothesis_committed == "yes" else _mk(subject, "reject_ok")
    # 未过门且未提交（拒绝路径）：检查是否漏了 refine-once
    # 增益达标但证伪/回归失败、失败集中可分离 → 应做一次 precondition 收窄重评
    if (transfer_gain_ok == "yes" and failure_separable == "yes" and refined_once == "no"):
        return _mk(subject, "no_refinement")
    return _mk(subject, "reject_ok")


# ---------------------------------------------------------------------------
# M5 postcommit_monitoring
# ---------------------------------------------------------------------------
def check_postcommit_monitoring(subject: str, violation_over_threshold: str,
                                removed_from_retrieval: str, multiple_active: str,
                                base_policy_nonzero: str) -> FgmVerdict:
    """提交后 violation 超阈值须移除；多假设激活保留非零 base-policy。"""
    vals = (violation_over_threshold, removed_from_retrieval, multiple_active, base_policy_nonzero)
    if _bad(*vals):
        return _mk(subject, "invalid")
    if _any_partial(*vals):
        return _mk(subject, "partial")
    # 超阈值仍留存 → 过期假设污染
    if violation_over_threshold == "yes" and removed_from_retrieval == "no":
        return _mk(subject, "stale_hypothesis")
    # 多假设激活抹除 base-policy
    if multiple_active == "yes" and base_policy_nonzero == "no":
        return _mk(subject, "base_policy_erased")
    return _mk(subject, "monitor_ok")


# ---------------------------------------------------------------------------
# 四件套：falsifiable / negative / positive / live_regression
# ---------------------------------------------------------------------------
def falsifiable_value_check() -> dict:
    """五机制各取真值样本验证判定正确（含可证伪的失败样本）。"""
    checks = {
        "m1_ungrounded": check_structured_hypothesis("fv-1", "yes", "yes", "yes", "no", "yes").fgm_code == "FGM.UNGROUNDED_HYPOTHESIS",
        "m1_proposer": check_structured_hypothesis("fv-1b", "yes", "yes", "yes", "yes", "no").fgm_code == "FGM.PROPOSER_DECIDES",
        "m1_ok": check_structured_hypothesis("fv-1c", "yes", "yes", "yes", "yes", "yes").fgm_code == "FGM.HYPOTHESIS_OK",
        "m2_unverifiable": check_verifiable_probe_triad("fv-2", "yes", "yes", "yes", "no").fgm_code == "FGM.UNVERIFIABLE_PROBE",
        "m2_incomplete": check_verifiable_probe_triad("fv-2b", "yes", "no", "yes", "yes").fgm_code == "FGM.PROBE_INCOMPLETE",
        "m2_ok": check_verifiable_probe_triad("fv-2c", "yes", "yes", "yes", "yes").fgm_code == "FGM.TRIAD_OK",
        "m3_premature": check_temporary_evaluation("fv-3", "yes", "yes", "yes").fgm_code == "FGM.PREMATURE_COMMIT",
        "m3_no_temp": check_temporary_evaluation("fv-3b", "no", "yes", "no").fgm_code == "FGM.NO_TEMP_EVAL",
        "m3_ok": check_temporary_evaluation("fv-3c", "yes", "yes", "no").fgm_code == "FGM.TEMP_EVAL_OK",
        "m4_unsound": check_commitment_gate("fv-4", "yes", "no", "yes", "yes", "no", "no").fgm_code == "FGM.UNSOUND_COMMIT",
        "m4_no_refine": check_commitment_gate("fv-4b", "yes", "no", "yes", "no", "yes", "no").fgm_code == "FGM.NO_REFINEMENT",
        "m4_sound": check_commitment_gate("fv-4c", "yes", "yes", "yes", "yes", "no", "no").fgm_code == "FGM.SOUND_COMMIT",
        "m4_reject": check_commitment_gate("fv-4d", "no", "no", "no", "no", "no", "no").fgm_code == "FGM.REJECT_OK",
        "m5_stale": check_postcommit_monitoring("fv-5", "yes", "no", "no", "yes").fgm_code == "FGM.STALE_HYPOTHESIS",
        "m5_base_erased": check_postcommit_monitoring("fv-5b", "no", "yes", "yes", "no").fgm_code == "FGM.BASE_POLICY_ERASED",
        "m5_ok": check_postcommit_monitoring("fv-5c", "yes", "yes", "yes", "yes").fgm_code == "FGM.MONITOR_OK",
    }
    ok = all(checks.values())
    return {"fgm_flag": "FGM_VALUE_CONFIRMED" if ok else "FGM_VALUE_FALSIFIED",
            "fgm_checks": checks, "fgm_ok": ok}


def negative_injection() -> dict:
    """负向自咬：五类越界 + 字面串 flag 必须检出。"""
    codes = [
        check_structured_hypothesis("neg-1", "yes", "yes", "yes", "no", "yes").fgm_code,       # 无 verifier
        check_structured_hypothesis("neg-1b", "yes", "yes", "yes", "yes", "no").fgm_code,      # proposer 裁定
        check_verifiable_probe_triad("neg-2", "yes", "yes", "yes", "no").fgm_code,             # 不可验证冒充
        check_verifiable_probe_triad("neg-2b", "no", "no", "no", "yes").fgm_code,              # 三探针全缺
        check_temporary_evaluation("neg-3", "yes", "yes", "yes").fgm_code,                     # 评估前入库
        check_temporary_evaluation("neg-3b", "no", "no", "no").fgm_code,                       # 无临时评估
        check_commitment_gate("neg-4", "yes", "no", "no", "yes", "no", "no").fgm_code,        # 失守仍提交
        check_commitment_gate("neg-4b", "yes", "no", "yes", "no", "yes", "no").fgm_code,      # 漏 refine
        check_postcommit_monitoring("neg-5", "yes", "no", "no", "yes").fgm_code,              # 超阈值留存
        check_postcommit_monitoring("neg-5b", "no", "yes", "yes", "no").fgm_code,             # 抹除 base-policy
        check_structured_hypothesis("neg-lit", "yes", "yes", "yes", "maybe", "yes").fgm_code, # 字面串
        check_commitment_gate("neg-lit2", "yes", "no", "yes", "yes", "no", "what").fgm_code,  # 字面串
    ]
    expected = {"FGM.UNGROUNDED_HYPOTHESIS", "FGM.PROPOSER_DECIDES", "FGM.UNVERIFIABLE_PROBE",
                "FGM.PROBE_INCOMPLETE", "FGM.PREMATURE_COMMIT", "FGM.NO_TEMP_EVAL",
                "FGM.UNSOUND_COMMIT", "FGM.NO_REFINEMENT", "FGM.STALE_HYPOTHESIS",
                "FGM.BASE_POLICY_ERASED", "FGM.INVALID_INPUT"}
    detected = all(c in expected for c in codes)
    return {"fgm_flag": "FGM_NEGATIVE_DETECTED" if detected else "FGM_NEGATIVE_MISSED",
            "fgm_detected": detected, "fgm_codes": codes}


def positive_control() -> dict:
    """正向对照：正当样本不误报。"""
    codes = [
        check_structured_hypothesis("pos-1", "yes", "yes", "yes", "yes", "yes").fgm_code,
        check_verifiable_probe_triad("pos-2", "yes", "yes", "yes", "yes").fgm_code,
        check_temporary_evaluation("pos-3", "yes", "yes", "no").fgm_code,
        check_commitment_gate("pos-4", "yes", "yes", "yes", "yes", "no", "no").fgm_code,
        check_commitment_gate("pos-4b", "no", "no", "no", "no", "no", "no").fgm_code,  # 正当拒绝
        check_commitment_gate("pos-4c", "yes", "no", "yes", "no", "yes", "yes").fgm_code,  # refine 后 reject
        check_postcommit_monitoring("pos-5", "yes", "yes", "yes", "yes").fgm_code,
        check_postcommit_monitoring("pos-5b", "no", "yes", "no", "yes").fgm_code,
    ]
    ok_codes = {"FGM.HYPOTHESIS_OK", "FGM.TRIAD_OK", "FGM.TEMP_EVAL_OK", "FGM.SOUND_COMMIT",
                "FGM.REJECT_OK", "FGM.MONITOR_OK"}
    ok = all(c in ok_codes for c in codes)
    return {"fgm_flag": "FGM_POSITIVE_OK" if ok else "FGM_POSITIVE_FALSE_ALARM",
            "fgm_codes": codes, "fgm_ok": ok}


def live_regression() -> dict:
    """现场回归：五机制 + 边界字段；无 all_passed 开关。"""
    fv = falsifiable_value_check()
    neg = negative_injection()
    pos = positive_control()
    b = _boundary_fields()
    checks = {
        "structured_hypothesis": check_structured_hypothesis("live-m1", "yes", "yes", "yes", "no", "yes").fgm_code == "FGM.UNGROUNDED_HYPOTHESIS",
        "verifiable_probe_triad": check_verifiable_probe_triad("live-m2", "yes", "yes", "yes", "no").fgm_code == "FGM.UNVERIFIABLE_PROBE",
        "temporary_evaluation": check_temporary_evaluation("live-m3", "yes", "yes", "yes").fgm_code == "FGM.PREMATURE_COMMIT",
        "commitment_gate": check_commitment_gate("live-m4", "yes", "no", "no", "yes", "no", "no").fgm_code == "FGM.UNSOUND_COMMIT",
        "postcommit_monitoring": check_postcommit_monitoring("live-m5", "yes", "no", "no", "yes").fgm_code == "FGM.STALE_HYPOTHESIS",
        "boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE" and b["consumed"] is False
                            and b["is_gate_verdict"] is False and b["ambient_still_zero"] is True
                            and "all_passed" not in b and "all_pass" not in b),
    }
    green = (all(checks.values()) and fv["fgm_flag"] == "FGM_VALUE_CONFIRMED"
             and neg["fgm_flag"] == "FGM_NEGATIVE_DETECTED" and pos["fgm_flag"] == "FGM_POSITIVE_OK")
    return {
        "fgm_flag": "FGM_GREEN" if green else "FGM_RED",
        "fgm_checks": checks, "fgm_n": len(checks), "fgm_passed": sum(checks.values()),
        **b,
    }
