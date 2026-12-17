"""RSI 声称-证据完整性探针守卫测试（RSIC，2026-12-16 自主 Safari）。

一手：arXiv:2610.27610v1(Auditing the Product, Not the Recursion) + arXiv:2612.21080v1
(Onus: Guilty Until Proven Better)；prereg b27dd18b / gate 483ab726；逐字锚点 19/19；
BIA 去重(§91 rsi_claim_audit 已覆盖 claim-indexed 主体四维、aei_verification 覆盖提议裁决分离、
D4/D5 降级不重造)。纪律：受控枚举、R0 短路、六字段固定、AST 无网络/spawn/文件IO、不进 verdict。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.rsi_claim_evidence_integrity_gate import (
    check_rsi_claim_evidence, audit, selfcheck, live_checks, ClaimVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_safari_rsi_claims_20261216")
MOD = os.path.join(ROOT, "svagent", "rsi_claim_evidence_integrity_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(null_loop_calibration="null_controlled",
            negative_identification="swap_test_isolated",
            retention_gate_conjunction="full_conjunction")


def _v(**over):
    kw = {**GOOD, **over}
    c = kw.pop("claim", "x")
    return check_rsi_claim_evidence(c, **kw)


def test_prereg_sha_locked():
    for f, key in [("prereg.json", "b27dd18b"), ("gate_prereg.json", "483ab726")]:
        h = hashlib.sha256(open(os.path.join(RESDIR, f), "rb").read()).hexdigest()[:8]
        assert h == key, (f, h)


def test_prereg_not_future():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    for f in ["prereg.json", "gate_prereg.json"]:
        d = json.load(open(os.path.join(RESDIR, f), encoding="utf-8"))
        assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now
        assert d["locked_before_compile"] is True


def test_sources_meta():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert src["item_id"] == "RSIC-20261216"
    arx = {p["arxiv"] for p in src["papers"]}
    assert "2610.27610v1" in arx and "2612.21080v1" in arx
    for p in src["papers"]:
        for s in p["sources"]:
            if s.get("sha256"):
                assert len(s["sha256"]) == 64


def test_anchors_all_hit():
    a = json.load(open(os.path.join(RESDIR, "anchors_final.json"), encoding="utf-8"))
    assert a["anchor_hit"] == "19/19"
    srcs = {k: open(os.path.join(ROOT, v), encoding="utf-8").read()
            for k, v in a["source_files"].items()}
    for x in a["anchors"]:
        assert x["text"] in srcs[x["source"]], (x["id"], x["text"])


def test_bia_classes():
    b = json.load(open(os.path.join(RESDIR, "bia.json"), encoding="utf-8"))
    assert b["dimensions"]["D1"]["class"] == "genuine_gap"
    assert b["dimensions"]["D1"]["compile"] is True
    assert b["dimensions"]["D2"]["class"] == "genuine_gap"
    assert b["dimensions"]["D2"]["compile"] is True
    assert b["dimensions"]["D3"]["class"] == "partially_covered_non_isomorphic"
    assert b["dimensions"]["D3"]["compile"] is True
    assert b["dimensions"]["D4"]["class"] == "fully_covered_existing"
    assert b["dimensions"]["D4"]["compile"] is False
    assert b["dimensions"]["D5"]["compile"] is False
    # 负面断言覆盖律须声明工具与覆盖范围
    law = b["negative_claim_coverage_law"]
    assert "448" in law["coverage"]
    assert len(law["tools"]) >= 3


def test_r0_type_disguise():
    for kw in [dict(null_loop_calibration="maybe"), dict(negative_identification=1),
               dict(retention_gate_conjunction=None)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "RSIC.INVALID_INPUT"
    assert _v(null_loop_calibration=True).code == "RSIC.INVALID_INPUT"


def test_r1_null_loop_calibration():
    assert _v(null_loop_calibration="uncalibrated_accept").code == "RSIC.UNCALIBRATED_ACCEPT"
    assert _v(null_loop_calibration="no_budget_comparator").code == "RSIC.NO_BUDGET_COMPARATOR"
    assert _v(null_loop_calibration="noise_as_gain").code == "RSIC.NOISE_AS_GAIN"


def test_r2_negative_identification():
    assert _v(negative_identification="coupled_audit_overstates").code == "RSIC.COUPLED_AUDIT_OVERSTATES"
    assert _v(negative_identification="diagonal_nonidentifiable").code == "RSIC.DIAGONAL_NONIDENTIFIABLE"


def test_r3_retention_gate_conjunction():
    assert _v(retention_gate_conjunction="judge_decides").code == "RSIC.JUDGE_DECIDES"
    assert _v(retention_gate_conjunction="no_negative_control").code == "RSIC.NO_NEGATIVE_CONTROL"
    assert _v(retention_gate_conjunction="no_prereg").code == "RSIC.NO_PREREG"
    assert _v(retention_gate_conjunction="no_fail_first").code == "RSIC.NO_FAIL_FIRST"


def test_r4_all_good_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "RSIC_CLAIM_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    # R1 在 R2/R3 之前短路；多错时只报最早一条
    r = check_rsi_claim_evidence("x", null_loop_calibration="noise_as_gain",
                                 negative_identification="diagonal_nonidentifiable",
                                 retention_gate_conjunction="judge_decides")
    assert r.code == "RSIC.NOISE_AS_GAIN"


def test_audit_six_fields():
    out = audit({"claim": "x", **GOOD})
    for k, v in SIX.items():
        assert out[k] == v
    bad = audit({"claim": "x", **GOOD, "negative_identification": "coupled_audit_overstates"})
    assert bad["verdict"] == "flag"
    for k, v in SIX.items():
        assert bad[k] == v


def test_audit_non_dict():
    out = audit("not a dict")
    assert out["verdict"] == "flag" and out["code"] == "RSIC.INVALID_INPUT"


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
    import svagent.rsi_claim_evidence_integrity_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, ClaimVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
