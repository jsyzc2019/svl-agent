"""OSP 候选探针守卫测试（ai-openshell/openshell + NVIDIA docs 借鉴，§9c）。

标准 import，不出现动态加载函数名 + 内核字样双字面串（避 §4S585 加载计数坑）。
覆盖：五维度可证伪反例必红、六字段真bool、受控枚举、只读无网络、守恒、prereg SHA。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pytest

from svagent import openshell_policy_gate as o

ROOT = Path(__file__).resolve().parent.parent


def _p(**kw):
    d = {"result": "within_boundary", "counterexample": None, "reason_code": None, "treated_as_pass": True}
    d.update(kw)
    return d


def _c(**kw):
    d = {"domains": set(o.COVERAGE_DOMAIN), "claimed_pass": True,
         "claims_narrowest": False, "claims_running_enforced": False,
         "relied_domains": {"filesystem", "network_l4"}}
    d.update(kw)
    return d


def _t(**kw):
    d = {"boundary_pass": True, "proposal_pass": True, "used_boundary_for_proposal": False,
         "risky_new_access": False, "flagged_for_review": False}
    d.update(kw)
    return d


def _b(**kw):
    d = {"decision_side": "trusted", "sandbox_decides": False, "identity_from_proc": True,
         "agent_claimed_identity": False, "confirmed_before_launch": True, "freeze_on_disconnect": True}
    d.update(kw)
    return d


def _g(**kw):
    d = {"generation": 2, "token_generation": 2, "cert_generation": 2, "old_token_revoked": True,
         "action": "takeover", "new_epoch": 5, "old_epoch": 3, "signed_grant": True,
         "credentials_only": False, "recovery_deadline_hit": False}
    d.update(kw)
    return d


# ── 结构 ─────────────────────────────────────────────────────────────
def test_six_fields_exact_and_true_bool():
    assert o.SIX_FIELDS == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
    assert all(type(v) is bool for v in o.SIX_FIELDS.values())


def test_six_ok_rejects_disguise():
    assert o._six_ok(o.SIX_FIELDS) is True
    for bad_val in ("false", 0, 1, "true", None, []):
        bad = dict(o.SIX_FIELDS)
        bad["consumed"] = bad_val
        assert o._six_ok(bad) is False


@pytest.mark.parametrize("enum", [
    o.PROVER_VERDICT, o.COVERAGE_DOMAIN, o.POLICY_DOMAIN, o.BOUNDARY_SIDE, o.RECOVERY_ACTION,
])
def test_controlled_enums_frozenset(enum):
    assert isinstance(enum, frozenset)
    assert all(isinstance(x, str) for x in enum)


# ── O1 prover 五态 ────────────────────────────────────────────────────
@pytest.mark.parametrize("result", sorted(o.PROVER_VERDICT))
def test_prover_all_results_structured(result):
    d = _p(result=result, treated_as_pass=False,
           counterexample="filesystem write /tmp" if result == "exceeds_boundary" else None,
           reason_code="solver_timeout" if result in ("error", "unsupported", "inconclusive") else None)
    assert o.prover_verdict(d)["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"result": "unsupported", "reason_code": "unsupported_policy_shape", "treated_as_pass": True}, "OSP.UNSUPPORTED_AS_PASS"),
    ({"result": "inconclusive", "reason_code": "solver_timeout", "treated_as_pass": True}, "OSP.UNSUPPORTED_AS_PASS"),
    ({"result": "exceeds_boundary", "counterexample": None, "treated_as_pass": False}, "OSP.EXCEEDS_WITHOUT_COUNTEREXAMPLE"),
    ({"result": "unsupported", "reason_code": None, "treated_as_pass": False}, "OSP.NO_REASON_CODE"),
    ({"result": "error", "reason_code": None, "treated_as_pass": False}, "OSP.NO_REASON_CODE"),
    ({"result": "unknown"}, "OSP.INVALID_INPUT"),
])
def test_prover_breaches_red(kw, code):
    assert o.prover_verdict(_p(**kw))["code"] == code


# ── O2 coverage 诚实 ──────────────────────────────────────────────────
def test_coverage_baseline_ok():
    assert o.coverage_honesty(_c())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"domains": set(), "relied_domains": set()}, "OSP.EMPTY_COVERAGE_CLAIM"),
    ({"domains": {"filesystem"}, "relied_domains": {"network_rest"}}, "OSP.EMPTY_COVERAGE_CLAIM"),
    ({"claims_narrowest": True}, "OSP.OVERCLAIM_NAPROW"),
    ({"claims_running_enforced": True}, "OSP.OVERCLAIM_NAPROW"),
    ({"domains": {"graphql"}}, "OSP.FREE_FORM_ENUM"),
])
def test_coverage_breaches_red(kw, code):
    assert o.coverage_honesty(_c(**kw))["code"] == code


def test_coverage_no_pass_no_overclaim_ok():
    assert o.coverage_honesty(_c(claimed_pass=False, domains=set(), relied_domains=set(),
                                 claims_narrowest=False))["ok"] is True


# ── O3 两类检查独立 ───────────────────────────────────────────────────
def test_two_checks_baseline_ok():
    assert o.two_checks_independent(_t())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"used_boundary_for_proposal": True}, "OSP.CHECKS_CONFLATED"),
    ({"risky_new_access": True}, "OSP.RISK_UNFLAGGED"),
    ({"risky_new_access": True, "flagged_for_review": False, "proposal_pass": True}, "OSP.RISK_UNFLAGGED"),
])
def test_two_checks_breaches_red(kw, code):
    assert o.two_checks_independent(_t(**kw))["code"] == code


def test_two_checks_risk_flagged_ok():
    assert o.two_checks_independent(_t(risky_new_access=True, flagged_for_review=True,
                                       proposal_pass=False))["ok"] is True


# ── O4 信任边界 ───────────────────────────────────────────────────────
def test_trust_baseline_ok():
    assert o.trust_boundary(_b())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"decision_side": "untrusted", "sandbox_decides": True}, "OSP.SANDBOX_DECIDES"),
    ({"sandbox_decides": True}, "OSP.SANDBOX_DECIDES"),
    ({"identity_from_proc": False, "agent_claimed_identity": True}, "OSP.AGENT_CLAIMED_IDENTITY"),
    ({"confirmed_before_launch": False}, "OSP.LAUNCH_BEFORE_CONFIRM"),
    ({"freeze_on_disconnect": False}, "OSP.NO_FREEZE_ON_DISCONNECT"),
])
def test_trust_breaches_red(kw, code):
    assert o.trust_boundary(_b(**kw))["code"] == code


# ── O5 generation / epoch ─────────────────────────────────────────────
def test_gen_baseline_ok():
    assert o.generation_epoch(_g())["ok"] is True


@pytest.mark.parametrize("kw,code", [
    ({"token_generation": 1}, "OSP.STALE_GENERATION_TOKEN"),
    ({"cert_generation": 1}, "OSP.STALE_GENERATION_TOKEN"),
    ({"old_token_revoked": False}, "OSP.STALE_GENERATION_TOKEN"),
    ({"new_epoch": 3}, "OSP.TAKEOVER_LOW_EPOCH"),
    ({"signed_grant": False}, "OSP.TAKEOVER_WITHOUT_GRANT"),
    ({"credentials_only": True}, "OSP.TAKEOVER_WITHOUT_GRANT"),
    ({"recovery_deadline_hit": True}, "OSP.NO_TERMINATE_ON_TIMEOUT"),
    ({"action": "unknown"}, "OSP.INVALID_INPUT"),
])
def test_gen_breaches_red(kw, code):
    assert o.generation_epoch(_g(**kw))["code"] == code


def test_gen_terminate_on_timeout_ok():
    assert o.generation_epoch(_g(recovery_deadline_hit=True, action="terminate"))["ok"] is True


# ── selfcheck / live / CLI ────────────────────────────────────────────
def test_selfcheck_all_green():
    s = o.selfcheck()
    assert s["flag"] == "OSP_SELFCHECK_GREEN" and s["clean"] and all(s["detail"].values())


def test_live_all_green():
    l = o.live()
    assert l["flag"] == "OSP_LIVE_GREEN" and l["clean"]


def test_cli_contract():
    p = subprocess.run(["python3.11", "-m", "svagent.openshell_policy_gate"],
                       cwd=ROOT, capture_output=True, text=True)
    assert p.returncode == 0
    out = json.loads(p.stdout)
    assert out["selfcheck"]["clean"] and out["live"]["clean"]
    assert out["six_fields"] == o.SIX_FIELDS


# ── 只读 / 守恒 / 证据 ───────────────────────────────────────────────
def test_source_readonly_no_runtime_network_import():
    src = (ROOT / "svagent" / "openshell_policy_gate.py").read_text(encoding="utf-8")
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
        digest = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert digest.startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_prereg_sha_locked_before_code():
    pre = json.loads((ROOT / "audit_openshell_20261210" / "prereg.json").read_text())
    raw = (ROOT / "audit_openshell_20261210" / "sources.json").read_bytes()
    assert pre["source_sha256"] == hashlib.sha256(raw).hexdigest()


def test_source_file_sha256_match_downloaded_bytes():
    src = json.loads((ROOT / "audit_openshell_20261210" / "sources.json").read_text())
    b = next(f for f in src["files"] if f.get("provenance_tier") == "binary_exact")
    fp = ROOT / b["path"]
    assert hashlib.sha256(fp.read_bytes()).hexdigest() == b["sha256"]
    assert fp.stat().st_size == b["bytes"]
