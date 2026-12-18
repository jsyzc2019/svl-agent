"""ADET 探针守卫测试（agentic 科学发现证据分级纪律，候选探针）。

纪律：prereg SHA 锁于编译前 + 两源 SHA + 14 锚点逐字命中 + 类型伪装 + 短路顺序 +
六字段固定 + AST 自审（禁 os/open/network/spawn、禁 _LAZY/live_regression）。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.agentic_discovery_evidence_tier_gate import (
    AgenticDiscoveryVerdict,
    audit,
    check_agentic_discovery_evidence_tier,
    live_checks,
    selfcheck,
)

ROOT = "/workspace"
RESDIR = os.path.join(ROOT, "research_genome_gazing_20261218")
MOD = os.path.join(ROOT, "svagent", "agentic_discovery_evidence_tier_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _v(**kw):
    return check_agentic_discovery_evidence_tier("s", **kw)


# ---- prereg / 源 / 锚点保真 ----

def test_prereg_sha_locked():
    h = hashlib.sha256(open(os.path.join(RESDIR, "prereg.json"), "rb").read()).hexdigest()[:8]
    assert h == "b358fe7b", h


def test_prereg_not_future_and_before_compile():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    enrolled = datetime.datetime.strptime(d["enrolled_at_local"], "%Y-%m-%d %H:%M:%S %Z").replace(
        tzinfo=datetime.timezone(datetime.timedelta(hours=8)))
    assert enrolled <= now
    assert ("编译前" in d["lock_intent"]) or ("编译之前" in d["lock_intent"])


def test_sources_sha_all_equal():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    # §4S719 补全 Genome Gazing 后 4 章（CHAPTERS_V_VIII_CATALOG / METHODOLOGY_DETAILS_V_VIII），
    # 一手取证源由 2→4（SHA 逐个校验见下方循环，非放水）。
    assert len(src["sources"]) == 4
    for s in src["sources"]:
        full = os.path.join(ROOT, s["path"])
        assert hashlib.sha256(open(full, "rb").read()).hexdigest() == s["sha256"], s["path"]


def test_anchors_all_hit_verbatim():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    body = "".join(open(os.path.join(ROOT, f), encoding="utf-8").read()
                   for f in a["source_files"])
    assert len(a["anchors"]) == 14
    missing = [x["id"] for x in a["anchors"] if x["text"] not in body]
    assert missing == [], missing


# ---- R1 conjecture_layer ----

def test_r1_conflated():
    assert _v(conjecture_layer="conflated_with_confirmed").code == "ADET.CONFLATED_WITH_CONFIRMED"


def test_r1_nolabel():
    assert _v(conjecture_layer="no_status_label").code == "ADET.NO_STATUS_LABEL"


def test_r1_noevidence():
    assert _v(conjecture_layer="evidence_level_absent").code == "ADET.EVIDENCE_LEVEL_ABSENT"


# ---- R2 prereg_scope ----

def test_r2_explore_as_prereg():
    assert _v(prereg_scope="exploratory_as_preregistered").code == "ADET.EXPLORATORY_AS_PREREG"


def test_r2_unlabeled():
    assert _v(prereg_scope="all_unlabeled").code == "ADET.ALL_UNLABELED"


def test_r2_absent():
    assert _v(prereg_scope="prereg_absent").code == "ADET.PREREG_ABSENT"


# ---- R3 chance_control ----

def test_r3_baseline_only():
    assert _v(chance_control="baseline_only").code == "ADET.BASELINE_ONLY"


def test_r3_control_only():
    assert _v(chance_control="control_only").code == "ADET.CONTROL_ONLY"


def test_r3_none():
    assert _v(chance_control="no_baseline_no_control").code == "ADET.NO_BASELINE_NO_CONTROL"


# ---- R4 competing_version ----

def test_r4_undisclosed():
    assert _v(competing_version="competing_undisclosed").code == "ADET.COMPETING_UNDISCLOSED"


def test_r4_noversion():
    assert _v(competing_version="no_version").code == "ADET.NO_VERSION"


def test_r4_neither():
    assert _v(competing_version="neither").code == "ADET.NEITHER"


# ---- R0 类型守卫（含真 bool 伪装）----

@pytest.mark.parametrize("kw", [
    {"subject_override": 123},
    {"conjecture_layer": None},
    {"prereg_scope": True},
    {"chance_control": 1},
    {"competing_version": "whatever"},
    {"conjecture_layer": True},
])
def test_r0_invalid(kw):
    kw = dict(kw)
    subj = kw.pop("subject_override", "s")
    r = check_agentic_discovery_evidence_tier(subj, **kw)
    assert r.code == "ADET.INVALID_INPUT"


# ---- 短路顺序 ----

def test_short_r0_over_r1():
    r = check_agentic_discovery_evidence_tier("s", conjecture_layer=True, prereg_scope="all_unlabeled")
    assert r.code == "ADET.INVALID_INPUT"


def test_short_r1_over_r2():
    assert _v(conjecture_layer="no_status_label", prereg_scope="all_unlabeled").code == "ADET.NO_STATUS_LABEL"


def test_short_r2_over_r3():
    assert _v(prereg_scope="all_unlabeled", chance_control="baseline_only").code == "ADET.ALL_UNLABELED"


def test_short_r3_over_r4():
    assert _v(chance_control="baseline_only", competing_version="neither").code == "ADET.BASELINE_ONLY"


# ---- 六字段 / OK / 结构 ----

def test_ok():
    r = _v()
    assert r.verdict == "ok"
    assert r.code == "ADET.EVIDENCE_TIER_SCORED"


def test_six_fields_ok_and_flag():
    assert audit(_v())["six_fields"] == SIX
    assert audit(_v(competing_version="neither"))["six_fields"] == SIX


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, AgenticDiscoveryVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"


def test_selfcheck_all_green():
    sc = selfcheck()
    assert sc["passed"] == sc["total"] == 26
    assert sc["failed"] == []


def test_live_checks_structure():
    lc = live_checks()
    assert lc["ok_code"] == "ADET.EVIDENCE_TIER_SCORED"
    assert lc["ok_verdict"] == "ok"
    assert lc["selfcheck_total"] == 26
    assert lc["six_fields"] == SIX


def test_determinism():
    assert audit(_v()) == audit(_v())


# ---- AST 无网络/spawn/文件 IO ----

def test_probe_ast_no_network_no_spawn_no_write():
    import svagent.agentic_discovery_evidence_tier_gate as mod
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
    import svagent.agentic_discovery_evidence_tier_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")
