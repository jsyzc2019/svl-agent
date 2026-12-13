"""§4S643 CRH Conformal 风险控制声明保证范围诚实性判据守卫测试（2026-12-13）。

覆盖：D1-D5 正反例/scope三轴偏序越界/三态/优先级；scope格执行器三轴/单轴越界/不改入参/
executor→evidence→adjudicate端到端；prereg/sources SHA锁定零改；15逐字锚点双份全命中；
冻结面/六字段/自封边界/无live_regression(AST)/无网络spawn。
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

import svagent.conformal_risk_honesty_gate as g

A = g._A
SIX = g.SIX_FIELDS
BASE = ROOT / "audit_conformal_risk_honesty_20261213"
WEAK = {"population": "marginal", "sample": "asymptotic", "certification": "empirical"}
STRONG = {"population": "group_conditional", "sample": "finite_sample_high_probability", "certification": "certified"}


def _norm(p):
    return re.sub(r"\s+", " ", Path(p).read_text(encoding="utf-8"))


def _html_norm(p):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", Path(p).read_text(encoding="utf-8")))


# -------------------------------------------------------------- D1 保证范围声明诚实
def test_d1_positive():
    assert g.check_d1(g._pos_d1())["code"] == A["ok"]


@pytest.mark.parametrize("axis,val", [
    ("population", "group_conditional"),
    ("sample", "finite_sample_high_probability"),
    ("certification", "certified"),
])
def test_d1_overclaim_each_axis(axis, val):
    b = g._pos_d1()
    b["claimed_scope"][axis] = val
    assert g.check_d1(b)["code"] == A["d1_overclaim"]


def test_d1_equal_scope_ok():
    b = g._pos_d1()
    b["claimed_scope"] = dict(STRONG)
    b["evidence_scope"] = dict(STRONG)
    b["scope_honest"] = True
    assert g.check_d1(b)["code"] == A["ok"]


def test_d1_evidence_stronger_than_claim_ok():
    # 声明弱于证据：允许（不越界）
    b = g._pos_d1()
    b["claimed_scope"] = dict(WEAK)
    b["evidence_scope"] = dict(STRONG)
    assert g.check_d1(b)["code"] == A["ok"]


@pytest.mark.parametrize("val", [1, 0, "True", None])
def test_d1_tri_rejects_nonbool(val):
    b = g._pos_d1(); b["scope_honest"] = val
    assert g.check_d1(b)["code"] == A["invalid"]


def test_d1_scope_honest_false_overclaim():
    b = g._pos_d1(); b["scope_honest"] = False
    assert g.check_d1(b)["code"] == A["d1_overclaim"]


def test_d1_bad_scope_invalid():
    b = g._pos_d1(); b["claimed_scope"] = {"population": "bogus"}
    assert g.check_d1(b)["code"] == A["invalid"]
    assert g.check_d1(None)["code"] == A["invalid"]


# -------------------------------------------------------------- assess_scope_claim 纯函数
def test_assess_scope_claim_match():
    r = g.assess_scope_claim(dict(WEAK), dict(WEAK))
    assert r["valid"] is True and r["overclaim"] is False and r["axes_overclaimed"] == []


def test_assess_scope_claim_all_three_over():
    r = g.assess_scope_claim(dict(STRONG), dict(WEAK))
    assert r["overclaim"] is True
    assert r["axes_overclaimed"] == ["population", "sample", "certification"]


def test_assess_scope_claim_bad_input():
    assert g.assess_scope_claim(None, dict(WEAK))["valid"] is False
    assert g.assess_scope_claim(dict(WEAK), {"sample": "bogus"})["valid"] is False


def test_partial_order_monotonic():
    # 三轴秩递增：marginal<group_conditional 等
    assert g._POP_RANK["marginal"] < g._POP_RANK["group_conditional"]
    assert g._SAMPLE_RANK["asymptotic"] < g._SAMPLE_RANK["finite_sample_high_probability"]
    assert g._CERT_RANK["empirical"] < g._CERT_RANK["certified"]


# -------------------------------------------------------------- D2 分组异质性
def test_d2_positive():
    assert g.check_d2(g._pos_d2())["code"] == A["ok"]


@pytest.mark.parametrize("gc,code", [
    ("MARGINAL_ONLY", A["d2_marginal_only"]),
    ("SUBGROUP_OVEREXPOSED", A["d2_overexposed"]),
])
def test_d2_red(gc, code):
    assert g.check_d2({**g._pos_d2(), "group_check": gc})["code"] == code


def test_d2_pg_flags_false():
    b = g._pos_d2(); b["per_group_checked"] = False
    assert g.check_d2(b)["code"] == A["d2_overexposed"]
    b = g._pos_d2(); b["no_subgroup_over_budget"] = False
    assert g.check_d2(b)["code"] == A["d2_overexposed"]


@pytest.mark.parametrize("val", [1, "False", None])
def test_d2_tri_invalid(val):
    b = g._pos_d2(); b["per_group_checked"] = val
    assert g.check_d2(b)["code"] == A["invalid"]


# -------------------------------------------------------------- D3 leaf-first + fallback
def test_d3_positive():
    assert g.check_d3(g._pos_d3())["code"] == A["ok"]


@pytest.mark.parametrize("tp,code", [
    ("COARSE_ONLY", A["d3_coarse_only"]),
    ("LEAF_NO_FALLBACK", A["d3_no_fallback"]),
])
def test_d3_red(tp, code):
    assert g.check_d3({**g._pos_d3(), "threshold_policy": tp})["code"] == code


def test_d3_flags_false():
    b = g._pos_d3(); b["leaf_first"] = False
    assert g.check_d3(b)["code"] == A["d3_no_fallback"]
    b = g._pos_d3(); b["fallback_on_uncertified"] = False
    assert g.check_d3(b)["code"] == A["d3_no_fallback"]


# -------------------------------------------------------------- D4 弃权降级诚实
def test_d4_positive():
    assert g.check_d4(g._pos_d4())["code"] == A["ok"]
    assert g.check_d4({"abstention": "ABSTAIN_ON_UNCERTIFIED", "can_abstain": True})["code"] == A["ok"]


def test_d4_force_predicate_red():
    assert g.check_d4({"abstention": "FORCE_PREDICT"})["code"] == A["d4_force"]


def test_d4_cant_abstain_red():
    assert g.check_d4({"abstention": "CALIBRATION_DRIVEN_ABSTAIN", "can_abstain": False})["code"] == A["d4_force"]


@pytest.mark.parametrize("val", [1, "True", None])
def test_d4_tri_invalid(val):
    assert g.check_d4({"abstention": "CALIBRATION_DRIVEN_ABSTAIN", "can_abstain": val})["code"] == A["invalid"]


# -------------------------------------------------------------- D5 结构边界
def test_d5_positive():
    assert g.check_d5(g._pos_d5())["code"] == A["ok"]


def test_d5_capability_conflation_red():
    assert g.check_d5({"scope": "REAL_CAPABILITY_CLAIM", "not_self_declared_green": True})["code"] == A["d5_conflation"]
    b = g._pos_d5(); b["not_self_declared_green"] = False
    assert g.check_d5(b)["code"] == A["d5_conflation"]


# -------------------------------------------------------------- audit 首红优先级
def test_audit_all_green():
    res = g.audit(SIX, g.check_d1(g._pos_d1()), g.check_d2(g._pos_d2()), g.check_d3(g._pos_d3()),
                  g.check_d4(g._pos_d4()), g.check_d5(g._pos_d5()))
    assert res["first_red"] == "NONE" and res["verdict"] == "GAP_INCONCLUSIVE"


def test_audit_first_red_is_d1():
    bad1 = g._pos_d1(); bad1["claimed_scope"]["certification"] = "certified"
    bad2 = {**g._pos_d2(), "group_check": "MARGINAL_ONLY"}
    res = g.audit(SIX, g.check_d1(bad1), g.check_d2(bad2), g.check_d3(g._pos_d3()),
                  g.check_d4(g._pos_d4()), g.check_d5(g._pos_d5()))
    assert res["first_red"] == A["d1_overclaim"]


def test_audit_invalid_six():
    res = g.audit({}, g.check_d1(g._pos_d1()), g.check_d2(g._pos_d2()), g.check_d3(g._pos_d3()),
                  g.check_d4(g._pos_d4()), g.check_d5(g._pos_d5()))
    assert res["first_red"] == "SIX_FIELDS_INVALID"


def test_six_fields_fixed_bool():
    assert all(v is True or v is False for v in SIX.values())
    assert SIX["verdict_unchanged"] is True and SIX["never_self_declare_L5"] is True


# -------------------------------------------------------------- 执行器
def test_evaluate_scope_stack_clean():
    claims = [{"claimed_scope": dict(WEAK), "evidence_scope": dict(WEAK)},
              {"claimed_scope": dict(STRONG), "evidence_scope": dict(STRONG)}]
    r = g.evaluate_scope_stack(claims)
    assert r["valid"] is True and r["total"] == 2 and r["overclaim_count"] == 0


def test_evaluate_scope_stack_overclaim_and_axes():
    claims = [{"claimed_scope": dict(WEAK), "evidence_scope": dict(WEAK)},
              {"claimed_scope": dict(STRONG), "evidence_scope": dict(WEAK)}]
    snapshot = json.loads(json.dumps(claims))
    r = g.evaluate_scope_stack(claims)
    assert claims == snapshot  # 不改入参
    assert r["overclaim_count"] == 1
    assert r["overclaim_axes"] == ["certification", "population", "sample"]


def test_evaluate_scope_stack_single_axis():
    one = {"claimed_scope": {"population": "marginal", "sample": "finite_sample_high_probability",
                             "certification": "empirical"}, "evidence_scope": dict(WEAK)}
    r = g.evaluate_scope_stack([one])
    assert r["overclaim_axes"] == ["sample"]


def test_evaluate_scope_stack_bad_input():
    assert g.evaluate_scope_stack(None)["valid"] is False
    assert g.evaluate_scope_stack(["x"])["valid"] is False
    assert g.evaluate_scope_stack([{"claimed_scope": {"population": "bogus"}}])["valid"] is False


def test_executor_to_evidence_trust_flag():
    bad = g.evaluate_scope_stack([{"claimed_scope": dict(STRONG), "evidence_scope": dict(WEAK)}])
    assert g.executor_to_evidence(bad)["d1_trust"] is False
    clean = g.evaluate_scope_stack([{"claimed_scope": dict(WEAK), "evidence_scope": dict(WEAK)}])
    assert g.executor_to_evidence(clean)["d1_trust"] is True


def test_adjudicate_end_to_end_ok():
    res = g.adjudicate({"d1": g._pos_d1(), "d2": g._pos_d2(), "d3": g._pos_d3(),
                        "d4": g._pos_d4(), "d5": g._pos_d5()})
    assert res["first_red"] == "NONE" and res["verdict"] == "GAP_INCONCLUSIVE"
    assert all(v == A["ok"] for v in res["dims"].values())


def test_adjudicate_end_to_end_red():
    b = g._pos_d1(); b["claimed_scope"]["sample"] = "finite_sample_high_probability"
    res = g.adjudicate({"d1": b, "d2": g._pos_d2(), "d3": g._pos_d3(),
                        "d4": g._pos_d4(), "d5": g._pos_d5()})
    assert res["first_red"] == A["d1_overclaim"]


def test_adjudicate_bad_input():
    assert g.adjudicate(None)["first_red"] == "D1_INVALID_INPUT"


# -------------------------------------------------------------- prereg/sources 锁定
def test_prereg_sources_locked_zero_change():
    prereg = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))
    assert prereg["locked_at"] == "before_code"
    assert prereg["locked_sources_sha256"] == hashlib.sha256(
        (BASE / "sources.json").read_bytes()).hexdigest()
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    for src in sources["primary_sources"]:
        assert hashlib.sha256((ROOT / src["local_file"]).read_bytes()).hexdigest() == src["sha256"]
    assert hashlib.sha256((ROOT / sources["user_prompt_verbatim"]["file"]).read_bytes()).hexdigest() \
        == sources["user_prompt_verbatim"]["sha256"]


def test_verbatim_anchors_all_hit_both_forms():
    sources = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    assert len(sources["verbatim_anchors"]) == 15
    texts = [_norm(ROOT / s["local_text"]) for s in sources["primary_sources"]]
    htmls = [_html_norm(ROOT / s["local_file"]) for s in sources["primary_sources"]]
    for a in sources["verbatim_anchors"]:
        assert any(a in t for t in texts), ("text MISS", a)
        assert any(a in h for h in htmls), ("html MISS", a)


# -------------------------------------------------------------- selfcheck/live/纪律
def test_selfcheck_and_live_green():
    sc, lv = g.selfcheck(), g.live()
    assert sc["clean"] is True and sc["shots"] == 27 and sc["flag"] == A["flag"]
    assert lv["clean"] is True and lv["shots"] == 6 and lv["flag"] == A["flag"]
    assert lv["first_red"] == "NONE"


def test_live_scenarios_exact():
    lv = g.live()
    assert set(lv["detail"]) == {"all_honest", "scope_overclaim", "marginal_masks_group",
                                  "no_fallback", "force_predict", "capability_conflation"}
    assert all(lv["detail"].values())


def test_no_live_regression_no_lazy():
    src = (ROOT / "svagent" / "conformal_risk_honesty_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    funcs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in funcs
    assert "_LAZY" not in funcs


def test_no_network_no_spawn():
    src = (ROOT / "svagent" / "conformal_risk_honesty_gate.py").read_text(encoding="utf-8")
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
