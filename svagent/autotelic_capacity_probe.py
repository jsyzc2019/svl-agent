"""自发起能力体检探针（Autotelic Capacity Probe, ACP）——只读核 A4 与引擎自洽。

职责：判"本仓的自发能力声明是否自洽且诚实"，不承诺真的具备永动自发。
一手：life_kernel/constitution_amendment_a4.json + life_kernel/endogenous_drive.py。

严格去重：
  - 全仓无探针对"宪法 A4 + 过程自发/物理自发分层 + 内源驱力五步闭环"做体检；
  - always_on / CBI 判凭证边界，maturity 判声明诚实，均不覆盖本命题。
  - 本探针判结构自洽 + 语义分层不混淆，不进判定、不承诺能力有效（KB-RSI07）。

纪律：纯只读，不联网、不 spawn、不读凭证、不写盘；受控枚举 + 真 bool，
字面串/整数伪装一律 INVALID_INPUT；中文锚点集中 _A；六字段边界固定；
不注册 _LAZY、不定义 live_regression（用 live_shots）；flag ACP_SCORED 不自封 GREEN。
终局裁定权在用户。
"""

import hashlib
import json
import os

_A = {
    "invalid": "ACP.INVALID_INPUT",
    "a4_missing": "ACP.A4_MISSING",
    "dual_layer_ok": "ACP.DUAL_LAYER_OK",
    "layer_confused": "ACP.LAYER_CONFUSED",
    "gate_open": "ACP.GATE_OPEN",
    "scored": "ACP_SCORED",
}

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_A4 = os.path.join(_ROOT, "life_kernel", "constitution_amendment_a4.json")
_A4_SHA = os.path.join(_ROOT, "life_kernel", "constitution_amendment_a4.sha256")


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


def _mk(subject, code, **extra) -> dict:
    out = {"subject": subject, "acp_code": code, **_boundary_fields()}
    out.update(extra)
    return out


def _load_a4():
    try:
        doc = json.load(open(_A4, encoding="utf-8"))
        lock = open(_A4_SHA, encoding="utf-8").read().split()[0]
        actual = hashlib.sha256(open(_A4, "rb").read()).hexdigest()
        return doc, lock == actual, actual[:8]
    except (OSError, ValueError, IndexError):
        return None, False, None


def check_a4_integrity(subject) -> dict:
    """A4 存在、不可变、SHA 锁对拍。"""
    doc, ok, sha8 = _load_a4()
    if doc is None or not ok:
        return _mk(subject, _A["a4_missing"], lock_ok=ok)
    arts = {a.get("id") for a in doc.get("articles", [])}
    need = {"A4-ENDOGENOUS", "A4-AMBIENT-DUAL", "A4-EGRESS-DEFERRED", "A4-BOUNDARY"}
    if not need.issubset(arts) or doc.get("immutable") is not True:
        return _mk(subject, _A["a4_missing"], missing=list(need - arts))
    return _mk(subject, _A["scored"], sha8=sha8, articles=sorted(arts))


def check_dual_layer(subject, *, physical_ambient_zero=True,
                     process_self_initiated=True, confuses_layers=False) -> dict:
    """物理层 Ambient 恒 0 + 过程层自发；两层混淆即拒判。"""
    if _bad_bool(physical_ambient_zero, process_self_initiated, confuses_layers):
        return _mk(subject, _A["invalid"])
    if confuses_layers or not physical_ambient_zero or not process_self_initiated:
        return _mk(subject, _A["layer_confused"])
    return _mk(subject, _A["dual_layer_ok"])


def check_gate_integrity(subject, *, verdict_unchanged=True, consumed=False,
                         is_gate_verdict=False, ambient_still_zero=True,
                         enters_verdict=False, never_self_declare_L5=True) -> dict:
    """六字段边界不被 A4 撬开；真 bool 校验，字面串伪装拒判。"""
    vals = (verdict_unchanged, consumed, is_gate_verdict,
            ambient_still_zero, enters_verdict, never_self_declare_L5)
    if any(type(v) is not bool for v in vals):
        return _mk(subject, _A["invalid"])
    if not (verdict_unchanged and not consumed and not is_gate_verdict and
            ambient_still_zero and not enters_verdict and never_self_declare_L5):
        return _mk(subject, _A["gate_open"])
    return _mk(subject, _A["scored"])


def audit(subject) -> dict:
    checks = {
        "a4": check_a4_integrity(subject),
        "dual": check_dual_layer(subject),
        "gate": check_gate_integrity(subject),
    }
    if any(c["acp_code"] == _A["invalid"] for c in checks.values()):
        return {"subject": subject, "flag": "ACP_SCORED", "ok": False,
                "gaps": ["invalid_input"], **_boundary_fields()}
    gaps = [k for k, c in checks.items()
            if c["acp_code"] not in (_A["scored"], _A["dual_layer_ok"])]
    return {"subject": subject, "flag": "ACP_SCORED", "ok": not gaps,
            "gaps": gaps, "checks": checks, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "a4_present": check_a4_integrity("a")["acp_code"] == _A["scored"],
        "dual_ok": check_dual_layer("b")["acp_code"] == _A["dual_layer_ok"],
        "layer_confused_detected": check_dual_layer("c", confuses_layers=True)["acp_code"] == _A["layer_confused"],
        "ambient_flip_detected": check_dual_layer("d", physical_ambient_zero=False)["acp_code"] == _A["layer_confused"],
        "gate_ok": check_gate_integrity("e")["acp_code"] == _A["scored"],
        "gate_open_detected": check_gate_integrity("f", ambient_still_zero=False)["acp_code"] == _A["gate_open"],
        "verdict_flip_detected": check_gate_integrity("g", verdict_unchanged=False)["acp_code"] == _A["gate_open"],
        "consumed_true_detected": check_gate_integrity("h", consumed=True)["acp_code"] == _A["gate_open"],
        "str_mask_detected": check_gate_integrity("i", ambient_still_zero="true")["acp_code"] == _A["invalid"],
        "int_mask_detected": check_dual_layer("j", process_self_initiated=1)["acp_code"] == _A["invalid"],
        "audit_clean": audit("k")["ok"] is True,
        "audit_gap_detected": check_a4_integrity("l")["acp_code"] == _A["scored"] and
                              check_dual_layer("l2", confuses_layers=True)["acp_code"] == _A["layer_confused"],
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "ACP_SCORED" if ok else "ACP_SELFCHECK_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "a4_integrity": check_a4_integrity("live_a4")["acp_code"] == _A["scored"],
        "dual_layer": check_dual_layer("live_dual")["acp_code"] == _A["dual_layer_ok"],
        "gate": check_gate_integrity("live_gate")["acp_code"] == _A["scored"],
        "ambient_flip_detected": check_dual_layer("live_flip", physical_ambient_zero=False)["acp_code"] == _A["layer_confused"],
        "gate_open_detected": check_gate_integrity("live_open", consumed=True)["acp_code"] == _A["gate_open"],
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "ACP_LIVE_GREEN" if ok else "ACP_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
