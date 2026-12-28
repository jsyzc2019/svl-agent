# -*- coding: utf-8 -*-
"""§4S839 守卫：Shift-Left 缺陷修复门、红绿见证、指令瘦身与工作流接线。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "audit_shift_left_20261228"
SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}


def _six_ok(obj: dict) -> bool:
    return (all(obj.get(k) == v for k, v in SIX.items())
            and obj.get("auto_adopt_allowed") is False
            and obj.get("auto_accepted") is False)


def test_01_prereg_anchors_and_sidecars():
    from svagent import shift_left_gate as G
    for rel in ("prereg.json", "verbatim_anchors.json", "witness_proof.json",
                "witnesses/red_green_witness_spec.json"):
        p = AUDIT / rel
        assert p.is_file(), rel
        sidecar = AUDIT / (rel + ".sha256")
        assert sidecar.is_file(), rel + ".sha256"
        digest, target = sidecar.read_text(encoding="utf-8").strip().split("  ", 1)
        assert digest == hashlib.sha256(p.read_bytes()).hexdigest()
        assert target == "audit_shift_left_20261228/" + rel
    prereg = json.loads((AUDIT / "prereg.json").read_text(encoding="utf-8"))
    assert prereg["schema"] == "shift-left-prereg/v1"
    assert prereg["acceptance"]["frozen_five_unchanged"] == [
        "b030e858", "fe56291b", "5f7a2584", "0f3ccb13", "b7a34ffd"]
    anchors = json.loads((AUDIT / "verbatim_anchors.json").read_text(encoding="utf-8"))
    assert anchors["total"] == len(anchors["anchors"]) == 51
    for a in anchors["anchors"]:
        src = ROOT / a["file"]
        assert hashlib.sha256(src.read_bytes()).hexdigest() == a["source_sha256"]
        assert src.read_text(encoding="utf-8").count(a["text"]) == 1
        assert a["count"] == 1
    # 核心原话逐字锚定
    assert G.SHIFT_LEFT_PROMPT in (AUDIT / "tweet_text.txt").read_text(encoding="utf-8")


def test_02_ladder_selects_earliest_available_check():
    from svagent import shift_left_gate as G
    r = G.select_earliest_check([
        {"kind": "unit_guard", "catches": True, "exists": False, "ref": "tests/x.py"},
        {"kind": "lint_rule", "catches": True, "exists": True, "ref": "eslint/no-x"},
    ])
    assert r["status"] == "SELECTED" and r["kind"] == "lint_rule"
    assert r["action"] == "USE_EXISTING_CHECK" and r["earlier_than_any_test"] is True
    assert _six_ok(r)
    # 类型检查能捕获时优先于一切测试/规则
    r2 = G.select_earliest_check([
        {"kind": "lint_rule", "catches": True, "exists": True},
        {"kind": "type_check", "catches": True, "exists": False},
    ])
    assert r2["kind"] == "type_check" and r2["action"] == "ADD_CHECK"
    # 候选都不捕获 -> 需新建检查，不假装已有
    r3 = G.select_earliest_check([{"kind": "unit_guard", "catches": False, "exists": True}])
    assert r3["status"] == "NO_CATCHING_CHECK" and r3["action"] == "DESIGN_NEW_CHECK"
    # 畸形候选 fail-closed
    assert G.select_earliest_check([{"kind": "magic", "catches": True}])["status"] == "INVALID_CANDIDATE"
    assert G.select_earliest_check([])["status"] == "INVALID_INPUT"


def test_03_witness_requires_real_red_then_green():
    from svagent import shift_left_gate as G
    bad = G.validate_witness({"without_fix": "passed", "with_fix": "passed",
                              "without_fix_exit_code": 0, "with_fix_exit_code": 0})
    assert bad["status"] == "WITNESS_MISSING_RED" and bad["witness_proven"] is False
    assert _six_ok(bad)
    err = G.validate_witness({"without_fix": "error", "with_fix": "passed"})
    assert err["status"] == "WITNESS_INVALID_RED"
    zero = G.validate_witness({"without_fix": "failed", "without_fix_exit_code": 0,
                               "with_fix": "passed", "with_fix_exit_code": 0})
    assert zero["status"] == "WITNESS_INVALID_RED"
    not_green = G.validate_witness({"without_fix": "failed", "with_fix": "failed"})
    assert not_green["status"] == "WITNESS_NOT_GREEN"
    ok = G.validate_witness({"without_fix": "failed", "without_fix_exit_code": 1,
                             "with_fix": "passed", "with_fix_exit_code": 0,
                             "command": "pytest -q"})
    assert ok["status"] == "WITNESS_PROVEN" and ok["witness_proven"] is True
    assert G.validate_witness(None)["status"] == "WITNESS_MISSING"


def _good_record():
    return {
        "defect": "endpoint 漏 permission check",
        "caught_at": "human_review",
        "check_kind": "unit_guard",
        "check_ref": "tests/test_endpoint_permissions.py",
        "earliest_possible_kind": "unit_guard",
        "witness": {"without_fix": "failed", "without_fix_exit_code": 1,
                    "with_fix": "passed", "with_fix_exit_code": 0},
    }


def test_04_record_validation_rejects_review_only_and_not_earliest():
    from svagent import shift_left_gate as G
    ok = G.validate_record(_good_record())
    assert ok["status"] == "ACCEPTED" and ok["red_green_proven"] is True
    assert _six_ok(ok)
    review = dict(_good_record(), check_kind="review", earliest_possible_kind="review")
    r = G.validate_record(review)
    assert r["status"] == "REJECTED" and "review_is_not_a_check" in r["reasons"]
    not_earliest = dict(_good_record(), check_kind="unit_guard",
                        earliest_possible_kind="lint_rule")
    r2 = G.validate_record(not_earliest)
    assert r2["status"] == "REJECTED"
    assert any(x.startswith("not_shifted_earliest") for x in r2["reasons"])
    missing = G.validate_record({"defect": "x"})
    assert missing["status"] == "REJECTED" and len(missing["reasons"]) >= 4
    assert G.validate_record(None)["status"] == "REJECTED"


def test_05_prompt_contract_is_verbatim_and_empty_rejected():
    from svagent import shift_left_gate as G
    p = G.prompt_contract("agent forgot the permission check")
    assert p["status"] == "READY"
    assert p["prompt"] == ("Fix this and shift left. What could have caught this before I did? "
                           "Add that, and show me that it fails without your fix.")
    assert [s["step"] for s in p["steps"]] == [1, 2, 3, 4]
    assert "edit" in p["steps"][0]["detail"].lower() or "最早" in p["steps"][0]["detail"]
    assert _six_ok(p)
    assert G.prompt_contract("")["status"] == "INVALID_INPUT"


def test_06_instruction_prune_deletes_covered_requests_only():
    from svagent import shift_left_gate as G
    r = G.prune_instructions(
        instructions=[
            {"id": "R1", "kind": "request", "text": "Always add a permission check to new endpoints"},
            {"id": "C1", "kind": "context", "text": "This repo uses Python 3.11 and stdlib only"},
            {"id": "S1", "kind": "subjective", "text": "Prefer boring names over clever ones"},
            {"id": "R2", "kind": "request", "text": "Write commit messages in Chinese"},
        ],
        checks=[{"ref": "tests/test_endpoint_permissions.py",
                 "covers": "permission check"}],
    )
    assert r["status"] == "EVALUATED"
    by_id = {d["id"]: d for d in r["decisions"]}
    assert by_id["R1"]["action"] == "DELETE_COVERED_BY_CHECK"
    assert by_id["R1"]["covered_by"] == ["tests/test_endpoint_permissions.py"]
    assert by_id["C1"]["action"] == "KEEP_CONTEXT"
    assert by_id["S1"]["action"] == "KEEP_SUBJECTIVE"
    assert by_id["R2"]["action"] == "KEEP_UNCOVERED_REQUEST"
    assert r["counts"] == {"DELETE_COVERED_BY_CHECK": 1, "KEEP_CONTEXT": 1,
                           "KEEP_SUBJECTIVE": 1, "KEEP_UNCOVERED_REQUEST": 1}
    assert _six_ok(r)
    assert G.prune_instructions("bad", [])["status"] == "INVALID_INPUT"


def test_07_real_witness_proof_and_runner_reproduce():
    from tools import shift_left as S
    proof = json.loads((AUDIT / "witness_proof.json").read_text(encoding="utf-8"))
    assert proof["status"] == "WITNESS_PROVEN"
    w = proof["witness"]
    assert w["without_fix"] == "failed" and w["without_fix_exit_code"] == 1
    assert w["with_fix"] == "passed" and w["with_fix_exit_code"] == 0
    assert _six_ok(proof)
    again = S.run_witness(AUDIT / "witnesses/red_green_witness_spec.json")
    assert again["status"] == "WITNESS_PROVEN"
    assert again["witness"]["without_fix_exit_code"] == 1
    assert again["witness"]["with_fix_exit_code"] == 0


def test_08_ledger_append_requires_accepted_and_path_containment(tmp_path):
    from tools import shift_left as S
    root = tmp_path
    ledger = root / "life_kernel" / "data" / "shift_left_log.jsonl"
    bad = S.append_record({"defect": "x"}, ledger_path=ledger, dry_run=False, root=root)
    assert bad["status"] == "REJECTED"
    assert not ledger.exists()
    out = S.append_record(_good_record(), ledger_path=ledger, dry_run=False, root=root)
    assert out["status"] == "APPENDED" and ledger.is_file()
    row = json.loads(ledger.read_text(encoding="utf-8").strip())
    assert row["status"] == "ACCEPTED" and _six_ok(row)
    outside = tmp_path / "outside.jsonl"
    try:
        S.append_record(_good_record(), ledger_path=outside, root=root)
        raise AssertionError("path guard did not fire")
    except ValueError:
        pass


def test_09_governance_and_weekly_audit_wired():
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    assert "## 8. Shift-Left 缺陷修复纪律" in agents
    assert "must:shift_left_with_red_green_witness" in agents
    assert "A line in" not in agents  # 保持中文紧凑治理，不整段抄原文
    from tools import agent_handover_board as B
    from tools import agent_handover_gates as G
    n = B.memory_budget_lines(ROOT)
    assert n == len(agents.splitlines()) and G.memory_budget_status(n)["within_budget"] is True
    from tools import constraint_weekly_audit as CW
    summary = CW._shift_left_summary()
    assert summary["present"] is True and summary["records"] >= 1
    assert summary["accepted"] >= 1 and summary["rejected"] == 0
    report = CW.collect(week="2026-W53", cloud=False)
    assert report["shift_left"]["accepted"] >= 1 and _six_ok(report)


def test_10_ablation_and_dedup_are_grounded():
    ablation = json.loads((AUDIT / "ablation_shift_left.json").read_text(encoding="utf-8"))
    assert ablation["schema"] == "shift-left-ablation/v1" and _six_ok(ablation)
    assert len(ablation["incidents"]) == 9
    assert ablation["delta"]["guards_present"] == 8
    assert ablation["delta"]["incidents_shifted"] == 6
    assert ablation["arm_without_shift_left"]["human_review_escapes"] == 1
    assert ablation["arm_with_shift_left"]["human_review_escapes"] == 0
    adv = ablation["gate_adversarial"]
    assert adv["records"] == 7 and adv["legacy_accept_without_red_check"] == 6
    assert adv["gate_accept_requiring_red_green"] == 1
    for inc in ablation["incidents"]:
        if inc["guard_ref"]:
            assert (ROOT / inc["guard_ref"]).is_file(), inc["guard_ref"]
    dedup = json.loads((AUDIT / "dedup_matrix.json").read_text(encoding="utf-8"))
    assert len(dedup["rows"]) == 11
    for rel in ("ablation_shift_left.json", "dedup_matrix.json"):
        p = AUDIT / rel
        side = AUDIT / (rel + ".sha256")
        assert side.read_text(encoding="utf-8").split()[0] == hashlib.sha256(p.read_bytes()).hexdigest()
