# -*- coding: utf-8 -*-
"""§4S806 冲突隔离旁车对齐与去留痕守卫测试（用户终局裁定，不进 verdict）。"""
import ast
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import evolution_cycle as E  # noqa: E402

AUD = ROOT / "audit_conflict_sidecar_alignment_20261226"
LEGACY_CONFLICTS = ROOT / E.HISTORICAL_ATTEST_DIR / "sidecar_conflicts.json"


def test_01_prereg_anchors_scope_and_ast_guard():
    anchors = json.loads((AUD / "anchors.json").read_text(encoding="utf-8"))
    scope = json.loads((AUD / "anchor_scope.json").read_text(encoding="utf-8"))
    assert anchors["count"] == len(anchors["anchors"]) == 37
    assert (set(scope["defect_evidence_locked_ids"])
            | set(scope["baseline_value_locked_ids"])
            | set(scope["current_source_ids"])) == {a["id"] for a in anchors["anchors"]}
    assert len(scope["defect_evidence_locked_ids"]) == 25
    assert scope["baseline_value_locked_ids"] == ["C34", "C35", "C36"]
    assert len(scope["current_source_ids"]) == 9
    for name in ("prereg.json", "anchors.json", "baseline.json", "anchor_scope.json"):
        p = AUD / name
        sid = p.with_name(p.name + ".sha256")
        assert sid.is_file() and sid.read_text().split()[0] == hashlib.sha256(p.read_bytes()).hexdigest()
    pre = json.loads((AUD / "prereg.json").read_text(encoding="utf-8"))
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["probed_artifact"] == "alignment_receipt.json"
    assert pre["authorization_verbatim"] == E.CONFLICT_ALIGN_USER_RULING
    assert pre["anchors_sha8"] == hashlib.sha256((AUD / "anchors.json").read_bytes()).hexdigest()[:8]
    assert pre["six_fields_boundary"] == E.SIX_FIELDS_EXPECT
    assert pre["authority_basis"].startswith("AGENTS.md §5")
    src = (ROOT / "tools/evolution_cycle.py").read_text(encoding="utf-8")
    for bad in ("urllib", "requests", "socket", "http.client", "ftplib", "getenv", "environ"):
        assert bad not in src
    tree = ast.parse(src)
    assert sum(1 for n in ast.walk(tree) if isinstance(n, ast.Attribute)
               and isinstance(n.value, ast.Name) and n.value.id == "subprocess"
               and n.attr == "run") == 1
    assert E.verify_audit(AUD)["all_ok"] is True


def test_02_alignment_exact_and_no_quarantine_trace():
    assert not LEGACY_CONFLICTS.exists()
    assert not LEGACY_CONFLICTS.with_name(LEGACY_CONFLICTS.name + ".sha256").exists()
    man = json.loads((ROOT / E.ATTEST_MANIFEST).read_text(encoding="utf-8"))
    assert man["no_conflict_quarantine"] is True
    assert man["no_historical_primary_artifact_mutation"] is True
    assert "preserved_conflicts" not in man and "no_conflict_sidecar_overwrite" not in man
    assert man["attested_count"] == len(man["attested_files"]) == 604  # §4S893 认证维护：43 缺失旁车补录（attest-historical v1，主产物零改动）+ 新增 audit 目录 18 → tiers tier1 22/tier2 181、attested 515→558→604（§4S908 补录 46）
    assert any(item["target"] == E.CONFLICT_ALIGN_TARGET for item in man["attested_files"])
    scan = E._attest_scan()
    assert scan["missing"] == [] and scan["mismatch"] == []
    sid = ROOT / (E.CONFLICT_ALIGN_TARGET + ".sha256")
    assert sid.read_text().split()[0] == E.CONFLICT_ALIGN_CURRENT_SHA
    assert E.sha256_file(ROOT / E.CONFLICT_ALIGN_TARGET) == E.CONFLICT_ALIGN_CURRENT_SHA
    posture = E.historical_sidecar_posture()
    assert posture["ok"] is True and posture["conflicts"] == []
    assert posture["conflict_quarantine"] is False and posture["attested_count"] == 604


def test_03_tiered_managed_and_full_panorama():
    m = E.discover_managed_dirs()
    # §4S837 新增 1 个 Tier-2 审计目录（每周制约普查固定目录，无外部一手锚点，不伪造 Tier-1）
    assert m["tiers"] == {"tier1": 22, "tier2": 191}  # §4S840 新增 1 个 Tier-2 审计目录  # §4S839 新增 1 个 Tier-2 审计目录  # §4S851-855 再基线：新增 4 个 Tier-2 审计目录（蒸馏根治/样本库/WorldShop 评估/skill 消融）  # §4S855 补记五：+1（audit_toolchain_sufficiency_20261229）  # §4S855 补记六：+1（audit_arxiv_bbm_261236600_20261229）  # §4S855 补记七：+1（audit_hamel_benchmarks_20261229）  # §4S855 补记八：+1（audit_darwin_skill_20261230）  # §4S855 补记十三：+1（audit_pcc_dynamic_oracle_20261230）  # §4S855 补记十五：+1（audit_safari_beyond_warm_starts_20261230）  # §4S855 补记十五精确同步：+2（audit_safari_rsi_20261230 取料目录 + audit_safari_beyond_warm_starts_20261230 精研目录）
    assert "conflict_quarantine" not in m
    assert E.CONFLICT_ALIGN_TARGET.rsplit("/", 1)[0] in m["tier2_historical_dirs"]
    assert E.sidecar_audit(*m["all_sidecar_managed_dirs"])["ok"] is True
    d = E.doctor()
    assert d["all_ok"] is True and d["sidecar_gaps_count"] == 0
    assert d["historical_sidecar_posture"]["ok"] is True
    assert d["legacy_anchor_schema_count"] == 7
    assert all("explained_conflict_attested" not in g["gaps"] for g in d["historical_gaps"])
    assert E.accept()["all_ok"] is True


def test_04_negative_only_exact_ruling_whitelist_may_align(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "ROOT", tmp_path)
    monkeypatch.setattr(E, "frozen_five_check", lambda: {"all_ok": True})
    monkeypatch.setattr(E, "verdict_boundary_check", lambda: {"all_ok": True})
    (tmp_path / "AGENTS.md").write_text("verdict_unchanged = True\n", encoding="utf-8")
    (tmp_path / "OPERATING_AUTHORITY.md").write_text("verdict_unchanged = True\n", encoding="utf-8")
    (tmp_path / "audit_l3_gap_targeted").mkdir()
    (tmp_path / "audit_l3_gap_targeted/result.json").write_text(json.dumps(
        {"verdict": "GAP_INCONCLUSIVE", "l3_claimed": False, "absolute_claimed": False}),
        encoding="utf-8")
    res_p = tmp_path / "audit_l3_gap_targeted/result.json"
    (res_p.with_name(res_p.name + ".sha256")).write_text(
        f"{E.sha256_file(res_p)}  {res_p.name}\n", encoding="utf-8")
    (tmp_path / E.HISTORICAL_ATTEST_DIR).mkdir()
    d = tmp_path / "audit_dummy"
    d.mkdir()
    (d / "a.json").write_text('{"k": 1}\n', encoding="utf-8")
    (d / "b.json").write_text('{"k": 2}\n', encoding="utf-8")
    bad_sid = d / "b.json.sha256"
    bad_sid.write_text("0" * 64 + "  b.json\n", encoding="utf-8")
    with pytest.raises(E.CycleGuardError, match="非裁定白名单内的旁车失配"):
        E.attest_historical(dry_run=True)
    assert bad_sid.read_text().startswith("0" * 64)
    assert not (d / "a.json.sha256").exists()
    bad_sid.unlink()
    real = E.attest_historical()
    assert real["result"] == "HISTORICAL_SIDECARS_ATTESTED"
    assert real["alignments"] == [] and len(real["to_attest"]) == 2
    for name in ("a.json", "b.json"):
        assert (d / (name + ".sha256")).read_text().split()[0] == E.sha256_file(d / name)


def test_05_posture_refuses_revived_conflict_manifest(monkeypatch):
    with monkeypatch.context() as mp:
        mp.setattr(E, "historical_sidecar_posture", lambda: {"ok": False})
        with pytest.raises(E.CycleGuardError, match="历史旁车姿态守卫非绿"):
            E.finalize(run_pytest=False)
    # 复活冲突隔离清单时姿态守卫必须拒绝（不静默容忍留痕回潮）
    monkeypatch.setattr(E, "ROOT", ROOT)
    orig_read = E._attest_scan
    monkeypatch.setattr(E, "_attest_scan", lambda: {
        **orig_read(), "mismatch": [{"target": E.CONFLICT_ALIGN_TARGET,
                                    "sidecar": "prereg.json.sha256",
                                    "sidecar_sha256": E.CONFLICT_ALIGN_OLD_SIDECAR_SHA,
                                    "current_sha256": E.CONFLICT_ALIGN_CURRENT_SHA}]})
    assert E.historical_sidecar_posture()["ok"] is False


def test_06_metrics_monotonic_and_invariants():
    m = E.metrics()
    assert m["subcommands"] == 12 and m["doctor_all_ok"] is True
    assert m["tier1_managed_dirs"] == 22 and m["tier2_historical_dirs"] == 191  # §4S840 Tier-2 单调演进  # §4S855 补记五 +1  # §4S855 补记六：+1（audit_arxiv_bbm_261236600_20261229）  # §4S855 补记七：+1（audit_hamel_benchmarks_20261229）  # §4S855 补记八：+1（audit_darwin_skill_20261230）  # §4S855 补记十三：+1（audit_pcc_dynamic_oracle_20261230）  # §4S855 补记十五：+1（audit_safari_beyond_warm_starts_20261230）  # §4S855 补记十五精确同步：+2（audit_safari_rsi_20261230 取料目录 + audit_safari_beyond_warm_starts_20261230 精研目录）
    assert "conflict_quarantine" not in m
    assert m["sidecar_gaps_count"] == 0 and m["sidecars_checked"] >= 647
    assert E.frozen_five_check()["all_ok"] is True
    assert E.verdict_boundary_check()["all_ok"] is True
    assert E.SIX_FIELDS_EXPECT == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
