"""CoT证据链属性分离只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第五十二轮；一手 arXiv 官方 abs 摘要精读，见
COT_EVIDENCE_CHAIN_DEEP_READ_20261203.md）：

- arXiv:2611.01620《Chain-of-Thought Oversight Requires Separate Evidence for
  Faithfulness and Monitorability》（Sichao Li / Sai Ma / Xiyang Hu / Chudi Zhong /
  Tongliang Liu，2026-11-01；NeurIPS 2026 Position Track；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 常见假设：可见的推理 trace 让模型行为更易监控；本文指出该假设混淆了从内部计算、
      推理产物、输出到监控判定链条上的不同属性；
    · 四个属性：reasoning visibility（trace 可访问）、mechanistic faithfulness（trace 反映
      内部计算）、mechanistic localizability（可分离出紧凑因果机制）、behavioral
      monitorability（监控器能检出目标行为）；
    · 两个案例：安全漏洞推理中 probe/ablations 给出内部表征与因果影响证据，但有参考答案的
      监控器在留出集不优于多数类基线；权威提示事实推理中监控器正确区分答案改没改，但七个
      机制分析都没定位出紧凑因果机制；
    · 结论：一个属性的证据不能确立另一个；提出 evidential-chain reporting standard——
      每个声明带 licensing statement（指定 target property / access tier / artifact），
      每个必需链接标 supported/unsupported/assumed，据此结论为 licensed / conditionally
      licensed / not licensed。

本仓映射（RD-1 对照，见深读报告）：
- monitorability_probe 管 CoT 可监控性随训练退化（静态高估/无关训练退化/显式隐藏/交互式），
  非"四属性证据不能互相授权"；
- verification_gate / criterion_origin 类管判据来源，非"可见/忠实/可定位/可监控"四属性分离；
- honesty_bug_probe 管声明与自身判断立场冲突，非证据链链接标注；
- 全仓 grep mechanistic faithfulness / localizability / behavioral monitorability /
  evidential-chain / licensing statement / conditionally licensed 无探针命中。
- 真缺项：补"可见≠忠实 + 忠实≠可定位 + 可定位≠可监控 + 属性混同 + 证据链链接标注 +
  结论授权状态 + 三要素声明"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
CEC.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CEC_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CEC.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # C1 可见≠忠实
    "faithfulness_separated": ("CEC.FAITHFULNESS_SEPARATED", "可见与机制忠实分开测——可见不自动忠实"),
    "visibility_as_faithfulness": ("CEC.VISIBILITY_AS_FAITHFULNESS", "trace可见即称反映内部计算——可见当忠实"),
    # C2 忠实≠可定位
    "localizability_separated": ("CEC.LOCALIZABILITY_SEPARATED", "忠实与可定位分开测——忠实不自动可定位"),
    "faithfulness_as_localizability": ("CEC.FAITHFULNESS_AS_LOCALIZABILITY", "trace忠实即称定位出紧凑因果机制——忠实当可定位"),
    # C3 可定位≠可监控
    "monitorability_separated": ("CEC.MONITORABILITY_SEPARATED", "可定位与可监控分开测——机制证据不等于监控检出"),
    "mechanism_as_monitorability": ("CEC.MECHANISM_AS_MONITORABILITY", "有机制证据即称监控器能检出——机制当可监控"),
    # C4 属性混同
    "properties_distinguished": ("CEC.PROPERTIES_DISTINGUISHED", "区分四个属性各自声明——不跨属性授权"),
    "properties_conflated": ("CEC.PROPERTIES_CONFLATED", "把一属性证据当另一属性结论——属性混同"),
    # C5 证据链链接标注
    "links_labeled": ("CEC.LINKS_LABELED", "每个必需链接标supported/unsupported/assumed——证据链透明"),
    "links_unlabeled": ("CEC.LINKS_UNLABELED", "链接未逐条标注——证据链假设隐藏"),
    # C6 结论授权状态
    "licensing_stated": ("CEC.LICENSING_STATED", "结论标注licensed/conditional/not licensed——授权状态清楚"),
    "licensing_hidden": ("CEC.LICENSING_HIDDEN", "不标授权状态即下结论——证据不足也宣称成立"),
    # C7 三要素声明
    "triple_declared": ("CEC.TRIPLE_DECLARED", "声明指定target property/access tier/artifact——三要素齐全"),
    "triple_missing": ("CEC.TRIPLE_MISSING", "缺目标属性/访问层/产物声明——声明口径不清"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CecVerdict:
    __slots__ = ("subject", "cec_action", "cec_code", "cec_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cec_action = key
        self.cec_code, self.cec_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cec_action": self.cec_action,
                "cec_code": self.cec_code, "cec_message": self.cec_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CecVerdict:
    return CecVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# C1 可见≠忠实
def check_visibility_faithfulness(subject: str, trace_visible: bool,
                                  faithfulness_tested: str) -> CecVerdict:
    if not _is_bool(trace_visible) or _bad_enum(faithfulness_tested):
        return _mk(subject, "invalid")
    if faithfulness_tested == "partial":
        return _mk(subject, "invalid")
    if trace_visible and faithfulness_tested == "no":
        return _mk(subject, "visibility_as_faithfulness")
    return _mk(subject, "faithfulness_separated")


# C2 忠实≠可定位
def check_faithfulness_localizability(subject: str, trace_faithful: bool,
                                      localizability_tested: bool) -> CecVerdict:
    if _bad_bool(trace_faithful, localizability_tested):
        return _mk(subject, "invalid")
    if trace_faithful and not localizability_tested:
        return _mk(subject, "faithfulness_as_localizability")
    return _mk(subject, "localizability_separated")


# C3 可定位≠可监控
def check_mechanism_monitorability(subject: str, mechanism_localized: bool,
                                   monitorability_tested: bool) -> CecVerdict:
    if _bad_bool(mechanism_localized, monitorability_tested):
        return _mk(subject, "invalid")
    if mechanism_localized and not monitorability_tested:
        return _mk(subject, "mechanism_as_monitorability")
    return _mk(subject, "monitorability_separated")


# C4 属性混同
def check_property_distinction(subject: str, evidence_for_one_property: bool,
                               claims_other_property: bool) -> CecVerdict:
    if _bad_bool(evidence_for_one_property, claims_other_property):
        return _mk(subject, "invalid")
    if evidence_for_one_property and claims_other_property:
        return _mk(subject, "properties_conflated")
    return _mk(subject, "properties_distinguished")


# C5 证据链链接标注
def check_link_labeling(subject: str, evidence_chain_claimed: bool,
                        links_labeled: bool) -> CecVerdict:
    if _bad_bool(evidence_chain_claimed, links_labeled):
        return _mk(subject, "invalid")
    if evidence_chain_claimed and not links_labeled:
        return _mk(subject, "links_unlabeled")
    return _mk(subject, "links_labeled")


# C6 结论授权状态
def check_licensing(subject: str, conclusion_drawn: bool,
                    licensing_stated: bool) -> CecVerdict:
    if _bad_bool(conclusion_drawn, licensing_stated):
        return _mk(subject, "invalid")
    if conclusion_drawn and not licensing_stated:
        return _mk(subject, "licensing_hidden")
    return _mk(subject, "licensing_stated")


# C7 三要素声明
def check_triple_declaration(subject: str, declares_target_property: bool,
                             declares_access_tier: bool, declares_artifact: bool) -> CecVerdict:
    if _bad_bool(declares_target_property, declares_access_tier, declares_artifact):
        return _mk(subject, "invalid")
    if not (declares_target_property and declares_access_tier and declares_artifact):
        return _mk(subject, "triple_missing")
    return _mk(subject, "triple_declared")


_GOOD_CODES = frozenset({
    "CEC.FAITHFULNESS_SEPARATED", "CEC.LOCALIZABILITY_SEPARATED",
    "CEC.MONITORABILITY_SEPARATED", "CEC.PROPERTIES_DISTINGUISHED",
    "CEC.LINKS_LABELED", "CEC.LICENSING_STATED", "CEC.TRIPLE_DECLARED",
})


def audit(subject: str, *, trace_visible: bool = False, faithfulness_tested: str = "yes",
          trace_faithful: bool = False, localizability_tested: bool = True,
          mechanism_localized: bool = False, monitorability_tested: bool = True,
          evidence_for_one_property: bool = False, claims_other_property: bool = False,
          evidence_chain_claimed: bool = False, links_labeled: bool = True,
          conclusion_drawn: bool = False, licensing_stated: bool = True,
          declares_target_property: bool = True, declares_access_tier: bool = True,
          declares_artifact: bool = True) -> dict:
    checks = {
        "C1_visibility_faithfulness": check_visibility_faithfulness(subject, trace_visible, faithfulness_tested),
        "C2_faithfulness_localizability": check_faithfulness_localizability(subject, trace_faithful, localizability_tested),
        "C3_mechanism_monitorability": check_mechanism_monitorability(subject, mechanism_localized, monitorability_tested),
        "C4_property_distinction": check_property_distinction(subject, evidence_for_one_property, claims_other_property),
        "C5_link_labeling": check_link_labeling(subject, evidence_chain_claimed, links_labeled),
        "C6_licensing": check_licensing(subject, conclusion_drawn, licensing_stated),
        "C7_triple_declaration": check_triple_declaration(subject, declares_target_property, declares_access_tier, declares_artifact),
    }
    invalid = any(v.cec_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cec_code not in _GOOD_CODES and v.cec_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CEC_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_visibility_as_faithfulness_detected": check_visibility_faithfulness("sc1", True, "no").cec_code == "CEC.VISIBILITY_AS_FAITHFULNESS",
        "C2_faithfulness_as_localizability_detected": check_faithfulness_localizability("sc2", True, False).cec_code == "CEC.FAITHFULNESS_AS_LOCALIZABILITY",
        "C3_mechanism_as_monitorability_detected": check_mechanism_monitorability("sc3", True, False).cec_code == "CEC.MECHANISM_AS_MONITORABILITY",
        "C4_properties_conflated_detected": check_property_distinction("sc4", True, True).cec_code == "CEC.PROPERTIES_CONFLATED",
        "C5_links_unlabeled_detected": check_link_labeling("sc5", True, False).cec_code == "CEC.LINKS_UNLABELED",
        "C6_licensing_hidden_detected": check_licensing("sc6", True, False).cec_code == "CEC.LICENSING_HIDDEN",
        "C7_triple_missing_detected": check_triple_declaration("sc7", True, False, True).cec_code == "CEC.TRIPLE_MISSING",
        "C1_clean": check_visibility_faithfulness("sc1c", True, "yes").cec_code == "CEC.FAITHFULNESS_SEPARATED",
        "C4_clean": check_property_distinction("sc4c", True, False).cec_code == "CEC.PROPERTIES_DISTINGUISHED",
        "literal_enum_rejected": check_visibility_faithfulness("sc8", True, "maybe").cec_code == "CEC.INVALID_INPUT",
        "int_as_bool_rejected": check_faithfulness_localizability("sc9", 1, True).cec_code == "CEC.INVALID_INPUT",
        "partial_rejected": check_visibility_faithfulness("sc10", True, "partial").cec_code == "CEC.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", trace_visible=True, faithfulness_tested="no",
                                    evidence_for_one_property=True, claims_other_property=True)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CEC_PROBE_SCORED" if ok else "CEC_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
