"""Always-on agents（Anthropic）一手精研后代码化缺项的反向用例（2026-12-05）。

线索：知乎《常驻Agent系统架构分析》→一手 Anthropic《Building always-on agents》
+《Scaling Managed Agents: Decoupling the brain from the hands》。

严格去重结论：主文五原语(inbox/timers/memory/permissions/outbox)已由
svagent/session_continuity.py + audit_always_on/ 覆盖；salience/dreaming 已由
memory_scope.py/memory_curation.py 覆盖。本测试只针对两个真空缺：
CBI(credential_boundary_integrity) 凭证边界 + BHD(brain_hands_decoupling) 解耦。

验证：
1. 两探针 selfcheck 与 live_shots 全绿；
2. 每类注入被对应检查检出（反向用例，非同义反复）；
3. 字面串/整数伪装 bool → INVALID_INPUT；
4. 六字段边界恒定、flag 不自封 GREEN；
5. 两新模块不注册进 _LAZY、盲区 98/98/98、自检 100/6、冻结锚点、prereg 回读一致。
"""
from __future__ import annotations

import hashlib
import json
import pathlib

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]

import svagent.credential_boundary_integrity as CBI
import svagent.brain_hands_decoupling as BHD

SIX = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


# --------------------------------------------------------------- 自检/live 全绿（4）
@pytest.mark.parametrize("mod", [CBI, BHD])
def test_selfcheck_all_green(mod):
    s = mod.selfcheck()
    assert s["flag"].endswith("_PROBE_SCORED"), s
    assert s["passed"] == s["n"]
    for k, v in SIX.items():
        assert s[k] is v


@pytest.mark.parametrize("mod", [CBI, BHD])
def test_live_shots_all_green(mod):
    l = mod.live_shots()
    assert l["flag"].endswith("_LIVE_GREEN"), l
    assert l["clean"] is True
    assert all(l["shots"].values()), l["shots"]
    for k, v in SIX.items():
        assert l[k] is v


# ------------------------------------------------------------ CBI 逐类反向注入（10）
def test_cbi_token_in_sandbox():
    assert CBI.check_token_placement("t", token_in_sandbox=True)["cbi_code"] == "CBI.TOKEN_IN_SANDBOX"


def test_cbi_no_proxy():
    assert CBI.check_token_placement("t", proxy_injects_egress=False)["cbi_code"] == "CBI.NO_PROXY_INJECTION"


def test_cbi_harness_sees():
    assert CBI.check_harness_blindness("t", harness_sees_credential=True)["cbi_code"] == "CBI.HARNESS_SEES_CREDENTIAL"


def test_cbi_placeholder_unbounded():
    assert CBI.check_placeholder_scope("t", egress_host_allowlist=False)["cbi_code"] == "CBI.PLACEHOLDER_UNBOUNDED"


def test_cbi_untrusted_reach():
    assert CBI.check_untrusted_reach("t", injection_escalates_to_token=True)["cbi_code"] == "CBI.UNTRUSTED_REACHES_TOKEN"


def test_cbi_vault_shared():
    assert CBI.check_vault_scope("t", per_user_vault=False, workspace_shared_vault=True)["cbi_code"] == "CBI.VAULT_SHARED_SCOPE"


def test_cbi_enum_guard():
    assert CBI.check_token_placement("t", token_in_sandbox="no")["cbi_code"] == "CBI.INVALID_INPUT"


def test_cbi_bool_guard():
    assert CBI.check_vault_scope("t", per_user_vault=1)["cbi_code"] == "CBI.INVALID_INPUT"


def test_cbi_audit_gap():
    r = CBI.audit("t", token_in_sandbox=True, harness_sees_credential=True)
    assert r["ok"] is False and "placement" in r["gaps"]


def test_cbi_audit_clean():
    assert CBI.audit("t")["ok"] is True


# ------------------------------------------------------------ BHD 逐类反向注入（10）
def test_bhd_coupled():
    assert BHD.check_separation("t", brain_hands_coupled=True)["bhd_code"] == "BHD.COUPLED_CONTAINER"


def test_bhd_session_inside():
    assert BHD.check_separation("t", session_log_external=False)["bhd_code"] == "BHD.SESSION_IN_SANDBOX"


def test_bhd_harness_stateful():
    assert BHD.check_harness_stateless("t", harness_holds_state=True)["bhd_code"] == "BHD.HARNESS_STATEFUL"


def test_bhd_no_replay():
    assert BHD.check_harness_stateless("t", wake_get_emit_present=False)["bhd_code"] == "BHD.NO_REPLAY_INTERFACE"


def test_bhd_sandbox_coupled():
    assert BHD.check_sandbox_replaceable("t", sandbox_coupled_to_session=True)["bhd_code"] == "BHD.COUPLED_CONTAINER"


def test_bhd_sandbox_not_replaceable():
    assert BHD.check_sandbox_replaceable("t", provision_on_demand=False)["bhd_code"] == "BHD.SANDBOX_NOT_REPLACEABLE"


def test_bhd_context_inside():
    assert BHD.check_context_object("t", session_outside_context_window=False)["bhd_code"] == "BHD.SESSION_IN_SANDBOX"


def test_bhd_enum_guard():
    assert BHD.check_separation("t", brain_hands_coupled="no")["bhd_code"] == "BHD.INVALID_INPUT"


def test_bhd_bool_guard():
    assert BHD.check_harness_stateless("t", harness_holds_state=1)["bhd_code"] == "BHD.INVALID_INPUT"


def test_bhd_audit_gap_and_clean():
    assert BHD.audit("t", brain_hands_coupled=True, harness_holds_state=True)["ok"] is False
    assert BHD.audit("t")["ok"] is True


# --------------------------------------------------------------- 六字段/不注册/锚点（5）
@pytest.mark.parametrize("mod", [CBI, BHD])
def test_every_result_has_six_fields(mod):
    r = mod.audit("six")
    for k, v in SIX.items():
        assert r[k] is v
    assert r["flag"] == ("CBI_SCORED" if mod is CBI else "BHD_SCORED")


def test_modules_not_registered():
    import svagent as S
    assert "credential_boundary_integrity" not in S._LAZY
    assert "brain_hands_decoupling" not in S._LAZY
    assert len(S._LAZY) == 279


def test_no_live_regression_defined():
    for name in ("credential_boundary_integrity", "brain_hands_decoupling"):
        src = (ROOT / "svagent" / f"{name}.py").read_text(encoding="utf-8")
        assert "def live_regression" not in src


def test_blindspot_and_selfcheck_unchanged():
    import svagent.mechanism_selfcheck as M
    b = M.detect_registration_blindspot()
    assert (b.defined_count, b.registered_count, b.covered_count) == (98, 98, 98)
    v = M.run_mechanism_selfcheck()
    assert (v.total, v.n_no_contract) == (100, 2)  # §4S855：4 例登记契约，2 例自指豁免保留
    assert tuple(v.boundary_violations) == ()


def test_frozen_anchors_unchanged():
    def sha8(p):
        return hashlib.sha256((ROOT / p).read_bytes()).hexdigest()[:8]
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/baselines.json") == "6337f697"
    assert sha8("svagent/evidence_quality_audit.py") == "091defac"
    assert sha8("svagent/adversarial_criteria_audit.py") == "9a3e8103"
    assert sha8("svagent/mechanism_selfcheck.py") == "38de9b64"


def test_prereg_locked_absent_before():
    d = json.loads((ROOT / "prereg_always_on_agents_20261205.json").read_text(encoding="utf-8"))
    assert all(d["new_modules_absent_before"].values())
    assert d["base_state_locked"]["lazy_count"] == 279
    assert d["base_state_locked"]["blindspot"] == [98, 98, 98]
    assert d["base_state_locked"]["tests_collected"] == 6540
