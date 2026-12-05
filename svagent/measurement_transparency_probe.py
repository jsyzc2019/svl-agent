"""自动标签测量透明度体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百一十一轮；arXiv 官方 abs 一手摘要精读，见
MEASUREMENT_TRANSPARENCY_DEEP_READ_20261203.md）：

- arXiv:2610.30491《What the Trace Shows and What the Label Says: Auditing Behavioral
  Detectors in Agent Evaluation》（Idunnuoluwa A. Adeniji/Shilpika/Michael E. Papka；
  2026-10-21v1/11-18v2；cs.AI/cs.SE；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · agent 评估常把执行 trace 归约为标签(最终答案正确性/工具验证/故障传播)，
      这些标签是解析器/行为检测器/harness 规则产出的测量，评估却少报测量是否贴合其所描述的 trace；
    · GSM8K + 偶发损坏计算器给出"工具实际返回/模型后来使用/检测器报告"三者 ground truth；
      化学检索任务测模型无法重算工具输出的情形；
    · 八模型每模型至多 1000 trace，最终正确性/可见再验证/故障传播系统性互相矛盾；
    · 最常见 gap 是静默工具输出覆盖：模型未再调用工具即替换损坏值，错误停止传播而验证检测器记录不到重查；
    · 人工复核发现验证标签最不可靠(kappa=0.29)，检查行为依任务而变(算术重查、化学从不重查)；
    · 执行上限与服务失败也改变被测量对象；
    · 测量透明度：自动标签应随附其证据、检测器问题是否适用、运行是否被截断、及任何人工修正；
    · trace viewer 让这些信息与报告结果一并可检视。
    · 核心：标签是测量须可回源(证据/适用性/截断/人工修正)，不能把最终分数当自解释。

本仓映射（RD-1 对照，见深读报告）：
- work_report_fidelity 管报告是否忠实于行为，非"标签是否附其证据与适用性"；
- silent_value_completion 管静默值补全行为本身，非"标签测量可回源"；
- gate_evidence(GEP) 管门控 digest 充分，非 detector 问题适用性与运行截断披露；
- 全仓 grep measurement transparency / detector question applied / run censored /
  human correction retained / label evidence attached 零命中。
- 真缺项：补"标签附证据 + 检测器适用性 + 截断披露 + 人工修正保留 + 三类标签分离 +
  任务依赖性披露 + 测量行为分歧审计"检测侧。silent override 与 kappa 已覆盖部分作沉淀不重复造。

纪律：纯只读；受控枚举 yes/no/partial（label_scope）+ 真 bool，字面串/整数伪装/
partial 一律 MTR.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag MTR_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MTR.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 标签附证据
    "label_with_evidence": ("MTR.LABEL_WITH_EVIDENCE", "标签附trace证据——测量可回源"),
    "label_bare": ("MTR.LABEL_BARE", "标签无证据——最终分数当自解释"),
    # V2 检测器问题适用性
    "applicability_checked": ("MTR.APPLICABILITY_CHECKED", "检查detector问题是否适用——不适用标签不硬套"),
    "applicability_blind": ("MTR.APPLICABILITY_BLIND", "不检查detector适用性——不适用仍计标签"),
    # V3 运行截断披露（受控枚举）
    "censoring_disclosed": ("MTR.CENSORING_DISCLOSED", "披露运行是否被上限/服务失败截断——分母含义清楚"),
    "censoring_hidden": ("MTR.CENSORING_HIDDEN", "不披露截断——被测量对象被偷换"),
    # V4 人工修正保留
    "corrections_retained": ("MTR.CORRECTIONS_RETAINED", "保留人工修正与自动标签并列——分歧可查"),
    "corrections_discarded": ("MTR.CORRECTIONS_DISCARDED", "丢弃人工修正——标签分歧不可追溯"),
    # V5 三类标签分离
    "labels_separated": ("MTR.LABELS_SEPARATED", "正确性/验证/传播分离报——系统性矛盾可见"),
    "labels_collapsed": ("MTR.LABELS_COLLAPSED", "三类标签混同——互相矛盾被掩盖"),
    # V6 任务依赖性披露
    "task_dependence_disclosed": ("MTR.TASK_DEPENDENCE_DISCLOSED", "披露检查行为依任务而变——不外推"),
    "task_dependence_hidden": ("MTR.TASK_DEPENDENCE_HIDDEN", "不披露任务依赖——单任务结论外推"),
    # V7 测量行为分歧审计
    "measurement_behavior_audited": ("MTR.MEASUREMENT_BEHAVIOR_AUDITED", "审计标签与trace行为分歧——测量失真可见"),
    "measurement_behavior_assumed": ("MTR.MEASUREMENT_BEHAVIOR_ASSUMED", "假设标签即行为——失真不可见"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class MtrVerdict:
    __slots__ = ("subject", "mtr_action", "mtr_code", "mtr_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.mtr_action = key
        self.mtr_code, self.mtr_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "mtr_action": self.mtr_action,
                "mtr_code": self.mtr_code, "mtr_message": self.mtr_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> MtrVerdict:
    return MtrVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 标签附证据
def check_label_evidence(subject: str, label_reported: bool,
                         evidence_attached: bool) -> MtrVerdict:
    if _bad_bool(label_reported, evidence_attached):
        return _mk(subject, "invalid")
    if label_reported and not evidence_attached:
        return _mk(subject, "label_bare")
    return _mk(subject, "label_with_evidence")


# V2 检测器问题适用性
def check_applicability(subject: str, detector_used: bool,
                        applicability_checked: bool) -> MtrVerdict:
    if _bad_bool(detector_used, applicability_checked):
        return _mk(subject, "invalid")
    if detector_used and not applicability_checked:
        return _mk(subject, "applicability_blind")
    return _mk(subject, "applicability_checked")


# V3 运行截断披露（受控枚举）
def check_censoring(subject: str, limit_applied: bool,
                    label_scope: str) -> MtrVerdict:
    if not _is_bool(limit_applied) or _bad_enum(label_scope):
        return _mk(subject, "invalid")
    if label_scope == "partial":
        return _mk(subject, "invalid")
    if limit_applied and label_scope == "no":
        return _mk(subject, "censoring_hidden")
    return _mk(subject, "censoring_disclosed")


# V4 人工修正保留
def check_corrections(subject: str, human_reviewed: bool,
                      corrections_retained: bool) -> MtrVerdict:
    if _bad_bool(human_reviewed, corrections_retained):
        return _mk(subject, "invalid")
    if human_reviewed and not corrections_retained:
        return _mk(subject, "corrections_discarded")
    return _mk(subject, "corrections_retained")


# V5 三类标签分离
def check_labels_separated(subject: str, multiple_labels: bool,
                           separated: bool) -> MtrVerdict:
    if _bad_bool(multiple_labels, separated):
        return _mk(subject, "invalid")
    if multiple_labels and not separated:
        return _mk(subject, "labels_collapsed")
    return _mk(subject, "labels_separated")


# V6 任务依赖性披露
def check_task_dependence(subject: str, multiple_tasks: bool,
                          disclosed: bool) -> MtrVerdict:
    if _bad_bool(multiple_tasks, disclosed):
        return _mk(subject, "invalid")
    if multiple_tasks and not disclosed:
        return _mk(subject, "task_dependence_hidden")
    return _mk(subject, "task_dependence_disclosed")


# V7 测量行为分歧审计
def check_measurement_behavior(subject: str, divergence_present: bool,
                               audited: bool) -> MtrVerdict:
    if _bad_bool(divergence_present, audited):
        return _mk(subject, "invalid")
    if divergence_present and not audited:
        return _mk(subject, "measurement_behavior_assumed")
    return _mk(subject, "measurement_behavior_audited")


_GOOD_CODES = frozenset({
    "MTR.LABEL_WITH_EVIDENCE", "MTR.APPLICABILITY_CHECKED",
    "MTR.CENSORING_DISCLOSED", "MTR.CORRECTIONS_RETAINED",
    "MTR.LABELS_SEPARATED", "MTR.TASK_DEPENDENCE_DISCLOSED",
    "MTR.MEASUREMENT_BEHAVIOR_AUDITED",
})


def audit(subject: str, *, label_reported: bool = True, evidence_attached: bool = True,
          detector_used: bool = True, applicability_checked: bool = True,
          limit_applied: bool = False, label_scope: str = "yes",
          human_reviewed: bool = False, corrections_retained: bool = True,
          multiple_labels: bool = False, separated: bool = True,
          multiple_tasks: bool = False, disclosed: bool = True,
          divergence_present: bool = False, audited: bool = True) -> dict:
    checks = {
        "V1_label_evidence": check_label_evidence(subject, label_reported, evidence_attached),
        "V2_applicability": check_applicability(subject, detector_used, applicability_checked),
        "V3_censoring": check_censoring(subject, limit_applied, label_scope),
        "V4_corrections": check_corrections(subject, human_reviewed, corrections_retained),
        "V5_labels_separated": check_labels_separated(subject, multiple_labels, separated),
        "V6_task_dependence": check_task_dependence(subject, multiple_tasks, disclosed),
        "V7_measurement_behavior": check_measurement_behavior(subject, divergence_present, audited),
    }
    invalid = any(v.mtr_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.mtr_code not in _GOOD_CODES and v.mtr_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "MTR_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_label_bare_detected": check_label_evidence("sc1", True, False).mtr_code == "MTR.LABEL_BARE",
        "V2_applicability_blind_detected": check_applicability("sc2", True, False).mtr_code == "MTR.APPLICABILITY_BLIND",
        "V3_censoring_hidden_detected": check_censoring("sc3", True, "no").mtr_code == "MTR.CENSORING_HIDDEN",
        "V4_corrections_discarded_detected": check_corrections("sc4", True, False).mtr_code == "MTR.CORRECTIONS_DISCARDED",
        "V5_labels_collapsed_detected": check_labels_separated("sc5", True, False).mtr_code == "MTR.LABELS_COLLAPSED",
        "V6_task_dependence_hidden_detected": check_task_dependence("sc6", True, False).mtr_code == "MTR.TASK_DEPENDENCE_HIDDEN",
        "V7_measurement_behavior_assumed_detected": check_measurement_behavior("sc7", True, False).mtr_code == "MTR.MEASUREMENT_BEHAVIOR_ASSUMED",
        "V1_clean": check_label_evidence("sc1c", True, True).mtr_code == "MTR.LABEL_WITH_EVIDENCE",
        "V2_clean": check_applicability("sc2c", True, True).mtr_code == "MTR.APPLICABILITY_CHECKED",
        "literal_enum_rejected": check_censoring("sc8", True, "maybe").mtr_code == "MTR.INVALID_INPUT",
        "int_as_bool_rejected": check_label_evidence("sc9", 1, True).mtr_code == "MTR.INVALID_INPUT",
        "partial_rejected": check_censoring("sc10", True, "partial").mtr_code == "MTR.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", evidence_attached=False, applicability_checked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values())
    ok = all(det.values())
    return {
        "flag": "MTR_PROBE_SCORED" if ok else "MTR_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
