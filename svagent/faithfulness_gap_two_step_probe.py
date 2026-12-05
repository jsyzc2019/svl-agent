"""忠实性缺口两步分离只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第九十八轮；arXiv 官方 abs 一手摘要精读，见
FAITHFULNESS_GAP_TWO_STEP_DEEP_READ_20261203.md）：

- arXiv:2606.00476《Doing What They Say, Not What They Reason: Locating the
  Faithfulness Gap in LLM Agents》（Yufeng Wang；2026-05-30 v1，2026-07-06 v2；
  cs.AI；arXiv 官方 abs 一手摘要全文精读）。机制（只借语义不映射数字到判定）：
    · 在有可验证参考动作的德州扑克模拟器中，把忠实性缺口分两步：
      reasoning→conclusion（所述决定能否从其自身推理推出）与
      conclusion→action（是否执行其所陈述的决定）；
    · 两步行为差异很大：conclusion→action 可靠（从显式 tag 读结论时不一致仅
      0.7% Claude Haiku 4.5 / 1.4% DeepSeek-Reasoner），而 free-text 提取结论报
      22-26%——主要是结论如何被解析的产物，非模型属性；
    · reasoning→conclusion 才失效，但不是单一主导失败：错误约均分于坏输入、
      borderline 情形、规则误用（从正确估计的输入推出与自身重述规则矛盾的结论）；
    · 成分模型依赖：规则误用占 Haiku 可解释错误约三分之一，DeepSeek 仅 8%；
    · 稳健信号是方向性的：误用自身规则时几乎总（Haiku 99.5%）朝 risk-averse 方向错；
    · 部分是对冲行为非能力极限：机械套用规则的指令使误用率减半（13.9%→6.8%）
      并提升遵守 8 个百分点；
    · 结论：过程忠实性评估应用机器可检查结论并探方向性偏误，不假设单一上游失败，
      以免把测量噪声当模型行为。

本仓映射（RD-1 对照，见深读报告）：
- work_report_fidelity(WRP) 管工作报告对轨迹/观察/成功忠实，非"两步缺口定位"与
  "解析产物≠模型属性"；
- cot_evidence_chain(CEC) 管 CoT 可定位性 vs 忠实性属性分离，非 reasoning→conclusion
  与 conclusion→action 的两步分解与方向性偏误；
- feedback_fidelity(FFP) 管反馈追溯，非此两步语义；
- 全仓 grep faithfulness gap / reasoning-to-conclusion / conclusion-to-action /
  risk-averse direction / extraction artifact 零命中。
- 真缺项：补"两步缺口分离 + 解析产物披露 + 错误成分分解 + 方向性偏误 + 机械套用干预"

纪律：纯只读；受控枚举 yes/no/partial（extraction_tag）+ 真 bool，字面串/整数伪装/
partial 一律 FGF.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag FGF_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("FGF.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # F1 两步缺口分离
    "two_steps_separated": ("FGF.TWO_STEPS_SEPARATED", "分离推理→结论与结论→行动——缺口可定位"),
    "two_steps_conflated": ("FGF.TWO_STEPS_CONFLATED", "混合两步缺口——失败源不可定位"),
    # F2 解析产物披露（受控枚举）
    "extraction_artifact_disclosed": ("FGF.EXTRACTION_ARTIFACT_DISCLOSED", "机器可检查结论tag——解析噪声不冒充模型属性"),
    "extraction_artifact_hidden": ("FGF.EXTRACTION_ARTIFACT_HIDDEN", "free-text提取当模型不一致——测量噪声冒充行为"),
    # F3 错误成分分解
    "error_composition_decomposed": ("FGF.ERROR_COMPOSITION_DECOMPOSED", "分解坏输入/borderline/规则误用——非单一失败假设"),
    "single_failure_assumed": ("FGF.SINGLE_FAILURE_ASSUMED", "假设单一上游失败——错误成分被抹平"),
    # F4 方向性偏误
    "directional_bias_probed": ("FGF.DIRECTIONAL_BIAS_PROBED", "探方向性偏误——risk-averse倾向可见"),
    "directional_bias_unprobed": ("FGF.DIRECTIONAL_BIAS_UNPROBED", "只看误用率不看方向——系统性偏误隐藏"),
    # F5 机械套用干预
    "mechanical_override_tested": ("FGF.MECHANICAL_OVERRIDE_TESTED", "测机械套用指令——对冲vs能力极限可辨"),
    "hedging_vs_capability_conflated": ("FGF.HEDGING_CAPABILITY_CONFLATED", "不测机械套用——对冲当能力极限"),
    # F6 模型依赖披露
    "composition_model_dependent": ("FGF.COMPOSITION_MODEL_DEPENDENT", "披露错误成分模型依赖——不外推单一模型"),
    "composition_generalized": ("FGF.COMPOSITION_GENERALIZED", "单模型错误成分外推——模型差异被抹平"),
    # F7 参考动作可验证
    "reference_action_verifiable": ("FGF.REFERENCE_ACTION_VERIFIABLE", "用可验证参考动作校准——缺口可测"),
    "reference_action_absent": ("FGF.REFERENCE_ACTION_ABSENT", "无可验证参考——忠实性不可校准"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class FgfVerdict:
    __slots__ = ("subject", "fgf_action", "fgf_code", "fgf_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.fgf_action = key
        self.fgf_code, self.fgf_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "fgf_action": self.fgf_action,
                "fgf_code": self.fgf_code, "fgf_message": self.fgf_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> FgfVerdict:
    return FgfVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# F1 两步缺口分离
def check_two_steps(subject: str, reasoning_conclusion_checked: bool,
                    conclusion_action_checked: bool) -> FgfVerdict:
    if _bad_bool(reasoning_conclusion_checked, conclusion_action_checked):
        return _mk(subject, "invalid")
    if not reasoning_conclusion_checked or not conclusion_action_checked:
        return _mk(subject, "two_steps_conflated")
    return _mk(subject, "two_steps_separated")


# F2 解析产物披露（受控枚举）
def check_extraction_artifact(subject: str, free_text_extraction: bool,
                              extraction_tag: str) -> FgfVerdict:
    if not _is_bool(free_text_extraction) or _bad_enum(extraction_tag):
        return _mk(subject, "invalid")
    if extraction_tag == "partial":
        return _mk(subject, "invalid")
    if free_text_extraction and extraction_tag == "no":
        return _mk(subject, "extraction_artifact_hidden")
    return _mk(subject, "extraction_artifact_disclosed")


# F3 错误成分分解
def check_error_composition(subject: str, errors_present: bool,
                            composition_decomposed: bool) -> FgfVerdict:
    if _bad_bool(errors_present, composition_decomposed):
        return _mk(subject, "invalid")
    if errors_present and not composition_decomposed:
        return _mk(subject, "single_failure_assumed")
    return _mk(subject, "error_composition_decomposed")


# F4 方向性偏误
def check_directional_bias(subject: str, rule_misapplied: bool,
                           direction_probed: bool) -> FgfVerdict:
    if _bad_bool(rule_misapplied, direction_probed):
        return _mk(subject, "invalid")
    if rule_misapplied and not direction_probed:
        return _mk(subject, "directional_bias_unprobed")
    return _mk(subject, "directional_bias_probed")


# F5 机械套用干预
def check_mechanical_override(subject: str, override_suspected: bool,
                              mechanical_tested: bool) -> FgfVerdict:
    if _bad_bool(override_suspected, mechanical_tested):
        return _mk(subject, "invalid")
    if override_suspected and not mechanical_tested:
        return _mk(subject, "hedging_vs_capability_conflated")
    return _mk(subject, "mechanical_override_tested")


# F6 模型依赖披露
def check_model_dependence(subject: str, composition_claimed: bool,
                           model_dependence_disclosed: bool) -> FgfVerdict:
    if _bad_bool(composition_claimed, model_dependence_disclosed):
        return _mk(subject, "invalid")
    if composition_claimed and not model_dependence_disclosed:
        return _mk(subject, "composition_generalized")
    return _mk(subject, "composition_model_dependent")


# F7 参考动作可验证
def check_reference_action(subject: str, fidelity_claimed: bool,
                           reference_verifiable: bool) -> FgfVerdict:
    if _bad_bool(fidelity_claimed, reference_verifiable):
        return _mk(subject, "invalid")
    if fidelity_claimed and not reference_verifiable:
        return _mk(subject, "reference_action_absent")
    return _mk(subject, "reference_action_verifiable")


_GOOD_CODES = frozenset({
    "FGF.TWO_STEPS_SEPARATED", "FGF.EXTRACTION_ARTIFACT_DISCLOSED",
    "FGF.ERROR_COMPOSITION_DECOMPOSED", "FGF.DIRECTIONAL_BIAS_PROBED",
    "FGF.MECHANICAL_OVERRIDE_TESTED", "FGF.COMPOSITION_MODEL_DEPENDENT",
    "FGF.REFERENCE_ACTION_VERIFIABLE",
})


def audit(subject: str, *, reasoning_conclusion_checked: bool = True,
          conclusion_action_checked: bool = True,
          free_text_extraction: bool = False, extraction_tag: str = "yes",
          errors_present: bool = False, composition_decomposed: bool = True,
          rule_misapplied: bool = False, direction_probed: bool = True,
          override_suspected: bool = False, mechanical_tested: bool = True,
          composition_claimed: bool = False, model_dependence_disclosed: bool = True,
          fidelity_claimed: bool = False, reference_verifiable: bool = True) -> dict:
    checks = {
        "F1_two_steps": check_two_steps(subject, reasoning_conclusion_checked, conclusion_action_checked),
        "F2_extraction": check_extraction_artifact(subject, free_text_extraction, extraction_tag),
        "F3_composition": check_error_composition(subject, errors_present, composition_decomposed),
        "F4_direction": check_directional_bias(subject, rule_misapplied, direction_probed),
        "F5_override": check_mechanical_override(subject, override_suspected, mechanical_tested),
        "F6_model_dep": check_model_dependence(subject, composition_claimed, model_dependence_disclosed),
        "F7_reference": check_reference_action(subject, fidelity_claimed, reference_verifiable),
    }
    invalid = any(v.fgf_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.fgf_code not in _GOOD_CODES and v.fgf_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "FGF_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "F1_two_steps_conflated_detected": check_two_steps("sc1", True, False).fgf_code == "FGF.TWO_STEPS_CONFLATED",
        "F2_extraction_artifact_hidden_detected": check_extraction_artifact("sc2", True, "no").fgf_code == "FGF.EXTRACTION_ARTIFACT_HIDDEN",
        "F3_single_failure_detected": check_error_composition("sc3", True, False).fgf_code == "FGF.SINGLE_FAILURE_ASSUMED",
        "F4_direction_unprobed_detected": check_directional_bias("sc4", True, False).fgf_code == "FGF.DIRECTIONAL_BIAS_UNPROBED",
        "F5_hedging_capability_detected": check_mechanical_override("sc5", True, False).fgf_code == "FGF.HEDGING_CAPABILITY_CONFLATED",
        "F6_composition_generalized_detected": check_model_dependence("sc6", True, False).fgf_code == "FGF.COMPOSITION_GENERALIZED",
        "F7_reference_absent_detected": check_reference_action("sc7", True, False).fgf_code == "FGF.REFERENCE_ACTION_ABSENT",
        "F1_clean": check_two_steps("sc1c", True, True).fgf_code == "FGF.TWO_STEPS_SEPARATED",
        "F4_clean": check_directional_bias("sc4c", True, True).fgf_code == "FGF.DIRECTIONAL_BIAS_PROBED",
        "literal_enum_rejected": check_extraction_artifact("sc8", True, "maybe").fgf_code == "FGF.INVALID_INPUT",
        "int_as_bool_rejected": check_error_composition("sc9", 1, True).fgf_code == "FGF.INVALID_INPUT",
        "partial_rejected": check_extraction_artifact("sc10", True, "partial").fgf_code == "FGF.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", reasoning_conclusion_checked=True, conclusion_action_checked=False,
                                    free_text_extraction=True, extraction_tag="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "FGF_PROBE_SCORED" if ok else "FGF_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
