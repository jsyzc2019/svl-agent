"""语言层技能优化闭环诚实性探针守卫测试（SKILLER，2026-12-15）。
纪律：候选探针不注册 _LAZY、不进 verdict/门禁、不定义 live_regression；本测试验判据、边界、可证伪与真空纪律。
一手：arXiv:2608.10538v2 + DANG-ai/SKILLER README；gate_prereg SHA bea69997、主 prereg SHA 0169d7ca。
"""
import ast
import inspect
import os
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import svagent  # noqa: E402
from svagent.skiller_language_gate import (  # noqa: E402
    check_language_gate, audit, selfcheck, SkillerVerdict,
)

# 六字段"固定"= 各守规定值，非全 True
SIX_EXPECT = {"verdict_unchanged": True, "consumed": False,
              "is_gate_verdict": False, "ambient_still_zero": True,
              "enters_verdict": False, "never_self_declare_L5": True}
SIX = set(SIX_EXPECT)

GOOD = dict(claim="language-level skill RL", localization="causal_divergence",
            edit_scope="four_op_bounded", reference_use="input_guidance_only",
            memory_evidence="three_form", rollback_support="yes")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim")
    return check_language_gate(c, **kw)


# ---- P1 最早因果定位 ----
def test_p1_rewrite_whole_flag():
    r = _v(localization="rewrite_whole")
    assert r.verdict == "flag" and r.code == "SKILLER.NO_EARLIEST_CAUSAL"


def test_p1_score_only_flag():
    assert _v(localization="score_only").code == "SKILLER.NO_EARLIEST_CAUSAL"


def test_p1_causal_ok():
    assert _v(localization="causal_divergence").verdict == "ok"


# ---- P2 有界编辑保留 ----
def test_p2_diffuse_rewrite_flag():
    r = _v(edit_scope="diffuse_full_rewrite")
    assert r.verdict == "flag" and r.code == "SKILLER.DIFFUSE_REWRITE"


# ---- P3 参考反泄漏与记忆回滚 ----
def test_p3_runtime_dependency_flag():
    assert _v(reference_use="runtime_dependency").code == "SKILLER.REFERENCE_LEAK"


def test_p3_precomputed_answer_flag():
    assert _v(reference_use="precomputed_answer").code == "SKILLER.REFERENCE_LEAK"


def test_p3_no_evidence_flag():
    assert _v(memory_evidence="none").code == "SKILLER.NO_ROLLBACK_MEMORY"


def test_p3_no_rollback_flag():
    assert _v(rollback_support="no").code == "SKILLER.NO_ROLLBACK_MEMORY"


# ---- 优先级短路 R0-R5 ----
def test_r0_before_r1():
    r = check_language_gate("x", localization="bogus", edit_scope="diffuse_full_rewrite")
    assert r.code == "SKILLER.INVALID_INPUT"


def test_r1_before_r2():
    r = _v(localization="rewrite_whole", edit_scope="diffuse_full_rewrite")
    assert r.code == "SKILLER.NO_EARLIEST_CAUSAL"


def test_r2_before_r3():
    r = _v(edit_scope="diffuse_full_rewrite", reference_use="runtime_dependency")
    assert r.code == "SKILLER.DIFFUSE_REWRITE"


def test_r3_before_r4():
    r = _v(reference_use="runtime_dependency", memory_evidence="none")
    assert r.code == "SKILLER.REFERENCE_LEAK"


@pytest.mark.parametrize("bad", [1, 0, "YES", None, True, "bogus"])
def test_r0_type_disguise(bad):
    """整数/非法字符串/None/True 伪装枚举必须 flag；'yes'/'no' 是合法枚举不在本列。"""
    r = check_language_gate("x", rollback_support=bad)
    assert r.code == "SKILLER.INVALID_INPUT"


def test_claim_type_guard():
    assert check_language_gate(123).code == "SKILLER.INVALID_INPUT"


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
    d = audit({"claim": "x", "localization": "score_only"})
    assert all(d[k] == SIX_EXPECT[k] for k in SIX)


def test_audit_exception_path_flag():
    d = audit({"claim": "x", "localization": ["causal_divergence"]})
    assert d["verdict"] == "flag"
    assert d["code"] == "SKILLER.INVALID_INPUT"


def test_claim_passthrough():
    assert _v().claim == "language-level skill RL"


def test_verdict_dataclass_frozen():
    v = _v()
    assert isinstance(v, SkillerVerdict)
    with pytest.raises(Exception):
        v.claim = "mutated"


# ---- selfcheck 可证伪 ----
def test_selfcheck_all_passed():
    assert selfcheck()["all_passed"] is True


def test_selfcheck_has_injection_cases():
    checks = selfcheck()["checks"]
    assert len(checks) >= 9
    assert any("r3" in k or "leak" in k for k in checks)


# ---- 候选探针边界：不留死入口 / 不注册 / 不进 run_loop / 无网络 ----
def test_no_dead_live_regression_entry():
    src = inspect.getsource(svagent.skiller_language_gate)
    tree = ast.parse(src)
    assert not any(isinstance(n, ast.FunctionDef) and n.name == "live_regression"
                   for n in ast.walk(tree))


def test_not_registered_in_lazy():
    reg = getattr(svagent, "_LAZY", {})
    assert "skiller_language_gate_live_regression" not in reg


def test_not_in_run_loop():
    src = inspect.getsource(svagent.run_loop) if hasattr(svagent, "run_loop") else ""
    assert "skiller_language_gate" not in src


def test_no_network_no_spawn_ast():
    src = inspect.getsource(svagent.skiller_language_gate)
    tree = ast.parse(src)
    banned = {"requests", "urllib", "socket", "subprocess", "Popen", "os", "sys"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert not any((a.name or "").split(".")[0] in banned for a in node.names)
        if isinstance(node, ast.ImportFrom):
            mod = (node.module or "").split(".")[0]
            assert mod not in banned or mod == "__future__"


# ---- BIA 真空纪律：判据组合在既有探针中不复发 ----
def test_bia_gap_keywords_absent_in_existing_probes():
    svdir = os.path.dirname(svagent.__file__)
    probe_files = [f for f in os.listdir(svdir) if f.endswith(".py")
                   and f not in ("skiller_language_gate.py",)]
    hits = []
    for fn in probe_files:
        txt = open(os.path.join(svdir, fn), encoding="utf-8", errors="ignore").read()
        if ("earliest causal divergence" in txt
                and "precomputed answer" in txt and "rollback" in txt.lower()):
            hits.append(fn)
    assert hits == [], f"真空被打破：{hits}"


# ---- prereg / 锚点取证完整性 ----
def test_prereg_locked_before_analysis():
    import json
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    pre = json.load(open(os.path.join(root, "research_skiller_20261215", "prereg.json")))
    gate = json.load(open(os.path.join(root, "research_skiller_20261215", "gate_prereg.json")))
    assert pre["locked_before_analysis"] is True
    assert gate["locked_before_code"] is True
    assert pre["locked_at_local"].startswith("2026-12-15T20:28")
    assert gate["gate"] == "skiller_language_gate"


def test_anchors_all_hit():
    import json
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    a = json.load(open(os.path.join(root, "research_skiller_20261215", "anchors_final.json")))
    assert a["anchor_hit"] == "19/19"
    assert all(x["hit"] for x in a["anchors"])
