#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S826 守卫：`--all` 强制全量推不得卡死（实测 >900s 超时 → 168.8s）。

锁定三件事：
① `--all` 必须先比对远端已有 blob 并跳过（分层 tree，零内容上传）；
② 分层 tree 比对**不得**退化为 `recursive=1` 全树（149.3s）；
③ 跳过逻辑必须用 **git blob sha** 比对（内容寻址），而非 sha256 混用。
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYNC = ROOT / "tools/sync_via_api.py"
PUSH = ROOT / "tools/push_incremental.py"
EVID = ROOT / "audit_external/push_all_forced_probe_20261227.json"


def _src(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def test_01_probe_evidence_shows_would_hang_and_fix_works():
    d = json.loads(EVID.read_text(encoding="utf-8"))
    raw = d["raw_all_run"]
    fixed = d["optimized_all_run"]
    assert raw["completed"] is False, "原始 --all 必须记录为未完成（实测被杀）"
    assert raw["timeout_seconds"] <= 900
    assert fixed["completed"] is True, "优化后 --all 必须真实成功"
    assert fixed["elapsed_seconds"] < 300, "优化后 --all 必须在 300s 内完成"
    # 必须记录真实的文件规模与传输量
    scale = d["scale_first_hand"]
    assert scale["push_set_excluding_ledgers"] == 6392 and scale["total_MB"] > 200


def test_02_all_must_skip_remote_existing_blobs():
    """--all 必须先比对远端已有 blob 并跳过（否则 6392 次上传 → 卡死）。"""
    src = _src(PUSH)
    assert "fetch_remote_blob_map" in src
    assert "blob-skip" in src
    assert "--no-blob-skip" in src, "必须保留关闭优化的开关（用于对照实测）"
    fn = next(n for n in ast.parse(src).body
              if isinstance(n, ast.FunctionDef) and n.name == "main")
    body = ast.get_source_segment(src, fn) or ""
    assert "remote_hit" in body and "need_upload" in body


def test_03_blob_map_uses_layered_tree_not_recursive():
    """分层 tree 比对不得用 recursive=1 全树（实测 59–149.3s）。"""
    src = _src(SYNC)
    tree = ast.parse(src)
    fn = next(n for n in tree.body
              if isinstance(n, ast.FunctionDef) and n.name == "fetch_remote_blob_map")
    body = ast.get_source_segment(src, fn) or ""
    assert "_descend" in body, "必须按目录分层下钻"
    # AST 精确判定：函数体（去掉 docstring）内不得出现 recursive=1 的字符串常量
    docstring_nodes = set()
    for node in ast.walk(fn):
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant) \
                and isinstance(node.value.value, str):
            docstring_nodes.add(id(node.value))
    for node in ast.walk(fn):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if "recursive=1" in node.value and id(node) not in docstring_nodes:
                raise AssertionError("recursive=1 只允许出现在文档说明中，实际代码不得使用")
    # 也不得调用全树 API（api.tree）
    calls = [n for n in ast.walk(fn) if isinstance(n, ast.Call)]
    for c in calls:
        seg = ast.get_source_segment(src, c) or ""
        assert "api.tree(" not in seg, "分层比对不得调用全树 API"
    # 说明：`GitHubAPI.tree()` 方法本身仍含 recursive=1（plan_sync 的**默认**路径，
    # 保持向后兼容）；by_dir 模式不经过它。本守卫只要求**分层比对函数**不用全树。


def test_04_skip_comparison_uses_git_blob_sha():
    """跳过判定必须用 git blob sha（内容寻址），不能混用 sha256。"""
    src = _src(PUSH)
    fn = next(n for n in ast.parse(src).body
              if isinstance(n, ast.FunctionDef) and n.name == "main")
    body = ast.get_source_segment(src, fn) or ""
    assert "git_blob_sha" in body, "跳过判定必须用 git blob sha"
    # 不能把 sha256 与 blob sha 直接比较
    assert "remote_map.get(p) == _sha256_file" not in body


def test_05_content_addressing_rationale_recorded():
    """必须记录「GitHub 对象内容寻址 → 已有 blob 无需重传」这一依据。"""
    d = json.loads(EVID.read_text(encoding="utf-8"))
    assert "content_address" in d.get("mechanism", "").lower() or \
           "内容寻址" in d.get("mechanism", "")
    assert d["optimized_all_run"]["remote_hit"] >= 6000


def test_06_no_force_and_discipline_unchanged():
    src = _src(PUSH) + _src(SYNC)
    assert "force=True" not in src
    for bad in ("kernel.py", "constitution.json", "authoritative_state.json",
                "audit_l3_gap_targeted"):
        assert bad not in src, "推送器不得触及: " + bad
    assert "require_selfcheck=True" in _src(PUSH)
    assert "plan_sync" in _src(PUSH) and "execute_sync" in _src(PUSH)


def test_07_interrupt_left_no_remote_side_effect():
    """被超时中断的原始 --all 实测不得在远端留下提交（诚实性要求）。"""
    d = json.loads(EVID.read_text(encoding="utf-8"))
    assert d["raw_all_run"]["remote_commit_created"] is False
    assert d["raw_all_run"]["create_tree_reached"] is False
