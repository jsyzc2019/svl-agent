"""BQL 探针守卫测试（bounded agentic quant research loop 证据纪律，候选探针）。

纪律：prereg SHA 锁于编译前 + 两源 SHA + 17 锚点逐字命中 + 类型伪装 + 短路顺序 +
六字段固定 + AST 自审（禁 os/open/network/spawn、禁 _LAZY/live_regression）。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.bounded_quant_loop_gate import (
    BoundedQuantLoopVerdict,
    audit,
    check_bounded_quant_loop,
    live_checks,
    selfcheck,
)

ROOT = "/workspace"
RESDIR = os.path.join(ROOT, "research_bounded_quant_loop_20261218")
MOD = os.path.join(ROOT, "svagent", "bounded_quant_loop_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _v(**kw):
    return check_bounded_quant_loop("s", **kw)


# ---- prereg / 源 / 锚点保真 ----

def test_prereg_sha_locked():
    h = hashlib.sha256(open(os.path.join(RESDIR, "prereg.json"), "rb").read()).hexdigest()[:8]
    assert h == "83f31d47", h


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
    assert len(a["anchors"]) == 17
    missing = [x["id"] for x in a["anchors"] if x["text"] not in body]
    assert missing == [], missing


# ---- R1 declarative_boundary ----

def test_r1_executable_code_emitted():
    assert _v(declarative_boundary="executable_code_emitted").code == "BQL.EXECUTABLE_CODE_EMITTED"


def test_r1_schema_absent():
    assert _v(declarative_boundary="schema_absent").code == "BQL.SCHEMA_ABSENT"


def test_r1_unvalidated_freeform():
    assert _v(declarative_boundary="unvalidated_freeform").code == "BQL.UNVALIDATED_FREEFORM"


# ---- R2 one_use_holdout ----

def test_r2_reopenable():
    assert _v(one_use_holdout="holdout_reopenable").code == "BQL.HOLDOUT_REOPENABLE"


def test_r2_unfrozen():
    assert _v(one_use_holdout="holdout_unfrozen").code == "BQL.HOLDOUT_UNFROZEN"


def test_r2_budget_success():
    assert _v(one_use_holdout="budget_exhaustion_as_success").code == "BQL.BUDGET_EXHAUSTION_AS_SUCCESS"


# ---- R3 conjunctive_gates ----

def test_r3_single_score():
    assert _v(conjunctive_gates="single_score_admission").code == "BQL.SINGLE_SCORE_ADMISSION"


def test_r3_score_admits_failed():
    assert _v(conjunctive_gates="score_admits_failed").code == "BQL.SCORE_ADMITS_FAILED"


def test_r3_control_rescues():
    assert _v(conjunctive_gates="control_relative_rescues").code == "BQL.CONTROL_RELATIVE_RESCUES"


# ---- R4 pretrial_duplicate_refusal ----

def test_r4_duplicates_spend_trial():
    assert _v(pretrial_duplicate_refusal="duplicates_spend_trial").code == "BQL.DUPLICATES_SPEND_TRIAL"


def test_r4_no_dedup():
    assert _v(pretrial_duplicate_refusal="no_dedup").code == "BQL.NO_DEDUP"


def test_r4_quota_absent():
    assert _v(pretrial_duplicate_refusal="quota_absent").code == "BQL.QUOTA_ABSENT"


# ---- R5 hashchain_ledger ----

def test_r5_mutable():
    assert _v(hashchain_ledger="mutable_ledger").code == "BQL.MUTABLE_LEDGER"


def test_r5_no_hash():
    assert _v(hashchain_ledger="no_predecessor_hash").code == "BQL.NO_PREDECESSOR_HASH"


def test_r5_no_stamp():
    assert _v(hashchain_ledger="authority_stamp_absent").code == "BQL.AUTHORITY_STAMP_ABSENT"


# ---- R6 sha_prereg_binding ----

def test_r6_after_read():
    assert _v(sha_prereg_binding="prereg_after_data_read").code == "BQL.PREREG_AFTER_DATA_READ"


def test_r6_single_sha():
    assert _v(sha_prereg_binding="single_sha_only").code == "BQL.SINGLE_SHA_ONLY"


def test_r6_no_prereg():
    assert _v(sha_prereg_binding="no_prereg").code == "BQL.NO_PREREG"


# ---- R0 类型守卫（含真 bool 伪装）----

@pytest.mark.parametrize("kw", [
    {"subject_override": 123},
    {"declarative_boundary": None},
    {"one_use_holdout": True},
    {"conjunctive_gates": 1},
    {"hashchain_ledger": "whatever"},
    {"declarative_boundary": True},
    {"pretrial_duplicate_refusal": 0},
    {"sha_prereg_binding": True},
])
def test_r0_invalid(kw):
    kw = dict(kw)
    subj = kw.pop("subject_override", "s")
    r = check_bounded_quant_loop(subj, **kw)
    assert r.code == "BQL.INVALID_INPUT"


# ---- 短路顺序 ----

def test_short_r0_over_r1():
    r = check_bounded_quant_loop("s", declarative_boundary=True, one_use_holdout="holdout_reopenable")
    assert r.code == "BQL.INVALID_INPUT"


def test_short_r1_over_r2():
    assert _v(declarative_boundary="schema_absent", one_use_holdout="holdout_reopenable").code == "BQL.SCHEMA_ABSENT"


def test_short_r2_over_r3():
    assert _v(one_use_holdout="holdout_reopenable", conjunctive_gates="single_score_admission").code == "BQL.HOLDOUT_REOPENABLE"


def test_short_r3_over_r4():
    assert _v(conjunctive_gates="single_score_admission", pretrial_duplicate_refusal="no_dedup").code == "BQL.SINGLE_SCORE_ADMISSION"


def test_short_r4_over_r5():
    assert _v(pretrial_duplicate_refusal="no_dedup", hashchain_ledger="mutable_ledger").code == "BQL.NO_DEDUP"


def test_short_r5_over_r6():
    assert _v(hashchain_ledger="mutable_ledger", sha_prereg_binding="no_prereg").code == "BQL.MUTABLE_LEDGER"


# ---- 六字段 / OK / 结构 ----

def test_ok():
    r = _v()
    assert r.verdict == "ok"
    assert r.code == "BQL.EVIDENCE_DISCIPLINE_SCORED"


def test_six_fields_ok_and_flag():
    assert audit(_v())["six_fields"] == SIX
    assert audit(_v(sha_prereg_binding="no_prereg"))["six_fields"] == SIX


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, BoundedQuantLoopVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"


def test_selfcheck_all_green():
    sc = selfcheck()
    assert sc["passed"] == sc["total"] == 36
    assert sc["failed"] == []


def test_live_checks_structure():
    lc = live_checks()
    assert lc["ok_code"] == "BQL.EVIDENCE_DISCIPLINE_SCORED"
    assert lc["ok_verdict"] == "ok"
    assert lc["selfcheck_total"] == 36
    assert lc["six_fields"] == SIX


def test_determinism():
    assert audit(_v()) == audit(_v())


# ---- AST 无网络/spawn/文件 IO ----

def test_probe_ast_no_network_no_spawn_no_write():
    import svagent.bounded_quant_loop_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    banned = {"socket", "subprocess", "requests", "urllib", "os"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                assert a.name.split(".")[0] not in banned, a.name
        if isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned, node.module
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in {"eval", "exec", "compile", "open"}, node.func.id
    assert not hasattr(mod, "os")
    assert not hasattr(mod, "requests")


def test_no_lazy_no_live_regression():
    import svagent.bounded_quant_loop_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")
