"""EXG 经验图纪律探针（EGD）守卫测试。
纪律：prereg SHA 锁于编译前 + 两源 SHA + 20 锚点逐字命中 + 类型伪装 + 短路顺序 +
六字段固定 + AST 自审（禁 os/open/network/spawn、禁 _LAZY/live_regression）。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

import svagent.experience_graph_discipline_gate as mod
from svagent.experience_graph_discipline_gate import (
    check_experience_graph as _v,
    audit,
    live_checks,
    selfcheck,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_exg_20261218")
MOD = os.path.join(ROOT, "svagent", "experience_graph_discipline_gate.py")
SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}


# ---- prereg / 源 / 锚点保真 ----

def test_prereg_sha_locked():
    h = hashlib.sha256(open(os.path.join(RESDIR, "prereg.json"), "rb").read()).hexdigest()[:8]
    assert h == "2a4123d2", h


def test_prereg_not_future_and_before_compile():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    enrolled = datetime.datetime.strptime(d["enrolled_at_local"], "%Y-%m-%d %H:%M:%S %Z").replace(
        tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
    assert enrolled <= now
    assert ("编译前" in d["lock_intent"]) or ("编译之前" in d["lock_intent"])


def test_sources_sha_all_equal():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert len(src["sources"]) == 2
    for s in src["sources"]:
        full = os.path.join(ROOT, s["path"])
        assert hashlib.sha256(open(full, "rb").read()).hexdigest() == s["sha256"], s["path"]


def test_anchors_all_hit_verbatim():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    body = "".join(open(os.path.join(ROOT, f), encoding="utf-8").read()
                   for f in a["source_files"])
    assert len(a["anchors"]) == 20
    missing = [x["id"] for x in a["anchors"] if x["text"] not in body]
    assert missing == [], missing


# ---- R0 类型守卫 ----
@pytest.mark.parametrize("kw", [
    {"case_typing": True}, {"repair_edge": 1}, {"three_source_retrieval": None},
    {"failure_gate_no_mutation": "whatever"}, {"hint_priority_budget": 0},
    {"online_offline_split": True},
])
def test_r0_bad_enum(kw):
    assert _v("s", **kw).code == "EGD.INVALID_INPUT"


def test_r0_subject_not_str():
    assert _v(123).code == "EGD.INVALID_INPUT"


# ---- R1 case_typing ----
def test_r1_flat():
    assert _v("s", case_typing="flat_undifferentiated_log").code == "EGD.FLAT_UNDIFFERENTIATED_LOG"


def test_r1_success_only():
    assert _v("s", case_typing="success_only_no_warning").code == "EGD.SUCCESS_ONLY_NO_WARNING"


def test_r1_untyped():
    assert _v("s", case_typing="untyped_graph").code == "EGD.UNTYPED_GRAPH"


# ---- R2 repair_edge ----
def test_r2_no_repair():
    assert _v("s", repair_edge="failures_without_repair_link").code == "EGD.FAILURES_WITHOUT_REPAIR_LINK"


def test_r2_missing_target():
    assert _v("s", repair_edge="repair_link_missing_target").code == "EGD.REPAIR_LINK_MISSING_TARGET"


def test_r2_unlabeled():
    assert _v("s", repair_edge="unlabeled_edge").code == "EGD.UNLABELED_EDGE"


# ---- R3 three_source_retrieval ----
def test_r3_single():
    assert _v("s", three_source_retrieval="single_source_only").code == "EGD.SINGLE_SOURCE_ONLY"


def test_r3_no_cap():
    assert _v("s", three_source_retrieval="no_dedup_no_cap").code == "EGD.NO_DEDUP_NO_CAP"


def test_r3_no_warning_seed():
    assert _v("s", three_source_retrieval="warning_seed_absent").code == "EGD.WARNING_SEED_ABSENT"


# ---- R4 failure_gate_no_mutation ----
def test_r4_one_sided():
    assert _v("s", failure_gate_no_mutation="one_sided_failure_term").code == "EGD.ONE_SIDED_FAILURE_TERM"


def test_r4_mutates():
    assert _v("s", failure_gate_no_mutation="score_mutates_graph").code == "EGD.SCORE_MUTATES_GRAPH"


def test_r4_no_gate():
    assert _v("s", failure_gate_no_mutation="gate_absent").code == "EGD.GATE_ABSENT"


# ---- R5 hint_priority_budget ----
def test_r5_inversion():
    assert _v("s", hint_priority_budget="golden_first_inversion").code == "EGD.GOLDEN_FIRST_INVERSION"


def test_r5_flat():
    assert _v("s", hint_priority_budget="no_priority_flat").code == "EGD.NO_PRIORITY_FLAT"


def test_r5_unbounded():
    assert _v("s", hint_priority_budget="budget_unbounded").code == "EGD.BUDGET_UNBOUNDED"


# ---- R6 online_offline_split ----
def test_r6_offline_updates():
    assert _v("s", online_offline_split="offline_updates_on_eval").code == "EGD.OFFLINE_UPDATES_ON_EVAL"


def test_r6_online_only():
    assert _v("s", online_offline_split="online_only_no_reuse").code == "EGD.ONLINE_ONLY_NO_REUSE"


def test_r6_params():
    assert _v("s", online_offline_split="model_params_modified").code == "EGD.MODEL_PARAMS_MODIFIED"


# ---- 短路顺序 ----
def test_short_circuits():
    assert _v("s", case_typing=True, repair_edge="failures_without_repair_link").code == "EGD.INVALID_INPUT"
    assert _v("s", case_typing="untyped_graph", repair_edge="failures_without_repair_link").code == "EGD.UNTYPED_GRAPH"
    assert _v("s", repair_edge="failures_without_repair_link", three_source_retrieval="single_source_only").code == "EGD.FAILURES_WITHOUT_REPAIR_LINK"
    assert _v("s", three_source_retrieval="single_source_only", failure_gate_no_mutation="gate_absent").code == "EGD.SINGLE_SOURCE_ONLY"
    assert _v("s", failure_gate_no_mutation="gate_absent", hint_priority_budget="no_priority_flat").code == "EGD.GATE_ABSENT"
    assert _v("s", hint_priority_budget="no_priority_flat", online_offline_split="offline_updates_on_eval").code == "EGD.NO_PRIORITY_FLAT"


# ---- OK / 六字段 / selfcheck / live_checks ----
def test_ok():
    assert _v("s").code == "EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED"
    assert _v("s").verdict == "ok"


def test_six_fields_constant():
    assert audit(_v("s"))["six_fields"] == SIX
    assert audit(_v("s", online_offline_split="offline_updates_on_eval"))["six_fields"] == SIX


def test_flag_not_green():
    assert "GREEN" not in _v("s").code
    assert _v("s").verdict != "GREEN"


def test_selfcheck_full_green():
    r = selfcheck()
    assert r["failed"] == []
    assert r["passed"] == r["total"] >= 30


def test_live_checks_structure():
    lc = live_checks()
    assert lc["ok_code"] == "EGD.EXPERIENCE_GRAPH_DISCIPLINE_SCORED"
    assert lc["ok_verdict"] == "ok"
    assert lc["six_fields"] == SIX
    assert lc["selfcheck_total"] == selfcheck()["total"]


# ---- AST 自审：禁网络/spawn/os/open，禁 _LAZY/live_regression ----
def test_probe_ast_no_network_no_spawn_no_write():
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    banned = {"socket", "subprocess", "requests", "urllib", "os"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in banned, alias.name
        if isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned, node.module
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in {"open", "eval", "exec", "compile"}, node.func.id
    assert not hasattr(mod, "os")
    assert not hasattr(mod, "requests")


def test_probe_no_lazy_no_live_regression():
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "_LAZY" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_regression" not in names
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")
