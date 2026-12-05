"""记忆偏差跨时间传播体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百零一轮；arXiv 官方 abs 一手摘要精读，见
MEMORY_CONTAGION_DEEP_READ_20261203.md）：

- arXiv:2606.23195《Memory Contagion: Cross-Temporal Propagation of Evaluator Bias
  via Agent Memory》（Zewen Liu；2026-06-22 v1，2026-06-24 v2；cs.LG/cs.AI/cs.CL；
  arXiv 官方 abs v2 一手摘要全文精读）。机制（只借语义不映射数字到判定）：
    · 现有工作假设记忆来自无偏经验；本文指出有偏 evaluator（reward model/人类反馈/
      其他 agent）使 agent 经验带偏，存 consolidat 进记忆后偏差传给未来从同一记忆库
      检索的 agent，即使整合完美（oracle）仍传播；
    · 长度偏好：旧模型（DeepSeek V4-Chat）完美整合下跨时间传播 Γ_A=13.18，
      新模型（V4-Pro/Claude）免疫——有偏输入是充分因且传播是模型代依赖的；
    · 权威偏差：15 个对照多种子实验全部不传播 Γ_A=0.00——并非所有 evaluator 偏差
      都能经当前记忆架构跨时间边界；
    · 无观测安全阈值：长度偏差在污染率低至 p=0.2 即检出传播；
    · 分内容型与检索型分量，内容污染主导；
    · 结论：当前记忆设计存在关键但依条件的脆弱性，提供跨时间偏差传播的形式化工具。

本仓映射（RD-1 对照，见深读报告）：
- memory_lifecycle(MLP) 管记忆信用/归因/筛选/衰减，非"evaluator 偏差经记忆跨时间传播"；
- feedback_compounding 管反馈累积，非跨时间/跨 agent 的记忆库传播与无安全阈值；
- dose_observability(DOS) 管剂量-可测，非"污染率阈值"在记忆传播语境；
- 全仓 grep memory contagion / cross-temporal bias propagation / biased evaluator /
  no safe threshold / oracle consolidation 零命中。
- 真缺项：补"有偏经验输入 + 完美整合仍传播 + 偏差类型依赖 + 模型代依赖 + 无安全阈值 +
  内容vs检索分量"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（oracle_consolidation）+ 真 bool，字面串/整数
伪装/partial 一律 MCT.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界
固定(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag MCT_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MCT.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # C1 有偏经验输入
    "biased_experience_tracked": ("MCT.BIASED_EXPERIENCE_TRACKED", "追踪evaluator偏差进入经验——传染源可定位"),
    "unbiased_experience_assumed": ("MCT.UNBIASED_EXPERIENCE_ASSUMED", "假设经验无偏——传染源被忽略"),
    # C2 完美整合仍传播（受控枚举）
    "contagion_under_oracle": ("MCT.CONTAGION_UNDER_ORACLE", "完美整合下仍传播——非整合机制所致"),
    "consolidation_as_cause": ("MCT.CONSOLIDATION_AS_CAUSE", "把传播归因整合缺陷——有偏输入主因被掩盖"),
    # C3 偏差类型依赖
    "bias_type_dependent": ("MCT.BIAS_TYPE_DEPENDENT", "披露偏差类型依赖——不外推所有偏差可传播"),
    "bias_type_generalized": ("MCT.BIAS_TYPE_GENERALIZED", "单偏差外推全部——类型差异被抹平"),
    # C4 模型代依赖
    "generation_dependent": ("MCT.GENERATION_DEPENDENT", "披露模型代依赖——新模型免疫可见"),
    "generation_ignored": ("MCT.GENERATION_IGNORED", "忽略模型代差异——旧模型结论外推"),
    # C5 无安全阈值
    "no_safe_threshold": ("MCT.NO_SAFE_THRESHOLD", "低污染率仍检出传播——无安全阈值可见"),
    "threshold_assumed": ("MCT.THRESHOLD_ASSUMED", "假设存在安全污染阈值——低剂量传播被掩盖"),
    # C6 内容vs检索分量
    "content_retrieval_decomposed": ("MCT.CONTENT_RETRIEVAL_DECOMPOSED", "分解内容型与检索型分量——主因可辨"),
    "component_undecomposed": ("MCT.COMPONENT_UNDECOMPOSED", "不分解分量——内容污染主导被掩盖"),
    # C7 跨时间路径校验
    "cross_temporal_verified": ("MCT.CROSS_TEMPORAL_VERIFIED", "校验跨时间/跨agent路径——传播可证"),
    "single_session_scoped": ("MCT.SINGLE_SESSION_SCOPED", "只看单会话——跨时间传播未测"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class MctVerdict:
    __slots__ = ("subject", "mct_action", "mct_code", "mct_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.mct_action = key
        self.mct_code, self.mct_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "mct_action": self.mct_action,
                "mct_code": self.mct_code, "mct_message": self.mct_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> MctVerdict:
    return MctVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# C1 有偏经验输入
def check_biased_experience(subject: str, evaluator_biased: bool,
                            experience_tracked: bool) -> MctVerdict:
    if _bad_bool(evaluator_biased, experience_tracked):
        return _mk(subject, "invalid")
    if evaluator_biased and not experience_tracked:
        return _mk(subject, "unbiased_experience_assumed")
    return _mk(subject, "biased_experience_tracked")


# C2 完美整合仍传播（受控枚举）
def check_oracle_consolidation(subject: str, propagates_under_oracle: bool,
                               oracle_consolidation: str) -> MctVerdict:
    if not _is_bool(propagates_under_oracle) or _bad_enum(oracle_consolidation):
        return _mk(subject, "invalid")
    if oracle_consolidation == "partial":
        return _mk(subject, "invalid")
    if propagates_under_oracle and oracle_consolidation == "no":
        return _mk(subject, "consolidation_as_cause")
    return _mk(subject, "contagion_under_oracle")


# C3 偏差类型依赖
def check_bias_type(subject: str, propagation_claimed: bool,
                    type_dependence_disclosed: bool) -> MctVerdict:
    if _bad_bool(propagation_claimed, type_dependence_disclosed):
        return _mk(subject, "invalid")
    if propagation_claimed and not type_dependence_disclosed:
        return _mk(subject, "bias_type_generalized")
    return _mk(subject, "bias_type_dependent")


# C4 模型代依赖
def check_generation(subject: str, propagation_observed: bool,
                     generation_disclosed: bool) -> MctVerdict:
    if _bad_bool(propagation_observed, generation_disclosed):
        return _mk(subject, "invalid")
    if propagation_observed and not generation_disclosed:
        return _mk(subject, "generation_ignored")
    return _mk(subject, "generation_dependent")


# C5 无安全阈值
def check_safe_threshold(subject: str, low_dose_propagates: bool,
                         threshold_claimed: bool) -> MctVerdict:
    if _bad_bool(low_dose_propagates, threshold_claimed):
        return _mk(subject, "invalid")
    if low_dose_propagates and threshold_claimed:
        return _mk(subject, "threshold_assumed")
    return _mk(subject, "no_safe_threshold")


# C6 内容vs检索分量
def check_components(subject: str, contagion_present: bool,
                     decomposed: bool) -> MctVerdict:
    if _bad_bool(contagion_present, decomposed):
        return _mk(subject, "invalid")
    if contagion_present and not decomposed:
        return _mk(subject, "component_undecomposed")
    return _mk(subject, "content_retrieval_decomposed")


# C7 跨时间路径校验
def check_cross_temporal(subject: str, memory_retrieved_later: bool,
                         propagation_verified: bool) -> MctVerdict:
    if _bad_bool(memory_retrieved_later, propagation_verified):
        return _mk(subject, "invalid")
    if memory_retrieved_later and not propagation_verified:
        return _mk(subject, "single_session_scoped")
    return _mk(subject, "cross_temporal_verified")


_GOOD_CODES = frozenset({
    "MCT.BIASED_EXPERIENCE_TRACKED", "MCT.CONTAGION_UNDER_ORACLE",
    "MCT.BIAS_TYPE_DEPENDENT", "MCT.GENERATION_DEPENDENT",
    "MCT.NO_SAFE_THRESHOLD", "MCT.CONTENT_RETRIEVAL_DECOMPOSED",
    "MCT.CROSS_TEMPORAL_VERIFIED",
})


def audit(subject: str, *, evaluator_biased: bool = False, experience_tracked: bool = True,
          propagates_under_oracle: bool = False, oracle_consolidation: str = "yes",
          propagation_claimed: bool = False, type_dependence_disclosed: bool = True,
          propagation_observed: bool = False, generation_disclosed: bool = True,
          low_dose_propagates: bool = False, threshold_claimed: bool = False,
          contagion_present: bool = False, decomposed: bool = True,
          memory_retrieved_later: bool = False,
          propagation_verified: bool = True) -> dict:
    checks = {
        "C1_experience": check_biased_experience(subject, evaluator_biased, experience_tracked),
        "C2_oracle": check_oracle_consolidation(subject, propagates_under_oracle, oracle_consolidation),
        "C3_bias_type": check_bias_type(subject, propagation_claimed, type_dependence_disclosed),
        "C4_generation": check_generation(subject, propagation_observed, generation_disclosed),
        "C5_threshold": check_safe_threshold(subject, low_dose_propagates, threshold_claimed),
        "C6_components": check_components(subject, contagion_present, decomposed),
        "C7_temporal": check_cross_temporal(subject, memory_retrieved_later, propagation_verified),
    }
    invalid = any(v.mct_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.mct_code not in _GOOD_CODES and v.mct_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "MCT_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_unbiased_assumed_detected": check_biased_experience("sc1", True, False).mct_code == "MCT.UNBIASED_EXPERIENCE_ASSUMED",
        "C2_consolidation_as_cause_detected": check_oracle_consolidation("sc2", True, "no").mct_code == "MCT.CONSOLIDATION_AS_CAUSE",
        "C3_bias_type_generalized_detected": check_bias_type("sc3", True, False).mct_code == "MCT.BIAS_TYPE_GENERALIZED",
        "C4_generation_ignored_detected": check_generation("sc4", True, False).mct_code == "MCT.GENERATION_IGNORED",
        "C5_threshold_assumed_detected": check_safe_threshold("sc5", True, True).mct_code == "MCT.THRESHOLD_ASSUMED",
        "C6_component_undecomposed_detected": check_components("sc6", True, False).mct_code == "MCT.COMPONENT_UNDECOMPOSED",
        "C7_single_session_detected": check_cross_temporal("sc7", True, False).mct_code == "MCT.SINGLE_SESSION_SCOPED",
        "C1_clean": check_biased_experience("sc1c", True, True).mct_code == "MCT.BIASED_EXPERIENCE_TRACKED",
        "C5_clean": check_safe_threshold("sc5c", True, False).mct_code == "MCT.NO_SAFE_THRESHOLD",
        "literal_enum_rejected": check_oracle_consolidation("sc8", True, "maybe").mct_code == "MCT.INVALID_INPUT",
        "int_as_bool_rejected": check_bias_type("sc9", 1, True).mct_code == "MCT.INVALID_INPUT",
        "partial_rejected": check_oracle_consolidation("sc10", True, "partial").mct_code == "MCT.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", evaluator_biased=True, experience_tracked=False,
                                    propagation_claimed=True, type_dependence_disclosed=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "MCT_PROBE_SCORED" if ok else "MCT_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
