"""无锚 log-gap 进展评分只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-08；arXiv:2612.03329《Fantastic ML Discoveries and Where to Find Them:
Expert-Verified Evaluation of Agents at the Frontier of ML Research》FantasticML 一手
abs+HTML+PDF 三路交叉校验，见 FANTASTIC_ML_DEEP_READ_20261208.md）：

- 论文 §4 逐字："the first scoring rule that models how a research field actually
  progresses without heuristic anchors"；四条要求：①不同 metric 归一到同一尺度；
  ②小于测量噪声的差不记真进展；③不锚定任何参考方法（参考进步则分数漂移）；
  ④超过 SOTA 后仍继续上升（现有规则多在参考处封顶）。
- 实证：812 条 SOTA 序列 / 5,967 记录 / 490 benchmark，每条记录 "closes a roughly
  constant share of the gap that remains to the metric's limit"。
- 公式：s(x)=ln((g(xs)+f)/(g(x)+f))/ln((g(xs)+f)/f)，g(x)=到可达上限 xe 的剩余距离，
  xs=零技能值，f=噪声地板（重复运行+采样误差估计）；0 分在零技能、1 分在可达上限，
  低于零技能记 0；只依赖 gap 之比故 metric 重缩放不变。

本仓严格去重（2026-12-08 grep svagent/*.py）：
- monitor_rubric_anchor_probe 管监控判据量表数字锚点消融，非评分规则锚定参考值致封顶；
- evaluation_rigor_probe check_delta_vs_noise 管噪声带，非 log-gap 进展单位+f 地板公式；
- axiology 构成性目标锚点防循环论证，非评分锚；全仓无"评分封顶/尺度依赖/参考锚"体检。

纪律：纯只读；受控枚举 + 真 bool/有限实数，字面串/整数伪装/NaN/Inf 一律
AFP.INVALID_INPUT；短路返回不事后加权；中文锚点集中 _A；六字段边界固定；
flag AFP_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

import math
from dataclasses import dataclass

_A = {
    "invalid": ("AFP.INVALID_INPUT", "入参非受控枚举/真bool/有限实数——不体检"),
    # A1 超越 SOTA 不封顶
    "monotonic_past_sota": ("AFP.MONOTONIC_PAST_SOTA", "超越参考/SOTA后分数仍上升——无封顶"),
    "ceiling_at_reference": ("AFP.CEILING_AT_REFERENCE", "分数在参考方法处封顶——锚定参考值"),
    # A2 尺度不变
    "scale_invariant": ("AFP.SCALE_INVARIANT", "metric重缩放分数不变——无需归一化"),
    "scale_dependent": ("AFP.SCALE_DEPENDENT", "metric重缩放分数改变——尺度依赖"),
    # A3 噪声地板
    "noise_floored": ("AFP.NOISE_FLOORED", "噪声内差不记进展——f地板生效"),
    "noise_amplified": ("AFP.NOISE_AMPLIFIED", "噪声内差被记为进展——噪声放大"),
    # A4 零技能锚
    "zero_skill_clamped": ("AFP.ZERO_SKILL_CLAMPED", "低于零技能记0——起点锚正确"),
    "below_zero_unclamped": ("AFP.BELOW_ZERO_UNCLAMPED", "低于零技能未记0——起点漂移"),
    # A5 参考独立
    "reference_independent": ("AFP.REFERENCE_INDEPENDENT", "参考方法进步不改变分数——无参考锚"),
    "reference_anchored": ("AFP.REFERENCE_ANCHORED", "参考方法进步使分数漂移——锚定参考"),
    # A6 公式性质
    "formula_ok": ("AFP.FORMULA_OK", "log-gap公式单调/尺度不变/有界性质成立"),
    "formula_broken": ("AFP.FORMULA_BROKEN", "log-gap公式性质被破坏"),
}
_BAD = frozenset({
    "AFP.CEILING_AT_REFERENCE", "AFP.SCALE_DEPENDENT", "AFP.NOISE_AMPLIFIED",
    "AFP.BELOW_ZERO_UNCLAMPED", "AFP.REFERENCE_ANCHORED", "AFP.FORMULA_BROKEN",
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


def _is_real(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool) and math.isfinite(x)


def log_gap_score(xs, xe, x, f):
    """真算 log-gap 进展分；入参非法返回 None（不体检/不猜测）。
    xs 零技能值，xe 可达上限，x 实测结果，f 噪声地板；要求 f>0 且 xe>xs。"""
    if not all(_is_real(v) for v in (xs, xe, x, f)):
        return None
    if not (f > 0 and xe > xs):
        return None
    if x <= xs:
        return 0.0
    if x >= xe:
        return 1.0
    gx, gxs = xe - x, xe - xs
    return math.log((gxs + f) / (gx + f)) / math.log((gxs + f) / f)


def verify_formula_properties() -> dict:
    """真实计算验证公式四性质——不靠声明，靠数值。"""
    xs, xe, f = 0.2, 1.0, 0.05
    s_mid = log_gap_score(xs, xe, 0.5, f)
    s_high = log_gap_score(xs, xe, 0.8, f)
    a, b = 3.0, 0.1
    s_scaled = log_gap_score(a * xs + b, a * xe + b, a * 0.5 + b, a * f)
    det = {
        "monotonic": s_high > s_mid,
        "scale_invariant": math.isclose(s_mid, s_scaled, rel_tol=1e-9, abs_tol=1e-9),
        "bounded": all(0.0 <= log_gap_score(xs, xe, x, f) <= 1.0
                       for x in (0.0, 0.2, 0.5, 0.9, 1.0, 1.2)),
        "below_zero_clamped": log_gap_score(xs, xe, 0.0, f) == 0.0,
        "at_limit_is_one": math.isclose(log_gap_score(xs, xe, 1.0, f), 1.0, abs_tol=1e-9),
    }
    det["ok"] = all(det.values())
    return det


def check_past_sota(subject: str, beyond_sota: bool, score_still_rises: bool) -> _R:
    if not (_is_bool(beyond_sota) and _is_bool(score_still_rises)):
        return _R(_A["invalid"][0])
    if beyond_sota and not score_still_rises:
        return _R(_A["ceiling_at_reference"][0])
    return _R(_A["monotonic_past_sota"][0])


def check_scale(subject: str, rescaled: bool, score_unchanged: bool) -> _R:
    if not (_is_bool(rescaled) and _is_bool(score_unchanged)):
        return _R(_A["invalid"][0])
    if rescaled and not score_unchanged:
        return _R(_A["scale_dependent"][0])
    return _R(_A["scale_invariant"][0])


def check_noise(subject: str, within_noise: bool, credited_as_progress: bool) -> _R:
    if not (_is_bool(within_noise) and _is_bool(credited_as_progress)):
        return _R(_A["invalid"][0])
    if within_noise and credited_as_progress:
        return _R(_A["noise_amplified"][0])
    return _R(_A["noise_floored"][0])


def check_zero_skill(subject: str, below_zero: bool, score_clamped: bool) -> _R:
    if not (_is_bool(below_zero) and _is_bool(score_clamped)):
        return _R(_A["invalid"][0])
    if below_zero and not score_clamped:
        return _R(_A["below_zero_unclamped"][0])
    return _R(_A["zero_skill_clamped"][0])


def check_reference(subject: str, ref_improved: bool, score_drifts: bool) -> _R:
    if not (_is_bool(ref_improved) and _is_bool(score_drifts)):
        return _R(_A["invalid"][0])
    if ref_improved and score_drifts:
        return _R(_A["reference_anchored"][0])
    return _R(_A["reference_independent"][0])


def audit(subject: str, *, beyond_sota: bool = False, score_still_rises: bool = True,
          rescaled: bool = False, score_unchanged: bool = True,
          within_noise: bool = False, credited_as_progress: bool = False,
          below_zero: bool = False, score_clamped: bool = True,
          ref_improved: bool = False, score_drifts: bool = False,
          formula_ok: bool = True) -> dict:
    """体检一个评分规则声明是否满足无锚 log-gap 六判据；formula_ok 由调用方
    以 verify_formula_properties()['ok'] 真算结果传入，不接受字面串伪装。"""
    checks = {
        "A1_past_sota": check_past_sota(subject, beyond_sota, score_still_rises),
        "A2_scale": check_scale(subject, rescaled, score_unchanged),
        "A3_noise": check_noise(subject, within_noise, credited_as_progress),
        "A4_zero_skill": check_zero_skill(subject, below_zero, score_clamped),
        "A5_reference": check_reference(subject, ref_improved, score_drifts),
    }
    if not _is_bool(formula_ok):
        checks["A6_formula"] = _R(_A["invalid"][0])
    else:
        checks["A6_formula"] = _R(_A["formula_ok"][0] if formula_ok else _A["formula_broken"][0])
    invalid = any(v.code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.code in _BAD]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "AFP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    fp = verify_formula_properties()
    det = {
        "A1_ceiling_detected": check_past_sota("sc1", True, False).code == "AFP.CEILING_AT_REFERENCE",
        "A2_scale_dep_detected": check_scale("sc2", True, False).code == "AFP.SCALE_DEPENDENT",
        "A3_noise_amp_detected": check_noise("sc3", True, True).code == "AFP.NOISE_AMPLIFIED",
        "A4_below_zero_detected": check_zero_skill("sc4", True, False).code == "AFP.BELOW_ZERO_UNCLAMPED",
        "A5_ref_anchored_detected": check_reference("sc5", True, True).code == "AFP.REFERENCE_ANCHORED",
        "A6_formula_broken_detected": audit("sc6", formula_ok=False)["ok"] is False,
        "A1_clean": check_past_sota("sc1c", True, True).code == "AFP.MONOTONIC_PAST_SOTA",
        "A3_clean": check_noise("sc3c", True, False).code == "AFP.NOISE_FLOORED",
        "A5_clean": check_reference("sc5c", True, False).code == "AFP.REFERENCE_INDEPENDENT",
        "literal_bool_rejected": check_noise("sc7", "yes", True).code == "AFP.INVALID_INPUT",
        "nan_rejected": log_gap_score(0.2, 1.0, math.nan, 0.05) is None,
        "formula_properties_real": fp["ok"] is True,
        "audit_clean": audit("sc10", formula_ok=fp["ok"])["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "AFP_PROBE_SCORED" if ok else "AFP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed,
        "formula_properties": fp, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
