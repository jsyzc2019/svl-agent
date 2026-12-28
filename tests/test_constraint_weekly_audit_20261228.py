# -*- coding: utf-8 -*-
"""§4S837 守卫：每周制约普查、workflow 凭据分用、云端姿态只读与白名单根治。"""
from __future__ import annotations

import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "audit_constraint_weekly_20261228"
SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}


def _six_ok(obj: dict) -> bool:
    return (obj.get("verdict") == "GAP_INCONCLUSIVE"
            and all(obj.get(k) == v for k, v in SIX.items())
            and obj.get("auto_adopt_allowed") is False)


def test_01_prereg_and_weekly_report_sidecars():
    for rel in ("prereg.json", "weekly_2026-W53.json"):
        p = AUDIT / rel
        assert p.is_file(), rel
        sidecar = AUDIT / (rel + ".sha256")
        assert sidecar.is_file(), rel + ".sha256"
        digest, target = sidecar.read_text(encoding="utf-8").strip().split("  ", 1)
        assert digest == hashlib.sha256(p.read_bytes()).hexdigest()
        assert target == "audit_constraint_weekly_20261228/" + rel
    prereg = json.loads((AUDIT / "prereg.json").read_text(encoding="utf-8"))
    assert prereg["schema"] == "constraint-weekly-prereg/v1"
    assert prereg["recon_disclosure"]
    assert prereg["acceptance"]["frozen_five_unchanged"] == [
        "b030e858", "fe56291b", "5f7a2584", "0f3ccb13", "b7a34ffd"]
    report = json.loads((AUDIT / "weekly_2026-W53.json").read_text(encoding="utf-8"))
    assert report["schema"] == "constraint-weekly-audit/v1" and _six_ok(report)
    assert report["week"] == "2026-W53"
    ids = [c["id"] for c in report["constraints"]]
    assert len(ids) == len(set(ids)) and "C-01" in ids and "C-12" in ids
    assert all(c["category"] in report["categories"] for c in report["constraints"])
    assert report["coverage"]["scanned"] and report["coverage"]["not_covered"]


def test_02_workflow_token_registered_readonly_metadata():
    from tools import local_credential_check as C
    r = C.check()
    assert r["all_registered_ok"] is True and _six_ok(r)
    by_role = {c["role"]: c for c in r["checked"]}
    assert set(by_role) == {"full_scope", "write_scope", "workflow_scope"}
    wf = by_role["workflow_scope"]
    assert wf["sha12"] == "7df3b449f117" and wf["bytes"] == 40
    assert wf["mode_ok"] is True and wf["outside_workspace"] is True
    text = json.dumps(r, ensure_ascii=False)
    assert "gh" + "p_" not in text and C._TOKEN_LIKE.search(text) is None


def test_03_dispatch_token_default_deny_and_fingerprint_whitelist():
    from tools import heartbeat_self_heal as H
    assert H.AUTHORIZED_DISPATCH_TOKEN_SHA12 == "7df3b449f117"
    assert H.AUTHORIZED_DISPATCH_TOKEN_FILE == "/root/uploads/1798458002651373901-svl-github-flow.txt"
    assert H.find_dispatch_token() == (None, "credential_boundary_default_denied")
    tok, src = H.find_dispatch_token(allow_dispatch=True)
    assert src == "registered_workflow_scope"
    assert tok and hashlib.sha256(tok.encode("ascii")).hexdigest()[:12] == H.AUTHORIZED_DISPATCH_TOKEN_SHA12
    del tok
    import pytest
    mp = pytest.MonkeyPatch()
    try:
        for bad in (H.AUTHORIZED_TOKEN_FILE,
                    "/root/uploads/1796123214251217447-github-svl-all_20261124_112155.txt",
                    "/root/uploads/1798261156776172844-svl-github-all.txt"):
            mp.setattr(H, "AUTHORIZED_DISPATCH_TOKEN_FILE", bad)
            assert H.find_dispatch_token(allow_dispatch=True) == (
                None, "authorized_dispatch_token_unavailable")
    finally:
        mp.undo()
    # 默认调用仍不联网、不 dispatch
    assert H.self_heal_once(dry_run=True)["allow_dispatch"] is False


def test_04_cloud_posture_default_denies_credentials_and_network(monkeypatch):
    from tools import cloud_posture as CP
    def _boom(*a, **kw):
        raise AssertionError("default cloud posture must not touch network")
    monkeypatch.setattr(CP, "_read_remote_ledger", _boom)
    r = CP.collect()
    assert r["status"] == "CLOUD_POSTURE_NOT_AUTHORIZED"
    assert r["credential_scope"] == "credential_boundary_default_denied"
    assert r["remote"] == {} and _six_ok(r)
    imports = set()
    for n in ast.walk(ast.parse((ROOT / "tools/constraint_weekly_audit.py").read_text(encoding="utf-8"))):
        if isinstance(n, ast.Import):
            imports.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            imports.add(n.module.split(".")[0])
    assert not (imports & {"requests", "urllib", "socket", "subprocess"})


def test_05_weekly_audit_readonly_default_and_path_containment(tmp_path):
    import pytest
    from tools import constraint_weekly_audit as CW
    out = CW.collect(week="2026-W52", cloud=False)
    assert out["schema"] == CW.SCHEMA and _six_ok(out)
    assert out["quick_green"] is True
    assert out["cloud_posture"] is None
    assert all(k in out["categories"] for c in out["constraints"] for k in (c["category"],))
    with pytest.raises(ValueError):
        CW._assert_out_path(tmp_path / "outside.json")
    assert CW._assert_out_path(ROOT / AUDIT / "weekly_2026-W53.json") == (
        ROOT / AUDIT / "weekly_2026-W53.json").resolve()


def test_06_cloud_workflow_ledger_whitelist_and_remote_nonce_source():
    wf = (ROOT / ".github/workflows/circadian_beat.yml").read_text(encoding="utf-8")
    assert wf.count("unified_scheduler_log.jsonl") == 2
    src = (ROOT / "tools/heartbeat_self_heal.py").read_text(encoding="utf-8")
    assert "base_beat_verification_source" in src
    assert "base_beat_nonce_matches_local" in src
    assert "stall_remote = read_remote_stall(token)" in src
    assert "AUTHORIZED_DISPATCH_TOKEN_SHA12" in src


def test_07_frozen_baseline_and_verdict_triplet_unchanged():
    from tools import status as S
    ok, detail = S.do_quick(verbose=False)
    assert ok is True
    frozen = (ROOT / "STATUS_QUICK_FROZEN_EXPECT.json")
    assert frozen.is_file() is False  # 冻结期望以 status.py 内常量为准，不另立副本
    res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    assert res["verdict"] == "GAP_INCONCLUSIVE"
    assert res["l3_claimed"] is False and res["absolute_claimed"] is False
