"""§4S240 实证质量审计（evidence quality audit）——纯只读承接层。

动机（§4S239 实际发生的错误）：三条红线实证首版出现三处自指假阳性——
R2 用 startswith+len 把文档占位误报成 token、B2 用字符串匹配把模块自己写的
禁用列表误报成出域、扫描器自扫自身检测字面。病根是「实证」没被验证是否
真读现场/真做判断。

KB-RSI07：机制可运行 ≠ 能力有效。自检 LIVE_SELFCHECK_GREEN 只检查
all_passed/all_pass 字段与边界守卫；一个写死 return {"all_passed": True}
的空壳探针也能拿 PASS。本模块用 AST 静态分析 81 个 live_regression 入口，
做结构质量分类，并用负向空壳注入证明审计非空转。

三层分类（关键诚实：不把合法纯函数回归错扣成自证）：
- LIVE_FIELD      函数体含真实 I/O（open/os.walk/os.scandir/read_bytes/hashlib 更新）
                  → 真读现场，合法且更强
- LIVE_FUNCTION   函数体调用同模块其他函数 / 引用样本常量 → 纯函数活体回归，合法
- SELF_EVIDENCE   函数体无任何 Call、无 I/O、只 return 字面 dict → 纯常量自证，可疑

严格诚实边界：
- AST 只证明「代码结构上有/无读现场或调用」，不证明语义正确性；
  不宣称能判定某探针「真的有效」，只做结构分类 + 可疑标记 + 负向检出。
- 本模块纯只读：inspect.getsource 读本地源码，不写盘、不联网、不读凭证、
  不 import runner、不调 run_mechanism_selfcheck、不接线 kernel 主校验。
- verdict 恒纪律值；eqa_ 前缀隔离；GATED 不解锁；不自封。
"""
from __future__ import annotations

import ast
import hashlib
import importlib
import inspect
import os

import svagent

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


# 真实 I/O 判据（AST 层面）
_IO_CALLS = {"open", "walk", "scandir", "listdir", "read_bytes", "read_text", "load", "read"}
_IO_ATTRS = {"walk", "scandir", "listdir", "read_bytes", "read_text", "getsource"}
_IO_MODULES = {"os", "pathlib", "io", "hashlib", "inspect"}


def classify_source(src: str) -> dict:
    """对单个函数源码做 AST 结构分类。纯函数，输入源码字符串，不读文件。"""
    out = {
        "cat": "UNKNOWN",
        "has_call": False,
        "has_io": False,
        "has_return": False,
        "return_literal_only": False,
        "n_calls": 0,
        "one_page": "",
    }
    try:
        tree = ast.parse(src)
    except Exception as e:
        out["cat"] = "PARSE_ERROR"
        out["one_page"] = "源码无法解析，拒判不放宽：%s" % str(e)[:60]
        return out
    # 取第一个 FunctionDef（live_regression 本身）
    fn = None
    for node in tree.body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            fn = node
            break
    if fn is None:
        out["cat"] = "NO_FUNCTION"
        out["one_page"] = "未找到函数定义，拒判"
        return out

    calls = []
    io_hits = []
    for node in ast.walk(fn):
        if isinstance(node, ast.Call):
            calls.append(node)
            f = node.func
            if isinstance(f, ast.Name) and f.id in _IO_CALLS:
                io_hits.append("call " + f.id)
            elif isinstance(f, ast.Attribute):
                if f.attr in _IO_ATTRS:
                    io_hits.append("call ." + f.attr)
                base = f.value
                if isinstance(base, ast.Name) and base.id in _IO_MODULES:
                    io_hits.append("call " + base.id + "." + f.attr)

    out["n_calls"] = len(calls)
    out["has_call"] = bool(calls)
    out["has_io"] = bool(io_hits)
    out["io_hits"] = io_hits[:6]

    # 只看 return 语句：是否只返回字面量（无 Call / Name 变量引用）
    returns = [n for n in ast.walk(fn) if isinstance(n, ast.Return)]
    out["has_return"] = bool(returns)
    literal_only = False
    if returns:
        literal_only = all(
            (r.value is None) or _is_pure_literal(r.value)
            for r in returns
        )
    out["return_literal_only"] = literal_only

    if io_hits:
        out["cat"] = "LIVE_FIELD"
        out["one_page"] = "函数体含真实 I/O 调用 → 真读现场（合法且更强）"
    elif literal_only and not calls:
        out["cat"] = "SELF_EVIDENCE_SUSPECT"
        out["one_page"] = "函数体无任何调用、只 return 字面量 → 纯常量自证（可疑，须人工看语义）"
    elif calls:
        out["cat"] = "LIVE_FUNCTION"
        out["one_page"] = "函数体调用其他函数 → 纯函数活体回归（合法，不因不读磁盘被误判）"
    else:
        out["cat"] = "INDETERMINATE"
        out["one_page"] = "结构不足以分类，如实标不确定，不强行归为自证"
    return out


def _is_pure_literal(node) -> bool:
    """AST 节点是否纯字面量容器（dict/list/tuple/str/int/bool/None），不含任何变量或调用。"""
    if isinstance(node, ast.Constant):
        return True
    if isinstance(node, (ast.Dict, ast.List, ast.Tuple, ast.Set)):
        vals = []
        if isinstance(node, ast.Dict):
            vals = list(node.keys) + list(node.values)
        else:
            vals = list(node.elts)
        return all(_is_pure_literal(v) for v in vals if v is not None)
    if isinstance(node, ast.UnaryOp) and isinstance(node.op, (ast.USub, ast.UAdd, ast.Not)):
        return _is_pure_literal(node.operand)
    return False


def audit_all_live_entries() -> dict:
    """审计所有 81 个 live_regression 入口的源码结构。只读本地源码。"""
    live = {k: v for k, v in svagent._LAZY.items() if str(v[1]) == "live_regression"}
    rows = []
    cats = {}
    for key in sorted(live):
        mod, fn = live[key]
        try:
            m = importlib.import_module(mod)
            f = getattr(m, fn)
            src = inspect.getsource(f)
            result = classify_source(src)
        except Exception as e:
            result = {"cat": "SOURCE_UNAVAILABLE", "one_page": "源码不可取：%s" % str(e)[:60],
                      "has_call": False, "has_io": False, "has_return": False,
                      "return_literal_only": False, "n_calls": 0, "io_hits": []}
        cats[result["cat"]] = cats.get(result["cat"], 0) + 1
        rows.append({
            "key": key, "module": mod, "func": fn, "cat": result["cat"],
            "has_call": result["has_call"], "has_io": result["has_io"],
            "n_calls": result["n_calls"], "io_hits": result.get("io_hits", []),
        })
    out = {
        "probe": "evidence_quality_audit_all_live_entries",
        "total": len(live),
        "categories": cats,
        "n_live_field": cats.get("LIVE_FIELD", 0),
        "n_live_function": cats.get("LIVE_FUNCTION", 0),
        "n_self_evidence_suspect": cats.get("SELF_EVIDENCE_SUSPECT", 0),
        "suspects": [r for r in rows if r["cat"] == "SELF_EVIDENCE_SUSPECT"],
        "rows": rows,
        "method": "AST 结构分类（inspect.getsource 只读本地源码）；不证明语义正确性",
        "one_page": "%d 入口：真读现场 %d / 纯函数回归 %d / 自证可疑 %d；AST 只证结构不证语义" % (
            len(live), cats.get("LIVE_FIELD", 0), cats.get("LIVE_FUNCTION", 0), cats.get("SELF_EVIDENCE_SUSPECT", 0)),
    }
    out.update(_boundary_fields())
    return out


def negative_injection() -> dict:
    """负向注入：空壳探针必须被分类为 SELF_EVIDENCE_SUSPECT。"""
    shell = '''def live_regression():
    return {"all_passed": True, "flag": "GREEN"}
'''
    shell_res = classify_source(shell)
    # 正控 1：真读现场
    field = '''def live_regression():
    data = open("/workspace/x", "rb").read()
    return {"all_passed": bool(data)}
'''
    field_res = classify_source(field)
    # 正控 2：纯函数活体回归（不读磁盘但调函数，合法）
    func = '''def live_regression():
    r = check_integrity(SAMPLE_TAMPER)
    return {"all_passed": r.passed}
'''
    func_res = classify_source(func)

    detected = shell_res["cat"] == "SELF_EVIDENCE_SUSPECT"
    field_ok = field_res["cat"] == "LIVE_FIELD"
    func_ok = func_res["cat"] == "LIVE_FUNCTION"
    out = {
        "probe": "evidence_quality_audit_negative_injection",
        "shell_cat": shell_res["cat"],
        "shell_detected": detected,
        "field_control_cat": field_res["cat"],
        "field_control_ok": field_ok,
        "function_control_cat": func_res["cat"],
        "function_control_ok": func_ok,
        "flag": "EQA_NEGATIVE_DETECTED__POSITIVE_CONTROLS_OK" if (detected and field_ok and func_ok) else "EQA_INJECTION_ANOMALY",
        "one_page": "空壳自证须检出 + 真读现场/纯函数回归两正控不得误判；三者全中证明审计判据非空转且不滥杀",
    }
    out.update(_boundary_fields())
    return out


def mandate_view() -> dict:
    """总控：全量审计 + 负向注入 + KB-RSI07 边界声明。"""
    a = audit_all_live_entries()
    n = negative_injection()
    ok = (
        a["total"] >= 81
        and n["flag"] == "EQA_NEGATIVE_DETECTED__POSITIVE_CONTROLS_OK"
        and a["n_live_field"] >= 1
        and a["n_live_function"] >= 1
    )
    out = {
        "probe": "evidence_quality_audit_mandate_view",
        "eqa_flag": "EVIDENCE_QUALITY_AUDITED" if ok else "EVIDENCE_QUALITY_AUDIT_INCOMPLETE",
        "total": a["total"],
        "categories": a["categories"],
        "n_self_evidence_suspect": a["n_self_evidence_suspect"],
        "negative_injection": n["flag"],
        "kb_rsi07": "机制可运行≠能力有效：本审计只做结构质量分类，不宣称任何探针语义有效/无效",
        "self_evidence_is_suspect_not_verdict": "自证可疑=须人工看语义，不是机器判定该探针无效；机器不下能力结论",
        "one_page": "81 入口 AST 结构分类 + 负向空壳检出 + 两正控不误判；可疑项只标记不判定，终局在用户",
    }
    out.update(_boundary_fields())
    return out


def consistency_check() -> dict:
    checks = []

    def ck(name, cond):
        checks.append({"name": name, "ok": bool(cond)})

    a = audit_all_live_entries()
    n = negative_injection()
    m = mandate_view()
    f = _boundary_fields()

    ck("all_81_entries", a["total"] >= 81)
    ck("categories_sum", sum(a["categories"].values()) == a["total"])
    ck("negative_shell_detected", n["shell_detected"] is True)
    ck("field_control_ok", n["field_control_ok"] is True)
    ck("function_control_ok", n["function_control_ok"] is True)
    ck("no_false_accusation_positive_control", n["field_control_ok"] and n["function_control_ok"])
    ck("has_live_field", a["n_live_field"] >= 1)
    ck("has_live_function", a["n_live_function"] >= 1)
    ck("mandate_ok", m["eqa_flag"] == "EVIDENCE_QUALITY_AUDITED")
    ck("verdict_discipline", f["verdict"] == "GAP_INCONCLUSIVE" and f["consumed"] is False
       and f["is_gate_verdict"] is False and f["enters_verdict"] is False)
    ck("ambient_no_selfseal", f["ambient_still_zero"] is True and f["self_declare_L5"] is False)

    all_ok = all(c["ok"] for c in checks)
    out = {
        "flag": "EQA_CONSISTENT" if all_ok else "EQA_INCONSISTENT",
        "eqa_flag": "EQA_CONSISTENT" if all_ok else "EQA_INCONSISTENT",
        "eqa_n_checks": len(checks),
        "eqa_checks": checks,
        "one_page": "%d 项一致性探测，含负向空壳检出与两正控不误判" % len(checks),
    }
    out.update(_boundary_fields())
    return out


def live_regression() -> dict:
    """端到端自检：只读语义 + 负向检出 + 地基零漂移 + 判定态。"""
    checks = []

    def ck(name, cond):
        checks.append({"name": name, "ok": bool(cond)})

    m = mandate_view()
    ck("mandate_audited", m["eqa_flag"] == "EVIDENCE_QUALITY_AUDITED")
    n = negative_injection()
    ck("negative_detected", n["shell_detected"] is True)
    ck("positive_controls_ok", n["field_control_ok"] and n["function_control_ok"])
    cs = consistency_check()
    ck("consistency_green", cs["flag"] == "EQA_CONSISTENT")

    frozen = {
        "life_kernel/kernel.py": "b030e858", "life_kernel/baselines.json": "8d5ff638",
        "life_kernel/constitution.sha256": "2ad148c7", "svagent/remodel_plan.py": "5b5f1e40",
        "svagent/audit_restructure.py": "80f634d9", "svagent/value_foundation.py": "9d59cbe5",
        "svagent/value_adjudication.py": "d577d47d", "svagent/clause_review_board.py": "3332a34b",
        "svagent/deliberation_engine.py": "c42faa5d", "svagent/temporary_authorization_window.py": "9c7f62d6",
        "svagent/probe_registry.py": "b9a739f9", "svagent/remediation_convergence.py": "13c18797",
        "svagent/batch_mandate_adjudication.py": "ce394ce9", "svagent/ruling_intake.py": "1a62b439",
        "svagent/target_value_intake.py": "d9d21713", "svagent/append_only_integrity.py": "a9d920c0",
        "svagent/boundary_attestation.py": "f28b878f",
    }
    drift = []
    for rel, want in frozen.items():
        fp = os.path.join(_WS, rel)
        try:
            got = hashlib.sha256(open(fp, "rb").read()).hexdigest()[:8]
        except Exception:
            got = "MISSING"
        if got != want:
            drift.append({"file": rel, "want": want, "got": got})
    ck("foundation_17_zero_drift", not drift)

    f = _boundary_fields()
    ck("verdict_discipline", f["verdict"] == "GAP_INCONCLUSIVE" and f["consumed"] is False
       and f["is_gate_verdict"] is False and f["ambient_still_zero"] is True and f["self_declare_L5"] is False)

    all_ok = all(c["ok"] for c in checks)
    out = {
        "flag": "EQA_EVIDENCE_QUALITY_AUDIT_READY" if all_ok else "EQA_LIVE_REGRESSION_FAIL",
        "eqa_flag": "EQA_EVIDENCE_QUALITY_AUDIT_READY" if all_ok else "EQA_LIVE_REGRESSION_FAIL",
        "eqa_n_checks": len(checks),
        "eqa_checks": checks,
        "eqa_drift": drift,
        "one_page": "%d checks：负向空壳检出 + 两正控不误判 + 地基17文件零漂移 + 判定三值" % len(checks),
    }
    out.update(_boundary_fields())
    return out


if __name__ == "__main__":
    import json
    print(json.dumps(mandate_view(), ensure_ascii=False, indent=2))
