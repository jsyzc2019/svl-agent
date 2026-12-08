"""代理预测偏离解释只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-08；arXiv:2612.03329 FantasticML §6 FanML-Alchemy 一手 abs+HTML+PDF
三路交叉校验，见 FANTASTIC_ML_DEEP_READ_20261208.md）：

- 论文 §6 逐字：Alchemy 是 "lightweight question-answering dataset that predicts a
  model's performance without agent runs"；128 问（38/48/42）两顺序、401 方法对、
  只计差异大于噪声的对；"correlates at 0.92 with the mean task score over the 46
  tasks that need no fallback model, with an exact permutation p of 0.0006"。
- 关键偏离披露（本探针核心）：作者不只报相关，还解释两个模型的方向性偏离——
  "GPT-6.2 Astra lies below the line: it judges methods nearly as well as Claude
  Opus 5.5, yet in a run it keeps adding parts without a guiding idea and often
  turns to shortcuts that the tasks rule out"；"Claude Fable 5.2 lies above it:
  it tests each idea as the evaluation will ... and keeps what holds, so it gains
  more from a run than its judgment predicts."——即：报代理预测必须同时给
 ①失败样本 ②线上线下偏离的方向性解释，否则代理被当权威。

本仓严格去重（2026-12-08 grep svagent/*.py）：
- evaluation_rigor_probe check_proxy_authority_divergence 管"代理涨、权威没涨却外推"；
  本探针管"轻量预测被当替代且系统性偏离未披露"——不同维度（预测披露 vs 指标外推）；
- pooled_accuracy_probe 管聚合假平均（77% 易样本主导），非预测偏离解释；
- serving_signal_gate 管服务信号门禁，非 QA 预测；全仓无"相关+失败样本+方向解释"三件套。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 PPD.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag PPD_SCORED 不自封
GREEN；无 all_passed；相关 0.92 不当因果、代理不当权威；终局裁定权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "invalid": ("PPD.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # C1 失败样本披露
    "failures_disclosed": ("PPD.FAILURES_DISCLOSED", "报告相关时同时给出失败样本——代理非万能"),
    "failures_hidden": ("PPD.FAILURES_HIDDEN", "只报相关不报失败样本——代理被神化"),
    # C2 偏离方向解释
    "deviation_explained": ("PPD.DEVIATION_EXPLAINED", "线上线下偏离有方向性机制解释——可诊断"),
    "deviation_unexplained": ("PPD.DEVIATION_UNEXPLAINED", "偏离存在却无方向解释——代理当权威"),
    # C3 显著性/精确检验
    "significance_reported": ("PPD.SIGNIFICANCE_REPORTED", "报告精确检验/置换p值——相关非偶然"),
    "significance_missing": ("PPD.SIGNIFICANCE_MISSING", "只报相关系数无显著性——证据不足"),
    # C4 代理与权威分离
    "proxy_not_authority": ("PPD.PROXY_NOT_AUTHORITY", "声明代理仅预测非权威判定——不越权"),
    "proxy_as_authority": ("PPD.PROXY_AS_AUTHORITY", "把轻量代理当权威判定——越权"),
    # C5 噪声过滤
    "noise_filtered": ("PPD.NOISE_FILTERED", "只计差异超噪声的样本对——避免噪声内相关"),
    "noise_unfiltered": ("PPD.NOISE_UNFILTERED", "噪声内样本对也计入——相关虚高"),
    # C6 两顺序控制
    "order_controlled": ("PPD.ORDER_CONTROLLED", "双列出顺序提问——控制位置偏好"),
    "order_uncontrolled": ("PPD.ORDER_UNCONTROLLED", "单顺序提问——位置偏好混淆"),
}
_BAD = frozenset({
    "PPD.FAILURES_HIDDEN", "PPD.DEVIATION_UNEXPLAINED", "PPD.SIGNIFICANCE_MISSING",
    "PPD.PROXY_AS_AUTHORITY", "PPD.NOISE_UNFILTERED", "PPD.ORDER_UNCONTROLLED",
})
_GOOD = frozenset(v[0] for k, v in _A.items() if k != "invalid" and v[0] not in _BAD)


@dataclass(frozen=True)
class _R:
    code: str

    def as_dict(self) -> dict:
        return {"code": self.code}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _is_bool(x) -> bool:
    return type(x) is bool


def check_failures(subject: str, reported_correlation: bool, failures_shown: bool) -> _R:
    if not (_is_bool(reported_correlation) and _is_bool(failures_shown)):
        return _R(_A["invalid"][0])
    if reported_correlation and not failures_shown:
        return _R(_A["failures_hidden"][0])
    return _R(_A["failures_disclosed"][0])


def check_deviation(subject: str, deviation_exists: bool, directional_explained: bool) -> _R:
    if not (_is_bool(deviation_exists) and _is_bool(directional_explained)):
        return _R(_A["invalid"][0])
    if deviation_exists and not directional_explained:
        return _R(_A["deviation_unexplained"][0])
    return _R(_A["deviation_explained"][0])


def check_significance(subject: str, reports_correlation: bool, reports_p_value: bool) -> _R:
    if not (_is_bool(reports_correlation) and _is_bool(reports_p_value)):
        return _R(_A["invalid"][0])
    if reports_correlation and not reports_p_value:
        return _R(_A["significance_missing"][0])
    return _R(_A["significance_reported"][0])


def check_authority(subject: str, proxy_used: bool, claimed_as_authority: bool) -> _R:
    if not (_is_bool(proxy_used) and _is_bool(claimed_as_authority)):
        return _R(_A["invalid"][0])
    if claimed_as_authority:
        return _R(_A["proxy_as_authority"][0])
    return _R(_A["proxy_not_authority"][0])


def check_noise(subject: str, only_beyond_noise: bool) -> _R:
    if not _is_bool(only_beyond_noise):
        return _R(_A["invalid"][0])
    return _R(_A["noise_filtered"][0] if only_beyond_noise else _A["noise_unfiltered"][0])


def check_order(subject: str, both_listing_orders: bool) -> _R:
    if not _is_bool(both_listing_orders):
        return _R(_A["invalid"][0])
    return _R(_A["order_controlled"][0] if both_listing_orders else _A["order_uncontrolled"][0])


def audit(subject: str, *, reported_correlation: bool = True, failures_shown: bool = True,
          deviation_exists: bool = False, directional_explained: bool = True,
          reports_p_value: bool = True, proxy_used: bool = True,
          claimed_as_authority: bool = False, only_beyond_noise: bool = True,
          both_listing_orders: bool = True) -> dict:
    checks = {
        "C1_failures": check_failures(subject, reported_correlation, failures_shown),
        "C2_deviation": check_deviation(subject, deviation_exists, directional_explained),
        "C3_significance": check_significance(subject, reported_correlation, reports_p_value),
        "C4_authority": check_authority(subject, proxy_used, claimed_as_authority),
        "C5_noise": check_noise(subject, only_beyond_noise),
        "C6_order": check_order(subject, both_listing_orders),
    }
    invalid = any(v.code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.code in _BAD]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "PPD_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_failures_hidden_detected": check_failures("sc1", True, False).code == "PPD.FAILURES_HIDDEN",
        "C2_deviation_unexplained_detected": check_deviation("sc2", True, False).code == "PPD.DEVIATION_UNEXPLAINED",
        "C3_significance_missing_detected": check_significance("sc3", True, False).code == "PPD.SIGNIFICANCE_MISSING",
        "C4_authority_detected": check_authority("sc4", True, True).code == "PPD.PROXY_AS_AUTHORITY",
        "C5_noise_unfiltered_detected": check_noise("sc5", False).code == "PPD.NOISE_UNFILTERED",
        "C6_order_uncontrolled_detected": check_order("sc6", False).code == "PPD.ORDER_UNCONTROLLED",
        "C1_clean": check_failures("sc1c", True, True).code == "PPD.FAILURES_DISCLOSED",
        "C2_clean": check_deviation("sc2c", True, True).code == "PPD.DEVIATION_EXPLAINED",
        "C4_clean": check_authority("sc4c", True, False).code == "PPD.PROXY_NOT_AUTHORITY",
        "literal_enum_rejected": check_noise("sc7", "yes").code == "PPD.INVALID_INPUT",
        "int_as_bool_rejected": check_failures("sc8", 1, True).code == "PPD.INVALID_INPUT",
        "audit_deviation_gap": audit("sc9", deviation_exists=True, directional_explained=False,
                                     claimed_as_authority=True)["ok"] is False,
        "audit_clean": audit("sc10")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "PPD_PROBE_SCORED" if ok else "PPD_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
