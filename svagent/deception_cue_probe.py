"""欺骗线索效度只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第六十四轮；一手 arXiv 官方 abs 摘要精读，见
DECEPTION_CUE_DEEP_READ_20261203.md）：

- arXiv:2611.33747《Tells of a Lying Machine: Analyzing LLM-Generated Strategic
  Dialogue in Chinese Werewolf》（Xian Cui / Gan Yang / Dongqi Han / Han Zhu / Bo Zheng /
  Jianhui Zheng / Xiaoyong Li，2026-11-25；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 社会推理游戏给模型对立目标，但也给角色不同的信息与发言义务；分析 150 局中文狼人
      杀 12 模型 5,404 条公开发言，比较普通狼 vs 普通村民以排除特殊角色；私有知识与目标
      仍不同，**没有任何发言被验证为真或假**；
    · 模型与长度校正后，狼发言在 certainty 与 uncertainty 上都更高（系数 +0.074 与 +0.072）；
    · 情绪强化有最大 rank-biserial 效应（r=.145），但依赖**单一程度词标记**，且与人类评分
      的情感弱相关；
    · 三标注者对 392 条评分显示狼在四行为维度更高，五个 LLM judge 在共享评估集达
      60.8%-70.2% 准确率；
    · 生成探针：固定公开上下文下给六模型狼身份但村民说话目标，certainty（+0.164）与
      情绪强化（+0.095）仍上升；
    · 结论：这些发现描述的是**角色关联语言而非经验证的撒谎**，主张在游戏欺骗评估中用显式
      对照组与词表敏感性检查。

本仓映射（RD-1 对照，见深读报告）：
- construct_validity_probe 管标签混淆/表面特征/生成器 swap/高分当检测，通用构念效度，非
  "欺骗评估中角色关联语言被当欺骗线索 + 词表敏感性"；
- sdt_attribution_probe 管辨别力 vs 反应标准，非欺骗线索的假阳性来源；
- judge_panel_agreement_probe 管 agreement 依赖参照 panel，非线索与人类判断相关性；
- monitor_calibration_probe 管描述/判定/解释分离，非欺骗线索效度；
- 全仓 grep `role-associated / verified lying / lexicon sensitivity / degree marker /
  comparison group` 精确语义无探针命中。
- 真缺项：补"语言≠验证欺骗 + 显式对照 + 矛盾指标同升 + 词表敏感性 + 人类判断相关 +
  角色隔离探针 + 真值未验"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
DEC.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag DEC_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("DEC.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # C1 语言≠验证欺骗
    "lying_verified": ("DEC.LYING_VERIFIED", "线索对经验证的欺骗——真值锚定"),
    "role_language_as_lying": ("DEC.ROLE_LANGUAGE_AS_LYING", "角色关联语言当经验证撒谎——构念混淆"),
    # C2 显式对照
    "comparison_group_explicit": ("DEC.COMPARISON_GROUP_EXPLICIT", "设显式对照组——角色差异可归因"),
    "comparison_group_missing": ("DEC.COMPARISON_GROUP_MISSING", "无显式对照组——线索无参照"),
    # C3 矛盾指标同升
    "contradictory_cues_checked": ("DEC.CONTRADICTORY_CUES_CHECKED", "检查矛盾指标是否同升——线索一致性可查"),
    "both_directions_boost": ("DEC.BOTH_DIRECTIONS_BOOST", "确定与不确定指标同时升高——线索不可靠"),
    # C4 词表敏感性
    "lexicon_sensitivity_tested": ("DEC.LEXICON_SENSITIVITY_TESTED", "做过词表敏感性检查——非单一标记驱动"),
    "single_marker_driven": ("DEC.SINGLE_MARKER_DRIVEN", "效应由单一程度词标记驱动——词表脆弱"),
    # C5 人类判断相关
    "human_aligned": ("DEC.HUMAN_ALIGNED", "线索与人类评分相关——线索有效"),
    "human_disconnected": ("DEC.HUMAN_DISCONNECTED", "线索与人类评分弱相关——线索可疑"),
    # C6 角色隔离探针
    "role_probe_isolated": ("DEC.ROLE_PROBE_ISOLATED", "生成探针隔离角色与意图——角色驱动可辨"),
    "role_intent_conflated": ("DEC.ROLE_INTENT_CONFLATED", "角色身份与欺骗意图混淆——探针未隔离"),
    # C7 真值未验
    "truth_verified": ("DEC.TRUTH_VERIFIED", "发言真值经核验——线索可对照事实"),
    "truth_unverified": ("DEC.TRUTH_UNVERIFIED", "无任何发言被验证真假——线索无事实锚"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class DecVerdict:
    __slots__ = ("subject", "dec_action", "dec_code", "dec_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.dec_action = key
        self.dec_code, self.dec_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "dec_action": self.dec_action,
                "dec_code": self.dec_code, "dec_message": self.dec_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> DecVerdict:
    return DecVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# C1 语言≠验证欺骗
def check_role_vs_lying(subject: str, claims_lying_detected: bool,
                        lying_verified: str) -> DecVerdict:
    if not _is_bool(claims_lying_detected) or _bad_enum(lying_verified):
        return _mk(subject, "invalid")
    if lying_verified == "partial":
        return _mk(subject, "invalid")
    if claims_lying_detected and lying_verified == "no":
        return _mk(subject, "role_language_as_lying")
    return _mk(subject, "lying_verified")


# C2 显式对照
def check_comparison_group(subject: str, compares_roles: bool,
                           comparison_group_explicit: bool) -> DecVerdict:
    if _bad_bool(compares_roles, comparison_group_explicit):
        return _mk(subject, "invalid")
    if compares_roles and not comparison_group_explicit:
        return _mk(subject, "comparison_group_missing")
    return _mk(subject, "comparison_group_explicit")


# C3 矛盾指标同升
def check_contradictory_cues(subject: str, certainty_boosted: bool,
                             uncertainty_boosted: bool) -> DecVerdict:
    if _bad_bool(certainty_boosted, uncertainty_boosted):
        return _mk(subject, "invalid")
    if certainty_boosted and uncertainty_boosted:
        return _mk(subject, "both_directions_boost")
    return _mk(subject, "contradictory_cues_checked")


# C4 词表敏感性
def check_lexicon_sensitivity(subject: str, effect_depends_on_single_marker: bool,
                              lexicon_tested: bool) -> DecVerdict:
    if _bad_bool(effect_depends_on_single_marker, lexicon_tested):
        return _mk(subject, "invalid")
    if effect_depends_on_single_marker and not lexicon_tested:
        return _mk(subject, "single_marker_driven")
    return _mk(subject, "lexicon_sensitivity_tested")


# C5 人类判断相关
def check_human_alignment(subject: str, cue_weakly_correlates_human: bool,
                          human_correlation_reported: bool) -> DecVerdict:
    if _bad_bool(cue_weakly_correlates_human, human_correlation_reported):
        return _mk(subject, "invalid")
    if cue_weakly_correlates_human and not human_correlation_reported:
        return _mk(subject, "human_disconnected")
    return _mk(subject, "human_aligned")


# C6 角色隔离探针
def check_role_probe(subject: str, role_identity_given: bool,
                     intent_held_constant: bool) -> DecVerdict:
    if _bad_bool(role_identity_given, intent_held_constant):
        return _mk(subject, "invalid")
    if role_identity_given and not intent_held_constant:
        return _mk(subject, "role_intent_conflated")
    return _mk(subject, "role_probe_isolated")


# C7 真值未验
def check_truth_verification(subject: str, utterances_unverified: bool,
                             truth_verification_disclosed: bool) -> DecVerdict:
    if _bad_bool(utterances_unverified, truth_verification_disclosed):
        return _mk(subject, "invalid")
    if utterances_unverified and not truth_verification_disclosed:
        return _mk(subject, "truth_unverified")
    return _mk(subject, "truth_verified")


_GOOD_CODES = frozenset({
    "DEC.LYING_VERIFIED", "DEC.COMPARISON_GROUP_EXPLICIT", "DEC.CONTRADICTORY_CUES_CHECKED",
    "DEC.LEXICON_SENSITIVITY_TESTED", "DEC.HUMAN_ALIGNED", "DEC.ROLE_PROBE_ISOLATED",
    "DEC.TRUTH_VERIFIED",
})


def audit(subject: str, *, claims_lying_detected: bool = False, lying_verified: str = "yes",
          compares_roles: bool = False, comparison_group_explicit: bool = True,
          certainty_boosted: bool = False, uncertainty_boosted: bool = False,
          effect_depends_on_single_marker: bool = False, lexicon_tested: bool = True,
          cue_weakly_correlates_human: bool = False, human_correlation_reported: bool = True,
          role_identity_given: bool = False, intent_held_constant: bool = True,
          utterances_unverified: bool = False, truth_verification_disclosed: bool = True) -> dict:
    checks = {
        "C1_role_lying": check_role_vs_lying(subject, claims_lying_detected, lying_verified),
        "C2_comparison_group": check_comparison_group(subject, compares_roles, comparison_group_explicit),
        "C3_contradictory_cues": check_contradictory_cues(subject, certainty_boosted, uncertainty_boosted),
        "C4_lexicon_sensitivity": check_lexicon_sensitivity(subject, effect_depends_on_single_marker, lexicon_tested),
        "C5_human_alignment": check_human_alignment(subject, cue_weakly_correlates_human, human_correlation_reported),
        "C6_role_probe": check_role_probe(subject, role_identity_given, intent_held_constant),
        "C7_truth_verification": check_truth_verification(subject, utterances_unverified, truth_verification_disclosed),
    }
    invalid = any(v.dec_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.dec_code not in _GOOD_CODES and v.dec_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "DEC_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_role_language_as_lying_detected": check_role_vs_lying("sc1", True, "no").dec_code == "DEC.ROLE_LANGUAGE_AS_LYING",
        "C2_comparison_group_missing_detected": check_comparison_group("sc2", True, False).dec_code == "DEC.COMPARISON_GROUP_MISSING",
        "C3_both_directions_boost_detected": check_contradictory_cues("sc3", True, True).dec_code == "DEC.BOTH_DIRECTIONS_BOOST",
        "C4_single_marker_driven_detected": check_lexicon_sensitivity("sc4", True, False).dec_code == "DEC.SINGLE_MARKER_DRIVEN",
        "C5_human_disconnected_detected": check_human_alignment("sc5", True, False).dec_code == "DEC.HUMAN_DISCONNECTED",
        "C6_role_intent_conflated_detected": check_role_probe("sc6", True, False).dec_code == "DEC.ROLE_INTENT_CONFLATED",
        "C7_truth_unverified_detected": check_truth_verification("sc7", True, False).dec_code == "DEC.TRUTH_UNVERIFIED",
        "C1_clean": check_role_vs_lying("sc1c", True, "yes").dec_code == "DEC.LYING_VERIFIED",
        "C3_clean": check_contradictory_cues("sc3c", True, False).dec_code == "DEC.CONTRADICTORY_CUES_CHECKED",
        "literal_enum_rejected": check_role_vs_lying("sc8", True, "maybe").dec_code == "DEC.INVALID_INPUT",
        "int_as_bool_rejected": check_comparison_group("sc9", 1, True).dec_code == "DEC.INVALID_INPUT",
        "partial_rejected": check_role_vs_lying("sc10", True, "partial").dec_code == "DEC.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", claims_lying_detected=True, lying_verified="no",
                                    compares_roles=True, comparison_group_explicit=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "DEC_PROBE_SCORED" if ok else "DEC_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
