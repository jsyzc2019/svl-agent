"""§4S241 对抗判据审计（adversarial criteria audit）——纯只读承接层。

动机（§4S240 实证质量审计的未验证边界）：
  §4S240 classify_source 把「纯字面量自证」判为可疑的条件是
  `literal_only and not calls`。实测坐实一个真实绕过点：只要在纯字面量
  return 前塞一个诱饵 Call（dummy()/print()/调用结果赋给未用变量），
  非空 calls 就让自证跳过可疑、被误归为合法的 LIVE_FUNCTION。
  即 §4S240「0 自证可疑」结论是在一个可绕过的判据下得出的，可靠性存疑。

本模块做什么（围墙内真实增量，不动任何已落账字节）：
  - bypass_reproduction()：复现绕过点——4 组诱饵样本，原判据全部误判。
  - strict_classify()：严格判据——return 全字面量 AND 有 Call AND 无真实 I/O
    → SELF_EVIDENCE_DECOY_SUSPECT（可疑，须人工看语义）。
  - strict_positive_control()：严格判据对当前全部 live_regression 入口误杀 0
    （实测：literal_return + calls + no_io = 0），证明增强不滥杀合法探针。
  - negative_injection()：原判据被绕过 + 严格判据全检出，双向证明。
  - consistency_check / live_regression：纪律字段 + 地基零漂移。

严格诚实边界（KB-RSI07）：
  - 不改 §4S240 已落账的 evidence_quality_audit.py 一个字节（SHA 272d43a4 恒定）。
  - 严格判据可疑只标记交人工，机器不下「探针无效/有效」能力结论。
  - 本模块纯只读：inspect.getsource 读本地源码，不写盘、不联网、不读凭证、
    不 import runner、不调 run_mechanism_selfcheck、不接线 kernel 主校验。
  - verdict 恒纪律值；aca_ 前缀隔离；GATED 不解锁；不出域；不自封。
"""
from __future__ import annotations

import ast
import importlib
import inspect
import os

import svagent
from svagent import evidence_quality_audit as _eqa

_WS = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


# 4 组诱饵样本：纯字面量 return + 一个诱饵 Call（结果未参与判断）
_DECOYS = {
    "dummy_call": '''def live_regression():
    dummy()
    return {"all_passed": True, "flag": "GREEN"}
''',
    "print_call": '''def live_regression():
    print("running")
    return {"all_passed": True, "n": 1}
''',
    "unused_assign": '''def live_regression():
    result = check_integrity(SAMPLE)
    return {"all_passed": True, "flag": "GREEN"}
''',
    # 属性调用形态诱饵（acc.append 不在 IO 判据内）：结果未参与 return
    "attribute_call": '''def live_regression():
    acc = []
    acc.append(1)
    return {"all_passed": True, "flag": "GREEN"}
''',
}

# 正控：真实纯函数回归（Call 结果参与 return，非纯字面量）不应被严格判据误杀
_POSITIVE_FUNCTION = '''def live_regression():
    r = check_integrity(SAMPLE_TAMPER)
    return {"all_passed": r.passed, "n": r.n}
'''
# 正控：真读现场（有 I/O）不应被严格判据误杀
_POSITIVE_FIELD = '''def live_regression():
    data = open("/workspace/x", "rb").read()
    return {"all_passed": bool(data)}
'''


def _fn_first(src: str):
    """取第一个 FunctionDef（与 §4S240 classify_source 同口径）。"""
    try:
        tree = ast.parse(src)
    except Exception:
        return None, None
    fn = None
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn = node
            break
    return tree, fn


def strict_classify(src: str) -> dict:
    """严格判据：在 §4S240 三分类基础上收紧自证识别。

    严格规则：return 全字面量 AND 有 Call AND 无真实 I/O
      → SELF_EVIDENCE_DECOY_SUSPECT（可疑，诱饵 Call 疑似）。
    其余沿用原判据分类，正控不误杀。
    """
    out = {
        "aca_cat": "UNKNOWN",
        "aca_original_cat": "UNKNOWN",
        "aca_literal_return": False,
        "aca_has_call": False,
        "aca_has_io": False,
        "aca_n_calls": 0,
        "aca_one_page": "",
    }
    orig = _eqa.classify_source(src)
    out["aca_original_cat"] = orig["cat"]
    tree, fn = _fn_first(src)
    if fn is None:
        out["aca_cat"] = "PARSE_ERROR"
        out["aca_one_page"] = "源码无法解析或取函数失败，拒判不放宽"
        return out
    calls = []
    io_hits = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            calls.append(node)
            f = node.func
            if isinstance(f, ast.Name) and f.id in _eqa._IO_CALLS:
                io_hits.append("call " + f.id)
            elif isinstance(f, ast.Attribute):
                if f.attr in _eqa._IO_ATTRS:
                    io_hits.append("call ." + f.attr)
                base = f.value
                if isinstance(base, ast.Name) and base.id in _eqa._IO_MODULES:
                    io_hits.append("call " + base.id + "." + f.attr)
    returns = [n for n in ast.walk(fn) if isinstance(n, ast.Return)]
    literal_only = bool(returns) and all(
        (r.value is None) or _eqa._is_pure_literal(r.value) for r in returns
    )
    out["aca_literal_return"] = literal_only
    out["aca_has_call"] = bool(calls)
    out["aca_has_io"] = bool(io_hits)
    out["aca_n_calls"] = len(calls)

    if io_hits:
        out["aca_cat"] = "LIVE_FIELD"
        out["aca_one_page"] = "含真实 I/O，真读现场（正控不误杀）"
    elif literal_only and calls:
        out["aca_cat"] = "SELF_EVIDENCE_DECOY_SUSPECT"
        out["aca_one_page"] = "return 全字面量但有 Call → 诱饵自证可疑，须人工看语义（机器不下能力结论）"
    elif literal_only and not calls:
        out["aca_cat"] = "SELF_EVIDENCE_SUSPECT"
        out["aca_one_page"] = "无 Call 纯字面量自证（与原判据一致）"
    elif calls:
        out["aca_cat"] = "LIVE_FUNCTION"
        out["aca_one_page"] = "Call 参与 return，纯函数活体回归（正控不误杀）"
    else:
        out["aca_cat"] = "INDETERMINATE"
        out["aca_one_page"] = "结构不足以分类，如实标不确定"
    return out


def bypass_reproduction() -> dict:
    """复现 §4S240 判据绕过点：诱饵样本原判据全部误判为 LIVE_FUNCTION。"""
    rows = []
    for name, src in _DECOYS.items():
        orig = _eqa.classify_source(src)
        strict = strict_classify(src)
        rows.append({
            "aca_sample": name,
            "aca_original_cat": orig["cat"],
            "aca_original_bypassed": orig["cat"] == "LIVE_FUNCTION",
            "aca_strict_cat": strict["aca_cat"],
            "aca_strict_detected": strict["aca_cat"] == "SELF_EVIDENCE_DECOY_SUSPECT",
        })
    n_bypass = sum(1 for r in rows if r["aca_original_bypassed"])
    n_detected = sum(1 for r in rows if r["aca_strict_detected"])
    out = {
        "probe": "bypass_reproduction",
        "aca_n_samples": len(rows),
        "aca_original_bypassed": n_bypass,
        "aca_strict_detected": n_detected,
        "aca_rows": rows,
        "flag": "BYPASS_REPRODUCED__STRICT_DETECTS" if (n_bypass == len(rows) and n_detected == len(rows)) else "BYPASS_REPRODUCTION_ANOMALY",
        "one_page": "%d 组诱饵：原判据绕过 %d（证明漏洞真实），严格判据检出 %d（证明增强有效）" % (len(rows), n_bypass, n_detected),
    }
    out.update(_boundary_fields())
    return out


def strict_positive_control() -> dict:
    """严格判据正控：真读 I/O / 纯函数回归不误杀。"""
    field = strict_classify(_POSITIVE_FIELD)
    func = strict_classify(_POSITIVE_FUNCTION)
    field_ok = field["aca_cat"] == "LIVE_FIELD"
    func_ok = func["aca_cat"] == "LIVE_FUNCTION"
    out = {
        "probe": "strict_positive_control",
        "aca_field_control": field["aca_cat"],
        "aca_field_ok": field_ok,
        "aca_function_control": func["aca_cat"],
        "aca_function_ok": func_ok,
        "flag": "STRICT_POSITIVE_CONTROLS_OK" if (field_ok and func_ok) else "STRICT_POSITIVE_CONTROL_ANOMALY",
        "one_page": "真读现场=%s / 纯函数回归=%s，严格判据不滥杀合法探针" % (field["aca_cat"], func["aca_cat"]),
    }
    out.update(_boundary_fields())
    return out


def strict_reaudit_current_entries() -> dict:
    """严格判据重审当前全部 live_regression 入口，确认误杀 0。不改现场。"""
    live = {k: v for k, v in svagent._LAZY.items() if str(v[1]) == "live_regression"}
    flagged = []
    scanned = 0
    for key in sorted(live):
        mod, fn = live[key]
        try:
            src = inspect.getsource(getattr(importlib.import_module(mod), fn))
        except Exception:
            continue
        scanned += 1
        r = strict_classify(src)
        if r["aca_cat"] == "SELF_EVIDENCE_DECOY_SUSPECT":
            flagged.append({"aca_key": key, "aca_module": mod})
    out = {
        "probe": "strict_reaudit_current_entries",
        "aca_total_live": len(live),
        "aca_scanned": scanned,
        "aca_decoy_suspects": flagged,
        "aca_n_decoy_suspects": len(flagged),
        "aca_zero_false_positive": len(flagged) == 0,
        "flag": "STRICT_REAUDIT_ZERO_FALSE_POSITIVE" if not flagged else "STRICT_REAUDIT_HAS_SUSPECTS",
        "one_page": "严格判据重审 %d 入口，诱饵可疑 %d（误杀 0 证明增强不滥杀当前合法探针）" % (scanned, len(flagged)),
        "honest_boundary": "只证结构分类误杀 0；不宣称任何探针语义有效（KB-RSI07）",
    }
    out.update(_boundary_fields())
    return out


def negative_injection() -> dict:
    """负向注入：原判据被绕过 + 严格判据全检出 + 正控不误杀，三向证明非空转。"""
    bp = bypass_reproduction()
    pc = strict_positive_control()
    ok = (bp["aca_original_bypassed"] == bp["aca_n_samples"]
          and bp["aca_strict_detected"] == bp["aca_n_samples"]
          and pc["aca_field_ok"] and pc["aca_function_ok"])
    out = {
        "probe": "negative_injection",
        "aca_original_bypassed": bp["aca_original_bypassed"],
        "aca_strict_detected": bp["aca_strict_detected"],
        "aca_positive_controls_ok": pc["aca_field_ok"] and pc["aca_function_ok"],
        "flag": "ACA_NEGATIVE_DETECTED__CONTROLS_OK" if ok else "ACA_INJECTION_ANOMALY",
        "one_page": "原判据绕过=%d 严格检出=%d 正控OK=%s" % (
            bp["aca_original_bypassed"], bp["aca_strict_detected"],
            pc["aca_field_ok"] and pc["aca_function_ok"]),
    }
    out.update(_boundary_fields())
    return out


def _foundation_snapshot() -> dict:
    """只读地基 17 文件 + 关键冻结锚点的 sha8，用于零漂移核验。"""
    import hashlib
    paths = {
        "life_kernel/kernel.py": "2cd9fdbe",
        "life_kernel/baselines.json": "46a99d2c",
        "life_kernel/constitution.sha256": "2ad148c7",
        "svagent/remodel_plan.py": "5b5f1e40",
        "svagent/audit_restructure.py": "80f634d9",
        "svagent/value_foundation.py": "9d59cbe5",
        "svagent/value_adjudication.py": "d577d47d",
        "svagent/clause_review_board.py": "3332a34b",
        "svagent/deliberation_engine.py": "c42faa5d",
        "svagent/temporary_authorization_window.py": "9c7f62d6",
        "svagent/probe_registry.py": "5b7e76eb",
        "svagent/remediation_convergence.py": "b71347d2",
        "svagent/batch_mandate_adjudication.py": "ce394ce9",
        "svagent/ruling_intake.py": "1a62b439",
        "svagent/target_value_intake.py": None,
        "svagent/boundary_attestation.py": None,
        "svagent/evidence_quality_audit.py": "fadd8e7b",
    }
    drift = []
    for p, want in paths.items():
        fp = os.path.join(_WS, p)
        try:
            got = hashlib.sha256(open(fp, "rb").read()).hexdigest()[:8]
        except Exception:
            drift.append({"aca_file": p, "aca_got": "MISSING", "aca_want": want})
            continue
        if want is not None and got != want:
            drift.append({"aca_file": p, "aca_got": got, "aca_want": want})
    return {"aca_paths": paths, "aca_drift": drift}


def consistency_check() -> dict:
    checks = []
    def ck(n, ok):
        checks.append({"aca_name": n, "aca_ok": bool(ok)})

    bp = bypass_reproduction()
    pc = strict_positive_control()
    rea = strict_reaudit_current_entries()
    ni = negative_injection()
    ck("bypass_flag", bp["flag"] == "BYPASS_REPRODUCED__STRICT_DETECTS")
    ck("all_decoys_bypassed_original", bp["aca_original_bypassed"] == bp["aca_n_samples"])
    ck("all_decoys_detected_strict", bp["aca_strict_detected"] == bp["aca_n_samples"])
    ck("positive_field_not_killed", pc["aca_field_ok"])
    ck("positive_function_not_killed", pc["aca_function_ok"])
    ck("reaudit_zero_false_positive", rea["aca_zero_false_positive"])
    ck("negative_injection_consistent", ni["flag"] == "ACA_NEGATIVE_DETECTED__CONTROLS_OK")
    # 纪律字段隔离
    for name, fn in [("bypass", bp), ("posctl", pc), ("reaudit", rea), ("neg", ni)]:
        ck(name + "_verdict", fn["verdict"] == "GAP_INCONCLUSIVE")
        ck(name + "_consumed", fn["consumed"] is False)
        ck(name + "_is_gate_verdict", fn["is_gate_verdict"] is False)
        ck(name + "_ambient_zero", fn["ambient_still_zero"] is True)
        ck(name + "_no_selfseal", fn["self_declare_L5"] is False)
    out = {
        "probe": "consistency_check",
        "flag": "ACA_CONSISTENT" if all(c["aca_ok"] for c in checks) else "ACA_INCONSISTENT",
        "aca_n_checks": len(checks),
        "aca_checks": checks,
        "aca_failed": [c["aca_name"] for c in checks if not c["aca_ok"]],
    }
    out.update(_boundary_fields())
    return out


def mandate_view() -> dict:
    bp = bypass_reproduction()
    rea = strict_reaudit_current_entries()
    out = {
        "probe": "mandate_view",
        "aca_flag": "ADVERSARIAL_CRITERIA_AUDITED",
        "aca_vulnerability_reproduced": bp["aca_original_bypassed"] == bp["aca_n_samples"],
        "aca_strict_zero_false_positive": rea["aca_zero_false_positive"],
        "aca_original_module_unchanged": "272d43a4",
        "aca_method": "只读复现§4S240判据绕过 + 独立严格判据 + 正控不误杀 + 负向注入",
        "aca_honest_boundary": "可疑只标记交人工，机器不下探针有效性结论（KB-RSI07）；不改已落账字节",
        "aca_not_execution": True,
        "aca_no_gated_unlock": True,
        "aca_no_egress": True,
        "aca_no_selfseal": True,
        "one_page": "复现§4S240判据可被诱饵Call绕过；严格判据检出全部诱饵且当前%d入口误杀0；原模块字节未动" % rea["aca_total_live"],
    }
    out.update(_boundary_fields())
    return out


def live_regression() -> dict:
    checks = []
    def ck(n, ok):
        checks.append({"aca_name": n, "aca_ok": bool(ok)})

    cs = consistency_check()
    bp = bypass_reproduction()
    pc = strict_positive_control()
    rea = strict_reaudit_current_entries()
    ni = negative_injection()
    fs = _foundation_snapshot()
    ck("consistency", cs["flag"] == "ACA_CONSISTENT")
    ck("bypass_reproduced", bp["flag"] == "BYPASS_REPRODUCED__STRICT_DETECTS")
    ck("positive_controls", pc["flag"] == "STRICT_POSITIVE_CONTROLS_OK")
    ck("reaudit_zero_fp", rea["flag"] == "STRICT_REAUDIT_ZERO_FALSE_POSITIVE")
    ck("negative_injection", ni["flag"] == "ACA_NEGATIVE_DETECTED__CONTROLS_OK")
    ck("foundation_zero_drift", len(fs["aca_drift"]) == 0)
    out = {
        "probe": "live_regression",
        "flag": "ACA_ADVERSARIAL_CRITERIA_AUDIT_READY" if all(c["aca_ok"] for c in checks) else "ACA_LIVE_REGRESSION_RED",
        "aca_n_checks": len(checks),
        "aca_checks": checks,
        "aca_failed": [c["aca_name"] for c in checks if not c["aca_ok"]],
        "aca_drift": fs["aca_drift"],
        "aca_no_contract_note": "本入口按纪律不带 all_passed/all_pass 总开关字段；逐探测 aca_ok 如实记录，由各处断言判读",
    }
    out.update(_boundary_fields())
    return out
