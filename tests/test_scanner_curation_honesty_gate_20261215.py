"""静态扫描器策展诚实性探针守卫测试（ASCV，2026-12-15）。

一手：github.com/beginwithu/agent-skills（main，1149 skills）；prereg 主 cbba20ad /
gate 382d517f；逐字锚点 22/22(SHA 9b68669e)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络、盲区 98/98/98、不进 verdict/门禁。
BIA：来源分级/二手保真/hook 治理/AST 控制流审计 fully_covered 不重造；本探针只判四维 genuine_gap。
"""
import ast
import hashlib
import inspect
import json
import os

import pytest

import svagent
from svagent.scanner_curation_honesty_gate import (
    check_curation, audit, selfcheck, live_checks, CurationVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_agent_skills_20261215")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(capability_boundary="bounded_cannot_guarantee",
            exemption_governance="reviewed_with_reason",
            finding_tiers="security_and_advisory_split",
            alias_handling="alias_resolved")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_curation(c, **kw)


# ---- 一手 prereg / 锚点 / SHA ----
def test_prereg_sha_locked():
    for f, key in [("prereg.json", "cbba20ad"), ("gate_prereg.json", "382d517f")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)


def test_prereg_not_future():
    import datetime
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now


def test_anchors_all_hit():
    d = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert d["anchor_hit"] == "22/22"
    assert all(r["hit"] for r in d["anchors"])
    assert hashlib.sha256(open(os.path.join(RESDIR, "anchors_final.json"), "rb").read()).hexdigest()[:8] == "9b68669e"


def test_anchor_verbatim_present_in_source():
    import re
    d = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    for r in d["anchors"]:
        f = os.path.join(RESDIR, "code", r["source"])
        norm = re.sub(r"\s+", " ", open(f, encoding="utf-8").read()).strip()
        assert re.sub(r"\s+", " ", r["verbatim"]).strip() in norm, r["id"]


# ---- M1 能力边界 ----
@pytest.mark.parametrize("bad", ["claimed_safe_by_static", "silent_no_boundary"])
def test_m1_overclaim(bad):
    r = _v(capability_boundary=bad)
    assert r.verdict == "flag" and r.code == "ASCV.OVERCLAIM_STATIC"


def test_m1_bounded_ok():
    assert _v(capability_boundary="bounded_cannot_guarantee").verdict == "ok"


# ---- M2 带理由复核豁免 ----
@pytest.mark.parametrize("bad", ["silent_allow", "rule_weakened_to_pass"])
def test_m2_unreviewed(bad):
    r = _v(exemption_governance=bad)
    assert r.verdict == "flag" and r.code == "ASCV.UNREVIEWED_EXEMPTION"


def test_m2_reviewed_ok():
    assert _v(exemption_governance="reviewed_with_reason").verdict == "ok"


# ---- M3 两级分流 ----
@pytest.mark.parametrize("bad", ["all_as_security", "security_as_advisory"])
def test_m3_tier_conflation(bad):
    r = _v(finding_tiers=bad)
    assert r.verdict == "flag" and r.code == "ASCV.TIER_CONFLATION"


def test_m3_split_ok():
    assert _v(finding_tiers="security_and_advisory_split").verdict == "ok"


# ---- M4 别名解析防绕过 ----
def test_m4_literal_only():
    r = _v(alias_handling="literal_name_only")
    assert r.verdict == "flag" and r.code == "ASCV.ALIAS_BYPASS"


def test_m4_alias_ok():
    assert _v(alias_handling="alias_resolved").verdict == "ok"


def test_all_good():
    r = _v()
    assert r.verdict == "ok" and r.code == "ASCV_CURATION_SCORED"


# ---- R0 类型伪装 ----
@pytest.mark.parametrize("bad", [1, 0, "maybe", None, True, False])
@pytest.mark.parametrize("field", ["capability_boundary", "exemption_governance", "finding_tiers", "alias_handling"])
def test_r0_disguise(bad, field):
    r = _v(**{field: bad})
    assert r.verdict == "flag" and r.code == "ASCV.INVALID_INPUT"


def test_r0_claim_non_string():
    r = check_curation(123)
    assert r.verdict == "flag" and r.code == "ASCV.INVALID_INPUT"


# ---- 短路优先级 R0 > R1 > R2 > R3 > R4 ----
def test_short_circuit_priority():
    r = _v(capability_boundary="claimed_safe_by_static", exemption_governance="silent_allow",
           finding_tiers="all_as_security", alias_handling="literal_name_only")
    assert r.code == "ASCV.OVERCLAIM_STATIC"
    r2 = _v(capability_boundary=1, exemption_governance="silent_allow")
    assert r2.code == "ASCV.INVALID_INPUT"


# ---- 六字段固定 ----
def test_six_fields_fixed_constant():
    import svagent.scanner_curation_honesty_gate as mod
    assert mod._SIX == SIX


def test_audit_six_fields():
    a = audit({"claim": "x"})
    for k, v in SIX.items():
        assert a[k] is v
    assert a["verdict"] == "ok"


def test_audit_bad_subject_keeps_six_fields():
    for bad in [None, 1, "x", []]:
        a = audit(bad)
        assert a["verdict"] == "flag"
        for k, v in SIX.items():
            assert a[k] is v


# ---- selfcheck / live_checks ----
def test_selfcheck_all_passed():
    r = selfcheck()
    assert isinstance(r["all_passed"], bool)
    assert r["all_passed"] is True
    assert len(r["checks"]) == 12
    assert all(v is True for v in r["checks"].values())


def test_live_checks_not_regression_alias():
    src = inspect.getsource(live_checks)
    assert "selfcheck" in src
    names = [n.name for n in ast.walk(ast.parse(open(
        os.path.join(ROOT, "svagent", "scanner_curation_honesty_gate.py"), encoding="utf-8").read()))
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    assert "live_regression" not in names


# ---- AST 真实节点：无网络/spawn/文件IO/exec-eval；无 _LAZY 注册 ----
def test_ast_no_network_spawn_io():
    path = os.path.join(ROOT, "svagent", "scanner_curation_honesty_gate.py")
    tree = ast.parse(open(path, encoding="utf-8").read())
    imports = []
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imports += [a.name for a in n.names]
        elif isinstance(n, ast.ImportFrom):
            imports.append(n.module or "")
    danger = {"urllib", "requests", "socket", "subprocess", "http", "os", "sys", "shutil", "pathlib"}
    assert not [m for m in imports if m and m.split(".")[0] in danger]
    calls = [n.func.id for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    assert not ({"exec", "eval", "open"} & set(calls))
    fns = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    assert "live_regression" not in fns
    assert "register" not in fns


# ---- BIA 真空纪律：不复制相邻探针维度 ----
def test_bia_no_duplicate_adjacent_probes():
    import svagent.scanner_curation_honesty_gate as mod
    allvals = set(mod._M1) | set(mod._M2) | set(mod._M3) | set(mod._M4)
    forbidden = {"secondary", "tier", "hook", "injection_surface", "contamination", "lifecycle"}
    assert not (allvals & forbidden)


def test_module_callable():
    assert callable(check_curation)
