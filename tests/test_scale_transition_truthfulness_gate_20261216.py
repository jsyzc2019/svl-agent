"""规模跃迁声明诚实性探针守卫测试（RVST，2026-12-16）。

一手：arXiv:2612.07395 MSA2 + MiniMax-M4 技术报告；prereg ccbaba2b / gate f103ae52；
逐字锚点 16/16；BIA 去重(claim_rigor/evaluation_rigor/capability_release_gate 不重造)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、盲区 98/98/98、不进 verdict/门禁。
"""
import ast
import hashlib
import json
import os

import pytest

from svagent.scale_transition_truthfulness_gate import (
    check_transition, audit, selfcheck, live_checks, TransitionVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_minimax_m4_20261216")
MOD = os.path.join(ROOT, "svagent", "scale_transition_truthfulness_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(validation_scale="target_scale_verified",
            regime_fidelity="deployment_regime_matched",
            anti_drift_guardrail="explicit_guardrail",
            evidence_discipline="prediction_then_observation")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_transition(c, **kw)


def test_prereg_sha_locked():
    for f, key in [("prereg.json", "ccbaba2b"), ("gate_prereg.json", "f103ae52")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)


def test_prereg_not_future():
    import datetime
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now


def test_sources_not_future():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert src["papers"][0]["submitted"] == "2026-12-04"
    assert src["papers"][1]["repo_commit_date"] == "2026-12-03"


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert a["anchor_hit"] == "16/16"
    assert all(x["hit"] for x in a["anchors"])
    msa = open(os.path.join(RESDIR, "sources", "MSA2_fulltext.html.txt"), encoding="utf-8").read()
    m4 = open(os.path.join(RESDIR, "sources", "M4_report.txt"), encoding="utf-8").read()
    texts = {"MSA2": msa, "M4": m4}
    for x in a["anchors"]:
        assert x["verbatim"] in texts[x["source"]], (x["id"], x["verbatim"])


def test_bia_genuine_gap_only():
    b = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    assert b["compile_decision"].startswith("仅编译 D_compile")
    assert b["dimensions"]["D_compile"]["class"] == "genuine_gap"


def test_r0_type_disguise():
    for kw in [dict(validation_scale="maybe"), dict(regime_fidelity=1),
               dict(anti_drift_guardrail=None), dict(evidence_discipline=True)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "RVST.INVALID_INPUT"


def test_r1_scale_extrapolation():
    r = _v(validation_scale="small_scale_only")
    assert r.code == "RVST.SMALL_SCALE_EXTRAPOLATION"
    r = _v(validation_scale="unverified")
    assert r.code == "RVST.SMALL_SCALE_EXTRAPOLATION"


def test_r2_regime_mismatch():
    r = _v(regime_fidelity="proxy_regime_only")
    assert r.code == "RVST.REGIME_MISMATCH"
    r = _v(regime_fidelity="regime_mismatch_undisclosed")
    assert r.code == "RVST.REGIME_MISMATCH"


def test_r3_no_guardrail():
    r = _v(anti_drift_guardrail="assumed_stable_no_guardrail")
    assert r.code == "RVST.NO_ANTI_DRIFT_GUARDRAIL"
    r = _v(anti_drift_guardrail="guardrail_absent_unaddressed")
    assert r.code == "RVST.NO_ANTI_DRIFT_GUARDRAIL"


def test_r4_posthoc_only():
    r = _v(evidence_discipline="posthoc_explanation_only")
    assert r.code == "RVST.POSTHOC_ONLY"
    r = _v(evidence_discipline="no_control")
    assert r.code == "RVST.POSTHOC_ONLY"


def test_r5_all_good_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "RVST_TRANSITION_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    # R1 在 R2/R3/R4 之前短路；多错时只报最早一条
    r = check_transition("x", validation_scale="small_scale_only",
                         regime_fidelity="proxy_regime_only",
                         anti_drift_guardrail="assumed_stable_no_guardrail",
                         evidence_discipline="no_control")
    assert r.code == "RVST.SMALL_SCALE_EXTRAPOLATION"


def test_audit_six_fields():
    out = audit({"claim": "x", **GOOD})
    for k, v in SIX.items():
        assert out[k] == v
    bad = audit({"claim": "x", **GOOD, "validation_scale": "unverified"})
    assert bad["verdict"] == "flag"
    for k, v in SIX.items():
        assert bad[k] == v


def test_audit_non_dict():
    out = audit("not a dict")
    assert out["verdict"] == "flag" and out["code"] == "RVST.INVALID_INPUT"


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
    import svagent.scale_transition_truthfulness_gate as mod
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
    assert isinstance(r, TransitionVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
