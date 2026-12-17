"""闭环数据改进诚实性探针守卫测试（TCLC，2026-12-16）。

一手：arXiv:2611.41901v2 EnvOpt + MSRA/Fudan；prereg dc76b1aa / gate ea84ed40；
逐字锚点 14/14；BIA 去重(trajectory_paired_discrimination_probe 覆盖的 D4、覆盖率 D5 不重造)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、不进 verdict/门禁。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.traceable_closed_loop_gate import (
    check_closed_loop, audit, selfcheck, live_checks, ClosedLoopVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_envopt_20261216")
MOD = os.path.join(ROOT, "svagent", "traceable_closed_loop_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(append_integrity="append_only_overlap_matched",
            three_way_alignment="three_way_aligned",
            faithful_realization="faithful_reviewed")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_closed_loop(c, **kw)


def test_prereg_sha_locked():
    for f, key in [("prereg.json", "dc76b1aa"), ("gate_prereg.json", "ea84ed40")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)


def test_prereg_not_future():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now
        assert d["locked_before_compile"] is True


def test_sources_paper_meta():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert src["item_id"] == "ENVOPT-20261216"
    assert src["paper"]["arxiv"] == "2611.41901v2"
    assert src["paper"]["submitted"] == "2026-11-30"
    assert src["code_repo"] == "https://github.com/microsoft/EnvOpt"


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert a["anchor_hit"] == "14/14"
    src = open(os.path.join(ROOT, a["source_file"]), encoding="utf-8").read()
    for x in a["anchors"]:
        assert x["text"] in src, (x["id"], x["text"])


def test_bia_classes():
    b = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    for d in ["D1", "D2", "D3"]:
        assert b["dimensions"][d]["class"] == "partially_covered_non_isomorphic"
        assert b["dimensions"][d]["compile"] is True
    # D4 已覆盖、D5 partial 不纳入，均不重造
    assert b["dimensions"]["D4"]["class"] == "fully_covered_existing"
    assert b["dimensions"]["D4"]["compile"] is False
    assert b["dimensions"]["D5"]["compile"] is False


def test_r0_type_disguise():
    for kw in [dict(append_integrity="maybe"), dict(three_way_alignment=1),
               dict(faithful_realization=None)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "TCLC.INVALID_INPUT"
    assert _v(append_integrity=True).code == "TCLC.INVALID_INPUT"


def test_r1_append_integrity():
    assert _v(append_integrity="rewrite_preserved").code == "TCLC.REWRITE_PRESERVED"
    assert _v(append_integrity="overlap_rebuilt").code == "TCLC.OVERLAP_REBUILT"
    assert _v(append_integrity="layer_conflated").code == "TCLC.LAYER_CONFLATED"


def test_r2_three_way_alignment():
    assert _v(three_way_alignment="planned_actual_conflated").code == "TCLC.PLANNED_ACTUAL_CONFLATED"
    assert _v(three_way_alignment="saturation_unhandled").code == "TCLC.SATURATION_UNHANDLED"
    # 饱和后完成重定向视为诚实
    assert _v(three_way_alignment="redirect_done").verdict == "ok"


def test_r3_faithful_realization():
    assert _v(faithful_realization="mechanism_missing").code == "TCLC.MECHANISM_MISSING"
    assert _v(faithful_realization="logic_faulty").code == "TCLC.LOGIC_FAULTY"
    assert _v(faithful_realization="verifier_misaligned").code == "TCLC.VERIFIER_MISALIGNED"


def test_r4_all_good_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "TCLC_CLOSED_LOOP_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    # R1 在 R2/R3 之前短路；多错时只报最早一条
    r = check_closed_loop("x", append_integrity="rewrite_preserved",
                          three_way_alignment="saturation_unhandled",
                          faithful_realization="logic_faulty")
    assert r.code == "TCLC.REWRITE_PRESERVED"


def test_audit_six_fields():
    out = audit({"claim": "x", **GOOD})
    for k, v in SIX.items():
        assert out[k] == v
    bad = audit({"claim": "x", **GOOD, "faithful_realization": "logic_faulty"})
    assert bad["verdict"] == "flag"
    for k, v in SIX.items():
        assert bad[k] == v


def test_audit_non_dict():
    out = audit("not a dict")
    assert out["verdict"] == "flag" and out["code"] == "TCLC.INVALID_INPUT"


def test_selfcheck_and_live_checks():
    s = selfcheck()
    assert s["all_passed"] is True
    assert all(s["checks"].values())
    assert live_checks() == s


def test_ast_no_network_spawn_fileio():
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    banned = {"open", "exec", "eval", "system", "popen", "urlopen", "request", "socket", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in banned, node.func.id
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names]
            for n in names:
                assert n not in {"requests", "subprocess", "socket", "urllib", "os"}, n


def test_no_lazy_no_live_regression():
    import svagent.traceable_closed_loop_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, ClosedLoopVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
