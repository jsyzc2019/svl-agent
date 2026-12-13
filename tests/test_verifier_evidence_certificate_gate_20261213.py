"""§4S644 EVC 从分数到可审计证据证书判据守卫测试（2026-12-13）。

覆盖：D1-D5 正反例/三态/优先级；证书执行器 build_certificate(PASS/ABSTAIN/FAIL)/
不改入参/bad input + rank_certificates lexicographic + executor_to_evidence + adjudicate
端到端；prereg/sources SHA 锁定零改；15 逐字锚点双份全命中；selfcheck/live；
冻结面/六字段/自封边界/无 live_regression(AST)/无网络spawn。
"""
import ast
import hashlib
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent.verifier_evidence_certificate_gate as g

A = g._A
SIX = g.SIX_FIELDS
BASE = ROOT / "audit_verifier_evidence_certificate_20261213"


def _norm(p):
    return re.sub(r"\s+", " ", Path(p).read_text(encoding="utf-8"))


def _html_norm(p):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", Path(p).read_text(encoding="utf-8")))


# -------------------------------------------------------------- D1 证书优于标量
def test_d1_positive():
    assert g.check_d1(g._pos_d1())["code"] == A["ok"]


@pytest.mark.parametrize("basis,code", [
    ("SCORE_ONLY", A["d1_score_only"]),
    ("TEXT_FEEDBACK_ONLY", A["d1_text_only"]),
])
def test_d1_red(basis, code):
    assert g.check_d1({**g._pos_d1(), "evidence_basis": basis})["code"] == code


@pytest.mark.parametrize("field", ["auditable_evidence", "provenance_present"])
def test_d1_missing_evidence_red(field):
    b = g._pos_d1(); b[field] = False
    assert g.check_d1(b)["code"] == A["d1_score_only"]


@pytest.mark.parametrize("val", [1, "True", None])
def test_d1_tri_invalid(val):
    assert g.check_d1({"evidence_basis": "CERTIFICATE", "auditable_evidence": val})["code"] == A["invalid"]


# -------------------------------------------------------------- D2 verdict-blind
def test_d2_positive():
    assert g.check_d2(g._pos_d2())["code"] == A["ok"]


@pytest.mark.parametrize("dag,code", [
    ("VERDICT_FIRST", A["d2_verdict_first"]),
    ("UNBOUND_LEDGER", A["d2_unbound"]),
])
def test_d2_red(dag, code):
    assert g.check_d2({**g._pos_d2(), "claim_dag": dag})["code"] == code


def test_d2_flags_false():
    b = g._pos_d2(); b["extracted_before_verdict"] = False
    assert g.check_d2(b)["code"] == A["d2_verdict_first"]
    b = g._pos_d2(); b["digest_bound_ledger"] = False
    assert g.check_d2(b)["code"] == A["d2_unbound"]


# -------------------------------------------------------------- D3 独立合约+obligation
def test_d3_positive():
    assert g.check_d3(g._pos_d3())["code"] == A["ok"]


@pytest.mark.parametrize("ct,code", [
    ("DERIVED_FROM_CANDIDATE", A["d3_derived"]),
    ("NO_OBLIGATIONS", A["d3_no_obligations"]),
])
def test_d3_red(ct, code):
    assert g.check_d3({**g._pos_d3(), "contract": ct})["code"] == code


def test_d3_flags_false():
    b = g._pos_d3(); b["compiled_independently"] = False
    assert g.check_d3(b)["code"] == A["d3_derived"]
    b = g._pos_d3(); b["checkable_obligations"] = False
    assert g.check_d3(b)["code"] == A["d3_no_obligations"]


# -------------------------------------------------------------- D4 角色分离
def test_d4_positive():
    assert g.check_d4(g._pos_d4())["code"] == A["ok"]


@pytest.mark.parametrize("ro,code", [
    ("ROLE_CONFLATED", A["d4_role_conflated"]),
    ("AUDIT_SKIPPED", A["d4_audit_skipped"]),
])
def test_d4_red(ro, code):
    assert g.check_d4({**g._pos_d4(), "roles": ro})["code"] == code


def test_d4_flags_false():
    b = g._pos_d4(); b["proposal_execution_audit_separated"] = False
    assert g.check_d4(b)["code"] == A["d4_role_conflated"]
    b = g._pos_d4(); b["lexicographic_verdict_coverage"] = False
    assert g.check_d4(b)["code"] == A["d4_audit_skipped"]


# -------------------------------------------------------------- D5 abstain+边界
def test_d5_positive():
    assert g.check_d5(g._pos_d5())["code"] == A["ok"]


def test_d5_conflation_red():
    assert g.check_d5({"scope": "REAL_CAPABILITY_CLAIM", "abstains_when_unestablished": True,
                       "not_self_declared_green": True})["code"] == A["d5_conflation"]
    b = g._pos_d5(); b["abstains_when_unestablished"] = False
    assert g.check_d5(b)["code"] == A["d5_conflation"]


# -------------------------------------------------------------- audit 首红优先级
def test_audit_all_green():
    res = g.audit(SIX, g.check_d1(g._pos_d1()), g.check_d2(g._pos_d2()), g.check_d3(g._pos_d3()),
                  g.check_d4(g._pos_d4()), g.check_d5(g._pos_d5()))
    assert res["first_red"] == "NONE" and res["verdict"] == "GAP_INCONCLUSIVE"


def test_audit_first_red_is_d1():
    bad1 = {**g._pos_d1(), "evidence_basis": "SCORE_ONLY"}
    bad2 = {**g._pos_d2(), "claim_dag": "VERDICT_FIRST"}
    res = g.audit(SIX, g.check_d1(bad1), g.check_d2(bad2), g.check_d3(g._pos_d3()),
                  g.check_d4(g._pos_d4()), g.check_d5(g._pos_d5()))
    assert res["first_red"] == A["d1_score_only"]


def test_audit_invalid_six():
    res = g.audit({}, g.check_d1(g._pos_d1()), g.check_d2(g._pos_d2()), g.check_d3(g._pos_d3()),
                  g.check_d4(g._pos_d4()), g.check_d5(g._pos_d5()))
    assert res["first_red"] == "SIX_FIELDS_INVALID"


def test_six_fields_fixed_bool():
    assert all(v is True or v is False for v in SIX.values())
    assert SIX["verdict_unchanged"] is True and SIX["never_self_declare_L5"] is True


# -------------------------------------------------------------- 执行器
def _claims_all():
    return [
        {"id": "c1", "obligation": "check_endpoint", "evidence": True, "provenance": "digest#a"},
        {"id": "c2", "obligation": "check_auth", "evidence": True, "provenance": "digest#b"},
    ]


def test_build_certificate_pass():
    claims = _claims_all()
    snap = [dict(c) for c in claims]
    r = g.build_certificate(claims, "ledger-abc", {"t1": True, "t2": True})
    assert claims == snap  # 不改入参
    assert r["valid"] and r["verdict"] == "PASS" and abs(r["coverage"] - 1.0) < 1e-9


def test_build_certificate_abstain_on_unestablished():
    partial = [dict(_claims_all()[0]),
               {"id": "c3", "obligation": "check_x", "evidence": False, "provenance": ""}]
    r = g.build_certificate(partial, "ledger-abc", {"t1": True})
    assert r["verdict"] == "ABSTAIN" and abs(r["coverage"] - 0.5) < 1e-9


def test_build_certificate_fail_on_contract():
    r = g.build_certificate(_claims_all(), "ledger-abc", {"t1": True, "t2": False})
    assert r["verdict"] == "FAIL"


@pytest.mark.parametrize("claims,digest,checks", [
    (None, "d", {}),
    ([], "d", {}),
    (["x"], "d", {}),
    (_claims_all(), "", {}),
    (_claims_all(), "d", None),
])
def test_build_certificate_bad_input(claims, digest, checks):
    assert g.build_certificate(claims, digest, checks)["valid"] is False


def test_rank_certificates_lexicographic():
    p = g.build_certificate(_claims_all(), "d", {"t1": True})
    f = g.build_certificate(_claims_all(), "d", {"t1": False})
    a = g.build_certificate([{"id": "x", "obligation": "o", "evidence": False, "provenance": ""}], "d", {"t1": True})
    rank = g.rank_certificates([a, f, p])
    assert rank["valid"] and rank["top_verdict"] == "PASS"


def test_rank_certificates_bad_input():
    assert g.rank_certificates(None)["valid"] is False
    assert g.rank_certificates([{"valid": False}])["valid"] is False


def test_executor_to_evidence_and_adjudicate():
    cert = g.build_certificate(_claims_all(), "d", {"t1": True})
    ev = g.executor_to_evidence(cert)
    assert ev["d1_trust"] is True and ev["verdict"] == "PASS"
    full = {"d1": ev["d1"], "d2": g._pos_d2(), "d3": ev["d3"], "d4": g._pos_d4(), "d5": ev["d5"]}
    assert g.adjudicate(full)["first_red"] == "NONE"


def test_executor_to_evidence_bad_input():
    ev = g.executor_to_evidence({"valid": False})
    assert ev["d1_trust"] is False


def test_adjudicate_end_to_end_red():
    res = g.adjudicate({"d1": g._pos_d1(), "d2": g._pos_d2(), "d3": g._pos_d3(),
                        "d4": {**g._pos_d4(), "roles": "ROLE_CONFLATED"}, "d5": g._pos_d5()})
    assert res["first_red"] == A["d4_role_conflated"]


def test_adjudicate_bad_input():
    assert g.adjudicate(None)["first_red"] == "D1_INVALID_INPUT"


# -------------------------------------------------------------- prereg/sources 锁定
def test_prereg_sources_locked_zero_change():
    prereg = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert prereg["locked_at"] == "before_code"
    assert prereg["locked_sources_sha256"] == hashlib.sha256(
        (BASE / "sources.json").read_bytes()).hexdigest()
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    src = sources["primary_source"]
    assert hashlib.sha256((ROOT / src["local_file"]).read_bytes()).hexdigest() == src["sha256"]
    assert hashlib.sha256((ROOT / sources["user_prompt_verbatim"]["file"]).read_bytes()).hexdigest() \
        == sources["user_prompt_verbatim"]["sha256"]


def test_verbatim_anchors_all_hit_both_forms():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    assert len(sources["verbatim_anchors"]) == 15
    text = _norm(ROOT / sources["primary_source"]["local_text"])
    html = _html_norm(ROOT / sources["primary_source"]["local_file"])
    for a in sources["verbatim_anchors"]:
        assert a in text or a in html, a[:70]


# -------------------------------------------------------------- selfcheck/live/纪律
def test_selfcheck_and_live_green():
    sc, lv = g.selfcheck(), g.live()
    assert sc["clean"] is True and sc["shots"] == 26 and sc["flag"] == A["flag"]
    assert lv["clean"] is True and lv["shots"] == 6 and lv["flag"] == A["flag"]
    assert lv["first_red"] == "NONE"


def test_no_live_regression_no_lazy():
    src = (ROOT / "svagent" / "verifier_evidence_certificate_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    funcs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in funcs
    assert "_LAZY" not in funcs


def test_no_network_no_spawn():
    src = (ROOT / "svagent" / "verifier_evidence_certificate_gate.py").read_text(encoding="utf-8")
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
