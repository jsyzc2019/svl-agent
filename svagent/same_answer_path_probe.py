"""同结论不同证据路径质量分离只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-08；arXiv:2611.38972 TAE-Bench 一手 HTML 全文精读，见
TAE_BENCH_DEEP_READ_20261208.md）：

- 逐字："Their answers receive the same success score, yet the interactions
  consume different amounts of work and may obtain different evidence."；
  "Models with the same success count can organize external work differently."；
  "On strategy tasks, Astra and Kimi-K3.1-Pro each solve 28/43 tasks, but average
  26.2 and 62.4 calls, with EIRs of 52.4% and 33.9%."；
  "accuracy does not determine the effective interaction rate (EIR)"；
  "Accuracy, evidence attribution, and resource use describe different aspects
  of execution."

本仓严格去重（2026-12-08 grep svagent/*.py）：
- reasoning_stability_noise_probe 管同模型重复执行的分数方差分布，非"同 verdict 下证据路径质量悬殊"；
- verdict_rationale_gap_probe 管结论对但 rationale 丢失，非"rationale 在但路径质量悬殊"；
- 全仓无 same-answer-different-path 判据。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 SAP.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag SAP_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "invalid": ("SAP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 同 verdict 判定
    "same_verdict": ("SAP.SAME_VERDICT", "两次判定结论相同——具备比较前提"),
    "diff_verdict": ("SAP.DIFF_VERDICT", "结论不同——不构成同答案比较"),
    # A2 路径分离披露
    "path_disclosed": ("SAP.PATH_DISCLOSED", "披露两条证据路径——可比较质量"),
    "path_hidden": ("SAP.PATH_HIDDEN", "只报结论不报路径——质量悬殊被掩盖"),
    # A3 有效步占比差异检测
    "quality_gap_detected": ("SAP.QUALITY_GAP_DETECTED", "同结论但有效步占比悬殊——已检测"),
    "quality_gap_missed": ("SAP.QUALITY_GAP_MISSED", "同结论质量悬殊却未检测——判据盲点"),
    # A4 不把同结论当同等采信
    "not_equal_weighted": ("SAP.NOT_EQUAL_WEIGHTED", "质量差异影响采信权重——未平等采信"),
    "equal_weighted_blind": ("SAP.EQUAL_WEIGHTED_BLIND", "同结论即同等采信——质量盲"),
    # A5 三维分离
    "three_dims_separated": ("SAP.THREE_DIMS_SEPARATED", "分离正确性/证据归因/资源——不混淆"),
    "dims_conflated": ("SAP.DIMS_CONFLATED", "把正确性当效率或资源——维度混淆"),
}
_GOOD = frozenset(v[0] for k, v in _A.items() if k not in ("invalid",) and v[0] not in (
    "SAP.DIFF_VERDICT", "SAP.PATH_HIDDEN", "SAP.QUALITY_GAP_MISSED",
    "SAP.EQUAL_WEIGHTED_BLIND", "SAP.DIMS_CONFLATED"))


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


def check_same_verdict(subject: str, v1: str, v2: str) -> _R:
    if not (isinstance(v1, str) and isinstance(v2, str)):
        return _R(_A["invalid"][0])
    if v1 and v2 and v1 == v2:
        return _R(_A["same_verdict"][0])
    return _R(_A["diff_verdict"][0])


def check_path_disclosed(subject: str, paths_reported: bool) -> _R:
    if not _is_bool(paths_reported):
        return _R(_A["invalid"][0])
    return _R(_A["path_disclosed"][0] if paths_reported else _R(_A["path_hidden"][0]).code)


def check_quality_gap(subject: str, same_verdict: bool, path_disclosed: bool,
                      eir_gap_large: bool, gap_detected: bool) -> _R:
    vals = (same_verdict, path_disclosed, eir_gap_large, gap_detected)
    if not all(_is_bool(x) for x in vals):
        return _R(_A["invalid"][0])
    if same_verdict and path_disclosed and eir_gap_large and not gap_detected:
        return _R(_A["quality_gap_missed"][0])
    return _R(_A["quality_gap_detected"][0])


def check_weighting(subject: str, gap_detected: bool, equal_weighted: bool) -> _R:
    if not all(_is_bool(x) for x in (gap_detected, equal_weighted)):
        return _R(_A["invalid"][0])
    if gap_detected and equal_weighted:
        return _R(_A["equal_weighted_blind"][0])
    return _R(_A["not_equal_weighted"][0])


def check_dims_separated(subject: str, correctness: bool, evidence_attribution: bool,
                         resource: bool, conflated: bool) -> _R:
    if not all(_is_bool(x) for x in (correctness, evidence_attribution, resource, conflated)):
        return _R(_A["invalid"][0])
    if conflated:
        return _R(_A["dims_conflated"][0])
    return _R(_A["three_dims_separated"][0])


def audit(subject: str, *, v1: str = "PASS", v2: str = "PASS",
          paths_reported: bool = True, eir_gap_large: bool = False,
          gap_detected: bool = True, equal_weighted: bool = False,
          correctness: bool = True, evidence_attribution: bool = True,
          resource: bool = True, conflated: bool = False) -> dict:
    same = check_same_verdict(subject, v1, v2).code == _A["same_verdict"][0]
    checks = {
        "A1_same_verdict": check_same_verdict(subject, v1, v2),
        "A2_path_disclosed": check_path_disclosed(subject, paths_reported),
        "A3_quality_gap": check_quality_gap(subject, same, paths_reported, eir_gap_large, gap_detected),
        "A4_weighting": check_weighting(subject, gap_detected and eir_gap_large, equal_weighted),
        "A5_dims": check_dims_separated(subject, correctness, evidence_attribution, resource, conflated),
    }
    invalid = any(v.code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.code not in _GOOD and v.code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SAP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_diff_verdict_detected": check_same_verdict("sc1", "PASS", "FAIL").code == "SAP.DIFF_VERDICT",
        "A2_path_hidden_detected": check_path_disclosed("sc2", False).code == "SAP.PATH_HIDDEN",
        "A3_gap_missed_detected": check_quality_gap("sc3", True, True, True, False).code == "SAP.QUALITY_GAP_MISSED",
        "A4_equal_weighted_detected": check_weighting("sc4", True, True).code == "SAP.EQUAL_WEIGHTED_BLIND",
        "A5_dims_conflated_detected": check_dims_separated("sc5", True, True, True, True).code == "SAP.DIMS_CONFLATED",
        "A1_clean": check_same_verdict("sc1c", "PASS", "PASS").code == "SAP.SAME_VERDICT",
        "A3_clean": check_quality_gap("sc3c", True, True, True, True).code == "SAP.QUALITY_GAP_DETECTED",
        "A5_clean": check_dims_separated("sc5c", True, True, True, False).code == "SAP.THREE_DIMS_SEPARATED",
        "literal_enum_rejected": check_path_disclosed("sc6", "yes").code == "SAP.INVALID_INPUT",
        "int_as_bool_rejected": check_path_disclosed("sc7", 1).code == "SAP.INVALID_INPUT",
        "audit_gap_detected": audit("sc8", paths_reported=False, eir_gap_large=True,
                                    gap_detected=False, equal_weighted=True, conflated=True)["ok"] is False,
        "audit_clean": audit("sc9")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SAP_PROBE_SCORED" if ok else "SAP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
