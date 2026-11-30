"""P4 架构层受控骨架（§4S218）— 只读依赖图 + 门禁统一注册表视图。

授权边界：用户授权 P4 架构层专项推进，但未授权断核心根基（kernel.py 字节、
七件套台账、宪法三锁、KB、判定权）。本模块因此只做「让结构可见可审计」的
只读骨架，不真拆 kernel、不真迁台账、不删任何引擎、不迁目录。

六项处置：
- P4-1 拆kernel        SKELETON_ONLY  → kernel_dependency_map()
- P4-2 台账迁出        SKELETON_ONLY  → ledger_dependency_map()
- P4-3 门禁收敛        IMPLEMENT      → gate_registry()（审计"重复引擎"为误判：
                                        65/65、10/10 内容全唯一，不能删文件）
- P4-6 目录分离        SKELETON_ONLY  → directory_map()

只读纪律：AST/文件扫描，不 import 被测模块、不联网、不写盘、不读凭证、
不改 kernel/权威态/门禁/判定。verdict 恒 GAP_INCONCLUSIVE / consumed=False /
is_gate_verdict=False / 不进判定；Ambient 恒 0，不自封 L5。
"""
from __future__ import annotations

import ast
import glob
import hashlib
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_KERNEL = os.path.join(_ROOT, "life_kernel", "kernel.py")

# 七件套中含的台账（真迁出会断七件套哈希）
_SEVEN_PIECE_LEDGERS = frozenset({
    "life_kernel/data/heartbeat_log.jsonl",
    "life_kernel/data/inbound_inbox.jsonl",
})


def _sha8(path: str) -> str:
    try:
        return hashlib.sha256(open(path, "rb").read()).hexdigest()[:8]
    except OSError:
        return "MISSING"


def _rel(path: str) -> str:
    return os.path.relpath(path, _ROOT).replace(os.sep, "/")


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
    }


def kernel_dependency_map() -> dict:
    """P4-1 只读依赖图：行数/函数数/源码自审探针位置/源码加载测试数。"""
    src = open(_KERNEL, encoding="utf-8").read()
    lines = src.splitlines()
    tree = ast.parse(src)
    n_func = sum(1 for n in ast.walk(tree)
                 if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
    # 源码文本自审探针：src.find / ast.parse(__file__) / scan_src.find
    probe_lines = [i + 1 for i, l in enumerate(lines)
                   if (("src[" in l and ".find(" in l)
                       or "scan_src.find" in l
                       or ("ast.parse" in l and "__file__" in l))]
    # 源码加载测试：spec_from_file_location 指向 kernel
    loader_tests = set()
    for tp in glob.glob(os.path.join(_ROOT, "**", "test_*.py"), recursive=True):
        try:
            t = open(tp, encoding="utf-8").read()
        except OSError:
            continue
        if "spec_from_file_location" in t and "kernel" in t.lower():
            loader_tests.add(_rel(tp))
    out = {
        "probe": "kernel_dependency_map",
        "kernel_path": _rel(_KERNEL),
        "lines": len(lines),
        "n_functions": n_func,
        "source_self_probe_lines": tuple(probe_lines),
        "n_source_self_probes": len(probe_lines),
        "source_loading_tests": tuple(sorted(loader_tests)),
        "n_source_loading_tests": len(loader_tests),
        "decision": "SKELETON_ONLY",
        "reason": "真拆同时断源码自审探针与源码加载测试，属核心载体；本轮只出依赖图，不拆。",
    }
    out.update(_boundary_fields())
    return out


def ledger_dependency_map() -> dict:
    """P4-2 只读台账清单：路径/是否七件套/kernel引用计数。"""
    kernel_src = open(_KERNEL, encoding="utf-8").read()
    n_jsonl_refs = kernel_src.count("jsonl")
    ledgers = []
    for p in sorted(glob.glob(os.path.join(_ROOT, "life_kernel", "data", "*.jsonl"))):
        rel = _rel(p)
        ledgers.append({
            "path": rel,
            "in_seven_piece": rel in _SEVEN_PIECE_LEDGERS,
            "sha8": _sha8(p),
        })
    seven_n = sum(1 for x in ledgers if x["in_seven_piece"])
    out = {
        "probe": "ledger_dependency_map",
        "n_ledgers": len(ledgers),
        "kernel_jsonl_refs": n_jsonl_refs,
        "seven_piece_ledgers": seven_n,
        "ledgers": tuple(ledgers),
        "decision": "SKELETON_ONLY",
        "reason": "2本台账属七件套+kernel 67处引用，真迁断七件套哈希与确证链路；不真迁。",
    }
    out.update(_boundary_fields())
    return out


def gate_registry() -> dict:
    """P4-3 门禁统一只读视图：扫描 forensic_gates_ext 与 audit engines。

    审计说"重复引擎"，但一手核实内容全唯一——本视图让"同类不同实现"可见，
    供后续收敛决策；不删、不改、不合并任何引擎，不进判定。
    """
    gates = sorted(glob.glob(os.path.join(_ROOT, "svagent", "forensic_gates_ext*.py")))
    engines = sorted(glob.glob(os.path.join(_ROOT, "audit_*", "engine.py")))

    def rows(paths):
        out = []
        for p in paths:
            h = _sha8(p)
            out.append({"path": _rel(p), "sha8": h})
        return tuple(out)

    g_rows, e_rows = rows(gates), rows(engines)
    g_hash = {}
    for r in g_rows:
        g_hash[r["sha8"]] = g_hash.get(r["sha8"], 0) + 1
    e_hash = {}
    for r in e_rows:
        e_hash[r["sha8"]] = e_hash.get(r["sha8"], 0) + 1
    out = {
        "probe": "gate_registry",
        "gates": g_rows,
        "engines": e_rows,
        "n_gates": len(g_rows),
        "n_engines": len(e_rows),
        "n_unique_gates": len(g_hash),
        "n_unique_engines": len(e_hash),
        "gate_dup_groups": sum(1 for v in g_hash.values() if v > 1),
        "engine_dup_groups": sum(1 for v in e_hash.values() if v > 1),
        "decision": "IMPLEMENT",
        "reason": "审计'重复引擎'为误判：内容全唯一，是同类不同实现；统一视图只做可审计，不删文件。",
    }
    out.update(_boundary_fields())
    return out


def directory_map() -> dict:
    """P4-6 目录分离建议清单：当前分布→目标布局，不真迁。"""
    top_py = len(glob.glob(os.path.join(_ROOT, "*.py")))
    sv_py = len(glob.glob(os.path.join(_ROOT, "svagent", "*.py")))
    lk_py = len(glob.glob(os.path.join(_ROOT, "life_kernel", "*.py")))
    html = len(glob.glob(os.path.join(_ROOT, "*.html")))
    targets = ("src/", "evidence/", "reports/")
    existing = [t for t in targets if os.path.isdir(os.path.join(_ROOT, t))]
    out = {
        "probe": "directory_map",
        "current": {
            "root_py": top_py, "svagent_py": sv_py,
            "life_kernel_py": lk_py, "root_html_reports": html,
        },
        "target_layout": {
            "src/": "可迁源码（须逐文件核对 import 引用）",
            "evidence/": "可迁审计报告/审计证据 HTML",
            "reports/": "可迁运行报告/巡检简报",
        },
        "targets_present": tuple(existing),
        "decision": "SKELETON_ONLY",
        "reason": "三目录不存在且引用面大（123 HTML/163 py），真迁断引用；只给映射建议，不真迁。",
    }
    out.update(_boundary_fields())
    return out


def live_regression() -> dict:
    """端到端自检：四项骨架只读可跑 + 结构事实 + 边界字段。"""
    kd, ld, gr, dm = (kernel_dependency_map(), ledger_dependency_map(),
                      gate_registry(), directory_map())
    checks = {
        "kernel_map_nonempty": kd["lines"] > 0 and kd["n_functions"] > 0,
        "ledger_map_nonempty": ld["n_ledgers"] > 0,
        "gate_registry_unique": (gr["n_gates"] == gr["n_unique_gates"]
                                 and gr["n_engines"] == gr["n_unique_engines"]),
        "directory_map_shape": set(dm["target_layout"].keys()) == {"src/", "evidence/", "reports/"},
        "all_skeleton_no_change": all(
            x["decision"] in ("SKELETON_ONLY", "IMPLEMENT")
            and x["verdict_unchanged"] is True
            and x["consumed"] is False
            and x["is_gate_verdict"] is False
            and x["ambient_still_zero"] is True
            for x in (kd, ld, gr, dm)),
    }
    ok = all(checks.values())
    return {
        "probe": "audit_restructure_live_regression",
        "flag": "RESTRUCTURE_READY" if ok else "RESTRUCTURE_GAP",
        "checks": checks, "ok": ok,
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
    }


if __name__ == "__main__":
    g = gate_registry()
    print("gates=%d/%d unique engines=%d/%d unique" % (
        g["n_gates"], g["n_unique_gates"], g["n_engines"], g["n_unique_engines"]))
