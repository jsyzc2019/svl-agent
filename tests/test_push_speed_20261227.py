#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S825 守卫：远端推送效率根治机制（防止性能退化 + 判据强度不被削弱）。

用户裁定（2026-12-27 15:50）：「必须把推送效率提高1倍以上」。
本守卫锁住：① 关键路径不得再拉全树；② blob 必须并发；③ 基线走本地快照；
④ 守卫判据强度不得因提速而削弱；⑤ 大响应必须流式读。
"""
import ast
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SYNC = ROOT / "tools/sync_via_api.py"
PUSH = ROOT / "tools/push_incremental.py"
BENCH = ROOT / "audit_external/push_speed_benchmark_20261227.json"


def _src(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _docstrings(tree: ast.AST) -> set:
    out = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            d = ast.get_docstring(node, clean=False)
            if d:
                out.add(d)
    return out


def test_01_benchmark_evidence_present_and_shows_speedup():
    d = json.loads(BENCH.read_text(encoding="utf-8"))
    m = d["measured_result"]
    assert m["plan_sync_speedup"] >= 2.0, "plan_sync 提速必须 ≥2 倍（用户要求 1 倍以上）"
    assert m["full_push_speedup"] >= 2.0, "完整推送提速必须 ≥2 倍"
    assert m["achieved"] is True
    # 必须是真实实测而非断言式声明
    assert d["api_latency_profile_first_hand"]["GET_tree_recursive_6941_entries"]
    assert d["root_causes_found"] and len(d["root_causes_found"]) >= 5


def test_02_guard_equivalence_proof_recorded():
    d = json.loads(BENCH.read_text(encoding="utf-8"))
    eq = d["guard_equivalence_proof"]
    assert eq["equivalence"]["guard_flag_equal"] is True
    assert eq["equivalence"]["would_lose_equal"] is True
    assert eq["equivalence"]["remote_missing_equal"] is True
    assert eq["old_counts"] == eq["new_counts"], "新旧路径的守卫计数必须逐项全等"
    assert "保守拒绝" in eq["argument"], "必须论证提速后判定偏保守而非放行"


def test_03_by_dir_mode_does_not_fetch_full_tree():
    """by_dir 模式下 plan_sync 不得调用全树 API（149s 的主因）。"""
    tree = ast.parse(_src(SYNC))
    fn = next(n for n in tree.body
              if isinstance(n, ast.FunctionDef) and n.name == "plan_sync")
    src = ast.get_source_segment(_src(SYNC), fn) or ""
    # 全树调用必须在 by_dir 分支之外
    assert "api.tree(head_sha)" in src
    # 断言 api.tree 调用不在 ledger_baseline_by_dir 分支内
    branch = src.split("if ledger_baseline_by_dir:")[1].split("elif tree_map is None:")[0]
    assert "api.tree(" not in branch, "by_dir 分支内不得拉全树"
    # 且 by_dir 分支必须先于 tree_map is None 分支
    assert src.index("if ledger_baseline_by_dir:") < src.index("elif tree_map is None:")


def test_04_blob_creation_is_parallel_but_still_verified():
    """建 blob 必须并发，且仍逐个与本地 git_blob_sha 对拍（判据不放宽）。"""
    src = _src(SYNC)
    fn = next(n for n in ast.parse(src).body
              if isinstance(n, ast.FunctionDef) and n.name == "execute_sync")
    body = ast.get_source_segment(src, fn) or ""
    assert "ThreadPoolExecutor" in body, "建 blob 必须并发"
    assert "git_blob_sha(raw)" in body, "仍须逐个与本地 git_blob_sha 对拍"
    assert "SyncRefused" in body, "对拍失败必须拒"


def test_05_baseline_is_local_snapshot_not_remote_fetch():
    """基线必须走本地快照；远端拉取仅作兜底。"""
    src = _src(PUSH)
    assert "load_baseline_snapshot" in src
    assert "save_baseline_snapshot" in src
    assert "local_snapshot" in src
    # 本地快照落排除区
    from tools import sync_via_api as S
    assert S.LEDGER_RE.match("life_kernel/data/push_baseline_manifest.jsonl")
    assert S.LEDGER_RE.match("life_kernel/data/push_baseline.jsonl")


def test_06_guard_baseline_not_truncated():
    """守卫的 remote_ledgers 基线不得按待推清单裁剪（那会去掉守卫前提）。"""
    src = _src(SYNC)
    fn = next(n for n in ast.parse(src).body
              if isinstance(n, ast.FunctionDef) and n.name == "fetch_remote_ledgers")
    body = ast.get_source_segment(src, fn) or ""
    assert "files" not in body.split('"""')[0], "fetch_remote_ledgers 不得按待推清单裁剪"
    # by_dir 版本：待推台账取全文，其余取元信息（非裁剪）
    fn2 = next(n for n in ast.parse(src).body
               if isinstance(n, ast.FunctionDef) and n.name == "fetch_remote_ledgers_by_dir")
    body2 = ast.get_source_segment(src, fn2) or ""
    assert "full_text_paths" in body2
    assert "api.blob(sha)" in body2, "待推台账必须取全文"


def test_07_large_responses_are_streamed():
    """大响应必须流式分块读（曾出现 IncompleteRead）。"""
    src = _src(SYNC)
    assert "resp.read(65536)" in src
    assert "chunks" in src


def test_08_stage_logs_flush():
    """阶段日志必须 flush（stdout 全缓冲曾致日志全丢、误判推送失败）。"""
    src = _src(PUSH)
    assert "flush=True" in src


def test_09_git_channel_rejection_recorded():
    """git push 通道已被实测证伪（fetch 8 分钟未完成），须留痕以免重复尝试。"""
    d = json.loads(BENCH.read_text(encoding="utf-8"))
    rej = d["rejected_alternative"]
    assert rej["result"] == "REJECTED_BY_MEASUREMENT"
    assert "8 分钟" in rej["evidence"] or "8 分钟" in rej["evidence"].replace(" ", " ")


def test_10_discipline_boundaries_unchanged():
    """提速不得触碰：冻结面、判定三值、六字段、force push。"""
    for p in (SYNC, PUSH):
        src = _src(p)
        assert "force=True" not in src
        for bad in ("kernel.py", "constitution.json", "authoritative_state.json",
                    "audit_l3_gap_targeted"):
            assert bad not in src, p.name + " 不得触及: " + bad
    # 双闸门仍在
    src = _src(PUSH)
    assert "require_selfcheck=True" in src
    assert "plan_sync" in src and "execute_sync" in src
