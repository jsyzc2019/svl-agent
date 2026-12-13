"""§4S642 TVS 时序有效性与确定性 Supersession 判据守卫测试（2026-12-13）。

覆盖：D1-D5 正反例/越界/三态/优先级；写路径执行器三分支/as-of查询/双时态retired-not-deleted/
不改入参/bad input；executor→evidence→adjudicate 端到端；prereg/sources SHA 锁定零改；
16 逐字锚点全命中；冻结面/六字段/自封边界/无 live_regression(AST)/无网络spawn。
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent.temporal_validity_supersession_gate as g

A = g._A
SIX = g.SIX_FIELDS
BASE = ROOT / "audit_temporal_validity_memory_20261213"


# -------------------------------------------------------------- D1 确定性 supersession
def test_d1_positive():
    assert g.check_d1(g._pos_d1())["code"] == A["ok"]


def test_d1_duplicate_positive():
    ev = {"write_decision": "DUPLICATE", "key_order_driven": True,
          "same_key": True, "different_object": False, "did_supersede": False}
    assert g.check_d1(ev)["code"] == A["ok"]


def test_d1_novel_positive():
    assert g.check_d1({"write_decision": "NOVEL", "key_order_driven": True})["code"] == A["ok"]


@pytest.mark.parametrize("dec,code", [
    ("SIMILARITY_JUDGE", A["d1_sim"]),
    ("LLM_JUDGE", A["d1_llm"]),
])
def test_d1_judge_red(dec, code):
    assert g.check_d1({**g._pos_d1(), "write_decision": dec})["code"] == code


def test_d1_same_key_no_supersede_red():
    assert g.check_d1({**g._pos_d1(), "did_supersede": False})["code"] == A["d1_nosuper"]


def test_d1_no_key_order_red():
    assert g.check_d1({**g._pos_d1(), "key_order_driven": False})["code"] == A["d1_sim"]


@pytest.mark.parametrize("val", [1, 0, "True", None])
def test_d1_bad_tri_invalid(val):
    assert g.check_d1({**g._pos_d1(), "did_supersede": val})["code"] == A["invalid"]


def test_d1_oos_and_bad_input():
    assert g.check_d1({**g._pos_d1(), "write_decision": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d1(None)["code"] == A["invalid"]
    assert g.check_d1([])["code"] == A["invalid"]


# -------------------------------------------------------------- D2 双时态 retired-not-deleted
def test_d2_positive():
    assert g.check_d2(g._pos_d2())["code"] == A["ok"]


@pytest.mark.parametrize("led,code", [
    ("DELETED", A["d2_deleted"]),
    ("ACTIVE_STALE", A["d2_active_stale"]),
    ("MISSING_FIELDS", A["d2_missing"]),
])
def test_d2_wrong_ledger_red(led, code):
    assert g.check_d2({"ledger": led})["code"] == code


@pytest.mark.parametrize("field", ["valid_from_present", "valid_to_present", "superseded_by_present"])
def test_d2_missing_field_red(field):
    assert g.check_d2({**g._pos_d2(), field: False})["code"] == A["d2_missing"]


def test_d2_active_stale_flag_red():
    assert g.check_d2({**g._pos_d2(), "active_only_valid": False})["code"] == A["d2_active_stale"]


def test_d2_no_asof_red():
    assert g.check_d2({**g._pos_d2(), "asof_available": False})["code"] == A["d2_missing"]


@pytest.mark.parametrize("val", [1, "False", None])
def test_d2_bad_tri_invalid(val):
    assert g.check_d2({**g._pos_d2(), "asof_available": val})["code"] == A["invalid"]


def test_d2_oos_and_bad_input():
    assert g.check_d2({**g._pos_d2(), "ledger": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d2([])["code"] == A["invalid"]


# -------------------------------------------------------------- D3 retain-then-supersede
def test_d3_positive():
    assert g.check_d3(g._pos_d3())["code"] == A["ok"]


@pytest.mark.parametrize("grow,code", [
    ("LOSSY_MERGE", A["d3_lossy"]),
    ("SUPERSEDE_ALL", A["d3_superall"]),
])
def test_d3_wrong_growth_red(grow, code):
    assert g.check_d3({"growth": grow})["code"] == code


def test_d3_no_retain_red():
    assert g.check_d3({**g._pos_d3(), "noncontradictory_retained": False})["code"] == A["d3_lossy"]


def test_d3_not_only_contradiction_red():
    assert g.check_d3({**g._pos_d3(), "supersede_only_contradiction": False})["code"] == A["d3_superall"]


@pytest.mark.parametrize("val", [1, "True", None])
def test_d3_bad_tri_invalid(val):
    assert g.check_d3({**g._pos_d3(), "noncontradictory_retained": val})["code"] == A["invalid"]


def test_d3_oos_and_bad_input():
    assert g.check_d3({**g._pos_d3(), "growth": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d3("x")["code"] == A["invalid"]


# -------------------------------------------------------------- D4 marker-free 证据边界
def test_d4_positive():
    assert g.check_d4(g._pos_d4())["code"] == A["ok"]


@pytest.mark.parametrize("curr,code", [
    ("TEXTUAL_MARKER", A["d4_marker"]),
    ("TOY_NUMBER_AS_CAPABILITY", A["d4_toy"]),
])
def test_d4_wrong_currency_red(curr, code):
    assert g.check_d4({"currency": curr})["code"] == code


def test_d4_not_marker_free_red():
    assert g.check_d4({**g._pos_d4(), "marker_free": False})["code"] == A["d4_marker"]


@pytest.mark.parametrize("val", [1, "False", None])
def test_d4_bad_tri_invalid(val):
    assert g.check_d4({**g._pos_d4(), "marker_free": val})["code"] == A["invalid"]


def test_d4_oos_and_bad_input():
    assert g.check_d4({**g._pos_d4(), "currency": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d4(None)["code"] == A["invalid"]


# -------------------------------------------------------------- D5 结构边界与不自证
def test_d5_positive():
    assert g.check_d5(g._pos_d5())["code"] == A["ok"]


def test_d5_real_capability_red():
    assert g.check_d5({**g._pos_d5(), "scope": "REAL_CAPABILITY_CLAIM"})["code"] == A["d5_conflation"]


def test_d5_selfgreen_red():
    assert g.check_d5({**g._pos_d5(), "not_self_declared_green": False})["code"] == A["d5_conflation"]


@pytest.mark.parametrize("val", [1, "True", None])
def test_d5_bad_tri_invalid(val):
    assert g.check_d5({**g._pos_d5(), "not_self_declared_green": val})["code"] == A["invalid"]


def test_d5_oos_and_bad_input():
    assert g.check_d5({**g._pos_d5(), "scope": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d5([])["code"] == A["invalid"]


# -------------------------------------------------------------- audit 短路与优先级
def test_audit_all_ok():
    r = g.audit(SIX, g.check_d1(g._pos_d1()), g.check_d2(g._pos_d2()), g.check_d3(g._pos_d3()),
                g.check_d4(g._pos_d4()), g.check_d5(g._pos_d5()))
    assert r["first_red"] == "NONE" and r["flag"] == A["flag"]
    assert r["verdict"] == "GAP_INCONCLUSIVE" and r["enters_verdict"] is False


def test_audit_short_circuit_priority():
    d1, d2, d3, d4, d5 = g._pos_d1(), g._pos_d2(), g._pos_d3(), g._pos_d4(), g._pos_d5()
    r = g.audit(SIX,
                g.check_d1({**d1, "write_decision": "LLM_JUDGE"}),
                g.check_d2({**d2, "ledger": "DELETED"}),
                g.check_d3({**d3, "growth": "LOSSY_MERGE"}),
                g.check_d4({**d4, "currency": "TEXTUAL_MARKER"}),
                g.check_d5({**d5, "scope": "REAL_CAPABILITY_CLAIM"}))
    assert r["first_red"] == A["d1_llm"]


def test_audit_six_fields_guard():
    d = [g.check_d1(g._pos_d1()), g.check_d2(g._pos_d2()), g.check_d3(g._pos_d3()),
         g.check_d4(g._pos_d4()), g.check_d5(g._pos_d5())]
    assert g.audit({}, *d)["first_red"] == "SIX_FIELDS_INVALID"
    assert g.audit({**SIX, "extra": True}, *d)["first_red"] == "SIX_FIELDS_INVALID"


def test_six_fields_constant():
    assert SIX == {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                   "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
    assert not g._six_ok({**SIX, "consumed": True})
    assert not g._six_ok({k: 1 for k in SIX})


# -------------------------------------------------------------- 写路径执行器
def _sample_facts():
    return [
        {"key": ["svc", "endpoint"], "object": "old", "order": 1},
        {"key": ["svc", "endpoint"], "object": "old", "order": 2},
        {"key": ["svc", "endpoint"], "object": "new", "order": 3},
        {"key": ["lang", "runtime"], "object": "py3", "order": 4},
    ]


def test_write_path_three_branches():
    r = g.apply_write_path(_sample_facts())
    assert [d["decision"] for d in r["decisions"]] == ["NOVEL", "DUPLICATE", "SUPERSEDE", "NOVEL"]


def test_write_path_active_only_current():
    r = g.apply_write_path(_sample_facts())
    assert len(r["active"]) == 2
    acts = {tuple(x["key"]): x["object"] for x in r["active"]}
    assert acts[("svc", "endpoint")] == "new"
    assert acts[("lang", "runtime")] == "py3"


def test_write_path_retired_not_deleted():
    r = g.apply_write_path(_sample_facts())
    old = [x for x in r["ledger"] if x["object"] == "old"]
    assert any(x["valid_to"] == 3 and x["superseded_by"] == 3 and x["active"] is False for x in old)


def test_write_path_does_not_mutate_input():
    facts = _sample_facts()
    snapshot = [dict(f) for f in facts]
    g.apply_write_path(facts)
    assert facts == snapshot


def test_write_path_order_independent_input():
    facts = _sample_facts()
    shuffled = [facts[2], facts[0], facts[3], facts[1]]
    r1 = g.apply_write_path(facts)
    r2 = g.apply_write_path(shuffled)
    assert [d["decision"] for d in r1["decisions"]] == [d["decision"] for d in r2["decisions"]]


@pytest.mark.parametrize("facts", [
    None, "x", [{"key": ["only"], "object": "x", "order": 1}],
    [{"key": ["a", "b"], "object": 1, "order": 1}],
    [{"key": ["a", "b"], "object": "x", "order": "1"}],
])
def test_write_path_bad_input(facts):
    assert g.apply_write_path(facts)["valid"] is False


def test_asof_query_recovers_history():
    r = g.apply_write_path(_sample_facts())
    at2 = {tuple(x["key"]): x["object"] for x in g.as_of_query(r, 2)}
    assert at2[("svc", "endpoint")] == "old"
    at3 = {tuple(x["key"]): x["object"] for x in g.as_of_query(r, 3)}
    assert at3[("svc", "endpoint")] == "new"


def test_asof_query_bad_input():
    assert g.as_of_query({"valid": False}, 1) == []
    assert g.as_of_query({"valid": True, "ledger": []}, "x") == []


def test_executor_to_evidence_maps_to_d1_d2():
    r = g.apply_write_path(_sample_facts())
    ev = g.executor_to_evidence(r)
    assert g.check_d1(ev["d1"])["code"] == A["ok"]
    assert g.check_d2(ev["d2"])["code"] == A["ok"]


def test_adjudicate_end_to_end_ok():
    res = g.adjudicate({"d1": g._pos_d1(), "d2": g._pos_d2(), "d3": g._pos_d3(),
                        "d4": g._pos_d4(), "d5": g._pos_d5()})
    assert res["first_red"] == "NONE" and res["verdict"] == "GAP_INCONCLUSIVE"
    assert all(v == A["ok"] for v in res["dims"].values())


def test_adjudicate_end_to_end_red():
    res = g.adjudicate({"d1": {**g._pos_d1(), "write_decision": "SIMILARITY_JUDGE"},
                        "d2": g._pos_d2(), "d3": g._pos_d3(), "d4": g._pos_d4(), "d5": g._pos_d5()})
    assert res["first_red"] == A["d1_sim"]


def test_adjudicate_bad_input():
    assert g.adjudicate(None)["first_red"] == "D1_INVALID_INPUT"


# -------------------------------------------------------------- prereg/sources 锁定
def test_prereg_sources_locked_zero_change():
    prereg = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert prereg["preregistered_before_code"] is True
    assert prereg["locked_sources_sha256"] == hashlib.sha256(
        (BASE / "sources.json").read_bytes()).hexdigest()
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    assert hashlib.sha256((ROOT / sources["primary_source"]["local_file"]).read_bytes()).hexdigest() \
        == sources["primary_source"]["sha256"]
    assert hashlib.sha256((ROOT / sources["user_prompt_verbatim"]["file"]).read_bytes()).hexdigest() \
        == sources["user_prompt_verbatim"]["sha256"]


def test_verbatim_anchors_all_hit():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    html = (ROOT / sources["primary_source"]["local_file"]).read_text(encoding="utf-8")
    assert len(sources["verbatim_anchors"]) == 16
    for a in sources["verbatim_anchors"]:
        assert a in html, a[:70]


# -------------------------------------------------------------- selfcheck/live/纪律
def test_selfcheck_and_live_green():
    sc, lv = g.selfcheck(), g.live()
    assert sc["clean"] is True and sc["flag"] == A["flag"]
    assert lv["clean"] is True and lv["flag"] == A["flag"]
    assert lv["first_red"] == "NONE" and lv["evidence_scope"] == "STRUCTURAL_ONLY"


def test_no_live_regression_no_lazy():
    src = (ROOT / "svagent" / "temporal_validity_supersession_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    funcs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in funcs
    assert "_LAZY" not in funcs


def test_no_network_no_spawn():
    src = (ROOT / "svagent" / "temporal_validity_supersession_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            assert all(a.name.split(".")[0] not in {"requests", "urllib", "socket", "subprocess"}
                       for a in n.names)
        if isinstance(n, ast.ImportFrom) and n.module:
            assert n.module.split(".")[0] not in {"requests", "urllib", "socket", "subprocess"}
    assert "subprocess" not in src and "os.system" not in src and "Popen" not in src


def test_frozen_face_untouched():
    frozen = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in frozen.items():
        h = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        assert h.startswith(prefix), (rel, h[:8])
