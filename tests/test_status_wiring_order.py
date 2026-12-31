#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""§4S868 接线顺序单元守卫（shift-left lint_rule/unit_guard 层）。

缺陷（2026-12-30 真实发生）：status.py do_quick 首版把 fguard_ok 的计算块放在
all_ok 之后，manifest OK 时 `and` 链求值到 fguard_ok 触发 UnboundLocalError
（真实 traceback 已落账 §4S868；tmp 复现须 manifest OK 方可触发，and 短路掩盖）。

本守卫把检查左移到最早可自动执行层：不依赖运行时与 manifest 状态，直接对
do_quick 函数体做 AST 静态分析——all_ok 赋值语句中加载（Load）的每个名字，
必须在函数体内（参数或更早语句）已有绑定。可捕获同类「接线错序」缺陷，
不限 fguard 一处。

目标路径可用环境变量 STATUS_WIRING_TARGET 覆盖（红→绿见证用），默认本仓 status.py。
"""
from __future__ import annotations

import ast
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_TARGET = os.path.join(ROOT, "tools", "status.py")


def _do_quick_fn(tree: ast.Module):
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == "do_quick":
            return node
    return None


def check_wiring(target: str = "") -> dict:
    path = target or os.environ.get("STATUS_WIRING_TARGET", DEFAULT_TARGET)
    src = open(path, encoding="utf-8").read()
    tree = ast.parse(src)
    fn = _do_quick_fn(tree)
    if fn is None:
        return {"schema": "wiring-order-guard/v1", "ok": False, "reason": "do_quick NOT FOUND"}
    # 逐语句前向扫描：记录已绑定名字（参数 + 赋值目标/for 目标/with as/导入别名）
    bound = {a.arg for a in fn.args.args} | {a.arg for a in fn.args.kwonlyargs}
    if fn.args.vararg: bound.add(fn.args.vararg.arg)
    if fn.args.kwarg: bound.add(fn.args.kwarg.arg)
    violations = []
    for stmt in fn.body:
        if isinstance(stmt, ast.Assign) and any(
                isinstance(n, ast.Name) and n.id == "all_ok" for n in stmt.targets):
            loads = {n.id for n in ast.walk(stmt.value)
                     if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Load)}
            missing = sorted(loads - bound)
            if missing:
                violations.append({"line": stmt.lineno, "unbound_at_use": missing})
            break  # 只审第一条 all_ok 赋值
        for n in ast.walk(stmt):
            if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store):
                bound.add(n.id)
            elif isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                bound.add(n.name)
            elif isinstance(n, ast.alias):
                bound.add(n.asname or n.name.split(".")[0])
            elif isinstance(n, ast.ExceptHandler) and n.name:
                bound.add(n.name)
    return {"schema": "wiring-order-guard/v1", "ok": not violations,
            "target": path, "violations": violations,
            "note": "all_ok 引用名必须在赋值前已绑定（参数/更早语句）；捕获 do_quick 接线错序类缺陷"}


if __name__ == "__main__":
    import json, sys
    r = check_wiring()
    print(json.dumps(r, ensure_ascii=False, indent=1))
    sys.exit(0 if r["ok"] else 1)
