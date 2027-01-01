"""MUP 记忆利用分区与判定面纯净性门禁守卫（来源 arXiv:2612.45291 精研，§4S898）。"""
from __future__ import annotations

import json
from pathlib import Path

from svagent.memory_utilization_partition_gate import (
    audit_consumption_axis,
    evaluate,
    scan_judgement_surface,
    selfcheck,
    SIX_FIELDS,
)


def test_01_selfcheck_falsifiable_green():
    r = selfcheck()
    assert r["flag"] == "MUP_SELFCHECK_GREEN", r["detail"]


def test_02_leak_in_judgement_surface_detected(tmp_path: Path):
    (tmp_path / "authoritative_state.json").write_text(
        json.dumps({"note": "based on KB-EXT-OFI-01"}), encoding="utf-8")
    r = scan_judgement_surface(tmp_path, ["authoritative_state.json"])
    assert r["status"] == "SHADOW_LEAK"
    assert r["leak_count"] == 1 and r["leaks"][0]["ref"] == "KB-EXT-OFI-01"


def test_03_clean_surface_and_missing_honest(tmp_path: Path):
    (tmp_path / "a.json").write_text('{"verdict": "GAP_INCONCLUSIVE"}', encoding="utf-8")
    r = scan_judgement_surface(tmp_path, ["a.json", "b.json"])
    assert r["status"] == "PARTIAL_SURFACE"
    assert r["missing_files"] == ["b.json"] and r["scanned_files"] == 1
    r2 = scan_judgement_surface(tmp_path, ["a.json"])
    assert r2["status"] == "CLEAN" and r2["leak_count"] == 0


def test_04_consumption_axes():
    bad = [{"item": "KB-A", "axis": "active"},
           {"item": "KB-B", "axis": "shadow", "enters_verdict": True},
           {"item": "KB-C"},
           "garbage"]
    r = audit_consumption_axis(bad)
    assert r["status"] == "ACTIVE_LEAK" and r["active_leaks"] == 2
    assert r["unclassified"] == 2
    good = audit_consumption_axis([{"item": "KB-Q", "axis": "shadow", "enters_verdict": False},
                                   {"item": "KB-U", "axis": "un"}])
    assert good["status"] == "CLEAN" and good["active_leaks"] == 0


def test_05_real_repo_surface_clean():
    """真实仓判定面纯净性守卫：4 文件全扫、无泄漏（若新增判定面文件须先登记）。"""
    from svagent.memory_utilization_partition_gate import JUDGEMENT_SURFACE_FILES
    r = scan_judgement_surface(Path("."), JUDGEMENT_SURFACE_FILES)
    assert r["status"] == "CLEAN", {"missing": r["missing_files"], "leaks": r["leaks"]}
    assert r["scanned_files"] == len(JUDGEMENT_SURFACE_FILES)


def test_06_evaluate_composite():
    ev = evaluate(Path("."))
    assert ev["status"] == "MUP_GREEN", ev["p1"]["leaks"]
    assert ev["p2"]["status"] in ("CLEAN", "NO_EVENTS")


def test_07_six_fields_constant():
    import tempfile
    root = Path(tempfile.mkdtemp())
    for out in (scan_judgement_surface(root, ["x.json"]),
                audit_consumption_axis([])):
        assert out["six_fields"] == SIX_FIELDS, out
    sc = selfcheck()
    assert all(sc[k] is v for k, v in SIX_FIELDS.items()), sc
