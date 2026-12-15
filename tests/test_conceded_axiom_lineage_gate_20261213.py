"""§4S646 CAL 受控信任让步谱系审计判据守卫测试（2026-12-13）。

借鉴 leanprover/elan + google-deepmind/formal-papers 一手取证。
覆盖：D1-D5 正反例/受控枚举/真bool三态/优先级；执行器 simulate_concession_lifecycle
传递闭包/并集记账/discharge残留/不改入参/malformed；adjudicate端到端；sources+prereg SHA锁；
逐字锚点双份全命中；冻结面/六字段/自封边界/无live_regression(AST)/无网络spawn。
"""
import ast
import hashlib
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import svagent.conceded_axiom_lineage_gate as g

A = g._A
SIX = g.SIX_FIELDS
BASE = ROOT / "audit_lean_elan_formalpapers_20261213"


def _norm(p):
    return re.sub(r"\s+", " ", Path(p).read_text(encoding="utf-8"))


# ------------------------------------------------------------------- D1 声明配对
def test_d1_positive():
    assert g.check_d1(g._pos_d1())["code"] == A["ok"]


@pytest.mark.parametrize("tag", ["raw_axiom", "unpaired"])
def test_d1_unpaired(tag):
    b = g._pos_d1()
    b["concessions"] = [{"name": "X", "tag": tag, "source": "peer_reviewed"}]
    assert g.check_d1(b)["code"] == A["d1_unpaired"]


@pytest.mark.parametrize("src", ["own_result", "open_conjecture", "arxiv_only"])
def test_d1_forbidden_source(src):
    b = g._pos_d1()
    b["concessions"] = [{"name": "X", "tag": "paired", "source": src}]
    assert g.check_d1(b)["code"] == A["d1_forbidden_source"]


def test_d1_kernel_match_false():
    b = g._pos_d1(); b["kernel_matched"] = False
    assert g.check_d1(b)["code"] == A["d1_forbidden_source"]


def test_d1_atomic_false():
    b = g._pos_d1(); b["atomic_under_8"] = False
    assert g.check_d1(b)["code"] == A["d1_forbidden_source"]


def test_d1_tri_rejects_int():
    b = g._pos_d1(); b["kernel_matched"] = 1
    assert g.check_d1(b)["code"] == A["invalid"]


def test_d1_tri_rejects_string():
    b = g._pos_d1(); b["kernel_matched"] = "true"
    assert g.check_d1(b)["code"] == A["invalid"]


def test_d1_empty_concessions():
    assert g.check_d1({"concessions": []})["code"] == A["invalid"]


# ------------------------------------------------------------------- D2 传递闭包标记
def test_d2_positive():
    assert g.check_d2(g._pos_d2())["code"] == A["ok"]


@pytest.mark.parametrize("node", ["Cor1", "Main"])
def test_d2_untagged_dependent(node):
    b = g._pos_d2(); b["dependent_tags"][node] = False
    assert g.check_d2(b)["code"] == A["d2_untagged_dependent"]


def test_d2_missing_tag_is_invalid():
    b = g._pos_d2(); del b["dependent_tags"]["Main"]
    assert g.check_d2(b)["code"] == A["invalid"]


def test_d2_tri_rejects_int():
    b = g._pos_d2(); b["dependent_tags"]["Main"] = 1
    assert g.check_d2(b)["code"] == A["invalid"]


def test_d2_invalid_simulation():
    assert g.check_d2({"simulation": {"valid": False}, "dependent_tags": {}})["code"] == A["invalid"]


# ------------------------------------------------------------------- D3 并集记账
def test_d3_positive():
    assert g.check_d3(g._pos_d3())["code"] == A["ok"]


def test_d3_underreported():
    b = g._pos_d3(); b["simulation"] = g._sim(declared=[])
    assert g.check_d3(b)["code"] == A["d3_underreported"]


def test_d3_overreported():
    b = g._pos_d3(); b["simulation"] = g._sim(declared=["BigTheorem", "Ghost"])
    assert g.check_d3(b)["code"] == A["d3_overreported"]


def test_d3_not_stamped():
    b = g._pos_d3(); b["union_machine_stamped"] = False
    assert g.check_d3(b)["code"] == A["d3_underreported"]


# ------------------------------------------------------------------- D4 discharge 回收
def test_d4_positive():
    assert g.check_d4(g._pos_d4())["code"] == A["ok"]


def test_d4_discharge_residue():
    b = g._pos_d4(); b["simulation"] = g._sim(discharged=["BigTheorem"])
    assert g.check_d4(b)["code"] == A["d4_discharge_residue"]


def test_d4_no_auto_drop():
    b = g._pos_d4(); b["downstream_auto_drop"] = False
    assert g.check_d4(b)["code"] == A["d4_discharge_residue"]


# ------------------------------------------------------------------- D5 误构风险披露
def test_d5_positive():
    assert g.check_d5(g._pos_d5())["code"] == A["ok"]


def test_d5_fail():
    b = g._pos_d5(); b["misformulation_risk"] = "fail"
    assert g.check_d5(b)["code"] == A["d5_risk_undisclosed"]


def test_d5_partial_discloses():
    b = g._pos_d5(); b["misformulation_risk"] = "partial"
    assert g.check_d5(b)["code"] == A["ok"]


def test_d5_undisclosed():
    b = g._pos_d5(); b["risk_disclosed"] = False
    assert g.check_d5(b)["code"] == A["d5_risk_undisclosed"]


def test_d5_bad_enum():
    b = g._pos_d5(); b["misformulation_risk"] = "bogus"
    assert g.check_d5(b)["code"] == A["invalid"]


# ------------------------------------------------------------------- 执行器
def test_exec_true_union():
    sim = g._sim()
    assert sim["valid"] is True
    assert sim["true_union"] == ["BigTheorem"]


def test_exec_transitive_closure():
    sim = g._sim()
    # BigTheorem->Cor1->Main：Cor1 直接依赖，Main 传递依赖
    assert "Cor1" in sim["node_to_concessions"]
    assert "Main" in sim["node_to_concessions"]
    assert sim["node_to_concessions"]["Main"] == ["BigTheorem"]


def test_exec_union_accounting():
    sim = g._sim(declared=[])
    assert sim["underreported"] == ["BigTheorem"]
    assert sim["overreported"] == []


def test_exec_overreported():
    sim = g._sim(declared=["BigTheorem", "Ghost"])
    assert sim["overreported"] == ["Ghost"]


def test_exec_discharge_residue():
    sim = g._sim(discharged=["BigTheorem"])
    assert set(sim["discharge_residue"].keys()) == {"Cor1", "Main"}


def test_exec_discharge_no_residue_when_none():
    sim = g._sim(discharged=[])
    assert sim["discharge_residue"] == {}


def test_exec_malformed():
    assert g.simulate_concession_lifecycle("bad", [], [], [])["valid"] is False


def test_exec_no_input_mutation():
    cs = g._pos_concessions(); ed = g._pos_edges(); du = ["BigTheorem"]; dis = []
    import copy
    snap = copy.deepcopy((cs, ed, du, dis))
    g.simulate_concession_lifecycle(cs, ed, du, dis)
    assert (cs, ed, du, dis) == snap


# ------------------------------------------------------------------- audit / adjudicate
def test_audit_first_red_order():
    bad1 = g._pos_d1(); bad1["concessions"] = [{"name": "X", "tag": "raw_axiom", "source": "peer_reviewed"}]
    bad5 = g._pos_d5(); bad5["misformulation_risk"] = "fail"
    r = g.adjudicate({"d1": bad1, "d2": g._pos_d2(), "d3": g._pos_d3(), "d4": g._pos_d4(), "d5": bad5})
    assert r["first_red"] == A["d1_unpaired"]


def test_adjudicate_all_green():
    r = g.adjudicate({"d1": g._pos_d1(), "d2": g._pos_d2(), "d3": g._pos_d3(),
                      "d4": g._pos_d4(), "d5": g._pos_d5()})
    assert r["first_red"] == "NONE"


def test_adjudicate_invalid():
    assert g.adjudicate(None)["first_red"] == A["invalid"]


def test_audit_six_guard():
    r = g.audit({}, g._mk(A["ok"]), g._mk(A["ok"]), g._mk(A["ok"]), g._mk(A["ok"]), g._mk(A["ok"]))
    assert r["first_red"] == A["invalid"]


# ------------------------------------------------------------------- selfcheck / live
def test_selfcheck_clean():
    sc = g.selfcheck()
    assert sc["clean"] is True and sc["shots"] >= 25


def test_live_clean():
    lv = g.live()
    assert lv["clean"] is True and lv["first_red"] == "NONE"


# ------------------------------------------------------------------- SHA 锁定 + 锚点
def test_sources_sha_locked():
    h = hashlib.sha256((BASE / "sources.json").read_bytes()).hexdigest()[:12]
    assert h == "b1283598bb32"


def test_prereg_sha_locked():
    h = hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()[:12]
    assert h == "c1236521158c"


@pytest.mark.parametrize("anchor", [
    "backed by a private Lean axiom",
    "transitive PaperLib dependents tagged",
    "records the union of axiom dependencies across the paper in `status.axioms`",
    "its axiom is discharged and downstream theorems automatically drop the dependency",
    "any misformulation in a megatheorem statement is not caught by proof checking",
])
def test_readme_anchor_present(anchor):
    assert anchor in _norm(BASE / "downloads" / "fp_readme.md")


@pytest.mark.parametrize("anchor", [
    "rejects", "sorryAx", "Lean.ofReduceBool", "Lean.trustCompiler",
    "raw/unpaired `axiom` declarations", "duplicate declaration names",
    "missing `@[megatheorem_corollary]`", "propext", "Classical.choice", "Quot.sound",
])
def test_agents_anchor_present(anchor):
    assert anchor in _norm(BASE / "downloads" / "fp_agents.md")


def test_404_excluded_honestly():
    import json
    src = json.loads((BASE / "sources.json").read_text(encoding="utf-8"))
    a = [s for s in src["primary_sources"] if s["file"] == "elan_architecture_md"][0]
    assert a["status"] == "404_not_found" and a.get("excluded") is True


# ------------------------------------------------------------------- 边界
def test_six_fields_fixed():
    assert g._six_ok(SIX) is True
    assert SIX["enters_verdict"] is False and SIX["never_self_declare_L5"] is True


def test_flag_not_self_green():
    assert A["flag"] == "CAL_PROBE_SCORED"


def test_no_live_regression():
    tree = ast.parse((ROOT / "svagent" / "conceded_axiom_lineage_gate.py").read_text(encoding="utf-8"))
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "live_regression" not in names


def test_no_network_spawn():
    src = (ROOT / "svagent" / "conceded_axiom_lineage_gate.py").read_text(encoding="utf-8")
    assert "urlopen" not in src and "requests" not in src and "subprocess" not in src and "socket" not in src
