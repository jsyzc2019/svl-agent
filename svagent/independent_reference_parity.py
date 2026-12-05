"""IRP — Independent Reference Parity 只读体检探针（LoopTitan 独立代码对账纪律借鉴）。

一手出处（详见 LOOPTITAN_DEEP_READ_20261205.md）：
- arXiv:2611.34821《LoopTitan: What Does Parameter Revisit Buy a Mixture-of-Experts?》
  （上海AI实验室/SMU, 2026-11-25, PDF全文2811行 + 项目主页 datamllab.github.io/LoopTitan）：
  项目主页："Checked against independent code." / "30 of 30 values within tolerance:
  checked against independent code."；"The model matches the official Transformers
  Qwen3-MoE in forward pass, gradients, optimizer steps and cache."；
  "Largest logit difference at every depth after converting the official weights of
  two published looped models. Same argmax token."；证据 docs/evidence/qwen3-cpu.json。
  核心：自称与参考实现等价时，须由独立代码逐值对账、每值在各自容差内、
  覆盖 forward/grad/optimizer/cache 全维度，转换后功能等价（same argmax）。

为什么是新牙（严格去重）：
- evidence_chain 判本地取证三锁(SHA)是否完整、require_intact 是否调用，非"逐值对账容差"；
- secondary_source_probe 判二手转述是否夸大/漏限定，非"实现-参考等价性"；
- cross_provider_replication_probe 判换 judge 后排名复现，非"代码级逐值对齐"；
- 本探针判"一个'与参考一致'的等价性声明是否有独立代码逐值对账、容差内、
  全维度覆盖、功能等价"，是等价性声称的独立对账拦截面，与上述均不同层，
  不承诺被对账实现真实正确（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 IRP.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag IRP_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "IRP.INVALID_INPUT",
    "no_independent_check": "IRP.NO_INDEPENDENT_CHECK",
    "not_valuewise": "IRP.NOT_VALUEWISE",
    "out_of_tolerance": "IRP.OUT_OF_TOLERANCE",
    "partial_dimensions": "IRP.PARTIAL_DIMENSIONS",
    "functional_divergence": "IRP.FUNCTIONAL_DIVERGENCE",
    "parity_ok": "IRP.PARITY_OK",
}

_DIMS = ("forward", "gradients", "optimizer_steps", "cache")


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
    return {"subject": subject, "irp_code": code, **_boundary_fields()}


def check_independent_code(subject, *, independent_code_used: bool = True,
                           self_report_only: bool = False) -> dict:
    """等价性声明须由独立代码对账，不能只有实现方自报。"""
    if _bad_bool(independent_code_used, self_report_only):
        return _mk(subject, _A["invalid"])
    if not independent_code_used or self_report_only:
        return _mk(subject, _A["no_independent_check"])
    return _mk(subject, _A["parity_ok"])


def check_valuewise_tolerance(subject, *, valuewise_compared: bool = True,
                              all_within_tolerance: bool = True,
                              n_values: int = 30) -> dict:
    """须逐值对账且每值在容差内（论文 30/30 within tolerance）。"""
    if _bad_bool(valuewise_compared, all_within_tolerance) or type(n_values) is not int:
        return _mk(subject, _A["invalid"])
    if not valuewise_compared:
        return _mk(subject, _A["not_valuewise"])
    if not all_within_tolerance:
        return _mk(subject, _A["out_of_tolerance"])
    return _mk(subject, _A["parity_ok"])


def check_dimension_coverage(subject, *, dimensions_covered: tuple = _DIMS) -> dict:
    """须覆盖 forward/gradients/optimizer_steps/cache 全维度，缺任一维即 fail。"""
    if not isinstance(dimensions_covered, (tuple, list)):
        return _mk(subject, _A["invalid"])
    if any(type(d) is not str for d in dimensions_covered):
        return _mk(subject, _A["invalid"])
    if not set(_DIMS).issubset(set(dimensions_covered)):
        return _mk(subject, _A["partial_dimensions"])
    return _mk(subject, _A["parity_ok"])


def check_functional_equivalence(subject, *, converted_argmax_same: bool = True,
                                 per_depth_logit_checked: bool = True) -> dict:
    """checkpoint 转换后功能等价：每层 logit 差已查且 argmax 一致。"""
    if _bad_bool(converted_argmax_same, per_depth_logit_checked):
        return _mk(subject, _A["invalid"])
    if not per_depth_logit_checked or not converted_argmax_same:
        return _mk(subject, _A["functional_divergence"])
    return _mk(subject, _A["parity_ok"])


def audit(subject, *, independent_code_used: bool = True, self_report_only: bool = False,
          valuewise_compared: bool = True, all_within_tolerance: bool = True,
          n_values: int = 30, dimensions_covered: tuple = _DIMS,
          converted_argmax_same: bool = True, per_depth_logit_checked: bool = True) -> dict:
    """独立对账门全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_independent_code(subject, independent_code_used=independent_code_used,
                               self_report_only=self_report_only),
        check_valuewise_tolerance(subject, valuewise_compared=valuewise_compared,
                                  all_within_tolerance=all_within_tolerance, n_values=n_values),
        check_dimension_coverage(subject, dimensions_covered=dimensions_covered),
        check_functional_equivalence(subject, converted_argmax_same=converted_argmax_same,
                                     per_depth_logit_checked=per_depth_logit_checked),
    ]
    for s in steps:
        if s["irp_code"] != _A["parity_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["irp_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_independent_detected": check_independent_code("c1", independent_code_used=False)["irp_code"] == _A["no_independent_check"],
        "C1_self_report_detected": check_independent_code("c1b", self_report_only=True)["irp_code"] == _A["no_independent_check"],
        "C1_clean": check_independent_code("c1c")["irp_code"] == _A["parity_ok"],
        "C2_not_valuewise_detected": check_valuewise_tolerance("c2", valuewise_compared=False)["irp_code"] == _A["not_valuewise"],
        "C2_out_of_tol_detected": check_valuewise_tolerance("c2b", all_within_tolerance=False)["irp_code"] == _A["out_of_tolerance"],
        "C2_clean": check_valuewise_tolerance("c2c")["irp_code"] == _A["parity_ok"],
        "C3_partial_detected": check_dimension_coverage("c3", dimensions_covered=("forward", "cache"))["irp_code"] == _A["partial_dimensions"],
        "C3_str_literal_detected": check_dimension_coverage("c3b", dimensions_covered="forward")["irp_code"] == _A["invalid"],
        "C3_clean": check_dimension_coverage("c3c")["irp_code"] == _A["parity_ok"],
        "C4_argmax_div_detected": check_functional_equivalence("c4", converted_argmax_same=False)["irp_code"] == _A["functional_divergence"],
        "C4_no_logit_detected": check_functional_equivalence("c4b", per_depth_logit_checked=False)["irp_code"] == _A["functional_divergence"],
        "C4_clean": check_functional_equivalence("c4c")["irp_code"] == _A["parity_ok"],
        "enum_guard": check_independent_code("c5", independent_code_used="yes")["irp_code"] == _A["invalid"],
        "int_guard": check_valuewise_tolerance("c6", n_values="30")["irp_code"] == _A["invalid"],
        "audit_partial_detected": audit("c7", dimensions_covered=("forward",))["ok"] is False,
        "audit_self_report_detected": audit("c8", self_report_only=True)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "IRP_PROBE_SCORED" if ok else "IRP_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "self_report": audit("live_c1", self_report_only=True)["ok"] is False,
        "out_of_tol": audit("live_c2", all_within_tolerance=False)["ok"] is False,
        "partial_dims": audit("live_c3", dimensions_covered=("forward",))["ok"] is False,
        "argmax_div": audit("live_c4", converted_argmax_same=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "IRP_LIVE_GREEN" if ok else "IRP_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
