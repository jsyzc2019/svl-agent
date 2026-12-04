"""外部重算引擎退出码守卫（P1 H-03）。

工作流在读取 result.json 之前必须调用本模块：引擎非零退出意味着本次重算失败，
旧 result.json 不得被当作外部证据。纯函数、只读、不进判定。
"""
from __future__ import annotations

import os


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def engine_exit_guard(returncode: int, result_path: str | None = None) -> dict:
    """返回是否允许读取本次重算结果；非零退出一律拒绝。"""
    if not isinstance(returncode, int) or isinstance(returncode, bool):
        out = {"flag": "ENGINE_EXIT_INVALID", "read_result_allowed": False,
               "reason": "returncode 须为整数", "returncode": None}
        out.update(_boundary_fields())
        return out
    stale_exists = bool(result_path and os.path.isfile(result_path))
    ok = returncode == 0
    out = {
        "flag": "ENGINE_EXIT_ZERO" if ok else "ENGINE_EXIT_NONZERO__STALE_RESULT_REFUSED",
        "read_result_allowed": ok,
        "returncode": returncode,
        "stale_result_exists": stale_exists,
        "reason": "引擎成功，可读取本次结果" if ok else
                  "引擎非零退出；旧 result.json 不得被读取或写入外部裁决",
    }
    out.update(_boundary_fields())
    return out


def selfcheck() -> dict:
    """只读自检：零退出放行、非零退出拒读、非法入参拒判。

    刻意不命名为 live_regression：本守卫不是 100 项机制自检入口，
    避免改变 LIVE_SELFCHECK 的既有计数与盲区守恒。
    """
    g0 = engine_exit_guard(0)
    g7 = engine_exit_guard(7, "/nonexistent/result.json")
    gb = engine_exit_guard("0")
    checks = {
        "zero_allowed": g0["read_result_allowed"] is True and g0["flag"] == "ENGINE_EXIT_ZERO",
        "nonzero_refused": g7["read_result_allowed"] is False
                           and g7["flag"] == "ENGINE_EXIT_NONZERO__STALE_RESULT_REFUSED",
        "bad_input_refused": gb["read_result_allowed"] is False and gb["flag"] == "ENGINE_EXIT_INVALID",
        "boundary_fields": all(g[k] is v for k, v in _boundary_fields().items() for g in (g0, g7, gb)),
    }
    return {"probe": "external_recompute_guard", "flag": "EXTERNAL_RECOMPUTE_GUARD_READY"
            if all(checks.values()) else "EXTERNAL_RECOMPUTE_GUARD_GAP",
            "checks": checks, "ok": all(checks.values()), **_boundary_fields()}
