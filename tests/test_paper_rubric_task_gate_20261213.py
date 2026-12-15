"""§4S650 PRTG Paper-derivation Task & rubric-Grounded gate 守卫测试（2026-12-13）。

来源：arXiv:2612.15445v1 PESTO《Training LLMs to Guide Research by Studying AI Research Papers》
(Qu/Acuna/Kautz/Salakhutdinov/Kumar, 2026-12-09) 全文 HTML 一手精读。
覆盖：D1-D5 正反例/受控枚举伪装/首红序；build_paper_task 执行器前段上下文后段证据/
判据不重叠/比例奖励/pass-pattern三分/malformed/not-mutate 全型；
sources/prereg SHA 锁定零改；13 逐字锚点源码+报告双份全命中；冻结面/六字段/自封边界/无
live_regression(AST)/无网络 spawn。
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

import svagent.paper_rubric_task_gate as g

A = g._A
SIX = g._boundary_fields()
BASE = ROOT / "audit_pesto_surrogate_task_20261213"
DL = BASE / "downloads"
REPORT = ROOT / "SAFARI_PESTO_PAPER_RUBRIC_TASK_20261213.md"
CODE = ROOT / "svagent" / "paper_rubric_task_gate.py"


def _norm(p):
    return re.sub(r"\s+", " ", Path(p).read_text(encoding="utf-8"))


def C(key):
    return A[key][0]


# -------------------------------------------------------------- D1 短跨度自包含任务构造
def test_d1_positive():
    assert g.check_short_horizon_task("c")["prtg_code"] == C("task_wellformed")


@pytest.mark.parametrize("kw,code", [
    ({"executes_paper": True}, "executes_paper"),
    ({"context_has_evidence": True}, "context_leak"),
    ({"evidence_from_later": False}, "context_leak"),
    ({"self_reference_removed": False}, "self_reference"),
])
def test_d1_negative(kw, code):
    assert g.check_short_horizon_task("c", **kw)["prtg_code"] == C(code)


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d1_bool_guard(val):
    assert g.check_short_horizon_task("c", executes_paper=val)["prtg_code"] == C("invalid")


# -------------------------------------------------------------- D2 独立二元判据比例奖励
def test_d2_positive():
    assert g.check_binary_criteria_reward("c")["prtg_code"] == C("criteria_ok")


def test_d2_non_binary():
    assert g.check_binary_criteria_reward("c", criteria_independent_binary=False)["prtg_code"] == C("non_binary_criteria")


def test_d2_reward_not_prop():
    assert g.check_binary_criteria_reward("c", reward_is_satisfied_fraction=False)["prtg_code"] == C("reward_not_proportional")


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d2_bool_guard(val):
    assert g.check_binary_criteria_reward("c", reward_is_satisfied_fraction=val)["prtg_code"] == C("invalid")


# -------------------------------------------------------------- D3 pass-pattern 三分精炼
def test_d3_positive():
    assert g.check_pass_pattern_refinement("c")["prtg_code"] == C("refinement_ok")


@pytest.mark.parametrize("kw,code", [
    ({"distinguishing_retained": False}, "unrefined"),
    ({"universal_made_specific": False}, "unrefined"),
    ({"brittle_repaired": False}, "brittle_unrepaired"),
    ({"frozen_responses_rescored": False}, "unrefined"),
])
def test_d3_negative(kw, code):
    assert g.check_pass_pattern_refinement("c", **kw)["prtg_code"] == C(code)


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d3_bool_guard(val):
    assert g.check_pass_pattern_refinement("c", brittle_repaired=val)["prtg_code"] == C("invalid")


# -------------------------------------------------------------- D4 execution≠reward 边界
def test_d4_positive():
    assert g.check_execution_not_reward("c")["prtg_code"] == C("execution_separated")


@pytest.mark.parametrize("kw", [
    {"execution_enters_training_reward": True},
    {"training_reward_from_rubric_only": False},
])
def test_d4_negative(kw):
    assert g.check_execution_not_reward("c", **kw)["prtg_code"] == C("execution_as_reward")


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d4_bool_guard(val):
    assert g.check_execution_not_reward("c", execution_enters_training_reward=val)["prtg_code"] == C("invalid")


# -------------------------------------------------------------- D5 输入护栏
def test_d5_positive():
    assert g.check_self_contained_input("c")["prtg_code"] == C("task_wellformed")


def test_d5_empty_criteria():
    assert g.check_self_contained_input("c", criteria_nonempty=False)["prtg_code"] == C("empty_criteria")


def test_d5_no_frozen():
    assert g.check_self_contained_input("c", frozen_responses_present=False)["prtg_code"] == C("no_frozen_responses")


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d5_bool_guard(val):
    assert g.check_self_contained_input("c", criteria_nonempty=val)["prtg_code"] == C("invalid")


# -------------------------------------------------------------- audit 首红序与边界
def test_audit_clean():
    r = g.audit("c")
    assert r["ok"] is True
    assert r["blocked_at"] is None


@pytest.mark.parametrize("kw,blocked", [
    ({"criteria_nonempty": False}, "empty_criteria"),
    ({"frozen_responses_present": False}, "no_frozen_responses"),
    ({"executes_paper": True}, "executes_paper"),
    ({"context_has_evidence": True}, "context_leak"),
    ({"criteria_independent_binary": False}, "non_binary_criteria"),
    ({"brittle_repaired": False}, "brittle_unrepaired"),
    ({"execution_enters_training_reward": True}, "execution_as_reward"),
])
def test_audit_first_red(kw, blocked):
    assert g.audit("c", **kw)["blocked_at"] == C(blocked)


def test_audit_guard_before_task():
    # D5 护栏先于 D1 任务构造
    r = g.audit("c", criteria_nonempty=False, executes_paper=True)
    assert r["blocked_at"] == C("empty_criteria")


def test_audit_task_before_criteria():
    # D1 任务构造先于 D2 判据
    r = g.audit("c", context_has_evidence=True, criteria_independent_binary=False)
    assert r["blocked_at"] == C("context_leak")


def test_audit_boundary_fields():
    for kw in [{}, {"executes_paper": True}, {"brittle_repaired": False}, {"criteria_nonempty": False}]:
        r = g.audit("c", **kw)
        for k, v in SIX.items():
            assert r[k] == v


# -------------------------------------------------------------- selfcheck/live
def test_selfcheck_all_green():
    s = g.selfcheck()
    assert s["flag"] == "PRTG_PROBE_SCORED"
    assert s["passed"] == s["n"]
    assert all(s["detected"].values())


def test_live_all_green():
    l = g.live_shots()
    assert l["flag"] == "PRTG_LIVE_GREEN"
    assert l["clean"] is True
    assert all(l["shots"].values())


# -------------------------------------------------------------- 执行器 build_paper_task
def _crits(n):
    return [{"text": "c" + str(i), "binary": True} for i in range(n)]


def test_exec_clean():
    r = g.build_paper_task(
        ["prior", "gap"], ["method", "result"], _crits(2),
        [{"criteria_met": [True, False]}, {"criteria_met": [True, True]}],
    )
    assert r["valid"] is True
    assert r["evidence_from_later"] is True
    assert r["context_has_evidence"] is False
    assert r["rewards"] == [0.5, 1.0]


def test_exec_context_leak():
    r = g.build_paper_task(["s1", "s2"], ["s2"], _crits(1), [{"criteria_met": [True]}])
    assert r["valid"] is True
    assert r["context_has_evidence"] is True
    assert r["evidence_from_later"] is False


def test_exec_evidence_empty():
    r = g.build_paper_task(["s1"], [], _crits(1), [{"criteria_met": [True]}])
    assert r["evidence_from_later"] is False


@pytest.mark.parametrize("met,expected", [
    ([True, True, True], [1.0]),
    ([False, True, False], [1 / 3]),
])
def test_exec_rewards_fraction(met, expected):
    r = g.build_paper_task(["s1"], ["s2"], _crits(3), [{"criteria_met": met}])
    assert r["rewards"] == pytest.approx(expected)


def test_exec_pass_pattern_split():
    r = g.build_paper_task(
        ["s1"], ["s2"], _crits(3),
        [{"criteria_met": [True, False, False]}, {"criteria_met": [True, False, True]}],
    )
    # col0 all-pass, col1 all-fail, col2 distinguishing
    assert r["universal_criteria"] == 1
    assert r["all_fail_criteria"] == 1
    assert r["distinguishing_criteria"] == 1


@pytest.mark.parametrize("criteria,responses,reason", [
    ([], [{"criteria_met": []}], "empty_criteria"),
    (_crits(1), [], "no_frozen_responses"),
    ([{"text": "a", "binary": False}], [{"criteria_met": [True]}], "non_binary_criteria"),
    (_crits(1), [{"criteria_met": [True, False]}], "criteria_len_mismatch"),
    (_crits(1), [{"criteria_met": ["yes"]}], "non_binary_judge"),
])
def test_exec_malformed(criteria, responses, reason):
    r = g.build_paper_task(["s1"], ["s2"], criteria, responses)
    assert r["valid"] is False
    assert r["reason"] == reason


@pytest.mark.parametrize("ctx,ev,reason", [
    ("x", ["s2"], "context_not_iterable"),
    (["s1"], "x", "evidence_not_iterable"),
])
def test_exec_bad_nodes(ctx, ev, reason):
    r = g.build_paper_task(ctx, ev, _crits(1), [{"criteria_met": [True]}])
    assert r["valid"] is False
    assert r["reason"] == reason


def test_exec_bool_guard():
    r = g.build_paper_task(["s1"], ["s2"], _crits(1), [{"criteria_met": [True]}], executes_paper=1)
    assert r["reason"] == "bool_guard"


def test_exec_no_mutate():
    ctx = ["s1"]
    ev = ["s2"]
    crit = [{"text": "c1", "binary": True}]
    resp = [{"criteria_met": [True]}]
    g.build_paper_task(ctx, ev, crit, resp)
    assert ctx == ["s1"] and ev == ["s2"]
    assert crit == [{"text": "c1", "binary": True}]
    assert resp == [{"criteria_met": [True]}]


# -------------------------------------------------------------- 一手锚点双份命中
SRC_ANCHORS = [
    ("pesto_text.txt", "A judge scores each criterion independently; the reward is the fraction of the ten criteria satisfied by the response."),
    ("pesto_text.txt", "generate ten independently judgeable binary criteria from the reference answer"),
    ("pesto_text.txt", "we retain criteria that distinguish responses, make universally passing criteria more specific using the reference answer, and repair brittle requirements in criteria that all models fail"),
    ("pesto_text.txt", "without using research execution as the training reward"),
    ("pesto_text.txt", "Each task presents the information available at some point in a paper and asks the model to make a research decision, while later parts of the paper provide evidence for evaluating it."),
    ("pesto_text.txt", "removing paper self-reference and citation-dependent phrasing"),
    ("pesto_text.txt", "We similarly use rubrics as tractable surrogate feedback, rather than an exhaustive characterization of scientifically valid answers."),
    ("pesto_text.txt", "This provides scalable feedback on individual research decisions without executing a full research project for each training example."),
    ("pesto_text.txt", "Papers present finished research rather than each decision along the way, and typically describe only the approach ultimately pursued."),
    ("pesto_text.txt", "we break each paper into components such as prior work, limitations, methods, etc., and record their dependencies"),
    ("pesto_text.txt", "We measure the effect of these refinements by re-scoring the same frozen responses."),
    ("pesto_text.txt", "turn them into shorter-horizon problems with criterion-level rubric rewards"),
    ("pesto_text.txt", "refine these criteria using responses from several models to remove vague or brittle requirements"),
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
    assert h == "5d342c4e4b67"


def test_prereg_sha_locked():
    h = hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()[:12]
    assert h == "b2305670c3ad"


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
