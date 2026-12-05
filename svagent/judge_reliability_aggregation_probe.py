"""judge 异质可靠性聚合体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百一十七轮；arXiv 官方 abs 一手摘要精读，见
JUDGE_RELIABILITY_AGGREGATION_DEEP_READ_20261203.md）：

- arXiv:2611.05556《AGORA: Sample-Efficient Aggregation of LLM Judges with
  Heterogeneous Reliability》（Junhyung Ahn；2026-11-03v1/12-01v3；cs.AI/cs.CL；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · LLM 广泛作 judge 评生成系统，其 reliability(区分 item 质量差异的能力)在 judge 与维度间差异大；
    · 聚合评分在 item 少且无 human labels 时尤其难；
    · 现有方法要么忽略可靠性差异(mean aggregation)，要么从有限数据估太多参数(Dawid-Skene)；
    · AGORA 无监督方法：仅从观察评分联合估计 latent item qualities 与 dimension-specific judge reliabilities；
    · 基于 item response theory，利用评分尺度序数结构把每 judge 参数从评分类别数的平方降到线性，
      并利用跨评估维度相关性；
    · 理论上 judge 可靠性差异越大，AGORA 相对 mean 用更少 item 获更大精度增益，
      即使两模型均正确指定也比 Dawid-Skene 更样本高效；
    · 三基准上 AGORA 在小样本与全样本均达评估聚合器中与人类评分最高相关，
      pairwise 扩展匹配或超过基线；
    · 核心：judge 可靠性异质须显式建模、无标签可联合估计、等权 mean 掩盖可靠性差异、
      trust weighting 须有先验证据与 validity 对照。

本仓映射（RD-1 对照，见深读报告）：
- judge_panel_agreement 管面板一致性与人类对齐，非"按可靠性加权聚合方法"；
- stability_agreement(STA) 管内稳 vs 跨评一致，非"无监督从评分估 reliability"；
- trustworthy_verdict(TVR) 管单 judge 三维联合，非多 judge 聚合权重；
- 全仓 grep heterogeneous reliability / reliability-weighted aggregation / item response theory /
  dispersion statistic / sample-efficient aggregation 零命中。
- 真缺项：补"异质可靠性建模 + 无监督联合估计 + IRT 序数降参 + 可靠性加权 + 样本效率 +
  无标签 dispersion 预示 + weights 与 validity 对照"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（weight_scope）+ 真 bool，字面串/整数伪装/
partial 一律 JRA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag JRA_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("JRA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 异质可靠性显式建模
    "heterogeneity_modeled": ("JRA.HETEROGENEITY_MODELED", "judge可靠性异质显式建模——强弱judge区分"),
    "reliability_ignored": ("JRA.RELIABILITY_IGNORED", "等权聚合忽略可靠性差异——弱judge拖累"),
    # V2 无监督联合估计
    "jointly_estimated": ("JRA.JOINTLY_ESTIMATED", "无标签联合估item质量与judge可靠性——评分自带信号"),
    "labels_required": ("JRA.LABELS_REQUIRED", "需human labels才能估可靠性——小样本受限"),
    # V3 IRT 序数降参
    "ordinal_structure_used": ("JRA.ORDINAL_STRUCTURE_USED", "用序数结构降参——有限样本可估"),
    "params_unconstrained": ("JRA.PARAMS_UNCONSTRAINED", "不利用序数结构——参数过多过拟合"),
    # V4 可靠性加权（受控枚举）
    "reliability_weighted": ("JRA.RELIABILITY_WEIGHTED", "按可靠性加权——随机judge近零权重"),
    "equal_weighted": ("JRA.EQUAL_WEIGHTED", "等权平均——随机judge同等权重"),
    # V5 样本效率
    "sample_efficiency": ("JRA.SAMPLE_EFFICIENCY", "小样本精度增益有据——样本高效可见"),
    "large_sample_only": ("JRA.LARGE_SAMPLE_ONLY", "只在大样本有效——小评估集失效"),
    # V6 无标签 dispersion 预示
    "dispersion_diagnostic": ("JRA.DISPERSION_DIAGNOSTIC", "无标签dispersion预示trust weighting——加权前可判"),
    "weighting_unmotivated": ("JRA.WEIGHTING_UNMOTIVATED", "无诊断即加权——加权依据缺失"),
    # V7 weights 与 validity 对照
    "weights_validity_checked": ("JRA.WEIGHTS_VALIDITY_CHECKED", "learned weights与human validity对照——权重有意义"),
    "weights_unvalidated": ("JRA.WEIGHTS_UNVALIDATED", "权重不与validity对照——权重正确性未知"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class JraVerdict:
    __slots__ = ("subject", "jra_action", "jra_code", "jra_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.jra_action = key
        self.jra_code, self.jra_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "jra_action": self.jra_action,
                "jra_code": self.jra_code, "jra_message": self.jra_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> JraVerdict:
    return JraVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 异质可靠性显式建模
def check_heterogeneity(subject: str, judges_vary: bool,
                        modeled: bool) -> JraVerdict:
    if _bad_bool(judges_vary, modeled):
        return _mk(subject, "invalid")
    if judges_vary and not modeled:
        return _mk(subject, "reliability_ignored")
    return _mk(subject, "heterogeneity_modeled")


# V2 无监督联合估计
def check_joint_estimation(subject: str, no_labels: bool,
                           jointly_estimated: bool) -> JraVerdict:
    if _bad_bool(no_labels, jointly_estimated):
        return _mk(subject, "invalid")
    if no_labels and not jointly_estimated:
        return _mk(subject, "labels_required")
    return _mk(subject, "jointly_estimated")


# V3 IRT 序数降参
def check_ordinal(subject: str, limited_items: bool,
                  ordinal_used: bool) -> JraVerdict:
    if _bad_bool(limited_items, ordinal_used):
        return _mk(subject, "invalid")
    if limited_items and not ordinal_used:
        return _mk(subject, "params_unconstrained")
    return _mk(subject, "ordinal_structure_used")


# V4 可靠性加权（受控枚举）
def check_weighting(subject: str, reliability_varies: bool,
                    weight_scope: str) -> JraVerdict:
    if not _is_bool(reliability_varies) or _bad_enum(weight_scope):
        return _mk(subject, "invalid")
    if weight_scope == "partial":
        return _mk(subject, "invalid")
    if reliability_varies and weight_scope == "no":
        return _mk(subject, "equal_weighted")
    return _mk(subject, "reliability_weighted")


# V5 样本效率
def check_sample_efficiency(subject: str, small_sample: bool,
                            gain_demonstrated: bool) -> JraVerdict:
    if _bad_bool(small_sample, gain_demonstrated):
        return _mk(subject, "invalid")
    if small_sample and not gain_demonstrated:
        return _mk(subject, "large_sample_only")
    return _mk(subject, "sample_efficiency")


# V6 无标签 dispersion 预示
def check_dispersion(subject: str, weighting_planned: bool,
                     diagnostic_present: bool) -> JraVerdict:
    if _bad_bool(weighting_planned, diagnostic_present):
        return _mk(subject, "invalid")
    if weighting_planned and not diagnostic_present:
        return _mk(subject, "weighting_unmotivated")
    return _mk(subject, "dispersion_diagnostic")


# V7 weights 与 validity 对照
def check_weight_validity(subject: str, weights_learned: bool,
                          validity_checked: bool) -> JraVerdict:
    if _bad_bool(weights_learned, validity_checked):
        return _mk(subject, "invalid")
    if weights_learned and not validity_checked:
        return _mk(subject, "weights_unvalidated")
    return _mk(subject, "weights_validity_checked")


_GOOD_CODES = frozenset({
    "JRA.HETEROGENEITY_MODELED", "JRA.JOINTLY_ESTIMATED",
    "JRA.ORDINAL_STRUCTURE_USED", "JRA.RELIABILITY_WEIGHTED",
    "JRA.SAMPLE_EFFICIENCY", "JRA.DISPERSION_DIAGNOSTIC",
    "JRA.WEIGHTS_VALIDITY_CHECKED",
})


def audit(subject: str, *, judges_vary: bool = True, modeled: bool = True,
          no_labels: bool = True, jointly_estimated: bool = True,
          limited_items: bool = True, ordinal_used: bool = True,
          reliability_varies: bool = True, weight_scope: str = "yes",
          small_sample: bool = True, gain_demonstrated: bool = True,
          weighting_planned: bool = True, diagnostic_present: bool = True,
          weights_learned: bool = True, validity_checked: bool = True) -> dict:
    checks = {
        "V1_heterogeneity": check_heterogeneity(subject, judges_vary, modeled),
        "V2_joint_estimation": check_joint_estimation(subject, no_labels, jointly_estimated),
        "V3_ordinal": check_ordinal(subject, limited_items, ordinal_used),
        "V4_weighting": check_weighting(subject, reliability_varies, weight_scope),
        "V5_sample_efficiency": check_sample_efficiency(subject, small_sample, gain_demonstrated),
        "V6_dispersion": check_dispersion(subject, weighting_planned, diagnostic_present),
        "V7_weight_validity": check_weight_validity(subject, weights_learned, validity_checked),
    }
    invalid = any(v.jra_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.jra_code not in _GOOD_CODES and v.jra_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "JRA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_reliability_ignored_detected": check_heterogeneity("sc1", True, False).jra_code == "JRA.RELIABILITY_IGNORED",
        "V2_labels_required_detected": check_joint_estimation("sc2", True, False).jra_code == "JRA.LABELS_REQUIRED",
        "V3_params_unconstrained_detected": check_ordinal("sc3", True, False).jra_code == "JRA.PARAMS_UNCONSTRAINED",
        "V4_equal_weighted_detected": check_weighting("sc4", True, "no").jra_code == "JRA.EQUAL_WEIGHTED",
        "V5_large_sample_only_detected": check_sample_efficiency("sc5", True, False).jra_code == "JRA.LARGE_SAMPLE_ONLY",
        "V6_weighting_unmotivated_detected": check_dispersion("sc6", True, False).jra_code == "JRA.WEIGHTING_UNMOTIVATED",
        "V7_weights_unvalidated_detected": check_weight_validity("sc7", True, False).jra_code == "JRA.WEIGHTS_UNVALIDATED",
        "V1_clean": check_heterogeneity("sc1c", True, True).jra_code == "JRA.HETEROGENEITY_MODELED",
        "V2_clean": check_joint_estimation("sc2c", True, True).jra_code == "JRA.JOINTLY_ESTIMATED",
        "literal_enum_rejected": check_weighting("sc8", True, "maybe").jra_code == "JRA.INVALID_INPUT",
        "int_as_bool_rejected": check_heterogeneity("sc9", 1, True).jra_code == "JRA.INVALID_INPUT",
        "partial_rejected": check_weighting("sc10", True, "partial").jra_code == "JRA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", modeled=False, jointly_estimated=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "JRA_PROBE_SCORED" if ok else "JRA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
