"""净贡献核算诚实性探针守卫测试（NIA，2026-12-16）。

一手：arXiv:2612.04990v1 EvoReasoner；prereg 7d12b65a / gate 068f0112；
逐字锚点 16/16；BIA 去重(mechanism_increment_isolation/gain_attribution/
distribution_estimand/bidirectional_calibration_guard 不重造或如实降级)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、不进 verdict/门禁。
"""
import ast
import datetime
import hashlib
import json
import os
import re

import pytest

from svagent.net_contribution_integrity_audit import (
    check_contribution, audit, selfcheck, live_checks, ContributionVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_evoreasoner_20261216")
MOD = os.path.join(ROOT, "svagent", "net_contribution_integrity_audit.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(net_decomposition="rescue_minus_regression",
            parent_preservation="offregion_preserved",
            denominator_discipline="subset_and_full_separated",
            reference_stability="frozen_gated_stable")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_contribution(c, **kw)


def test_prereg_sha_locked():
    for f, key in [("prereg.json", "7d12b65a"), ("gate_prereg.json", "068f0112")]:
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
    assert src["item_id"] == "EVOREASONER-20261216"
    assert src["paper"]["arxiv"] == "2612.04990v1"
    assert src["paper"]["submitted"] == "2026-12-03"
    assert src["paper"]["pdf_pages"] == 21


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert a["anchor_hit"] == "16/16"
    assert all(x["hit"] for x in a["anchors"])
    t = open(os.path.join(RESDIR, "sources", "EvoReasoner_fulltext.txt"), encoding="utf-8").read()
    norm = re.sub(r"\s+", " ", t)
    for x in a["anchors"]:
        text = norm if x["mode"] == "normalized" else t
        assert x["verbatim"] in text, (x["id"], x["verbatim"])


def test_bia_genuine_gap_only():
    b = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    for d in ["D1", "D2", "D3", "D4"]:
        assert b["dimensions"][d]["class"] == "genuine_gap"
        assert b["dimensions"][d]["compile"] is True
    # D5 有反向探针、D6 partial，均如实降级不编译
    assert b["dimensions"]["D5"]["compile"] is False
    assert b["dimensions"]["D6"]["compile"] is False


def test_r0_type_disguise():
    for kw in [dict(net_decomposition="maybe"), dict(parent_preservation=1),
               dict(denominator_discipline=None), dict(reference_stability=True)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "NIA.INVALID_INPUT"


def test_r1_gross_gain_only():
    r = _v(net_decomposition="gross_gain_only")
    assert r.code == "NIA.GROSS_GAIN_ONLY"
    r = _v(net_decomposition="rescue_only")
    assert r.code == "NIA.GROSS_GAIN_ONLY"


def test_r2_parent_overwritten():
    r = _v(parent_preservation="full_replace")
    assert r.code == "NIA.PARENT_OVERWRITTEN"
    r = _v(parent_preservation="preservation_unaddressed")
    assert r.code == "NIA.PARENT_OVERWRITTEN"


def test_r3_denominator_discipline():
    r = _v(denominator_discipline="subset_as_full")
    assert r.code == "NIA.SUBSET_AS_FULL"
    r = _v(denominator_discipline="oracle_as_live")
    assert r.code == "NIA.ORACLE_AS_LIVE"


def test_r4_reference_stability():
    r = _v(reference_stability="drifting_reference")
    assert r.code == "NIA.DRIFTING_REFERENCE"
    r = _v(reference_stability="single_signal_freeze")
    assert r.code == "NIA.SINGLE_SIGNAL_FREEZE"


def test_r5_all_good_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "NIA_CONTRIBUTION_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    # R1 在 R2/R3/R4 之前短路；多错时只报最早一条
    r = check_contribution("x", net_decomposition="gross_gain_only",
                           parent_preservation="full_replace",
                           denominator_discipline="oracle_as_live",
                           reference_stability="drifting_reference")
    assert r.code == "NIA.GROSS_GAIN_ONLY"


def test_audit_six_fields():
    out = audit({"claim": "x", **GOOD})
    for k, v in SIX.items():
        assert out[k] == v
    bad = audit({"claim": "x", **GOOD, "net_decomposition": "rescue_only"})
    assert bad["verdict"] == "flag"
    for k, v in SIX.items():
        assert bad[k] == v


def test_audit_non_dict():
    out = audit("not a dict")
    assert out["verdict"] == "flag" and out["code"] == "NIA.INVALID_INPUT"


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
    import svagent.net_contribution_integrity_audit as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    # 按 AST 名字/模块属性检查禁用符号，不做裸字符串搜索（docstring 里的纪律声明不算）
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, ContributionVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
