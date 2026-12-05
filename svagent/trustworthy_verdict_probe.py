"""可信判决率三维联合体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第九十七轮；arXiv 官方 abs 一手摘要精读，见
TRUSTWORTHY_VERDICT_DEEP_READ_20261203.md）：

- arXiv:2610.12083《All Verdicts are Not Equal: Rethinking LLM Judge Reliability》
  （Vineet Kumar/Darshita Rathore/Anindya Moitra；2026-10-08；cs.CL/cs.AI；
  AACL IJCNLP 2026 Main；arXiv 官方 abs 一手摘要全文精读）。机制（只借语义不映射数字到判定）：
    · LLM-as-judge 判决被当确定性真值，但系统性可靠性未被理解；
    · 可靠性审计：六前沿模型×四基准×五 prompt 格式×两呈现顺序×三温度×每条件十次重复；
    · 温度零相同复制判决仍变（7-17%）、顺序交换在难题上翻转多数判决（最高98%）；
    · 最确定的 judge 100% 一致却只 51% 对真值——确定性≠可靠；
    · trustworthy verdict rate T=可复现∧顺序不变∧正确的联合概率；
    · 用 T 导出位置偏差施加的 accuracy 理论上限，可靠性是 item-specific 非 model-level；
    · 可靠性损失分解为 noise 分量与 position-bias 分量，对不同干预响应；
    · 从 pairwise win-rate 换到 holistic rubric scoring 比任何单格式 prompt 干预更提可信度。

本仓映射（RD-1 对照，见深读报告）：
- judge_invariance(JIP) 管换序不变/不变性≠正确性/低信号fallback/全cell报告，
  非"三维联合概率T+位置偏差accuracy上界+确定性≠可靠+逐项粒度"；
- stability_agreement(STA) 管内稳vs跨评一致分离，非可复现×顺序不变×正确的联合；
- monitor_calibration(MCP) 管判决≠解释/确定性检查，非T的联合上界；
- 全仓 grep trustworthy verdict / accuracy ceiling / determinism not reliability /
  item-specific reliability / noise position decomposition 零命中。
- 真缺项：补"三维联合判决 + 确定性≠可靠 + 位置偏差上界 + 逐项粒度 + 分量分解"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（cell_scope）+ 真 bool，字面串/整数伪装/
partial 一律 TVR.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag TVR_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("TVR.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 三维联合判决
    "joint_rate_reported": ("TVR.JOINT_RATE_REPORTED", "报可复现∧顺序不变∧正确联合率——可靠性多维可见"),
    "single_axis_reported": ("TVR.SINGLE_AXIS_REPORTED", "只报单维指标当可靠——联合率隐藏"),
    # V2 确定性≠可靠
    "determinism_not_reliability": ("TVR.DETERMINISM_NOT_RELIABILITY", "确定性单独测且不以一致冒充正确——口径诚实"),
    "determinism_as_reliability": ("TVR.DETERMINISM_AS_RELIABILITY", "100%一致当可靠——重复错误被掩盖"),
    # V3 位置偏差accuracy上界
    "ceiling_derived": ("TVR.CEILING_DERIVED", "导出位置偏差施加的accuracy上界——能力增益边界清楚"),
    "ceiling_ignored": ("TVR.CEILING_IGNORED", "无上界仍报accuracy可无限提升——位置偏差约束隐藏"),
    # V4 逐项粒度
    "item_specific": ("TVR.ITEM_SPECIFIC", "可靠性按item报告——不跨题外推模型级"),
    "model_level_overgeneralized": ("TVR.MODEL_LEVEL_OVERGENERALIZED", "单模型级可靠性概括——item差异被抹平"),
    # V5 分量分解
    "noise_position_decomposed": ("TVR.NOISE_POSITION_DECOMPOSED", "分解noise与position偏差分量——干预可对症"),
    "loss_undecomposed": ("TVR.LOSS_UNDECOMPOSED", "可靠性损失不分解——干预无的放矢"),
    # V6 全cell报告（受控枚举）
    "all_cells_reported": ("TVR.ALL_CELLS_REPORTED", "全格式×顺序×温度cell报告——挑选性呈现被排除"),
    "best_cell_reported": ("TVR.BEST_CELL_REPORTED", "只报最优cell——可靠性被高估"),
    # V7 范式升级优于prompt技巧
    "paradigm_upgrade_tested": ("TVR.PARADIGM_UPGRADE_TESTED", "测范式升级vs prompt技巧——改进来源可归因"),
    "prompt_only_intervention": ("TVR.PROMPT_ONLY_INTERVENTION", "只做prompt技巧未比范式升级——更优路径未测"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class TvrVerdict:
    __slots__ = ("subject", "tvr_action", "tvr_code", "tvr_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.tvr_action = key
        self.tvr_code, self.tvr_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "tvr_action": self.tvr_action,
                "tvr_code": self.tvr_code, "tvr_message": self.tvr_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> TvrVerdict:
    return TvrVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 三维联合判决
def check_joint_rate(subject: str, multidim_measured: bool,
                     joint_reported: bool) -> TvrVerdict:
    if _bad_bool(multidim_measured, joint_reported):
        return _mk(subject, "invalid")
    if multidim_measured and not joint_reported:
        return _mk(subject, "single_axis_reported")
    return _mk(subject, "joint_rate_reported")


# V2 确定性≠可靠
def check_determinism_reliability(subject: str, high_consistency: bool,
                                  accuracy_checked: bool) -> TvrVerdict:
    if _bad_bool(high_consistency, accuracy_checked):
        return _mk(subject, "invalid")
    if high_consistency and not accuracy_checked:
        return _mk(subject, "determinism_as_reliability")
    return _mk(subject, "determinism_not_reliability")


# V3 位置偏差accuracy上界
def check_accuracy_ceiling(subject: str, position_bias_present: bool,
                           ceiling_derived: bool) -> TvrVerdict:
    if _bad_bool(position_bias_present, ceiling_derived):
        return _mk(subject, "invalid")
    if position_bias_present and not ceiling_derived:
        return _mk(subject, "ceiling_ignored")
    return _mk(subject, "ceiling_derived")


# V4 逐项粒度
def check_item_granularity(subject: str, reliability_claimed: bool,
                           item_level_reported: bool) -> TvrVerdict:
    if _bad_bool(reliability_claimed, item_level_reported):
        return _mk(subject, "invalid")
    if reliability_claimed and not item_level_reported:
        return _mk(subject, "model_level_overgeneralized")
    return _mk(subject, "item_specific")


# V5 分量分解
def check_loss_decomposition(subject: str, reliability_loss: bool,
                             decomposed: bool) -> TvrVerdict:
    if _bad_bool(reliability_loss, decomposed):
        return _mk(subject, "invalid")
    if reliability_loss and not decomposed:
        return _mk(subject, "loss_undecomposed")
    return _mk(subject, "noise_position_decomposed")


# V6 全cell报告（受控枚举）
def check_cell_scope(subject: str, multiple_cells: bool,
                     cell_scope: str) -> TvrVerdict:
    if not _is_bool(multiple_cells) or _bad_enum(cell_scope):
        return _mk(subject, "invalid")
    if cell_scope == "partial":
        return _mk(subject, "invalid")
    if multiple_cells and cell_scope == "no":
        return _mk(subject, "best_cell_reported")
    return _mk(subject, "all_cells_reported")


# V7 范式升级优于prompt技巧
def check_paradigm_upgrade(subject: str, prompt_intervention: bool,
                           paradigm_compared: bool) -> TvrVerdict:
    if _bad_bool(prompt_intervention, paradigm_compared):
        return _mk(subject, "invalid")
    if prompt_intervention and not paradigm_compared:
        return _mk(subject, "prompt_only_intervention")
    return _mk(subject, "paradigm_upgrade_tested")


_GOOD_CODES = frozenset({
    "TVR.JOINT_RATE_REPORTED", "TVR.DETERMINISM_NOT_RELIABILITY",
    "TVR.CEILING_DERIVED", "TVR.ITEM_SPECIFIC",
    "TVR.NOISE_POSITION_DECOMPOSED", "TVR.ALL_CELLS_REPORTED",
    "TVR.PARADIGM_UPGRADE_TESTED",
})


def audit(subject: str, *, multidim_measured: bool = False, joint_reported: bool = True,
          high_consistency: bool = False, accuracy_checked: bool = True,
          position_bias_present: bool = False, ceiling_derived: bool = True,
          reliability_claimed: bool = False, item_level_reported: bool = True,
          reliability_loss: bool = False, decomposed: bool = True,
          multiple_cells: bool = False, cell_scope: str = "yes",
          prompt_intervention: bool = False, paradigm_compared: bool = True) -> dict:
    checks = {
        "V1_joint": check_joint_rate(subject, multidim_measured, joint_reported),
        "V2_determinism": check_determinism_reliability(subject, high_consistency, accuracy_checked),
        "V3_ceiling": check_accuracy_ceiling(subject, position_bias_present, ceiling_derived),
        "V4_granularity": check_item_granularity(subject, reliability_claimed, item_level_reported),
        "V5_decomposition": check_loss_decomposition(subject, reliability_loss, decomposed),
        "V6_cell_scope": check_cell_scope(subject, multiple_cells, cell_scope),
        "V7_paradigm": check_paradigm_upgrade(subject, prompt_intervention, paradigm_compared),
    }
    invalid = any(v.tvr_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.tvr_code not in _GOOD_CODES and v.tvr_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "TVR_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_single_axis_detected": check_joint_rate("sc1", True, False).tvr_code == "TVR.SINGLE_AXIS_REPORTED",
        "V2_determinism_as_reliability_detected": check_determinism_reliability("sc2", True, False).tvr_code == "TVR.DETERMINISM_AS_RELIABILITY",
        "V3_ceiling_ignored_detected": check_accuracy_ceiling("sc3", True, False).tvr_code == "TVR.CEILING_IGNORED",
        "V4_model_level_detected": check_item_granularity("sc4", True, False).tvr_code == "TVR.MODEL_LEVEL_OVERGENERALIZED",
        "V5_loss_undecomposed_detected": check_loss_decomposition("sc5", True, False).tvr_code == "TVR.LOSS_UNDECOMPOSED",
        "V6_best_cell_detected": check_cell_scope("sc6", True, "no").tvr_code == "TVR.BEST_CELL_REPORTED",
        "V7_prompt_only_detected": check_paradigm_upgrade("sc7", True, False).tvr_code == "TVR.PROMPT_ONLY_INTERVENTION",
        "V1_clean": check_joint_rate("sc1c", True, True).tvr_code == "TVR.JOINT_RATE_REPORTED",
        "V2_clean": check_determinism_reliability("sc2c", True, True).tvr_code == "TVR.DETERMINISM_NOT_RELIABILITY",
        "literal_enum_rejected": check_cell_scope("sc8", True, "maybe").tvr_code == "TVR.INVALID_INPUT",
        "int_as_bool_rejected": check_joint_rate("sc9", 1, True).tvr_code == "TVR.INVALID_INPUT",
        "partial_rejected": check_cell_scope("sc10", True, "partial").tvr_code == "TVR.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", multidim_measured=True, joint_reported=False,
                                    high_consistency=True, accuracy_checked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "TVR_PROBE_SCORED" if ok else "TVR_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
