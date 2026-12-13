"""§4S641 CFR 跨功能系统级可靠性治理判据守卫测试（2026-12-13）。

覆盖：D1-D5 正反例/越界/三态/优先级；传播执行器逐边追踪/隔离/非法origin/不改入参/
executor→evidence→adjudicate 端到端；prereg/sources SHA 锁定零改；18 逐字锚点全命中；
冻结面/六字段/自封边界/无 live_regression(AST)/无网络spawn。
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent.cross_functional_reliability_gate as g

A = g._A
SIX = g.SIX_FIELDS
BASE = ROOT / "audit_org_intel_survey_20261213"


# -------------------------------------------------------------- D1 局部≠全局
def test_d1_positive():
    assert g.check_d1(g._pos_d1())["code"] == A["ok"]


def test_d1_structural_boundary_ok():
    # STRUCTURAL_ONLY 明示不外推能力，视为合规结构映射
    assert g.check_d1({"scope_claim": "STRUCTURAL_ONLY"})["code"] == A["ok"]


def test_d1_local_only_red():
    assert g.check_d1({"scope_claim": "LOCAL_ONLY", "cross_functional_check_present": True})["code"] == A["d1_local"]


def test_d1_no_crosscheck_red():
    assert g.check_d1({**g._pos_d1(), "cross_functional_check_present": False})["code"] == A["d1_local"]


@pytest.mark.parametrize("val", [1, 0, "True", None])
def test_d1_bad_tri_invalid(val):
    assert g.check_d1({**g._pos_d1(), "cross_functional_check_present": val})["code"] == A["invalid"]


def test_d1_oos_and_bad_input():
    assert g.check_d1({**g._pos_d1(), "scope_claim": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d1(None)["code"] == A["invalid"]
    assert g.check_d1([])["code"] == A["invalid"]


# -------------------------------------------------------------- D2 跨功能传播
@pytest.mark.parametrize("prop", ["TRACED_CONTAINED", "TRACED_PROPAGATED"])
def test_d2_positive(prop):
    ev = {"propagation": prop, "downstream_traced": True, "containment_evidence": True}
    assert g.check_d2(ev)["code"] == A["ok"]


def test_d2_untraced_red():
    assert g.check_d2({"propagation": "UNTRACED", "downstream_traced": True})["code"] == A["d2_untraced"]


def test_d2_unconditional_contained_red():
    assert g.check_d2({"propagation": "UNCONDITIONAL_CONTAINED", "downstream_traced": True})["code"] == A["d2_uncond"]


def test_d2_no_trace_red():
    assert g.check_d2({**g._pos_d2(), "downstream_traced": False})["code"] == A["d2_untraced"]


def test_d2_contained_no_evidence_red():
    assert g.check_d2({**g._pos_d2(), "containment_evidence": False})["code"] == A["d2_uncond"]


@pytest.mark.parametrize("val", [1, "False", None])
def test_d2_bad_tri_invalid(val):
    assert g.check_d2({**g._pos_d2(), "downstream_traced": val})["code"] == A["invalid"]


def test_d2_oos_and_bad_input():
    assert g.check_d2({**g._pos_d2(), "propagation": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d2([])["code"] == A["invalid"]


# -------------------------------------------------------------- D3 有效转移
def test_d3_positive():
    assert g.check_d3(g._pos_d3())["code"] == A["ok"]


@pytest.mark.parametrize("trans,code", [
    ("FINAL_STATE_ONLY", A["d3_final"]),
    ("ACTION_DONE_ONLY", A["d3_action"]),
    ("STATE_CHANGED_UNVERIFIED", A["d3_unverified"]),
])
def test_d3_wrong_triad_red(trans, code):
    assert g.check_d3({"transition": trans})["code"] == code


@pytest.mark.parametrize("field,code", [
    ("action_done", A["d3_action"]),
    ("state_changed", A["d3_unverified"]),
    ("constraints_satisfied", A["d3_final"]),
])
def test_d3_missing_state_red(field, code):
    assert g.check_d3({**g._pos_d3(), field: False})["code"] == code


@pytest.mark.parametrize("val", [1, "True", None])
def test_d3_bad_tri_invalid(val):
    assert g.check_d3({**g._pos_d3(), "constraints_satisfied": val})["code"] == A["invalid"]


def test_d3_oos_and_bad_input():
    assert g.check_d3({**g._pos_d3(), "transition": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d3("x")["code"] == A["invalid"]


# -------------------------------------------------------------- D4 系统质量三维
def test_d4_positive():
    assert g.check_d4(g._pos_d4())["code"] == A["ok"]


@pytest.mark.parametrize("q,code", [
    ("ONE_DIMENSION", A["d4_one"]),
    ("LOCAL_EFFECTIVENESS_ONLY", A["d4_local"]),
    ("MISSING_DIMENSION", A["d4_missing"]),
])
def test_d4_wrong_quality_red(q, code):
    assert g.check_d4({"quality": q})["code"] == code


@pytest.mark.parametrize("dim", ["normativity_present", "robustness_present", "scalability_present"])
def test_d4_one_dim_missing_red(dim):
    assert g.check_d4({**g._pos_d4(), dim: False})["code"] == A["d4_missing"]


@pytest.mark.parametrize("val", [1, "False", None])
def test_d4_bad_tri_invalid(val):
    assert g.check_d4({**g._pos_d4(), "robustness_present": val})["code"] == A["invalid"]


def test_d4_oos_and_bad_input():
    assert g.check_d4({**g._pos_d4(), "quality": "MAGIC"})["code"] == A["invalid"]
    assert g.check_d4(None)["code"] == A["invalid"]


# -------------------------------------------------------------- D5 定向演化
@pytest.mark.parametrize("evo", ["DIAGNOSIS_DIRECTED", "LOCAL_CORRECTION", "DEFERRED_INSUFFICIENT"])
def test_d5_positive(evo):
    assert g.check_d5({**g._pos_d5(), "evolution": evo})["code"] == A["ok"]


@pytest.mark.parametrize("evo,code", [
    ("INDISCRIMINATE_UPDATE", A["d5_indisc"]),
    ("SUBSTRATE_CONFLATED", A["d5_conflate"]),
])
def test_d5_wrong_evo_red(evo, code):
    assert g.check_d5({**g._pos_d5(), "evolution": evo})["code"] == code


def test_d5_no_attribution_red():
    assert g.check_d5({**g._pos_d5(), "failure_attributed": False})["code"] == A["d5_indisc"]


def test_d5_toy_as_capability_red():
    assert g.check_d5({**g._pos_d5(), "toy_number_as_capability": True})["code"] == A["d5_conflate"]


@pytest.mark.parametrize("val", [1, "True", None])
def test_d5_bad_tri_invalid(val):
    assert g.check_d5({**g._pos_d5(), "failure_attributed": val})["code"] == A["invalid"]


def test_d5_oos_and_bad_input():
    assert g.check_d5({**g._pos_d5(), "evolution": "MAGIC"})["code"] == A["invalid"]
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
                g.check_d1({**d1, "scope_claim": "LOCAL_ONLY"}),
                g.check_d2({**d2, "propagation": "UNTRACED"}),
                g.check_d3({**d3, "transition": "FINAL_STATE_ONLY"}),
                g.check_d4({**d4, "quality": "ONE_DIMENSION"}),
                g.check_d5({**d5, "evolution": "INDISCRIMINATE_UPDATE"}))
    assert r["first_red"] == A["d1_local"]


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


# -------------------------------------------------------------- 传播执行器
@pytest.mark.parametrize("origin,expect,contained", [
    ("C", ["C", "M", "W", "E"], False),
    ("M", ["M", "W", "E"], False),
    ("W", ["W", "E"], False),
    ("E", ["E"], True),  # E 是依赖链终点，无下游边，边全开也停在 E
])
def test_executor_full_chain(origin, expect, contained):
    r = g.propagate_failure(origin, c_to_m=True, m_to_w=True, w_to_e=True)
    assert r["valid"] is True and r["affected"] == expect and r["contained"] is contained


@pytest.mark.parametrize("origin", ["C", "M", "W", "E"])
def test_executor_isolated_at_origin(origin):
    r = g.propagate_failure(origin, c_to_m=False, m_to_w=False, w_to_e=False)
    assert r["affected"] == [origin] and r["contained"] is True


def test_executor_partial_isolation():
    r = g.propagate_failure("C", c_to_m=False, m_to_w=True, w_to_e=True)
    assert r["affected"] == ["C"] and r["contained"] is True


def test_executor_invalid_origin():
    r = g.propagate_failure("Z", c_to_m=True, m_to_w=True, w_to_e=True)
    assert r["valid"] is False and r["affected"] == [] and r["contained"] is None


def test_executor_does_not_mutate_input():
    # 纯函数无入参 dict，验证重复调用结果一致（无隐藏状态）
    r1 = g.propagate_failure("C", c_to_m=True, m_to_w=True, w_to_e=True)
    r2 = g.propagate_failure("C", c_to_m=True, m_to_w=True, w_to_e=True)
    assert r1 == r2


def test_executor_to_evidence_containment():
    ev = g.executor_to_evidence("C", c_to_m=False, m_to_w=True, w_to_e=True, containment_claimed=True)
    assert ev["d2"]["propagation"] == "TRACED_CONTAINED"
    assert ev["d2"]["containment_evidence"] is True
    assert g.check_d2(ev["d2"])["code"] == A["ok"]


def test_executor_to_evidence_false_containment():
    ev = g.executor_to_evidence("C", c_to_m=True, m_to_w=True, w_to_e=True, containment_claimed=True)
    assert ev["d2"]["containment_evidence"] is False
    assert g.check_d2(ev["d2"])["code"] == A["d2_uncond"]


def test_adjudicate_end_to_end_ok():
    res = g.adjudicate({"d1": g._pos_d1(), "d2": g._pos_d2(), "d3": g._pos_d3(),
                        "d4": g._pos_d4(), "d5": g._pos_d5()})
    assert res["first_red"] == "NONE" and res["verdict"] == "GAP_INCONCLUSIVE"
    assert all(v == A["ok"] for v in res["dims"].values())


def test_adjudicate_end_to_end_red():
    res = g.adjudicate({"d1": {"scope_claim": "LOCAL_ONLY", "cross_functional_check_present": True},
                        "d2": g._pos_d2(), "d3": g._pos_d3(), "d4": g._pos_d4(), "d5": g._pos_d5()})
    assert res["first_red"] == A["d1_local"]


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
    assert len(sources["verbatim_anchors"]) == 18
    for a in sources["verbatim_anchors"]:
        assert a in html, a[:70]


# -------------------------------------------------------------- selfcheck/live/纪律
def test_selfcheck_and_live_green():
    sc, lv = g.selfcheck(), g.live()
    assert sc["clean"] is True and sc["flag"] == A["flag"]
    assert lv["clean"] is True and lv["flag"] == A["flag"]
    assert lv["first_red"] == "NONE" and lv["evidence_scope"] == "STRUCTURAL_ONLY"


def test_no_live_regression_no_lazy():
    src = (ROOT / "svagent" / "cross_functional_reliability_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    funcs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in funcs
    assert "_LAZY" not in funcs
    # 只查函数定义，不做字符串子串匹配（docstring 提到这些词会误命中，§4S636 僵尸判据坑）


def test_no_network_no_spawn():
    src = (ROOT / "svagent" / "cross_functional_reliability_gate.py").read_text(encoding="utf-8")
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
