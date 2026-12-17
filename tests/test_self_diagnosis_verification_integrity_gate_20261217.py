"""自诊断验证的证据区分力探针守卫测试（SDVI，2026-12-17 自主 Safari）。

一手：arXiv:2612.09483v1 Can Coding Agents Verify Their Own Diagnoses?；prereg bae67b2e；
逐字锚点 15/15；BIA(S/I/P/E 四维 genuine_gap 编译，覆盖 451 探针声明，
TPD/MII/JIS/SSL/SAP/SVA 抽象构件如实降级为背景)。
纪律：受控枚举+真 bool、R0 短路、六字段固定、AST 无网络/spawn/文件IO、不进 verdict。
"""
import ast
import datetime
import hashlib
import json
import os

import pytest

from svagent.self_diagnosis_verification_integrity_gate import (
    check_self_diagnosis_verification, audit, selfcheck, live_checks, SelfDiagnosisVerdict,
)

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RESDIR = os.path.join(ROOT, "research_safari_selfdiagnosis_20261217")
MOD = os.path.join(ROOT, "svagent", "self_diagnosis_verification_integrity_gate.py")

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}
GOOD = dict(selection_mode="preselected_distinguishing",
            bilateral_controls_reported=True,
            selection_gain_over_nondistinguishing=True,
            forecast_and_interpretation_separated=True,
            patch_independent_contract_verified=True,
            three_dims_reported_separately=True,
            format_drift_disclosed=True)


def _v(**over):
    kw = {**GOOD, **over}
    subject = kw.pop("subject", "x")
    return check_self_diagnosis_verification(subject, **kw)


def test_prereg_sha_locked():
    h = hashlib.sha256(open(os.path.join(RESDIR, "prereg.json"), "rb").read()).hexdigest()[:8]
    assert h == "bae67b2e", h


def test_prereg_not_future():
    now = datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8)))
    d = json.load(open(os.path.join(RESDIR, "prereg.json"), encoding="utf-8"))
    assert datetime.datetime.fromisoformat(d["locked_at_local"]) <= now
    assert d["locked_before_compile"] is True


def test_sources_sha_all_equal():
    src = json.load(open(os.path.join(RESDIR, "sources.json"), encoding="utf-8"))
    assert src["paper"]["arxiv"] == "2612.09483v1"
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
    for d in ["S", "I", "P", "E"]:
        assert b["dimensions"][d]["class"] == "genuine_gap"
        assert b["dimensions"][d]["compile"] is True
    law = b["negative_claim_coverage_law"]
    assert "451" in law["coverage"]


def test_r0_type_disguise():
    for kw in [dict(selection_mode="maybe"), dict(bilateral_controls_reported=1),
               dict(format_drift_disclosed=None), dict(selection_mode=True),
               dict(selection_gain_over_nondistinguishing=0)]:
        r = _v(**kw)
        assert r.verdict == "flag" and r.code == "SDVI.INVALID_INPUT"


def test_r0_subject_non_str():
    r = check_self_diagnosis_verification(123, **GOOD)
    assert r.verdict == "flag" and r.code == "SDVI.INVALID_INPUT"


def test_r1_no_bilateral_control():
    assert _v(bilateral_controls_reported=False).code == "SDVI.NO_BILATERAL_CONTROL"


def test_r2_selection_no_gain():
    r = _v(selection_mode="model_selected", selection_gain_over_nondistinguishing=False)
    assert r.code == "SDVI.SELECTION_NO_GAIN"


def test_r2_model_selected_with_gain_ok():
    r = _v(selection_mode="model_selected", selection_gain_over_nondistinguishing=True)
    assert r.verdict == "ok"


def test_r2_other_modes_ok():
    for m in ["preselected_distinguishing", "non_distinguishing", "text_only"]:
        assert _v(selection_mode=m, selection_gain_over_nondistinguishing=False).verdict == "ok"


def test_r3_interpretation_conflated():
    assert _v(forecast_and_interpretation_separated=False).code == "SDVI.INTERPRETATION_CONFLATED"


def test_r4_patch_not_independent():
    assert _v(patch_independent_contract_verified=False).code == "SDVI.PATCH_NOT_INDEPENDENT"


def test_r4_three_dims_not_separate():
    assert _v(three_dims_reported_separately=False).code == "SDVI.PATCH_NOT_INDEPENDENT"


def test_r5_format_drift_undisclosed():
    assert _v(format_drift_disclosed=False).code == "SDVI.FORMAT_DRIFT_UNDISCLOSED"


def test_r6_all_good_not_self_declare():
    r = _v()
    assert r.verdict == "ok" and r.code == "SDVI_VERIFICATION_SCORED"
    assert "GREEN" not in r.code


def test_short_circuit_order():
    # R1 先于 R2 先于 R3 先于 R4 先于 R5；多错只报最早一条
    r = _v(selection_mode="model_selected", bilateral_controls_reported=False,
           selection_gain_over_nondistinguishing=False,
           forecast_and_interpretation_separated=False,
           patch_independent_contract_verified=False, format_drift_disclosed=False)
    assert r.code == "SDVI.NO_BILATERAL_CONTROL"
    r2 = _v(selection_mode="model_selected", selection_gain_over_nondistinguishing=False,
            forecast_and_interpretation_separated=False, patch_independent_contract_verified=False)
    assert r2.code == "SDVI.SELECTION_NO_GAIN"
    r3 = _v(forecast_and_interpretation_separated=False,
            patch_independent_contract_verified=False, format_drift_disclosed=False)
    assert r3.code == "SDVI.INTERPRETATION_CONFLATED"
    r4 = _v(patch_independent_contract_verified=False, format_drift_disclosed=False)
    assert r4.code == "SDVI.PATCH_NOT_INDEPENDENT"


def test_audit_six_fields():
    out = audit({"subject": "x", **GOOD})
    for k, v in SIX.items():
        assert out[k] == v
    bad = audit({"subject": "x", **GOOD, "format_drift_disclosed": False})
    assert bad["verdict"] == "flag"
    for k, v in SIX.items():
        assert bad[k] == v


def test_audit_non_dict():
    out = audit("not a dict")
    assert out["verdict"] == "flag" and out["code"] == "SDVI.INVALID_INPUT"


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
    import svagent.self_diagnosis_verification_integrity_gate as mod
    tree = ast.parse(open(MOD, encoding="utf-8").read())
    names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.ClassDef))}
    assert not hasattr(mod, "_LAZY")
    assert "live_regression" not in names
    assert not hasattr(mod, "live_regression")
    assert "live_checks" in names
    assert hasattr(mod, "live_checks")


def test_dataclass_frozen():
    r = _v()
    assert isinstance(r, SelfDiagnosisVerdict)
    with pytest.raises(Exception):
        r.verdict = "flag"
