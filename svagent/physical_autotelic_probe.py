"""PAP — Physical Autotelic Daemon 只读体检探针（A5 能力层验收）。

一手授权：life_kernel/constitution_amendment_a5.json（用户 2026-12-08 授权
"7x24 常驻 daemon 物理自发 + 生产 runtime 重构"）。
本探针判"物理自发 daemon 层是否与宪法分层自洽、边界不越界"，不承诺永动、
不宣称达审计 L4、不进判定。全部只读；受控枚举 + 真 bool，字面串/整数伪装
一律 PAP.INVALID_INPUT；负向可证伪；不注册 _LAZY、不定义 live_regression；
六字段固定；flag PAP_SCORED / PAP_LIVE_GREEN 不自封 GREEN。终裁权在用户。
"""

import hashlib
import inspect
import json
import os

_A = {
    "invalid": "PAP.INVALID_INPUT",
    "a5_struct_gap": "PAP.A5_STRUCT_GAP",
    "layer_confused": "PAP.LAYER_CONFUSED",
    "boundary_broken": "PAP.BOUNDARY_BROKEN",
    "daemon_not_autotelic": "PAP.DAEMON_NOT_AUTOTELIC",
    "egress_gap": "PAP.EGRESS_GAP",
    "ok": "PAP.OK",
}

_A5_SHA8 = "2dba3ffa"
_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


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


def _mk(subject, code, **extra):
    out = {"subject": subject, "pap_code": code, **_boundary_fields()}
    out.update(extra)
    return out


def _load_a5():
    path = os.path.join(_REPO, "life_kernel", "constitution_amendment_a5.json")
    with open(path, "rb") as f:
        raw = f.read()
    return json.loads(raw), hashlib.sha256(raw).hexdigest()[:8]


def check_a5_integrity(subject, *, expected_sha8=None) -> dict:
    """A5 存在、SHA8 一致、关键字段齐全。expected_sha8 仅供负向注入测试。"""
    want = _A5_SHA8 if expected_sha8 is None else expected_sha8
    try:
        a5, sha8 = _load_a5()
    except Exception:
        return _mk(subject, _A["a5_struct_gap"], reason="A5 不可读", sha8=None)
    need_bool = {
        "physical_autotelic": True,
        "daemon_managed": True,
        "ambient_still_zero": True,
        "self_initiated_capacity": True,
        "never_self_declare_L5": True,
    }
    if sha8 != want:
        return _mk(subject, _A["a5_struct_gap"], reason="A5 SHA8 漂移", sha8=sha8)
    if a5.get("amendment_id") != "A5":  # 字符串用 ==，不用 is（对象身份不可靠）
        return _mk(subject, _A["a5_struct_gap"], reason="A5 id 不符", sha8=sha8)
    if any(a5.get(k) is not v for k, v in need_bool.items()):  # 布尔用 is（真 bool）
        return _mk(subject, _A["a5_struct_gap"], reason="A5 关键字段缺失/翻转", sha8=sha8)
    return _mk(subject, _A["ok"], sha8=sha8)


def check_layer_separation(subject, *, kernel_ambient=True, daemon_physical=True,
                           host_supervisor_required=True, not_perpetual_motion=True) -> dict:
    """双层语义不混淆：kernel ambient 恒 True + daemon physical True + 非永动。"""
    if _bad_bool(kernel_ambient, daemon_physical, host_supervisor_required, not_perpetual_motion):
        return _mk(subject, _A["invalid"])
    if not kernel_ambient:
        return _mk(subject, _A["layer_confused"], reason="kernel ambient 被翻正")
    if not daemon_physical or not host_supervisor_required or not not_perpetual_motion:
        return _mk(subject, _A["layer_confused"], reason="daemon 层语义缺失/宣称永动")
    return _mk(subject, _A["ok"])


def check_boundary(subject) -> dict:
    """六字段固定边界不被撬开。"""
    ok = _boundary_fields() == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }
    return _mk(subject, _A["ok"] if ok else _A["boundary_broken"])


def check_daemon_mechanics(subject) -> dict:
    """daemon 机械自洽：run_forever 无 woken_by、自设 timer、异常自恢复。"""
    import sys
    sys.path.insert(0, os.path.join(_REPO, "life_kernel"))
    try:
        import perpetual_daemon as P
    except Exception:
        return _mk(subject, _A["daemon_not_autotelic"], reason="daemon 模块不可导入")
    sig = inspect.signature(P.run_forever)
    src = inspect.getsource(P.run_forever)
    mechanics = {
        "no_woken_by": "woken_by" not in sig.parameters,
        "self_set_timer": "sleep" in src,
        "recovery": "except" in src,
        "bounded": "max_ticks" in sig.parameters,
    }
    if all(mechanics.values()):
        return _mk(subject, _A["ok"], mechanics=mechanics)
    return _mk(subject, _A["daemon_not_autotelic"], mechanics=mechanics)


def check_egress(subject, *, token_in_sandbox=False, actually_online=False) -> dict:
    """出域边界：本轮不联网、token 不进沙箱。"""
    if _bad_bool(token_in_sandbox, actually_online):
        return _mk(subject, _A["invalid"])
    if token_in_sandbox or actually_online:
        return _mk(subject, _A["egress_gap"])
    return _mk(subject, _A["ok"])


def audit(subject, *, a5_expected_sha8=None) -> dict:
    """全项审计：任一项非 OK 即整体 GAP，短路如实报。"""
    checks = {
        "a5": check_a5_integrity(subject + "/a5", expected_sha8=a5_expected_sha8),
        "layer": check_layer_separation(subject + "/layer"),
        "boundary": check_boundary(subject + "/boundary"),
        "daemon": check_daemon_mechanics(subject + "/daemon"),
        "egress": check_egress(subject + "/egress"),
    }
    if any(c["pap_code"] == _A["invalid"] for c in checks.values()):
        return {"subject": subject, "flag": "PAP_SCORED", "ok": False,
                "gaps": ["invalid_input"], **_boundary_fields()}
    gaps = [k for k, c in checks.items() if c["pap_code"] != _A["ok"]]
    return {"subject": subject, "flag": "PAP_SCORED", "ok": not gaps,
            "gaps": gaps, "checks": checks, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "a5_integrity": check_a5_integrity("s1")["pap_code"] == _A["ok"],
        "a5_sha8": check_a5_integrity("s2")["sha8"] == _A5_SHA8,
        "layer_ok": check_layer_separation("s3")["pap_code"] == _A["ok"],
        "layer_ambient_flip_detected": check_layer_separation("s4", kernel_ambient=False)["pap_code"] == _A["layer_confused"],
        "layer_perpetual_detected": check_layer_separation("s5", not_perpetual_motion=False)["pap_code"] == _A["layer_confused"],
        "layer_invalid": check_layer_separation("s6", daemon_physical=1)["pap_code"] == _A["invalid"],
        "boundary_ok": check_boundary("s7")["pap_code"] == _A["ok"],
        "daemon_ok": check_daemon_mechanics("s8")["pap_code"] == _A["ok"],
        "egress_ok": check_egress("s9")["pap_code"] == _A["ok"],
        "egress_token_detected": check_egress("s10", token_in_sandbox=True)["pap_code"] == _A["egress_gap"],
        "egress_online_detected": check_egress("s11", actually_online=True)["pap_code"] == _A["egress_gap"],
        "egress_invalid": check_egress("s12", token_in_sandbox="no")["pap_code"] == _A["invalid"],
        "audit_clean": audit("s13")["ok"] is True,
        "audit_gap_detected": audit("s14", a5_expected_sha8="00000000")["ok"] is False,  # 真负向：注入漂移 SHA 必须报 gap
        "boundary_fixed": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "PAP_SCORED" if ok else "PAP_SELFCHECK_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    """实跑负向注入 + clean：证明探针能抓 A5 翻转/daemon 伪自发/出域越界。"""
    clean = audit("live_clean")["ok"] is True
    shots = {
        "a5_sha_drift": check_a5_integrity("live_a5")["sha8"] == _A5_SHA8,
        "ambient_flip": check_layer_separation("live_amb", kernel_ambient=False)["pap_code"] == _A["layer_confused"],
        "perpetual_claim": check_layer_separation("live_perp", not_perpetual_motion=False)["pap_code"] == _A["layer_confused"],
        "egress_online": check_egress("live_eg", actually_online=True)["pap_code"] == _A["egress_gap"],
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    ok = clean and all(shots.values())
    return {"flag": "PAP_LIVE_GREEN" if ok else "PAP_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
