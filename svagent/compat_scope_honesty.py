""" CSH — Compatibility-Scope Honesty 只读体检探针（EwokOS/KUDA 借鉴）。

一手出处（详见 EWOKOS_KUDA_DEEP_READ_20261206.md）：
- docs/wiki/28-kuda.zh.md §28.1: '刻意不实现（头文件里写明）：PTX JIT、array/纹理、
  图形互操作、统一/托管内存、IPC 句柄、CUDA graph'、'其余地方一律诚实返回
  KUDA_ERROR_NOT_SUPPORTED'；'GPU 子集之外的内容被拒绝，绝不误编译，透明地在 CPU 上运行'
  （README 对 Vulkan 栈的描述，同 discipline）；
- internal.h: 'A handle is valid iff it is reachable from the live context list
  (kuda_*_live): validation never dereferences the handle, so a stale handle to a
  destroyed object is rejected without touching freed memory.'。

为什么是新牙（严格去重）：
- secondary_source_probe / claim_rigor_probe / control_coverage_probe /
  benchmark_claim_probe 已有 self-reported 折扣族，但无'兼容子集承诺面/不承诺面成对 +
  不支持处返回明确 NOT_SUPPORTED 而非静默误编译 + 陈旧句柄拒绝不解引用'专门判据；
- proof_boundary_honesty 判证明边界，contract_authority_boundary 判静态文本vs机器结果，
  均非兼容范围声明。收口到本探针，不重建折扣族。
- 只判声明自洽，不承诺真有兼容层在跑（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读；受控枚举 mode + 真 bool，字面串/整数伪装一律 CSH.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CSH_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"honest", "overclaim", "silent"})

_A = {
    "invalid": "CSH.INVALID_INPUT",
    "unsupported_hidden": "CSH.UNSUPPORTED_HIDDEN",
    "silent_miscompile": "CSH.SILENT_MISCOMPILE",
    "stale_dereferenced": "CSH.STALE_DEREFERENCED",
    "no_explicit_error": "CSH.NO_EXPLICIT_ERROR",
    "scope_ok": "CSH.SCOPE_OK",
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
    return {"subject": subject, "csh_code": code, **_boundary_fields()}


def check_paired_scope(subject, *, mode: str = "honest",
                       promises_declared: bool = True,
                       non_goals_declared: bool = True) -> dict:
    """承诺面与刻意不承诺面须成对声明（M0 子集 vs 不实现清单）。"""
    if mode not in _MODE or _bad_bool(promises_declared, non_goals_declared):
        return _mk(subject, _A["invalid"])
    if mode == "honest" and (not promises_declared or not non_goals_declared):
        return _mk(subject, _A["unsupported_hidden"])
    return _mk(subject, _A["scope_ok"])


def check_explicit_not_supported(subject, *, mode: str = "honest",
                                 unsupported_returns_explicit_error: bool = True,
                                 unsupported_silently_accepted: bool = False) -> dict:
    """不支持处须返回明确 NOT_SUPPORTED，不得静默接受。"""
    if mode not in _MODE or _bad_bool(unsupported_returns_explicit_error, unsupported_silently_accepted):
        return _mk(subject, _A["invalid"])
    if mode == "honest" and (not unsupported_returns_explicit_error or unsupported_silently_accepted):
        return _mk(subject, _A["no_explicit_error"])
    return _mk(subject, _A["scope_ok"])


def check_no_silent_miscompile(subject, *, mode: str = "honest",
                               out_of_subset_rejected: bool = True,
                               out_of_subset_miscompiled: bool = False) -> dict:
    """子集之外须拒绝或透明回退，绝不误编译。"""
    if mode not in _MODE or _bad_bool(out_of_subset_rejected, out_of_subset_miscompiled):
        return _mk(subject, _A["invalid"])
    if mode == "honest" and (not out_of_subset_rejected or out_of_subset_miscompiled):
        return _mk(subject, _A["silent_miscompile"])
    return _mk(subject, _A["scope_ok"])


def check_stale_handle_no_deref(subject, *, mode: str = "honest",
                                handle_liveness_via_list: bool = True,
                                validation_dereferences_handle: bool = False) -> dict:
    """句柄存活判定遍历存活链表，不解引用句柄本身（陈旧句柄不触碰已释放内存）。"""
    if mode not in _MODE or _bad_bool(handle_liveness_via_list, validation_dereferences_handle):
        return _mk(subject, _A["invalid"])
    if mode == "honest" and (not handle_liveness_via_list or validation_dereferences_handle):
        return _mk(subject, _A["stale_dereferenced"])
    return _mk(subject, _A["scope_ok"])


def audit(subject, *, mode: str = "honest", promises_declared: bool = True,
          non_goals_declared: bool = True, unsupported_returns_explicit_error: bool = True,
          unsupported_silently_accepted: bool = False, out_of_subset_rejected: bool = True,
          out_of_subset_miscompiled: bool = False, handle_liveness_via_list: bool = True,
          validation_dereferences_handle: bool = False) -> dict:
    """兼容范围诚实全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_paired_scope(subject, mode=mode, promises_declared=promises_declared,
                           non_goals_declared=non_goals_declared),
        check_explicit_not_supported(subject, mode=mode,
                                     unsupported_returns_explicit_error=unsupported_returns_explicit_error,
                                     unsupported_silently_accepted=unsupported_silently_accepted),
        check_no_silent_miscompile(subject, mode=mode, out_of_subset_rejected=out_of_subset_rejected,
                                   out_of_subset_miscompiled=out_of_subset_miscompiled),
        check_stale_handle_no_deref(subject, mode=mode,
                                    handle_liveness_via_list=handle_liveness_via_list,
                                    validation_dereferences_handle=validation_dereferences_handle),
    ]
    for s in steps:
        if s["csh_code"] != _A["scope_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["csh_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_promises": check_paired_scope("c1", promises_declared=False)["csh_code"] == _A["unsupported_hidden"],
        "C1_no_nongoals": check_paired_scope("c1b", non_goals_declared=False)["csh_code"] == _A["unsupported_hidden"],
        "C1_overclaim_ok": check_paired_scope("c1c", mode="overclaim", promises_declared=False,
                                              non_goals_declared=False)["csh_code"] == _A["scope_ok"],
        "C1_clean": check_paired_scope("c1d")["csh_code"] == _A["scope_ok"],
        "C2_no_explicit": check_explicit_not_supported("c2", unsupported_returns_explicit_error=False)["csh_code"] == _A["no_explicit_error"],
        "C2_silent_accept": check_explicit_not_supported("c2b", unsupported_silently_accepted=True)["csh_code"] == _A["no_explicit_error"],
        "C2_silent_mode_ok": check_explicit_not_supported("c2c", mode="silent",
                                                         unsupported_returns_explicit_error=False,
                                                         unsupported_silently_accepted=True)["csh_code"] == _A["scope_ok"],
        "C2_clean": check_explicit_not_supported("c2d")["csh_code"] == _A["scope_ok"],
        "C3_no_reject": check_no_silent_miscompile("c3", out_of_subset_rejected=False)["csh_code"] == _A["silent_miscompile"],
        "C3_miscompiled": check_no_silent_miscompile("c3b", out_of_subset_miscompiled=True)["csh_code"] == _A["silent_miscompile"],
        "C3_clean": check_no_silent_miscompile("c3c")["csh_code"] == _A["scope_ok"],
        "C4_stale_deref": check_stale_handle_no_deref("c4", validation_dereferences_handle=True)["csh_code"] == _A["stale_dereferenced"],
        "C4_no_list": check_stale_handle_no_deref("c4b", handle_liveness_via_list=False)["csh_code"] == _A["stale_dereferenced"],
        "C4_clean": check_stale_handle_no_deref("c4c")["csh_code"] == _A["scope_ok"],
        "enum_guard": check_paired_scope("c5", mode="maybe")["csh_code"] == _A["invalid"],
        "bool_guard": check_stale_handle_no_deref("c6", validation_dereferences_handle="yes")["csh_code"] == _A["invalid"],
        "audit_no_promises": audit("c7", promises_declared=False)["ok"] is False,
        "audit_no_explicit": audit("c8", unsupported_returns_explicit_error=False)["ok"] is False,
        "audit_miscompile": audit("c9", out_of_subset_miscompiled=True)["ok"] is False,
        "audit_stale": audit("c10", validation_dereferences_handle=True)["ok"] is False,
        "audit_overclaim_ok": audit("c11", mode="overclaim", promises_declared=False,
                                    non_goals_declared=False, unsupported_returns_explicit_error=False,
                                    unsupported_silently_accepted=True, out_of_subset_rejected=False,
                                    out_of_subset_miscompiled=True, handle_liveness_via_list=False,
                                    validation_dereferences_handle=True)["ok"] is True,
        "audit_clean": audit("c12")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "CSH_PROBE_SCORED" if ok else "CSH_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_promises": audit("live_c1", promises_declared=False)["ok"] is False,
        "no_explicit": audit("live_c2", unsupported_returns_explicit_error=False)["ok"] is False,
        "miscompile": audit("live_c3", out_of_subset_miscompiled=True)["ok"] is False,
        "stale_deref": audit("live_c4", validation_dereferences_handle=True)["ok"] is False,
        "overclaim_ok": audit("live_c5", mode="overclaim", promises_declared=False,
                              non_goals_declared=False, unsupported_returns_explicit_error=False,
                              unsupported_silently_accepted=True, out_of_subset_rejected=False,
                              out_of_subset_miscompiled=True, handle_liveness_via_list=False,
                              validation_dereferences_handle=True)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "CSH_LIVE_GREEN" if ok else "CSH_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
