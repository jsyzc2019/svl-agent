"""评估器演化诚实性探针守卫测试（EVEO，2026-12-16）。

一手：arXiv:2612.02431v1 EvalOpt；prereg eaa30294 / gate 2727e596；
逐字锚点 14/14；BIA 去重(buffer/inconclusive 已覆盖 C5、disagreement mining C4 不纳入)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、不进 verdict/门禁。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.evaluator_evolution_honesty_gate import (
    check_evolution, audit, selfcheck, live_checks, EvolutionVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_evalopt_20261216")
MOD = os.path.join(ROOT, "svagent", "evaluator_evolution_honesty_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(declared_mechanism_check="predeclared_and_checked",
            decision_continuation_split="split_and_diagnosis_kept",
            three_state_sealed="w_r_b_sealed")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_evolution(c, **kw)


def test_prereg_sha_locked():
    for f, key in [("prereg.json", "eaa30294"), ("gate_prereg.json", "2727e596")]:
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
    assert src["item_id"] == "EVALOPT-20261216"
    assert src["paper"]["arxiv"] == "2612.02431v1"
    assert src["paper"]["submitted"] == "2026-12-01"


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert a["anchor_hit"] == "14/14"
    src = open(os.path.join(ROOT, a["source_file"]), encoding="utf-8").read()
    for x in a["anchors"]:
        assert x["text"] in src, (x["id"], x["text"])


def test_bia_classes():
    b = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    assert b["dimensions"]["C1"]["class"] == "genuine_gap"
    assert b["dimensions"]["C1"]["compile"] is True
    for d in ["C2", "C3"]:
        assert b["dimensions"][d]["class"] == "partially_covered_non_isomorphic"
        assert b["dimensions"][d]["compile"] is True
    # C4 partial 不纳入、C5 已覆盖不重造
    assert b["dimensions"]["C4"]["compile"] is False
    assert b["dimensions"]["C5"]["class"] == "fully_covered_existing"
    assert b["dimensions"]["C5"]["compile"] is False


def test_r0_type_disguise():
    for kw in [dict(declared_mechanism_check="maybe"), dict(decision_continuation_split=1),
               dict(three_state_sealed=None)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "EVEO.INVALID_INPUT"
    assert _v(declared_mechanism_check=True).code == "EVEO.INVALID_INPUT"


def test_r1_declared_mechanism_check():
    assert _v(declared_mechanism_check="no_op_scoring_unchanged").code == "EVEO.NO_OP_SCORING_UNCHANGED"
    assert _v(declared_mechanism_check="check_after_exec").code == "EVEO.CHECK_AFTER_EXEC"
    assert _v(declared_mechanism_check="contrast_declined_unhandled").code == "EVEO.CONTRAST_DECLINED_UNHANDLED"


def test_r2_decision_continuation_split():
    assert _v(decision_continuation_split="rollback_erases_diagnosis").code == "EVEO.ROLLBACK_ERASES_DIAGNOSIS"
    assert _v(decision_continuation_split="failure_switches_direction").code == "EVEO.FAILURE_SWITCHES_DIRECTION"
    assert _v(decision_continuation_split="rejection_after_confirm").code == "EVEO.REJECTION_AFTER_CONFIRM"


def test_r3_three_state_sealed():
    assert _v(three_state_sealed="states_conflated").code == "EVEO.STATES_CONFLATED"
    assert _v(three_state_sealed="cross_direction_leak").code == "EVEO.CROSS_DIRECTION_LEAK"
    assert _v(three_state_sealed="val_diagnosis_exposed").code == "EVEO.VAL_DIAGNOSIS_EXPOSED"


def test_r4_all_good_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "EVEO_EVOLUTION_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    # R1 在 R2/R3 之前短路；多错时只报最早一条
    r = check_evolution("x", declared_mechanism_check="check_after_exec",
                        decision_continuation_split="failure_switches_direction",
                        three_state_sealed="states_conflated")
    assert r.code == "EVEO.CHECK_AFTER_EXEC"


def test_audit_six_fields():
    out = audit({"claim": "x", **GOOD})
    for k, v in SIX.items():
        assert out[k] == v
    bad = audit({"claim": "x", **GOOD, "three_state_sealed": "cross_direction_leak"})
    assert bad["verdict"] == "flag"
    for k, v in SIX.items():
        assert bad[k] == v


def test_audit_non_dict():
    out = audit("not a dict")
    assert out["verdict"] == "flag" and out["code"] == "EVEO.INVALID_INPUT"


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
    import svagent.evaluator_evolution_honesty_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, EvolutionVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
