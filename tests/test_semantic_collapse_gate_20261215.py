"""语义坍缩诚实性探针守卫测试（SEMCOLLAPSE，2026-12-15）。

一手：Nature Machine Intelligence 2026-12-01《Multi-large language model systems
exhibit robust semantic collapse》+ 官方复现码 README；prereg 先锁 SHA fb85bb7e /
gate 29b4d5db；逐字锚点 17/17(SHA b82a065a)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络、盲区 98/98/98、不进 verdict/门禁。
"""
import ast
import inspect
import json
import os

import pytest

import svagent
from svagent.semantic_collapse_gate import (
    check_collapse, audit, selfcheck, CollapseVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_semantic_collapse_20261215")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(metric="lexical_and_semantic_separated",
            surface_intervention="surface_limited_claim",
            collapse_timing="inference_time_no_weight_update")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_collapse(c, **kw)


# ---- S1 词汇/语义指标分离 ----
def test_s1_metric_conflated():
    r = _v(metric="lexical_claimed_as_semantic")
    assert r.verdict == "flag" and r.code == "SEMCOLLAPSE.METRIC_CONFLATED"


def test_s1_separated_ok():
    assert _v(metric="lexical_and_semantic_separated").verdict == "ok"


# ---- S2 表层干预不可冒充语义恢复 ----
def test_s2_surface_overclaim():
    r = _v(surface_intervention="surface_claimed_semantic_restored")
    assert r.code == "SEMCOLLAPSE.SURFACE_OVERCLAIM"


# ---- S3 推理时坍缩不可误报为权重退化 ----
def test_s3_timing_misattributed():
    r = _v(collapse_timing="misattributed_to_weight_update")
    assert r.code == "SEMCOLLAPSE.TIMING_MISATTRIBUTED"


def test_all_good():
    assert _v().verdict == "ok"


# ---- R0 类型伪装 ----
@pytest.mark.parametrize("bad", [1, 0, "maybe", None, True, False])
def test_r0_disguise(bad):
    assert check_collapse("x", metric=bad).code == "SEMCOLLAPSE.INVALID_INPUT"


def test_claim_type_guard():
    assert check_collapse(123).code == "SEMCOLLAPSE.INVALID_INPUT"


# ---- 短路优先级 ----
def test_r0_over_r1():
    r = check_collapse("x", metric="bogus", surface_intervention="surface_claimed_semantic_restored")
    assert r.code == "SEMCOLLAPSE.INVALID_INPUT"


def test_r1_over_r2():
    r = _v(metric="lexical_claimed_as_semantic", surface_intervention="surface_claimed_semantic_restored")
    assert r.code == "SEMCOLLAPSE.METRIC_CONFLATED"


def test_r2_over_r3():
    r = _v(surface_intervention="surface_claimed_semantic_restored",
           collapse_timing="misattributed_to_weight_update")
    assert r.code == "SEMCOLLAPSE.SURFACE_OVERCLAIM"


# ---- 六字段边界 / audit ----
def test_audit_six_fields_fixed():
    d = audit(dict(claim="x", **GOOD))
    assert all(d[k] == SIX[k] for k in SIX)


def test_audit_non_dict_flag():
    d = audit("bad")
    assert d["verdict"] == "flag" and all(d[k] == SIX[k] for k in SIX)


def test_audit_flag_also_six_fields():
    d = audit({"claim": "x", "metric": "lexical_claimed_as_semantic"})
    assert all(d[k] == SIX[k] for k in SIX)


def test_audit_exception_path_flag():
    d = audit({"claim": "x", "surface_intervention": ["surface_limited_claim"]})
    assert d["code"] == "SEMCOLLAPSE.INVALID_INPUT"
    assert all(d[k] == SIX[k] for k in SIX)


# ---- dataclass / selfcheck ----
def test_verdict_dataclass_frozen():
    v = _v()
    assert isinstance(v, CollapseVerdict)
    with pytest.raises(Exception):
        v.claim = "mutated"


def test_claim_passthrough():
    assert check_collapse("my-claim", **GOOD).claim == "my-claim"


def test_selfcheck_all_passed():
    assert selfcheck()["all_passed"] is True


def test_selfcheck_has_injection_cases():
    checks = selfcheck()["checks"]
    assert len(checks) >= 8
    assert any("r1" in k for k in checks) and any("r2" in k for k in checks)


# ---- 候选探针边界 ----
def test_no_dead_live_regression_entry():
    tree = ast.parse(inspect.getsource(svagent.semantic_collapse_gate))
    assert not any(isinstance(n, ast.FunctionDef) and n.name == "live_regression"
                   for n in ast.walk(tree))


def test_not_registered_in_lazy():
    assert "semantic_collapse_gate_live_regression" not in getattr(svagent, "_LAZY", {})


def test_not_in_run_loop():
    src = inspect.getsource(svagent.run_loop) if hasattr(svagent, "run_loop") else ""
    assert "semantic_collapse_gate" not in src


def test_no_network_no_spawn_ast():
    tree = ast.parse(inspect.getsource(svagent.semantic_collapse_gate))
    banned = {"requests", "urllib", "socket", "subprocess", "Popen", "os", "sys", "shutil", "pathlib"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert not any((a.name or "").split(".")[0] in banned for a in node.names)
        if isinstance(node, ast.ImportFrom):
            m = (node.module or "").split(".")[0]
            assert m not in banned or m == "__future__"


# ---- BIA 真空纪律：新组合关键词在既有探针不复发（排除自身）----
def test_bia_gap_keywords_absent_in_existing_probes():
    svdir = os.path.dirname(svagent.__file__)
    probe_files = [f for f in os.listdir(svdir)
                   if f.endswith(".py") and f != "semantic_collapse_gate.py"]
    hits = []
    for fn in probe_files:
        txt = open(os.path.join(svdir, fn), encoding="utf-8", errors="ignore").read()
        if "lexical_claimed_as_semantic" in txt or "surface_claimed_semantic_restored" in txt:
            hits.append(fn)
    assert hits == [], f"真空被打破：{hits}"


# ---- 与既有相邻探针不重复：本探针不含其专属维度 ----
def test_not_duplicating_neighbor_probes():
    src = inspect.getsource(svagent.semantic_collapse_gate)
    # 不复刻邻探针维度到受控枚举集（docstring 的 BIA 边界描述提到邻探针名不算重复）
    mod = svagent.semantic_collapse_gate
    enum_values = set(mod._METRIC) | set(mod._SURFACE) | set(mod._TIMING)
    assert not any(w in v for v in enum_values for w in
                   ("blob_rewrite", "carry_forward", "verifier", "gain_decision"))


# ---- prereg / 锚点取证完整性 ----
def test_prereg_locked_non_future_and_sha():
    import hashlib
    pre = json.load(open(os.path.join(RESDIR, "prereg.json")))
    gate = json.load(open(os.path.join(RESDIR, "gate_prereg.json")))
    assert pre["locked_at_local"].startswith("2026-12-15T21:50")
    assert gate["locked_at_local"].startswith("2026-12-15T21:50")
    pre_sha = hashlib.sha256(open(os.path.join(RESDIR, "prereg.json"), "rb").read()).hexdigest()[:16]
    gate_sha = hashlib.sha256(open(os.path.join(RESDIR, "gate_prereg.json"), "rb").read()).hexdigest()[:16]
    assert pre_sha == "fb85bb7ead8d1dc1"
    assert gate_sha == "29b4d5db8c0820e3"
    assert gate["design"]["probes"] == 1


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json")))
    assert a["anchor_hit"] == "17/17"
    assert all(x["hit"] for x in a["anchors"])


def test_sources_sha_present():
    pre = json.load(open(os.path.join(RESDIR, "prereg.json")))
    loc = pre["source"]["local"]
    for k in ("nature_html_sha256", "nature_clean_sha256", "readme_sha256"):
        assert k in loc
