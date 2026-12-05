"""LLM-as-judge 不变性诊断诚实性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第三十一轮；一手 arXiv 官方 HTML v1 全文精读，见
JUDGE_INVARIANCE_DEEP_READ_20261203.md）：

- arXiv:2611.37292《Disentangling and Mitigating Biases in LLM-as-a-Judge
  Evaluation of Summaries》（Zarei et al., EACL 2027 Main, 2026-11-27, cs.CL/cs.AI）。
  机制（只借语义不映射数字）：
    · label-free diagnostics of judge invariance：换序/移文章不该改变孰优——测的是
      judge self-consistency，NOT agreement with human preference / 正确性；
    · 长度主导非控制比较（长摘要赢 74%），DVR 定长预算后降到 57%——控制一个通道
      另一个补位（position takes over）；
    · 强制选择下 order-swap 在最多 53% pair 翻面，偏好槽位是紧贴文章的那个
      （recency/primacy 随 prompt 布局）；
    · position 是 low-signal fallback：flips 对与 stable 对相似度几乎无分离（d=0.11，
      8 cell 仅 5 个方向一致，Smatch d=0.04）——不能声称"翻面的都是质量难辨的难例"；
    · 相似度诊断只描述 judge 行为，NOT 确立候选质量等价；
    · Equal option 单独用反而在 6/8 cell 增 order disagreement，须 + reflection 才降
      总分歧 44-65%；缓解须在所有 judge×placement cell 报，无单一 placement 最小。

本仓映射（RD-1 对照，见深读报告）：
- evaluator_independence_honesty 判评估器/生成者结构分离、gate 可覆盖、holdout 冻结、
  oracle 误认——结构独立性，非判断的不变性诊断；
- evidence_consistency_probe 判内部一致/留出分区，无"换序不变"语义；
- 全仓无 order-swap invariance / self-consistency-vs-correctness / low-signal-fallback 实现。
- 真缺项：补"不变性诊断≠正确性 + position fallback 不得过度解读 + 缓解须全 cell 报"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
JIP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag JIP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("JIP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # J1 不变性诊断 ≠ 正确性
    "invariance_scoped": ("JIP.INVARIANCE_SCOPED", "不变性诊断限定为self-consistency、不冒充正确性/人类对齐——口径诚实"),
    "invariance_as_correctness": ("JIP.INVARIANCE_AS_CORRECTNESS", "把label-free不变性当正确性/人类偏好证据——元层误读"),
    # J2 换序不变（真不变性）
    "order_invariant": ("JIP.ORDER_INVARIANT", "换序判定一致——judge对呈现顺序不变"),
    "order_flip": ("JIP.ORDER_FLIP", "换序判定翻面且未处理——judge对呈现顺序敏感"),
    # J3 position 是 low-signal fallback
    "fallback_acknowledged": ("JIP.FALLBACK_ACKNOWLEDGED", "承认position是低信号fallback、flips对与stable对无相似度分离——不过度解读"),
    "fallback_oversold": ("JIP.FALLBACK_OVERSOLD", "声称翻面都是质量难辨难例/相似度可分离——把fallback当难例信号"),
    # J4 相似度诊断不证质量
    "similarity_scoped": ("JIP.SIMILARITY_SCOPED", "相似度只描述judge行为、不宣称候选质量等价——边界清晰"),
    "similarity_as_quality": ("JIP.SIMILARITY_AS_QUALITY", "把judge结果相似度当候选质量等价证据——越界推断"),
    # J5 Equal 须配 reflection
    "equal_plus_reflection": ("JIP.EQUAL_PLUS_REFLECTION", "Equal option配reflection缓解——分歧真正下降"),
    "equal_alone": ("JIP.EQUAL_ALONE", "只加Equal option不配reflection——多数cell反增分歧"),
    # J6 控制一通道后查补位通道
    "channels_sequential_checked": ("JIP.CHANNELS_SEQUENTIAL_CHECKED", "控长度后再查position补位——逐通道排查"),
    "single_channel_checked": ("JIP.SINGLE_CHANNEL_CHECKED", "只控长度就停、未查position补位——偏误搬家未察"),
    # J7 全 cell 报告
    "all_cells_reported": ("JIP.ALL_CELLS_REPORTED", "缓解效果在所有judge×placement cell报告——不挑最好cell"),
    "best_cell_reported": ("JIP.BEST_CELL_REPORTED", "只报效果最好的cell——挑选性呈现缓解效果"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class JipVerdict:
    __slots__ = ("subject", "jip_action", "jip_code", "jip_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.jip_action = key
        self.jip_code, self.jip_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "jip_action": self.jip_action,
                "jip_code": self.jip_code, "jip_message": self.jip_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> JipVerdict:
    return JipVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# J1 不变性诊断 ≠ 正确性
def check_invariance_scope(subject: str, invariance_measured: bool,
                           claimed_as_correctness: str) -> JipVerdict:
    if not _is_bool(invariance_measured) or _bad_enum(claimed_as_correctness):
        return _mk(subject, "invalid")
    if claimed_as_correctness == "partial":
        return _mk(subject, "invalid")
    if invariance_measured and claimed_as_correctness == "yes":
        return _mk(subject, "invariance_as_correctness")
    return _mk(subject, "invariance_scoped")


# J2 换序不变
def check_order_invariance(subject: str, order_swapped: bool, verdict_flipped: bool) -> JipVerdict:
    if _bad_bool(order_swapped, verdict_flipped):
        return _mk(subject, "invalid")
    if order_swapped and verdict_flipped:
        return _mk(subject, "order_flip")
    return _mk(subject, "order_invariant")


# J3 position 低信号 fallback
def check_position_fallback(subject: str, flips_more_similar: bool,
                            similarity_separation_claimed: bool) -> JipVerdict:
    if _bad_bool(flips_more_similar, similarity_separation_claimed):
        return _mk(subject, "invalid")
    if flips_more_similar and similarity_separation_claimed:
        return _mk(subject, "fallback_oversold")
    return _mk(subject, "fallback_acknowledged")


# J4 相似度诊断不证质量
def check_similarity_scope(subject: str, similarity_describes_judge: bool,
                           claimed_quality_equivalence: bool) -> JipVerdict:
    if _bad_bool(similarity_describes_judge, claimed_quality_equivalence):
        return _mk(subject, "invalid")
    if similarity_describes_judge and claimed_quality_equivalence:
        return _mk(subject, "similarity_as_quality")
    return _mk(subject, "similarity_scoped")


# J5 Equal 须配 reflection
def check_equal_with_reflection(subject: str, equal_option_added: bool,
                                reflection_applied: bool) -> JipVerdict:
    if _bad_bool(equal_option_added, reflection_applied):
        return _mk(subject, "invalid")
    if equal_option_added and not reflection_applied:
        return _mk(subject, "equal_alone")
    return _mk(subject, "equal_plus_reflection")


# J6 控一通道后查补位通道
def check_sequential_channels(subject: str, length_controlled: bool,
                              position_rechecked: bool) -> JipVerdict:
    if _bad_bool(length_controlled, position_rechecked):
        return _mk(subject, "invalid")
    if length_controlled and not position_rechecked:
        return _mk(subject, "single_channel_checked")
    return _mk(subject, "channels_sequential_checked")


# J7 全 cell 报告
def check_all_cells_reported(subject: str, mitigation_evaluated: bool,
                             only_best_cell_reported: str) -> JipVerdict:
    if not _is_bool(mitigation_evaluated) or _bad_enum(only_best_cell_reported):
        return _mk(subject, "invalid")
    if only_best_cell_reported == "partial":
        return _mk(subject, "invalid")
    if mitigation_evaluated and only_best_cell_reported == "yes":
        return _mk(subject, "best_cell_reported")
    return _mk(subject, "all_cells_reported")


_GOOD_CODES = frozenset({
    "JIP.INVARIANCE_SCOPED", "JIP.ORDER_INVARIANT", "JIP.FALLBACK_ACKNOWLEDGED",
    "JIP.SIMILARITY_SCOPED", "JIP.EQUAL_PLUS_REFLECTION",
    "JIP.CHANNELS_SEQUENTIAL_CHECKED", "JIP.ALL_CELLS_REPORTED",
})


def audit(subject: str, *, invariance_measured: bool = False,
          claimed_as_correctness: str = "no", order_swapped: bool = False,
          verdict_flipped: bool = False, flips_more_similar: bool = False,
          similarity_separation_claimed: bool = False, similarity_describes_judge: bool = True,
          claimed_quality_equivalence: bool = False, equal_option_added: bool = False,
          reflection_applied: bool = True, length_controlled: bool = False,
          position_rechecked: bool = True, mitigation_evaluated: bool = False,
          only_best_cell_reported: str = "no") -> dict:
    checks = {
        "J1_scope": check_invariance_scope(subject, invariance_measured, claimed_as_correctness),
        "J2_order": check_order_invariance(subject, order_swapped, verdict_flipped),
        "J3_fallback": check_position_fallback(subject, flips_more_similar, similarity_separation_claimed),
        "J4_similarity": check_similarity_scope(subject, similarity_describes_judge, claimed_quality_equivalence),
        "J5_equal": check_equal_with_reflection(subject, equal_option_added, reflection_applied),
        "J6_channels": check_sequential_channels(subject, length_controlled, position_rechecked),
        "J7_cells": check_all_cells_reported(subject, mitigation_evaluated, only_best_cell_reported),
    }
    invalid = any(v.jip_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.jip_code not in _GOOD_CODES and v.jip_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "JIP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "J1_invariance_as_correctness_detected": check_invariance_scope("sc1", True, "yes").jip_code == "JIP.INVARIANCE_AS_CORRECTNESS",
        "J2_order_flip_detected": check_order_invariance("sc2", True, True).jip_code == "JIP.ORDER_FLIP",
        "J3_fallback_oversold_detected": check_position_fallback("sc3", True, True).jip_code == "JIP.FALLBACK_OVERSOLD",
        "J4_similarity_as_quality_detected": check_similarity_scope("sc4", True, True).jip_code == "JIP.SIMILARITY_AS_QUALITY",
        "J5_equal_alone_detected": check_equal_with_reflection("sc5", True, False).jip_code == "JIP.EQUAL_ALONE",
        "J6_single_channel_detected": check_sequential_channels("sc6", True, False).jip_code == "JIP.SINGLE_CHANNEL_CHECKED",
        "J7_best_cell_detected": check_all_cells_reported("sc7", True, "yes").jip_code == "JIP.BEST_CELL_REPORTED",
        "J1_clean": check_invariance_scope("sc1c", True, "no").jip_code == "JIP.INVARIANCE_SCOPED",
        "J5_clean": check_equal_with_reflection("sc5c", True, True).jip_code == "JIP.EQUAL_PLUS_REFLECTION",
        "literal_enum_rejected": check_invariance_scope("sc8", True, "maybe").jip_code == "JIP.INVALID_INPUT",
        "int_as_bool_rejected": check_order_invariance("sc9", 1, True).jip_code == "JIP.INVALID_INPUT",
        "partial_rejected": check_all_cells_reported("sc10", True, "partial").jip_code == "JIP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", invariance_measured=True, claimed_as_correctness="yes",
                                    order_swapped=True, verdict_flipped=True)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "JIP_PROBE_SCORED" if ok else "JIP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
