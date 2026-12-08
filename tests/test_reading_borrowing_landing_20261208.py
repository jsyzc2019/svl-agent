"""阅读借鉴落地六探针回归测试（2026-12-08，承 §4S546 / prereg 80e6e8eb…）。

六个只读诊断探针（TAE-Bench 三项 + 认知偏差三项）：
- evidence_attribution_probe (EAP)
- same_answer_path_probe (SAP)
- operational_judgment_disclosure_probe (OJD)
- group_reliability_probe (GRP)
- contrastive_debias_probe (CDB)
- logic_bias_construct_probe (LBC)

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import evidence_attribution_probe as eap
import same_answer_path_probe as sap
import operational_judgment_disclosure_probe as ojd
import group_reliability_probe as grp
import contrastive_debias_probe as cdb
import logic_bias_construct_probe as lbc

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}

PROBES = [
    (eap, "EAP_PROBE_SCORED", 13),
    (sap, "SAP_PROBE_SCORED", 12),
    (ojd, "OJD_PROBE_SCORED", 12),
    (grp, "GRP_PROBE_SCORED", 12),
    (cdb, "CDB_PROBE_SCORED", 12),
    (lbc, "LBC_PROBE_SCORED", 12),
]


@pytest.mark.parametrize("mod,flag,n", PROBES)
def test_selfcheck_all_green(mod, flag, n):
    r = mod.selfcheck()
    assert r["flag"] == flag
    assert r["passed"] == r["n"] == n
    assert all(r["detected"].values())


@pytest.mark.parametrize("mod,flag,n", PROBES)
@pytest.mark.parametrize("key", list(BOUNDARY))
def test_boundary(mod, flag, n, key):
    assert mod.selfcheck()[key] is BOUNDARY[key]


@pytest.mark.parametrize("mod,flag,n", PROBES)
def test_audit_boundary_and_no_all_passed(mod, flag, n):
    r = mod.audit("s")
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert "all_passed" not in r
    assert "all_passed" not in mod.selfcheck()
    assert r["flag"].endswith("_SCORED")


# --- 每探针的负向检测可证伪性（关键 gap 必被抓）---
@pytest.mark.parametrize("fn,args,code", [
    (eap.check_eligible, ("s", True, True, True), "EAP.INELIGIBLE"),
    (eap.check_preparatory, ("s", True, False), "EAP.CREATION_ONLY"),
    (eap.check_count_once, ("s", True, False), "EAP.DOUBLE_COUNTED"),
    (eap.check_eir_conditional, ("s", False, True), "EAP.EIR_UNCONDITIONAL"),
    (sap.check_path_disclosed, ("s", False), "SAP.PATH_HIDDEN"),
    (sap.check_quality_gap, ("s", True, True, True, False), "SAP.QUALITY_GAP_MISSED"),
    (sap.check_weighting, ("s", True, True), "SAP.EQUAL_WEIGHTED_BLIND"),
    (ojd.check_non_causal, ("s", False), "OJD.CAUSAL_CLAIMED"),
    (ojd.check_both_directions, ("s", True, False), "OJD.ONE_DIRECTION"),
    (ojd.check_no_l5, ("s", True), "OJD.L5_SELFDECLARED"),
    (grp.check_reliability, ("s", False, True), "GRP.COUNT_AS_RELIABILITY"),
    (grp.check_large_group_error, ("s", True, False), "GRP.LARGE_GROUP_ERROR_BLIND"),
    (cdb.check_shared_meta, ("s", True, False), "CDB.INSTRUCTION_DETECTION"),
    (cdb.check_direction, ("s", "judgment", False), "CDB.MONOTONIC_ASSUMED"),
    (cdb.check_family_specific, ("s", True, True, True), "CDB.UNIFORM_DEBIAS_CLAIMED"),
    (lbc.check_separated, ("s", False), "LBC.CONSTRUCT_CONFLATED"),
    (lbc.check_measurable, ("s", True, False, True), "LBC.BIAS_UNMEASURABLE"),
    (lbc.check_name_content, ("s", False), "LBC.NAME_CONTENT_MISMATCH"),
    (lbc.check_format, ("s", False), "LBC.FORMAT_DISGUISED"),
])
def test_gap_detected(fn, args, code):
    v = fn(*args)
    assert v.code == code
    assert v.code != "EAP.INVALID_INPUT" and not v.code.endswith("INVALID_INPUT")


# --- 枚举/整数伪装一律拒绝（全探针）---
@pytest.mark.parametrize("fn,args,prefix", [
    (eap.check_eligible, ("s", "yes", True, False), "EAP"),
    (eap.check_first_match, ("s", 1, True), "EAP"),
    (sap.check_path_disclosed, ("s", "yes"), "SAP"),
    (sap.check_path_disclosed, ("s", 1), "SAP"),
    (ojd.check_non_causal, ("s", "yes"), "OJD"),
    (ojd.check_finite_graph, ("s", 1), "OJD"),
    (grp.check_cluster_then_weight, ("s", "yes", True), "GRP"),
    (grp.check_descriptive, ("s", 1), "GRP"),
    (cdb.check_direction, ("s", "maybe", True), "CDB"),
    (cdb.check_groundtruth, ("s", 1), "CDB"),
    (lbc.check_separated, ("s", "yes"), "LBC"),
    (lbc.check_framing, ("s", 1), "LBC"),
])
def test_invalid_rejected(fn, args, prefix):
    assert fn(*args).code == prefix + ".INVALID_INPUT"


# --- audit 脏输入被抓（ok=False 且 gaps 非空）---
@pytest.mark.parametrize("mod,kw", [
    (eap, dict(created=True, use_chain_to_i0=False, high_eir=True, claims_minimal_calls=True)),
    (sap, dict(paths_reported=False, eir_gap_large=True, gap_detected=False, equal_weighted=True)),
    (ojd, dict(non_causal_disclosed=False, uncredited_checked=False, self_declared_l5=True)),
    (grp, dict(weighted=False, count_as_reliability=True, large_group_wrong=True, detected=False)),
    (cdb, dict(control_has_debias_prefix=True, same_meta=False, audited=False)),
    (lbc, dict(separated=False, paired=False, name_matches=False, extension_matches=False)),
])
def test_audit_dirty(mod, kw):
    r = mod.audit("s", **kw)
    assert r["ok"] is False
    assert r["gaps"]


# --- PYTHONHASHSEED 稳健性守护 ---
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import subprocess
    mods = [
        ("evidence_attribution_probe", "EAP_PROBE_SCORED"),
        ("same_answer_path_probe", "SAP_PROBE_SCORED"),
        ("operational_judgment_disclosure_probe", "OJD_PROBE_SCORED"),
        ("group_reliability_probe", "GRP_PROBE_SCORED"),
        ("contrastive_debias_probe", "CDB_PROBE_SCORED"),
        ("logic_bias_construct_probe", "LBC_PROBE_SCORED"),
    ]
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        + ";".join("import %s" % m for m, _ in mods)
        + ";print(["
        + ",".join("%s.selfcheck()['flag']" % m for m, _ in mods)
        + "])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output(
        [sys.executable, "-c", code],
        cwd=str(Path(__file__).resolve().parents[1]), env=env)
    import ast
    assert ast.literal_eval(out.decode().strip()) == [f for _, f in mods]
