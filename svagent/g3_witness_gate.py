"""G3 旁路见证判据（G3 Witness Gate, GWG）——A8 能力层实现（阶段 C2）。

一手授权（见 life_kernel/constitution_amendment_a8.json A8-G3-BYPASS-WITNESS）：
  用户 2026-12-09："全做 C1+C2"。
  承 P1 阶段 B：离线 pin 在仓外报出 NS3 真同源篡改（G3_OUTSIDE_MISMATCH）。

严格边界：
  - 旁路判据工具：以 witness_status 形式接入 FJ 取证入口旁（forensic_gates.adjudicate 家族旁），
    **不接线** kernel 主校验（wired_into_kernel_main_check=False，同 append_only_integrity 先例）。
  - witness_status ∈ {G3_OUTSIDE_MISMATCH / NO_FALSE_GREEN / FAIL_CLOSED / G3_WITNESS_OK}，
    不进 §107-§115 verdict、不翻六字段、不改判定三值，仅供用户裁定参考。
  - 从仓外 pin（只读摘要，无正文/token）对拍当前仓内文件 SHA256；pin 缺失/不可达 → FAIL_CLOSED。
  - 受控枚举 + 真 bool；六字段固定；不自封 GREEN、不定义 live_regression、不进 _LAZY。
  - 不联网、不 spawn、不读凭证。终局裁定权在用户。

诚实边界：旁路见证信号不是门禁裁决——它报不一致供用户裁定，不构成自动 verdict。
任何把 witness_status 自动升格为 verdict 的实现都违 A8-G3-BYPASS-WITNESS，本模块不做。
"""

from __future__ import annotations

import hashlib
import os
from typing import Any

import svagent.forensic_gates as fg

_A = {
    "mismatch": "G3_OUTSIDE_MISMATCH",
    "no_false_green": "NO_FALSE_GREEN",
    "fail_closed": "FAIL_CLOSED",
    "ok": "G3_WITNESS_OK",
    "invalid": "GWG.INVALID_INPUT",
    "scored": "GWG_SCORED",
}

_WITNESS_STATUSES = (_A["mismatch"], _A["no_false_green"], _A["fail_closed"], _A["ok"])


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
        "never_self_declare_L5": True,
        "wired_into_kernel_main_check": False,
    }


def _mk(subject: str, status: str, **extra: Any) -> dict:
    d = {"subject": subject, "witness_status": status, **_boundary_fields()}
    d.update(extra)
    return d


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def compare_pin(pin: dict, repo_root: str = "/workspace") -> dict:
    """把仓外 pin 的冻结摘要对拍当前仓内文件，产生 witness_status。

    pin: 离线 pin dict（含 digest_scope: {相对路径或 [first2400lines]: 完整sha256}）。
    不联网、不读凭证、不写盘。pin 结构非法 → GWG.INVALID_INPUT。
    """
    if not isinstance(pin, dict) or not isinstance(pin.get("digest_scope"), dict):
        return _mk("compare_pin", _A["invalid"], reason="pin 结构非法")
    scope = pin["digest_scope"]
    mismatches = []
    for path, expected in scope.items():
        if not isinstance(path, str) or not isinstance(expected, str):
            return _mk("compare_pin", _A["invalid"], reason="digest_scope 条目非法")
        if "[first2400lines]" in path:
            base = path.split("[")[0]
            h = hashlib.sha256()
            with open(os.path.join(repo_root, base), "rb") as f:
                for i, line in enumerate(f):
                    if i >= 2400:
                        break
                    h.update(line)
            actual = h.hexdigest()
        else:
            actual = _sha256_file(os.path.join(repo_root, path))
        if actual != expected:
            mismatches.append({"path": path, "pin": expected[:12], "current": actual[:12]})

    if mismatches:
        status = _A["mismatch"]
    else:
        status = _A["ok"]
    return _mk("compare_pin", status, mismatch_count=len(mismatches), mismatches=mismatches)


def no_false_green(in_repo_verify_ok: bool, witness: dict) -> dict:
    """NO_FALSE_GREEN 判据：仓内 verify 全绿不得单独作为 G3 通过依据。

    若仓内绿且仓外见证报 mismatch → NO_FALSE_GREEN（证明仓内绿非充分条件）。
    in_repo_verify_ok 必须是真 bool，witness 必须是 compare_pin 结果。
    """
    if type(in_repo_verify_ok) is not bool or not isinstance(witness, dict):
        return _mk("no_false_green", _A["invalid"], reason="入参类型非法")
    if witness.get("witness_status") not in _WITNESS_STATUSES:
        return _mk("no_false_green", _A["invalid"], reason="witness_status 非法")
    if in_repo_verify_ok and witness.get("witness_status") == _A["mismatch"]:
        return _mk("no_false_green", _A["no_false_green"],
                   reason="仓内绿但仓外红，仓内绿非充分条件")
    return _mk("no_false_green", _A["ok"])


def fail_closed(pin_available: bool) -> dict:
    """FAIL_CLOSED 判据：仓外 pin 缺失/不可达 → INCONCLUSIVE，不得判 pass。"""
    if type(pin_available) is not bool:
        return _mk("fail_closed", _A["invalid"], reason="pin_available 非真 bool")
    if not pin_available:
        return _mk("fail_closed", _A["fail_closed"],
                   verdict_display="INCONCLUSIVE", reason="仓外 pin 缺失/不可达")
    return _mk("fail_closed", _A["ok"])


def g3_forensic_signal(pin: dict | None, in_repo_verify_ok: bool = False,
                       repo_root: str = "/workspace") -> dict:
    """接入 FJ 取证入口旁的聚合信号：组合 compare_pin / no_false_green / fail_closed。

    pin=None → FAIL_CLOSED；pin 存在则对拍 + 检查仓内绿是否假绿。
    返回 witness_status + 三分量明细；旁路信号，不进 verdict。
    """
    if pin is None:
        fc = fail_closed(False)
        return {**_mk("g3_forensic_signal", _A["fail_closed"]),
                "components": {"fail_closed": fc}, "note": "pin 缺失，INCONCLUSIVE"}
    cmp = compare_pin(pin, repo_root)
    if cmp.get("witness_status") == _A["invalid"]:
        return {**_mk("g3_forensic_signal", _A["invalid"]), "components": {"compare_pin": cmp}}
    nfg = no_false_green(in_repo_verify_ok, cmp)
    fc = fail_closed(True)
    # 聚合优先级：mismatch > no_false_green > ok
    if cmp["witness_status"] == _A["mismatch"]:
        status = _A["mismatch"]
    elif nfg["witness_status"] == _A["no_false_green"]:
        status = _A["no_false_green"]
    else:
        status = _A["ok"]
    return {**_mk("g3_forensic_signal", status),
            "components": {"compare_pin": cmp, "no_false_green": nfg, "fail_closed": fc}}


def audit() -> dict:
    """结构自洽体检：机械回放判据边界，不自封；真实 pin 对拍另见 live 证据。"""
    checks = {
        "boundary_fixed": _boundary_fields()["enters_verdict"] is False
            and _boundary_fields()["is_gate_verdict"] is False
            and _boundary_fields()["wired_into_kernel_main_check"] is False,
        "verdict_display_inconclusive": _boundary_fields()["verdict"] == "GAP_INCONCLUSIVE",
        "status_enum_ok": set(_WITNESS_STATUSES) == {
            _A["mismatch"], _A["no_false_green"], _A["fail_closed"], _A["ok"]},
        "invalid_pin_rejected": compare_pin({"digest_scope": "not-a-dict"})["witness_status"] == _A["invalid"],
        "fail_closed_on_missing_pin": fail_closed(False)["witness_status"] == _A["fail_closed"],
        "fail_closed_inconclusive": fail_closed(False)["verdict_display"] == "INCONCLUSIVE",
        "bool_type_guard": no_false_green("true", {})["witness_status"] == _A["invalid"],
        "no_false_green_logic": no_false_green(
            True, {**_mk("x", _A["mismatch"])})["witness_status"] == _A["no_false_green"],
        "pin_none_fail_closed": g3_forensic_signal(None)["witness_status"] == _A["fail_closed"],
        "fj_module_importable": callable(getattr(fg, "adjudicate_all", None)),
    }
    return {**_mk("audit", _A["scored"]), "checks": checks}
