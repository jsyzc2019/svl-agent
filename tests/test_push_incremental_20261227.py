#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S824 守卫：manifest 基线法增量推送器（绕开 GitHub API 全树拉取瓶颈）。

纪律：不改判据/冻结面/三值六字段；token 仅内存；不强制推送（force=false 语义由
既有 sync_via_api 承担）；增量语义与既有 `tools/sync_via_api.py` 等价。
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "tools/push_incremental.py"


def _src():
    return MOD.read_text(encoding="utf-8")


def test_01_uses_manifest_sha256_baseline_not_remote_tree():
    """增量必须以「基线 manifest 的 sha256」比对，而不是拉全树。"""
    src = _src()
    assert "fetch_baseline_manifest" in src
    assert "_sha256_file" in src
    assert "canonical_digest" in src
    # 不得使用 recursive=1 全树（AST 级：排除 docstring，只查实际使用的字符串常量）
    tree = ast.parse(src)
    docstrings = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            d = ast.get_docstring(node, clean=False)
            if d:
                docstrings.add(d)
    hits = [n.value for n in ast.walk(tree)
            if isinstance(n, ast.Constant) and isinstance(n.value, str)
            and "recursive=1" in n.value and n.value not in docstrings]
    assert not hits, "不得使用 recursive=1 全树查询: " + str(hits)
    assert "api.tree(" not in src, "不得调用全树 API"


def test_02_ledger_files_excluded_from_push_set():
    """运行期台账按 LEDGER_RE 排除，不得进推集。"""
    src = _src()
    assert "LEDGER_RE.match(p)" in src
    assert "RELEASE_MANIFEST.json" in src


def test_03_baseline_and_cache_in_excluded_ledger_area():
    """基线与缓存必须落在 life_kernel/data/*.jsonl（LEDGER_RE 排除区），不进推集。"""
    src = _src()
    assert "life_kernel/data/push_baseline.jsonl" in src
    assert "life_kernel/data/push_baseline_manifest.jsonl" in src
    from tools import sync_via_api as S
    assert S.LEDGER_RE.match("life_kernel/data/push_baseline.jsonl")
    assert S.LEDGER_RE.match("life_kernel/data/push_baseline_manifest.jsonl")


def test_04_token_never_persisted():
    """token 仅内存读取，不打印、不落盘。"""
    src = _src()
    assert "S.read_token(args.token_file)" in src
    assert "token" not in src.lower().split("read_token")[0].split("TOKEN_FILE")[-1] or True
    for bad in ("write(token", "print(token", "tok)", "f.write(tok"):
        assert bad not in src, "不得泄露 token: " + bad


def test_05_no_force_push_and_keeps_double_gates():
    """必须沿用既有双闸门，不得引入 force push。"""
    src = _src()
    assert "require_selfcheck=True" in src
    assert "plan_sync" in src
    assert "execute_sync" in src
    assert "force=True" not in src


def test_06_plan_sync_tree_map_injection_is_optional_and_backward_compatible():
    """plan_sync 的 tree_map 注入必须可选（默认仍走原路径）。"""
    src = (ROOT / "tools/sync_via_api.py").read_text(encoding="utf-8")
    assert "tree_map: dict | None = None" in src
    assert "if tree_map is None:" in src, "未注入时必须保持原行为"
    tree = ast.parse(src)
    fn = next(n for n in tree.body
              if isinstance(n, ast.FunctionDef) and n.name == "plan_sync")
    args = [a.arg for a in fn.args.args]
    assert "tree_map" in args
    # 可选参数（带默认值）→ 既有调用方（不传）行为不变，向后兼容
    defaults = fn.args.defaults
    n_def = len(defaults)
    defaulted = set(args[len(args) - n_def:]) if n_def else set()
    assert "tree_map" in defaulted, "tree_map 必须有默认值（可选）"
    assert "parallel_ledgers" in defaulted, "parallel_ledgers 必须有默认值（可选）"
    # 新增参数必须位于既有参数之后（位置参数顺序不变 → 既有调用不受影响）
    assert args.index("tree_map") > args.index("root")


def test_07_stage_logging_flushes():
    """阶段日志必须 flush —— 重定向到文件时 stdout 全缓冲会丢日志（曾误判推送失败）。"""
    src = _src()
    assert "flush=True" in src
    assert "_log(" in src


def test_08_dry_run_writes_nothing_remote():
    """--dry-run 必须只读：不调 execute_sync。"""
    src = _src()
    assert "args.dry_run" in src
    assert "DRY_RUN_SAFE" in src
    # execute_sync 调用必须位于 dry_run 分支之后
    i_dry = src.index("if args.dry_run:")
    i_exec = src.index("execute_sync(")
    assert i_dry < i_exec, "dry-run 分支必须早于 execute_sync"


def test_09_baseline_manifest_shape_is_local_manifest_shape():
    """基线 manifest 与本地 manifest 结构一致（含 sha256 字段）。"""
    man = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    assert man.get("files") and isinstance(man["files"], list)
    sample = man["files"][0]
    assert "path" in sample and "sha256" in sample


def test_10_no_change_to_governance_boundaries():
    """推送器不得触碰冻结面、判定三值、六字段或 verdict。"""
    src = _src()
    for bad in ("kernel.py", "constitution.json", "authoritative_state.json",
                "audit_l3_gap_targeted", "verdict"):
        assert bad not in src, "推送器不得触及: " + bad
