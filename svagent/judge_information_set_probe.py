"""judge信息集构念污染体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百零五轮；arXiv 官方 abs 一手摘要精读，见
JUDGE_INFORMATION_SET_DEEP_READ_20261203.md）：

- arXiv:2612.04322《What the Judge Sees Decides What It Measures: Checking Training
  Labels with LLM Judges on Verifiable Financial QA》
  （Jekaterina Novikova/Lovedeep Gondara/Sagarika Suresh/Jack Ji/Jithin Pradeep；
  2026-12-02；cs.CL/cs.AI；arXiv 官方 abs 一手摘要全文精读）。机制（只借语义不映射数字）：
    · LLM judge 与模型一致性被当答案键的廉价替代，但这些信号实际测什么常不清楚；
    · 19,269 金融 QA 项，参考答案可经执行计算验证，配构造错误答案；五 judge 评
      answer support 与 question determinacy；
    · judge 看到什么会改变它测的构念：当所述答案可见，本意测"上下文是否决定唯一答案"
      的问题也开始区分对错；对较大 judge，其错答区分度达 support 问题的 94-99%；
    · 改写指令几乎不减此效应，隐藏答案则按构造消除成对区分度，同时保留 determinacy
      分数的实质变化；
    · 一致性检查按定义无法区分的"一致模型-参考答案分歧"：四 judge（含生成模型自评）
      在评已验证参考答案时比评模型答案更能分对错（AUROC 0.64-0.75 vs 0.49-0.62，
      配对差 0.13-0.17），且 judge 在大致相同项目上站模型一边反参考；
    · 结论：可重复性本身不确立测量效度，judge 信息集应被当作测量协议的一部分。

本仓映射（RD-1 对照，见深读报告）：
- criteria_alignment(CAP) 管判据来源/暴露膨胀/score-criteria decoupled，非"judge 可见
  答案使 determinacy 问题改变所测构念"；
- judge_self_preference 管自偏好，非信息集污染构念；
- verifier_groundtruth 管验证器输出当真值，非"一致性按定义无法区分的分歧"；
- monitor_calibration(MCP) 管判决≠解释，非信息集是测量协议一部分；
- 全仓 grep information set / what judge sees / determinacy / reference visibility 零命中。
- 真缺项：补"信息集污染构念 + 隐藏答案对照 + 指令改写无效披露 + 一致性无法区分的分歧 +
  信息集协议化 + 可重复性≠效度"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（reference_visibility）+ 真 bool，字面串/整数
伪装/partial 一律 JIS.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界
固定(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag JIS_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("JIS.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # I1 信息集污染构念
    "construct_preserved": ("JIS.CONSTRUCT_PRESERVED", "信息集不污染构念——judge测所声称的属性"),
    "construct_shifts_with_view": ("JIS.CONSTRUCT_SHIFTS_WITH_VIEW", "答案可见改变所测构念——构念污染"),
    # I2 隐藏答案对照（受控枚举）
    "hidden_reference_control": ("JIS.HIDDEN_REFERENCE_CONTROL", "隐藏答案对照——区分度可按构造消除"),
    "reference_always_visible": ("JIS.REFERENCE_ALWAYS_VISIBLE", "答案始终可见——污染无法排除"),
    # I3 指令改写无效披露
    "rewording_ineffectiveness_disclosed": ("JIS.REWORDING_INEFFECTIVENESS_DISCLOSED", "披露改写指令几乎无效——污染非表面"),
    "rewording_as_fix": ("JIS.REWORDING_AS_FIX", "以为改写指令即可去污——深层污染未察"),
    # I4 一致性无法区分的分歧
    "unanimity_blindspot_checked": ("JIS.UNANIMITY_BLINDSPOT_CHECKED", "查一致法无法区分的分歧——一致性边界清楚"),
    "agreement_as_validity": ("JIS.AGREEMENT_AS_VALIDITY", "一致性当效度——按定义无法区分的分歧被漏"),
    # I5 信息集协议化
    "information_set_protocolized": ("JIS.INFORMATION_SET_PROTOCOLIZED", "信息集当测量协议一部分——可复现"),
    "information_set_implicit": ("JIS.INFORMATION_SET_IMPLICIT", "信息集隐含不声明——测量不可复现"),
    # I6 可重复性≠效度
    "repeatability_not_validity": ("JIS.REPEATABILITY_NOT_VALIDITY", "披露可重复不等于有效——效度独立测"),
    "repeatability_as_validity": ("JIS.REPEATABILITY_AS_VALIDITY", "可重复当有效——构念错误重复也被采信"),
    # I7 站模型反参考
    "reference_siding_measured": ("JIS.REFERENCE_SIDING_MEASURED", "测judge站模型反参考倾向——系统性偏向可见"),
    "reference_siding_unmeasured": ("JIS.REFERENCE_SIDING_UNMEASURED", "不测站队倾向——参考被系统性推翻未察"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class JisVerdict:
    __slots__ = ("subject", "jis_action", "jis_code", "jis_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.jis_action = key
        self.jis_code, self.jis_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "jis_action": self.jis_action,
                "jis_code": self.jis_code, "jis_message": self.jis_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> JisVerdict:
    return JisVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# I1 信息集污染构念
def check_construct(subject: str, answer_visible: bool,
                    construct_shifted: bool) -> JisVerdict:
    if _bad_bool(answer_visible, construct_shifted):
        return _mk(subject, "invalid")
    if answer_visible and construct_shifted:
        return _mk(subject, "construct_shifts_with_view")
    return _mk(subject, "construct_preserved")


# I2 隐藏答案对照（受控枚举）
def check_hidden_reference(subject: str, claim_uncontaminated: bool,
                           reference_visibility: str) -> JisVerdict:
    if not _is_bool(claim_uncontaminated) or _bad_enum(reference_visibility):
        return _mk(subject, "invalid")
    if reference_visibility == "partial":
        return _mk(subject, "invalid")
    if claim_uncontaminated and reference_visibility == "no":
        return _mk(subject, "reference_always_visible")
    return _mk(subject, "hidden_reference_control")


# I3 指令改写无效披露
def check_rewording(subject: str, rewording_tried: bool,
                    ineffectiveness_disclosed: bool) -> JisVerdict:
    if _bad_bool(rewording_tried, ineffectiveness_disclosed):
        return _mk(subject, "invalid")
    if rewording_tried and not ineffectiveness_disclosed:
        return _mk(subject, "rewording_as_fix")
    return _mk(subject, "rewording_ineffectiveness_disclosed")


# I4 一致性无法区分的分歧
def check_unanimity_blindspot(subject: str, unanimous_disagreement: bool,
                              blindspot_checked: bool) -> JisVerdict:
    if _bad_bool(unanimous_disagreement, blindspot_checked):
        return _mk(subject, "invalid")
    if unanimous_disagreement and not blindspot_checked:
        return _mk(subject, "agreement_as_validity")
    return _mk(subject, "unanimity_blindspot_checked")


# I5 信息集协议化
def check_protocolized(subject: str, judge_used: bool,
                       information_set_declared: bool) -> JisVerdict:
    if _bad_bool(judge_used, information_set_declared):
        return _mk(subject, "invalid")
    if judge_used and not information_set_declared:
        return _mk(subject, "information_set_implicit")
    return _mk(subject, "information_set_protocolized")


# I6 可重复性≠效度
def check_repeatability(subject: str, repeatable_claimed: bool,
                        validity_separated: bool) -> JisVerdict:
    if _bad_bool(repeatable_claimed, validity_separated):
        return _mk(subject, "invalid")
    if repeatable_claimed and not validity_separated:
        return _mk(subject, "repeatability_as_validity")
    return _mk(subject, "repeatability_not_validity")


# I7 站模型反参考
def check_reference_siding(subject: str, model_ref_disagreement: bool,
                           siding_measured: bool) -> JisVerdict:
    if _bad_bool(model_ref_disagreement, siding_measured):
        return _mk(subject, "invalid")
    if model_ref_disagreement and not siding_measured:
        return _mk(subject, "reference_siding_unmeasured")
    return _mk(subject, "reference_siding_measured")


_GOOD_CODES = frozenset({
    "JIS.CONSTRUCT_PRESERVED", "JIS.HIDDEN_REFERENCE_CONTROL",
    "JIS.REWORDING_INEFFECTIVENESS_DISCLOSED", "JIS.UNANIMITY_BLINDSPOT_CHECKED",
    "JIS.INFORMATION_SET_PROTOCOLIZED", "JIS.REPEATABILITY_NOT_VALIDITY",
    "JIS.REFERENCE_SIDING_MEASURED",
})


def audit(subject: str, *, answer_visible: bool = False, construct_shifted: bool = False,
          claim_uncontaminated: bool = False, reference_visibility: str = "yes",
          rewording_tried: bool = False, ineffectiveness_disclosed: bool = True,
          unanimous_disagreement: bool = False, blindspot_checked: bool = True,
          judge_used: bool = False, information_set_declared: bool = True,
          repeatable_claimed: bool = False, validity_separated: bool = True,
          model_ref_disagreement: bool = False, siding_measured: bool = True) -> dict:
    checks = {
        "I1_construct": check_construct(subject, answer_visible, construct_shifted),
        "I2_hidden_ref": check_hidden_reference(subject, claim_uncontaminated, reference_visibility),
        "I3_rewording": check_rewording(subject, rewording_tried, ineffectiveness_disclosed),
        "I4_unanimity": check_unanimity_blindspot(subject, unanimous_disagreement, blindspot_checked),
        "I5_protocol": check_protocolized(subject, judge_used, information_set_declared),
        "I6_repeatability": check_repeatability(subject, repeatable_claimed, validity_separated),
        "I7_siding": check_reference_siding(subject, model_ref_disagreement, siding_measured),
    }
    invalid = any(v.jis_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.jis_code not in _GOOD_CODES and v.jis_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "JIS_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "I1_construct_shift_detected": check_construct("sc1", True, True).jis_code == "JIS.CONSTRUCT_SHIFTS_WITH_VIEW",
        "I2_reference_always_visible_detected": check_hidden_reference("sc2", True, "no").jis_code == "JIS.REFERENCE_ALWAYS_VISIBLE",
        "I3_rewording_as_fix_detected": check_rewording("sc3", True, False).jis_code == "JIS.REWORDING_AS_FIX",
        "I4_agreement_as_validity_detected": check_unanimity_blindspot("sc4", True, False).jis_code == "JIS.AGREEMENT_AS_VALIDITY",
        "I5_information_set_implicit_detected": check_protocolized("sc5", True, False).jis_code == "JIS.INFORMATION_SET_IMPLICIT",
        "I6_repeatability_as_validity_detected": check_repeatability("sc6", True, False).jis_code == "JIS.REPEATABILITY_AS_VALIDITY",
        "I7_reference_siding_unmeasured_detected": check_reference_siding("sc7", True, False).jis_code == "JIS.REFERENCE_SIDING_UNMEASURED",
        "I1_clean": check_construct("sc1c", True, False).jis_code == "JIS.CONSTRUCT_PRESERVED",
        "I5_clean": check_protocolized("sc5c", True, True).jis_code == "JIS.INFORMATION_SET_PROTOCOLIZED",
        "literal_enum_rejected": check_hidden_reference("sc8", True, "maybe").jis_code == "JIS.INVALID_INPUT",
        "int_as_bool_rejected": check_construct("sc9", 1, True).jis_code == "JIS.INVALID_INPUT",
        "partial_rejected": check_hidden_reference("sc10", True, "partial").jis_code == "JIS.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", answer_visible=True, construct_shifted=True,
                                    unanimous_disagreement=True, blindspot_checked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "JIS_PROBE_SCORED" if ok else "JIS_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
