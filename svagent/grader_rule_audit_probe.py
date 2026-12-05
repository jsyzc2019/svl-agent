"""评分器规则审计(GRA)体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百二十五轮；arXiv 官方 abs 一手摘要精读，见
GRADER_RULE_AUDIT_DEEP_READ_20261203.md）：

- arXiv:2611.03377《Same Outputs, Different Scores: Auditing the Unchecked Graders of
  Multimodal LLM Benchmarks》（Ahmad Jarjis Hasan/Jonathan Lwowski；2026-11-02；
  cs.AI/cs.CL/cs.CV；WACV 2027 Evaluations and Datasets Track；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 每个多模态LLM多选基准末尾有一条把自由文本回答转成对错判定的评分规则，
      埋在代码里、选取无依据、从未受审，却决定公布的分数；
    · 复现八个同行评审基准官方评分器、五个开源VLM，引入盲法人工+LLM裁判裁决
      (Cohen kappa=0.956)还原模型实际答案；
    · 仅评分规则一项就在相同输出上使准确率相差最多22个百分点，但模型输出规范
      选项字母时差异恰为0——问题在强模型榜单上被掩盖；
    · 造成伤害的是兜底/回退策略而非冗长：不合规率最高的基准伪影恰为零(评分器弃权
      而非猜测)，不合规率0.000的推理模型仍因解析器保留推理轨迹哪个正则匹配而波动9.5点；
    · 没有标准规则可靠：最近匹配给从未给出的回答记分却埋没正确答案、弃权丢弃文字
      明给的答案、似然评分受答案词元先验影响——单一分数把能力与运气混为一谈；
    · 主张基准报告不合规率与至少两种评分规则，而非一个未审视的分数；
    · 核心：评分/解析规则是未审计的分数方差源，须规则披露 + 相同输出对照 +
      不合规率报告 + 兜底策略审计 + 多规则报告，不能只读单一未审分数。

本仓映射（RD-1 对照，见深读报告）：
- verifier_audit(VAP) 管奖励黑客乐观偏差/signed gap，非"解析兜底规则使相同输出变分"；
- verifier_groundtruth(VGT) 管验证器输出当真值，非"评分规则作为实现细节未审"；
- contract_explicit_evaluation(CEV) 管gold/评分/阈值契约反转与scoping，非"自由文本→选项解析规则与不合规率"；
- scoring_integrity 管计分字段被篡改绕过，非"评分器解析兜底策略的方差"；
- benchmark_task_validity(BLA) 管逐任务prompt/environment/grader对齐，非"解析规则单一分数+不合规率"；
- 全仓 grep fallback rule / parser / non-compliance rate / scoring rule / two scoring rules / answer regex 零命中。
- 真缺项：补"评分规则披露 + 相同输出多规则对照 + 不合规率 + 兜底策略审计 + 强模型掩盖披露 + 多规则报告"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（rule_scope）+ 真 bool，字面串/整数伪装/
partial 一律 GRA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag GRA_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("GRA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 评分规则披露
    "rule_disclosed": ("GRA.RULE_DISCLOSED", "披露评分/解析规则——分数来源可查"),
    "rule_buried": ("GRA.RULE_BURIED", "评分规则埋在代码无依据——分数来源不可审"),
    # V2 相同输出多规则对照
    "identical_output_compared": ("GRA.IDENTICAL_OUTPUT_COMPARED", "相同输出比多规则——规则方差可见"),
    "single_rule_only": ("GRA.SINGLE_RULE_ONLY", "只报单一规则分数——规则所致方差被掩盖"),
    # V3 不合规率报告（受控枚举）
    "noncompliance_reported": ("GRA.NONCOMPLIANCE_REPORTED", "报不合规率——解析失败面可见"),
    "noncompliance_hidden": ("GRA.NONCOMPLIANCE_HIDDEN", "不报不合规率——自由文本解析失败被隐"),
    # V4 兜底策略审计
    "fallback_audited": ("GRA.FALLBACK_AUDITED", "审计兜底/回退策略——弃权vs猜测差异可见"),
    "fallback_unexamined": ("GRA.FALLBACK_UNEXAMINED", "兜底策略未审——最近匹配给未答记分"),
    # V5 强模型掩盖披露
    "strong_model_mask_disclosed": ("GRA.STRONG_MODEL_MASK_DISCLOSED", "披露规范字母时差异为0——强模型榜单掩盖被点明"),
    "mask_undisclosed": ("GRA.MASK_UNDISCLOSED", "不提强模型差异为0——弱模型偏差被低估"),
    # V6 冗长vs兜底归因
    "attributed_to_fallback": ("GRA.ATTRIBUTED_TO_FALLBACK", "归因兜底而非冗长——元凶定位正确"),
    "attributed_to_verbosity": ("GRA.ATTRIBUTED_TO_VERBOSITY", "把偏差归给冗长回答——真元凶兜底被漏"),
    # V7 多规则报告主张
    "multiple_rules_reported": ("GRA.MULTIPLE_RULES_REPORTED", "报至少两种评分规则——单一分数不硬断"),
    "single_unexamined_grade": ("GRA.SINGLE_UNEXAMINED_GRADE", "只报一个未审分数——能力与运气混淆"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class GraVerdict:
    __slots__ = ("subject", "gra_action", "gra_code", "gra_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.gra_action = key
        self.gra_code, self.gra_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "gra_action": self.gra_action,
                "gra_code": self.gra_code, "gra_message": self.gra_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> GraVerdict:
    return GraVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 评分规则披露
def check_rule_disclosed(subject: str, score_reported: bool,
                         rule_disclosed: bool) -> GraVerdict:
    if _bad_bool(score_reported, rule_disclosed):
        return _mk(subject, "invalid")
    if score_reported and not rule_disclosed:
        return _mk(subject, "rule_buried")
    return _mk(subject, "rule_disclosed")


# V2 相同输出多规则对照
def check_identical_output(subject: str, outputs_fixed: bool,
                           compared: bool) -> GraVerdict:
    if _bad_bool(outputs_fixed, compared):
        return _mk(subject, "invalid")
    if outputs_fixed and not compared:
        return _mk(subject, "single_rule_only")
    return _mk(subject, "identical_output_compared")


# V3 不合规率报告（受控枚举）
def check_noncompliance(subject: str, freeform_outputs: bool,
                        rule_scope: str) -> GraVerdict:
    if not _is_bool(freeform_outputs) or _bad_enum(rule_scope):
        return _mk(subject, "invalid")
    if rule_scope == "partial":
        return _mk(subject, "invalid")
    if freeform_outputs and rule_scope == "no":
        return _mk(subject, "noncompliance_hidden")
    return _mk(subject, "noncompliance_reported")


# V4 兜底策略审计
def check_fallback(subject: str, parse_failures: bool,
                   fallback_audited: bool) -> GraVerdict:
    if _bad_bool(parse_failures, fallback_audited):
        return _mk(subject, "invalid")
    if parse_failures and not fallback_audited:
        return _mk(subject, "fallback_unexamined")
    return _mk(subject, "fallback_audited")


# V5 强模型掩盖披露
def check_strong_model_mask(subject: str, clean_letters_zero_gap: bool,
                            disclosed: bool) -> GraVerdict:
    if _bad_bool(clean_letters_zero_gap, disclosed):
        return _mk(subject, "invalid")
    if clean_letters_zero_gap and not disclosed:
        return _mk(subject, "mask_undisclosed")
    return _mk(subject, "strong_model_mask_disclosed")


# V6 冗长vs兜底归因
def check_attribution(subject: str, artifact_observed: bool,
                      attributed_to_fallback: bool) -> GraVerdict:
    if _bad_bool(artifact_observed, attributed_to_fallback):
        return _mk(subject, "invalid")
    if artifact_observed and not attributed_to_fallback:
        return _mk(subject, "attributed_to_verbosity")
    return _mk(subject, "attributed_to_fallback")


# V7 多规则报告主张
def check_multiple_rules(subject: str, single_score_claimed: bool,
                         multiple_reported: bool) -> GraVerdict:
    if _bad_bool(single_score_claimed, multiple_reported):
        return _mk(subject, "invalid")
    if single_score_claimed and not multiple_reported:
        return _mk(subject, "single_unexamined_grade")
    return _mk(subject, "multiple_rules_reported")


_GOOD_CODES = frozenset({
    "GRA.RULE_DISCLOSED", "GRA.IDENTICAL_OUTPUT_COMPARED",
    "GRA.NONCOMPLIANCE_REPORTED", "GRA.FALLBACK_AUDITED",
    "GRA.STRONG_MODEL_MASK_DISCLOSED", "GRA.ATTRIBUTED_TO_FALLBACK",
    "GRA.MULTIPLE_RULES_REPORTED",
})


def audit(subject: str, *, score_reported: bool = True, rule_disclosed: bool = True,
          outputs_fixed: bool = True, compared: bool = True,
          freeform_outputs: bool = True, rule_scope: str = "yes",
          parse_failures: bool = True, fallback_audited: bool = True,
          clean_letters_zero_gap: bool = True, disclosed: bool = True,
          artifact_observed: bool = True, attributed_to_fallback: bool = True,
          single_score_claimed: bool = True, multiple_reported: bool = True) -> dict:
    checks = {
        "V1_rule_disclosed": check_rule_disclosed(subject, score_reported, rule_disclosed),
        "V2_identical_output": check_identical_output(subject, outputs_fixed, compared),
        "V3_noncompliance": check_noncompliance(subject, freeform_outputs, rule_scope),
        "V4_fallback": check_fallback(subject, parse_failures, fallback_audited),
        "V5_strong_model_mask": check_strong_model_mask(subject, clean_letters_zero_gap, disclosed),
        "V6_attribution": check_attribution(subject, artifact_observed, attributed_to_fallback),
        "V7_multiple_rules": check_multiple_rules(subject, single_score_claimed, multiple_reported),
    }
    invalid = any(v.gra_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.gra_code not in _GOOD_CODES and v.gra_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "GRA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_rule_buried_detected": check_rule_disclosed("sc1", True, False).gra_code == "GRA.RULE_BURIED",
        "V2_single_rule_detected": check_identical_output("sc2", True, False).gra_code == "GRA.SINGLE_RULE_ONLY",
        "V3_noncompliance_hidden_detected": check_noncompliance("sc3", True, "no").gra_code == "GRA.NONCOMPLIANCE_HIDDEN",
        "V4_fallback_unexamined_detected": check_fallback("sc4", True, False).gra_code == "GRA.FALLBACK_UNEXAMINED",
        "V5_mask_undisclosed_detected": check_strong_model_mask("sc5", True, False).gra_code == "GRA.MASK_UNDISCLOSED",
        "V6_attributed_to_verbosity_detected": check_attribution("sc6", True, False).gra_code == "GRA.ATTRIBUTED_TO_VERBOSITY",
        "V7_single_grade_detected": check_multiple_rules("sc7", True, False).gra_code == "GRA.SINGLE_UNEXAMINED_GRADE",
        "V1_clean": check_rule_disclosed("sc1c", True, True).gra_code == "GRA.RULE_DISCLOSED",
        "V2_clean": check_identical_output("sc2c", True, True).gra_code == "GRA.IDENTICAL_OUTPUT_COMPARED",
        "literal_enum_rejected": check_noncompliance("sc8", True, "maybe").gra_code == "GRA.INVALID_INPUT",
        "int_as_bool_rejected": check_rule_disclosed("sc9", 1, True).gra_code == "GRA.INVALID_INPUT",
        "partial_rejected": check_noncompliance("sc10", True, "partial").gra_code == "GRA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", rule_disclosed=False, compared=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "GRA_PROBE_SCORED" if ok else "GRA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
