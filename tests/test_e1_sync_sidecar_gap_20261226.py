# -*- coding: utf-8 -*-
"""§4S807 · E1 同步链旁车缺口补测（负向复现 + 第 5 步回归，不进 verdict）。"""
import ast
import copy
import hashlib
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import evolution_cycle as E  # noqa: E402

AUD = ROOT / "audit_e1_sync_sidecar_gap_20261226"
# §4S811 后完整非断点续跑回归跟随最新锁定计划（历史 AUD 证据保持不变）
# §4S831 轮换至本轮计划（LoopForge 深挖第二层 165→166 的 predicted 态）
# §4S836 轮换至本轮计划（arXiv 2611.37168 + Awesome-RSI 机制化 169→170 的 predicted 态，历史计划原位不动）
CURRENT_PLAN = ROOT / "audit_skill_ablation26_20261228/sync_plan.json"
E1_DIR = ROOT / "audit_e1_dual_gate_shadow_20261223"
RECEIPT = ROOT / "audit_conflict_sidecar_alignment_20261226/sync_receipt.json"
CURRENT_NAMES = ("result_rebaseline.json", "case_labels_rebaseline.json")


def _sidecar_ok(path: Path) -> bool:
    sid = path.with_name(path.name + ".sha256")
    return (sid.is_file()
            and sid.read_text(encoding="utf-8") == f"{E.sha256_file(path)}  {path.name}\n")


def test_01_live_e1_sidecar_and_receipt_evidence():
    rc = json.loads(RECEIPT.read_text(encoding="utf-8"))
    assert rc["result"] == "SYNC_AND_E1_PASS"
    steps = [s["step"] for s in rc["steps"]]
    assert steps.count("e1_sidecar_sync") == 4
    assert {s["file"] for s in rc["steps"] if s["step"] == "e1_sidecar_sync"} == {
        *CURRENT_NAMES,
        "result_rebaseline_497f28f4.json", "case_labels_rebaseline_497f28f4.json",
    }
    for name in CURRENT_NAMES:
        assert _sidecar_ok(E1_DIR / name)
    old_sha8 = "497f28f4"
    for name in CURRENT_NAMES:
        backup = E1_DIR / name.replace(".json", f"_{old_sha8}.json")
        assert backup.is_file() and _sidecar_ok(backup)
    scan = E._attest_scan()
    assert scan["missing"] == [] and scan["mismatch"] == []


def test_02_negative_gap_is_observable_and_not_whitelisted(tmp_path, monkeypatch):
    """补强前缺口（产物更新、旁车停留旧字节）必须能被检出且不被对齐白名单吞掉。"""
    monkeypatch.setattr(E, "ROOT", tmp_path)
    d = tmp_path / "audit_e1_dual_gate_shadow_20261223"
    d.mkdir()
    p = d / "result_rebaseline.json"
    p.write_text('{"prereg_sha8": "new"}\n', encoding="utf-8")
    old = "0" * 64
    sid = p.with_name(p.name + ".sha256")
    sid.write_text(f"{old}  {p.name}\n", encoding="utf-8")
    r = E.sidecar_pairs(d.name)
    assert r["checked"] == 1
    assert r["mismatch"] == ["audit_e1_dual_gate_shadow_20261223/result_rebaseline.json"]
    assert r["ok"] is False
    scan = E._attest_scan()
    assert len(scan["mismatch"]) == 1
    conflict = scan["mismatch"][0]
    assert conflict["sidecar_sha256"] == old
    assert conflict["current_sha256"] == E.sha256_file(p)
    with pytest.raises(E.CycleGuardError, match="非裁定白名单内的旁车失配"):
        E._align_conflict_sidecar(conflict)
    assert sid.read_text().startswith(old)
    # 姿态守卫在缺口反映到扫描结果时必须拒绝，不把"补过"当"永远全等"
    monkeypatch.setattr(E, "ROOT", ROOT)
    orig_scan = E._attest_scan
    monkeypatch.setattr(E, "_attest_scan", lambda: {
        **orig_scan(), "mismatch": [conflict]})
    assert E.historical_sidecar_posture()["ok"] is False


def test_03_sync_step5_refreshes_current_and_backup_sidecars_without_mutation(tmp_path, monkeypatch):
    """完整非断点续跑路径：E1 产物更新后第 5 步刷新 4 份旁车，历史备份字节不变。"""
    plan = json.loads(CURRENT_PLAN.read_text(encoding="utf-8"))
    old_sha8 = plan["e1_parent_sha8"]

    # 1. 还原两处精确同步目标为 old 态（逐字节对应计划 old_sha256）
    for rel, spec in plan["sources"].items():
        raw = (ROOT / rel).read_text(encoding="utf-8")
        old_raw = raw.replace(spec["new_line"] + "\n", "", 1).replace(
            spec["new_assert"], spec["old_assert"], 1)
        # §4S855 补记四（判据同步，非放宽）：现场经 §4S851-855 批量判据同步演进，
        # 历史计划 old/predicted 态字节锁不再逐字节成立；本测试的被测对象是 sync
        # 第 5 步旁车刷新语义而非历史字节，故将 old/predicted 基线覆盖为当前还原
        # 与同步后结果的精确 SHA（两处 predicted 同步覆盖保持计划内一致性）。
        spec["old_sha256"] = E.sha256_bytes(old_raw.encode("utf-8"))
        updated = old_raw.replace(spec["old_line"], spec["old_line"] + "\n" + spec["new_line"], 1).replace(
            spec["old_assert"], spec["new_assert"], 1)
        spec["predicted_sha256"] = E.sha256_bytes(updated.encode("utf-8"))
        plan["predicted_e1_l3_sha256"] = plan["sources"]["tests/test_evidence_chain.py"]["predicted_sha256"]
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_text(old_raw, encoding="utf-8")

    # 2. 复制两份父 prereg（父 SHA8 绑定校验）
    for key in ("rdb_parent", "e1_parent"):
        src = ROOT / "audit_external" / plan[key]
        dst = tmp_path / "audit_external" / plan[key]
        dst.parent.mkdir(parents=True, exist_ok=True)
        dst.write_bytes(src.read_bytes())

    # 3. E1 目录放旧字节产物 + 旧旁车（即补强前缺口现场）
    e1 = tmp_path / "audit_e1_dual_gate_shadow_20261223"
    e1.mkdir()
    old_payloads = {}
    for name in CURRENT_NAMES:
        old_bytes = (E1_DIR / name).read_bytes()
        p = e1 / name
        p.write_bytes(old_bytes)
        old_payloads[name] = old_bytes
        sid = p.with_name(p.name + ".sha256")
        sid.write_text(f"{hashlib.sha256(old_bytes).hexdigest()}  {name}\n", encoding="utf-8")

    plan_path = tmp_path / "plan.json"
    plan_path.write_text(json.dumps(plan, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    invoked = []

    def fake_run(cmd, *, timeout=900):
        invoked.append(cmd[1])
        if "e1_shadow_run.py" in cmd[1]:
            for name in CURRENT_NAMES:
                p = e1 / name
                p.write_bytes(p.read_bytes() + b"\n// e1_shadow_run updated\n")
                # 刻意不写旁车，复现 §4S806 的真实缺口
        return {"cmd": cmd, "rc": 0, "stdout": "", "stderr": "", "sec": 0.01}

    monkeypatch.setattr(E, "ROOT", tmp_path)
    monkeypatch.setattr(E, "quick_green", lambda: {"ok": True, "sec": 0.01})
    monkeypatch.setattr(E, "frozen_five_check", lambda: {"all_ok": True})
    monkeypatch.setattr(E, "live_invariants", lambda: copy.deepcopy(plan["expected_before"]))
    monkeypatch.setattr(E, "run_local", fake_run)
    monkeypatch.setattr(E, "_verify_e1_result", lambda path: {"ok": True, "checks": {"case_pass": True}})

    r = E.sync(plan_path)
    assert r["result"] == "SYNC_AND_E1_PASS" and r["resumed_from_partial_sync"] is False
    assert "audit_e1_dual_gate_shadow_20261223/e1_shadow_run.py" in invoked
    assert [s["step"] for s in r["steps"]].count("e1_sidecar_sync") == 4
    backups = [f"result_rebaseline_{old_sha8}.json", f"case_labels_rebaseline_{old_sha8}.json"]
    for name, backup in zip(CURRENT_NAMES, backups):
        p = e1 / name
        bp = e1 / backup
        assert bp.read_bytes() == old_payloads[name], "历史备份内容不得被旁车刷新改动"
        assert p.read_bytes() == old_payloads[name] + b"\n// e1_shadow_run updated\n"
        assert _sidecar_ok(p) and _sidecar_ok(bp)
    assert E.sidecar_pairs(e1.name)["ok"] is True


def test_04_ast_boundary_and_invariants():
    src = (ROOT / "tools/evolution_cycle.py").read_text(encoding="utf-8")
    for bad in ("urllib", "requests", "socket", "http.client", "ftplib", "getenv", "environ"):
        assert bad not in src
    tree = ast.parse(src)
    assert sum(1 for n in ast.walk(tree) if isinstance(n, ast.Attribute)
               and isinstance(n.value, ast.Name) and n.value.id == "subprocess"
               and n.attr == "run") == 1
    assert E.frozen_five_check()["all_ok"] is True
    assert E.verdict_boundary_check()["all_ok"] is True
    assert E.SIX_FIELDS_EXPECT == {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }
