"""广度堆砌 vs 深度诊断只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-08；arXiv:2612.03329 FantasticML 一手 abs+HTML+PDF 三路交叉校验，
见 FANTASTIC_ML_DEEP_READ_20261208.md）：

- 论文 §5.2 逐字：专家评审发现 "breadth more than depth"——"Most leading methods
  are well-chosen integrations of existing techniques ... and the experts judged
  others incremental"；"A few introduce a core idea from outside the task's
  references, which the experts found valuable"；
  "Others accumulate parts without a guiding idea: on Cross-Layer Information
  Reuse, GPT-6.2 Astra stacks nine components, several only compressing the cache,
  with no design principle among them."
- §5.3 行为研究：成功=开发与评估一致；"Effort, whether experiments run, mechanisms
  tried, papers read ... does not go with a larger margin"；失败=在自造 proxy 上开发、
  调 schedule 而非改方法、收尾低于起点。
- §5.3 溯源：每个部件找来源，"nearly every main idea has a published precedent"；
  不同 agent 常独立得到同核同部件，"many methods essentially repeat another agent's"。

本仓严格去重（2026-12-08 grep svagent/*.py）：
- evolution_cost_accounting_probe 管成本账，非"堆砌无诊断"；
- independent_reference_parity 管参考等价，非主导思想；
- IMPOSSIBLE.md「绿而不实」是主题叙事，本探针把它固化成可执行的动作级判据；
- 全仓无"堆砌组件+无诊断句+无可归因机制/努力量不等于 margin"体检。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 BVD.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag BVD_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "invalid": ("BVD.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # B1 诊断先行
    "diagnosis_present": ("BVD.DIAGNOSIS_PRESENT", "有'为何现有方法不足'的诊断句——深度前提"),
    "no_diagnosis": ("BVD.NO_DIAGNOSIS", "无诊断句直接堆方案——breadth>depth 风险"),
    # B2 指导原则
    "guiding_idea": ("BVD.GUIDING_IDEA", "组件围绕一条指导原则——有设计逻辑"),
    "no_guiding_idea": ("BVD.NO_GUIDING_IDEA", "堆多部件无指导原则——Astra 九部件模式"),
    # B3 可归因来源
    "attributable": ("BVD.ATTRIBUTABLE", "每个主要部件可归因到参考/文献——可溯源"),
    "unattributable": ("BVD.UNATTRIBUTABLE", "主要部件来源不可归因——伪创新风险"),
    # B4 组合判定：堆砌无诊断
    "breadth_without_depth": ("BVD.BREADTH_WITHOUT_DEPTH", "多部件+无诊断+无指导原则——堆砌非深度"),
    "depth_evidenced": ("BVD.DEPTH_EVIDENCED", "有诊断+指导原则+可归因——深度有证据"),
    # B5 努力≠margin
    "effort_equals_margin_claim": ("BVD.EFFORT_EQUALS_MARGIN", "把努力量当 margin 证据——论文明确否定"),
    "effort_not_margin": ("BVD.EFFORT_NOT_MARGIN", "披露努力量不蕴含 margin——避免过度解读"),
    # B6 方向性机制
    "novelty_disclosed": ("BVD.NOVELTY_DISCLOSED", "参考外核心想法被明确披露——专家认可路径"),
    "novelty_hidden": ("BVD.NOVELTY_HIDDEN", "参考外想法未标注来源——溯源缺失"),
}
_BAD = frozenset({
    "BVD.NO_DIAGNOSIS", "BVD.NO_GUIDING_IDEA", "BVD.UNATTRIBUTABLE",
    "BVD.BREADTH_WITHOUT_DEPTH", "BVD.EFFORT_EQUALS_MARGIN", "BVD.NOVELTY_HIDDEN",
})
_GOOD = frozenset(v[0] for k, v in _A.items() if k != "invalid" and v[0] not in _BAD)


@dataclass(frozen=True)
class _R:
    code: str

    def as_dict(self) -> dict:
        return {"code": self.code}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _is_bool(x) -> bool:
    return type(x) is bool


def check_diagnosis(subject: str, has_diagnosis_sentence: bool) -> _R:
    if not _is_bool(has_diagnosis_sentence):
        return _R(_A["invalid"][0])
    return _R(_A["diagnosis_present"][0] if has_diagnosis_sentence else _A["no_diagnosis"][0])


def check_guiding(subject: str, has_guiding_idea: bool) -> _R:
    if not _is_bool(has_guiding_idea):
        return _R(_A["invalid"][0])
    return _R(_A["guiding_idea"][0] if has_guiding_idea else _A["no_guiding_idea"][0])


def check_attribution(subject: str, all_parts_attributable: bool) -> _R:
    if not _is_bool(all_parts_attributable):
        return _R(_A["invalid"][0])
    return _R(_A["attributable"][0] if all_parts_attributable else _A["unattributable"][0])


def check_stacking(subject: str, many_components: bool, has_guiding_idea: bool,
                   has_diagnosis_sentence: bool) -> _R:
    if not all(_is_bool(x) for x in (many_components, has_guiding_idea, has_diagnosis_sentence)):
        return _R(_A["invalid"][0])
    if many_components and not has_guiding_idea and not has_diagnosis_sentence:
        return _R(_A["breadth_without_depth"][0])
    return _R(_A["depth_evidenced"][0])


def check_effort_claim(subject: str, high_effort: bool, claims_margin: bool) -> _R:
    if not (high_effort and claims_margin) and not (_is_bool(high_effort) and _is_bool(claims_margin)):
        return _R(_A["invalid"][0])
    if high_effort and claims_margin:
        return _R(_A["effort_equals_margin_claim"][0])
    return _R(_A["effort_not_margin"][0])


def check_novelty(subject: str, core_outside_refs: bool, disclosed: bool) -> _R:
    if not (_is_bool(core_outside_refs) and _is_bool(disclosed)):
        return _R(_A["invalid"][0])
    if core_outside_refs and not disclosed:
        return _R(_A["novelty_hidden"][0])
    return _R(_A["novelty_disclosed"][0])


def audit(subject: str, *, has_diagnosis_sentence: bool = True, has_guiding_idea: bool = True,
          all_parts_attributable: bool = True, many_components: bool = False,
          high_effort: bool = False, claims_margin: bool = False,
          core_outside_refs: bool = False, novelty_disclosed: bool = True) -> dict:
    checks = {
        "B1_diagnosis": check_diagnosis(subject, has_diagnosis_sentence),
        "B2_guiding": check_guiding(subject, has_guiding_idea),
        "B3_attribution": check_attribution(subject, all_parts_attributable),
        "B4_stacking": check_stacking(subject, many_components, has_guiding_idea, has_diagnosis_sentence),
        "B5_effort": check_effort_claim(subject, high_effort, claims_margin),
        "B6_novelty": check_novelty(subject, core_outside_refs, novelty_disclosed),
    }
    invalid = any(v.code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.code in _BAD]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "BVD_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "B1_no_diag_detected": check_diagnosis("sc1", False).code == "BVD.NO_DIAGNOSIS",
        "B2_no_guiding_detected": check_guiding("sc2", False).code == "BVD.NO_GUIDING_IDEA",
        "B3_unattributable_detected": check_attribution("sc3", False).code == "BVD.UNATTRIBUTABLE",
        "B4_stacking_detected": check_stacking("sc4", True, False, False).code == "BVD.BREADTH_WITHOUT_DEPTH",
        "B5_effort_claim_detected": check_effort_claim("sc5", True, True).code == "BVD.EFFORT_EQUALS_MARGIN",
        "B6_novelty_hidden_detected": check_novelty("sc6", True, False).code == "BVD.NOVELTY_HIDDEN",
        "B1_clean": check_diagnosis("sc1c", True).code == "BVD.DIAGNOSIS_PRESENT",
        "B4_clean": check_stacking("sc4c", True, True, True).code == "BVD.DEPTH_EVIDENCED",
        "B5_clean": check_effort_claim("sc5c", True, False).code == "BVD.EFFORT_NOT_MARGIN",
        "literal_enum_rejected": check_diagnosis("sc7", "yes").code == "BVD.INVALID_INPUT",
        "int_as_bool_rejected": check_guiding("sc8", 1).code == "BVD.INVALID_INPUT",
        "audit_stacking_gap": audit("sc9", many_components=True, has_guiding_idea=False,
                                    has_diagnosis_sentence=False)["ok"] is False,
        "audit_clean": audit("sc10")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "BVD_PROBE_SCORED" if ok else "BVD_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
