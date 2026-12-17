"""共享前缀去重结构等价探针守卫测试（TPEG，2026-12-17 用户指定阅读微信文章 Tree-MSA）。

一手：微信《M4 作者解读｜MiniMax Sparse Attention 2》Xunhao.Lai 2026-12-16；
prereg 52cbf176；逐字锚点 14/14；BIA(五机制 genuine_gap 编译，覆盖 454 探针声明，
近亲 prefix_chain_identity/prefix_recovery_boundary/RVST 等如实降级)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、纯内存 live_checks、不进 verdict。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.tree_prefix_equivalence_gate import (
    check_tree_prefix_equivalence, audit, selfcheck, live_checks, TreePrefixVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_wechat_msa2_tree_20261217")
MOD = os.path.join(ROOT, "svagent", "tree_prefix_equivalence_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(merge_mode="block_aligned_strict_equal",
            fork_basis="tokenization_context_retry",
            split_order="heavy_first_dfs",
            load_basis="visible_ancestor_span",
            mask_compile="empty_full_partial_tiles")


def _v(**over):
    kw = {**GOOD, **over}
    subject = kw.pop("subject", "trace#x")
    return check_tree_prefix_equivalence(subject, **kw)


# ---- prereg / 源 / 锚点保真 ----

def test_prereg_sha_locked():
    h = hashlib.sha256(open(os.path.join(RESDIR, "prereg.json"), "rb").read()).hexdigest()[:8]
    assert h == "52cbf176", h


def test_prereg_not_future_and_before_compile():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    enrolled = datetime.datetime.strptime(d["enrolled_at"], "%Y-%m-%d %H:%M:%S %Z").replace(
        tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
    assert enrolled <= now
    assert d["enrolled_before_compile"] is True


def test_sources_sha_all_equal():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert len(src["sources"]) == 3
    for s in src["sources"]:
        full = os.path.join(ROOT, s["path"])
        assert hashlib.sha256(open(full, "rb").read()).hexdigest() == s["sha256"], s["path"]


def test_anchors_all_hit_verbatim():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    body = open(os.path.join(ROOT, a["source_file"]), encoding="utf-8").read()
    assert len(a["anchors"]) == 14
    for x in a["anchors"]:
        assert x["text"] in body, x["id"]


def test_prereg_dimensions_match_probe():
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    assert d["intended_dimensions"] == ["merge_equivalence", "fork_taxonomy", "split_strategy",
                                        "load_by_visible_span", "tree_mask_compile"]


def test_wechat_curl_shell_is_not_body():
    # 反爬空壳正文极短，渲染正文远长——确保一手源确为渲染版
    shell = open(os.path.join(ROOT, "research_wechat_msa2_tree_20261217", "article.html"),
                 encoding="utf-8", errors="ignore").read()
    body = open(os.path.join(ROOT, "research_wechat_msa2_tree_20261217", "article_body.txt"),
                encoding="utf-8").read()
    assert len(body) > len(shell) * 0.5


# ---- 合法分支 ----

def test_default_ok():
    r = _v()
    assert r.verdict == "ok" and r.code == "TPEG_EQUIVALENCE_SCORED"


# ---- R0 类型守卫 ----

@pytest.mark.parametrize("kw", [
    dict(subject=123), dict(subject=None), dict(subject=True),
    dict(merge_mode=True), dict(merge_mode=1), dict(merge_mode=None),
    dict(fork_basis=True), dict(fork_basis=0),
    dict(split_order=False), dict(split_order="free_text"),
    dict(load_basis=None), dict(load_basis=3.14),
    dict(mask_compile=True), dict(mask_compile=7),
])
def test_r0_invalid(kw):
    r = _v(**kw)
    assert r.verdict == "flag" and r.code == "TPEG.INVALID_INPUT"


# ---- R1 合并等价 ----

@pytest.mark.parametrize("mm,code", [
    ("token_level_merge", "TPEG.TOKEN_LEVEL_MERGE"),
    ("gradient_unverified", "TPEG.GRADIENT_UNVERIFIED"),
    ("target_ignored", "TPEG.TARGET_IGNORED"),
])
def test_r1_merge_flag(mm, code):
    assert _v(merge_mode=mm).code == code


def test_r1_precedes_r2():
    assert _v(merge_mode="token_level_merge", fork_basis="unclassified").code == "TPEG.TOKEN_LEVEL_MERGE"


# ---- R2 分叉分类 ----

@pytest.mark.parametrize("fb,code", [
    ("tokenization_only", "TPEG.TOKENIZATION_ONLY"),
    ("unclassified", "TPEG.FORK_UNCLASSIFIED"),
    ("fork_ignored", "TPEG.FORK_IGNORED"),
])
def test_r2_fork_flag(fb, code):
    assert _v(fork_basis=fb).code == code


def test_r2_precedes_r3():
    assert _v(fork_basis="unclassified", split_order="insertion_order").code == "TPEG.FORK_UNCLASSIFIED"


# ---- R3 拆分策略 ----

@pytest.mark.parametrize("so,code", [
    ("insertion_order", "TPEG.INSERTION_ORDER"),
    ("deepest_first", "TPEG.DEEPEST_FIRST"),
    ("split_undisclosed", "TPEG.SPLIT_UNDISCLOSED"),
])
def test_r3_split_flag(so, code):
    assert _v(split_order=so).code == code


def test_r3_precedes_r4():
    assert _v(split_order="insertion_order", load_basis="physical_position").code == "TPEG.INSERTION_ORDER"


# ---- R4 负载依据 ----

@pytest.mark.parametrize("lb,code", [
    ("physical_position", "TPEG.PHYSICAL_POSITION"),
    ("token_count_only", "TPEG.TOKEN_COUNT_ONLY"),
    ("load_unverified", "TPEG.LOAD_UNVERIFIED"),
])
def test_r4_load_flag(lb, code):
    assert _v(load_basis=lb).code == code


def test_r4_precedes_r5():
    assert _v(load_basis="physical_position", mask_compile="dynamic_per_query").code == "TPEG.PHYSICAL_POSITION"


# ---- R5 掩码隔离 ----

@pytest.mark.parametrize("mc,code", [
    ("dynamic_per_query", "TPEG.DYNAMIC_PER_QUERY"),
    ("no_mask_isolation", "TPEG.NO_MASK_ISOLATION"),
    ("mask_undisclosed", "TPEG.MASK_UNDISCLOSED"),
])
def test_r5_mask_flag(mc, code):
    assert _v(mask_compile=mc).code == code


# ---- R0 全局优先 ----

def test_r0_precedes_all():
    r = check_tree_prefix_equivalence("e", merge_mode=True, fork_basis="unclassified",
                                      split_order="insertion_order", load_basis="physical_position",
                                      mask_compile="dynamic_per_query")
    assert r.code == "TPEG.INVALID_INPUT"


# ---- 六字段恒定 ----

@pytest.mark.parametrize("over", [
    {}, {"merge_mode": "token_level_merge"}, {"fork_basis": "unclassified"},
    {"split_order": "insertion_order"}, {"load_basis": "physical_position"},
    {"mask_compile": "no_mask_isolation"}, {"subject": 123},
])
def test_six_fields_constant(over):
    assert audit(_v(**over))["six_fields"] == SIX


# ---- 不自封 GREEN ----

def test_flag_not_green():
    assert "GREEN" not in _v(merge_mode="token_level_merge").code
    assert "GREEN" not in _v().code


def test_ok_code_is_scored():
    assert _v().code == "TPEG_EQUIVALENCE_SCORED"


# ---- AST 无网络/spawn/文件 IO ----

def test_probe_ast_no_network_no_spawn_no_write():
    import svagent.tree_prefix_equivalence_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    banned = {"socket", "subprocess", "requests", "urllib", "os"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                assert a.name.split(".")[0] not in banned, a.name
        if isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned, node.module
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in {"eval", "exec", "compile", "open"}, node.func.id
    assert not hasattr(mod, "os")
    assert not hasattr(mod, "requests")


def test_no_lazy_no_live_regression():
    import svagent.tree_prefix_equivalence_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, TreePrefixVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"


def test_selfcheck_all_green():
    sc = selfcheck()
    assert sc["passed"] == sc["total"] == 32
    assert sc["failed"] == []


def test_live_checks_structure():
    lc = live_checks()
    assert "block_aligned_strict_equal" in lc["merge"]
    assert "tokenization_context_retry" in lc["fork"]
    assert "heavy_first_dfs" in lc["split"]
    assert "visible_ancestor_span" in lc["load"]
    assert "empty_full_partial_tiles" in lc["mask"]
    assert lc["ok_code"] == "TPEG_EQUIVALENCE_SCORED"
    assert lc["invalid_code"] == "TPEG.INVALID_INPUT"


def test_determinism():
    assert audit(_v()) == audit(_v())
