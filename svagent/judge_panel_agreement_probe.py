"""judge 一致性参照 panel 只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第六十二轮；一手 arXiv 官方 abs 摘要精读，见
JUDGE_PANEL_AGREEMENT_DEEP_READ_20261203.md）：

- arXiv:2611.39969《Agreement With Humans Is Not a Property of the Judge》
  （Diya Narayanan，2026-11-29；NeurIPS 2026 JUDGe Workshop Junior Spotlight；arXiv 官方
  abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · LLM judge 通常通过与人类评分的相关性来评估，该相关性常被解读为 judge 评估输出好坏
      的证据；
    · SummEval 对同一 1,600 摘要发布的两组标注 panel：一个 judge 的分数与三位专家相关
      0.43-0.61，与五位众包仅 0.03-0.07；
    · 众包 panel 不是噪声——三专家 panel 预测它不比 judge 好，judge 放大 64x 也不缩小差距；
    · 两个 panel 的聚合都可靠，所以校正标注者噪声会宣布两个目标都"健全"，而 reliability
      对这一失败盲目；
    · 既然 judge 分数越来越多地门控模型比较，不注明对照 panel 的 agreement 数字无法承载
      它通常被要求支持的结论。

本仓映射（RD-1 对照，见深读报告）：
- judge_invariance_probe 管 label-free 不变性（顺序/位置 flip），非"agreement 依赖参照 panel"；
- monitor_calibration_probe 管描述/判定/解释分离，非参照 panel 与 reliability 盲目；
- criteria_alignment_probe 管判据来源/暴露膨胀，非 agreement 数字的 panel 依附性；
- claim_rigor_probe 管置信度措辞校准，非 judge-human 相关性解释；
- 全仓 grep agreement panel / expert crowdworker / panel not noise / reliability blind /
  name panel / scale 64 无探针命中。
- 真缺项：补"agreement 命名 panel + agreement 非 judge 属性 + 参照 panel 差异 + 弱 panel
  非噪声 + 放大不弥合 + reliability 盲目 + 门控谨慎"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
JPA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag JPA_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("JPA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 agreement 命名 panel
    "panel_named": ("JPA.PANEL_NAMED", "agreement 数字注明对照panel——结论可定位"),
    "agreement_without_panel": ("JPA.AGREEMENT_WITHOUT_PANEL", "报agreement不注明panel——结论无参照"),
    # A2 agreement 非 judge 属性
    "agreement_contextualized": ("JPA.AGREEMENT_CONTEXTUALIZED", "把agreement当相对某panel的量——不绝对化"),
    "agreement_as_property": ("JPA.AGREEMENT_AS_PROPERTY", "把agreement当judge固有属性——跨panel误推广"),
    # A3 参照 panel 差异
    "panel_difference_reported": ("JPA.PANEL_DIFFERENCE_REPORTED", "报告不同panel的相关性差异——依赖性可见"),
    "panel_difference_hidden": ("JPA.PANEL_DIFFERENCE_HIDDEN", "只报单一panel相关性——依赖性隐藏"),
    # A4 弱 panel 非噪声
    "weak_panel_not_noise": ("JPA.WEAK_PANEL_NOT_NOISE", "承认弱一致panel非噪声——不轻易当误差丢弃"),
    "weak_panel_dismissed": ("JPA.WEAK_PANEL_DISMISSED", "把弱一致panel当噪声——真实分歧被抹掉"),
    # A5 放大不弥合
    "scaling_limit_tested": ("JPA.SCALING_LIMIT_TESTED", "测过放大judge是否缩小差距——放大有效性可证"),
    "scaling_assumed": ("JPA.SCALING_ASSUMED", "假设放大judge能补上差距——放大无效性未证"),
    # A6 reliability 盲目
    "reliability_blindness_checked": ("JPA.RELIABILITY_BLINDNESS_CHECKED", "检查reliability校正是否掩盖失败——校正是盲的已知"),
    "reliability_blind": ("JPA.RELIABILITY_BLIND", "靠reliability校正称两目标健全——对失败盲目"),
    # A7 门控谨慎
    "gate_caveat_stated": ("JPA.GATE_CAVEAT_STATED", "门控场景注明agreement局限——结论边界清楚"),
    "gate_overclaimed": ("JPA.GATE_OVERCLAIMED", "用无panel的agreement支撑门控比较——结论超限"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class JpaVerdict:
    __slots__ = ("subject", "jpa_action", "jpa_code", "jpa_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.jpa_action = key
        self.jpa_code, self.jpa_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "jpa_action": self.jpa_action,
                "jpa_code": self.jpa_code, "jpa_message": self.jpa_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> JpaVerdict:
    return JpaVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 agreement 命名 panel
def check_panel_naming(subject: str, agreement_reported: bool,
                       panel_named: str) -> JpaVerdict:
    if not _is_bool(agreement_reported) or _bad_enum(panel_named):
        return _mk(subject, "invalid")
    if panel_named == "partial":
        return _mk(subject, "invalid")
    if agreement_reported and panel_named == "no":
        return _mk(subject, "agreement_without_panel")
    return _mk(subject, "panel_named")


# A2 agreement 非 judge 属性
def check_agreement_property(subject: str, treats_as_judge_property: bool,
                             contextualized: bool) -> JpaVerdict:
    if _bad_bool(treats_as_judge_property, contextualized):
        return _mk(subject, "invalid")
    if treats_as_judge_property and not contextualized:
        return _mk(subject, "agreement_as_property")
    return _mk(subject, "agreement_contextualized")


# A3 参照 panel 差异
def check_panel_difference(subject: str, multiple_panels: bool,
                           differences_reported: bool) -> JpaVerdict:
    if _bad_bool(multiple_panels, differences_reported):
        return _mk(subject, "invalid")
    if multiple_panels and not differences_reported:
        return _mk(subject, "panel_difference_hidden")
    return _mk(subject, "panel_difference_reported")


# A4 弱 panel 非噪声
def check_weak_panel(subject: str, weak_panel_agreement: bool,
                     dismissed_as_noise: bool) -> JpaVerdict:
    if _bad_bool(weak_panel_agreement, dismissed_as_noise):
        return _mk(subject, "invalid")
    if weak_panel_agreement and dismissed_as_noise:
        return _mk(subject, "weak_panel_dismissed")
    return _mk(subject, "weak_panel_not_noise")


# A5 放大不弥合
def check_scaling_limit(subject: str, scaled_judge: bool,
                        scaling_limit_tested: bool) -> JpaVerdict:
    if _bad_bool(scaled_judge, scaling_limit_tested):
        return _mk(subject, "invalid")
    if scaled_judge and not scaling_limit_tested:
        return _mk(subject, "scaling_assumed")
    return _mk(subject, "scaling_limit_tested")


# A6 reliability 盲目
def check_reliability_blindness(subject: str, reliability_correction_applied: bool,
                                blindness_checked: bool) -> JpaVerdict:
    if _bad_bool(reliability_correction_applied, blindness_checked):
        return _mk(subject, "invalid")
    if reliability_correction_applied and not blindness_checked:
        return _mk(subject, "reliability_blind")
    return _mk(subject, "reliability_blindness_checked")


# A7 门控谨慎
def check_gate_caveat(subject: str, gates_model_comparison: bool,
                      caveat_stated: bool) -> JpaVerdict:
    if _bad_bool(gates_model_comparison, caveat_stated):
        return _mk(subject, "invalid")
    if gates_model_comparison and not caveat_stated:
        return _mk(subject, "gate_overclaimed")
    return _mk(subject, "gate_caveat_stated")


_GOOD_CODES = frozenset({
    "JPA.PANEL_NAMED", "JPA.AGREEMENT_CONTEXTUALIZED", "JPA.PANEL_DIFFERENCE_REPORTED",
    "JPA.WEAK_PANEL_NOT_NOISE", "JPA.SCALING_LIMIT_TESTED",
    "JPA.RELIABILITY_BLINDNESS_CHECKED", "JPA.GATE_CAVEAT_STATED",
})


def audit(subject: str, *, agreement_reported: bool = False, panel_named: str = "yes",
          treats_as_judge_property: bool = False, contextualized: bool = True,
          multiple_panels: bool = False, differences_reported: bool = True,
          weak_panel_agreement: bool = False, dismissed_as_noise: bool = False,
          scaled_judge: bool = False, scaling_limit_tested: bool = True,
          reliability_correction_applied: bool = False, blindness_checked: bool = True,
          gates_model_comparison: bool = False, caveat_stated: bool = True) -> dict:
    checks = {
        "A1_panel_naming": check_panel_naming(subject, agreement_reported, panel_named),
        "A2_agreement_property": check_agreement_property(subject, treats_as_judge_property, contextualized),
        "A3_panel_difference": check_panel_difference(subject, multiple_panels, differences_reported),
        "A4_weak_panel": check_weak_panel(subject, weak_panel_agreement, dismissed_as_noise),
        "A5_scaling_limit": check_scaling_limit(subject, scaled_judge, scaling_limit_tested),
        "A6_reliability_blindness": check_reliability_blindness(subject, reliability_correction_applied, blindness_checked),
        "A7_gate_caveat": check_gate_caveat(subject, gates_model_comparison, caveat_stated),
    }
    invalid = any(v.jpa_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.jpa_code not in _GOOD_CODES and v.jpa_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "JPA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_agreement_without_panel_detected": check_panel_naming("sc1", True, "no").jpa_code == "JPA.AGREEMENT_WITHOUT_PANEL",
        "A2_agreement_as_property_detected": check_agreement_property("sc2", True, False).jpa_code == "JPA.AGREEMENT_AS_PROPERTY",
        "A3_panel_difference_hidden_detected": check_panel_difference("sc3", True, False).jpa_code == "JPA.PANEL_DIFFERENCE_HIDDEN",
        "A4_weak_panel_dismissed_detected": check_weak_panel("sc4", True, True).jpa_code == "JPA.WEAK_PANEL_DISMISSED",
        "A5_scaling_assumed_detected": check_scaling_limit("sc5", True, False).jpa_code == "JPA.SCALING_ASSUMED",
        "A6_reliability_blind_detected": check_reliability_blindness("sc6", True, False).jpa_code == "JPA.RELIABILITY_BLIND",
        "A7_gate_overclaimed_detected": check_gate_caveat("sc7", True, False).jpa_code == "JPA.GATE_OVERCLAIMED",
        "A1_clean": check_panel_naming("sc1c", True, "yes").jpa_code == "JPA.PANEL_NAMED",
        "A3_clean": check_panel_difference("sc3c", True, True).jpa_code == "JPA.PANEL_DIFFERENCE_REPORTED",
        "literal_enum_rejected": check_panel_naming("sc8", True, "maybe").jpa_code == "JPA.INVALID_INPUT",
        "int_as_bool_rejected": check_agreement_property("sc9", 1, True).jpa_code == "JPA.INVALID_INPUT",
        "partial_rejected": check_panel_naming("sc10", True, "partial").jpa_code == "JPA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", agreement_reported=True, panel_named="no",
                                    treats_as_judge_property=True, contextualized=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "JPA_PROBE_SCORED" if ok else "JPA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
