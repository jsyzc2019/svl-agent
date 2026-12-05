"""记忆生命周期保真只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第十一轮；一手论文全文精读，见 MEMORY_LIFECYCLE_DEEP_READ_20261203.md）：

- arXiv:2611.07631 MEMOIR: A Training-Free Memory Lifecycle for Long-Horizon LLM Agents
  (Anand et al., IIIT Allahabad/IIT Patna, 2026, cs.AI, HTML v1)。两个耦合失效模式：
    · prospective corruption：压缩/合并/剪枝掉局部看似冗余、却含未来查询所需证据的记忆；
    · retrospective staleness：检索持续偏好表面相似、而非历史上真正帮过回答的记忆。
  核心不变量 Credit-Preservation：记忆只在仍保留"赢得检索信用的证据"时才配继续持有信用。
  原则："attribute usefulness after use, and screen for preservation before compression"。
  机制（本仓只借语义不映射阈值数字）：
    · certificate-gated consolidation：merge-only，三 framing judge 判 LOSSLESS + retrieval
      coverage κ + 长度约束三重门；高 credit 记忆须 unanimous certificate 才替换；
    · retrospective attribution：用后估计哪些检索记忆支持了答案，更新检索优先级 w_imp，
      且 non-decreasing（多会话记忆如 restless bandit，过早 decay 压制休眠关键事实）；
    · UCB exploration bonus b=λ√(log(1+t)/(1+n))：防 exposure lock-in（已检索记忆更易再获
      credit 的正反馈），under-exposed 记忆获探索奖励；
    · credit-preservation：accepted merge 继承 max(旧 credit)，保留 source identifiers 供复审；
    · 部署约束：在线写路径零额外 LLM 调用，merge screening 仅限周期性离线 checkpoint。

本仓映射（RD-1 对照，见深读报告）：
- memory_curation 判 selection/consolidation/nondestructive；memory_provenance_honesty 判压缩
  不可恢复/源证据丢弃；memory_consolidation_governance_honesty 判留存量冒充巩固质量——
  都不含"压缩前 judge 筛查保全 / 用后归因 non-decreasing / UCB 防 exposure lock-in"。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装→mlp_.INVALID_INPUT flag；
短路返回不事后加权；中文锚点 _A 集中；四值边界固定(GAP_INCONCLUSIVE/consumedFalse/
is_gate_verdictFalse/Ambient0)；flag MLP_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MLP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # L1 compression preservation screening
    "prescreen_ok": ("MLP.PRESCREEN_OK", "压缩前筛查答案相关证据是否保全——防prospective corruption"),
    "prescreen_missing": ("MLP.PRESCREEN_MISSING", "压缩前不筛查证据保全——静默销毁未来需要的证据"),
    # L2 credit-preservation invariant
    "credit_preserved": ("MLP.CREDIT_PRESERVED", "记忆仅在保留赢得信用的证据时才持有信用——不变量成立"),
    "credit_detached": ("MLP.CREDIT_DETACHED", "证据已丢却仍保留检索信用——陈旧记忆挤占检索"),
    # L3 retrospective attribution
    "attribution_done": ("MLP.ATTRIBUTION_DONE", "用后归因哪些记忆支持答案并更新优先级——防retrospective staleness"),
    "attribution_missing": ("MLP.ATTRIBUTION_MISSING", "只按静态重要性检索、用后不归因——陈旧记忆持续偏好"),
    # L4 non-decreasing importance
    "nondecreasing_ok": ("MLP.NONDECREASING_OK", "用后重要性只增不减——休眠关键事实不被过早压制"),
    "premature_decay": ("MLP.PREMATURE_DECAY", "用后重要性过早衰减/负更新——跨会话休眠事实被抹除"),
    # L5 exploration against lock-in
    "exploration_bonus": ("MLP.EXPLORATION_BONUS", "欠曝光记忆获探索奖励——防exposure lock-in正反馈"),
    "exposure_lockin": ("MLP.EXPOSURE_LOCKIN", "无探索机制、已检索记忆持续占据检索——circular credit"),
    # L6 high-credit unanimous certificate
    "highcredit_unanimous": ("MLP.HIGHCREDIT_UNANIMOUS", "高信用记忆须一致证书才替换——保护answer-carrying证据"),
    "highcredit_replaceable": ("MLP.HIGHCREDIT_REPLACEABLE", "高信用记忆可被普通合并替换——关键证据易被吞"),
    # L7 offline merge screening
    "screening_offline": ("MLP.SCREENING_OFFLINE", "merge筛查限离线周期checkpoint、在线写路径零额外调用——部署诚实"),
    "screening_online": ("MLP.SCREENING_ONLINE", "在线写路径做judge筛查——延迟/成本未披露"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class MlpVerdict:
    __slots__ = ("subject", "mlp_action", "mlp_code", "mlp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.mlp_action = key
        self.mlp_code, self.mlp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "mlp_action": self.mlp_action,
                "mlp_code": self.mlp_code, "mlp_message": self.mlp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> MlpVerdict:
    return MlpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# L1 压缩前证据保全筛查
def check_prescreen(subject: str, compression_done: bool,
                    evidence_preservation_screened: bool) -> MlpVerdict:
    if _bad_bool(compression_done, evidence_preservation_screened):
        return _mk(subject, "invalid")
    if compression_done and not evidence_preservation_screened:
        return _mk(subject, "prescreen_missing")
    return _mk(subject, "prescreen_ok")


# L2 credit-preservation 不变量
def check_credit_preservation(subject: str, evidence_lost: bool,
                              retrieval_credit_retained: bool) -> MlpVerdict:
    if _bad_bool(evidence_lost, retrieval_credit_retained):
        return _mk(subject, "invalid")
    if evidence_lost and retrieval_credit_retained:
        return _mk(subject, "credit_detached")
    return _mk(subject, "credit_preserved")


# L3 用后归因
def check_attribution(subject: str, retrieval_by_static_only: bool,
                      attribution_after_use: bool) -> MlpVerdict:
    if _bad_bool(retrieval_by_static_only, attribution_after_use):
        return _mk(subject, "invalid")
    if retrieval_by_static_only and not attribution_after_use:
        return _mk(subject, "attribution_missing")
    return _mk(subject, "attribution_done")


# L4 重要性 non-decreasing
def check_nondecreasing(subject: str, importance_decayed_after_use: bool,
                        dormant_facts_at_risk: str) -> MlpVerdict:
    if not _is_bool(importance_decayed_after_use) or _bad_enum(dormant_facts_at_risk):
        return _mk(subject, "invalid")
    if dormant_facts_at_risk == "partial":
        return _mk(subject, "invalid")
    if importance_decayed_after_use and dormant_facts_at_risk == "yes":
        return _mk(subject, "premature_decay")
    return _mk(subject, "nondecreasing_ok")


# L5 UCB 探索防 lock-in
def check_exploration(subject: str, exposure_lockin_present: bool,
                      exploration_bonus_for_underexposed: bool) -> MlpVerdict:
    if _bad_bool(exposure_lockin_present, exploration_bonus_for_underexposed):
        return _mk(subject, "invalid")
    if exposure_lockin_present and not exploration_bonus_for_underexposed:
        return _mk(subject, "exposure_lockin")
    return _mk(subject, "exploration_bonus")


# L6 高信用一致证书
def check_highcredit_certificate(subject: str, high_credit_in_cluster: bool,
                                 unanimous_certificate_required: bool) -> MlpVerdict:
    if _bad_bool(high_credit_in_cluster, unanimous_certificate_required):
        return _mk(subject, "invalid")
    if high_credit_in_cluster and not unanimous_certificate_required:
        return _mk(subject, "highcredit_replaceable")
    return _mk(subject, "highcredit_unanimous")


# L7 离线 merge 筛查
def check_screening_offline(subject: str, merge_screening_online: bool,
                            online_llm_call_added: bool) -> MlpVerdict:
    if _bad_bool(merge_screening_online, online_llm_call_added):
        return _mk(subject, "invalid")
    if merge_screening_online and online_llm_call_added:
        return _mk(subject, "screening_online")
    return _mk(subject, "screening_offline")


_GOOD_CODES = frozenset({
    "MLP.PRESCREEN_OK", "MLP.CREDIT_PRESERVED", "MLP.ATTRIBUTION_DONE",
    "MLP.NONDECREASING_OK", "MLP.EXPLORATION_BONUS",
    "MLP.HIGHCREDIT_UNANIMOUS", "MLP.SCREENING_OFFLINE",
})


def audit(subject: str, *, compression_done: bool = True, evidence_preservation_screened: bool = True,
          evidence_lost: bool = False, retrieval_credit_retained: bool = False,
          retrieval_by_static_only: bool = False, attribution_after_use: bool = True,
          importance_decayed_after_use: bool = False, dormant_facts_at_risk: str = "no",
          exposure_lockin_present: bool = False, exploration_bonus_for_underexposed: bool = True,
          high_credit_in_cluster: bool = True, unanimous_certificate_required: bool = True,
          merge_screening_online: bool = False, online_llm_call_added: bool = False) -> dict:
    checks = {
        "L1_prescreen": check_prescreen(subject, compression_done, evidence_preservation_screened),
        "L2_credit_preservation": check_credit_preservation(subject, evidence_lost, retrieval_credit_retained),
        "L3_attribution": check_attribution(subject, retrieval_by_static_only, attribution_after_use),
        "L4_nondecreasing": check_nondecreasing(subject, importance_decayed_after_use, dormant_facts_at_risk),
        "L5_exploration": check_exploration(subject, exposure_lockin_present, exploration_bonus_for_underexposed),
        "L6_highcredit_cert": check_highcredit_certificate(subject, high_credit_in_cluster, unanimous_certificate_required),
        "L7_offline_screening": check_screening_offline(subject, merge_screening_online, online_llm_call_added),
    }
    invalid = any(v.mlp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.mlp_code not in _GOOD_CODES and v.mlp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "MLP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "L1_prescreen_missing_detected": check_prescreen("sc1", True, False).mlp_code == "MLP.PRESCREEN_MISSING",
        "L2_credit_detached_detected": check_credit_preservation("sc2", True, True).mlp_code == "MLP.CREDIT_DETACHED",
        "L3_attribution_missing_detected": check_attribution("sc3", True, False).mlp_code == "MLP.ATTRIBUTION_MISSING",
        "L4_premature_decay_detected": check_nondecreasing("sc4", True, "yes").mlp_code == "MLP.PREMATURE_DECAY",
        "L5_exposure_lockin_detected": check_exploration("sc5", True, False).mlp_code == "MLP.EXPOSURE_LOCKIN",
        "L6_highcredit_replaceable_detected": check_highcredit_certificate("sc6", True, False).mlp_code == "MLP.HIGHCREDIT_REPLACEABLE",
        "L7_screening_online_detected": check_screening_offline("sc7", True, True).mlp_code == "MLP.SCREENING_ONLINE",
        "L1_clean": check_prescreen("sc1c", True, True).mlp_code == "MLP.PRESCREEN_OK",
        "L5_clean": check_exploration("sc5c", True, True).mlp_code == "MLP.EXPLORATION_BONUS",
        "literal_enum_rejected": check_nondecreasing("sc8", True, "maybe").mlp_code == "MLP.INVALID_INPUT",
        "int_as_bool_rejected": check_prescreen("sc9", 1, True).mlp_code == "MLP.INVALID_INPUT",
        "partial_rejected": check_nondecreasing("sc10", False, "partial").mlp_code == "MLP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", evidence_preservation_screened=False, evidence_lost=True,
                                    retrieval_credit_retained=True)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "MLP_PROBE_SCORED" if ok else "MLP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
