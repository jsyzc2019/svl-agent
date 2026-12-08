"""操作级证据归因只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-08；arXiv:2611.38972《Beyond Task Success: A Tool-Use Agent
Efficiency Benchmark》TAE-Bench 一手 HTML 全文精读，见 TAE_BENCH_DEEP_READ_20261208.md）：

- 核心机制（逐字）：把每个工具调用按证据图标为 Effective/Redundant/Repeat/Error；
  "eligible calls execute successfully, are non-duplicate, and exclude submission"；
  "let I^(0) contain eligible calls that first satisfy a previously unmatched
  human-specified evidence condition"；
  "I* = I^(0) ∪ Anc_{D_H}(I^(0))"，"Preparatory credit requires a chain reaching
  I^(0); creation alone is insufficient"；"Each call counts once, even with
  multiple node matches"；
  EIR "η_mτ = U_mτ / T_mτ"，只在"successful, fully labeled runs with T_mτ>0"上算；
  "Full EIR need not imply minimal calls"；
  作者自限："Its matches are operational judgments: they do not establish that an
  agent understood or causally used an observation, and a finite graph can omit
  useful exploration."

本仓严格去重（2026-12-08 grep svagent/*.py）：
- evaluation_reliability 管 judge 独立性，非调用级证据归因；
- reviewer_evaluation 管分阶段 recall，非四标签；
- reasoning_stability_noise_probe 管分数方差，非 EIR 条件化；
- evidence_acquisition_probe 管"看没看到/观察覆盖"，非"调用是否贡献证据"；
- 全仓无 Effective/Redundant/Repeat/Error 四标签 + 两阶段 Effective + EIR 条件化。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 EAP.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag EAP_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_LABELS = frozenset({"effective", "redundant", "repeat", "error"})

_A = {
    "invalid": ("EAP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 eligible 三条件
    "eligible_ok": ("EAP.ELIGIBLE_OK", "调用成功/非重复/非提交——有资格被归因"),
    "ineligible": ("EAP.INELIGIBLE", "失败或重复或提交调用——不进归因分母"),
    # A2 首次满足未匹配条件
    "first_match": ("EAP.FIRST_MATCH", "首次满足未匹配证据条件——进 I⁽⁰⁾"),
    "no_first_match": ("EAP.NO_FIRST_MATCH", "未首次满足未匹配条件——不进 I⁽⁰⁾"),
    # A3 准备性调用须使用链
    "prep_with_chain": ("EAP.PREP_WITH_CHAIN", "准备性调用有到达 I⁽⁰⁾ 的使用链——记 Effective"),
    "creation_only": ("EAP.CREATION_ONLY", "仅创建无使用链——creation alone insufficient"),
    # A4 单次多匹配只计一次
    "counted_once": ("EAP.COUNTED_ONCE", "多次匹配只计一次——U 不重复膨胀"),
    "double_counted": ("EAP.DOUBLE_COUNTED", "多次匹配被重复计——U 虚高"),
    # A5 EIR 条件化
    "eir_conditional": ("EAP.EIR_CONDITIONAL", "EIR 仅在成功全标注且 T>0 的 run 上算——条件化正确"),
    "eir_unconditional": ("EAP.EIR_UNCONDITIONAL", "失败/未标注run混入EIR——条件化破坏"),
    # A6 高EIR≠少调用
    "eir_not_minimal_claim": ("EAP.EIR_NOT_MINIMAL_CLAIM", "披露高EIR不蕴含最少调用——避免过度解读"),
    "eir_equals_minimal": ("EAP.EIR_EQUALS_MINIMAL", "把高EIR当最少调用——metric误读"),
}
_GOOD = frozenset(v[0] for k, v in _A.items() if k not in ("invalid",) and v[0] not in (
    "EAP.INELIGIBLE", "EAP.NO_FIRST_MATCH", "EAP.CREATION_ONLY", "EAP.DOUBLE_COUNTED",
    "EAP.EIR_UNCONDITIONAL", "EAP.EIR_EQUALS_MINIMAL"))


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


def check_eligible(subject: str, succeeded: bool, non_duplicate: bool, is_submission: bool) -> _R:
    if not all(_is_bool(x) for x in (succeeded, non_duplicate, is_submission)):
        return _R(_A["invalid"][0])
    return _R(_A["eligible_ok"][0] if (succeeded and non_duplicate and not is_submission)
              else _A["ineligible"][0])


def check_first_match(subject: str, eligible: bool, first_satisfy: bool) -> _R:
    if not all(_is_bool(x) for x in (eligible, first_satisfy)):
        return _R(_A["invalid"][0])
    return _R(_A["first_match"][0] if (eligible and first_satisfy) else _A["no_first_match"][0])


def check_preparatory(subject: str, created: bool, use_chain_to_i0: bool) -> _R:
    if not all(_is_bool(x) for x in (created, use_chain_to_i0)):
        return _R(_A["invalid"][0])
    if created and not use_chain_to_i0:
        return _R(_A["creation_only"][0])
    return _R(_A["prep_with_chain"][0])


def check_count_once(subject: str, multi_matched: bool, counted_once: bool) -> _R:
    if not all(_is_bool(x) for x in (multi_matched, counted_once)):
        return _R(_A["invalid"][0])
    if multi_matched and not counted_once:
        return _R(_A["double_counted"][0])
    return _R(_A["counted_once"][0])


def check_eir_conditional(subject: str, successful_labeled_t_gt0: bool, run_included: bool) -> _R:
    if not all(_is_bool(x) for x in (successful_labeled_t_gt0, run_included)):
        return _R(_A["invalid"][0])
    if run_included and not successful_labeled_t_gt0:
        return _R(_A["eir_unconditional"][0])
    return _R(_A["eir_conditional"][0])


def check_minimal_claim(subject: str, high_eir: bool, claims_minimal_calls: bool) -> _R:
    if not all(_is_bool(x) for x in (high_eir, claims_minimal_calls)):
        return _R(_A["invalid"][0])
    if high_eir and claims_minimal_calls:
        return _R(_A["eir_equals_minimal"][0])
    return _R(_A["eir_not_minimal_claim"][0])


def audit(subject: str, *, succeeded: bool = True, non_duplicate: bool = True,
          is_submission: bool = False, first_satisfy: bool = True,
          created: bool = False, use_chain_to_i0: bool = False,
          multi_matched: bool = False, counted_once: bool = True,
          successful_labeled_t_gt0: bool = True, run_included: bool = True,
          high_eir: bool = False, claims_minimal_calls: bool = False) -> dict:
    checks = {
        "A1_eligible": check_eligible(subject, succeeded, non_duplicate, is_submission),
        "A2_first_match": check_first_match(subject, succeeded and non_duplicate and not is_submission, first_satisfy),
        "A3_preparatory": check_preparatory(subject, created, use_chain_to_i0),
        "A4_count_once": check_count_once(subject, multi_matched, counted_once),
        "A5_eir_conditional": check_eir_conditional(subject, successful_labeled_t_gt0, run_included),
        "A6_minimal_claim": check_minimal_claim(subject, high_eir, claims_minimal_calls),
    }
    invalid = any(v.code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.code not in _GOOD and v.code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "EAP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_ineligible_detected": check_eligible("sc1", True, True, True).code == "EAP.INELIGIBLE",
        "A2_no_first_detected": check_first_match("sc2", True, False).code == "EAP.NO_FIRST_MATCH",
        "A3_creation_only_detected": check_preparatory("sc3", True, False).code == "EAP.CREATION_ONLY",
        "A4_double_count_detected": check_count_once("sc4", True, False).code == "EAP.DOUBLE_COUNTED",
        "A5_unconditional_detected": check_eir_conditional("sc5", False, True).code == "EAP.EIR_UNCONDITIONAL",
        "A6_minimal_claim_detected": check_minimal_claim("sc6", True, True).code == "EAP.EIR_EQUALS_MINIMAL",
        "A1_clean": check_eligible("sc1c", True, True, False).code == "EAP.ELIGIBLE_OK",
        "A3_clean": check_preparatory("sc3c", True, True).code == "EAP.PREP_WITH_CHAIN",
        "A5_clean": check_eir_conditional("sc5c", True, True).code == "EAP.EIR_CONDITIONAL",
        "literal_enum_rejected": check_eligible("sc7", "yes", True, False).code == "EAP.INVALID_INPUT",
        "int_as_bool_rejected": check_first_match("sc8", 1, True).code == "EAP.INVALID_INPUT",
        "audit_gap_detected": audit("sc9", created=True, use_chain_to_i0=False,
                                    high_eir=True, claims_minimal_calls=True)["ok"] is False,
        "audit_clean": audit("sc10")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "EAP_PROBE_SCORED" if ok else "EAP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
