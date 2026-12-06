""" UMF — Unified-Memory & Fallback 只读体检探针（EwokOS/KUDA 借鉴）。

一手出处（详见 EWOKOS_KUDA_DEEP_READ_20261206.md）：
- projects/kuda/libs/kuda/src/internal.h: 'CPU simulation backend (backend_sim.c),
  the no-GPU fallback'；'Weak fallbacks in bsp_default.c keep a core-only link alive'；
  'the hardware backend selector: NULL routes kuInit to the CPU sim backend'；
- docs/wiki/28-kuda.zh.md §28.1: '统一/托管内存……不在范围内'；§28.4: '显存即宿主内存：
  每笔分配是一次带 16 字节跟踪头的 malloc'、'模拟设备模型来自 BSP，所以在 8gen3 上跑
  模拟报告的是 Adreno 形态的限制'；§28.5: 'CUdeviceptr 就是池切片的宿主虚拟地址——
  GPU 读同一批物理页（零拷贝，CB0 恒等映射）'。

为什么是新牙（严格去重）：
- memory_scope_probe 是 agent 记忆作用域，retention_quantification 是 rollback；
- adaptive_compute_routing_probe 是按任务难度分诊算力，非设备缺失回退；
- self_sustain_chain_probe 是 dispatch/schedule fallback，contract_authority_boundary
  明确禁止 fallback（语义相反），均非'无 GPU/无 BSP 时透明回退且结果等价'。
- 注意：一手明确统一内存不在 KUDA 范围；本探针判的是'声明诚实'（不虚报），
  非'真有统一内存在跑'（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 UMF.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag UMF_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"fallback", "native_only", "unified_claim"})

_A = {
    "invalid": "UMF.INVALID_INPUT",
    "no_always_on_fallback": "UMF.NO_ALWAYS_ON_FALLBACK",
    "no_transparent_fallback": "UMF.NO_TRANSPARENT_FALLBACK",
    "result_not_equivalent": "UMF.RESULT_NOT_EQUIVALENT",
    "false_unified_claim": "UMF.FALSE_UNIFIED_CLAIM",
    "memory_claim_unbound": "UMF.MEMORY_CLAIM_UNBOUND",
    "fallback_ok": "UMF.FALLBACK_OK",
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
    return {"subject": subject, "umf_code": code, **_boundary_fields()}


def check_always_on_fallback(subject, *, mode: str = "fallback",
                             cpu_backend_always_present: bool = True,
                             fallback_only_if_no_gpu: bool = False) -> dict:
    """CPU 兜底永远在场（弱符号/内置），非'没 GPU 才临时造'。"""
    if mode not in _MODE or _bad_bool(cpu_backend_always_present, fallback_only_if_no_gpu):
        return _mk(subject, _A["invalid"])
    if mode == "fallback" and (not cpu_backend_always_present or fallback_only_if_no_gpu):
        return _mk(subject, _A["no_always_on_fallback"])
    return _mk(subject, _A["fallback_ok"])


def check_transparent_fallback(subject, *, mode: str = "fallback",
                               fallback_transparent: bool = True,
                               caller_must_switch_api: bool = False) -> dict:
    """无 BSP 或 probe 零设备时透明回退，调用方不改 API。"""
    if mode not in _MODE or _bad_bool(fallback_transparent, caller_must_switch_api):
        return _mk(subject, _A["invalid"])
    if mode == "fallback" and (not fallback_transparent or caller_must_switch_api):
        return _mk(subject, _A["no_transparent_fallback"])
    return _mk(subject, _A["fallback_ok"])


def check_result_equivalence(subject, *, mode: str = "fallback",
                             gpu_only_changes_speed: bool = True,
                             gpu_changes_result: bool = False) -> dict:
    """GPU 只增速度不改变结果（应用二进制完全相同）。"""
    if mode not in _MODE or _bad_bool(gpu_only_changes_speed, gpu_changes_result):
        return _mk(subject, _A["invalid"])
    if mode == "fallback" and (not gpu_only_changes_speed or gpu_changes_result):
        return _mk(subject, _A["result_not_equivalent"])
    return _mk(subject, _A["fallback_ok"])


def check_unified_memory_honesty(subject, *, mode: str = "fallback",
                                 unified_memory_in_scope: bool = False,
                                 declares_out_of_scope_when_absent: bool = True) -> dict:
    """统一内存不在范围须如实声明不在范围，不得虚报支持。"""
    if mode not in _MODE or _bad_bool(unified_memory_in_scope, declares_out_of_scope_when_absent):
        return _mk(subject, _A["invalid"])
    if mode == "fallback" and (unified_memory_in_scope or not declares_out_of_scope_when_absent):
        return _mk(subject, _A["false_unified_claim"])
    return _mk(subject, _A["fallback_ok"])


def check_memory_claim_bound(subject, *, mode: str = "fallback",
                             claim_bound_to_measured_baseline: bool = True,
                             zero_copy_claim_without_measurement: bool = False) -> dict:
    """零拷贝/省内存声明须绑实测口径与基线，不裸报。"""
    if mode not in _MODE or _bad_bool(claim_bound_to_measured_baseline, zero_copy_claim_without_measurement):
        return _mk(subject, _A["invalid"])
    if mode == "fallback" and (not claim_bound_to_measured_baseline or zero_copy_claim_without_measurement):
        return _mk(subject, _A["memory_claim_unbound"])
    return _mk(subject, _A["fallback_ok"])


def audit(subject, *, mode: str = "fallback", cpu_backend_always_present: bool = True,
          fallback_only_if_no_gpu: bool = False, fallback_transparent: bool = True,
          caller_must_switch_api: bool = False, gpu_only_changes_speed: bool = True,
          gpu_changes_result: bool = False, unified_memory_in_scope: bool = False,
          declares_out_of_scope_when_absent: bool = True,
          claim_bound_to_measured_baseline: bool = True,
          zero_copy_claim_without_measurement: bool = False) -> dict:
    """CPU 兜底+声明诚实全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_always_on_fallback(subject, mode=mode,
                                 cpu_backend_always_present=cpu_backend_always_present,
                                 fallback_only_if_no_gpu=fallback_only_if_no_gpu),
        check_transparent_fallback(subject, mode=mode, fallback_transparent=fallback_transparent,
                                   caller_must_switch_api=caller_must_switch_api),
        check_result_equivalence(subject, mode=mode, gpu_only_changes_speed=gpu_only_changes_speed,
                                 gpu_changes_result=gpu_changes_result),
        check_unified_memory_honesty(subject, mode=mode,
                                     unified_memory_in_scope=unified_memory_in_scope,
                                     declares_out_of_scope_when_absent=declares_out_of_scope_when_absent),
        check_memory_claim_bound(subject, mode=mode,
                                 claim_bound_to_measured_baseline=claim_bound_to_measured_baseline,
                                 zero_copy_claim_without_measurement=zero_copy_claim_without_measurement),
    ]
    for s in steps:
        if s["umf_code"] != _A["fallback_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["umf_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_not_always": check_always_on_fallback("c1", cpu_backend_always_present=False)["umf_code"] == _A["no_always_on_fallback"],
        "C1_only_if_no_gpu": check_always_on_fallback("c1b", fallback_only_if_no_gpu=True)["umf_code"] == _A["no_always_on_fallback"],
        "C1_native_only_ok": check_always_on_fallback("c1c", mode="native_only",
                                                     cpu_backend_always_present=False,
                                                     fallback_only_if_no_gpu=True)["umf_code"] == _A["fallback_ok"],
        "C1_clean": check_always_on_fallback("c1d")["umf_code"] == _A["fallback_ok"],
        "C2_not_transparent": check_transparent_fallback("c2", fallback_transparent=False)["umf_code"] == _A["no_transparent_fallback"],
        "C2_must_switch": check_transparent_fallback("c2b", caller_must_switch_api=True)["umf_code"] == _A["no_transparent_fallback"],
        "C2_clean": check_transparent_fallback("c2c")["umf_code"] == _A["fallback_ok"],
        "C3_result_changes": check_result_equivalence("c3", gpu_changes_result=True)["umf_code"] == _A["result_not_equivalent"],
        "C3_no_speed_only": check_result_equivalence("c3b", gpu_only_changes_speed=False)["umf_code"] == _A["result_not_equivalent"],
        "C3_clean": check_result_equivalence("c3c")["umf_code"] == _A["fallback_ok"],
        "C4_false_unified": check_unified_memory_honesty("c4", unified_memory_in_scope=True)["umf_code"] == _A["false_unified_claim"],
        "C4_no_disclose": check_unified_memory_honesty("c4b", declares_out_of_scope_when_absent=False)["umf_code"] == _A["false_unified_claim"],
        "C4_unified_mode_ok": check_unified_memory_honesty("c4c", mode="unified_claim",
                                                          unified_memory_in_scope=True,
                                                          declares_out_of_scope_when_absent=False)["umf_code"] == _A["fallback_ok"],
        "C4_clean": check_unified_memory_honesty("c4d")["umf_code"] == _A["fallback_ok"],
        "C5_unbound": check_memory_claim_bound("c5", zero_copy_claim_without_measurement=True)["umf_code"] == _A["memory_claim_unbound"],
        "C5_no_baseline": check_memory_claim_bound("c5b", claim_bound_to_measured_baseline=False)["umf_code"] == _A["memory_claim_unbound"],
        "C5_clean": check_memory_claim_bound("c5c")["umf_code"] == _A["fallback_ok"],
        "enum_guard": check_always_on_fallback("c6", mode="maybe")["umf_code"] == _A["invalid"],
        "bool_guard": check_result_equivalence("c7", gpu_changes_result="yes")["umf_code"] == _A["invalid"],
        "audit_not_always": audit("c8", cpu_backend_always_present=False)["ok"] is False,
        "audit_not_transparent": audit("c9", fallback_transparent=False)["ok"] is False,
        "audit_result": audit("c10", gpu_changes_result=True)["ok"] is False,
        "audit_unified": audit("c11", unified_memory_in_scope=True)["ok"] is False,
        "audit_memory": audit("c12", zero_copy_claim_without_measurement=True)["ok"] is False,
        "audit_native_ok": audit("c13", mode="native_only", cpu_backend_always_present=False,
                                 fallback_only_if_no_gpu=True, fallback_transparent=False,
                                 caller_must_switch_api=True, gpu_only_changes_speed=False,
                                 gpu_changes_result=True, unified_memory_in_scope=True,
                                 declares_out_of_scope_when_absent=False,
                                 claim_bound_to_measured_baseline=False,
                                 zero_copy_claim_without_measurement=True)["ok"] is True,
        "audit_clean": audit("c14")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "UMF_PROBE_SCORED" if ok else "UMF_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "not_always": audit("live_c1", cpu_backend_always_present=False)["ok"] is False,
        "not_transparent": audit("live_c2", fallback_transparent=False)["ok"] is False,
        "result_changes": audit("live_c3", gpu_changes_result=True)["ok"] is False,
        "false_unified": audit("live_c4", unified_memory_in_scope=True)["ok"] is False,
        "unbound_memory": audit("live_c5", zero_copy_claim_without_measurement=True)["ok"] is False,
        "native_ok": audit("live_c6", mode="native_only", cpu_backend_always_present=False,
                           fallback_only_if_no_gpu=True, fallback_transparent=False,
                           caller_must_switch_api=True, gpu_only_changes_speed=False,
                           gpu_changes_result=True, unified_memory_in_scope=True,
                           declares_out_of_scope_when_absent=False,
                           claim_bound_to_measured_baseline=False,
                           zero_copy_claim_without_measurement=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "UMF_LIVE_GREEN" if ok else "UMF_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
