"""A7 采纳 + 生产 daemon 切 chain provider + 出域扩大聚焦 专项测试（2026-12-08）。

真跑取证，不采信自述：prereg SHA 回读、A7 结构、采纳须授权、strategy delta 非恒定、
daemon provider 受控枚举与 tick 非 SEEK、allowlist 扩大与领域聚焦、六字段、锚点守恒、负向注入。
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
    line = open(os.path.join(ROOT, "prereg_adoption_chain_provider_20261208.json.sha256")).read().strip()
    want = line.split()[0]
    got = hashlib.sha256(open(os.path.join(ROOT, "prereg_adoption_chain_provider_20261208.json"), "rb").read()).hexdigest()
    assert got == want == "5390e3905bedc9393222b1622f67e417961048adf01fc3df1294a0f2dda57a75"


def test_02_prechange_anchors_intact():
    assert l8("SESSION_HANDOFF.md") == "b7a34ffd"
    assert s8("life_kernel/kernel.py") == "b030e858"
    assert s8("life_kernel/constitution.json") == "fe56291b"
    assert s8("authoritative_state.json") == "5f7a2584"
    for f, e in [("constitution_amendment.json", "425e4c64"),
                 ("constitution_amendment_veto.json", "4c3ab311"),
                 ("constitution_amendment_a3.json", "7f31654a"),
                 ("constitution_amendment_a4.json", "0a058fa1"),
                 ("constitution_amendment_a5.json", "2dba3ffa"),
                 ("constitution_amendment_a6.json", "c849546e")]:
        assert s8("life_kernel/" + f) == e


def test_03_a7_sha8_and_structure():
    assert s8("life_kernel/constitution_amendment_a7.json") == "81a81c4c"
    a7 = json.load(open(os.path.join(ROOT, "life_kernel/constitution_amendment_a7.json")))
    assert a7["amendment_id"] == "A7"
    assert a7["adoption_enabled"] is True
    assert a7["chain_provider_enabled"] is True
    assert a7["egress_expanded"] is True
    assert a7["ambient_still_zero"] is True
    assert a7["enters_verdict"] is False
    assert a7["never_self_declare_L5"] is True
    assert len(a7["articles"]) == 4
    assert {a["id"] for a in a7["articles"]} == {
        "A7-ADOPTION-ADJUDICATION", "A7-CHAIN-PROVIDER-SWITCH",
        "A7-EGRESS-FOCUS-EXPANSION", "A7-BOUNDARY"}


def test_04_a7_sha_sidecar():
    line = open(os.path.join(ROOT, "life_kernel/constitution_amendment_a7.sha256")).read().strip()
    got = hashlib.sha256(open(os.path.join(ROOT, "life_kernel/constitution_amendment_a7.json"), "rb").read()).hexdigest()
    assert line.split()[0] == got
    assert line.split()[1] == "life_kernel/constitution_amendment_a7.json"


def test_05_adoption_engine_selfcheck():
    import adoption_engine as ae
    d = ae.selfcheck()
    assert d["flag"] == "ADOPT_SCORED"
    assert d["passed"] == d["n"] == 12


def test_06_adoption_requires_authorization():
    import adoption_engine as ae
    p = {"proposal_id": "MIE-" + "a" * 9, "source_id": "cs.AI.2401.00001",
         "source_url": "x", "action": "REFINE", "content_sha256": "a" * 64,
         "status": "proposed"}
    assert ae.adopt([p])["adopt_code"] == "ADOPT.NO_AUTHORIZATION"
    assert ae.adopt([p], user_adjudication="true")["adopt_code"] == "ADOPT.INVALID_INPUT"
    assert ae.adopt([p], user_adjudication=1)["adopt_code"] == "ADOPT.INVALID_INPUT"
    assert ae.adopt([], user_adjudication=True)["adopt_code"] == "ADOPT.NO_PROPOSAL"
    r = ae.adopt([p], user_adjudication=True, authorization_ref="test")
    assert r["adopt_code"] == "ADOPT.ADOPTED_OK"
    assert r["adopted"][0]["status"] == "adopted"
    assert r["adopted"][0]["user_adjudication"] is True


def test_07_adoption_strategy_nonconstant_and_kb_clean():
    import adoption_engine as ae
    e1 = {"proposal_id": "p1", "source_id": "cs.AI.2401.00001", "action": "REFINE",
          "content_sha256": "a" * 64, "status": "adopted"}
    e2 = {"proposal_id": "p2", "source_id": "q-fin.CP.2401.00002", "action": "NEW",
          "content_sha256": "b" * 64, "status": "adopted"}
    d = ae.strategy_delta([e1, e2])
    assert d["n_adopted"] == 2
    assert d["constant_like"] is False
    assert len(d["digest"]) == 64
    assert "ai" in d["domain_weights"] and "financial_engineering" in d["domain_weights"]
    assert "knowledge_base_store" not in inspect.getsource(ae.adopt)


def test_08_live_adoption_ledger(tmp_path):
    import adoption_engine as ae
    e1 = {"proposal_id": "p1", "source_id": "cs.AI.2401.00001",
          "action": "REFINE", "content_sha256": "a" * 64, "status": "proposed"}
    e2 = {"proposal_id": "p2", "source_id": "cs.SE.2401.00002",
          "action": "NEW", "content_sha256": "b" * 64, "status": "proposed"}
    lp = str(tmp_path / "adoptions.jsonl")
    sp = str(tmp_path / "strategy.jsonl")
    r = ae.adopt([e1, e2], user_adjudication=True, authorization_ref="test",
                 record=True, log_path=lp, strategy_log_path=sp)
    assert r["adopt_code"] == "ADOPT.ADOPTED_OK"
    assert len(ae.read_adoptions(lp)) == 2
    st = ae.latest_strategy(sp)
    assert st["n_adopted"] == 2
    assert st["constant_like"] is False


def test_09_provider_controlled_enum():
    import perpetual_daemon as pad
    assert callable(pad.resolve_provider("default"))
    assert callable(pad.resolve_provider("chain"))
    assert pad.resolve_provider("evil") is None
    assert pad.resolve_provider(1) is None
    assert "woken_by" not in inspect.signature(pad.run_forever).parameters


def test_10_provider_tick_nonconstant():
    import chain_orchestrator as co
    import perpetual_daemon as pad
    xml = ('<feed><entry><id>http://arxiv.org/abs/2012.11510v1</id>'
           '<title>Deep Reinforcement Learning policy reward</title><summary>agent</summary></entry>'
           '<entry><id>http://arxiv.org/abs/2012.13026v1</id>'
           '<title>Power Grid Control optimization</title><summary>system</summary></entry></feed>')
    state = co.state_provider_from_chain(_transport=lambda u: xml)()
    assert state["unresolved_gaps"] == 2
    tick = pad.single_tick(state)
    assert tick["pad_code"] == pad._A["tick_ok"]
    assert tick["action"] != "SEEK"
    assert tick["drive"] != 0.333333


def test_11_adoption_blend_only_with_records(tmp_path):
    import chain_orchestrator as co
    import perpetual_daemon as pad
    xml = ('<feed><entry><id>http://arxiv.org/abs/2012.11510v1</id>'
           '<title>Deep Reinforcement Learning policy reward</title><summary>agent</summary></entry>'
           '<entry><id>http://arxiv.org/abs/2012.13026v1</id>'
           '<title>Power Grid Control optimization</title><summary>system</summary></entry></feed>')
    # 无采纳台账：保持 2 / 0.25
    s_no = co.state_provider_from_chain(_transport=lambda u: xml)()
    assert s_no["unresolved_gaps"] == 2
    # 有采纳台账：叠加（构造 3 条采纳 delta）
    import adoption_engine as ae
    lp = str(tmp_path / "ad.jsonl")
    sp = str(tmp_path / "st.jsonl")
    props = [{"proposal_id": "p%d" % i, "source_id": "cs.AI.2401.0000%d" % i,
              "action": "REFINE", "content_sha256": str(i) * 64, "status": "proposed"}
             for i in range(1, 4)]
    ae.adopt(props, user_adjudication=True, authorization_ref="test",
             record=True, log_path=lp, strategy_log_path=sp)
    s_yes = co.state_provider_from_chain(_transport=lambda u: xml,
                                         adoption_ledger=lp, strategy_ledger=sp)()
    assert s_yes["unresolved_gaps"] > s_no["unresolved_gaps"]
    assert s_yes["direction_convergence"] >= s_no["direction_convergence"]


def test_12_egress_allowlist_expanded():
    import egress_forager as ef
    assert ef.check_host("https://export.arxiv.org/api/query")["ef_code"] == ef._A["fetch_ok"]
    assert ef.check_host("https://arxiv.org/abs/2401.00001")["ef_code"] == ef._A["fetch_ok"]
    assert ef.check_host("https://api.crossref.org/works")["ef_code"] == ef._A["fetch_ok"]
    assert ef.check_host("https://api.semanticscholar.org/graph/v1/paper")["ef_code"] == ef._A["fetch_ok"]
    assert ef.check_host("https://huggingface.co/api/datasets")["ef_code"] == ef._A["host_denied"]
    assert ef.check_host("https://evil.example.com/x")["ef_code"] == ef._A["host_denied"]
    assert ef.check_host("https://export.arxiv.org.evil.com/x")["ef_code"] == ef._A["host_denied"]
    assert ef.check_host("not-a-url")["ef_code"] == ef._A["invalid"]


def test_13_focus_queries_four_domains():
    import egress_forager as ef
    assert ef.check_focus("ai")["query"] == "cat:cs.AI"
    assert ef.check_focus("frontier_tech")["query"] == "cat:cs.RO"
    assert ef.check_focus("financial_engineering")["query"] == "cat:q-fin.CP"
    assert ef.check_focus("software_engineering")["query"] == "cat:cs.SE"
    assert ef.check_focus("evil")["ef_code"] == ef._A["invalid"]
    assert ef.check_focus("ai", query=1)["ef_code"] == ef._A["invalid"]
    assert "cat:cs.AI" in ef.DEFAULT_FOCUS_QUERY
    assert "q-fin" in ef.DEFAULT_FOCUS_QUERY


def test_14_chain_default_query_is_focused():
    import chain_orchestrator as co
    assert "cat:cs.AI" in co._default_query()
    assert "q-fin" in co._default_query()


def test_15_probe_selfcheck_live():
    import adoption_chain_probe as p
    d = p.selfcheck()
    assert d["flag"] == "ADP_SCORED"
    assert d["passed"] == d["n"] == 9
    live = p.live_shots()
    assert live["flag"] == "ADP_LIVE_GREEN"
    assert all(live["shots"].values())


def test_16_probe_negative_a7_sha_drift():
    import adoption_chain_probe as p
    assert p.check_a7_integrity("n", expect_sha8="deadbeef")["adp_code"] == p._A["gap"]
    assert p.audit("n2", expect_a7_sha8="deadbeef")["ok"] is False
    assert p.check_a7_integrity("n3", expect_sha8=1)["adp_code"] == p._A["invalid"]


def test_17_six_fields_all_new_modules():
    import adoption_engine as ae
    import adoption_chain_probe as p
    for mod in (ae, p):
        assert mod._boundary_fields() == BOUNDARY


def test_18_selfcheck_counts_preserved():
    import egress_forager as ef
    import improvement_engine as mie
    import chain_orchestrator as co
    import perpetual_daemon as pad
    assert (ef.selfcheck()["flag"], ef.selfcheck()["n"]) == ("EF_SCORED", 12)
    assert (mie.selfcheck()["flag"], mie.selfcheck()["n"]) == ("MIE_SCORED", 11)
    assert (co.selfcheck()["flag"], co.selfcheck()["n"]) == ("CO_SCORED", 8)
    assert (pad.selfcheck()["flag"], pad.selfcheck()["n"]) == ("PAD_SCORED", 17)


def test_19_lazy_and_blindspots_unchanged():
    import svagent
    assert len(svagent._LAZY) == 279
    assert "adoption_chain_probe" not in svagent._LAZY
    assert "adoption_engine" not in svagent._LAZY


def test_20_supervisor_config_no_secret_and_chain_provider():
    import re
    ec = open(os.path.join(ROOT, "daemon/ecosystem.config.js")).read()
    sv = open(os.path.join(ROOT, "daemon/perpetual-daemon.service")).read()
    assert "--provider chain" in ec and "--provider chain" in sv
    assert "ghp_" not in ec and "sk-" not in ec
    assert "ghp_" not in sv and "sk-" not in sv
    assert "env: {}" in ec
    assert re.search(r"Environment=\s*$", sv, re.M)


def test_21_no_token_literal_in_new_modules():
    import adoption_engine as ae
    import adoption_chain_probe as p
    for mod in (ae, p):
        src = inspect.getsource(mod)
        assert "ghp_" not in src and "sk-or-v1-" not in src
