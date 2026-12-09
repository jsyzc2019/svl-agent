"""A6 出域取料→改进→留存验证链 专项测试（2026-12-08）。

真跑取证，不采信自述：prereg SHA 回读、A6 结构、取料 allowlist/凭证边界、
改进脱离常量、daemon tick 非 SEEK、留存可复核、六字段、锚点守恒、负向注入。
"""
import hashlib
import inspect
import json
import os
import sys

import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "life_kernel"))
sys.path.insert(0, os.path.join(ROOT, "svagent"))

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}


def s8(path):
    with open(os.path.join(ROOT, path), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


def l8(path, n=2400):
    with open(os.path.join(ROOT, path), encoding="utf-8") as f:
        return hashlib.sha256("".join(f.readlines()[:n]).encode()).hexdigest()[:8]


def test_01_prereg_sha_readback():
    line = open(os.path.join(ROOT, "prereg_egress_improvement_chain_20261208.json.sha256")).read().strip()
    want = line.split()[0]
    got = hashlib.sha256(open(os.path.join(ROOT, "prereg_egress_improvement_chain_20261208.json"), "rb").read()).hexdigest()
    assert got == want == "36287d2cd24a4bc284be5b303d40b3e58f929e0adac9ab814a7f062bc40a811f"


def test_02_prechange_anchors_intact():
    assert l8("SESSION_HANDOFF.md") == "b7a34ffd"
    assert s8("life_kernel/kernel.py") == "b030e858"
    assert s8("life_kernel/constitution.json") == "fe56291b"
    assert s8("authoritative_state.json") == "5f7a2584"
    for f, e in [("constitution_amendment.json", "425e4c64"),
                 ("constitution_amendment_veto.json", "4c3ab311"),
                 ("constitution_amendment_a3.json", "7f31654a"),
                 ("constitution_amendment_a4.json", "0a058fa1"),
                 ("constitution_amendment_a5.json", "2dba3ffa")]:
        assert s8("life_kernel/" + f) == e


def test_03_a6_sha8_and_structure():
    assert s8("life_kernel/constitution_amendment_a6.json") == "c849546e"
    a6 = json.load(open(os.path.join(ROOT, "life_kernel/constitution_amendment_a6.json")))
    assert a6["amendment_id"] == "A6"
    assert a6["egress_enabled"] is True
    assert a6["material_to_improvement"] is True
    assert a6["ambient_still_zero"] is True
    assert a6["enters_verdict"] is False
    assert a6["never_self_declare_L5"] is True
    assert len(a6["articles"]) == 4
    assert {a["id"] for a in a6["articles"]} == {
        "A6-EGRESS-ALLOWLIST", "A6-MATERIAL-TO-IMPROVEMENT",
        "A6-RETENTION-VERIFICATION", "A6-BOUNDARY"}


def test_04_egress_forager_selfcheck():
    import egress_forager as ef
    d = ef.selfcheck()
    assert d["flag"] == "EF_SCORED"
    assert d["passed"] == d["n"] == 12


def test_05_egress_allowlist_hard():
    import egress_forager as ef
    assert ef.check_host("https://export.arxiv.org/api/query")["ef_code"] == ef._A["fetch_ok"]
    assert ef.check_host("https://api.github.com/x")["ef_code"] == ef._A["fetch_ok"]
    assert ef.check_host("https://evil.com/x")["ef_code"] == ef._A["host_denied"]
    assert ef.check_host("https://export.arxiv.org.evil.com/x")["ef_code"] == ef._A["host_denied"]
    assert ef.check_host("not-a-url")["ef_code"] == ef._A["invalid"]


def test_06_credential_boundary_negative():
    import egress_forager as ef
    assert ef.credential_boundary()["ef_code"] == ef._A["fetch_ok"]
    assert ef.credential_boundary(token_in_sandbox=True)["ef_code"] == ef._A["host_denied"]
    assert ef.credential_boundary(harness_sees_credential=True)["ef_code"] == ef._A["host_denied"]
    assert ef.credential_boundary(injection_escalates_to_token=True)["ef_code"] == ef._A["host_denied"]
    assert ef.credential_boundary(per_user_vault=1)["ef_code"] == ef._A["invalid"]


def test_07_real_fetch_via_transport():
    import egress_forager as ef
    xml = ('<feed><entry><id>http://arxiv.org/abs/2012.11510v1</id>'
           '<title>Deep RL</title><summary>test</summary></entry></feed>')
    d = ef.fetch_arxiv(_transport=lambda u: xml, record=False)
    assert d["ef_code"] == ef._A["fetch_ok"]
    assert len(d["entries"]) == 1
    assert len(d["entries"][0]["content_sha256"]) == 64
    assert d["trace"]["host"] == "export.arxiv.org"


def test_08_improvement_engine_selfcheck():
    import improvement_engine as mie
    d = mie.selfcheck()
    assert d["flag"] == "MIE_SCORED"
    assert d["passed"] == d["n"] == 11


def test_09_action_not_constant():
    import improvement_engine as mie
    e1 = {"source_id": "a", "title": "Deep Reinforcement Learning policy", "summary_excerpt": "reward agent", "content_sha256": "a" * 64}
    e2 = {"source_id": "b", "title": "Power Grid Control optimization", "summary_excerpt": "system metering", "content_sha256": "b" * 64}
    assert mie.decide_action(e1) != mie.decide_action(e2)
    r = mie.propose([e1, e2])
    assert r["mie_code"] == mie._A["proposal_ok"]
    assert len(r["distinct_actions"]) >= 2
    assert r["constant_like"] is False
    assert all(p["status"] == "proposed" for p in r["proposals"])


def test_10_no_material_no_fake():
    import improvement_engine as mie
    assert mie.propose(None)["mie_code"] == mie._A["no_material"]
    assert mie.propose([])["mie_code"] == mie._A["no_material"]
    assert mie.propose([{"source_id": "x", "title": "x", "content_sha256": "bad"}])["mie_code"] == mie._A["no_material"]


def test_11_chain_orchestrator_selfcheck():
    import chain_orchestrator as co
    d = co.selfcheck()
    assert d["flag"] == "CO_SCORED"
    assert d["passed"] == d["n"] == 8


def test_12_chain_offline_shortcircuit():
    import chain_orchestrator as co
    assert co.run_chain(allow_network=False, record=False)["co_code"] == co._A["no_material"]
    assert co.run_chain(allow_network=1)["co_code"] == co._A["invalid"]
    assert co.run_chain(record=1)["co_code"] == co._A["invalid"]


def test_13_daemon_tick_nonconstant():
    import chain_orchestrator as co
    import perpetual_daemon as pad
    xml = ('<feed><entry><id>http://arxiv.org/abs/2012.11510v1</id>'
           '<title>Deep Reinforcement Learning policy reward</title><summary>agent</summary></entry>'
           '<entry><id>http://arxiv.org/abs/2012.13026v1</id>'
           '<title>Power Grid Control</title><summary>optimization</summary></entry></feed>')
    prov = co.state_provider_from_chain(_transport=lambda u: xml)
    state = prov()
    assert state["unresolved_gaps"] == 2
    tick = pad.single_tick(state)
    assert tick["pad_code"] == pad._A["tick_ok"]
    assert tick.get("action") != "SEEK"
    assert tick.get("drive") != 0.333333
    off = co.state_provider_from_chain(allow_network=False)()
    assert off["unresolved_gaps"] == 0


def test_14_probe_selfcheck_live():
    import egress_improvement_chain_probe as p
    d = p.selfcheck()
    assert d["flag"] == "EICP_SCORED"
    assert d["passed"] == d["n"] == 10
    live = p.live_shots()
    assert live["flag"] == "EICP_LIVE_GREEN"
    assert all(live["shots"].values())


def test_15_probe_negative_a6_sha_drift():
    import egress_improvement_chain_probe as p
    assert p.check_a6_integrity("n", expect_sha8="deadbeef")["eicp_code"] == p._A["gap"]
    assert p.audit("n2", expect_a6_sha8="deadbeef")["ok"] is False


def test_16_six_fields_all_modules():
    import egress_forager as ef
    import improvement_engine as mie
    import chain_orchestrator as co
    import egress_improvement_chain_probe as p
    for mod in (ef, mie, co, p):
        assert mod._boundary_fields() == BOUNDARY


def test_17_not_writing_kb_or_frozen():
    import improvement_engine as mie
    src = inspect.getsource(mie.propose) + inspect.getsource(mie.live_shots)
    assert "knowledge_base_store" not in src
    assert mie._LEDGER not in mie._SEVEN_PIECE_FROZEN


def test_18_no_token_literal_in_new_modules():
    import egress_forager as ef
    import improvement_engine as mie
    import chain_orchestrator as co
    for mod in (ef, mie, co):
        src = inspect.getsource(mod)
        assert "ghp_" not in src
        assert "sk-or-v1-" not in src
