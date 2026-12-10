"""MAO 候选探针守卫测试（网易智企多Agent实践机制代码化，§9c）。

标准 import，不出现动态加载函数名 + 内核字样双字面串（避 §4S585 加载计数坑）。
覆盖：八维度可证伪反例必红、六字段真bool、受控枚举、只读无网络、守恒。
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from svagent import multi_agent_orchestration_gate as m

ROOT = Path(__file__).resolve().parent.parent


# ── 结构：固定六字段 / 受控枚举 ──────────────────────────────────────
def test_six_fields_exact_and_true_bool():
    assert m.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(type(v) is bool for v in m.SIX_FIELDS.values())


def test_six_ok_rejects_string_and_int_disguise():
    assert m._six_ok(m.SIX_FIELDS) is True
    for bad_val in ("false", 0, 1, "true", None):
        bad = dict(m.SIX_FIELDS)
        bad["consumed"] = bad_val
        assert m._six_ok(bad) is False


@pytest.mark.parametrize("enum", [m.TASK_STATE, m.FLOW_PHASE, m.ROLE_KIND,
                                   m.SHARE_KIND, m.CONFIDENCE_TIER])
def test_controlled_enums_are_frozensets(enum):
    assert isinstance(enum, frozenset)
    assert all(isinstance(x, str) for x in enum)


# ── M1 角色边界 ──────────────────────────────────────────────────────
def test_role_boundary_baseline_ok():
    assert m.role_boundary(m.BASELINE["role_boundary"])["ok"] is True


def test_role_boundary_expert_without_env_red():
    nodes = [{"name": "w", "role": "expert", "has_env": False, "capability_tag": "writing"},
             {"name": "c", "role": "controller", "has_env": True, "capability_tag": "plan"}]
    r = m.role_boundary(nodes)
    assert r["ok"] is False and r["code"] == "MAO.ROLE_NOT_UNIQUE"


def test_role_boundary_no_real_difference_red():
    nodes = [{"name": "a", "role": "expert", "has_env": True, "capability_tag": "same"},
             {"name": "b", "role": "expert", "has_env": True, "capability_tag": "same"},
             {"name": "c", "role": "controller", "has_env": True, "capability_tag": "plan"}]
    assert m.role_boundary(nodes)["code"] == "MAO.NO_REAL_DIFFERENCE"


def test_role_boundary_no_controller_red():
    nodes = [{"name": "w", "role": "expert", "has_env": True, "capability_tag": "writing"}]
    assert m.role_boundary(nodes)["code"] == "MAO.ROLE_NOT_UNIQUE"


# ── M2 编排 ──────────────────────────────────────────────────────────
def test_orchestration_candidate_roles_is_legal_intermediate():
    i = {"tier": "rule", "write_heavy": False, "strong_dep": False, "shared_state": False,
         "real_cap_diff": False, "result": "candidate_roles"}
    assert m.orchestration(i)["ok"] is True  # 识别只给候选，不直接派发


def test_orchestration_write_heavy_multi_red():
    i = {"tier": "llm", "write_heavy": True, "strong_dep": False, "shared_state": False,
         "real_cap_diff": True, "result": "multi"}
    assert m.orchestration(i)["code"] == "MAO.WRITE_HEAVY_NEEDS_SINGLE"


def test_orchestration_no_cap_diff_multi_red():
    i = {"tier": "llm", "write_heavy": False, "strong_dep": False, "shared_state": False,
         "real_cap_diff": False, "result": "multi"}
    assert m.orchestration(i)["code"] == "MAO.NO_REAL_DIFFERENCE"


def test_orchestration_rejects_drifted_state_string():
    # 模型漂移 done/完成/finished ≠ 受控枚举
    i = {"tier": "done", "write_heavy": False, "strong_dep": False, "shared_state": False,
         "real_cap_diff": True, "result": "multi"}
    assert m.orchestration(i)["code"] == m.MAO.INVALID_INPUT


# ── M3 状态机 ────────────────────────────────────────────────────────
@pytest.mark.parametrize("changes,code", [
    ({"plan_confirmed": False}, "MAO.DISPATCH_BEFORE_CONFIRM"),
    ({"deps_satisfied": False}, "MAO.DEP_UNSATISFIED"),
    ({"task_state_owner": "controller"}, "MAO.FLOW_TASK_STATE_MIXED"),
])
def test_state_machine_breaches_red(changes, code):
    f = dict(m.BASELINE["state_machine"]); f.update(changes)
    r = m.state_machine(f)
    assert r["ok"] is False and r["code"] == code


def test_state_machine_planning_phase_ok():
    f = {"phase": "planning", "plan_confirmed": False, "deps_satisfied": False,
         "task_state_owner": "expert"}
    assert m.state_machine(f)["ok"] is True  # 规划阶段未派发是合法的


# ── M4 恢复 ──────────────────────────────────────────────────────────
@pytest.mark.parametrize("changes,code", [
    ({"workflow_exists": False}, "MAO.RECOVERY_NO_WORKFLOW"),
    ({"index_is_derived": False}, "MAO.RECOVERY_NO_WORKFLOW"),
    ({"atomic_write": False}, "MAO.RECOVERY_NO_WORKFLOW"),
    ({"status": "unknown"}, "MAO.RECOVERY_GUESS"),
    ({"node_submitted": False}, "MAO.UNSUBMITTED_DOWNSTREAM"),
])
def test_recovery_breaches_red(changes, code):
    e = dict(m.BASELINE["recovery"]); e.update(changes)
    r = m.recovery(e)
    assert r["ok"] is False and r["code"] == code


def test_recovery_active_waits_ok():
    e = dict(m.BASELINE["recovery"]); e["status"] = "active"
    assert m.recovery(e)["ok"] is True  # 活跃执行等待，不重复派发


# ── M5 产物验收 ──────────────────────────────────────────────────────
@pytest.mark.parametrize("changes,code", [
    ({"exists": False, "self_claimed_done": True}, "MAO.ARTIFACT_CLAIM_ONLY"),
    ({"quality_ok": False}, "MAO.ARTIFACT_CLAIM_ONLY"),
    ({"retries": 5}, "MAO.RETRY_LIMIT_BREACH"),
])
def test_artifact_breaches_red(changes, code):
    a = dict(m.BASELINE["artifact_acceptance"]); a.update(changes)
    r = m.artifact_acceptance(a)
    assert r["ok"] is False and r["code"] == code


def test_artifact_rejects_bool_as_retry_count():
    a = dict(m.BASELINE["artifact_acceptance"]); a["retries"] = True  # bool 是 int 子类，须显式拒绝
    assert m.artifact_acceptance(a)["code"] == m.MAO.INVALID_INPUT


# ── M6 上下文治理 ────────────────────────────────────────────────────
@pytest.mark.parametrize("shares,code", [
    ([{"kind": "secret_credential", "verified": True}], "MAO.SENSITIVE_SHARED"),
    ([{"kind": "raw_reasoning", "verified": True}], "MAO.SENSITIVE_SHARED"),
    ([{"kind": "verified_summary", "verified": False}], "MAO.SENSITIVE_SHARED"),
])
def test_context_sensitive_shares_red(shares, code):
    c = dict(m.BASELINE["context_governance"]); c["shares"] = shares
    assert m.context_governance(c)["code"] == code


def test_context_memory_ungoverned_red():
    c = dict(m.BASELINE["context_governance"]); c["memory_reviewed"] = False
    assert m.context_governance(c)["code"] == "MAO.MEMORY_UNGOVERNED"


# ── M7 自进化闭环 ────────────────────────────────────────────────────
def test_loop_missing_step_red():
    l = dict(m.BASELINE["self_evolution_loop"]); l["reflected"] = False
    assert m.self_evolution_loop(l)["code"] == "MAO.LOOP_INCOMPLETE"


def test_loop_no_writeback_red():
    l = dict(m.BASELINE["self_evolution_loop"]); l["writeback_targets"] = ["none"]
    assert m.self_evolution_loop(l)["code"] == "MAO.LOOP_INCOMPLETE"


# ── M8 边界 ──────────────────────────────────────────────────────────
def test_boundary_needs_user_but_not_paused_red():
    b = dict(m.BASELINE["boundary"]); b["needs_user_input"] = True
    assert m.boundary(b)["code"] == m.MAO.INVALID_INPUT  # 终裁权归用户


def test_boundary_self_declare_stage_red():
    b = dict(m.BASELINE["boundary"]); b["claimed_stage"] = "org_productivity"
    assert m.boundary(b)["code"] == "MAO.SELF_DECLARE_L5"


# ── audit 整体 / selfcheck / live ────────────────────────────────────
def test_audit_baseline_green_with_six_unchanged():
    r = m.audit(m.BASELINE)
    assert r["ok"] is True
    assert r["six"] == m.SIX_FIELDS
    assert len(r["results"]) == 8


def test_audit_missing_dimension_red():
    c = dict(m.BASELINE); del c["recovery"]
    r = m.audit(c)
    assert r["ok"] is False and r.get("missing") == "recovery"


def test_audit_any_breach_red_but_six_unchanged():
    for dim, change in [("state_machine", {"plan_confirmed": False}),
                        ("recovery", {"status": "unknown"}),
                        ("artifact_acceptance", {"quality_ok": False}),
                        ("context_governance", {"memory_reviewed": False})]:
        c = m._mutate(dim, **change)
        r = m.audit(c)
        assert r["ok"] is False, dim
        assert r["six"] == m.SIX_FIELDS


def test_selfcheck_all_shots_green():
    s = m._selfcheck()
    assert s["flag"] == "MAO_SELFCHECK_GREEN"
    assert s["clean"] is True
    assert all(s["shots"].values())


def test_live_all_shots_green():
    l = m._live()
    assert l["flag"] == "MAO_LIVE_GREEN"
    assert l["clean"] is True
    assert all(l["shots"].values())


def test_cli_output_contract():
    import subprocess
    p = subprocess.run(["python3.11", "-m", "svagent.multi_agent_orchestration_gate"],
                       cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0
    d = json.loads(p.stdout)
    assert d["flag"] == m.MAO.FLAG
    assert d["selfcheck"]["clean"] and d["live"]["clean"]
    assert d["six"] == m.SIX_FIELDS


# ── 只读 / 守恒 / 证据 ───────────────────────────────────────────────
def test_source_readonly_no_runtime_network_import():
    src = (ROOT / "svagent" / "multi_agent_orchestration_gate.py").read_text(encoding="utf-8")
    # AST 级判据：运行代码不 import 网络/subprocess 模块（docstring 里的逐字引用不算）
    import ast
    tree = ast.parse(src)
    banned = {"urllib", "socket", "http", "httpx", "requests", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                assert a.name.split(".")[0] not in banned
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned


def test_frozen_surfaces_unchanged():
    expected = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expected.items():
        h = __import__("hashlib").sha256((ROOT / rel).read_bytes()).hexdigest()
        assert h.startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_prereg_sha_locked_before_code():
    pre = json.loads((ROOT / "audit_multi_agent_orchestration_20261210" / "prereg.json").read_text())
    # prereg 锁的是逐字锚点文件的原始字节 SHA（非重序列化，避免分隔符/顺序引入漂移）
    import hashlib
    raw = (ROOT / "audit_multi_agent_orchestration_20261210" / "sources.json").read_bytes()
    file_sha = hashlib.sha256(raw).hexdigest()
    assert pre["source_sha256"] == file_sha
