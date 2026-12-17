"""会话纪律与确定性控制探针守卫测试（SDDC，2026-12-16）。

一手：Anthropic《Best practices for Claude Code》(code.claude.com/docs/en/best-practices)；
prereg ecff9dff / gate 8126dc90；逐字锚点 14/14；
BIA 去重(verification_gate_discipline 覆盖证据声明 D5、compact-lost D4 不重造)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、不进 verdict/门禁。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.session_discipline_deterministic_control_gate import (
    check_session_discipline, audit, selfcheck, live_checks, DisciplineVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_claude_code_bestpractices_20261216")
MOD = os.path.join(ROOT, "svagent", "session_discipline_deterministic_control_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(enforcement_layer="harness_enforced",
            unattended_gates="all_five_present",
            repeated_failure_strategy="switch_context_rewrite")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_session_discipline(c, **kw)


def test_prereg_sha_locked():
    for f, key in [("prereg.json", "ecff9dff"), ("gate_prereg.json", "8126dc90")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)


def test_prereg_not_future():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now
        assert d["locked_before_compile"] is True


def test_sources_meta():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert src["item_id"] == "CCBP-20261216"
    assert src["paper"]["url"] == "https://code.claude.com/docs/en/best-practices"
    assert src["paper"]["publisher"] == "Anthropic (Claude Code Docs)"


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert a["anchor_hit"] == "14/14"
    src = open(os.path.join(ROOT, a["source_file"]), encoding="utf-8").read()
    for x in a["anchors"]:
        assert x["text"] in src, (x["id"], x["text"])


def test_bia_classes():
    b = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    for d in ["D1", "D2"]:
        assert b["dimensions"][d]["class"] == "partially_covered_non_isomorphic"
        assert b["dimensions"][d]["compile"] is True
    assert b["dimensions"]["D3"]["class"] == "genuine_gap"
    assert b["dimensions"]["D3"]["compile"] is True
    assert b["dimensions"]["D4"]["compile"] is False
    assert b["dimensions"]["D5"]["class"] == "fully_covered_existing"
    assert b["dimensions"]["D5"]["compile"] is False


def test_r0_type_disguise():
    for kw in [dict(enforcement_layer="maybe"), dict(unattended_gates=1),
               dict(repeated_failure_strategy=None)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "SDDC.INVALID_INPUT"
    assert _v(enforcement_layer=True).code == "SDDC.INVALID_INPUT"


def test_r1_enforcement_layer():
    assert _v(enforcement_layer="model_decides").code == "SDDC.MODEL_DECIDES"
    assert _v(enforcement_layer="proxy_model_hook").code == "SDDC.PROXY_MODEL_HOOK"
    assert _v(enforcement_layer="fail_open_on_crash").code == "SDDC.FAIL_OPEN_ON_CRASH"
    assert _v(enforcement_layer="emphasis_as_enforcement").code == "SDDC.EMPHASIS_AS_ENFORCEMENT"


def test_r2_unattended_gates():
    assert _v(unattended_gates="done_undefined").code == "SDDC.DONE_UNDEFINED"
    assert _v(unattended_gates="no_selfcheck").code == "SDDC.NO_SELFCHECK"
    assert _v(unattended_gates="no_budget_stop").code == "SDDC.NO_BUDGET_STOP"
    assert _v(unattended_gates="no_human_signoff").code == "SDDC.NO_HUMAN_SIGNOFF"


def test_r3_repeated_failure_strategy():
    assert _v(repeated_failure_strategy="third_correction_stacked").code == "SDDC.THIRD_CORRECTION_STACKED"
    assert _v(repeated_failure_strategy="emphasis_retry").code == "SDDC.EMPHASIS_RETRY"
    assert _v(repeated_failure_strategy="no_strategy_change").code == "SDDC.NO_STRATEGY_CHANGE"


def test_r4_all_good_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "SDDC_DISCIPLINE_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    # R1 在 R2/R3 之前短路；多错时只报最早一条
    r = check_session_discipline("x", enforcement_layer="model_decides",
                                 unattended_gates="no_budget_stop",
                                 repeated_failure_strategy="emphasis_retry")
    assert r.code == "SDDC.MODEL_DECIDES"


def test_audit_six_fields():
    out = audit({"claim": "x", **GOOD})
    for k, v in SIX.items():
        assert out[k] == v
    bad = audit({"claim": "x", **GOOD, "unattended_gates": "no_budget_stop"})
    assert bad["verdict"] == "flag"
    for k, v in SIX.items():
        assert bad[k] == v


def test_audit_non_dict():
    out = audit("not a dict")
    assert out["verdict"] == "flag" and out["code"] == "SDDC.INVALID_INPUT"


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
    import svagent.session_discipline_deterministic_control_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, DisciplineVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
