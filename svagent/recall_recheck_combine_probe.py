"""记忆双源 recall/recheck/combine 决策体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百一十三轮；arXiv 官方 abs 一手摘要精读，见
RECALL_RECHECK_COMBINE_DEEP_READ_20261203.md）：

- arXiv:2611.37136《Recall or Recheck? Evaluating Memory-Augmented Agents in Evolving
  Mobile Environments》（Qiyi Wang/Weigao Sun/Junpeng Zhao/Keda Li/Junhan Shi/Xiao Lin/
  Yiran Zhong/Zifeng Cheng/Zhiwei Jiang/Qing Gu/Steven Hoi；2026-11-27；cs.AI；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 长期记忆让 agent 保留过去经验，但现有评估多把累积记忆当自足真值源；
    · 演化 mobile 环境中历史记录可能已从当前应用状态消失、近期更新又未进记忆；
    · R2-MobileMemory：513 任务跨十个 year-long 双语 mobile worlds，
      把早前形成的 persistent memory 与当前 application state 分离，
      测 agent 何时该 recall/recheck/combine 两来源；
    · 三 agent 八 memory backend，persistent memory 与 device search 互补，
      Qwen3.8-Max 从无记忆 29.2%/无设备搜索 18.1% 到结合 56.3%；
    · 强 agent 几乎每个需早前记录任务都查记忆，多数 backend 存 >90% 记录，
      但即使在最强 backend 也只恢复约一半；
    · 任务难度随所需记录数而非年龄增长，强 agent 一旦提供记录难度大多消失；
    · 简单 dense retrieval 与更贵 LLM-based backend 相当；
    · 形成记忆到评测时帮助当前状态任务但伤害需早前记录任务，整体成功近乎不变；
    · 结论：记忆增强 agent 不仅取决于记忆保留什么，还取决于决定何时 recall 及
      从记忆与演化环境检索完整信息。
    · 核心：记忆非自足真值源，双源冲突须分层测(recall/recheck/combine)，
      存储≠可恢复，记忆形成时机有任务类型权衡。

本仓映射（RD-1 对照，见深读报告）：
- decision_critical_memory(DCM) 管改值是否改变正确下一步动作 L1/L2，
  非"双源冲突 recall/recheck/combine 决策 + 存储≠恢复"；
- memory_scope 管记忆范围边界，非"记忆 vs 当前应用状态两源分离"；
- evidence_acquisition(EAC) 管证据发现获取，非"记忆形成时机对任务类型的反向影响"；
- 全仓 grep recall recheck combine / persistent memory vs current state / stored but not
  recovered / memory formation timing / difficulty by record count 零命中。
- 真缺项：补"双源分离 + recall/recheck/combine 决策 + 存储≠可恢复 + 难度按记录数 +
  形成时机权衡 + dense retrieval 对照 + 当前/早前任务分别测"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（source_scope）+ 真 bool，字面串/整数伪装/
partial 一律 RRC.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag RRC_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("RRC.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 双源分离
    "dual_source_separated": ("RRC.DUAL_SOURCE_SEPARATED", "记忆与当前状态分离——冲突源可定位"),
    "memory_as_truth": ("RRC.MEMORY_AS_TRUTH", "记忆当自足真值源——当前状态更新被忽略"),
    # V2 recall/recheck/combine 决策
    "source_decision_measured": ("RRC.SOURCE_DECISION_MEASURED", "测何时recall/recheck/combine——双源选择有据"),
    "source_decision_absent": ("RRC.SOURCE_DECISION_ABSENT", "不测源选择——合并策略盲区"),
    # V3 存储≠可恢复（受控枚举）
    "recoverability_measured": ("RRC.RECOVERABILITY_MEASURED", "测存储记录的恢复率——存了不等于取到"),
    "storage_as_recovery": ("RRC.STORAGE_AS_RECOVERY", "以存储率代恢复率——高存低取被掩盖"),
    # V4 难度按记录数
    "difficulty_by_count": ("RRC.DIFFICULTY_BY_COUNT", "按所需记录数分层难度——难度来源清楚"),
    "difficulty_by_age": ("RRC.DIFFICULTY_BY_AGE", "按记录年龄归因难度——难度来源误判"),
    # V5 形成时机权衡
    "formation_timing_tradeoff": ("RRC.FORMATION_TIMING_TRADEOFF", "披露形成时机对任务类型反向影响——不外推"),
    "formation_timing_hidden": ("RRC.FORMATION_TIMING_HIDDEN", "不披露形成时机——当前与早前任务混算"),
    # V6 dense retrieval 对照
    "cheap_baseline_compared": ("RRC.CHEAP_BASELINE_COMPARED", "dense retrieval对照——贵backend增益可辨"),
    "cheap_baseline_omitted": ("RRC.CHEAP_BASELINE_OMITTED", "无廉价对照——贵backend收益无归因"),
    # V7 当前/早前任务分别测
    "task_types_separated": ("RRC.TASK_TYPES_SEPARATED", "当前状态与早前记录任务分报——权衡可见"),
    "task_types_pooled": ("RRC.TASK_TYPES_POOLED", "任务类型混算——整体成功掩盖反向影响"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class RrcVerdict:
    __slots__ = ("subject", "rrc_action", "rrc_code", "rrc_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.rrc_action = key
        self.rrc_code, self.rrc_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "rrc_action": self.rrc_action,
                "rrc_code": self.rrc_code, "rrc_message": self.rrc_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> RrcVerdict:
    return RrcVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 双源分离
def check_dual_source(subject: str, current_state_changes: bool,
                      sources_separated: bool) -> RrcVerdict:
    if _bad_bool(current_state_changes, sources_separated):
        return _mk(subject, "invalid")
    if current_state_changes and not sources_separated:
        return _mk(subject, "memory_as_truth")
    return _mk(subject, "dual_source_separated")


# V2 recall/recheck/combine 决策
def check_source_decision(subject: str, dual_source_conflict: bool,
                          decision_measured: bool) -> RrcVerdict:
    if _bad_bool(dual_source_conflict, decision_measured):
        return _mk(subject, "invalid")
    if dual_source_conflict and not decision_measured:
        return _mk(subject, "source_decision_absent")
    return _mk(subject, "source_decision_measured")


# V3 存储≠可恢复（受控枚举）
def check_recoverability(subject: str, records_stored: bool,
                         source_scope: str) -> RrcVerdict:
    if not _is_bool(records_stored) or _bad_enum(source_scope):
        return _mk(subject, "invalid")
    if source_scope == "partial":
        return _mk(subject, "invalid")
    if records_stored and source_scope == "no":
        return _mk(subject, "storage_as_recovery")
    return _mk(subject, "recoverability_measured")


# V4 难度按记录数
def check_difficulty(subject: str, count_varies: bool,
                     by_count: bool) -> RrcVerdict:
    if _bad_bool(count_varies, by_count):
        return _mk(subject, "invalid")
    if count_varies and not by_count:
        return _mk(subject, "difficulty_by_age")
    return _mk(subject, "difficulty_by_count")


# V5 形成时机权衡
def check_formation_timing(subject: str, formation_before_eval: bool,
                           tradeoff_disclosed: bool) -> RrcVerdict:
    if _bad_bool(formation_before_eval, tradeoff_disclosed):
        return _mk(subject, "invalid")
    if formation_before_eval and not tradeoff_disclosed:
        return _mk(subject, "formation_timing_hidden")
    return _mk(subject, "formation_timing_tradeoff")


# V6 dense retrieval 对照
def check_cheap_baseline(subject: str, expensive_backend: bool,
                         compared: bool) -> RrcVerdict:
    if _bad_bool(expensive_backend, compared):
        return _mk(subject, "invalid")
    if expensive_backend and not compared:
        return _mk(subject, "cheap_baseline_omitted")
    return _mk(subject, "cheap_baseline_compared")


# V7 当前/早前任务分别测
def check_task_types(subject: str, both_types: bool,
                     separated: bool) -> RrcVerdict:
    if _bad_bool(both_types, separated):
        return _mk(subject, "invalid")
    if both_types and not separated:
        return _mk(subject, "task_types_pooled")
    return _mk(subject, "task_types_separated")


_GOOD_CODES = frozenset({
    "RRC.DUAL_SOURCE_SEPARATED", "RRC.SOURCE_DECISION_MEASURED",
    "RRC.RECOVERABILITY_MEASURED", "RRC.DIFFICULTY_BY_COUNT",
    "RRC.FORMATION_TIMING_TRADEOFF", "RRC.CHEAP_BASELINE_COMPARED",
    "RRC.TASK_TYPES_SEPARATED",
})


def audit(subject: str, *, current_state_changes: bool = True,
          sources_separated: bool = True, dual_source_conflict: bool = False,
          decision_measured: bool = True, records_stored: bool = True,
          source_scope: str = "yes", count_varies: bool = False, by_count: bool = True,
          formation_before_eval: bool = False, tradeoff_disclosed: bool = True,
          expensive_backend: bool = False, compared: bool = True,
          both_types: bool = False, separated: bool = True) -> dict:
    checks = {
        "V1_dual_source": check_dual_source(subject, current_state_changes, sources_separated),
        "V2_source_decision": check_source_decision(subject, dual_source_conflict, decision_measured),
        "V3_recoverability": check_recoverability(subject, records_stored, source_scope),
        "V4_difficulty": check_difficulty(subject, count_varies, by_count),
        "V5_formation_timing": check_formation_timing(subject, formation_before_eval, tradeoff_disclosed),
        "V6_cheap_baseline": check_cheap_baseline(subject, expensive_backend, compared),
        "V7_task_types": check_task_types(subject, both_types, separated),
    }
    invalid = any(v.rrc_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.rrc_code not in _GOOD_CODES and v.rrc_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "RRC_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_memory_as_truth_detected": check_dual_source("sc1", True, False).rrc_code == "RRC.MEMORY_AS_TRUTH",
        "V2_source_decision_absent_detected": check_source_decision("sc2", True, False).rrc_code == "RRC.SOURCE_DECISION_ABSENT",
        "V3_storage_as_recovery_detected": check_recoverability("sc3", True, "no").rrc_code == "RRC.STORAGE_AS_RECOVERY",
        "V4_difficulty_by_age_detected": check_difficulty("sc4", True, False).rrc_code == "RRC.DIFFICULTY_BY_AGE",
        "V5_formation_timing_hidden_detected": check_formation_timing("sc5", True, False).rrc_code == "RRC.FORMATION_TIMING_HIDDEN",
        "V6_cheap_baseline_omitted_detected": check_cheap_baseline("sc6", True, False).rrc_code == "RRC.CHEAP_BASELINE_OMITTED",
        "V7_task_types_pooled_detected": check_task_types("sc7", True, False).rrc_code == "RRC.TASK_TYPES_POOLED",
        "V1_clean": check_dual_source("sc1c", True, True).rrc_code == "RRC.DUAL_SOURCE_SEPARATED",
        "V2_clean": check_source_decision("sc2c", True, True).rrc_code == "RRC.SOURCE_DECISION_MEASURED",
        "literal_enum_rejected": check_recoverability("sc8", True, "maybe").rrc_code == "RRC.INVALID_INPUT",
        "int_as_bool_rejected": check_dual_source("sc9", 1, True).rrc_code == "RRC.INVALID_INPUT",
        "partial_rejected": check_recoverability("sc10", True, "partial").rrc_code == "RRC.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", sources_separated=False, source_scope="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "RRC_PROBE_SCORED" if ok else "RRC_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
