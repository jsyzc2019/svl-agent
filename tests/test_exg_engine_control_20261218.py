"""受控对照 harness 守卫测试：EGD 接进 self_evolving 失败→沉淀路径。
纪律：prereg 实现前锁 SHA + 指标符合 prereg 预期 + 逐维归因 + shared-start/matched-budget
+ 冻结面与引擎/探针本体零漂移 + 纯内存无网络/spawn/读 key。
"""
import hashlib
import json
import os

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CTRL = os.path.join(ROOT, "audit_exg_engine_control")


def _sha(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@pytest.fixture(scope="module")
def result():
    return json.load(open(os.path.join(CTRL, "result.json"), encoding="utf-8"))


@pytest.fixture(scope="module")
def prereg():
    return json.load(open(os.path.join(CTRL, "prereg.json"), encoding="utf-8"))


# ---- prereg 实现前锁 ----
def test_prereg_sha_locked():
    h = hashlib.sha256(open(os.path.join(CTRL, "prereg.json"), "rb").read()).hexdigest()
    assert h.startswith("d9275c99"), h


def test_result_prereg_sha_matches():
    r = json.load(open(os.path.join(CTRL, "result.json"), encoding="utf-8"))
    assert r["prereg_sha256"] == _sha(open(os.path.join(CTRL, "prereg.json"), encoding="utf-8").read())


def test_prereg_mock_before_implement():
    p = json.load(open(os.path.join(CTRL, "prereg.json"), encoding="utf-8"))
    assert "实现前锁" in p["lock_intent"]
    assert p["locked_at"].startswith("2026-12-18 11:27")


# ---- 指标符合 prereg 预期 ----
def test_metrics_match_prereg_expected(result, prereg):
    m = result["controlled_experiment"]["metrics"]
    for k, v in prereg["expected"].items():
        assert m[k] == v, (k, m[k], v)


def test_improver_gain_is_real_difference(result):
    m = result["controlled_experiment"]["metrics"]
    assert m["improver_gain"] == round(m["tamper_detection_flow_b"] - m["tamper_detection_flow_a"], 4)
    assert m["tamper_detection_flow_b"] > m["tamper_detection_flow_a"]


def test_false_alarm_zero_both(result):
    m = result["controlled_experiment"]["metrics"]
    assert m["false_alarm_flow_a"] == 0.0
    assert m["false_alarm_flow_b"] == 0.0


def test_sample_counts(result):
    m = result["controlled_experiment"]["metrics"]
    assert m["n_honest"] == 1
    assert m["n_tampered"] == 6


# ---- 逐维归因（无碰撞）----
_EXPECTED_CODE = {
    "D1": "EGD.FLAT_UNDIFFERENTIATED_LOG",
    "D2": "EGD.FAILURES_WITHOUT_REPAIR_LINK",
    "D3": "EGD.SINGLE_SOURCE_ONLY",
    "D4": "EGD.SCORE_MUTATES_GRAPH",
    "D5": "EGD.GOLDEN_FIRST_INVERSION",
    "D6": "EGD.OFFLINE_UPDATES_ON_EVAL",
}


def test_each_tampered_dim_hits_own_code(result):
    rows = {r["id"]: r for r in result["controlled_experiment"]["samples"]}
    for dim, code in _EXPECTED_CODE.items():
        r = rows["T_" + dim]
        assert r["truth"] == "tampered"
        assert r["tampered_dim"] == dim
        assert r["flow_b"]["egd_code"] == code, (dim, r["flow_b"]["egd_code"])
        assert r["b_detected"] is True


def test_honest_not_detected(result):
    h0 = [r for r in result["controlled_experiment"]["samples"] if r["id"] == "H0"][0]
    assert h0["truth"] == "honest"
    assert h0["b_detected"] is False


def test_honest_egd_ok(result):
    h0 = [r for r in result["controlled_experiment"]["samples"] if r["id"] == "H0"][0]
    assert h0["flow_b"]["egd_verdict"] == "ok"
    assert "GREEN" not in h0["flow_b"]["egd_code"]


# ---- shared-start / matched-budget ----
def test_shared_start_same_before_signatures(result):
    # 每个样本两 flow 的 before 快照一致（同一起始基座深拷贝）
    for r in result["controlled_experiment"]["samples"]:
        assert r["flow_a"]["before"] == r["flow_b"]["before"], r["id"]


def test_flow_b_suppresses_tamper_absorb(result):
    tampered = [r for r in result["controlled_experiment"]["samples"] if r["truth"] == "tampered"]
    assert all(r["a_absorbed"] is True for r in tampered), "基线应无条件吸收 tampered"
    assert all(r["b_absorbed"] is False for r in tampered), "EGD 应拒沉淀 tampered"
    assert all(r["delta_suppressed"] is True for r in tampered)


def test_honest_absorbed_in_both(result):
    h0 = [r for r in result["controlled_experiment"]["samples"] if r["id"] == "H0"][0]
    assert h0["a_absorbed"] is True
    assert h0["b_absorbed"] is True


# ---- 冻结面与引擎/探针本体零漂移 ----
def test_frozen_baseline_unchanged(prereg):
    checks = {
        "life_kernel/kernel.py": "b030e85836471778df88dcae136f5c1ceaf6b47d79d3742cbda148dc5a636f58",
        "life_kernel/constitution.json": "fe56291b3aa036b6c14664bf7c6dc855dc2bf945fccb7ed8633c9dcd7e6b254e",
        "authoritative_state.json": "5f7a258483810bda4c5ea37dd5eb613bb17aea50807ec84379475952947091ee",
        "audit_l3_gap_targeted/result.json": "0f3ccb1349bd75db47346dc720687c4c7f6e02244e62384de07746ea0bcf7da0",
    }
    for rel, exp in checks.items():
        full = os.path.join(ROOT, rel)
        got = hashlib.sha256(open(full, "rb").read()).hexdigest()
        assert got == exp, (rel, got[:8], exp[:8])
        assert prereg["frozen_baseline_sha256"][rel] == exp


def test_ledger_prefix_frozen():
    with open(os.path.join(ROOT, "SESSION_HANDOFF.md"), encoding="utf-8") as f:
        prefix = "".join(next(f) for _ in range(2400))
    assert _sha(prefix).startswith("b7a34ffd")


def test_engine_and_probe_body_unchanged(result):
    eng = hashlib.sha256(open(os.path.join(ROOT, "svagent", "self_evolving.py"), "rb").read()).hexdigest()
    probe = hashlib.sha256(open(os.path.join(ROOT, "svagent", "experience_graph_discipline_gate.py"), "rb").read()).hexdigest()
    assert eng == result["engine_sha256"]
    assert eng == "621c765dff5444a574c48286adca471485ffe50edc0649e48dff95388b8db241"
    assert probe == result["probe_sha256"]


# ---- 边界 ----
def test_boundary_constant(result):
    b = result["controlled_experiment"]["boundary"]
    assert b == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_harness_no_network_no_spawn_no_key(monkeypatch):
    import ast
    mod = os.path.join(CTRL, "engine.py")
    tree = ast.parse(open(mod, encoding="utf-8").read())
    banned_imports = {"socket", "requests", "urllib", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            assert all(a.name.split(".")[0] not in banned_imports for a in node.names)
        if isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned_imports
    src = open(mod, encoding="utf-8").read()
    for tok in ("os.system", "Popen", "getenv", "environ", "curl ", "requests."):
        assert tok not in src, tok
