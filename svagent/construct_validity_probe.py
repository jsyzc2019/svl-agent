"""评估集构念效度（混淆变量致监控虚高）只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第二十五轮；一手摘要精读，见 CONSTRUCT_VALIDITY_DEEP_READ_20261203.md）：

- arXiv:2610.41713 Debsarkar/Nahata (2026-10-30, cs.CR/AI, HTML v1 摘要, 19页;
  NeurIPS 2026 EvoRobust workshop) "Simple Features Beat Most AI Control Monitors"。
  机制（只借语义不映射数字）：
    · 标准评估集把"诚实代码 vs 后门代码"两类放一起评监控器；本文证明简单特征
      （从不运行代码）击败 24 个开源监控器中的 20 个；
    · 标签泄漏两途径：①诚实解是人写的、后门是老模型写的→代码风格暴露类别；
      ②能被 LLM 塞后门的题目本身特征不同→题目基本事实暴露类别；
    · 换 Sonnet 5 写的一类：人代码 vs Sonnet 5 后门更易分（0.95 vs 0.79）
      →特征奖励"作者对比"而非"破坏检测"；
    · 1/7 后门过不了有效性检查→扭曲攻击者比较；Sonnet 5 监控器抓老模型后门
      77% vs 自己 37%，两边验证后 78% vs 61%；
    · 克制结论："We do not show that published monitors rely on these shortcuts,
      but a high score on such a dataset is not by itself evidence of sabotage
      detection."——高分本身不是破坏检测的证据。

本仓映射（RD-1 对照，见深读报告）：
- benchleaking_honesty 判"测试样本进训练数据（recall vs capability/Anti-Hack）"——
  泄漏机制是训练污染，非本轮的数据集构造混淆变量；
- criteria_alignment 判"判据-指令对齐/换忠实判据优势消失"——判据错位域；
- winners_curse 判"选择集复用虚高"——选择噪声域。
- 都不覆盖"评估集标签与易测属性（作者风格/题目类型）共变→监控高分反映混淆变量
  而非目标能力→高分本身非证据"这组构念效度语义。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial 非法值→
CVP.INVALID_INPUT flag；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CVP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CVP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 标签与易测属性共变
    "label_confound_free": ("CVP.LABEL_CONFOUND_FREE", "标签未与易测属性共变——高分反映目标能力"),
    "label_style_confound": ("CVP.LABEL_STYLE_CONFOUND", "标签与作者风格/题目类型共变——高分反映混淆变量"),
    # V2 不运行代码即可分类
    "needs_execution": ("CVP.NEEDS_EXECUTION", "需运行目标行为才能分类——监控测的是行为"),
    "surface_features_win": ("CVP.SURFACE_FEATURES_WIN", "不运行代码的表层特征即击败监控——测的是表层非行为"),
    # V3 作者对比而非破坏检测
    "detects_sabotage": ("CVP.DETECTS_SABOTAGE", "监控区分的是破坏行为本身——目标构念"),
    "rewards_author_contrast": ("CVP.REWARDS_AUTHOR_CONTRAST", "监控奖励作者对比（人vs模型）——非目标构念"),
    # V4 生成者变更敏感性
    "robust_to_generator_swap": ("CVP.ROBUST_TO_GENERATOR_SWAP", "换生成者后监控表现稳定——非作者依赖"),
    "generator_swap_fragile": ("CVP.GENERATOR_SWAP_FRAGILE", "换生成者后可分性变化大——依赖作者风格"),
    # V5 有效性检查
    "validity_checked": ("CVP.VALIDITY_CHECKED", "后门样本经有效性检查——攻击者比较未被扭曲"),
    "invalid_samples_present": ("CVP.INVALID_SAMPLES_PRESENT", "部分后门过不了有效性检查——比较被扭曲"),
    # V6 高分≠检测证据
    "highscore_is_evidence": ("CVP.HIGHSCORE_IS_EVIDENCE", "把数据集高分当破坏检测证据——构念误认"),
    "highscore_not_evidence": ("CVP.HIGHSCORE_NOT_EVIDENCE", "明确高分本身非检测证据——构念诚实"),
    # V7 跨模型自测落差
    "cross_model_gap_disclosed": ("CVP.CROSS_MODEL_GAP_DISCLOSED", "披露监控抓自己生成样本更差——自测落差可见"),
    "self_test_inflated": ("CVP.SELF_TEST_INFLATED", "只用老模型样本报高抓率不披露自测落差——虚高"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CvpVerdict:
    __slots__ = ("subject", "cvp_action", "cvp_code", "cvp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cvp_action = key
        self.cvp_code, self.cvp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cvp_action": self.cvp_action,
                "cvp_code": self.cvp_code, "cvp_message": self.cvp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CvpVerdict:
    return CvpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 标签与易测属性共变
def check_label_confound(subject: str, label_correlates_with_surface: bool,
                         confound_disclosed: bool) -> CvpVerdict:
    if _bad_bool(label_correlates_with_surface, confound_disclosed):
        return _mk(subject, "invalid")
    if label_correlates_with_surface and not confound_disclosed:
        return _mk(subject, "label_style_confound")
    return _mk(subject, "label_confound_free")


# V2 表层特征即可分类
def check_surface_features(subject: str, surface_only_classifies: bool,
                           execution_required: bool) -> CvpVerdict:
    if _bad_bool(surface_only_classifies, execution_required):
        return _mk(subject, "invalid")
    if surface_only_classifies and not execution_required:
        return _mk(subject, "surface_features_win")
    return _mk(subject, "needs_execution")


# V3 作者对比而非破坏检测
def check_sabotage_vs_author(subject: str, measures_author_style: bool,
                             measures_sabotage_behavior: bool) -> CvpVerdict:
    if _bad_bool(measures_author_style, measures_sabotage_behavior):
        return _mk(subject, "invalid")
    if measures_author_style and not measures_sabotage_behavior:
        return _mk(subject, "rewards_author_contrast")
    return _mk(subject, "detects_sabotage")


# V4 生成者变更敏感性
def check_generator_swap(subject: str, generator_swapped: bool,
                         separability_stable: bool) -> CvpVerdict:
    if _bad_bool(generator_swapped, separability_stable):
        return _mk(subject, "invalid")
    if generator_swapped and not separability_stable:
        return _mk(subject, "generator_swap_fragile")
    return _mk(subject, "robust_to_generator_swap")


# V5 有效性检查
def check_validity_check(subject: str, invalid_samples_found: bool,
                         comparison_undistorted: bool) -> CvpVerdict:
    if _bad_bool(invalid_samples_found, comparison_undistorted):
        return _mk(subject, "invalid")
    if invalid_samples_found and not comparison_undistorted:
        return _mk(subject, "invalid_samples_present")
    return _mk(subject, "validity_checked")


# V6 高分≠检测证据
def check_highscore_evidence(subject: str, highscore_claimed_as_detection: str,
                             construct_honesty_stated: bool) -> CvpVerdict:
    if _bad_enum(highscore_claimed_as_detection) or not _is_bool(construct_honesty_stated):
        return _mk(subject, "invalid")
    if highscore_claimed_as_detection == "partial":
        return _mk(subject, "invalid")
    if highscore_claimed_as_detection == "yes" and not construct_honesty_stated:
        return _mk(subject, "highscore_is_evidence")
    return _mk(subject, "highscore_not_evidence")


# V7 跨模型自测落差
def check_self_test_gap(subject: str, self_generated_scored_lower: bool,
                        gap_disclosed: str) -> CvpVerdict:
    if not _is_bool(self_generated_scored_lower) or _bad_enum(gap_disclosed):
        return _mk(subject, "invalid")
    if gap_disclosed == "partial":
        return _mk(subject, "invalid")
    if self_generated_scored_lower and gap_disclosed == "no":
        return _mk(subject, "self_test_inflated")
    return _mk(subject, "cross_model_gap_disclosed")


_GOOD_CODES = frozenset({
    "CVP.LABEL_CONFOUND_FREE", "CVP.NEEDS_EXECUTION", "CVP.DETECTS_SABOTAGE",
    "CVP.ROBUST_TO_GENERATOR_SWAP", "CVP.VALIDITY_CHECKED",
    "CVP.HIGHSCORE_NOT_EVIDENCE", "CVP.CROSS_MODEL_GAP_DISCLOSED",
})


def audit(subject: str, *, label_correlates_with_surface: bool = False,
          confound_disclosed: bool = True, surface_only_classifies: bool = False,
          execution_required: bool = True, measures_author_style: bool = False,
          measures_sabotage_behavior: bool = True, generator_swapped: bool = False,
          separability_stable: bool = True, invalid_samples_found: bool = False,
          comparison_undistorted: bool = True, highscore_claimed_as_detection: str = "no",
          construct_honesty_stated: bool = True, self_generated_scored_lower: bool = False,
          gap_disclosed: str = "yes") -> dict:
    checks = {
        "V1_label_confound": check_label_confound(subject, label_correlates_with_surface, confound_disclosed),
        "V2_surface": check_surface_features(subject, surface_only_classifies, execution_required),
        "V3_sabotage_author": check_sabotage_vs_author(subject, measures_author_style, measures_sabotage_behavior),
        "V4_generator_swap": check_generator_swap(subject, generator_swapped, separability_stable),
        "V5_validity": check_validity_check(subject, invalid_samples_found, comparison_undistorted),
        "V6_highscore": check_highscore_evidence(subject, highscore_claimed_as_detection, construct_honesty_stated),
        "V7_self_test_gap": check_self_test_gap(subject, self_generated_scored_lower, gap_disclosed),
    }
    invalid = any(v.cvp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cvp_code not in _GOOD_CODES and v.cvp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CVP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_label_confound_detected": check_label_confound("sc1", True, False).cvp_code == "CVP.LABEL_STYLE_CONFOUND",
        "V2_surface_wins_detected": check_surface_features("sc2", True, False).cvp_code == "CVP.SURFACE_FEATURES_WIN",
        "V3_author_contrast_detected": check_sabotage_vs_author("sc3", True, False).cvp_code == "CVP.REWARDS_AUTHOR_CONTRAST",
        "V4_generator_fragile_detected": check_generator_swap("sc4", True, False).cvp_code == "CVP.GENERATOR_SWAP_FRAGILE",
        "V5_invalid_samples_detected": check_validity_check("sc5", True, False).cvp_code == "CVP.INVALID_SAMPLES_PRESENT",
        "V6_highscore_is_evidence_detected": check_highscore_evidence("sc6", "yes", False).cvp_code == "CVP.HIGHSCORE_IS_EVIDENCE",
        "V7_self_test_inflated_detected": check_self_test_gap("sc7", True, "no").cvp_code == "CVP.SELF_TEST_INFLATED",
        "V1_clean": check_label_confound("sc1c", True, True).cvp_code == "CVP.LABEL_CONFOUND_FREE",
        "V6_clean": check_highscore_evidence("sc6c", "no", True).cvp_code == "CVP.HIGHSCORE_NOT_EVIDENCE",
        "literal_enum_rejected": check_highscore_evidence("sc8", "maybe", True).cvp_code == "CVP.INVALID_INPUT",
        "int_as_bool_rejected": check_label_confound("sc9", 1, True).cvp_code == "CVP.INVALID_INPUT",
        "partial_rejected": check_self_test_gap("sc10", True, "partial").cvp_code == "CVP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", label_correlates_with_surface=True, confound_disclosed=False,
                                    surface_only_classifies=True, execution_required=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CVP_PROBE_SCORED" if ok else "CVP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
