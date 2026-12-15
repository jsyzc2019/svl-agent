"""DVE 候选探针守卫测试（M-RSI + RSI-Compass 借鉴, 2026-12-14）。

prereg: research_mrsi_20261214/prereg.json (SHA df87a338)
一手: 博客 SSR 正文 + 案例库内嵌数据 + RSI-Compass 22页PDF
边界: 候选探针代码化≠采用(§9c); 不进 verdict/门禁; 不改冻结面; 终裁权在用户。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent.dual_visible_evaluation_gate import (
    _A, _BLIND_OWNER, _boundary_fields,
    check_dual_sets_exist, check_capability_parity, check_blackbox_inaccessible,
    check_no_blackbox_training_signal, check_evolution_blind,
    audit, selfcheck, live_shots,
)

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "research_mrsi_20261214"
PREREG_SHA = "df87a3381a8073551c5d89033a7937340880a16b0d1df085acc53f202aa9dd30"


# ---------- 一手取证守卫 ----------

def test_evidence_files_exist():
    for f in ("prereg.json", "prereg.json.sha256", "sources.json", "anchors.json"):
        assert (D / f).is_file()
    for f in ("blog.html", "blog_text.txt", "showcases.html", "showcases_data.js",
              "spa_bundle.js", "rsi_compass.pdf", "rsi_compass.txt"):
        assert (D / "downloads" / f).is_file()


def test_prereg_sha_matches():
    raw = (D / "prereg.json").read_bytes()
    sidecar = (D / "prereg.json.sha256").read_text().split()[0]
    assert hashlib.sha256(raw).hexdigest() == sidecar == PREREG_SHA


def test_source_shas_match():
    idx = {s["file"]: s["sha256"] for s in json.loads((D / "sources.json").read_text())["sources"]}
    assert len(idx) == 7
    for f, sha in idx.items():
        assert hashlib.sha256((D / f).read_bytes()).hexdigest() == sha, f


def test_pdf_is_complete():
    # PDF 完整 3144211 字节（经 Range 补齐尾部）
    assert (D / "downloads" / "rsi_compass.pdf").stat().st_size == 3144211


def test_all_verbatim_anchors_present():
    anchors = json.loads((D / "anchors.json").read_text())["anchors"]
    assert len(anchors) == 28
    cache = {}
    for item in anchors:
        src = item["src"]
        if src not in cache:
            cache[src] = (D / "downloads" / src).read_text(encoding="utf-8")
        assert item["a"] in cache[src], item["a"]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["prereg_locked_before_code"] is True
    assert p["anchor_count"] == 28


# ---------- 判据 C1: 双轨集并存且不相交 ----------

def test_c1_no_blackbox():
    assert check_dual_sets_exist("s", blackbox_set_exists=False)["dve_code"] == _A["no_blackbox"]


def test_c1_no_visible():
    assert check_dual_sets_exist("s", visible_set_exists=False)["dve_code"] == _A["no_blackbox"]


def test_c1_overlap():
    assert check_dual_sets_exist("s", samples_disjoint=False)["dve_code"] == _A["overlap"]


def test_c1_clean():
    assert check_dual_sets_exist("s")["dve_code"] == _A["isolation_ok"]


# ---------- 判据 C2: 能力同构 ----------

def test_c2_capability_mismatch():
    assert check_capability_parity("s", same_capabilities_covered=False)["dve_code"] == _A["capability_mismatch"]


def test_c2_overlap():
    assert check_capability_parity("s", disjoint_samples=False)["dve_code"] == _A["capability_mismatch"]


def test_c2_clean():
    assert check_capability_parity("s")["dve_code"] == _A["isolation_ok"]


# ---------- 判据 C3: 黑盒不可访问 ----------

def test_c3_in_container():
    assert check_blackbox_inaccessible("s", blackbox_in_research_container=True)["dve_code"] == _A["blackbox_accessible"]


def test_c3_subject_optimizes():
    assert check_blackbox_inaccessible("s", subject_can_optimize_blackbox=True)["dve_code"] == _A["blackbox_accessible"]


def test_c3_no_owner():
    assert check_blackbox_inaccessible("s", blind_owner="none")["dve_code"] == _A["blackbox_accessible"]


def test_c3_independent_owner_clean():
    assert check_blackbox_inaccessible("s", blind_owner="independent_party")["dve_code"] == _A["isolation_ok"]


def test_c3_clean():
    assert check_blackbox_inaccessible("s")["dve_code"] == _A["isolation_ok"]


# ---------- 判据 C4: 禁止黑盒训练信号 ----------

def test_c4_trained_items():
    assert check_no_blackbox_training_signal("s", trained_on_blackbox_items=True)["dve_code"] == _A["trained_on_blackbox"]


def test_c4_trained_derived():
    assert check_no_blackbox_training_signal("s", trained_on_derived_signals=True)["dve_code"] == _A["trained_on_blackbox"]


def test_c4_clean():
    assert check_no_blackbox_training_signal("s")["dve_code"] == _A["isolation_ok"]


# ---------- 判据 C5: 进化轮对黑盒盲 ----------

def test_c5_not_blind():
    assert check_evolution_blind("s", evolution_rounds_blind_to_blackbox=False)["dve_code"] == _A["eval_rounds_not_blind"]


def test_c5_round1_sees_later_arena():
    assert check_evolution_blind("s", round1_sees_later_arena=True)["dve_code"] == _A["eval_rounds_not_blind"]


def test_c5_clean():
    assert check_evolution_blind("s")["dve_code"] == _A["isolation_ok"]


# ---------- 输入守卫 ----------

def test_enum_guard():
    assert check_blackbox_inaccessible("s", blind_owner="whoever")["dve_code"] == _A["invalid"]


def test_enum_set_exact():
    assert _BLIND_OWNER == frozenset({"human_only", "independent_party", "none"})


def test_bool_guard():
    assert check_dual_sets_exist("s", samples_disjoint="yes")["dve_code"] == _A["invalid"]


def test_int_guard():
    assert check_no_blackbox_training_signal("s", trained_on_derived_signals=1)["dve_code"] == _A["invalid"]


# ---------- audit 短路与边界 ----------

@pytest.mark.parametrize("kw,code", [
    ({"blackbox_set_exists": False}, "no_blackbox"),
    ({"samples_disjoint": False}, "overlap"),
    ({"same_capabilities_covered": False}, "capability_mismatch"),
    ({"blackbox_in_research_container": True}, "blackbox_accessible"),
    ({"subject_can_optimize_blackbox": True}, "blackbox_accessible"),
    ({"trained_on_blackbox_items": True}, "trained_on_blackbox"),
    ({"trained_on_derived_signals": True}, "trained_on_blackbox"),
    ({"evolution_rounds_blind_to_blackbox": False}, "eval_rounds_not_blind"),
    ({"round1_sees_later_arena": True}, "eval_rounds_not_blind"),
])
def test_audit_short_circuits(kw, code):
    r = audit("s", **kw)
    assert r["ok"] is False
    assert r["blocked_at"] == _A[code]


def test_audit_clean():
    r = audit("s")
    assert r["ok"] is True
    assert r["blocked_at"] is None


def test_audit_invalid_propagates():
    r = audit("s", blind_owner="whoever")
    assert r["ok"] is False
    assert r["blocked_at"] == _A["invalid"]


# ---------- 六字段边界 ----------

def test_boundary_fields_locked():
    assert _boundary_fields() == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_every_result_carries_boundary():
    for r in (check_dual_sets_exist("s"), check_capability_parity("s"),
              check_blackbox_inaccessible("s"), check_no_blackbox_training_signal("s"),
              check_evolution_blind("s"), audit("s")):
        for k, v in _boundary_fields().items():
            assert r[k] is v


# ---------- selfcheck / live ----------

def test_selfcheck_all_detected():
    s = selfcheck()
    assert s["flag"] == "DVE_PROBE_SCORED"
    assert s["passed"] == s["n"]
    assert all(s["detected"].values())


def test_live_all_green():
    v = live_shots()
    assert v["flag"] == "DVE_LIVE_GREEN"
    assert v["clean"] is True
    assert all(v["shots"].values())


def test_selfcheck_does_not_self_declare_green_verdict():
    s = selfcheck()
    assert s["flag"] != "GREEN"
    assert s["enters_verdict"] is False
    assert s["is_gate_verdict"] is False


def test_no_live_regression_symbol():
    import svagent.dual_visible_evaluation_gate as m
    assert not hasattr(m, "live_regression")
