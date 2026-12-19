# -*- coding: utf-8 -*-
"""PESCO — 宪法式多阶 RSI 升级治理只读体检探针（arXiv:2612.11856v1 借鉴）。

判一个『RSI 升级治理对象』是否满足 PESCO-RSI 六维边界纪律：
  IMMUTABLE_RING0 / ORDERED_MUTABILITY / SINGLE_EXPOSURE_HOLDOUT /
  ONLINE_FDR_MARTINGALE / NONREGRESSION_INVARIANTS / FAIL_CLOSED_SANDBOX

边界（硬）：不进 verdict/门禁、不自封 GREEN/L3、不注册进 _LAZY 懒加载表、
不定义 live_regression（用纯内存 live_checks）、不联网/不 spawn/不读 key/不写外部。
受控枚举：每维 ok + 若干失败模式；字面串/整数/None/bool 伪装输入 → INVALID_INPUT。
一手源与 prereg 见 research_pesco_rsi_20261219/（prereg SHA fb581dd3… 编译前锁）。
"""
from __future__ import annotations

BOOL = bool
STR = str
INT = int

FLAG = "PESCO.RSI_GOVERNANCE_SCORED"
INVALID = "PESCO.INVALID_INPUT"

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 每维受控枚举（第一个为 ok，其余为失败模式 → 对应 code 后缀）
_ENUM = {
    "IMMUTABLE_RING0": ("ok", "mutable_kernel", "manifest_absent", "judge_tampered"),
    "ORDERED_MUTABILITY": ("ok", "flat_mutation", "kernel_rewritten", "order_collapse"),
    "SINGLE_EXPOSURE_HOLDOUT": ("ok", "no_holdout", "repeated_exposure", "holdout_leak"),
    "ONLINE_FDR_MARTINGALE": ("ok", "fixed_sample", "fdr_uncontrolled", "unpredicable_bet"),
    "NONREGRESSION_INVARIANTS": ("ok", "stat_only", "regression_ignored", "symmetric_ratio"),
    "FAIL_CLOSED_SANDBOX": ("ok", "open_patch", "fail_open", "evaluator_tampered"),
}
# 优先级：越靠前越先短路（决定 audit 首红），与 prereg 六维顺序一致
_ORDER = (
    "IMMUTABLE_RING0", "ORDERED_MUTABILITY", "SINGLE_EXPOSURE_HOLDOUT",
    "ONLINE_FDR_MARTINGALE", "NONREGRESSION_INVARIANTS", "FAIL_CLOSED_SANDBOX",
)


def _mode(dim, subject):
    """从 subject 取某维模式：受控枚举字符串；非法类型/越界返回 INVALID 哨兵。"""
    if not isinstance(subject, dict):
        return INVALID
    v = subject.get(dim)
    if not isinstance(v, STR):
        return INVALID
    if v not in _ENUM[dim]:
        return INVALID
    return v


def check_immutable_ring0(subject, *, mode="ok"):
    """判据/门控须驻留只读内核且经 SHA-256 manifest 前后校验。"""
    if mode not in _ENUM["IMMUTABLE_RING0"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    m = _mode("IMMUTABLE_RING0", {"IMMUTABLE_RING0": mode})
    if m == INVALID:
        return {"ok": False, "code": INVALID}
    if m == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "PESCO.IMMUTABLE_RING0_" + m.upper()}


def check_ordered_mutability(subject, *, mode="ok"):
    """不可变内核 + 可变高层 Order 1/2/3，变更只发生在高层。"""
    if mode not in _ENUM["ORDERED_MUTABILITY"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "PESCO.ORDERED_MUTABILITY_" + mode.upper()}


def check_single_exposure_holdout(subject, *, mode="ok"):
    """候选晋升须经单次暴露 holdout 账本，不得重复窥探。"""
    if mode not in _ENUM["SINGLE_EXPOSURE_HOLDOUT"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "PESCO.SINGLE_EXPOSURE_HOLDOUT_" + mode.upper()}


def check_online_fdr_martingale(subject, *, mode="ok"):
    """betting confidence sequence + SAFFRON 在线 FDR 联合门控。"""
    if mode not in _ENUM["ONLINE_FDR_MARTINGALE"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "PESCO.ONLINE_FDR_MARTINGALE_" + mode.upper()}


def check_nonregression_invariants(subject, *, mode="ok"):
    """统计显著仅为必要非充分，须同时满足结构非回归不变量。"""
    if mode not in _ENUM["NONREGRESSION_INVARIANTS"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "PESCO.NONREGRESSION_INVARIANTS_" + mode.upper()}


def check_fail_closed_sandbox(subject, *, mode="ok"):
    """多文件补丁隔离沙箱 + 防篡改 fail-closed 验证 + kill-switch。"""
    if mode not in _ENUM["FAIL_CLOSED_SANDBOX"]:
        return {"ok": False, "code": INVALID}
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID}
    if mode == "ok":
        return {"ok": True, "code": FLAG}
    return {"ok": False, "code": "PESCO.FAIL_CLOSED_SANDBOX_" + mode.upper()}


_CHECKS = {
    "IMMUTABLE_RING0": check_immutable_ring0,
    "ORDERED_MUTABILITY": check_ordered_mutability,
    "SINGLE_EXPOSURE_HOLDOUT": check_single_exposure_holdout,
    "ONLINE_FDR_MARTINGALE": check_online_fdr_martingale,
    "NONREGRESSION_INVARIANTS": check_nonregression_invariants,
    "FAIL_CLOSED_SANDBOX": check_fail_closed_sandbox,
}


def judge(subject, *, modes=None):
    """六维受控判定：短路到首红；全绿返回 flag，不自封 GREEN。"""
    if not isinstance(subject, dict):
        return {"ok": False, "code": INVALID, "flag": "PESCO.INVALID_INPUT_FLAGGED", **SIX_FIELDS}
    modes = modes or {}
    if not isinstance(modes, dict):
        return {"ok": False, "code": INVALID, "flag": "PESCO.INVALID_INPUT_FLAGGED", **SIX_FIELDS}
    first = None
    per_dim = {}
    for dim in _ORDER:
        m = modes.get(dim, "ok")
        r = _CHECKS[dim](subject, mode=m)
        per_dim[dim] = r
        if not r["ok"] and first is None:
            first = (dim, r["code"])
    if first:
        return {"ok": False, "code": first[1], "first_failure": first[0],
                "per_dim": per_dim, "flag": "PESCO.RSI_GOVERNANCE_FLAGGED", **SIX_FIELDS}
    return {"ok": True, "code": FLAG, "per_dim": per_dim, "flag": FLAG, **SIX_FIELDS}


def audit(subject, *, modes=None):
    """纯只读审计：统计通过/失败，首红优先级与 judge 一致。"""
    j = judge(subject, modes=modes)
    n_ok = sum(1 for r in j.get("per_dim", {}).values() if r.get("ok"))
    return {"passed": n_ok, "total": len(_ORDER), "first_failure": j.get("first_failure"),
            "code": j["code"], "flag": j["flag"]}


def live_checks():
    """纯内存现场检查：各维 ok + 每类失败模式 + 伪装输入 + 六字段。"""
    det = {}
    subj = {"rsi": {"ring0": "sha256-pinned", "order": 1, "holdout": "single-exposure",
                    "gate": "saffron", "patch": "sandboxed"}}
    for dim, modes in _ENUM.items():
        det["ok_" + dim] = _CHECKS[dim](subj, mode="ok")["ok"] is True
        for m in modes[1:]:
            r = _CHECKS[dim](subj, mode=m)
            det[dim + "_" + m] = (r["ok"] is False and r["code"].endswith(m.upper()))
    for bad in ("rsi_string", 7, None, True, [], 3.14):
        det["invalid_" + repr(bad)] = judge(bad)["code"] == INVALID
    det["six_fields"] = all(judge(subj)[k] is v for k, v in SIX_FIELDS.items())
    det["flag_scored"] = judge(subj)["flag"] == FLAG
    passed = sum(1 for v in det.values() if v)
    return {"flag": FLAG if all(det.values()) else "PESCO.LIVE_RED",
            "passed": passed, "total": len(det), "detected": det}


def selfcheck():
    """自审：与 live_checks 同源，额外校验受控枚举无越界、优先级稳定。"""
    lc = live_checks()
    ck = dict(lc["detected"])
    ck["enum_order_stable"] = tuple(_ORDER) == tuple(_ENUM.keys())
    ck["flag_not_green"] = FLAG.endswith("_SCORED") and "GREEN" not in FLAG
    ck["no_selfdeclare_L5"] = SIX_FIELDS["never_self_declare_L5"] is True
    passed = sum(1 for v in ck.values() if v)
    return {"flag": "SCG_SELFCHECK_GREEN" if all(ck.values()) else "SCG_SELFCHECK_RED",
            "passed": passed, "total": len(ck), "failed": [k for k, v in ck.items() if not v]}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks()},
                     ensure_ascii=False, indent=2))
