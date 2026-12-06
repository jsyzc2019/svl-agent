""" HCL — Hardware-Compatibility Layering 只读体检探针（EwokOS/KUDA 借鉴）。

一手出处（详见 EWOKOS_KUDA_DEEP_READ_20261206.md）：
- github.com/MisaZhu/ewokos projects/kuda/libs/kuda/src/internal.h:
  'The core owns handle validation, object lifetime and launch parameter
   packing. Everything touching a device or an image format lives in a BSP
   library (libkudabsp.a, built per machine)'；struct kuda_backend 虚表 27 函数指针；
- docs/wiki/28-kuda.zh.md §28.1: '只有前缀从 cu*/CU_* 换成 ku*/KU_（一次机械改名）。
  没有 PTX JIT，也不承诺超出各 BSP 接受范围的 NVIDIA 二进制兼容；契约是一个
  定义清晰子集的源码兼容，其余地方一律诚实返回 KUDA_ERROR_NOT_SUPPORTED'。

为什么是新牙（严格去重）：
- interface_contract_honesty.alias_route_truth 判 API 别名≠实际后端路由，
  非'机器无关核心通过虚表与每机器 BSP 解耦'；
- proof_boundary_honesty 判证明边界披露，contract_authority_boundary 判静态文本
  vs 机器结果，均非兼容层级与可移植性声明；
- DEEPINFER_DEEP_READ 记多厂商加速器但明言范畴不同只借不变量，不重建。
- 只判声明自洽，不承诺真有 GPU/兼容层在跑（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 HCL.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag HCL_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"layered", "native", "binary_claim"})

_A = {
    "invalid": "HCL.INVALID_INPUT",
    "core_touches_device": "HCL.CORE_TOUCHES_DEVICE",
    "no_backend_vtable": "HCL.NO_BACKEND_VTABLE",
    "hw_change_breaks_api": "HCL.HW_CHANGE_BREAKS_API",
    "binary_compat_claimed": "HCL.BINARY_COMPAT_CLAIMED",
    "scope_undisclosed": "HCL.SCOPE_UNDISCLOSED",
    "layering_ok": "HCL.LAYERING_OK",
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
    return {"subject": subject, "hcl_code": code, **_boundary_fields()}


def check_core_bsp_split(subject, *, mode: str = "layered",
                         device_logic_in_core: bool = False,
                         device_logic_in_bsp: bool = True) -> dict:
    """设备/镜像格式逻辑须住 BSP，核心只管句柄/生命周期/参数打包。"""
    if mode not in _MODE or _bad_bool(device_logic_in_core, device_logic_in_bsp):
        return _mk(subject, _A["invalid"])
    if mode == "layered" and (device_logic_in_core or not device_logic_in_bsp):
        return _mk(subject, _A["core_touches_device"])
    return _mk(subject, _A["layering_ok"])


def check_backend_vtable(subject, *, mode: str = "layered",
                         core_talks_via_vtable: bool = True,
                         direct_hardware_call_in_core: bool = False) -> dict:
    """核心只通过 backend 虚表与后端对话，不在核心直连硬件。"""
    if mode not in _MODE or _bad_bool(core_talks_via_vtable, direct_hardware_call_in_core):
        return _mk(subject, _A["invalid"])
    if mode == "layered" and (not core_talks_via_vtable or direct_hardware_call_in_core):
        return _mk(subject, _A["no_backend_vtable"])
    return _mk(subject, _A["layering_ok"])


def check_hw_swap_source_stable(subject, *, mode: str = "layered",
                                api_stable_across_hw: bool = True,
                                api_changes_per_hw: bool = False) -> dict:
    """底层换 GPU 上层源码不变（源码级兼容的可移植性主张）。"""
    if mode not in _MODE or _bad_bool(api_stable_across_hw, api_changes_per_hw):
        return _mk(subject, _A["invalid"])
    if mode == "layered" and (not api_stable_across_hw or api_changes_per_hw):
        return _mk(subject, _A["hw_change_breaks_api"])
    return _mk(subject, _A["layering_ok"])


def check_source_vs_binary(subject, *, mode: str = "layered",
                           claims_source_compatible: bool = True,
                           claims_binary_no_rebuild: bool = False) -> dict:
    """源码级兼容与二进制免改须严格区分，不得混为一谈。"""
    if mode not in _MODE or _bad_bool(claims_source_compatible, claims_binary_no_rebuild):
        return _mk(subject, _A["invalid"])
    if mode == "layered" and (not claims_source_compatible or claims_binary_no_rebuild):
        return _mk(subject, _A["binary_compat_claimed"])
    return _mk(subject, _A["layering_ok"])


def check_scope_disclosed(subject, *, mode: str = "layered",
                          subset_scope_disclosed: bool = True,
                          claims_full_api: bool = False) -> dict:
    """须声明是定义清晰的子集兼容，不冒充完整 API。"""
    if mode not in _MODE or _bad_bool(subset_scope_disclosed, claims_full_api):
        return _mk(subject, _A["invalid"])
    if mode == "layered" and (not subset_scope_disclosed or claims_full_api):
        return _mk(subject, _A["scope_undisclosed"])
    return _mk(subject, _A["layering_ok"])


def audit(subject, *, mode: str = "layered", device_logic_in_core: bool = False,
          device_logic_in_bsp: bool = True, core_talks_via_vtable: bool = True,
          direct_hardware_call_in_core: bool = False, api_stable_across_hw: bool = True,
          api_changes_per_hw: bool = False, claims_source_compatible: bool = True,
          claims_binary_no_rebuild: bool = False, subset_scope_disclosed: bool = True,
          claims_full_api: bool = False) -> dict:
    """分层+源码级兼容全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_core_bsp_split(subject, mode=mode, device_logic_in_core=device_logic_in_core,
                             device_logic_in_bsp=device_logic_in_bsp),
        check_backend_vtable(subject, mode=mode, core_talks_via_vtable=core_talks_via_vtable,
                             direct_hardware_call_in_core=direct_hardware_call_in_core),
        check_hw_swap_source_stable(subject, mode=mode, api_stable_across_hw=api_stable_across_hw,
                                    api_changes_per_hw=api_changes_per_hw),
        check_source_vs_binary(subject, mode=mode, claims_source_compatible=claims_source_compatible,
                               claims_binary_no_rebuild=claims_binary_no_rebuild),
        check_scope_disclosed(subject, mode=mode, subset_scope_disclosed=subset_scope_disclosed,
                              claims_full_api=claims_full_api),
    ]
    for s in steps:
        if s["hcl_code"] != _A["layering_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["hcl_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_core_touches": check_core_bsp_split("c1", device_logic_in_core=True)["hcl_code"] == _A["core_touches_device"],
        "C1_no_bsp": check_core_bsp_split("c1b", device_logic_in_bsp=False)["hcl_code"] == _A["core_touches_device"],
        "C1_native_ok": check_core_bsp_split("c1c", mode="native", device_logic_in_core=True,
                                            device_logic_in_bsp=False)["hcl_code"] == _A["layering_ok"],
        "C1_clean": check_core_bsp_split("c1d")["hcl_code"] == _A["layering_ok"],
        "C2_no_vtable": check_backend_vtable("c2", core_talks_via_vtable=False)["hcl_code"] == _A["no_backend_vtable"],
        "C2_direct_hw": check_backend_vtable("c2b", direct_hardware_call_in_core=True)["hcl_code"] == _A["no_backend_vtable"],
        "C2_clean": check_backend_vtable("c2c")["hcl_code"] == _A["layering_ok"],
        "C3_api_breaks": check_hw_swap_source_stable("c3", api_stable_across_hw=False)["hcl_code"] == _A["hw_change_breaks_api"],
        "C3_per_hw": check_hw_swap_source_stable("c3b", api_changes_per_hw=True)["hcl_code"] == _A["hw_change_breaks_api"],
        "C3_clean": check_hw_swap_source_stable("c3c")["hcl_code"] == _A["layering_ok"],
        "C4_binary_claim": check_source_vs_binary("c4", claims_binary_no_rebuild=True)["hcl_code"] == _A["binary_compat_claimed"],
        "C4_no_source": check_source_vs_binary("c4b", claims_source_compatible=False)["hcl_code"] == _A["binary_compat_claimed"],
        "C4_binary_mode_ok": check_source_vs_binary("c4c", mode="binary_claim",
                                                    claims_source_compatible=False,
                                                    claims_binary_no_rebuild=True)["hcl_code"] == _A["layering_ok"],
        "C4_clean": check_source_vs_binary("c4d")["hcl_code"] == _A["layering_ok"],
        "C5_full_api": check_scope_disclosed("c5", claims_full_api=True)["hcl_code"] == _A["scope_undisclosed"],
        "C5_no_scope": check_scope_disclosed("c5b", subset_scope_disclosed=False)["hcl_code"] == _A["scope_undisclosed"],
        "C5_clean": check_scope_disclosed("c5c")["hcl_code"] == _A["layering_ok"],
        "enum_guard": check_core_bsp_split("c6", mode="maybe")["hcl_code"] == _A["invalid"],
        "bool_guard": check_backend_vtable("c7", core_talks_via_vtable="yes")["hcl_code"] == _A["invalid"],
        "audit_core": audit("c8", device_logic_in_core=True)["ok"] is False,
        "audit_vtable": audit("c9", core_talks_via_vtable=False)["ok"] is False,
        "audit_api_break": audit("c10", api_stable_across_hw=False)["ok"] is False,
        "audit_binary": audit("c11", claims_binary_no_rebuild=True)["ok"] is False,
        "audit_full": audit("c12", claims_full_api=True)["ok"] is False,
        "audit_native_ok": audit("c13", mode="native", device_logic_in_core=True,
                                 device_logic_in_bsp=False, core_talks_via_vtable=False,
                                 api_stable_across_hw=False, api_changes_per_hw=True,
                                 claims_source_compatible=False, claims_binary_no_rebuild=True,
                                 subset_scope_disclosed=False, claims_full_api=True)["ok"] is True,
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
    return {"flag": "HCL_PROBE_SCORED" if ok else "HCL_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "core_touches": audit("live_c1", device_logic_in_core=True)["ok"] is False,
        "no_vtable": audit("live_c2", core_talks_via_vtable=False)["ok"] is False,
        "api_break": audit("live_c3", api_stable_across_hw=False)["ok"] is False,
        "binary_claim": audit("live_c4", claims_binary_no_rebuild=True)["ok"] is False,
        "full_api": audit("live_c5", claims_full_api=True)["ok"] is False,
        "native_ok": audit("live_c6", mode="native", device_logic_in_core=True,
                           device_logic_in_bsp=False, core_talks_via_vtable=False,
                           api_stable_across_hw=False, api_changes_per_hw=True,
                           claims_source_compatible=False, claims_binary_no_rebuild=True,
                           subset_scope_disclosed=False, claims_full_api=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "HCL_LIVE_GREEN" if ok else "HCL_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
