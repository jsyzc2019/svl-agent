"""FFE 候选探针守卫测试（WorldTruth benchmark 借鉴, 2026-12-14）。

prereg: research_worldtruth_20261214/prereg.json (SHA a56b5b5a)
一手: worldtruth-benchmark.github.io 主页 + arXiv:2612.11851 + GitHub README 三源一致
边界: 候选探针代码化≠采用(§9c); 不进 verdict/门禁; 不改冻结面; 终裁权在用户。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent.failure_fidelity_evaluation_gate import (
    _A, _boundary_fields,
    check_failure_contrast, check_fidelity_axis, check_per_mode_breakdown,
    audit, selfcheck, live_shots,
)

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "research_worldtruth_20261214"


# ---------- 一手取证守卫 ----------

def test_evidence_files_exist():
    for f in ("prereg.json", "prereg.json.sha256", "sources.json", "anchors.json"):
        assert (D / f).is_file()
    for f in ("home.html", "home_text.txt", "arxiv_abs.html", "github_repo.html", "github_readme.txt"):
        assert (D / "downloads" / f).is_file()


def test_prereg_sha_matches():
    raw = (D / "prereg.json").read_bytes()
    sidecar = (D / "prereg.json.sha256").read_text().split()[0]
    assert hashlib.sha256(raw).hexdigest() == sidecar == "a56b5b5a129d8d6d05fd17d3bc6f169f58d3583d40dd2db6eb4f7f261abc2d97"


def test_source_shas_match():
    idx = {s["file"]: s["sha256"] for s in json.loads((D / "sources.json").read_text())["sources"]}
    assert len(idx) == 5
    for f, sha in idx.items():
        assert hashlib.sha256((D / f).read_bytes()).hexdigest() == sha, f


def test_all_verbatim_anchors_present():
    anchors = json.loads((D / "anchors.json").read_text())["anchors"]
    assert len(anchors) == 15
    cache = {}
    for item in anchors:
        src = item["src"]
        if src not in cache:
            cache[src] = (D / "downloads" / src).read_text(encoding="utf-8")
        assert item["a"] in cache[src], item["a"]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["prereg_locked_before_code"] is True
    assert p["anchor_count"] == 15


# ---------- 判据 C1: 失败场景对照 ----------

def test_c1_no_failure_scenarios():
    assert check_failure_contrast("s", failure_scenarios_present=False)["ffe_code"] == _A["optimistic_blind"]


def test_c1_no_success_baseline():
    assert check_failure_contrast("s", success_scenarios_present=False)["ffe_code"] == _A["no_success_baseline"]


def test_c1_no_comparison():
    assert check_failure_contrast("s", compared_together=False)["ffe_code"] == _A["no_comparison"]


def test_c1_clean():
    r = check_failure_contrast("s")
    assert r["ffe_code"] == _A["fidelity_ok"]
    assert r["subject"] == "s"


def test_c1_bool_guard():
    assert check_failure_contrast("s", failure_scenarios_present="yes")["ffe_code"] == _A["invalid"]
    assert check_failure_contrast("s", compared_together=1)["ffe_code"] == _A["invalid"]


# ---------- 判据 C2: 失败保真独立计分 ----------

def test_c2_aggregate_only():
    assert check_fidelity_axis("s", aggregate_quality_only=True)["ffe_code"] == _A["fidelity_absorbed"]


def test_c2_no_fep_scored():
    assert check_fidelity_axis("s", failure_event_preservation_scored=False)["ffe_code"] == _A["fidelity_absorbed"]


def test_c2_clean():
    assert check_fidelity_axis("s")["ffe_code"] == _A["fidelity_ok"]


def test_c2_bool_guard():
    assert check_fidelity_axis("s", aggregate_quality_only=1)["ffe_code"] == _A["invalid"]
    assert check_fidelity_axis("s", failure_event_preservation_scored="y")["ffe_code"] == _A["invalid"]


# ---------- 判据 C3: 失败模式分维披露 ----------

def test_c3_aggregate_only():
    assert check_per_mode_breakdown("s", aggregate_only=True)["ffe_code"] == _A["aggregate_masks_tail"]


def test_c3_no_per_mode():
    assert check_per_mode_breakdown("s", per_failure_mode_reported=False)["ffe_code"] == _A["aggregate_masks_tail"]


def test_c3_clean():
    assert check_per_mode_breakdown("s")["ffe_code"] == _A["fidelity_ok"]


def test_c3_bool_guard():
    assert check_per_mode_breakdown("s", aggregate_only=0)["ffe_code"] == _A["invalid"]
    assert check_per_mode_breakdown("s", per_failure_mode_reported="no")["ffe_code"] == _A["invalid"]


# ---------- audit 首红与边界 ----------

def test_audit_clean():
    r = audit("s")
    assert r["ok"] is True
    assert r["blocked_at"] is None


@pytest.mark.parametrize("kw,code", [
    ({"failure_scenarios_present": False}, "optimistic_blind"),
    ({"success_scenarios_present": False}, "no_success_baseline"),
    ({"compared_together": False}, "no_comparison"),
    ({"failure_event_preservation_scored": False}, "fidelity_absorbed"),
    ({"aggregate_quality_only": True}, "fidelity_absorbed"),
    ({"per_failure_mode_reported": False}, "aggregate_masks_tail"),
    ({"aggregate_only": True}, "aggregate_masks_tail"),
])
def test_audit_first_red(kw, code):
    r = audit("s", **kw)
    assert r["ok"] is False
    assert r["blocked_at"] == _A[code]


def test_audit_bool_guard_shortcircuit():
    r = audit("s", failure_scenarios_present="yes")
    assert r["ok"] is False
    assert r["blocked_at"] == _A["invalid"]


# ---------- 六字段边界固定 ----------

def test_boundary_fields_exact():
    assert _boundary_fields() == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


@pytest.mark.parametrize("factory", [
    lambda: check_failure_contrast("s"),
    lambda: check_fidelity_axis("s"),
    lambda: check_per_mode_breakdown("s"),
    lambda: audit("s"),
    lambda: selfcheck(),
    lambda: live_shots(),
])
def test_every_return_carries_six_fields(factory):
    r = factory()
    for k, v in _boundary_fields().items():
        assert r[k] is v


# ---------- selfcheck / live ----------

def test_selfcheck_all_pass():
    r = selfcheck()
    assert r["flag"] == "FFE_PROBE_SCORED"
    assert r["passed"] == r["n"]
    assert all(r["detected"].values())


def test_selfcheck_no_green():
    assert selfcheck()["flag"] != "GREEN"


def test_live_all_green():
    r = live_shots()
    assert r["flag"] == "FFE_LIVE_GREEN"
    assert r["clean"] is True
    assert all(r["shots"].values())


def test_live_shots_are_detectors():
    r = live_shots()
    assert set(r["shots"]) == {
        "optimistic_blind", "no_baseline", "fidelity_absorbed",
        "aggregate_masks", "no_comparison",
    }
