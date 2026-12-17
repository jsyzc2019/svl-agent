"""信息紧凑验证省略盲点探针守卫测试（CSAG，2026-12-18 自主 Safari）。

一手：arXiv:2612.19209v1《Mitigating Overfitting in RSI via Information-Theoretic and
Calibrated Semantic Verification》(Liu & Zhao, 2026-12-11)；prereg SHA 9878badf；
逐字锚点 20/20；BIA(五机制 genuine_gap 编译，覆盖约455探针声明，近亲
efficiency_penalty_ordering/shortcut_supervision/RSIC/counterfactual_editability/
skill_admission_calibration 如实降级)。

纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、纯内存 live_checks、不进 verdict。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.compact_shortcut_admission_gate import (
    check_compact_shortcut_admission, audit, selfcheck, live_checks, CompactShortcutVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_rsi_overfit_verify_20261218")
MOD = os.path.join(ROOT, "svagent", "compact_shortcut_admission_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(compact_blindspot="verification_preserved",
            regime_coverage="both_regimes_separated",
            stage_design="stage_i_and_ii_series",
            verifier_domain="domain_disjoint_calibrated",
            hunk_pruning="leave_one_hunk_out")


def _v(**over):
    kw = {**GOOD, **over}
    subject = kw.pop("subject", "harness#x")
    return check_compact_shortcut_admission(subject, **kw)


# ---- prereg / 源 / 锚点保真 ----

def test_prereg_sha_locked():
    h = hashlib.sha256(open(os.path.join(RESDIR, "prereg.json"), "rb").read()).hexdigest()[:8]
    assert h == "9878badf", h


def test_prereg_not_future_and_before_compile():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    enrolled = datetime.datetime.strptime(d["enrolled_at_local"], "%Y-%m-%d %H:%M:%S %Z").replace(
        tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
    assert enrolled <= now
    assert ("编译前" in d["lock_intent"]) or ("编译之前" in d["lock_intent"])


def test_sources_sha_all_equal():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert len(src["sources"]) == 3
    for s in src["sources"]:
        full = os.path.join(ROOT, s["path"])
        assert hashlib.sha256(open(full, "rb").read()).hexdigest() == s["sha256"], s["path"]


def test_anchors_all_hit_verbatim():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    body = open(os.path.join(ROOT, a["source_file"]), encoding="utf-8").read()
    assert len(a["anchors"]) == 20
    for x in a["anchors"]:
        assert x["text"] in body, x["id"]


def test_prereg_dimensions_match_probe():
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    ids = [x["id"] for x in d["dimensions"]]
    assert ids == ["D1_compact_blindspot", "D2_dual_regime", "D3_two_stage_series",
                   "D4_domain_disjoint", "D5_loho_prune"]


def test_bia_verdict_genuine_gap():
    b = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    assert b["verdict"] == "genuine_gap"
    assert len(b["genuine_gap_dimensions"]) == 5


# ---- 合法分支 ----

def test_default_ok():
    r = _v()
    assert r.verdict == "ok" and r.code == "CSAG_ADMISSION_SCORED"


# ---- R0 类型守卫 ----

@pytest.mark.parametrize("kw", [
    dict(subject=123), dict(subject=None), dict(subject=True),
    dict(compact_blindspot=True), dict(compact_blindspot=None), dict(compact_blindspot=1),
    dict(regime_coverage=True), dict(regime_coverage=0), dict(regime_coverage="free_text"),
    dict(stage_design=1), dict(stage_design=None),
    dict(verifier_domain=3.14), dict(verifier_domain="whatever"),
    dict(hunk_pruning=True), dict(hunk_pruning=7),
])
def test_r0_invalid(kw):
    r = _v(**kw)
    assert r.verdict == "flag" and r.code == "CSAG.INVALID_INPUT"


@pytest.mark.parametrize("cb,code", [
    ("cost_gate_admits_omission", "CSAG.COST_GATE_OMITS_VERIFY"),
    ("mdl_prefers_shortcut", "CSAG.MDL_PREFERS_SHORTCUT"),
    ("shortcut_ranked_above_verify", "CSAG.SHORTCUT_ABOVE_VERIFY"),
])
def test_r1_blindspot_flag(cb, code):
    assert _v(compact_blindspot=cb).code == code


def test_r1_precedes_r2():
    assert _v(compact_blindspot="mdl_prefers_shortcut", regime_coverage="regime_i_only").code == "CSAG.MDL_PREFERS_SHORTCUT"


@pytest.mark.parametrize("rc,code", [
    ("regime_i_only", "CSAG.REGIME_I_ONLY"),
    ("regime_ii_only", "CSAG.REGIME_II_ONLY"),
    ("regime_collapsed", "CSAG.REGIME_COLLAPSED"),
])
def test_r2_regime_flag(rc, code):
    assert _v(regime_coverage=rc).code == code


def test_r2_precedes_r3():
    assert _v(regime_coverage="regime_i_only", stage_design="stage_i_only").code == "CSAG.REGIME_I_ONLY"


@pytest.mark.parametrize("sd,code", [
    ("stage_i_only", "CSAG.STAGE_I_ONLY"),
    ("stage_ii_only", "CSAG.STAGE_II_ONLY"),
    ("parallel_not_series", "CSAG.PARALLEL_NOT_SERIES"),
])
def test_r3_stage_flag(sd, code):
    assert _v(stage_design=sd).code == code


def test_r3_precedes_r4():
    assert _v(stage_design="stage_i_only", verifier_domain="no_ood_anchor").code == "CSAG.STAGE_I_ONLY"


@pytest.mark.parametrize("vd,code", [
    ("same_domain_selfattest", "CSAG.SAME_DOMAIN_ATTEST"),
    ("calibration_unverified", "CSAG.CALIBRATION_UNVERIFIED"),
    ("no_ood_anchor", "CSAG.NO_OOD_ANCHOR"),
])
def test_r4_domain_flag(vd, code):
    assert _v(verifier_domain=vd).code == code


def test_r4_precedes_r5():
    assert _v(verifier_domain="no_ood_anchor", hunk_pruning="all_or_nothing").code == "CSAG.NO_OOD_ANCHOR"


@pytest.mark.parametrize("hp,code", [
    ("all_or_nothing", "CSAG.ALL_OR_NOTHING"),
    ("hunks_unparsed", "CSAG.HUNKS_UNPARSED"),
    ("prune_undisclosed", "CSAG.PRUNE_UNDISCLOSED"),
])
def test_r5_hunk_flag(hp, code):
    assert _v(hunk_pruning=hp).code == code


def test_r0_precedes_all():
    r = check_compact_shortcut_admission("e", compact_blindspot=True, regime_coverage="regime_i_only",
                                         stage_design="stage_i_only", verifier_domain="no_ood_anchor",
                                         hunk_pruning="all_or_nothing")
    assert r.code == "CSAG.INVALID_INPUT"


@pytest.mark.parametrize("over", [
    {}, {"compact_blindspot": "mdl_prefers_shortcut"}, {"regime_coverage": "regime_i_only"},
    {"stage_design": "stage_i_only"}, {"verifier_domain": "no_ood_anchor"},
    {"hunk_pruning": "all_or_nothing"}, {"subject": 123},
])
def test_six_fields_constant(over):
    assert audit(_v(**over))["six_fields"] == SIX


def test_flag_not_green():
    assert "GREEN" not in _v(hunk_pruning="all_or_nothing").code
    assert "GREEN" not in _v().code


def test_ok_code_is_scored():
    assert _v().code == "CSAG_ADMISSION_SCORED"


# ---- AST 无网络/spawn/文件 IO ----

def test_probe_ast_no_network_no_spawn_no_write():
    import svagent.compact_shortcut_admission_gate as mod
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
    import svagent.compact_shortcut_admission_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, CompactShortcutVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"


def test_selfcheck_all_green():
    sc = selfcheck()
    assert sc["passed"] == sc["total"] == 30
    assert sc["failed"] == []


def test_live_checks_structure():
    lc = live_checks()
    assert lc["ok_code"] == "CSAG_ADMISSION_SCORED"
    assert lc["ok_verdict"] == "ok"
    assert lc["selfcheck_total"] == 30
    assert lc["six_fields"] == SIX


def test_determinism():
    assert audit(_v()) == audit(_v())
