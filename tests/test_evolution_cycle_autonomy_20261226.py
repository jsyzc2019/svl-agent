# -*- coding: utf-8 -*-
"""自进化自动化运能强化守卫测试（§4S804，A1–A5，不进 verdict）。"""
import ast
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import evolution_cycle as E  # noqa: E402

AUD = ROOT / "audit_self_evolution_ops_20261226"


def test_01_lock_anchors_scope_and_no_network_ast():
    anchors = json.loads((AUD / "anchors.json").read_text(encoding="utf-8"))
    scope = json.loads((AUD / "anchor_scope.json").read_text(encoding="utf-8"))
    assert anchors["count"] == len(anchors["anchors"]) == 27
    assert (set(scope["defect_evidence_locked_ids"])
            | set(scope["baseline_value_locked_ids"])
            | set(scope["current_source_ids"])) == {a["id"] for a in anchors["anchors"]}
    assert len(scope["defect_evidence_locked_ids"]) == 5
    assert len(scope["baseline_value_locked_ids"]) == 1
    assert len(scope["current_source_ids"]) == 21
    for f in ("prereg.json", "anchors.json", "baseline.json", "anchor_scope.json"):
        sid = AUD / (f + ".sha256")
        assert sid.read_text().split()[0] == hashlib.sha256((AUD / f).read_bytes()).hexdigest()
    p = json.loads((AUD / "prereg.json").read_text(encoding="utf-8"))
    assert p["probe_file_exists_at_lock"] is False
    assert p["anchors_sha8"] == hashlib.sha256((AUD / "anchors.json").read_bytes()).hexdigest()[:8]
    assert p["six_fields_boundary"] == E.SIX_FIELDS_EXPECT
    src = (ROOT / "tools/evolution_cycle.py").read_text(encoding="utf-8")
    for bad in ("urllib", "requests", "socket", "http.client", "ftplib", "getenv", "environ"):
        assert bad not in src
    tree = ast.parse(src)
    assert sum(1 for n in ast.walk(tree) if isinstance(n, ast.Attribute)
               and isinstance(n.value, ast.Name) and n.value.id == "subprocess"
               and n.attr == "run") == 1
    assert E.verify_audit(AUD)["all_ok"] is True


def test_02_a1_managed_dirs_auto_discovery():
    m = E.discover_managed_dirs()
    assert "audit_neuron_based_attention_20261225" in m["auto_discovered"]
    assert "audit_self_evolution_coverage_20261225" in m["auto_discovered"]
    assert "audit_external" in m["managed_dirs"]
    s = E.sidecar_audit(*m["all_sidecar_managed_dirs"])
    assert s["ok"] is True and s["missing"] == [] and s["mismatch"] == []
    assert s["checked"] >= 70


def test_03_a1_negative_sidecar_and_floor(monkeypatch):
    m = E.discover_managed_dirs()
    orig = E.sha256_file
    with monkeypatch.context() as mp:
        mp.setattr(E, "sha256_file",
                   lambda p: "0" * 64 if p.name == "anchors.json" else orig(p))
        assert E.sidecar_audit(*m["all_sidecar_managed_dirs"])["ok"] is False
    with monkeypatch.context() as mp:
        mp.setattr(E, "MIN_SIDECARS", 9999)
        assert E.sidecar_audit(*m["all_sidecar_managed_dirs"])["ok"] is False
    assert E._command_allowed([sys.executable, "-m", "pytest", "-q"]) is False


def test_04_a2_command_whitelist_exact_and_log_path_guard():
    assert E._command_allowed([sys.executable, "tools/status.py", "--quick"]) is True
    assert E._command_allowed([sys.executable, "tools/status.py", "--quick", "--extra"]) is False
    assert E._command_allowed([sys.executable, "-c", "print(1)"]) is False
    e1_script = str(ROOT / "audit_e1_dual_gate_shadow_20261223/e1_shadow_run.py")
    rel = "audit_e1_dual_gate_shadow_20261223/e1_shadow_run.py"
    prereg = "audit_external/prereg_e1_frozen_set_rebaseline15_20261225.json"
    assert E._command_allowed([sys.executable, rel, "--prereg", prereg]) is True
    assert E._command_allowed([sys.executable, rel, "--prereg", "audit_external/../../etc/passwd"]) is False
    assert E._command_allowed([sys.executable, rel, "--prereg", prereg, "--extra"]) is False
    assert "e1_shadow_run.py" in e1_script
    with pytest.raises(E.CycleGuardError, match="pytest 日志路径"):
        E.finalize(Path("/tmp/arbitrary.log"), run_pytest=False)


def test_05_a2_finalize_chain_ordered_and_fail_fast(monkeypatch):
    calls = []

    def fake_run(cmd, *, timeout=900):
        calls.append(cmd[1])
        return {"cmd": cmd, "rc": 0, "stdout": "", "stderr": "", "sec": 0.01}

    monkeypatch.setattr(E, "run_local", fake_run)
    monkeypatch.setattr(E, "quick_green", lambda: {"ok": True, "sec": 0.01})
    monkeypatch.setattr(E, "accept", lambda log: {"all_ok": True})
    r = E.finalize(run_pytest=False)
    assert r["result"] == "FINALIZE_ALL_OK"
    assert calls == ["build_readme_stats.py", "tools/release_manifest.py"]
    assert r["boundary"]["no_push"] is True

    def fail_run(cmd, *, timeout=900):
        calls.append("FAIL")
        return {"cmd": cmd, "rc": 1, "stdout": "", "stderr": "boom", "sec": 0.01}

    monkeypatch.setattr(E, "run_local", fail_run)
    with pytest.raises(E.CycleGuardError, match="快照/文档统计同步失败"):
        E.finalize(run_pytest=False)


def test_06_a3_ledger_append_negative(tmp_path, monkeypatch):
    body = tmp_path / "body.md"
    body.write_text("- **测试条目**：append-only 负向自咬。\n", encoding="utf-8")
    before = E.sha256_file(ROOT / "SESSION_HANDOFF.md")
    with pytest.raises(E.CycleGuardError, match="章节号未严格递增"):
        E.ledger_append(section="§4S803", title="重复章节", body_file=body, dry_run=True)
    bad_body = tmp_path / "bad.md"
    bad_body.write_text("<!-- §4S999 -->\n伪造历史标记\n", encoding="utf-8")
    with pytest.raises(E.CycleGuardError, match="不得含历史章节标记"):
        E.ledger_append(section="§4S999", title="标记污染", body_file=bad_body, dry_run=True)
    with monkeypatch.context() as mp:
        mp.setattr(E, "frozen_five_check", lambda: {"all_ok": False, "checks": {}})
        with pytest.raises(E.CycleGuardError, match="冻结五件套非绿"):
            E.ledger_append(section="§4S999", title="冻结失配", body_file=body, dry_run=True)
    r = E.ledger_append(section="§4S999", title="干跑", body_file=body, dry_run=True)
    assert r["result"] == "DRY_RUN_NO_WRITE"
    assert E.sha256_file(ROOT / "SESSION_HANDOFF.md") == before


def test_07_a3_real_ledger_append_conserved():
    raw = (ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8")
    # §4S908 根修：原宽松 regex 对账本散文内嵌字面量（如 §4S894 权威漂移披露引用
    # `<!-- §4S872–893 -->`）假阳性致乱序误报；真章节 marker 恒在行首，锚定行首即消除
    rounds = [int(s) for s in __import__("re").findall(r"(?m)^<!-- §4S(\d+)", raw)]
    assert rounds == sorted(rounds)  # 历史账本允许同章节多点 append，不回改历史
    assert rounds[-1] >= 804
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(E.HANDOFF_FROZEN_LINES))
    assert hashlib.sha256(head).hexdigest()[:8] == E.HANDOFF_FROZEN_SHA


def test_08_a4_init_audit_dry_run_and_real(tmp_path, monkeypatch):
    monkeypatch.setattr(E, "ROOT", tmp_path)
    src = tmp_path / "source_article.txt"
    src.write_text("\n".join(
        f"One distinctive verbatim line {i:02d} about structural discipline and evidence chain."
        for i in range(1, 31)) + "\n", encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text(
        "3. **判定边界**：三值\nverdict_unchanged = True\n", encoding="utf-8")
    (tmp_path / "OPERATING_AUTHORITY.md").write_text("verdict_unchanged = True\n", encoding="utf-8")
    (tmp_path / "audit_l3_gap_targeted").mkdir()
    (tmp_path / "audit_l3_gap_targeted/result.json").write_text(
        json.dumps({"verdict": "GAP_INCONCLUSIVE", "l3_claimed": False,
                    "absolute_claimed": False}), encoding="utf-8")
    kw = dict(audit_dir="audit_dogfood_20261226", source_file=src,
              authorization="测试授权原文", probed_artifact="REPORT_PENDING.md", trigger="狗食自测")
    dry = E.init_audit(**kw, dry_run=True)
    assert dry["result"] == "DRY_RUN_NO_WRITE" and dry["anchors_count"] == 30
    assert not (tmp_path / "audit_dogfood_20261226").exists()
    real = E.init_audit(**kw, dry_run=False)
    assert real["result"] == "INIT_AUDIT_LOCKED"
    base = tmp_path / "audit_dogfood_20261226"
    for f in ("anchors.json", "baseline.json", "prereg.json"):
        assert (base / (f + ".sha256")).read_text().split()[0] == E.sha256_file(base / f)
    assert E.verify_audit(base)["all_ok"] is True
    (tmp_path / "REPORT2.md").write_text("already exists\n", encoding="utf-8")
    with pytest.raises(E.CycleGuardError, match="拒绝事后补锁"):
        E.init_audit(**{**kw, "audit_dir": "audit_dogfood2_20261226",
                        "probed_artifact": "REPORT2.md"}, dry_run=True)
    with pytest.raises(E.CycleGuardError, match="审计目录已存在"):
        E.init_audit(**kw, dry_run=True)
    short = tmp_path / "short.txt"
    short.write_text("too short\n", encoding="utf-8")
    with pytest.raises(E.CycleGuardError, match="唯一锚点不足"):
        E.init_audit(**{**kw, "audit_dir": "audit_short_20261226", "source_file": short},
                     dry_run=True)


def test_09_a5_doctor_reports_historical_gaps_truthfully():
    d = E.doctor()
    assert d["all_ok"] is True
    assert d["historical_gaps_count"] > 0
    mismatch = [g for g in d["historical_gaps"]
                if any("mismatched_sidecars" in x for x in g["gaps"])]
    assert mismatch == []
    assert d["sidecar_gaps_count"] == 0
    assert any("audit_safari_2612.18956_20261214" == g["dir"]
               and "legacy_anchor_schema" in g["gaps"] for g in d["historical_gaps"])
    assert d["managed"]["auto_discovered"]
    assert d["sidecars"]["ok"] is True


def test_10_a5_metrics_and_monotonic_floor(monkeypatch):
    m = E.metrics()
    assert m["subcommands"] == 12 and m["doctor_all_ok"] is True
    assert m["sidecars_checked"] >= 70 and m["auto_discovered"] >= 3
    monkeypatch.setattr(E, "_managed_registry",
                        lambda: {"managed_dirs": [], "sidecars_floor": 99999})
    with pytest.raises(E.CycleGuardError, match="旁车基线倒退"):
        E.metrics(write=True)


def test_11_accept_full_panorama():
    a = E.accept()
    assert a["all_ok"] is True
    assert a["verdict_boundary"]["all_ok"] is True
    assert a["sidecars"]["ok"] is True
    assert "audit_neuron_based_attention_20261225" in a["managed_audit_checks"]
    assert all(a["managed_audit_checks"].values())
    assert a["live_state_snapshot"]["round_ok"] is True


def test_12_six_fields_and_three_values_conserved():
    res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    assert res["verdict"] == "GAP_INCONCLUSIVE"
    assert res["l3_claimed"] is False and res["absolute_claimed"] is False
    assert E.SIX_FIELDS_EXPECT == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
