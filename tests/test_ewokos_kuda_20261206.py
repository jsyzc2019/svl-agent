"""EwokOS/KUDA 一手精研后代码化真缺项的反向用例(2026-12-06)。

一手：github.com/MisaZhu/ewokos (default_branch=master, commit c409974,
tarball 85MB/230MB源码) README.md/README.zh.md + docs/wiki/28-kuda.zh.md +
子模块 ewokos.projects commit 10ad462 核心源码 internal.h/kuda.h/api.c/
backend_sim.c/bsp_default.c/launch.c/module.c 全文精读。

关键一手纠正(媒体二手冲突)：
- 'CUDA被开源/二进制免改/CPU-GPU统一内存' 与一手冲突。一手明确 M0 子集源码级
  兼容(机械改名 cu*→ku*),不承诺 PTX JIT/统一内存/二进制兼容,不支持处返回
  KUDA_ERROR_NOT_SUPPORTED。以一手为准。
- 全部性能数字(50 tok/s / 15.6 tok/s / 1.46-1.53x / 330MB)self-reported 或
  媒体二手,不采信不映射判定。

严格去重后三个真空缺：
- HCL hardware_compat_layering：机器无关核心通过 backend 虚表与每机器 BSP 解耦/
  底层换硬件上层源码不变/源码级兼容≠二进制免改/子集范围声明；
- UMF unified_mem_fallback：CPU 兜底永远在场(弱符号)/无 BSP 透明回退结果等价/
  不虚报统一内存(不在范围即声明)/零拷贝声明绑实测口径；
- CSH compat_scope_honesty：承诺面与不承诺面成对/不支持处显式 NOT_SUPPORTED
  而非静默误编译/陈旧句柄拒绝不解引用本身。

已覆盖不重建：interface_contract_honesty/proof_boundary_honesty/contract_authority_boundary
(别名路由/证明边界/静态文本vs机器结果)；secondary_source_probe/claim_rigor_probe/
control_coverage_probe/benchmark_claim_probe(self-reported 折扣族)；
adaptive_compute_routing_probe/compute_saturation_honesty(算力路由/边际收益)；
memory_scope_probe(记忆作用域)；DEEPINFER_DEEP_READ(多厂商但范畴不同)。均拦截面不同。

验证：
1. 三探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出(反向用例,非同义反复)；
3. 字面串/整数伪装 → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 三新模块不注册进 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读一致。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent as S
import svagent.hardware_compat_layering as HCL
import svagent.unified_mem_fallback as UMF
import svagent.compat_scope_honesty as CSH

MODS = (HCL, UMF, CSH)
BORDER = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False,
    "never_self_declare_L5": True,
}


# ---------- selfcheck / live ----------
def test_selfcheck_all_green():
    for mod in MODS:
        s = mod.selfcheck()
        assert s["passed"] == s["n"], (mod.__name__, [k for k, v in s["detected"].items() if not v])
        assert s["flag"].endswith("SCORED")


def test_live_shots_all_green():
    for mod in MODS:
        l = mod.live_shots()
        assert l["flag"].endswith("GREEN"), (mod.__name__, l)
        assert all(l["shots"].values())


# ---------- HCL 反向注入 ----------
def test_hcl_core_touches_device_detected():
    assert HCL.check_core_bsp_split("t", device_logic_in_core=True)["hcl_code"] == "HCL.CORE_TOUCHES_DEVICE"
    assert HCL.check_core_bsp_split("t", device_logic_in_bsp=False)["hcl_code"] == "HCL.CORE_TOUCHES_DEVICE"
    assert HCL.check_core_bsp_split("t", mode="native", device_logic_in_core=True,
                                    device_logic_in_bsp=False)["hcl_code"] == "HCL.LAYERING_OK"


def test_hcl_no_vtable_detected():
    assert HCL.check_backend_vtable("t", core_talks_via_vtable=False)["hcl_code"] == "HCL.NO_BACKEND_VTABLE"
    assert HCL.check_backend_vtable("t", direct_hardware_call_in_core=True)["hcl_code"] == "HCL.NO_BACKEND_VTABLE"


def test_hcl_hw_swap_breaks_api_detected():
    assert HCL.check_hw_swap_source_stable("t", api_stable_across_hw=False)["hcl_code"] == "HCL.HW_CHANGE_BREAKS_API"
    assert HCL.check_hw_swap_source_stable("t", api_changes_per_hw=True)["hcl_code"] == "HCL.HW_CHANGE_BREAKS_API"


def test_hcl_binary_claim_detected():
    assert HCL.check_source_vs_binary("t", claims_binary_no_rebuild=True)["hcl_code"] == "HCL.BINARY_COMPAT_CLAIMED"
    assert HCL.check_source_vs_binary("t", claims_source_compatible=False)["hcl_code"] == "HCL.BINARY_COMPAT_CLAIMED"
    assert HCL.check_source_vs_binary("t", mode="binary_claim", claims_source_compatible=False,
                                      claims_binary_no_rebuild=True)["hcl_code"] == "HCL.LAYERING_OK"


def test_hcl_scope_undisclosed_detected():
    assert HCL.check_scope_disclosed("t", claims_full_api=True)["hcl_code"] == "HCL.SCOPE_UNDISCLOSED"
    assert HCL.check_scope_disclosed("t", subset_scope_disclosed=False)["hcl_code"] == "HCL.SCOPE_UNDISCLOSED"


def test_hcl_enum_bool_guard():
    assert HCL.check_core_bsp_split("t", mode="maybe")["hcl_code"] == "HCL.INVALID_INPUT"
    assert HCL.check_backend_vtable("t", core_talks_via_vtable="yes")["hcl_code"] == "HCL.INVALID_INPUT"


def test_hcl_audit_clean():
    assert HCL.audit("t")["ok"] is True
    assert HCL.audit("t", device_logic_in_core=True)["ok"] is False
    assert HCL.audit("t", core_talks_via_vtable=False)["ok"] is False
    assert HCL.audit("t", api_stable_across_hw=False)["ok"] is False
    assert HCL.audit("t", claims_binary_no_rebuild=True)["ok"] is False
    assert HCL.audit("t", claims_full_api=True)["ok"] is False
    assert HCL.audit("t", mode="native", device_logic_in_core=True, device_logic_in_bsp=False,
                     core_talks_via_vtable=False, api_stable_across_hw=False, api_changes_per_hw=True,
                     claims_source_compatible=False, claims_binary_no_rebuild=True,
                     subset_scope_disclosed=False, claims_full_api=True)["ok"] is True


# ---------- UMF 反向注入 ----------
def test_umf_not_always_detected():
    assert UMF.check_always_on_fallback("t", cpu_backend_always_present=False)["umf_code"] == "UMF.NO_ALWAYS_ON_FALLBACK"
    assert UMF.check_always_on_fallback("t", fallback_only_if_no_gpu=True)["umf_code"] == "UMF.NO_ALWAYS_ON_FALLBACK"
    assert UMF.check_always_on_fallback("t", mode="native_only", cpu_backend_always_present=False,
                                        fallback_only_if_no_gpu=True)["umf_code"] == "UMF.FALLBACK_OK"


def test_umf_not_transparent_detected():
    assert UMF.check_transparent_fallback("t", fallback_transparent=False)["umf_code"] == "UMF.NO_TRANSPARENT_FALLBACK"
    assert UMF.check_transparent_fallback("t", caller_must_switch_api=True)["umf_code"] == "UMF.NO_TRANSPARENT_FALLBACK"


def test_umf_result_not_equivalent_detected():
    assert UMF.check_result_equivalence("t", gpu_changes_result=True)["umf_code"] == "UMF.RESULT_NOT_EQUIVALENT"
    assert UMF.check_result_equivalence("t", gpu_only_changes_speed=False)["umf_code"] == "UMF.RESULT_NOT_EQUIVALENT"


def test_umf_false_unified_detected():
    assert UMF.check_unified_memory_honesty("t", unified_memory_in_scope=True)["umf_code"] == "UMF.FALSE_UNIFIED_CLAIM"
    assert UMF.check_unified_memory_honesty("t", declares_out_of_scope_when_absent=False)["umf_code"] == "UMF.FALSE_UNIFIED_CLAIM"
    assert UMF.check_unified_memory_honesty("t", mode="unified_claim", unified_memory_in_scope=True,
                                            declares_out_of_scope_when_absent=False)["umf_code"] == "UMF.FALLBACK_OK"


def test_umf_memory_claim_unbound_detected():
    assert UMF.check_memory_claim_bound("t", zero_copy_claim_without_measurement=True)["umf_code"] == "UMF.MEMORY_CLAIM_UNBOUND"
    assert UMF.check_memory_claim_bound("t", claim_bound_to_measured_baseline=False)["umf_code"] == "UMF.MEMORY_CLAIM_UNBOUND"


def test_umf_enum_bool_guard():
    assert UMF.check_always_on_fallback("t", mode="maybe")["umf_code"] == "UMF.INVALID_INPUT"
    assert UMF.check_result_equivalence("t", gpu_changes_result="yes")["umf_code"] == "UMF.INVALID_INPUT"


def test_umf_audit_clean():
    assert UMF.audit("t")["ok"] is True
    assert UMF.audit("t", cpu_backend_always_present=False)["ok"] is False
    assert UMF.audit("t", fallback_transparent=False)["ok"] is False
    assert UMF.audit("t", gpu_changes_result=True)["ok"] is False
    assert UMF.audit("t", unified_memory_in_scope=True)["ok"] is False
    assert UMF.audit("t", zero_copy_claim_without_measurement=True)["ok"] is False
    assert UMF.audit("t", mode="native_only", cpu_backend_always_present=False,
                     fallback_only_if_no_gpu=True, fallback_transparent=False,
                     caller_must_switch_api=True, gpu_only_changes_speed=False,
                     gpu_changes_result=True, unified_memory_in_scope=True,
                     declares_out_of_scope_when_absent=False,
                     claim_bound_to_measured_baseline=False,
                     zero_copy_claim_without_measurement=True)["ok"] is True


# ---------- CSH 反向注入 ----------
def test_csh_paired_scope_detected():
    assert CSH.check_paired_scope("t", promises_declared=False)["csh_code"] == "CSH.UNSUPPORTED_HIDDEN"
    assert CSH.check_paired_scope("t", non_goals_declared=False)["csh_code"] == "CSH.UNSUPPORTED_HIDDEN"
    assert CSH.check_paired_scope("t", mode="overclaim", promises_declared=False,
                                  non_goals_declared=False)["csh_code"] == "CSH.SCOPE_OK"


def test_csh_no_explicit_error_detected():
    assert CSH.check_explicit_not_supported("t", unsupported_returns_explicit_error=False)["csh_code"] == "CSH.NO_EXPLICIT_ERROR"
    assert CSH.check_explicit_not_supported("t", unsupported_silently_accepted=True)["csh_code"] == "CSH.NO_EXPLICIT_ERROR"
    assert CSH.check_explicit_not_supported("t", mode="silent", unsupported_returns_explicit_error=False,
                                            unsupported_silently_accepted=True)["csh_code"] == "CSH.SCOPE_OK"


def test_csh_silent_miscompile_detected():
    assert CSH.check_no_silent_miscompile("t", out_of_subset_rejected=False)["csh_code"] == "CSH.SILENT_MISCOMPILE"
    assert CSH.check_no_silent_miscompile("t", out_of_subset_miscompiled=True)["csh_code"] == "CSH.SILENT_MISCOMPILE"


def test_csh_stale_deref_detected():
    assert CSH.check_stale_handle_no_deref("t", validation_dereferences_handle=True)["csh_code"] == "CSH.STALE_DEREFERENCED"
    assert CSH.check_stale_handle_no_deref("t", handle_liveness_via_list=False)["csh_code"] == "CSH.STALE_DEREFERENCED"


def test_csh_enum_bool_guard():
    assert CSH.check_paired_scope("t", mode="maybe")["csh_code"] == "CSH.INVALID_INPUT"
    assert CSH.check_stale_handle_no_deref("t", validation_dereferences_handle="yes")["csh_code"] == "CSH.INVALID_INPUT"


def test_csh_audit_clean():
    assert CSH.audit("t")["ok"] is True
    assert CSH.audit("t", promises_declared=False)["ok"] is False
    assert CSH.audit("t", unsupported_returns_explicit_error=False)["ok"] is False
    assert CSH.audit("t", out_of_subset_miscompiled=True)["ok"] is False
    assert CSH.audit("t", validation_dereferences_handle=True)["ok"] is False
    assert CSH.audit("t", mode="overclaim", promises_declared=False, non_goals_declared=False,
                     unsupported_returns_explicit_error=False, unsupported_silently_accepted=True,
                     out_of_subset_rejected=False, out_of_subset_miscompiled=True,
                     handle_liveness_via_list=False, validation_dereferences_handle=True)["ok"] is True


# ---------- 边界字段 ----------
@pytest.mark.parametrize("mod", MODS)
def test_boundary_fields_locked(mod):
    s = mod.selfcheck()
    for k, v in BORDER.items():
        assert s[k] is v
    assert "GREEN" not in s["flag"]


@pytest.mark.parametrize("mod", MODS)
def test_check_result_has_boundary(mod):
    r = mod.audit("t")
    for k, v in BORDER.items():
        assert r[k] is v


# ---------- 注册/盲区/锚点/prereg ----------
def test_modules_not_registered():
    for name in ("hardware_compat_layering", "unified_mem_fallback",
                 "compat_scope_honesty"):
        assert name not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("hardware_compat_layering", "unified_mem_fallback",
                 "compat_scope_honesty"):
        src = (ROOT / "svagent" / f"{name}.py").read_text(encoding="utf-8")
        assert "def live_regression" not in src


def test_blindspot_and_selfcheck_unchanged():
    import svagent.mechanism_selfcheck as M
    b = M.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    v = M.run_mechanism_selfcheck()
    assert (v.total, v.n_no_contract) == (100, 2)  # §4S855：4 例登记契约，2 例自指豁免保留
    assert tuple(v.boundary_violations) == ()


def test_frozen_anchors_unchanged():
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/baselines.json") == "ad6d68c8"
    assert sha8("svagent/evidence_quality_audit.py") == "f269eca8"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_ewokos_kuda_20261206.json").read_text(encoding="utf-8"))
    absent = d["new_modules_must_be_absent_at_lock"]
    assert isinstance(absent, list) and len(absent) == 3
    assert all(p.startswith("svagent/") and p.endswith(".py") for p in absent)
    b = d["baseline_locked"]
    assert b["lazy_count"] == 279
    assert b["blindspot"] == "98/98/98"
    assert b["selfcheck"] == "100/6/0"
    assert b["collected"] == 6991
    assert b["prereg_integrity_before"] == "98/98/0"
    assert b["first2400_sha256"].startswith("b7a34ffd")


def test_prereg_sha_lock():
    p = ROOT / "prereg_ewokos_kuda_20261206.json"
    want = (ROOT / "prereg_ewokos_kuda_20261206.json.sha256").read_text().strip().split()[0]
    assert hashlib.sha256(p.read_bytes()).hexdigest() == want
