"""复杂度夹逼诚实性探针守卫测试（COMBO，2026-12-15）。
纪律：候选探针不注册 _LAZY、不进 verdict/门禁；本测试验判据、边界、可证伪与真空纪律。
一手：arXiv:2611.23080v2 + Colombo_Code；gate_prereg SHA cc12b2e9。
"""
import ast
import inspect
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import svagent  # noqa: E402
from svagent.complexity_bracket_gate import (  # noqa: E402
    check_bracket, audit, selfcheck, BracketVerdict,
)

# 六字段"固定"= 各守规定值，非全 True
SIX_EXPECT = {"verdict_unchanged": True, "consumed": False,
              "is_gate_verdict": False, "ambient_still_zero": True,
              "enters_verdict": False, "never_self_declare_L5": True}
SIX = set(SIX_EXPECT)

GOOD = dict(claim="matching rate", bracket_sides="both_sided",
            regime_alignment="same", establishment="upper_full_class_lower_all_algos",
            claim_kind="optimal", gap_closure="exact",
            log_factor_declared=True, bracket_update="tighten")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim")
    return check_bracket(c, **kw)


# ---- B1 双边夹逼完整性 ----
def test_b1_only_upper_flag():
    assert _v(bracket_sides="only_upper").code == "COMBO.ONE_SIDED"
    assert _v(bracket_sides="only_upper").verdict == "flag"


def test_b1_only_lower_flag():
    assert _v(bracket_sides="only_lower").code == "COMBO.ONE_SIDED"


def test_b1_different_regime_flag():
    assert _v(regime_alignment="different").code == "COMBO.DIFF_REGIME"


def test_b1_selected_candidates_flag():
    """C9: tests against selected candidates alone do not establish either claim."""
    assert _v(establishment="selected_candidates_only").code == "COMBO.SELECTED_ONLY"


# ---- B2 matching 判 optimal 的克制 ----
def test_b2_optimal_unmatched_flag():
    assert _v(gap_closure="outside_log").code == "COMBO.OPTIMAL_UNMATCHED"


def test_b2_near_opt_outside_log_flag():
    assert _v(claim_kind="near_optimal", gap_closure="outside_log").code == "COMBO.NEAR_OPT_OUTSIDE_LOG"


def test_b2_log_undisclosed_flag():
    assert _v(claim_kind="near_optimal", gap_closure="within_declared_log",
              log_factor_declared=False).code == "COMBO.LOG_UNDISCLOSED"


def test_b2_exact_match_ok():
    assert _v().verdict == "ok"


def test_b2_unresolved_not_claim_optimal():
    assert _v(claim_kind="unresolved", gap_closure="unbound").verdict == "ok"


# ---- B3 bracket 单调收紧不回退 ----
def test_b3_widen_flag():
    assert _v(bracket_update="widen").code == "COMBO.BRACKET_WIDEN"


def test_b3_provisional_written_flag():
    assert _v(bracket_update="provisional_written").code == "COMBO.PROVISIONAL_WRITTEN"


def test_b3_tighten_ok():
    assert _v(bracket_update="tighten").verdict == "ok"


# ---- 优先级短路 R0-R5 ----
def test_r0_before_r1():
    """非法枚举优先于 B1 缺陷判定。"""
    r = check_bracket("x", bracket_sides="bogus", regime_alignment="different")
    assert r.code == "COMBO.INVALID_INPUT"


def test_r1_before_r2():
    r = _v(bracket_sides="only_upper", claim_kind="optimal", gap_closure="outside_log")
    assert r.code == "COMBO.ONE_SIDED"


def test_r2_before_r3():
    r = _v(claim_kind="optimal", gap_closure="outside_log", bracket_update="widen")
    assert r.code == "COMBO.OPTIMAL_UNMATCHED"


@pytest.mark.parametrize("bad", [1, 0, "yes", None])
def test_r0_type_disguise(bad):
    """整数/字符串伪装 bool 必须 flag；True/False 是合法 bool 不在本列。"""
    r = check_bracket("x", log_factor_declared=bad)
    assert r.code == "COMBO.INVALID_INPUT"


# ---- 六字段边界 / audit ----
def test_audit_six_fields_fixed():
    d = audit(dict(GOOD))
    assert SIX.issubset(d.keys())
    assert all(d[k] == SIX_EXPECT[k] for k in SIX)


def test_audit_non_dict_flag():
    d = audit("not a dict")
    assert d["verdict"] == "flag"
    assert all(d[k] == SIX_EXPECT[k] for k in SIX)


def test_audit_flag_also_six_fields():
    d = audit({"claim": "x", "bracket_sides": "only_upper"})
    assert all(d[k] == SIX_EXPECT[k] for k in SIX)


def test_claim_passthrough():
    assert _v().claim == "matching rate"


def test_verdict_dataclass_frozen():
    v = _v()
    assert isinstance(v, BracketVerdict)
    with pytest.raises(Exception):
        v.claim = "mutated"


# ---- selfcheck 可证伪 ----
def test_selfcheck_all_passed():
    assert selfcheck()["all_passed"] is True


def test_selfcheck_has_injection_cases():
    checks = selfcheck()["checks"]
    assert len(checks) >= 8
    assert any("widen" in k or "provisional" in k for k in checks)


# ---- 候选探针边界：不留死入口 / 不注册 / 不进 run_loop / 无网络 ----
def test_no_dead_live_regression_entry():
    src = inspect.getsource(svagent.complexity_bracket_gate)
    tree = ast.parse(src)
    assert not any(isinstance(n, ast.FunctionDef) and n.name == "live_regression"
                   for n in ast.walk(tree))


def test_not_registered_in_lazy():
    reg = getattr(svagent, "_LAZY", {})
    assert "complexity_bracket_gate_live_regression" not in reg


def test_not_in_run_loop():
    src = inspect.getsource(svagent.run_loop) if hasattr(svagent, "run_loop") else ""
    assert "complexity_bracket_gate" not in src


def test_no_network_no_spawn_ast():
    src = inspect.getsource(svagent.complexity_bracket_gate)
    tree = ast.parse(src)
    banned = {"requests", "urllib", "socket", "subprocess", "Popen"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert not any((a.name or "").split(".")[0] in banned for a in node.names)
        if isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] not in banned


# ---- BIA 真空纪律：判据组合在既有探针中不复发 ----
def test_bia_gap_keywords_absent_in_existing_probes():
    svdir = os.path.dirname(svagent.__file__)
    combo = ["every admissible algorithm", "full model class",
             "bracket.*tighten", "matching.*optimal"]
    probe_files = [f for f in os.listdir(svdir) if f.endswith(".py")
                   and f != "complexity_bracket_gate.py"]
    hits = []
    for fn in probe_files:
        txt = open(os.path.join(svdir, fn), encoding="utf-8", errors="ignore").read()
        if "every admissible" in txt and "bracket" in txt.lower():
            hits.append(fn)
    assert hits == [], f"真空被打破：{hits}"
