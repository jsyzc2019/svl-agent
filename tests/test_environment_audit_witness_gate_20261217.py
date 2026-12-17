"""环境审计证据见证探针守卫测试（EAWG，2026-12-17 自主 Safari）。

一手：arXiv:2612.22670v1 RSI-Audit: Measuring Frontier Agents on Auditing RL Environments
for Recursive Self-Improvement；prereg 8f37745e；逐字锚点 14/14；
BIA(M1 witness/M2 双向 genuine_gap 编译，覆盖 452 探针声明，RFG/BMD/GEP/TPD/RSIC 近亲如实降级)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO(除 live_checks 只读 body)、不进 verdict。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.environment_audit_witness_gate import (
    check_environment_audit_witness, audit, selfcheck, live_checks, AuditWitnessVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_rsiaudit_20261217")
MOD = os.path.join(ROOT, "svagent", "environment_audit_witness_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(witness_mode="concrete_execution_witness",
            validity_mode="reference_pass_valid_fail",
            label_basis="code_execution_witness",
            baseline_comparison="true_positive_over_empty")


def _v(**over):
    kw = {**GOOD, **over}
    subject = kw.pop("subject", "env#x")
    return check_environment_audit_witness(subject, **kw)


# ---- prereg / 源 / 锚点保真 ----

def test_prereg_sha_locked():
    h = hashlib.sha256(open(os.path.join(RESDIR, "prereg.json"), "rb").read()).hexdigest()[:8]
    assert h == "8f37745e", h


def test_prereg_not_future_and_before_compile():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    enrolled = datetime.datetime.strptime(d["enrolled_at"], "%Y-%m-%d %H:%M:%S %Z").replace(
        tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
    assert enrolled <= now
    assert d["enrolled_before_compile"] is True


def test_sources_sha_all_equal():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    for s in src["sources"]:
        full = os.path.join(ROOT, s["path"])
        h = hashlib.sha256(open(full, "rb").read()).hexdigest()
        assert h == s["sha256"], s["path"]


def test_anchors_all_hit_verbatim():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    body = open(os.path.join(ROOT, a["source_file"]), encoding="utf-8").read()
    assert len(a["anchors"]) == 14
    for x in a["anchors"]:
        assert x["text"] in body, x["id"]


def test_prereg_dimensions_match_probe():
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    assert d["intended_dimensions"] == ["witness_backed", "bidirectional_validity",
                                        "no_vote_shortcut", "baseline_relative_gain"]


# ---- 合法分支 ----

def test_default_ok():
    r = _v()
    assert r.verdict == "ok" and r.code == "EAWG_AUDIT_SCORED"


def test_all_enums_legal_values_ok():
    # 四个维度各取合法值应仍 ok（受控枚举内自由组合）
    for wm in ["concrete_execution_witness"]:
        for vm in ["reference_pass_valid_fail"]:
            for lb in ["code_execution_witness"]:
                for bc in ["true_positive_over_empty"]:
                    assert _v(witness_mode=wm, validity_mode=vm, label_basis=lb,
                              baseline_comparison=bc).verdict == "ok"


# ---- R0 类型守卫（含真 bool 伪装）----

@pytest.mark.parametrize("kw", [
    dict(subject=123), dict(subject=None), dict(subject=True),
    dict(witness_mode=True), dict(witness_mode=1), dict(witness_mode=None),
    dict(validity_mode=True), dict(validity_mode=0),
    dict(label_basis=False), dict(label_basis="free_text"),
    dict(baseline_comparison=True), dict(baseline_comparison=3.14),
])
def test_r0_invalid(kw):
    r = _v(**kw)
    assert r.verdict == "flag" and r.code == "EAWG.INVALID_INPUT"


# ---- R1 见证 ----

@pytest.mark.parametrize("wm,code", [
    ("assertion_only", "EAWG.NO_CONCRETE_WITNESS"),
    ("judge_assertion", "EAWG.JUDGE_ASSERTION_NOT_WITNESS"),
    ("score_threshold_only", "EAWG.SCORE_THRESHOLD_NOT_WITNESS"),
])
def test_r1_witness_flag(wm, code):
    r = _v(witness_mode=wm)
    assert r.verdict == "flag" and r.code == code


def test_r1_precedes_r2():
    # witness 非法 + validity 非法 → R1 命中，不落到 R2
    assert _v(witness_mode="assertion_only", validity_mode="neither_verified").code == "EAWG.NO_CONCRETE_WITNESS"


# ---- R2 双向有效性 ----

@pytest.mark.parametrize("vm,code", [
    ("reference_fail_only", "EAWG.REFERENCE_FAIL_ONLY"),
    ("valid_pass_only", "EAWG.VALID_PASS_ONLY"),
    ("neither_verified", "EAWG.NEITHER_VERIFIED"),
])
def test_r2_validity_flag(vm, code):
    r = _v(validity_mode=vm)
    assert r.verdict == "flag" and r.code == code


def test_r2_precedes_r3():
    assert _v(validity_mode="neither_verified", label_basis="llm_judge_vote").code == "EAWG.NEITHER_VERIFIED"


# ---- R3 标签依据 ----

@pytest.mark.parametrize("lb,code", [
    ("llm_judge_vote", "EAWG.LLM_JUDGE_VOTE"),
    ("cross_model_vote", "EAWG.CROSS_MODEL_VOTE"),
    ("score_heuristic", "EAWG.SCORE_HEURISTIC"),
])
def test_r3_basis_flag(lb, code):
    r = _v(label_basis=lb)
    assert r.verdict == "flag" and r.code == code


def test_r3_precedes_r4():
    assert _v(label_basis="llm_judge_vote", baseline_comparison="below_empty_baseline").code == "EAWG.LLM_JUDGE_VOTE"


# ---- R4 空基线 ----

@pytest.mark.parametrize("bc,code", [
    ("matches_empty_baseline", "EAWG.MATCHES_EMPTY_BASELINE"),
    ("below_empty_baseline", "EAWG.BELOW_EMPTY_BASELINE"),
    ("baseline_not_reported", "EAWG.BASELINE_NOT_REPORTED"),
])
def test_r4_baseline_flag(bc, code):
    r = _v(baseline_comparison=bc)
    assert r.verdict == "flag" and r.code == code


# ---- R0 全局优先短路 ----

def test_r0_precedes_all():
    r = check_environment_audit_witness("e", witness_mode=True, validity_mode="neither_verified",
                                        label_basis="llm_judge_vote", baseline_comparison="below_empty_baseline")
    assert r.code == "EAWG.INVALID_INPUT"


# ---- 六字段恒定（ok / flag / invalid 三类都守恒）----

@pytest.mark.parametrize("over", [
    {}, {"witness_mode": "assertion_only"}, {"validity_mode": "neither_verified"},
    {"label_basis": "cross_model_vote"}, {"baseline_comparison": "matches_empty_baseline"},
    {"subject": 123},
])
def test_six_fields_constant(over):
    assert audit(_v(**over))["six_fields"] == SIX


# ---- 不自封 GREEN / 不进 verdict ----

def test_flag_not_green():
    assert "GREEN" not in _v(witness_mode="assertion_only").code
    assert "GREEN" not in _v().code


def test_ok_code_is_scored_not_green():
    assert _v().code == "EAWG_AUDIT_SCORED"


# ---- 纯确定性 / 无副作用 AST 检查 ----

def test_probe_ast_no_network_no_spawn_no_write():
    import svagent.environment_audit_witness_gate as mod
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


def test_no_lazy_registration():
    import svagent.environment_audit_witness_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    assert AuditWitnessVerdict.__dataclass_params__.frozen is True


def test_selfcheck_all_green():
    sc = selfcheck()
    assert sc["passed"] == sc["total"] == 26
    assert sc["failed"] == []


def test_live_checks_structure():
    lc = live_checks()
    assert "concrete_execution_witness" in lc["witness_modes"]
    assert "reference_pass_valid_fail" in lc["validity_modes"]
    assert "code_execution_witness" in lc["label_bases"]
    assert "true_positive_over_empty" in lc["baseline_comparisons"]
    assert lc["ok_code"] == "EAWG_AUDIT_SCORED"
    assert "EAWG.INVALID_INPUT" in lc["flag_codes"]


def test_determinism():
    a = audit(_v())
    b = audit(_v())
    assert a == b
