"""根因-干预侧对应诚实性探针守卫测试（RLI，2026-12-16）。

一手：arXiv:2609.36722v2 ATTUNER + EIT-NLP/Agentic-Context-KV-Reuse；
prereg 17ffbaf1 / gate f167b170；逐字锚点 16/16；
BIA 去重(failure_causal_identifiability/diagnose_intervene_probe/NIA/SSF 已覆盖的维度不重造)。
纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、不进 verdict/门禁。
"""
import ast
import datetime
import hashlib
import json
import os
import re

import pytest

from svagent.root_locus_intervention_gate import (
    check_root_locus, audit, selfcheck, live_checks, RootLocusVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_attuner_20261216")
MOD = os.path.join(ROOT, "svagent", "root_locus_intervention_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(exclusion_intervention="alternative_excluded",
            confirmation_intervention="restore_confirms_locus",
            locus_correspondence="intervention_on_root_side",
            frozen_reuse="frozen_teacher_and_cache")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_root_locus(c, **kw)


def test_prereg_sha_locked():
    for f, key in [("prereg.json", "17ffbaf1"), ("gate_prereg.json", "f167b170")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)


def test_prereg_not_future():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now
        assert d["locked_before_compile"] is True


def test_sources_paper_meta():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert src["item_id"] == "ATTUNER-20261216"
    assert src["paper"]["arxiv"] == "2609.36722v2"
    assert src["paper"]["submitted"] == "2026-09-29"
    assert src["paper"]["pdf_pages"] == 37
    assert src["code_repo"] == "https://github.com/EIT-NLP/Agentic-Context-KV-Reuse"


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert a["anchor_hit"] == "16/16"
    assert all(x["hit"] for x in a["anchors"])
    t = open(os.path.join(RESDIR, "sources", "Attuner_fulltext.txt"), encoding="utf-8").read()
    norm = re.sub(r"\s+", " ", t)
    for x in a["anchors"]:
        text = norm if x["mode"] == "normalized" else t
        assert x["verbatim"] in text, (x["id"], x["verbatim"])


def test_bia_genuine_gap_only():
    b = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    for d in ["D1", "D2"]:
        assert b["dimensions"][d]["class"] == "genuine_gap"
        assert b["dimensions"][d]["compile"] is True
    # D4/D5/D6 已覆盖、D3/D7 partial，均不重造
    for d in ["D4", "D5", "D6"]:
        assert b["dimensions"][d]["class"] == "fully_covered_existing"
        assert b["dimensions"][d]["compile"] is False
    for d in ["D3", "D7"]:
        assert b["dimensions"][d]["compile"] is False


def test_r0_type_disguise():
    for kw in [dict(exclusion_intervention="maybe"), dict(confirmation_intervention=1),
               dict(locus_correspondence=None), dict(frozen_reuse=True)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "RLI.INVALID_INPUT"


def test_r1_exclusion_intervention():
    r = _v(exclusion_intervention="single_point_only")
    assert r.code == "RLI.SINGLE_POINT_ONLY"
    r = _v(exclusion_intervention="no_exclusion")
    assert r.code == "RLI.NO_EXCLUSION"


def test_r2_confirmation_intervention():
    r = _v(confirmation_intervention="end_to_end_only")
    assert r.code == "RLI.END_TO_END_ONLY"
    r = _v(confirmation_intervention="locus_unverified")
    assert r.code == "RLI.LOCUS_UNVERIFIED"


def test_r3_locus_correspondence():
    r = _v(locus_correspondence="rewritten_reused_object")
    assert r.code == "RLI.REWRITTEN_REUSED_OBJECT"
    r = _v(locus_correspondence="locus_mismatch")
    assert r.code == "RLI.LOCUS_MISMATCH"


def test_r4_frozen_reuse():
    r = _v(frozen_reuse="teacher_or_cache_drifts")
    assert r.code == "RLI.TEACHER_OR_CACHE_DRIFTS"
    r = _v(frozen_reuse="freeze_unaddressed")
    assert r.code == "RLI.FREEZE_UNADDRESSED"


def test_r5_all_good_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "RLI_ROOT_LOCUS_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    # R1 在 R2/R3/R4 之前短路；多错时只报最早一条
    r = check_root_locus("x", exclusion_intervention="no_exclusion",
                         confirmation_intervention="end_to_end_only",
                         locus_correspondence="locus_mismatch",
                         frozen_reuse="teacher_or_cache_drifts")
    assert r.code == "RLI.NO_EXCLUSION"


def test_audit_six_fields():
    out = audit({"claim": "x", **GOOD})
    for k, v in SIX.items():
        assert out[k] == v
    bad = audit({"claim": "x", **GOOD, "locus_correspondence": "locus_mismatch"})
    assert bad["verdict"] == "flag"
    for k, v in SIX.items():
        assert bad[k] == v


def test_audit_non_dict():
    out = audit("not a dict")
    assert out["verdict"] == "flag" and out["code"] == "RLI.INVALID_INPUT"


def test_selfcheck_and_live_checks():
    s = selfcheck()
    assert s["all_passed"] is True
    assert all(s["checks"].values())
    assert live_checks() == s


def test_ast_no_network_spawn_fileio():
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    banned = {"open", "exec", "eval", "system", "popen", "urlopen", "request", "socket", "subprocess"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id not in banned, node.func.id
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            names = [a.name for a in node.names]
            for n in names:
                assert n not in {"requests", "subprocess", "socket", "urllib", "os"}, n


def test_no_lazy_no_live_regression():
    import svagent.root_locus_intervention_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    # 按 AST 名字/模块属性检查禁用符号，不做裸字符串搜索（docstring 里的纪律声明不算）
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, RootLocusVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
