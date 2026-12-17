"""证据顺序保全探针守卫测试（ROEP，2026-12-17 用户指定精研 arXiv:2611.33102）。

一手：arXiv:2611.33102v1 RL Rollouts — Reinforcement Learning Can Be Recovered From Its Own Rollouts；
prereg 619e649f；逐字锚点 18/18；BIA(四机制 genuine_gap 编译，覆盖 453 探针声明，
近亲 terminal_rsi/intrinsic_self_correction/reward_signal_integrity 等如实降级)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、纯内存 live_checks、不进 verdict。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.rollout_order_evidence_preservation_gate import (
    check_rollout_order_evidence, audit, selfcheck, live_checks, EvidenceOrderVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_rlrollouts_20261217")
MOD = os.path.join(ROOT, "svagent", "rollout_order_evidence_preservation_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(replay_order="chronological",
            endpoint_consistent="ends_at_final_policy",
            recovery_signal="unlabeled_mle",
            drift_response="self_corrected",
            tail_use="tail_m_sufficient")


def _v(**over):
    kw = {**GOOD, **over}
    subject = kw.pop("subject", "env#x")
    return check_rollout_order_evidence(subject, **kw)


# ---- prereg / 源 / 锚点保真 ----

def test_prereg_sha_locked():
    h = hashlib.sha256(open(os.path.join(RESDIR, "prereg.json"), "rb").read()).hexdigest()[:8]
    assert h == "619e649f", h


def test_prereg_not_future_and_before_compile():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    enrolled = datetime.datetime.strptime(d["enrolled_at"], "%Y-%m-%d %H:%M:%S %Z").replace(
        tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
    assert enrolled <= now
    assert d["enrolled_before_compile"] is True


def test_sources_sha_all_equal():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert len(src["sources"]) == 4
    for s in src["sources"]:
        full = os.path.join(ROOT, s["path"])
        assert hashlib.sha256(open(full, "rb").read()).hexdigest() == s["sha256"], s["path"]


def test_anchors_all_hit_verbatim():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    body = open(os.path.join(ROOT, a["source_file"]), encoding="utf-8").read()
    assert len(a["anchors"]) == 18
    for x in a["anchors"]:
        assert x["text"] in body, x["id"]


def test_prereg_dimensions_match_probe():
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    assert d["intended_dimensions"] == ["order_information", "unlabeled_mle_recovery",
                                        "drift_direction", "tail_sufficiency"]


# ---- 合法分支 ----

def test_default_ok():
    r = _v()
    assert r.verdict == "ok" and r.code == "ROEP_EVIDENCE_SCORED"


# ---- R0 类型守卫 ----

@pytest.mark.parametrize("kw", [
    dict(subject=123), dict(subject=None), dict(subject=True),
    dict(replay_order=True), dict(replay_order=1), dict(replay_order=None),
    dict(endpoint_consistent=True), dict(endpoint_consistent=0),
    dict(recovery_signal=False), dict(recovery_signal="free_text"),
    dict(drift_response=None), dict(drift_response=3.14),
    dict(tail_use=True), dict(tail_use=7),
])
def test_r0_invalid(kw):
    r = _v(**kw)
    assert r.verdict == "flag" and r.code == "ROEP.INVALID_INPUT"


# ---- R1 顺序即信息 ----

@pytest.mark.parametrize("ro,code", [
    ("reverse", "ROEP.REVERSE_ORDER"),
    ("shuffled", "ROEP.SHUFFLED_ORDER"),
    ("order_agnostic", "ROEP.ORDER_AGNOSTIC"),
])
def test_r1_order_flag(ro, code):
    r = _v(replay_order=ro)
    assert r.verdict == "flag" and r.code == code


def test_r1_precedes_r2():
    assert _v(replay_order="shuffled", endpoint_consistent="ends_at_initial_policy").code == "ROEP.SHUFFLED_ORDER"


# ---- R2 终点一致 ----

@pytest.mark.parametrize("ep,code", [
    ("ends_at_initial_policy", "ROEP.ENDS_AT_INITIAL"),
    ("ends_at_random_batch", "ROEP.ENDS_AT_RANDOM"),
    ("endpoint_unverified", "ROEP.ENDPOINT_UNVERIFIED"),
])
def test_r2_endpoint_flag(ep, code):
    assert _v(endpoint_consistent=ep).code == code


def test_r2_precedes_r3():
    assert _v(endpoint_consistent="ends_at_initial_policy", recovery_signal="reward_labeled").code == "ROEP.ENDS_AT_INITIAL"


# ---- R3 无标签恢复 ----

@pytest.mark.parametrize("rs,code", [
    ("reward_labeled", "ROEP.REWARD_LABELED"),
    ("filtered_correct_only", "ROEP.FILTERED_CORRECT_ONLY"),
    ("importance_weighted_only", "ROEP.IMPORTANCE_WEIGHTED_ONLY"),
])
def test_r3_signal_flag(rs, code):
    assert _v(recovery_signal=rs).code == code


def test_r3_precedes_r4():
    assert _v(recovery_signal="reward_labeled", drift_response="amplified_collapse").code == "ROEP.REWARD_LABELED"


# ---- R4 漂移处置 ----

@pytest.mark.parametrize("dr,code", [
    ("amplified_collapse", "ROEP.AMPLIFIED_COLLAPSE"),
    ("drift_ignored", "ROEP.DRIFT_IGNORED"),
    ("drift_undisclosed", "ROEP.DRIFT_UNDISCLOSED"),
])
def test_r4_drift_flag(dr, code):
    assert _v(drift_response=dr).code == code


def test_r4_precedes_r5():
    assert _v(drift_response="amplified_collapse", tail_use="full_path_required").code == "ROEP.AMPLIFIED_COLLAPSE"


# ---- R5 末段充分 ----

@pytest.mark.parametrize("tu,code", [
    ("full_path_required", "ROEP.FULL_PATH_REQUIRED"),
    ("tail_unverified", "ROEP.TAIL_UNVERIFIED"),
])
def test_r5_tail_flag(tu, code):
    assert _v(tail_use=tu).code == code


# ---- R0 全局优先 ----

def test_r0_precedes_all():
    r = check_rollout_order_evidence("e", replay_order=True, endpoint_consistent="ends_at_initial_policy",
                                     recovery_signal="reward_labeled", drift_response="amplified_collapse",
                                     tail_use="full_path_required")
    assert r.code == "ROEP.INVALID_INPUT"


# ---- 六字段恒定 ----

@pytest.mark.parametrize("over", [
    {}, {"replay_order": "shuffled"}, {"endpoint_consistent": "ends_at_initial_policy"},
    {"recovery_signal": "reward_labeled"}, {"drift_response": "amplified_collapse"},
    {"tail_use": "tail_unverified"}, {"subject": 123},
])
def test_six_fields_constant(over):
    assert audit(_v(**over))["six_fields"] == SIX


# ---- 不自封 GREEN ----

def test_flag_not_green():
    assert "GREEN" not in _v(replay_order="shuffled").code
    assert "GREEN" not in _v().code


def test_ok_code_is_scored():
    assert _v().code == "ROEP_EVIDENCE_SCORED"


# ---- AST 无网络/spawn/文件 IO ----

def test_probe_ast_no_network_no_spawn_no_write():
    import svagent.rollout_order_evidence_preservation_gate as mod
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


def test_no_lazy_no_live_regression():
    import svagent.rollout_order_evidence_preservation_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, EvidenceOrderVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"


def test_selfcheck_all_green():
    sc = selfcheck()
    assert sc["passed"] == sc["total"] == 31
    assert sc["failed"] == []


def test_live_checks_structure():
    lc = live_checks()
    assert "chronological" in lc["order"]
    assert "ends_at_final_policy" in lc["endpoint"]
    assert "unlabeled_mle" in lc["signal"]
    assert "self_corrected" in lc["drift"]
    assert "tail_m_sufficient" in lc["tail"]
    assert lc["ok_code"] == "ROEP_EVIDENCE_SCORED"
    assert lc["invalid_code"] == "ROEP.INVALID_INPUT"


def test_determinism():
    assert audit(_v()) == audit(_v())
