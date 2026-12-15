"""BEI 候选探针守卫测试（CANNBot/Catlass 借鉴, 2026-12-14）。

prereg: research_cann_gc_20261214/prereg.json (SHA cb756087)
一手: cannbot-skills/docs/architecture-design.md Catlass 段，逐字锚点连续命中
边界: 候选探针代码化≠采用(§9c); 不进 verdict/门禁; 不改冻结面; 终裁权在用户。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from svagent.build_evidence_integrity_gate import (
    _A, _MODE, _boundary_fields,
    check_final_build_rerun, check_no_cross_build_stitch, check_reverify_scope,
    audit, selfcheck, live_shots,
)

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "research_cann_gc_20261214"


# ---------- 一手取证守卫 ----------

def test_evidence_files_exist():
    for f in ("prereg.json", "prereg.json.sha256", "sources.json", "anchors.json"):
        assert (D / f).is_file()
    assert (D / "downloads/doc_architecture-design.txt").is_file()
    assert (D / "downloads/cannbot-skills_README.txt").is_file()


def test_prereg_sha_matches():
    raw = (D / "prereg.json").read_bytes()
    sidecar = (D / "prereg.json.sha256").read_text().split()[0]
    assert hashlib.sha256(raw).hexdigest() == sidecar == "cb756087ec884ff26aa70505de77c16bb11609fac0bae57b95ddcf05c852b4c0"


def test_source_shas_match():
    import json
    idx = {s["file"]: s["sha256"] for s in json.loads((D / "sources.json").read_text())["sources"]}
    for f, sha in idx.items():
        assert hashlib.sha256((D / f).read_bytes()).hexdigest() == sha, f
    assert len(idx) == 10


def test_verbatim_anchors_present():
    import json
    anchors = json.loads((D / "anchors.json").read_text())["anchors"]
    txt = (D / "downloads/doc_architecture-design.txt").read_text(encoding="utf-8")
    assert anchors["同源构建"] in txt  # 同一最终交付构建 / 禁拼接
    assert anchors["局部复验"] in txt
    gov = (D / "downloads/doc_GOVERNANCE.txt").read_text(encoding="utf-8")
    assert anchors["判例冲突优先级"] in gov
    assert anchors["责任田边界"] in gov
    assert anchors["事实溯源"] in gov


def test_catlass_anchor_exact():
    txt = (D / "downloads/doc_architecture-design.txt").read_text(encoding="utf-8")
    assert "不能用不同构建的分支记录拼接最终结论" in txt
    assert "局部修改只重开受影响分支，共享修改按依赖扩大复验" in txt


# ---------- C1 最终构建重跑 ----------

def test_c1_branch_open_detected():
    assert check_final_build_rerun("x", all_branches_closed=False)["bei_code"] == _A["branch_not_closed"]


def test_c1_no_rerun_detected():
    assert check_final_build_rerun("x", final_rerun_on_one_build=False)["bei_code"] == _A["no_final_rerun"]


def test_c1_partial_metrics_detected():
    assert check_final_build_rerun("x", full_precision_and_perf=False)["bei_code"] == _A["no_final_rerun"]


def test_c1_not_all_pass_detected():
    assert check_final_build_rerun("x", all_passed=False)["bei_code"] == _A["not_all_pass"]


def test_c1_clean():
    assert check_final_build_rerun("x")["bei_code"] == _A["evidence_ok"]


def test_c1_bool_guard():
    assert check_final_build_rerun("x", all_passed="yes")["bei_code"] == _A["invalid"]
    assert check_final_build_rerun("x", full_precision_and_perf=1)["bei_code"] == _A["invalid"]


# ---------- C2 禁跨构建拼接 ----------

def test_c2_fragment_stitch_detected():
    assert check_no_cross_build_stitch("x", branch_records_are_fragments=True)["bei_code"] == _A["cross_build_stitch"]


def test_c2_no_single_build_detected():
    assert check_no_cross_build_stitch("x", final_claim_single_build=False)["bei_code"] == _A["cross_build_stitch"]


def test_c2_clean():
    assert check_no_cross_build_stitch("x")["bei_code"] == _A["evidence_ok"]


def test_c2_bool_guard():
    assert check_no_cross_build_stitch("x", final_claim_single_build=1)["bei_code"] == _A["invalid"]


# ---------- C3 复验范围 ----------

def test_c3_local_too_narrow():
    r = check_reverify_scope("x", mode="local", local_change_reruns_affected_only=False)
    assert r["bei_code"] == _A["scope_too_narrow"]


def test_c3_local_too_wide():
    r = check_reverify_scope("x", mode="local", shared_change_expands_by_dependency=False)
    assert r["bei_code"] == _A["scope_too_wide"]


def test_c3_shared_too_narrow():
    r = check_reverify_scope("x", mode="shared", shared_change_expands_by_dependency=False)
    assert r["bei_code"] == _A["scope_too_narrow"]


def test_c3_shared_clean():
    assert check_reverify_scope("x", mode="shared")["bei_code"] == _A["evidence_ok"]


def test_c3_local_clean():
    assert check_reverify_scope("x", mode="local")["bei_code"] == _A["evidence_ok"]


@pytest.mark.parametrize("mode", ["global", "local_x", "LOCAL"])
def test_c3_enum_guard(mode):
    assert check_reverify_scope("x", mode=mode)["bei_code"] == _A["invalid"]


# ---------- audit 短路与边界 ----------

@pytest.mark.parametrize("kw,expect", [
    ({"all_branches_closed": False}, _A["branch_not_closed"]),
    ({"final_rerun_on_one_build": False}, _A["no_final_rerun"]),
    ({"full_precision_and_perf": False}, _A["no_final_rerun"]),
    ({"all_passed": False}, _A["not_all_pass"]),
    ({"branch_records_are_fragments": True}, _A["cross_build_stitch"]),
    ({"final_claim_single_build": False}, _A["cross_build_stitch"]),
    ({"mode": "shared", "shared_change_expands_by_dependency": False}, _A["scope_too_narrow"]),
    ({"mode": "local", "local_change_reruns_affected_only": False}, _A["scope_too_narrow"]),
])
def test_audit_short_circuits(kw, expect):
    r = audit("x", **kw)
    assert r["ok"] is False
    assert r["blocked_at"] == expect


def test_audit_clean():
    r = audit("x")
    assert r["ok"] is True
    assert r["blocked_at"] is None


def test_audit_invalid():
    r = audit("x", mode="bogus")
    assert r["ok"] is False
    assert r["blocked_at"] == _A["invalid"]


def test_boundary_fields_fixed():
    assert _boundary_fields() == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_every_return_carries_boundary_fields():
    for r in (check_final_build_rerun("x"), check_no_cross_build_stitch("x"),
              check_reverify_scope("x"), audit("x"), selfcheck(), live_shots()):
        for k, v in _boundary_fields().items():
            assert r[k] is v


# ---------- selfcheck / live ----------

def test_selfcheck_all_green():
    s = selfcheck()
    assert s["flag"] == "BEI_PROBE_SCORED"
    assert s["n"] == s["passed"]
    assert all(s["detected"].values())


def test_live_all_green():
    s = live_shots()
    assert s["flag"] == "BEI_LIVE_GREEN"
    assert s["clean"] is True
    assert all(s["shots"].values())


# ---------- BIA 非同构断言 ----------

def test_bia_prior_probes_exist():
    for rel in (
        "svagent/time_travel_rerun.py",
        "svagent/mechanism_increment_isolation.py",
        "svagent/gain_attribution_probe.py",
        "svagent/equal_budget_band.py",
        "svagent/incremental_stack_gate.py",
        "svagent/verbatim_overlap_guard.py",
    ):
        assert (ROOT / rel).is_file(), rel


def test_bia_own_code_namespace():
    assert all(v.startswith("BEI.") for v in _A.values())
    assert _MODE == frozenset({"local", "shared"})
    assert "BEI.INVALID_INPUT" in _A.values()


def test_module_has_no_live_regression():
    src = (ROOT / "svagent/build_evidence_integrity_gate.py").read_text()
    assert "def live_regression" not in src
    assert "def live_shots" in src
