# -*- coding: utf-8 -*-
"""自进化执行器覆盖盘点补强守卫测试（§4S802，C1–C9，不进 verdict）。"""
import ast
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import evolution_cycle as E  # noqa: E402

AUD = ROOT / "audit_self_evolution_coverage_20261225"
PLAN = AUD / "sync_plan_coverage.json"


def _plan():
    return json.loads(PLAN.read_text(encoding="utf-8"))


def test_01_anchors_scope_sidecars_and_verify_audit():
    doc = json.loads((AUD / "anchors.json").read_text(encoding="utf-8"))
    scope = json.loads((AUD / "anchor_scope.json").read_text(encoding="utf-8"))
    assert doc["count"] == len(doc["anchors"]) == 23 and doc["all_passed"] is True
    assert len(scope["defect_evidence_locked_ids"]) == 9
    assert len(scope["baseline_value_locked_ids"]) == 3
    assert len(scope["current_source_ids"]) == 11
    assert (set(scope["defect_evidence_locked_ids"])
            | set(scope["baseline_value_locked_ids"])
            | set(scope["current_source_ids"])) == {a["id"] for a in doc["anchors"]}
    for f in ("prereg.json", "anchors.json", "baseline.json", "anchor_scope.json",
              "sync_plan_coverage.json", "sync_receipt.json"):
        sid = AUD / (f + ".sha256")
        assert sid.read_text().split()[0] == hashlib.sha256((AUD / f).read_bytes()).hexdigest()
    r = E.verify_audit(AUD)
    assert r["all_ok"] is True and r["bad_anchors"] == []
    assert r["locked_defect_evidence_count"] == 9
    assert r["locked_baseline_value_count"] == 3
    assert r["current_source_checked"] == 11
    assert r["evidence_scope"] == "structural_anchor_and_lock_check_not_verdict"


def test_02_c1_append_only_comment_history_restored():
    """C1 负向自咬：历史注释逐字独立保留，禁止尾部替换吞并。"""
    for rel in E.SYNC_TARGETS:
        raw = (ROOT / rel).read_text(encoding="utf-8")
        assert not any(line.count("    # §4S") > 1 for line in raw.splitlines())
        for old, new, idx, sec in ((146, 147, 11, "§4S800"),
                                   (147, 148, 12, "§4S801"),
                                   (148, 149, 13, "§4S802")):
            line = E._exact_comment_line(raw, old, new, idx)
            assert line.startswith(f"    # {sec} 新增 1 个审计目录（")
            assert f"→ total {old}→{new}，其余不变（RDB-{idx}）" in line
    raw = (ROOT / "tests/test_evidence_chain.py").read_text(encoding="utf-8")
    with pytest.raises(E.CycleGuardError, match="注释整行不唯一/缺失"):
        E._exact_comment_line(raw, 999, 1000, 999)


def test_03_c2_verdict_boundary_live_and_negative(monkeypatch):
    b = E.verdict_boundary_check()
    assert b["all_ok"] is True and b["triplet"] == E.VERDICT_EXPECT
    assert b["six_fields_in_agents"] is True and b["six_fields_in_authority"] is True
    p = E.probe()
    assert p["verdict_triplet_ok"] is True and p["six_fields_ok"] is True
    monkeypatch.setattr(E, "VERDICT_EXPECT",
                        {"verdict": "L3", "l3_claimed": True, "absolute_claimed": True})
    assert E.verdict_boundary_check()["triplet_ok"] is False


def test_04_c3_sidecar_panorama_and_snapshot(monkeypatch):
    dirs = E.discover_managed_dirs()["all_sidecar_managed_dirs"]
    s = E.sidecar_audit(*dirs)
    assert s["ok"] is True and s["missing"] == [] and s["mismatch"] == []
    assert s["checked"] >= 57
    assert s["min_required"] == max(E.MIN_SIDECARS, E._managed_registry().get("sidecars_floor", E.MIN_SIDECARS))
    with monkeypatch.context() as mp:
        mp.setattr(E, "MIN_SIDECARS", 9999)
        assert E.sidecar_audit("audit_external")["ok"] is False
    a = E.accept()
    assert a["verdict_boundary"]["all_ok"] is True
    assert a["live_state_snapshot"]["round_ok"] is True
    assert a["all_ok"] is True


def test_05_c4_pytest_fatal_markers_negative(tmp_path):
    good = E.count_pytest_progress(Path("/tmp/evolution_cycle_full_pytest_final_20261225.log"))
    assert (good["passed"], good["skipped"], good["failed"]) == (12886, 2, 0)
    assert good["ok"] is True and good["fatal_lines"] == []
    p = tmp_path / "collect.log"
    p.write_text("================ ERRORS ================\nERROR collecting tests/test_x.py\n", encoding="utf-8")
    with pytest.raises(E.CycleGuardError, match="无进度行"):
        E.count_pytest_progress(p)
    for name, text in (
        ("internal.log", "INTERNALERROR> ValueError: boom\n... [100%]\n"),
        ("summary.log", "... [100%]\nFAILED tests/test_x.py::test_y\n"),
    ):
        p = tmp_path / name
        p.write_text(text, encoding="utf-8")
        r = E.count_pytest_progress(p)
        assert r["ok"] is False and r["fatal_lines"], name
    empty = tmp_path / "empty.log"
    empty.write_text("", encoding="utf-8")
    with pytest.raises(E.CycleGuardError, match="无进度行"):
        E.count_pytest_progress(empty)
    detail = tmp_path / "detail.log"
    detail.write_text(".... [100%]\nE       assert False\nE         \n", encoding="utf-8")
    r = E.count_pytest_progress(detail)
    assert r["passed"] == 4 and r["failed"] == 0
    assert [s.strip() for s in r["suspect_non_progress_lines"]] == ["E"]


def test_06_c5_backup_content_exact(tmp_path):
    lab = tmp_path / "case_labels_rebaseline_deadbeef.json"
    lab.write_text("B", encoding="utf-8")
    res = tmp_path / "result_rebaseline_deadbeef.json"
    res.write_text(json.dumps({"prereg_sha8": "deadbeef",
                               "case_labels_sha256": E.sha256_file(lab)}), encoding="utf-8")
    ok = E.verify_backup_content(tmp_path, "deadbeef")
    assert ok["ok"] is True and len(ok["checked"]) == 2
    lab.write_text("B-TAMPERED", encoding="utf-8")
    bad = E.verify_backup_content(tmp_path, "deadbeef")
    assert bad["ok"] is False and bad["bad"] == ["case_labels_rebaseline_deadbeef.json:sha256"]
    lab.write_text("B", encoding="utf-8")
    res.write_text(json.dumps({"prereg_sha8": "00000000",
                               "case_labels_sha256": E.sha256_file(lab)}), encoding="utf-8")
    assert E.verify_backup_content(tmp_path, "deadbeef")["bad"] == ["result_rebaseline_deadbeef.json:prereg_sha8"]
    lab.unlink()
    assert E.verify_backup_content(tmp_path, "deadbeef")["ok"] is False


def test_07_c6_dynamic_authorization_and_history_policy():
    p = _plan()
    rdb = json.loads((ROOT / "audit_external" / "prereg_real_data_baseline_maintenance13_20261225.json").read_text())
    e1 = json.loads((ROOT / "audit_external" / "prereg_e1_frozen_set_rebaseline14_20261225.json").read_text())
    assert rdb["authorization_at"] == p["authorization_at"]
    assert e1["authorization_at"] == p["authorization_at"]
    assert "21:21:38" not in rdb["authorization_at"] + e1["authorization_at"]
    assert "dc2fd2c5" in e1["rebaseline"]["history_policy"]
    assert "5f711c9d" not in e1["rebaseline"]["history_policy"]  # 排除自身，断点续跑确定性


def test_08_c7_plan_integrity_negative(tmp_path):
    import tempfile
    for mutate in (
        lambda d: d.update({"frozen_expect": {**d["frozen_expect"],
                                             "life_kernel/kernel.py": "0" * 8}}),
        lambda d: d.update({"rdb_parent_sha8": "0" * 8}),
        lambda d: d.update({"predicted_e1_l3_sha256": "0" * 64}),
        lambda d: d["exact_sync"].update({"other_three_unchanged": [34, 31, 29]}),
        lambda d: d.update({"expected_after": {**d["expected_after"], "decision_digest_exact": {"gap_clusters": 40, "total_decisions": 43}}}),
    ):
        q = _plan()
        mutate(q)
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False, dir=tmp_path) as fh:
            json.dump(q, fh, ensure_ascii=False)
            tmp = Path(fh.name)
        with pytest.raises(E.CycleGuardError):
            E.sync(tmp, dry_run=True)


def test_09_c8_verify_audit_negative(monkeypatch):
    orig = E.sha256_file
    monkeypatch.setattr(E, "sha256_file",
                        lambda p: "0" * 64 if p.name == "anchor_scope.json" else orig(p))
    r = E.verify_audit(AUD)
    assert r["all_ok"] is False and r["checks"]["anchor_scope_sidecar"] is False
    monkeypatch.undo()
    r = E.verify_audit(AUD)
    assert r["all_ok"] is True


def test_10_real_run_receipt_and_no_network_ast():
    rc = json.loads((AUD / "sync_receipt.json").read_text(encoding="utf-8"))
    assert rc["result"] == "SYNC_AND_E1_PASS" and (rc["old"], rc["new"]) == (148, 149)
    assert all(rc["e1"]["checks"].values()) and "VERIFY 35/35 PASS" in rc["e1"]["verify_tail"]
    src = (ROOT / "tools/evolution_cycle.py").read_text(encoding="utf-8")
    for bad in ("urllib", "requests", "socket", "http.client", "ftplib", "getenv", "environ"):
        assert bad not in src
    tree = ast.parse(src)
    assert sum(1 for n in ast.walk(tree) if isinstance(n, ast.Attribute)
               and isinstance(n.value, ast.Name) and n.value.id == "subprocess"
               and n.attr == "run") == 1


def test_11_six_fields_and_three_values_conserved():
    res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    assert res["verdict"] == "GAP_INCONCLUSIVE"
    assert res["l3_claimed"] is False and res["absolute_claimed"] is False
    assert E.SIX_FIELDS_EXPECT == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
