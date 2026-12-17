"""研究记录审计的证据纪律探针守卫测试（RRAD，2026-12-17 自主 Safari）。

一手：arXiv:2612.23467v1 FalseLead；prereg f89e42dd / gate b69a5343；逐字锚点 15/15；
BIA(A/B/D genuine_gap 编译，C judge耦合/自评 fully_covered 降级不重造，覆盖 450 探针声明)。
纪律：受控枚举+真 bool、R0 短路、六字段固定、AST 无网络/spawn/文件IO、不进 verdict。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.research_record_audit_discipline_gate import (
    check_research_record_audit, audit, selfcheck, live_checks, AuditDisciplineVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_falselead_20261217")
MOD = os.path.join(ROOT, "svagent", "research_record_audit_discipline_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(evidence_as_of="cutoff_scoped", finding_type="contradicted",
            fp_fn_parity=True, adversarial_refuted=True)


def _v(**over):
    kw = {**GOOD, **over}
    subject = kw.pop("subject", "x")
    return check_research_record_audit(subject, **kw)


def test_prereg_sha_locked():
    for f, key in [("prereg.json", "f89e42dd"), ("gate_prereg.json", "b69a5343")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)


def test_prereg_not_future():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now
        assert d["locked_before_compile"] is True


def test_sources_sha_all_equal():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert src["paper"]["arxiv"] == "2612.23467v1"
    assert len(src["sources"]) == 3
    for s in src["sources"]:
        h = hashlib.sha256(open(os.path.join(ROOT, s["path"]), "rb").read()).hexdigest()
        assert h == s["sha256"], (s["kind"], h[:12])


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    src = open(os.path.join(ROOT, a["source_file"]), encoding="utf-8").read()
    assert len(a["anchors"]) == 15
    for x in a["anchors"]:
        assert x["text"] in src, (x["id"], x["text"])


def test_bia_classes_and_coverage():
    b = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    assert b["dimensions"]["A"]["class"] == "genuine_gap"
    assert b["dimensions"]["A"]["compile"] is True
    assert b["dimensions"]["B"]["class"] == "genuine_gap"
    assert b["dimensions"]["B"]["compile"] is True
    assert b["dimensions"]["D"]["class"] == "genuine_gap"
    assert b["dimensions"]["D"]["compile"] is True
    assert b["dimensions"]["C"]["class"] == "fully_covered_existing"
    assert b["dimensions"]["C"]["compile"] is False
    law = b["negative_claim_coverage_law"]
    assert "450" in law["coverage"]


def test_r0_type_disguise():
    for kw in [dict(evidence_as_of="maybe"), dict(fp_fn_parity=1),
               dict(adversarial_refuted=None), dict(finding_type=True),
               dict(fp_fn_parity=0)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "RRAD.INVALID_INPUT"


def test_r0_subject_non_str():
    r = check_research_record_audit(123, **GOOD)
    assert r.verdict == "flag" and r.code == "RRAD.INVALID_INPUT"


def test_r1_hindsight_and_future():
    assert _v(evidence_as_of="hindsight_leak").code == "RRAD.HINDSIGHT_LEAK"
    assert _v(evidence_as_of="future_evidence").code == "RRAD.HINDSIGHT_LEAK"


def test_r2_vague_flag():
    assert _v(finding_type="vague_flag").code == "RRAD.FINDING_UNCLASSIFIED"


def test_r2_all_three_classes_valid():
    for ft in ["contradicted", "unsupported", "not_tested"]:
        assert _v(finding_type=ft).verdict == "ok"


def test_r3_fp_fn_asymmetry():
    assert _v(fp_fn_parity=False).code == "RRAD.FP_FN_ASYMMETRY"


def test_r4_adversarial_unrefuted():
    assert _v(adversarial_refuted=False).code == "RRAD.ADVERSARIAL_UNREFUTED"


def test_r5_all_good_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "RRAD_AUDIT_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    # R1 先于 R2 先于 R3 先于 R4；多错只报最早一条
    r = _v(evidence_as_of="future_evidence", finding_type="vague_flag",
           fp_fn_parity=False, adversarial_refuted=False)
    assert r.code == "RRAD.HINDSIGHT_LEAK"
    r2 = _v(finding_type="vague_flag", fp_fn_parity=False, adversarial_refuted=False)
    assert r2.code == "RRAD.FINDING_UNCLASSIFIED"
    r3 = _v(fp_fn_parity=False, adversarial_refuted=False)
    assert r3.code == "RRAD.FP_FN_ASYMMETRY"


def test_audit_six_fields():
    out = audit({"subject": "x", **GOOD})
    for k, v in SIX.items():
        assert out[k] == v
    bad = audit({"subject": "x", **GOOD, "evidence_as_of": "hindsight_leak"})
    assert bad["verdict"] == "flag"
    for k, v in SIX.items():
        assert bad[k] == v


def test_audit_non_dict():
    out = audit("not a dict")
    assert out["verdict"] == "flag" and out["code"] == "RRAD.INVALID_INPUT"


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
    import svagent.research_record_audit_discipline_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, AuditDisciplineVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
