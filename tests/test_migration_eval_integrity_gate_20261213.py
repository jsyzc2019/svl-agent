"""§4S649 MEI Migration Eval Integrity Gate 守卫测试（2026-12-13）。

来源：Anthropic 官方文章《When to fold subagents into your main agent loop》+
配套仓库 anthropics/single-agent-loop-kit（ref impl not maintained）。
覆盖：D1-D5 正反例/受控枚举伪装/首红序；evaluate_migration 执行器链覆盖/
完成数裁决/翻转/非有限grade/task id同形/空表/not mutate/malformed 全型；
sources/prereg SHA 锁定零改；13 逐字锚点源码+报告双份全命中；冻结面/六字段/
自封边界/无 live_regression(AST)/无网络 spawn。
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

import svagent.migration_eval_integrity_gate as g

A = g._A
SIX = g._boundary_fields()
BASE = ROOT / "audit_fold_subagents_20261213"
DL = BASE / "downloads"
REPORT = ROOT / "SAFARI_MIGRATION_EVAL_INTEGRITY_20261213.md"
CODE = ROOT / "svagent" / "migration_eval_integrity_gate.py"


def _norm(p):
    return re.sub(r"\s+", " ", Path(p).read_text(encoding="utf-8"))


def C(key):
    """_A 的值是 (code, msg) 元组，取 code 字符串。"""
    return A[key][0]


# -------------------------------------------------------------- D1 链覆盖前置门
def test_d1_positive():
    assert g.check_chain_coverage_gate("c")["mei_code"] == C("chain_covered")


@pytest.mark.parametrize("kw", [
    {"chains_covered": False},
    {"empty_table_claimed_full": True},
    {"chains_covered": False, "empty_table_claimed_full": True},
])
def test_d1_negative(kw):
    code = C("empty_as_full") if kw.get("empty_table_claimed_full") else C("chain_gap")
    assert g.check_chain_coverage_gate("c", **kw)["mei_code"] == code


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d1_bool_guard(val):
    assert g.check_chain_coverage_gate("c", chains_covered=val)["mei_code"] == C("invalid")


# -------------------------------------------------------------- D2 完成数裁决
def test_d2_positive():
    assert g.check_task_completion_verdict("c")["mei_code"] == C("completion_holds")


def test_d2_regressed():
    assert g.check_task_completion_verdict("c", changed_completes_fewer=True)["mei_code"] == C("completion_regressed")


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d2_bool_guard(val):
    assert g.check_task_completion_verdict("c", changed_completes_fewer=val)["mei_code"] == C("invalid")


# -------------------------------------------------------------- D3 翻转 task 检查
def test_d3_positive_no_flip():
    assert g.check_flipped_tasks_reviewed("c")["mei_code"] == C("flipped_reviewed")


def test_d3_flip_reviewed_ok():
    assert g.check_flipped_tasks_reviewed("c", flipped_present=True, flipped_reviewed=True)["mei_code"] == C("flipped_reviewed")


def test_d3_flip_unreviewed():
    assert g.check_flipped_tasks_reviewed("c", flipped_present=True, flipped_reviewed=False)["mei_code"] == C("flipped_unreviewed")


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d3_bool_guard(val):
    assert g.check_flipped_tasks_reviewed("c", flipped_present=val)["mei_code"] == C("invalid")


# -------------------------------------------------------------- D4 多 rep 复现
def test_d4_positive():
    assert g.check_multi_rep("c")["mei_code"] == C("multi_rep")


@pytest.mark.parametrize("reps", [1, 0, -1])
def test_d4_single_rep(reps):
    assert g.check_multi_rep("c", reps_per_task=reps)["mei_code"] == C("single_rep")


@pytest.mark.parametrize("val", [True, False, "2", 2.0, None])
def test_d4_type_guard(val):
    assert g.check_multi_rep("c", reps_per_task=val)["mei_code"] == C("invalid")


# -------------------------------------------------------------- D5 输入护栏
def test_d5_positive():
    assert g.check_honest_input_guard("c")["mei_code"] == C("chain_covered")


def test_d5_bad_grade():
    assert g.check_honest_input_guard("c", grade_finite=False)["mei_code"] == C("bad_grade")


def test_d5_ambiguous_id():
    assert g.check_honest_input_guard("c", ids_unambiguous=False)["mei_code"] == C("ambiguous_id")


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d5_bool_guard(val):
    assert g.check_honest_input_guard("c", grade_finite=val)["mei_code"] == C("invalid")


# -------------------------------------------------------------- audit 首红序与边界
def test_audit_clean():
    r = g.audit("c")
    assert r["ok"] is True
    assert r["blocked_at"] is None


@pytest.mark.parametrize("kw,blocked", [
    ({"grade_finite": False}, "bad_grade"),
    ({"ids_unambiguous": False}, "ambiguous_id"),
    ({"empty_table_claimed_full": True}, "empty_as_full"),
    ({"chains_covered": False}, "chain_gap"),
    ({"changed_completes_fewer": True}, "completion_regressed"),
    ({"flipped_present": True, "flipped_reviewed": False}, "flipped_unreviewed"),
    ({"reps_per_task": 1}, "single_rep"),
])
def test_audit_first_red(kw, blocked):
    assert g.audit("c", **kw)["blocked_at"] == C(blocked)


def test_audit_guard_before_coverage():
    # D5 护栏先于 D1 覆盖门
    r = g.audit("c", grade_finite=False, chains_covered=False)
    assert r["blocked_at"] == C("bad_grade")


def test_audit_coverage_before_completion():
    # D1 覆盖门先于 D2 完成数
    r = g.audit("c", chains_covered=False, changed_completes_fewer=True)
    assert r["blocked_at"] == C("chain_gap")


def test_audit_boundary_fields():
    for kw in [{}, {"chains_covered": False}, {"reps_per_task": 1}, {"grade_finite": False}]:
        r = g.audit("c", **kw)
        for k, v in SIX.items():
            assert r[k] == v


# -------------------------------------------------------------- selfcheck/live
def test_selfcheck_all_green():
    s = g.selfcheck()
    assert s["flag"] == "MEI_PROBE_SCORED"
    assert s["passed"] == s["n"]
    assert all(s["detected"].values())


def test_live_all_green():
    l = g.live_shots()
    assert l["flag"] == "MEI_LIVE_GREEN"
    assert l["clean"] is True
    assert all(l["shots"].values())


# -------------------------------------------------------------- 执行器 evaluate_migration
def _rows(tasks_ok, grade=1):
    return [{"task": t, "grade": grade, "ok": ok} for t, ok in tasks_ok]


def test_exec_clean():
    r = g.evaluate_migration(
        _rows([("t1", True)]), _rows([("t1", True)]),
        production_chains=[{"orders", "shipping"}],
        eval_task_agents={"t1": ["orders", "shipping"]},
    )
    assert r["valid"] is True
    assert r["chains_covered"] is True
    assert r["changed_completes_fewer"] is False
    assert r["flipped_tasks"] == []


def test_exec_chain_gap():
    r = g.evaluate_migration(
        _rows([("t1", True)]), _rows([("t1", True)]),
        production_chains=[{"orders", "shipping"}],
        eval_task_agents={"t1": ["orders"]},
    )
    assert r["valid"] is True
    assert r["chains_covered"] is False
    assert r["uncovered_chains"] == 1


def test_exec_empty_chain_not_full():
    r = g.evaluate_migration([], [], production_chains=[], eval_task_agents={})
    assert r["valid"] is False
    assert r["reason"] == "empty_chain_table_not_full"


def test_exec_router_excluded():
    # 只含 router 的链归一后为空 → 空表拦截
    r = g.evaluate_migration(
        _rows([("t1", True)]), _rows([("t1", True)]),
        production_chains=[{"router"}],
        eval_task_agents={"t1": ["router"]},
    )
    assert r["reason"] == "empty_chain_table_not_full"


def test_exec_completion_regressed():
    r = g.evaluate_migration(
        _rows([("t1", True), ("t2", True)]),
        _rows([("t1", True), ("t2", False)]),
        production_chains=[{"orders"}],
        eval_task_agents={"t1": ["orders"], "t2": ["orders"]},
    )
    assert r["baseline_completed"] == 2
    assert r["changed_completed"] == 1
    assert r["changed_completes_fewer"] is True


def test_exec_flipped_tasks():
    r = g.evaluate_migration(
        _rows([("t1", True), ("t2", True)]),
        _rows([("t1", True), ("t2", False)]),
        production_chains=[{"orders"}],
        eval_task_agents={"t1": ["orders"], "t2": ["orders"]},
    )
    assert r["flipped_tasks"] == ["t2"]
    assert r["flipped_present"] is True


def test_exec_multi_rep_all_pass():
    # 同一 task 多次 rep：全部 ok 才算完成
    r = g.evaluate_migration(
        _rows([("t1", True), ("t1", True)]),
        _rows([("t1", True), ("t1", False)]),
        production_chains=[{"orders"}],
        eval_task_agents={"t1": ["orders"]},
        reps_per_task=2,
    )
    assert r["baseline_completed"] == 1
    assert r["changed_completed"] == 0
    assert r["changed_completes_fewer"] is True


@pytest.mark.parametrize("grade,reason", [
    (float("nan"), "non_finite_grade"),
    (float("inf"), "non_finite_grade"),
    ("x", "non_finite_grade"),
])
def test_exec_non_finite_grade(grade, reason):
    r = g.evaluate_migration(
        [{"task": "t1", "grade": grade, "ok": True}], [],
        production_chains=[{"orders"}], eval_task_agents={},
    )
    assert r["valid"] is False
    assert r["reason"] == reason


def test_exec_ambiguous_task_id():
    r = g.evaluate_migration(
        [{"task": "t 1", "grade": 1, "ok": True}, {"task": "t1", "grade": 1, "ok": True}],
        [], production_chains=[{"orders"}], eval_task_agents={},
    )
    assert r["valid"] is False
    assert r["reason"] == "ambiguous_task_id"


@pytest.mark.parametrize("bc,ec,pc,eta,reason", [
    ("x", [], [{"orders"}], {}, "rows_not_list"),
    ([], [], "x", {}, "chains_or_tasks_bad"),
    ([], [], [{"orders"}], [], "chains_or_tasks_bad"),
])
def test_exec_malformed_structure(bc, ec, pc, eta, reason):
    r = g.evaluate_migration(bc, ec, production_chains=pc, eval_task_agents=eta)
    assert r["valid"] is False
    assert r["reason"] == reason


def test_exec_bad_reps():
    r = g.evaluate_migration([], [], production_chains=[{"orders"}], eval_task_agents={}, reps_per_task=True)
    assert r["reason"] == "bad_reps"


def test_exec_no_mutate():
    bc = [{"task": "t1", "grade": 1, "ok": True}]
    ec = [{"task": "t1", "grade": 1, "ok": True}]
    g.evaluate_migration(bc, ec, production_chains=[{"orders"}], eval_task_agents={"t1": ["orders"]})
    assert bc[0]["grade"] == 1 and ec[0]["grade"] == 1
    assert bc[0]["task"] == "t1" and ec[0]["task"] == "t1"


# -------------------------------------------------------------- 一手锚点双份命中
SRC_ANCHORS = [
    ("chain_coverage.py", "Exit status is 1 when a chain has no task, so it can gate a change."),
    ("chain_coverage.py", "an empty table must not read as \"everything is covered\""),
    ("chain_coverage.py", "A task covers a chain when it called every agent in it."),
    ("compare.py", "if the changed version completes fewer tasks than the version before it, the change does not hold"),
    ("compare.py", "that is not a finite number"),
    ("compare.py", "Fix the grader and rerun that task before comparing."),
    ("compare.py", "read the same in a report. Rename one."),
    ("coupling_map.py", "A pair is a merge candidate when one agent runs right after the other in at least --min-coupling of the traces that contain the rarer of the two"),
    ("article_text.txt", "don\u2019t just examine the final score, take a look at which tasks flipped"),
    ("article_text.txt", "run each task more than once, since a break like this one only showed up in one run out of two"),
    ("article_text.txt", "measure, change one thing at a time, and keep what holds up"),
    ("README.md", "It measures. Every change is scored on the same eval before and after, and a subagent only goes away when the numbers say its replacement holds."),
    ("step03_fold.md", "A change measured on an eval that cannot see its chains has not been measured."),
]


@pytest.mark.parametrize("fn,anchor", SRC_ANCHORS)
def test_source_anchor_verbatim(fn, anchor):
    assert anchor in _norm(DL / fn), f"anchor missing in source {fn}: {anchor[:60]}"


@pytest.mark.parametrize("fn,anchor", SRC_ANCHORS)
def test_report_anchor_verbatim(fn, anchor):
    assert anchor in _norm(REPORT), f"anchor missing in report: {anchor[:60]}"


# -------------------------------------------------------------- SHA 锁定与边界
def test_sources_sha_locked():
    h = hashlib.sha256((BASE / "sources.json").read_bytes()).hexdigest()[:12]
    assert h == "4acc33eb1c9f"


def test_prereg_sha_locked():
    h = hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()[:12]
    assert h == "f197d974a7ce"


def test_result_verdict_is_gap_inconclusive():
    r = json.loads((BASE / "result.json").read_text(encoding="utf-8"))
    assert r["verdict"] == "GAP_INCONCLUSIVE"


def test_boundary_lock():
    assert SIX == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_no_live_regression_defined():
    tree = ast.parse(CODE.read_text(encoding="utf-8"))
    names = [n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))]
    assert "live_regression" not in names


def test_no_network_or_spawn():
    src = CODE.read_text(encoding="utf-8")
    for banned in ["urllib", "requests", "subprocess", "socket", "os.system", "Popen"]:
        assert banned not in src
