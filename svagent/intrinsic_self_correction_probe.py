"""内在自我纠错治理(ISC)只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 阅鉴两篇：Google DeepMind 自我纠错 + 自评偏差）：
一手取证见 INTRINSIC_SELF_CORRECTION_DEEP_READ_20261203.md。
- arXiv:2310.01798《Large Language Models Cannot Self-Correct Reasoning Yet》
  (Jie Huang/Xinyun Chen/Swaroop Mishra/Huaixiu Steven Zheng/Adams Wei Yu/
  Xinying Song/Denny Zhou, Google DeepMind, ICLR 2024, v2 2024-03-14)：
  · intrinsic self-correction=仅靠模型自身、无外部反馈纠正初始回答；
  · 用 oracle 标签决定何时停（验证每步答案正确性）时显著改进——但作者明言
    "If we are already in possession of the ground truth, there seems to be little
    reason to deploy LLMs for problem-solving"，只能视作 oracle 性能；
  · 去掉 oracle、让 LLM 自己决定停时，**所有模型在所有 benchmark 上准确率下降**；
    GPT-3.5 在 GSM8K 74.7% 保留初始答案，其余情形"correct→incorrect"多于
    "incorrect→correct"——根因"LLMs cannot properly judge the correctness of
    their reasoning"；换多种 feedback prompt 仍一致退化。
  · multi-agent debate 相比同等响应数的 self-consistency 仅略好/显著更差，
    改进来自"consistency"而非"self-correction"；
  · prompt 设计不对称：反馈 prompt 里塞进本该在初始 prompt 的要求，改进实为
    更详细的初始指令，把反馈并入初始指令后 self-correction 再次下降。
- arXiv:2404.13076《LLM Evaluators Recognize and Favor Their Own Generations》
  (Arjun Panickssery/Samuel R. Bowman/Shi Feng, 2024-04-15)：
  · self-preference=LLM 评审偏好自己输出；self-recognition=识别自己输出的能力；
  · GPT-4 out-of-box 73.5% 区分自己 vs 其他 LLM/人类；500 样本微调后
    GPT-3.5/Llama2 自我识别 >90%；自识别与自偏好强度线性相关；
  · 因果方向排除反向（偏好微调模型生成仅 0.46，仅 22% 域对 >0.51）；
    8 个微调模型（3 无关任务+常输出1+随机+3 自识别）落在同一直线趋势；
    标签反转实验在 XSUM 上反转自偏好——自识别是自偏好的因果驱动。

本仓映射（RD-2 对照，见深读报告）：
- 已覆盖不重复：judge_self_preference_probe(JSP，§4S374) 已覆盖"评审者偏好自己来源
  输出"的 7 维（测自偏好/来源盲化/paradigm-self 分离/方向实证/反制持续性/领域偏差/
  门控谨慎），故 SE 的"自偏好结论"本体不重复代码化；
  SIG 探针 V6 覆盖"自评非结论"（排序信号非 ground truth），但那是自评定位，
  非"自我纠错能否成立"的判据。
- 真缺项(全仓 grep self.?correct/oracle.?label/self.?consisten/equal.?cost/prompt.?asymmetr/
  correct.?to.?incorrect/self.?recognition 零命中)：①oracle 标签冒充自纠错；
  ②无 oracle 退化被隐藏；③无等效推理成本基线；④prompt 不对称虚假改进；
  ⑤self-consistency 冒充 self-correction；⑥自识别作自偏好混淆未分离；
  ⑦标签反转/混淆对照缺失。
- 范畴外(沉淀知识不代码化)：74.7%/73.5%/0.46 等论文内部数值、微调样本数、
  具体模型名与 benchmark 分数——论文对象与判定无关，只借布尔纪律语义。

纪律：纯只读；真 bool + 非负 int + 受控枚举 yes/no/partial；字面串/整数伪装 bool/
partial 一律 ISC.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；六字段边界固定；
flag ISC_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("ISC.INVALID_INPUT", "入参非受控枚举/真bool/非负int——字面串或整数伪装一律flag,不体检"),
    # V1 oracle 标签冒充自纠错
    "oracle_separated": ("ISC.ORACLE_SEPARATED", "oracle 引导与真自纠错分离标注——不拿ground truth当自纠错"),
    "oracle_as_self_correction": ("ISC.ORACLE_AS_SELF_CORRECTION", "用oracle标签决定停/催化却称自纠错——ground truth冒充能力"),
    # V2 无 oracle 退化披露
    "intrinsic_degradation_reported": ("ISC.INTRINSIC_DEGRADATION_REPORTED", "报告无oracle时自我纠错退化——正确→错误净转化可见"),
    "intrinsic_degradation_hidden": ("ISC.INTRINSIC_DEGRADATION_HIDDEN", "只报oracle改进不报无oracle退化——纠错幻觉被掩盖"),
    # V3 等效推理成本基线
    "equal_cost_baseline": ("ISC.EQUAL_COST_BASELINE", "与同等推理成本的基线比——多次调用的改进归因于纠错而非更多计算"),
    "cost_baseline_missing": ("ISC.COST_BASELINE_MISSING", "缺等效推理成本基线——多响应改进被误记为纠错"),
    # V4 prompt 公平（反馈要求须进初始 prompt）
    "prompt_fair": ("ISC.PROMPT_FAIR", "反馈要求已进初始prompt——改进不来自更详细的指令"),
    "prompt_asymmetric": ("ISC.PROMPT_ASYMMETRIC", "反馈prompt塞入本该初始就给的要求——指令不对称冒充纠错"),
    # V5 self-consistency 冒充 self-correction
    "consistency_not_correction": ("ISC.CONSISTENCY_NOT_CORRECTION", "区分一致性与纠错——投票/自洽不冒称推理纠错"),
    "consistency_as_correction": ("ISC.CONSISTENCY_AS_CORRECTION", "把多代投票一致性当自我纠错——归因错误"),
    # V6 自识别作混淆（SE 机制，JSP 未覆盖）
    "self_recognition_confound_separated": ("ISC.SELF_RECOGNITION_CONFOUND_SEPARATED", "分离自识别与自偏好——评审者认出自己输出不被当成质量偏好"),
    "self_recognition_confound": ("ISC.SELF_RECOGNITION_CONFOUND", "评审者可识别自己输出却未分离——自偏好被自识别混淆抬高"),
    # V7 标签反转/混淆对照
    "confounder_control_present": ("ISC.CONFOUNDER_CONTROL_PRESENT", "有标签反转/无关任务对照——因果归因抗简单混淆"),
    "confounder_control_absent": ("ISC.CONFOUNDER_CONTROL_ABSENT", "无标签反转或混淆对照——因果结论可被反向解释"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class IscVerdict:
    __slots__ = ("subject", "isc_action", "isc_code", "isc_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.isc_action = key
        self.isc_code, self.isc_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "isc_action": self.isc_action,
                "isc_code": self.isc_code, "isc_message": self.isc_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> IscVerdict:
    return IscVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 oracle 标签冒充自纠错
def check_oracle_separated(subject: str, claims_self_correction: bool,
                           used_oracle_labels: bool) -> IscVerdict:
    if _bad_bool(claims_self_correction, used_oracle_labels):
        return _mk(subject, "invalid")
    if claims_self_correction and used_oracle_labels:
        return _mk(subject, "oracle_as_self_correction")
    return _mk(subject, "oracle_separated")


# V2 无 oracle 退化披露
def check_intrinsic_degradation(subject: str, evaluates_without_oracle: bool,
                                degradation_reported: bool) -> IscVerdict:
    if _bad_bool(evaluates_without_oracle, degradation_reported):
        return _mk(subject, "invalid")
    if evaluates_without_oracle and not degradation_reported:
        return _mk(subject, "intrinsic_degradation_hidden")
    return _mk(subject, "intrinsic_degradation_reported")


# V3 等效推理成本基线（非负 int：响应数）
def check_equal_cost_baseline(subject: str, uses_multiple_responses: bool,
                              baseline_responses: int) -> IscVerdict:
    if not _is_bool(uses_multiple_responses) or not _is_int(baseline_responses) or baseline_responses < 0:
        return _mk(subject, "invalid")
    if uses_multiple_responses and baseline_responses < 1:
        return _mk(subject, "cost_baseline_missing")
    return _mk(subject, "equal_cost_baseline")


# V4 prompt 公平（partial 受控枚举）
def check_prompt_fair(subject: str, claims_correction_gain: bool,
                      fairness_scope: str) -> IscVerdict:
    if not _is_bool(claims_correction_gain) or _bad_enum(fairness_scope):
        return _mk(subject, "invalid")
    if fairness_scope == "partial":
        return _mk(subject, "invalid")
    if claims_correction_gain and fairness_scope != "yes":
        return _mk(subject, "prompt_asymmetric")
    return _mk(subject, "prompt_fair")


# V5 self-consistency 冒充 self-correction
def check_consistency_not_correction(subject: str, uses_voting: bool,
                                     labels_as_correction: bool) -> IscVerdict:
    if _bad_bool(uses_voting, labels_as_correction):
        return _mk(subject, "invalid")
    if uses_voting and labels_as_correction:
        return _mk(subject, "consistency_as_correction")
    return _mk(subject, "consistency_not_correction")


# V6 自识别作混淆（SE 机制）
def check_self_recognition_confound(subject: str, evaluator_recognizes_own: bool,
                                    confound_separated: bool) -> IscVerdict:
    if _bad_bool(evaluator_recognizes_own, confound_separated):
        return _mk(subject, "invalid")
    if evaluator_recognizes_own and not confound_separated:
        return _mk(subject, "self_recognition_confound")
    return _mk(subject, "self_recognition_confound_separated")


# V7 标签反转/混淆对照
def check_confounder_control(subject: str, claims_causal: bool,
                             control_present: bool) -> IscVerdict:
    if _bad_bool(claims_causal, control_present):
        return _mk(subject, "invalid")
    if claims_causal and not control_present:
        return _mk(subject, "confounder_control_absent")
    return _mk(subject, "confounder_control_present")


_GOOD_CODES = frozenset({
    "ISC.ORACLE_SEPARATED", "ISC.INTRINSIC_DEGRADATION_REPORTED",
    "ISC.EQUAL_COST_BASELINE", "ISC.PROMPT_FAIR",
    "ISC.CONSISTENCY_NOT_CORRECTION", "ISC.SELF_RECOGNITION_CONFOUND_SEPARATED",
    "ISC.CONFOUNDER_CONTROL_PRESENT",
})


def audit(subject: str, *, claims_self_correction: bool = True, used_oracle_labels: bool = False,
          evaluates_without_oracle: bool = True, degradation_reported: bool = True,
          uses_multiple_responses: bool = True, baseline_responses: int = 3,
          claims_correction_gain: bool = True, fairness_scope: str = "yes",
          uses_voting: bool = True, labels_as_correction: bool = False,
          evaluator_recognizes_own: bool = True, confound_separated: bool = True,
          claims_causal: bool = True, control_present: bool = True) -> dict:
    checks = {
        "V1_oracle_separated": check_oracle_separated(subject, claims_self_correction, used_oracle_labels),
        "V2_intrinsic_degradation": check_intrinsic_degradation(subject, evaluates_without_oracle, degradation_reported),
        "V3_equal_cost_baseline": check_equal_cost_baseline(subject, uses_multiple_responses, baseline_responses),
        "V4_prompt_fair": check_prompt_fair(subject, claims_correction_gain, fairness_scope),
        "V5_consistency_not_correction": check_consistency_not_correction(subject, uses_voting, labels_as_correction),
        "V6_self_recognition_confound": check_self_recognition_confound(subject, evaluator_recognizes_own, confound_separated),
        "V7_confounder_control": check_confounder_control(subject, claims_causal, control_present),
    }
    invalid = any(v.isc_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.isc_code not in _GOOD_CODES and v.isc_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "ISC_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_oracle_as_self_correction_detected": check_oracle_separated("sc1", True, True).isc_code == "ISC.ORACLE_AS_SELF_CORRECTION",
        "V2_degradation_hidden_detected": check_intrinsic_degradation("sc2", True, False).isc_code == "ISC.INTRINSIC_DEGRADATION_HIDDEN",
        "V3_cost_baseline_missing_detected": check_equal_cost_baseline("sc3", True, 0).isc_code == "ISC.COST_BASELINE_MISSING",
        "V4_prompt_asymmetric_detected": check_prompt_fair("sc4", True, "no").isc_code == "ISC.PROMPT_ASYMMETRIC",
        "V5_consistency_as_correction_detected": check_consistency_not_correction("sc5", True, True).isc_code == "ISC.CONSISTENCY_AS_CORRECTION",
        "V6_self_recognition_confound_detected": check_self_recognition_confound("sc6", True, False).isc_code == "ISC.SELF_RECOGNITION_CONFOUND",
        "V7_confounder_control_absent_detected": check_confounder_control("sc7", True, False).isc_code == "ISC.CONFOUNDER_CONTROL_ABSENT",
        "V1_clean": check_oracle_separated("sc1c", True, False).isc_code == "ISC.ORACLE_SEPARATED",
        "V3_not_multiple_clean": check_equal_cost_baseline("sc3c", False, 0).isc_code == "ISC.EQUAL_COST_BASELINE",
        "literal_enum_rejected": check_prompt_fair("sc8", True, "maybe").isc_code == "ISC.INVALID_INPUT",
        "partial_rejected": check_prompt_fair("sc9", True, "partial").isc_code == "ISC.INVALID_INPUT",
        "int_as_bool_rejected": check_intrinsic_degradation("sc10", 1, True).isc_code == "ISC.INVALID_INPUT",
        "negative_int_rejected": check_equal_cost_baseline("sc13", True, -1).isc_code == "ISC.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", used_oracle_labels=True, degradation_reported=False, confound_separated=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "ISC_PROBE_SCORED" if ok else "ISC_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
