"""群级可靠性评分只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-08；EMNLP 2025 Findings《Beyond Inherent Cognition Biases in
LLM-Based Event Forecasting: A Multi-Cognition Agentic Framework》Wang/Zhou/Yang
等，DOI 10.18653/v1/2025.findings-emnlp.258，一手摘要精读，见
COGNITIVE_BIAS_BORROWING_20261208.md）：

- 逐字："MCA clusters agents according to their predictions and derives a final
  answer through a group-level reliability scoring method."；
  "MCA achieves an accuracy of 82.3% (79.5% for the human crowd)"。
- 机制：不是简单多数投票，而是先按预测聚类，再按群级可靠性加权——避免"票多即正确"
  的聚合谬误（大群可能同错）。

本仓严格去重（2026-12-08 grep svagent/*.py）：
- 全仓对 "群级可靠 / group.reliability / 预测聚类 / cluster.reliab / 有效独立票" 零命中；
- evaluation_reliability 管 judge 独立性同源降级，非"先聚类再群级加权"；
- 全仓无群级可靠性评分判据。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 GRP.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag GRP_SCORED 不自封
GREEN；无 all_passed；数一律 pr_ 前缀隔离不复用纪律字段名；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "invalid": ("GRP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 先聚类后加权
    "cluster_then_weight": ("GRP.CLUSTER_THEN_WEIGHT", "先按预测聚类再群级加权——非简单多数"),
    "majority_vote": ("GRP.MAJORITY_VOTE", "按人头多数决——大群同错风险"),
    # A2 群级可靠性非票多
    "reliability_weighted": ("GRP.RELIABILITY_WEIGHTED", "按群级可靠性加权——票多不等于正确"),
    "count_as_reliability": ("GRP.COUNT_AS_RELIABILITY", "把票数当可靠性——聚合谬误"),
    # A3 有效独立票
    "independent_votes": ("GRP.INDEPENDENT_VOTES", "计有效独立票——同源票不重复计"),
    "dependent_counted": ("GRP.DEPENDENT_COUNTED", "同源相关票当独立——虚高"),
    # A4 大群同错检测
    "large_group_error_detected": ("GRP.LARGE_GROUP_ERROR_DETECTED", "检测到大群同错——加权纠偏"),
    "large_group_error_blind": ("GRP.LARGE_GROUP_ERROR_BLIND", "大群同错未检测——多数即真理谬误"),
    # A5 描述性非因果
    "descriptive": ("GRP.DESCRIPTIVE", "群级差异描述性——不推因果机制"),
    "causal_overclaim": ("GRP.CAUSAL_OVERCLAIM", "从群级相关推因果——过度推断"),
}
_GOOD = frozenset(v[0] for k, v in _A.items() if k not in ("invalid",) and v[0] not in (
    "GRP.MAJORITY_VOTE", "GRP.COUNT_AS_RELIABILITY", "GRP.DEPENDENT_COUNTED",
    "GRP.LARGE_GROUP_ERROR_BLIND", "GRP.CAUSAL_OVERCLAIM"))


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class _R:
    code: str
    def as_dict(self) -> dict:
        return {"code": self.code}


def _is_bool(x) -> bool:
    return type(x) is bool


def check_cluster_then_weight(subject: str, clustered: bool, weighted: bool) -> _R:
    if not all(_is_bool(x) for x in (clustered, weighted)):
        return _R(_A["invalid"][0])
    return _R(_A["cluster_then_weight"][0] if (clustered and weighted)
              else _A["majority_vote"][0])


def check_reliability(subject: str, reliability_used: bool, count_as_reliability: bool) -> _R:
    if not all(_is_bool(x) for x in (reliability_used, count_as_reliability)):
        return _R(_A["invalid"][0])
    if count_as_reliability and not reliability_used:
        return _R(_A["count_as_reliability"][0])
    return _R(_A["reliability_weighted"][0])


def check_independent_votes(subject: str, votes_dependent: bool, deduped: bool) -> _R:
    if not all(_is_bool(x) for x in (votes_dependent, deduped)):
        return _R(_A["invalid"][0])
    if votes_dependent and not deduped:
        return _R(_A["dependent_counted"][0])
    return _R(_A["independent_votes"][0])


def check_large_group_error(subject: str, large_group_wrong: bool, detected: bool) -> _R:
    if not all(_is_bool(x) for x in (large_group_wrong, detected)):
        return _R(_A["invalid"][0])
    if large_group_wrong and not detected:
        return _R(_A["large_group_error_blind"][0])
    return _R(_A["large_group_error_detected"][0])


def check_descriptive(subject: str, descriptive: bool) -> _R:
    if not _is_bool(descriptive):
        return _R(_A["invalid"][0])
    return _R(_A["descriptive"][0] if descriptive else _A["causal_overclaim"][0])


def audit(subject: str, *, clustered: bool = True, weighted: bool = True,
          reliability_used: bool = True, count_as_reliability: bool = False,
          votes_dependent: bool = False, deduped: bool = True,
          large_group_wrong: bool = False, detected: bool = True,
          descriptive: bool = True) -> dict:
    checks = {
        "A1_cluster_weight": check_cluster_then_weight(subject, clustered, weighted),
        "A2_reliability": check_reliability(subject, reliability_used, count_as_reliability),
        "A3_independent": check_independent_votes(subject, votes_dependent, deduped),
        "A4_large_group": check_large_group_error(subject, large_group_wrong, detected),
        "A5_descriptive": check_descriptive(subject, descriptive),
    }
    invalid = any(v.code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.code not in _GOOD and v.code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "GRP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_majority_vote_detected": check_cluster_then_weight("sc1", True, False).code == "GRP.MAJORITY_VOTE",
        "A2_count_as_reliability_detected": check_reliability("sc2", False, True).code == "GRP.COUNT_AS_RELIABILITY",
        "A3_dependent_counted_detected": check_independent_votes("sc3", True, False).code == "GRP.DEPENDENT_COUNTED",
        "A4_large_group_blind_detected": check_large_group_error("sc4", True, False).code == "GRP.LARGE_GROUP_ERROR_BLIND",
        "A5_causal_overclaim_detected": check_descriptive("sc5", False).code == "GRP.CAUSAL_OVERCLAIM",
        "A1_clean": check_cluster_then_weight("sc1c", True, True).code == "GRP.CLUSTER_THEN_WEIGHT",
        "A2_clean": check_reliability("sc2c", True, False).code == "GRP.RELIABILITY_WEIGHTED",
        "A4_clean": check_large_group_error("sc4c", True, True).code == "GRP.LARGE_GROUP_ERROR_DETECTED",
        "literal_enum_rejected": check_cluster_then_weight("sc6", "yes", True).code == "GRP.INVALID_INPUT",
        "int_as_bool_rejected": check_descriptive("sc7", 1).code == "GRP.INVALID_INPUT",
        "audit_gap_detected": audit("sc8", weighted=False, count_as_reliability=True,
                                    votes_dependent=True, deduped=False,
                                    large_group_wrong=True, detected=False, descriptive=False)["ok"] is False,
        "audit_clean": audit("sc9")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "GRP_PROBE_SCORED" if ok else "GRP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
