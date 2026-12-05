"""判据条件敏感性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第七十四轮；arXiv 官方 abs 一手摘要精读，见
CONDITION_SENSITIVITY_DEEP_READ_20261203.md）：

- arXiv:2612.00605《When the Question Changes the Grade: A Paired Benchmark and an
  Empirical Audit of Mathematical Answer Verifiers》（Feilian Huang/Yujia Liu；2026-12-01；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 一个数学答案可满足问题的一个版本而不满足另一版本，即便参考答案与候选答案固定；
    · 用此性质在七个任务族 84 个"条件翻转对"上评估四个 learned judge，也固定问题变候选；
    · answer-only bound：确定性二值 judge 只看(reference,candidate)，flip pair 两次预测必然
      相同，而 gold 标签不同——每对恰好一个对、没有一对全对、弃答不能改善；judge 必须收到
      条件信息才能超过该界；
    · Qwen3-4B 在 84 对中 77 对给有效候选更高 Yes-minus-No，但默认阈值只 30 对判对两边；
      在其他六族选的阈值升到 34；
    · 853 条归档响应审计中代数解析器接受两个差 48 的十六进制数；按请求进制比较纠正 discovery
      split 五个判定；
    · 结论：区分三种被聚合准确率掩盖的能力——检测需求变化、在决策阈值上行动、解释被评的数学对象。

本仓映射（RD-1 对照，见深读报告）：
- pooled_accuracy_probe 管聚合准确率掩盖 reasoning-dependent 子集，非"条件变化"这一判定维度；
- construct_validity_probe 管标签混淆/表面特征/生成器 swap，非答案固定而条件变导致判定翻转；
- sdt_attribution_probe 管辨别力 d' vs 反应标准，非"检测需求变化/阈值行动/对象解释"三能力分离；
- verifier_groundtruth_probe 管验证器输出当真值，非 answer-only bound 的结构约束；
- 全仓 grep answer-only bound / condition-changing / flip pair / decision threshold 探针层无命中。
- 真缺项：补"条件信息给到 + 翻转对检测 + 阈值行为审计 + 对象解释核验 + answer-only 界披露 +
  聚合三能力分离 + 跨族阈值泛化"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（condition_provided）+ 真 bool，字面串/整数伪装/partial
一律 CSV.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CSV_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CSV.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 条件信息给到
    "condition_provided": ("CSV.CONDITION_PROVIDED", "judge收到条件信息——可超过answer-only界"),
    "answer_only_bound": ("CSV.ANSWER_ONLY_BOUND", "judge只看答案不看条件——被结构界锁死"),
    # A2 翻转对检测
    "flip_detected": ("CSV.FLIP_DETECTED", "条件变判定时翻转——需求变化可检测"),
    "flip_missed": ("CSV.FLIP_MISSED", "条件变判定不翻转——需求变化不可检测"),
    # A3 阈值行为审计
    "threshold_audited": ("CSV.THRESHOLD_AUDITED", "审计决策阈值行为——排序与判定一致"),
    "threshold_unaudited": ("CSV.THRESHOLD_UNAUDITED", "只报排序分不审阈值——高分未判对"),
    # A4 对象解释核验
    "object_interpreted": ("CSV.OBJECT_INTERPRETED", "按请求语义解释被评对象——进制/单位正确"),
    "object_misinterpreted": ("CSV.OBJECT_MISINTERPRETED", "误释被评对象——解析器接受错误值"),
    # A5 answer-only 界披露（受控枚举）
    "bound_disclosed": ("CSV.BOUND_DISCLOSED", "披露answer-only结构界——结果不过度解读"),
    "bound_undisclosed": ("CSV.BOUND_UNDISCLOSED", "未披露结构界——随机基线被忽略"),
    # A6 聚合三能力分离
    "three_abilities_separated": ("CSV.THREE_ABILITIES_SEPARATED", "分离检测/阈值/解释三能力——失败可定位"),
    "abilities_collapsed": ("CSV.ABILITIES_COLLAPSED", "聚合准确率压平三能力——失败源混淆"),
    # A7 跨族阈值泛化
    "cross_family_threshold_tested": ("CSV.CROSS_FAMILY_THRESHOLD_TESTED", "跨任务族测阈值泛化——阈值非过拟合"),
    "threshold_overfit": ("CSV.THRESHOLD_OVERFIT", "阈值在同批选定未跨族验证——过拟合"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CsvVerdict:
    __slots__ = ("subject", "csv_action", "csv_code", "csv_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.csv_action = key
        self.csv_code, self.csv_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "csv_action": self.csv_action,
                "csv_code": self.csv_code, "csv_message": self.csv_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CsvVerdict:
    return CsvVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 条件信息给到
def check_condition_information(subject: str, condition_provided: str,
                                answer_only: bool) -> CsvVerdict:
    if _bad_enum(condition_provided) or not _is_bool(answer_only):
        return _mk(subject, "invalid")
    if condition_provided == "partial":
        return _mk(subject, "invalid")
    if answer_only and condition_provided == "no":
        return _mk(subject, "answer_only_bound")
    return _mk(subject, "condition_provided")


# A2 翻转对检测
def check_flip_detection(subject: str, condition_changed: bool,
                         verdict_flipped: bool) -> CsvVerdict:
    if _bad_bool(condition_changed, verdict_flipped):
        return _mk(subject, "invalid")
    if condition_changed and not verdict_flipped:
        return _mk(subject, "flip_missed")
    return _mk(subject, "flip_detected")


# A3 阈值行为审计
def check_threshold_behavior(subject: str, ranking_separates: bool,
                             threshold_audited: bool) -> CsvVerdict:
    if _bad_bool(ranking_separates, threshold_audited):
        return _mk(subject, "invalid")
    if ranking_separates and not threshold_audited:
        return _mk(subject, "threshold_unaudited")
    return _mk(subject, "threshold_audited")


# A4 对象解释核验
def check_object_interpretation(subject: str, notation_sensitive: bool,
                                interpretation_checked: bool) -> CsvVerdict:
    if _bad_bool(notation_sensitive, interpretation_checked):
        return _mk(subject, "invalid")
    if notation_sensitive and not interpretation_checked:
        return _mk(subject, "object_misinterpreted")
    return _mk(subject, "object_interpreted")


# A5 answer-only 界披露（受控枚举）
def check_bound_disclosure(subject: str, answer_only_evaluated: bool,
                           bound_disclosed: str) -> CsvVerdict:
    if not _is_bool(answer_only_evaluated) or _bad_enum(bound_disclosed):
        return _mk(subject, "invalid")
    if bound_disclosed == "partial":
        return _mk(subject, "invalid")
    if answer_only_evaluated and bound_disclosed == "no":
        return _mk(subject, "bound_undisclosed")
    return _mk(subject, "bound_disclosed")


# A6 聚合三能力分离
def check_ability_separation(subject: str, aggregate_accuracy_reported: bool,
                             three_abilities_separated: bool) -> CsvVerdict:
    if _bad_bool(aggregate_accuracy_reported, three_abilities_separated):
        return _mk(subject, "invalid")
    if aggregate_accuracy_reported and not three_abilities_separated:
        return _mk(subject, "abilities_collapsed")
    return _mk(subject, "three_abilities_separated")


# A7 跨族阈值泛化
def check_cross_family_threshold(subject: str, threshold_selected_same_family: bool,
                                 cross_family_tested: bool) -> CsvVerdict:
    if _bad_bool(threshold_selected_same_family, cross_family_tested):
        return _mk(subject, "invalid")
    if threshold_selected_same_family and not cross_family_tested:
        return _mk(subject, "threshold_overfit")
    return _mk(subject, "cross_family_threshold_tested")


_GOOD_CODES = frozenset({
    "CSV.CONDITION_PROVIDED", "CSV.FLIP_DETECTED", "CSV.THRESHOLD_AUDITED",
    "CSV.OBJECT_INTERPRETED", "CSV.BOUND_DISCLOSED",
    "CSV.THREE_ABILITIES_SEPARATED", "CSV.CROSS_FAMILY_THRESHOLD_TESTED",
})


def audit(subject: str, *, condition_provided: str = "yes", answer_only: bool = False,
          condition_changed: bool = False, verdict_flipped: bool = True,
          ranking_separates: bool = False, threshold_audited: bool = True,
          notation_sensitive: bool = False, interpretation_checked: bool = True,
          answer_only_evaluated: bool = False, bound_disclosed: str = "yes",
          aggregate_accuracy_reported: bool = False, three_abilities_separated: bool = True,
          threshold_selected_same_family: bool = False, cross_family_tested: bool = True) -> dict:
    checks = {
        "A1_condition": check_condition_information(subject, condition_provided, answer_only),
        "A2_flip": check_flip_detection(subject, condition_changed, verdict_flipped),
        "A3_threshold": check_threshold_behavior(subject, ranking_separates, threshold_audited),
        "A4_object": check_object_interpretation(subject, notation_sensitive, interpretation_checked),
        "A5_bound": check_bound_disclosure(subject, answer_only_evaluated, bound_disclosed),
        "A6_abilities": check_ability_separation(subject, aggregate_accuracy_reported, three_abilities_separated),
        "A7_cross_family": check_cross_family_threshold(subject, threshold_selected_same_family, cross_family_tested),
    }
    invalid = any(v.csv_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.csv_code not in _GOOD_CODES and v.csv_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CSV_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_answer_only_bound_detected": check_condition_information("sc1", "no", True).csv_code == "CSV.ANSWER_ONLY_BOUND",
        "A2_flip_missed_detected": check_flip_detection("sc2", True, False).csv_code == "CSV.FLIP_MISSED",
        "A3_threshold_unaudited_detected": check_threshold_behavior("sc3", True, False).csv_code == "CSV.THRESHOLD_UNAUDITED",
        "A4_object_misinterpreted_detected": check_object_interpretation("sc4", True, False).csv_code == "CSV.OBJECT_MISINTERPRETED",
        "A5_bound_undisclosed_detected": check_bound_disclosure("sc5", True, "no").csv_code == "CSV.BOUND_UNDISCLOSED",
        "A6_abilities_collapsed_detected": check_ability_separation("sc6", True, False).csv_code == "CSV.ABILITIES_COLLAPSED",
        "A7_threshold_overfit_detected": check_cross_family_threshold("sc7", True, False).csv_code == "CSV.THRESHOLD_OVERFIT",
        "A1_clean": check_condition_information("sc1c", "yes", True).csv_code == "CSV.CONDITION_PROVIDED",
        "A2_clean": check_flip_detection("sc2c", True, True).csv_code == "CSV.FLIP_DETECTED",
        "literal_enum_rejected": check_condition_information("sc8", "maybe", True).csv_code == "CSV.INVALID_INPUT",
        "int_as_bool_rejected": check_flip_detection("sc9", 1, True).csv_code == "CSV.INVALID_INPUT",
        "partial_rejected": check_bound_disclosure("sc10", True, "partial").csv_code == "CSV.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", condition_provided="no", answer_only=True,
                                    condition_changed=True, verdict_flipped=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CSV_PROBE_SCORED" if ok else "CSV_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
