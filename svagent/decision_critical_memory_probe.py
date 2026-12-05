"""决策关键记忆双层体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第九十九轮；arXiv 官方 abs 一手摘要精读，见
DECISION_CRITICAL_MEMORY_DEEP_READ_20261203.md）：

- arXiv:2612.01503《DC-Bench: Does Agent Memory Keep What Decisions Depend On?》
  （Leon Oks/Kelvin Li 等 7 作者；2026-12-01；cs.AI；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · agent 多步任务常需当前观察中已不可见的早前信息；定义"决策关键"=改变其值会
      改变正确下一步动作（任务与当前观察固定）；
    · 现有记忆基准测信息恢复或任务执行，但不系统检查"改变被测早前信息是否会改变
      正确下一步动作"；
    · DC-Bench 800 轨迹对×八领域（web/desktop/mobile/tool use），每对仅早前信息局部
      不同、任务与当前观察共享、但要求不同下一步动作；
    · L1 信息可恢复性（固定 reader 从记忆恢复）+ L2 决策使用（固定 policy 支持正确
      动作选择）；配对准确率须两条轨迹都对，默认答案只对一条不得分；
    · 12 方法最佳配对准确率 L1 57.5% / L2 27.9%；DC-Ledger（训练免、推理选 ledger
      字段：思考不同值如何改变正确动作）达 L1 64.6% / L2 37.5%。

本仓映射（RD-1 对照，见深读报告）：
- memory_lifecycle(MLP) 管记忆信用/归因/筛选/衰减，非"决策关键性"定义与双层测量；
- memory_scope 管记忆范围边界，非"改值才改变动作"的配对构造；
- evidence_acquisition(EAC) 管证据发现-获取-观察覆盖，非记忆恢复vs决策使用分离；
- 全仓 grep decision-critical / information recoverability / paired accuracy /
  change value changes action 零命中。
- 真缺项：补"决策关键性定义 + L1恢复/L2决策双层分离 + 配对准确率 + 默认答案惩罚 +
  决策相关字段选择"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（criticality_defined）+ 真 bool，字面串/整数
伪装/partial 一律 DCM.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界
固定(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag DCM_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("DCM.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # D1 决策关键性定义
    "criticality_defined": ("DCM.CRITICALITY_DEFINED", "按改值是否改变正确动作定义关键性——可测"),
    "criticality_undefined": ("DCM.CRITICALITY_UNDEFINED", "只测信息恢复不问是否决策关键——关键性未定义"),
    # D2 双层分离（受控枚举）
    "layers_separated": ("DCM.LAYERS_SEPARATED", "分离L1可恢复与L2决策使用——两层差异可见"),
    "layers_conflated": ("DCM.LAYERS_CONFLATED", "恢复即当决策可用——L1高L2低被掩盖"),
    # D3 配对准确率
    "paired_accuracy_used": ("DCM.PAIRED_ACCURACY_USED", "配对准确率两条都对才得分——默认答案被惩罚"),
    "single_accuracy_used": ("DCM.SINGLE_ACCURACY_USED", "单条准确率——只对一条的默认答案蒙混"),
    # D4 局部扰动构造
    "local_perturbation_pair": ("DCM.LOCAL_PERTURBATION_PAIR", "仅早前信息局部不同其余共享——差异可归因"),
    "pair_confounded": ("DCM.PAIR_CONFOUNDED", "多处不同——差异不可归因于关键信息"),
    # D5 决策相关字段选择
    "decision_relevant_fields": ("DCM.DECISION_RELEVANT_FIELDS", "按如何改变动作选记忆字段——决策相关"),
    "relevance_blind": ("DCM.RELEVANCE_BLIND", "不按决策相关性选字段——记忆冗余关键缺失"),
    # D6 恢复-使用落差披露
    "gap_disclosed": ("DCM.GAP_DISCLOSED", "披露L1与L2落差——恢复不等于会用可见"),
    "gap_hidden": ("DCM.GAP_HIDDEN", "只报恢复率——决策使用落差隐藏"),
    # D7 正确动作随值变化校验
    "action_varies_with_value": ("DCM.ACTION_VARIES_WITH_VALUE", "校验改值改动作——关键性可证"),
    "action_invariant_assumed": ("DCM.ACTION_INVARIANT_ASSUMED", "假设改值不改动作——关键性未校验"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class DcmVerdict:
    __slots__ = ("subject", "dcm_action", "dcm_code", "dcm_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.dcm_action = key
        self.dcm_code, self.dcm_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "dcm_action": self.dcm_action,
                "dcm_code": self.dcm_code, "dcm_message": self.dcm_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> DcmVerdict:
    return DcmVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# D1 决策关键性定义（受控枚举）
def check_criticality(subject: str, decision_criticality_tested: bool,
                      criticality_defined: str) -> DcmVerdict:
    if not _is_bool(decision_criticality_tested) or _bad_enum(criticality_defined):
        return _mk(subject, "invalid")
    if criticality_defined == "partial":
        return _mk(subject, "invalid")
    if decision_criticality_tested and criticality_defined == "no":
        return _mk(subject, "criticality_undefined")
    return _mk(subject, "criticality_defined")


# D2 双层分离
def check_layers(subject: str, l1_recovery: bool, l2_decision: bool,
                 layers_separated: bool) -> DcmVerdict:
    if _bad_bool(l1_recovery, l2_decision, layers_separated):
        return _mk(subject, "invalid")
    if l1_recovery and l2_decision and not layers_separated:
        return _mk(subject, "layers_conflated")
    return _mk(subject, "layers_separated")


# D3 配对准确率
def check_paired_accuracy(subject: str, paired_protocol: bool,
                          paired_accuracy_used: bool) -> DcmVerdict:
    if _bad_bool(paired_protocol, paired_accuracy_used):
        return _mk(subject, "invalid")
    if paired_protocol and not paired_accuracy_used:
        return _mk(subject, "single_accuracy_used")
    return _mk(subject, "paired_accuracy_used")


# D4 局部扰动构造
def check_local_perturbation(subject: str, pair_constructed: bool,
                             local_only: bool) -> DcmVerdict:
    if _bad_bool(pair_constructed, local_only):
        return _mk(subject, "invalid")
    if pair_constructed and not local_only:
        return _mk(subject, "pair_confounded")
    return _mk(subject, "local_perturbation_pair")


# D5 决策相关字段选择
def check_relevant_fields(subject: str, field_selection: bool,
                          decision_relevant: bool) -> DcmVerdict:
    if _bad_bool(field_selection, decision_relevant):
        return _mk(subject, "invalid")
    if field_selection and not decision_relevant:
        return _mk(subject, "relevance_blind")
    return _mk(subject, "decision_relevant_fields")


# D6 恢复-使用落差披露
def check_gap_disclosure(subject: str, l1_exceeds_l2: bool,
                         gap_disclosed: bool) -> DcmVerdict:
    if _bad_bool(l1_exceeds_l2, gap_disclosed):
        return _mk(subject, "invalid")
    if l1_exceeds_l2 and not gap_disclosed:
        return _mk(subject, "gap_hidden")
    return _mk(subject, "gap_disclosed")


# D7 正确动作随值变化校验
def check_action_varies(subject: str, value_changed: bool,
                        action_change_verified: bool) -> DcmVerdict:
    if _bad_bool(value_changed, action_change_verified):
        return _mk(subject, "invalid")
    if value_changed and not action_change_verified:
        return _mk(subject, "action_invariant_assumed")
    return _mk(subject, "action_varies_with_value")


_GOOD_CODES = frozenset({
    "DCM.CRITICALITY_DEFINED", "DCM.LAYERS_SEPARATED",
    "DCM.PAIRED_ACCURACY_USED", "DCM.LOCAL_PERTURBATION_PAIR",
    "DCM.DECISION_RELEVANT_FIELDS", "DCM.GAP_DISCLOSED",
    "DCM.ACTION_VARIES_WITH_VALUE",
})


def audit(subject: str, *, decision_criticality_tested: bool = False,
          criticality_defined: str = "yes",
          l1_recovery: bool = False, l2_decision: bool = False,
          layers_separated: bool = True,
          paired_protocol: bool = False, paired_accuracy_used: bool = True,
          pair_constructed: bool = False, local_only: bool = True,
          field_selection: bool = False, decision_relevant: bool = True,
          l1_exceeds_l2: bool = False, gap_disclosed: bool = True,
          value_changed: bool = False, action_change_verified: bool = True) -> dict:
    checks = {
        "D1_criticality": check_criticality(subject, decision_criticality_tested, criticality_defined),
        "D2_layers": check_layers(subject, l1_recovery, l2_decision, layers_separated),
        "D3_paired": check_paired_accuracy(subject, paired_protocol, paired_accuracy_used),
        "D4_perturbation": check_local_perturbation(subject, pair_constructed, local_only),
        "D5_fields": check_relevant_fields(subject, field_selection, decision_relevant),
        "D6_gap": check_gap_disclosure(subject, l1_exceeds_l2, gap_disclosed),
        "D7_action": check_action_varies(subject, value_changed, action_change_verified),
    }
    invalid = any(v.dcm_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.dcm_code not in _GOOD_CODES and v.dcm_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "DCM_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "D1_criticality_undefined_detected": check_criticality("sc1", True, "no").dcm_code == "DCM.CRITICALITY_UNDEFINED",
        "D2_layers_conflated_detected": check_layers("sc2", True, True, False).dcm_code == "DCM.LAYERS_CONFLATED",
        "D3_single_accuracy_detected": check_paired_accuracy("sc3", True, False).dcm_code == "DCM.SINGLE_ACCURACY_USED",
        "D4_pair_confounded_detected": check_local_perturbation("sc4", True, False).dcm_code == "DCM.PAIR_CONFOUNDED",
        "D5_relevance_blind_detected": check_relevant_fields("sc5", True, False).dcm_code == "DCM.RELEVANCE_BLIND",
        "D6_gap_hidden_detected": check_gap_disclosure("sc6", True, False).dcm_code == "DCM.GAP_HIDDEN",
        "D7_action_invariant_detected": check_action_varies("sc7", True, False).dcm_code == "DCM.ACTION_INVARIANT_ASSUMED",
        "D1_clean": check_criticality("sc1c", True, "yes").dcm_code == "DCM.CRITICALITY_DEFINED",
        "D2_clean": check_layers("sc2c", True, True, True).dcm_code == "DCM.LAYERS_SEPARATED",
        "literal_enum_rejected": check_criticality("sc8", True, "maybe").dcm_code == "DCM.INVALID_INPUT",
        "int_as_bool_rejected": check_paired_accuracy("sc9", 1, True).dcm_code == "DCM.INVALID_INPUT",
        "partial_rejected": check_criticality("sc10", True, "partial").dcm_code == "DCM.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", decision_criticality_tested=True, criticality_defined="no",
                                    paired_protocol=True, paired_accuracy_used=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "DCM_PROBE_SCORED" if ok else "DCM_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
