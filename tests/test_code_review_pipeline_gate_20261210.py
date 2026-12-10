"""CRP 评审流水线门控探针守卫测试（§4S600 借鉴机制代码化，§9c）。

覆盖：七大机制维度受控枚举/真 bool、可证伪反例（高风险自动放行/finding 未回答/
补丁无担保/角色越权/agent 冒充人/observe 真执行/审批未绑 commit/单点信任）、
六字段固定、只读无网络、证据目录 prereg 先锁 SHA、守恒。

标准 import 避开加载计数探针的双字面串判据；不触碰真实冻结面。
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "svagent"))

import code_review_pipeline_gate as crp  # noqa: E402


# ---- 清洁样本与受控枚举 ----
def test_clean_high_risk_passes():
    r = crp.audit("t1", tier="high", sensitive_path=True, human_approvals=2)
    assert r["ok"] is True and r["gaps"] == []


def test_invalid_enum_flagged():
    for kw in ({"tier": "critical"}, {"dispositions": ("maybe",)}, {"approver_role": "bot"}):
        r = crp.audit("t", **kw)
        assert any(v["crp_code"] == "CRP.INVALID_INPUT" for v in r["checks"].values())


def test_invalid_bool_flagged():
    for kw in ({"signals_green": 1}, {"steward_merged": "yes"}, {"emit_patch": 0}):
        r = crp.audit("t", **kw)
        assert any(v["crp_code"] == "CRP.INVALID_INPUT" for v in r["checks"].values())


# ---- G1 风险分级 / G2 自动放行 ----
def test_sensitive_path_must_be_high():
    assert crp.audit("t2", tier="low", sensitive_path=True, human_approvals=2)["ok"] is False
    assert crp.audit("t3", tier="high", sensitive_path=True, human_approvals=2)["ok"] is True


def test_high_risk_no_auto_pass():
    r = crp.audit("t4", tier="high", human_approvals=0)
    assert r["ok"] is False
    assert r["checks"]["G2_approval"]["crp_code"] == "CRP.HIGH_AUTO_PASS"


def test_low_risk_can_auto_pass():
    assert crp.audit("t5", tier="low", human_approvals=0)["ok"] is True


def test_signals_not_green_blocks():
    assert crp.audit("t6", tier="low", human_approvals=0, signals_green=False)["ok"] is False


# ---- G3 审批绑定 ----
def test_stale_commit_blocks():
    r = crp.audit("t7", tier="low", human_approvals=0, approval_commit="a" * 7, head_commit="b" * 7)
    assert r["ok"] is False and r["checks"]["G2_approval"]["crp_code"] == "CRP.STALE_APPROVAL"


def test_intent_changed_blocks():
    r = crp.audit("t8", tier="low", human_approvals=0, intent_changed=True)
    assert r["ok"] is False


# ---- G4 finding 处置 ----
def test_open_finding_blocks_merge():
    r = crp.audit("t9", dispositions=("answered", "open"))
    assert r["ok"] is False and r["checks"]["G3_finding"]["crp_code"] == "CRP.FINDING_OPEN"


def test_answered_findings_pass():
    assert crp.audit("t10", dispositions=("answered", "dismissed"))["ok"] is True


# ---- G5 补丁三条件担保 ----
@pytest.mark.parametrize("kw", [
    {"fixes_finding": False},
    {"no_new_vuln": False},
    {"behavior_unchanged": False},
])
def test_patch_without_full_vouch_blocked(kw):
    r = crp.audit("t11", emit_patch=True, **kw)
    assert r["ok"] is False and r["checks"]["G4_patch"]["crp_code"] == "CRP.PATCH_NO_VOUCH"


def test_note_instead_of_patch_is_ok():
    r = crp.audit("t12", no_new_vuln=False, emit_patch=False)
    assert r["checks"]["G4_patch"]["crp_code"] == "CRP.NOTE_INSTEAD"


# ---- G6 角色边界 ----
@pytest.mark.parametrize("kw", [
    {"steward_approved": True},
    {"steward_merged": True},
    {"agent_approval_counts": True},
    {"approver_role": "agent"},
])
def test_role_overreach_blocked(kw):
    r = crp.audit("t13", **kw)
    assert r["ok"] is False and r["checks"]["G5_role"]["crp_code"] == "CRP.ROLE_OVERREACH"


# ---- G7 observe mode ----
def test_observe_mode_no_execution():
    assert crp.audit("t14", observe_mode=True, executed_write=False)["ok"] is True
    r = crp.audit("t15", observe_mode=True, executed_write=True)
    assert r["ok"] is False and r["checks"]["G6_observe"]["crp_code"] == "CRP.OBSERVE_EXECUTED"


# ---- G8 外层闭环 ----
def test_single_point_trust_flagged():
    assert crp.audit("t16", trust_single_signal=True)["ok"] is False
    assert crp.audit("t17", every_part_guarded=False)["ok"] is False


# ---- 自洽反例全红（可证伪）----
def test_selfcheck_and_live_green():
    s = crp.selfcheck()
    assert s["flag"] == "CRP_SELFCHECK_GREEN" and all(s["shots"].values())
    live = crp.live_shots()
    assert live["flag"] == "CRP_LIVE_GREEN" and all(live["shots"].values())


# ---- 六字段固定 ----
def test_boundary_fields():
    b = crp._boundary_fields()
    assert b == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }
    r = crp.audit("t18")
    for k, v in b.items():
        assert r[k] is v


# ---- 纯只读无网络 ----
def test_source_readonly_no_network():
    # 用 import 语句判据（非子串——逐字锚点里的 "merge pull requests" 含 requests 子串属误报）
    import ast
    src = (ROOT / "svagent" / "code_review_pipeline_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert not (imported & {"urllib", "socket", "requests", "http", "subprocess", "os"})


# ---- 证据目录 prereg 先锁 SHA ----
def test_evidence_prereg_locked():
    d = ROOT / "audit_code_review_pipeline_20261210"
    prereg = json.loads((d / "prereg.json").read_text(encoding="utf-8"))
    sources = json.loads((d / "sources.json").read_text(encoding="utf-8"))
    assert prereg["locked_before"] == "mechanism compilation / gate code"
    assert prereg["sources_sha"]["S2_pdf_sha256"] == "56cdeb6df4f0da8777bdbd13cbdc1489ff0c3143fb3926b89c0afb1bed3c6bb9"
    assert len(sources["sources"]) == 7
    # 逐字锚点非空、来源 id 齐全
    assert all(s["anchors"] for s in sources["sources"])
    assert [s["id"] for s in sources["sources"]] == ["S1", "S2", "S3", "S4", "S5", "S6", "S7"]


# ---- 守恒 ----
def test_frozen_sha_unchanged():
    import hashlib
    checks = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in checks.items():
        sha = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert sha.startswith(prefix), (rel, sha[:8])


def test_loading_count_22():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22
