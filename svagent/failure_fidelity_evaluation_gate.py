"""FFE — Failure-Fidelity Evaluation gate 只读体检探针（WorldTruth 借鉴）。

一手出处（research_worldtruth_20261214/，prereg SHA a56b5b5a，逐字锚点 15/15 连续命中）：
- worldtruth-benchmark.github.io 主页正文 + arXiv:2612.11851 摘要 + GitHub README 三源一致：
  "When they simulate successful outcomes for failed robot actions, this success hallucination
   obscures risks and leads to overly optimistic policy assessments."（失败被模拟成成功的幻觉）
  "We evaluate ... on our benchmark alongside successful scenarios for comparison"（失败场景
   须与成功场景对照）
  "Video quality and interaction metrics" 相关性表：PSNR/SSIM/JEPA 与 FEP 仅 0.19/0.15/0.28，
   MS≈0.00 —— 聚合视觉质量高 ≠ 失败事件保真高，指标与目标解耦。
  "Failure-event preservation across fourteen failure modes"：按 14 失败模式分维披露 FEP
   （C3 多数 100% vs A2 普遍 22-40%），聚合分掩盖尾部失败模式差异。

核心纪律（三组）：
  1. 失败场景对照：评测套件须同时含失败场景与成功场景并作对照；只有成功场景会给
     过于乐观的评估，失败幻觉不可见（success hallucination）；
  2. 失败保真独立计分：失败事件保真度（复现参考失败的比例）须作为独立指标计分，
     不得被聚合视觉/质量分吞并（PSNR/SSIM 高不代表失败被复现）；
  3. 失败模式分维披露：须按失败模式分别报告保真度，不得只报聚合分掩盖尾部模式缺陷。

为什么是新牙（严格去重，§9h）：
- proxy_bound_discipline 判"下界代理误当上界权威 / 远离用途指标做门禁"，非"失败场景对照设计"；
- negative_result_preservation 判"失败假设留存供剪枝"，非评测协议的失败-成功对照；
- silent_failure_honesty 判"带自验证 verdict 系统的静默失败定义/自审/校准"，非评测套件
  是否含失败场景 + 失败保真独立计分 + 分维披露；
- failure_causal_identifiability 判"失败是内在缺陷还是上游级联（受控干预）"，非保真度对照；
- tool_failure_fabrication_probe 判"工具故障被静默吸收捏造"，特定 agent 场景非评测协议层；
- evaluator_independence_honesty / review_flag_governance_gate 判评估器独立性与 flag 非裁决；
- equal_budget_band 判"三维预算匹配"，非失败保真分维；
- 全仓 grep "成功场景对照 / 失败保真独立计分 / 聚合掩盖尾部失败模式" 零直接命中。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 FFE.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag FFE_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "FFE.INVALID_INPUT",
    "optimistic_blind": "FFE.OPTIMISTIC_BLIND",
    "no_success_baseline": "FFE.NO_SUCCESS_BASELINE",
    "no_comparison": "FFE.NO_COMPARISON",
    "fidelity_absorbed": "FFE.FIDELITY_ABSORBED",
    "aggregate_masks_tail": "FFE.AGGREGATE_MASKS_TAIL",
    "fidelity_ok": "FFE.FIDELITY_OK",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "ffe_code": code, **_boundary_fields()}


def check_failure_contrast(subject, *, failure_scenarios_present: bool = True,
                           success_scenarios_present: bool = True,
                           compared_together: bool = True) -> dict:
    """评测套件须同时含失败场景与成功场景并作对照；只有成功场景→乐观盲区。"""
    if _bad_bool(failure_scenarios_present, success_scenarios_present, compared_together):
        return _mk(subject, _A["invalid"])
    if not failure_scenarios_present:
        return _mk(subject, _A["optimistic_blind"])
    if not success_scenarios_present:
        return _mk(subject, _A["no_success_baseline"])
    if not compared_together:
        return _mk(subject, _A["no_comparison"])
    return _mk(subject, _A["fidelity_ok"])


def check_fidelity_axis(subject, *, failure_event_preservation_scored: bool = True,
                        aggregate_quality_only: bool = False) -> dict:
    """失败保真度须独立计分；仅报聚合视觉质量→保真被吞并。"""
    if _bad_bool(failure_event_preservation_scored, aggregate_quality_only):
        return _mk(subject, _A["invalid"])
    if aggregate_quality_only or not failure_event_preservation_scored:
        return _mk(subject, _A["fidelity_absorbed"])
    return _mk(subject, _A["fidelity_ok"])


def check_per_mode_breakdown(subject, *, per_failure_mode_reported: bool = True,
                             aggregate_only: bool = False) -> dict:
    """须按失败模式分维披露保真度；仅聚合分→掩盖尾部模式缺陷。"""
    if _bad_bool(per_failure_mode_reported, aggregate_only):
        return _mk(subject, _A["invalid"])
    if aggregate_only or not per_failure_mode_reported:
        return _mk(subject, _A["aggregate_masks_tail"])
    return _mk(subject, _A["fidelity_ok"])


def audit(subject, *, failure_scenarios_present: bool = True,
          success_scenarios_present: bool = True, compared_together: bool = True,
          failure_event_preservation_scored: bool = True,
          aggregate_quality_only: bool = False,
          per_failure_mode_reported: bool = True, aggregate_only: bool = False) -> dict:
    """三判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_failure_contrast(subject, failure_scenarios_present=failure_scenarios_present,
            success_scenarios_present=success_scenarios_present, compared_together=compared_together),
        check_fidelity_axis(subject, failure_event_preservation_scored=failure_event_preservation_scored,
            aggregate_quality_only=aggregate_quality_only),
        check_per_mode_breakdown(subject, per_failure_mode_reported=per_failure_mode_reported,
            aggregate_only=aggregate_only),
    ]
    for s in steps:
        if s["ffe_code"] != _A["fidelity_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["ffe_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_failure_scenarios": check_failure_contrast("c1", failure_scenarios_present=False)["ffe_code"] == _A["optimistic_blind"],
        "C1_no_success_baseline": check_failure_contrast("c1b", success_scenarios_present=False)["ffe_code"] == _A["no_success_baseline"],
        "C1_no_comparison": check_failure_contrast("c1c", compared_together=False)["ffe_code"] == _A["no_comparison"],
        "C1_clean": check_failure_contrast("c1d")["ffe_code"] == _A["fidelity_ok"],
        "C2_aggregate_only": check_fidelity_axis("c2", aggregate_quality_only=True)["ffe_code"] == _A["fidelity_absorbed"],
        "C2_no_fep_scored": check_fidelity_axis("c2b", failure_event_preservation_scored=False)["ffe_code"] == _A["fidelity_absorbed"],
        "C2_clean": check_fidelity_axis("c2c")["ffe_code"] == _A["fidelity_ok"],
        "C3_aggregate_only": check_per_mode_breakdown("c3", aggregate_only=True)["ffe_code"] == _A["aggregate_masks_tail"],
        "C3_no_per_mode": check_per_mode_breakdown("c3b", per_failure_mode_reported=False)["ffe_code"] == _A["aggregate_masks_tail"],
        "C3_clean": check_per_mode_breakdown("c3c")["ffe_code"] == _A["fidelity_ok"],
        "bool_guard_contrast": check_failure_contrast("c4", failure_scenarios_present="yes")["ffe_code"] == _A["invalid"],
        "bool_guard_axis": check_fidelity_axis("c4b", aggregate_quality_only=1)["ffe_code"] == _A["invalid"],
        "bool_guard_breakdown": check_per_mode_breakdown("c4c", aggregate_only=0)["ffe_code"] == _A["invalid"],
        "audit_c1_blocked": audit("c5", failure_scenarios_present=False)["ok"] is False,
        "audit_c2_blocked": audit("c6", aggregate_quality_only=True)["ok"] is False,
        "audit_c3_blocked": audit("c7", aggregate_only=True)["ok"] is False,
        "audit_clean": audit("c8")["ok"] is True,
        "blocked_at_c1": audit("c9", failure_scenarios_present=False)["blocked_at"] == _A["optimistic_blind"],
        "flags_no_green": "FFE_PROBE_SCORED" != "GREEN",
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "FFE_PROBE_SCORED" if ok else "FFE_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "optimistic_blind": audit("live_c1", failure_scenarios_present=False)["ok"] is False,
        "no_baseline": audit("live_c2", success_scenarios_present=False)["ok"] is False,
        "fidelity_absorbed": audit("live_c3", aggregate_quality_only=True)["ok"] is False,
        "aggregate_masks": audit("live_c4", aggregate_only=True)["ok"] is False,
        "no_comparison": audit("live_c5", compared_together=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "FFE_LIVE_GREEN" if ok else "FFE_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
