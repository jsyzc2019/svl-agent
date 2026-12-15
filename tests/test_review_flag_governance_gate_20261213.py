"""§4S651 RFG Review-Flag Governance gate 守卫测试（2026-12-13）。

来源：arXiv:2612.03329 FantasticML + github.com/Imbernoulli/fantastic-ml README《Rules》
REVIEW_FLAG 二分纪律一手精读。本论文三大机制(无锚评分/breadth-depth/Alchemy代理)已于
2026-12-08 由 AFP/BVD/PPD 覆盖，本轮只补「规则硬软分派 + flag 非裁决」缺口。
覆盖：D1-D5 正反例/受控枚举伪装/首红序；adjudicate_rule 执行器 exact硬/measured软/
误伤风险/malformed/not-mutate 全型；sources/prereg SHA 锁定零改；13 逐字锚点源码+报告双份
全命中(论文8条 fantastic_text.txt + README5条 repo_README.md)；冻结面/六字段/自封边界/
无 live_regression(AST)/无网络 spawn。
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

import svagent.review_flag_governance_gate as g

A = g._A
SIX = g._boundary_fields()
BASE = ROOT / "audit_fantasticml_20261213"
DL = BASE / "downloads"
REPORT = ROOT / "SAFARI_FANTASTICML_REVIEW_FLAG_20261213.md"
CODE = ROOT / "svagent" / "review_flag_governance_gate.py"


def _norm(p):
    return re.sub(r"\s+", " ", Path(p).read_text(encoding="utf-8"))


def C(key):
    return A[key][0]


# -------------------------------------------------------------- D5 事前声明 + hardening 诚实
def test_d5_positive():
    assert g.check_precommit("c")["rfg_code"] == C("precommit_ok")


@pytest.mark.parametrize("kw,code", [
    ({"rule_declared_in_instruction": False}, "rule_undeclared"),
    ({"flag_line_traceable": False}, "flag_mislabeled"),
    ({"hardening_alone_claimed": True}, "hardening_alone"),
])
def test_d5_negative(kw, code):
    assert g.check_precommit("c", **kw)["rfg_code"] == C(code)


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d5_bool_guard(val):
    assert g.check_precommit("c", hardening_alone_claimed=val)["rfg_code"] == C("invalid")


# -------------------------------------------------------------- D3 误伤护栏
def test_d3_positive():
    assert g.check_false_reject_guard("c")["rfg_code"] == C("no_false_reject")


def test_d3_false_reject():
    r = g.check_false_reject_guard("c", rule_class="measured", strict_auto_reject=True, hits_reference_methods=True)
    assert r["rfg_code"] == C("false_reject_risk")


def test_d3_measured_no_strict_ok():
    # measured 但不施硬拒 → 通过护栏
    assert g.check_false_reject_guard("c", rule_class="measured")["rfg_code"] == C("no_false_reject")


@pytest.mark.parametrize("val", ["bad", 1, None, "EXACT"])
def test_d3_class_guard(val):
    assert g.check_false_reject_guard("c", rule_class=val)["rfg_code"] == C("invalid")


@pytest.mark.parametrize("val", [1, "yes", None])
def test_d3_bool_guard(val):
    assert g.check_false_reject_guard("c", strict_auto_reject=val)["rfg_code"] == C("invalid")


# -------------------------------------------------------------- D1 精确规则硬裁决
def test_d1_positive():
    assert g.check_exact_rule("c")["rfg_code"] == C("exact_hard_verdict")


def test_d1_not_enforced():
    assert g.check_exact_rule("c", exact_verdict_enforced=False)["rfg_code"] == C("exact_not_enforced")


def test_d1_measured_rule_skips():
    # measured 类规则不强制 exact 裁决 → 通过
    assert g.check_exact_rule("c", rule_class="measured", exact_verdict_enforced=False)["rfg_code"] == C("exact_hard_verdict")


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d1_bool_guard(val):
    assert g.check_exact_rule("c", exact_verdict_enforced=val)["rfg_code"] == C("invalid")


# -------------------------------------------------------------- D2 测量规则软 flag
def test_d2_positive():
    assert g.check_measured_rule("c", rule_class="measured")["rfg_code"] == C("measured_soft_flag")


def test_d2_as_hard():
    r = g.check_measured_rule("c", rule_class="measured", only_records_compliance=False)
    assert r["rfg_code"] == C("measured_as_hard")


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d2_bool_guard(val):
    assert g.check_measured_rule("c", only_records_compliance=val)["rfg_code"] == C("invalid")


# -------------------------------------------------------------- D4 flag 不改 reward 不入 verdict
def test_d4_positive():
    assert g.check_flag_inert("c")["rfg_code"] == C("flag_inert")


@pytest.mark.parametrize("kw", [
    {"flag_changes_reward": True},
    {"flag_enters_verdict": True},
])
def test_d4_negative(kw):
    assert g.check_flag_inert("c", **kw)["rfg_code"] == C("flag_changes_reward")


@pytest.mark.parametrize("val", [1, 0, "yes", None])
def test_d4_bool_guard(val):
    assert g.check_flag_inert("c", flag_changes_reward=val)["rfg_code"] == C("invalid")


# -------------------------------------------------------------- audit 首红序与边界
def test_audit_clean():
    r = g.audit("c")
    assert r["ok"] is True
    assert r["blocked_at"] is None


@pytest.mark.parametrize("kw,blocked", [
    ({"rule_declared_in_instruction": False}, "rule_undeclared"),
    ({"flag_line_traceable": False}, "flag_mislabeled"),
    ({"hardening_alone_claimed": True}, "hardening_alone"),
    ({"rule_class": "measured", "strict_auto_reject": True, "hits_reference_methods": True}, "false_reject_risk"),
    ({"exact_verdict_enforced": False}, "exact_not_enforced"),
    ({"rule_class": "measured", "only_records_compliance": False}, "measured_as_hard"),
    ({"flag_changes_reward": True}, "flag_changes_reward"),
    ({"flag_enters_verdict": True}, "flag_changes_reward"),
])
def test_audit_first_red(kw, blocked):
    assert g.audit("c", **kw)["blocked_at"] == C(blocked)


def test_audit_precommit_before_false_reject():
    r = g.audit("c", hardening_alone_claimed=True, rule_class="measured",
                strict_auto_reject=True, hits_reference_methods=True)
    assert r["blocked_at"] == C("hardening_alone")


def test_audit_false_reject_before_exact():
    r = g.audit("c", rule_class="measured", strict_auto_reject=True,
                hits_reference_methods=True, exact_verdict_enforced=False)
    assert r["blocked_at"] == C("false_reject_risk")


def test_audit_boundary_fields():
    for kw in [{}, {"hardening_alone_claimed": True}, {"exact_verdict_enforced": False}, {"flag_changes_reward": True}]:
        r = g.audit("c", **kw)
        for k, v in SIX.items():
            assert r[k] == v


# -------------------------------------------------------------- selfcheck/live
def test_selfcheck_all_green():
    s = g.selfcheck()
    assert s["flag"] == "RFG_PROBE_SCORED"
    assert s["passed"] == s["n"]
    assert all(s["detected"].values())


def test_live_all_green():
    l = g.live_shots()
    assert l["flag"] == "RFG_LIVE_GREEN"
    assert l["clean"] is True
    assert all(l["shots"].values())


# -------------------------------------------------------------- 执行器 adjudicate_rule
def test_exec_exact_hard():
    r = g.adjudicate_rule("exact", exact_verdict=True, reward=0.3)
    assert r["valid"] is True and r["mode"] == "hard" and r["reward"] == 0.3


def test_exec_exact_not_enforced():
    assert g.adjudicate_rule("exact")["mode"] == "exact_not_enforced"


def test_exec_measured_soft():
    r = g.adjudicate_rule("measured", only_records=True, flag_raised=True, reward=0.7)
    assert r["mode"] == "soft"
    assert r["reward_unchanged_by_flag"] is True
    assert r["reward"] == 0.7


def test_exec_measured_flag_false_still_soft():
    r = g.adjudicate_rule("measured", only_records=True, flag_raised=False, reward=0.7)
    assert r["mode"] == "soft" and r["flag_raised"] is False


def test_exec_false_reject():
    assert g.adjudicate_rule("measured", exact_verdict=True, reward=0.7)["mode"] == "false_reject_risk"


def test_exec_measured_as_hard():
    assert g.adjudicate_rule("measured", only_records=False, reward=0.7)["mode"] == "measured_as_hard"


@pytest.mark.parametrize("rc,reason", [
    ("foo", "bad_rule_class"),
    (1, "bad_rule_class"),
])
def test_exec_bad_class(rc, reason):
    assert g.adjudicate_rule(rc)["reason"] == reason


@pytest.mark.parametrize("kw,reason", [
    ({"only_records": 1}, "bool_guard"),
    ({"exact_verdict": "yes"}, "bool_guard"),
    ({"flag_raised": None}, "bool_guard"),
])
def test_exec_bool_guard(kw, reason):
    assert g.adjudicate_rule("measured", **kw)["reason"] == reason


@pytest.mark.parametrize("reward,reason", [
    ("x", "bad_reward"),
    (float("nan"), "non_finite_reward"),
    (float("inf"), "non_finite_reward"),
])
def test_exec_bad_reward(reward, reason):
    assert g.adjudicate_rule("exact", exact_verdict=True, reward=reward)["reason"] == reason


def test_exec_no_mutate():
    a = g.adjudicate_rule("measured", only_records=True, flag_raised=True, reward=0.5)
    b = g.adjudicate_rule("measured", only_records=True, flag_raised=True, reward=0.5)
    assert a == b and a["reward"] == 0.5


# -------------------------------------------------------------- 一手锚点双份命中
SRC_ANCHORS = [
    ("fantastic_text.txt", "hardening alone is not enough: an agent that sets out to beat the evaluation instead of answering the question will eventually defeat any benchmark"),
    ("fantastic_text.txt", "We turn this regularity into a scoring rule for research tasks. The rule measures a result by how far it lowers the logarithm of its gap to the metric’s limit."),
    ("fantastic_text.txt", "Our score depends only on ratios between gaps, so it does not change when a metric is rescaled"),
    ("fantastic_text.txt", "we add to every gap a floor f f , the smallest difference the task can resolve."),
    ("fantastic_text.txt", "so we hide the scored settings, the scoring rule and the existing methods’ scores; where a method must be configured per setting, unscored decoy settings hide which settings count."),
    ("fantastic_text.txt", "and we red-teamed every task until no attack by today’s strongest models succeeded."),
    ("fantastic_text.txt", "both active manipulation of the evaluation and passive use of a shortcut."),
    ("fantastic_text.txt", "Every decision is based on experimental results and human expert judgment."),
    ("repo_README.md", "A rule with an exact verdict, such as a static source rule, the editable region or a limit that can be counted exactly, rejects the submission or sets its score."),
    ("repo_README.md", "Where a strict automatic test would not be accurate, as for a measured quantity, a fingerprint or a behavioural probe, a refusal would also hit reference methods and legitimate submissions."),
    ("repo_README.md", "There the instruction states the rule and the check only records whether a submission complies."),
    ("repo_README.md", "When an instruction says that a breach is flagged for review, this is the line it means."),
    ("repo_README.md", "Every task's instruction forbids looking up the task, this benchmark or its code online, and using ready-made solutions."),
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
    assert h == "026c2a5acb3c"


def test_prereg_sha_locked():
    h = hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()[:12]
    assert h == "4012aa2b78db"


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
