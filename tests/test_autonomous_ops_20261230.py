#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S859 极限自主运维守卫（用户裁定 2026-12-30「仅保留删仓否决权，其余依本仓
规范自主执行」）。判据 prereg 分析前锁：
audit_constraint_weekly_20261228/autonomous_ops/prereg.json。

红→绿见证：audit_constraint_weekly_20261228/autonomous_ops/（witness_run.json
WITNESS_PROVEN，fingerprint 6f8e00ea38cd580f）。
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import autonomous_ops as AO  # noqa: E402
from tools import unified_scheduler as US  # noqa: E402

SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
       "ambient_still_zero": True, "enters_verdict": False,
       "never_self_declare_L5": True}


def _tl(*rows):
    return [{"ts": ts, "no_clean": nc, "clean_green": cg, "g2_all_passed": g2}
            for ts, nc, cg, g2 in rows]


# ── R1：裁定门禁（prereg 判据，无证据不采纳/违背即拒/兑现才纳）──

def test_01_missing_evidence_never_accepts():
    tl = _tl(("2026-12-26T16:30:00Z", 11, 25, True))
    v = AO.verify_predictions("2026-12-26T16:30:00Z", tl)
    assert v["verifiable"] is False and v["held"] is None


def test_02_increase_rejects_and_stable_accepts():
    base = ("2026-12-26T16:30:00Z", 11, 25, True)
    v_up = AO.verify_predictions(base[0], _tl(base, ("2026-12-27T16:30:00Z", 12, 25, True)))
    assert v_up["verifiable"] and v_up["held"] is False
    v_ok = AO.verify_predictions(base[0], _tl(base, ("2026-12-27T16:30:00Z", 11, 25, True),
                                             ("2026-12-28T16:30:00Z", 11, 25, True)))
    assert v_ok["verifiable"] and v_ok["held"] is True
    assert v_ok["evidence"]["latest_no_clean"] == 11


def test_03_g2_fail_rejects():
    base = ("2026-12-26T16:30:00Z", 11, 25, True)
    v = AO.verify_predictions(base[0], _tl(base, ("2026-12-27T16:30:00Z", 11, 25, False)))
    assert v["verifiable"] and v["held"] is False


def test_04_decide_mapping():
    assert AO.__dict__.get("decide") is None  # decide 在见证 target，不在工具本体
    v_hold = {"verifiable": False, "held": None}
    v_acc = {"verifiable": True, "held": True}
    v_rej = {"verifiable": True, "held": False}
    # 与 witness_target.decide 语义一致（单一事实源防分叉）
    sys.path.insert(0, str(ROOT / "audit_constraint_weekly_20261228" / "autonomous_ops"))
    import witness_target  # noqa: E402
    assert witness_target.decide(v_hold) == "held_needs_evidence"
    assert witness_target.decide(v_acc) == "accepted"
    assert witness_target.decide(v_rej) == "rejected"
    assert witness_target.gate("2026-12-26T16:30:00Z",
                               _tl(("2026-12-26T16:30:00Z", 11, 25, True),
                                   ("2026-12-27T16:30:00Z", 11, 25, True))) == "accepted"


# ── R2：pending 提案与幂等（临时 ROOT 隔离，不触真实台账）──

def _mk_root(tmp_path: Path, proposals: list, decided: list) -> Path:
    r = tmp_path / "repo"
    (r / "life_kernel" / "data").mkdir(parents=True)
    (r / "life_kernel" / "data" / "evolution_governance_log.jsonl").write_text(
        "\n".join(json.dumps(p, ensure_ascii=False) for p in proposals) + "\n", encoding="utf-8")
    (r / "life_kernel" / "data" / "proposal_decisions.jsonl").write_text(
        "\n".join(json.dumps(d, ensure_ascii=False) for d in decided) + "\n", encoding="utf-8")
    return r


def test_05_pending_skips_decided(tmp_path, monkeypatch):
    gov = [{"event": "PROPOSAL", "proposal_id": "a1", "ts": "2026-12-26T16:30:00Z",
            "state": "PROPOSED", "kind": "NO_CONTRACT_CANDIDATES",
            "rationale": "r", "predicted_outcomes": ["x"]},
           {"event": "PROPOSAL", "proposal_id": "b2", "ts": "2026-12-27T16:30:00Z",
            "state": "PROPOSED", "kind": "NO_CONTRACT_CANDIDATES",
            "rationale": "r", "predicted_outcomes": ["x"]}]
    dec = [{"schema": "proposal-decision/v1", "ts": "2026-12-28T00:00:00Z",
            "action": "ADJUDICATE", "proposal_id": "a1", "decision": "accepted"}]
    r = _mk_root(tmp_path, gov, dec)
    monkeypatch.setattr(AO, "ROOT", r)
    pending = AO.pending_proposals()
    assert [p["proposal_id"] for p in pending] == ["b2"]  # a1 已裁定 → 幂等跳过


def test_06_adjudicate_dry_run_touches_nothing(tmp_path, monkeypatch):
    gov = [{"event": "PROPOSAL", "proposal_id": "a1", "ts": "2026-12-26T16:30:00Z",
            "state": "PROPOSED", "kind": "NO_CONTRACT_CANDIDATES",
            "rationale": "r", "predicted_outcomes": []}]
    r = _mk_root(tmp_path, gov, [])
    (r / "life_kernel" / "data" / "heartbeat_evolution_log.jsonl").write_text(
        json.dumps({"ts": "2026-12-26T16:30:00Z", "evidence": {"contract_scan": {
            "replay_outcomes": {"NO_CLEAN_FIELD": 11, "CLEAN_GREEN": 25}},
            "g2_replay": {"all_passed": True}}}) + "\n", encoding="utf-8")
    monkeypatch.setattr(AO, "ROOT", r)
    rc = AO.main(["adjudicate", "--dry-run"])
    assert rc == 0
    assert not (r / "life_kernel" / "data" / "autonomous_ops_log.jsonl").exists()
    # dry-run 不落任何裁定（文件内容与构造时一致，仅一个换行）
    assert (r / "life_kernel" / "data" / "proposal_decisions.jsonl").read_text() == "\n"


def test_07_held_no_fabricated_decision(tmp_path, monkeypatch):
    """证据不足 → 不落裁定 decisions、只落 ops log（不伪造）。"""
    gov = [{"event": "PROPOSAL", "proposal_id": "a1", "ts": "2026-12-26T16:30:00Z",
            "state": "PROPOSED", "kind": "K", "rationale": "r", "predicted_outcomes": []}]
    r = _mk_root(tmp_path, gov, [])
    monkeypatch.setattr(AO, "ROOT", r)
    monkeypatch.setattr(AO, "QUEUE_REL", str(r / "q.md"))
    rc = AO.main(["adjudicate"])
    assert rc == 0
    dec_rows = [json.loads(l) for l in
                (r / "life_kernel" / "data" / "proposal_decisions.jsonl").read_text().splitlines() if l.strip()]
    assert dec_rows == []  # 不伪造裁定
    ops = [json.loads(l) for l in
           (r / "life_kernel" / "data" / "autonomous_ops_log.jsonl").read_text().splitlines() if l.strip()]
    assert any(o.get("action") == "ADJUDICATE_HELD" for o in ops)
    for o in ops:
        for k, v in SIX.items():
            assert o[k] == v


# ── R3：推送诚实四态（未到期 NOT_DUE 不因能推就推）──

def test_08_push_not_due_honest(tmp_path, monkeypatch):
    r = tmp_path / "repo"
    r.mkdir()
    monkeypatch.setattr(AO, "ROOT", r)

    class FakeRun:
        returncode = 0
        stdout = "not due"
        stderr = ""

    monkeypatch.setattr(AO.subprocess, "run", lambda *a, **k: FakeRun())
    rc = AO.main(["push"])
    assert rc == 0
    ops = [json.loads(l) for l in
           (r / "life_kernel" / "data" / "autonomous_ops_log.jsonl").read_text().splitlines() if l.strip()]
    assert ops[-1]["status"] == "NOT_DUE"
    for k, v in SIX.items():
        assert ops[-1][k] == v


def test_09_push_needs_credentials_when_no_token(tmp_path, monkeypatch):
    r = tmp_path / "repo"
    r.mkdir()
    monkeypatch.setattr(AO, "ROOT", r)

    class FakeRun:
        returncode = 1
        stdout = "due"
        stderr = ""

    monkeypatch.setattr(AO.subprocess, "run", lambda *a, **k: FakeRun())
    # token 文件不存在（真实路径检查：/root/uploads 在本环境存在，这里用 monkeypatch 不可达路径）
    import tools.autonomous_ops as _ao
    src_token = _ao.cmd_push.__defaults__  # None；token 路径为常量，直接测缺文件分支
    monkeypatch.setattr(Path, "exists", lambda self: False)
    rc = AO.main(["push"])
    assert rc == 3  # NEEDS_CREDENTIALS 如实退出码
    ops = [json.loads(l) for l in
           (r / "life_kernel" / "data" / "autonomous_ops_log.jsonl").read_text().splitlines() if l.strip()]
    assert ops[-1]["status"] == "NEEDS_CREDENTIALS"


# ── R4：调度接线（§4S859 角色数 6→8，判据同步非放宽）──

def test_10_scheduler_roles_and_due():
    # §4S893 同步（§17/§18 机制化）：角色 8→11（+credential_probe/order_dispatch/change_eval），
    # 原有八角色序位逐字保留，新三角色按调度时段续接
    assert US.ROLE_ORDER == ("watchdog", "self_heal", "self_evolution",
                             "consolidation", "memory_cycle", "credential_probe",
                             "push_watch", "proposal_adjudicate", "push_execute",
                             "order_dispatch", "change_eval")
    assert US.ROLE_ORDER[7:9] == ("proposal_adjudicate", "push_execute")
    bj = lambda s: US.now_bj(s)  # noqa: E731
    d = "2026-12-30"
    assert US.period_key("proposal_adjudicate", bj(f"{d}T10:30:00")) == d
    assert US.period_key("push_execute", bj(f"{d}T09:30:00")) == d
    assert US.due("proposal_adjudicate", bj(f"{d}T09:59:00"))[0] is False
    assert US.due("proposal_adjudicate", bj(f"{d}T10:01:00"))[0] is True
    assert US.due("push_execute", bj(f"{d}T08:59:00"))[0] is False
    assert US.due("push_execute", bj(f"{d}T09:01:00"))[0] is True


def test_11_witness_and_prereg_exist():
    d = ROOT / "audit_constraint_weekly_20261228" / "autonomous_ops"
    run = json.loads((d / "witness_run.json").read_text())
    assert run["status"] == "WITNESS_PROVEN"
    prereg = json.loads((d / "prereg.json").read_text())
    assert prereg["adjudication_criteria"]["held_needs_evidence"].startswith(
        "提案 ts 后无任何含 contract_scan 的夜")


# ── R5：§4S860 L4b watch/retired 机械化处置（prereg a4557b9b）──

def test_12_l4b_classification_reproduces_official():
    """从 860 回执一手复算必须与官方 summary 23/52/137 一致（复算失真即中止处置）。"""
    cls = AO.l4b_classification()
    assert (len(cls["retired"]), len(cls["watch"]), len(cls["keep"])) == (23, 52, 137)
    # 判据方向抽样：retired 组 delta 必为负且负向任务 >=3
    for pid in cls["retired"][:5]:
        ds = cls["deltas"][pid]
        assert sum(1 for x in ds if x < 0) >= 3 and sum(ds) / len(ds) < 0


def test_13_watch_review_holds_without_new_evidence(tmp_path, monkeypatch, capsys):
    """零证据环境（无回执）→ WATCH_HELD，绝不落 decisions（不伪造）。"""
    r = tmp_path / "repo"
    (r / "life_kernel" / "data").mkdir(parents=True)
    monkeypatch.setattr(AO, "ROOT", r)
    rc = AO.main(["watch-review"])
    assert rc == 0
    ops = [json.loads(l) for l in
           (r / "life_kernel" / "data" / "autonomous_ops_log.jsonl").read_text().splitlines()
           if l.strip()]
    wr = [o for o in ops if o["action"] == "WATCH_REVIEW"]
    assert wr and wr[-1]["status"] == "WATCH_HELD"
    for o in ops:
        for k, v in SIX.items():
            assert o[k] == v
    assert not (r / "life_kernel" / "data" / "proposal_decisions.jsonl").exists()


def test_13b_watch_review_real_repo_full_hold_dry_run(capsys):
    """真实仓：52 watch + 23 restore 全量 held（不伪造裁定），dry-run 不写台账。"""
    before = (ROOT / "life_kernel/data/autonomous_ops_log.jsonl").read_text()
    rc = AO.main(["watch-review", "--dry-run"])
    assert rc == 0
    out = capsys.readouterr().out
    held = json.loads(out)["results"][0]
    assert held["status"] == "WATCH_HELD"
    assert len(held["held_watch"]) == 52 and len(held["held_restore"]) == 23
    assert (ROOT / "life_kernel/data/autonomous_ops_log.jsonl").read_text() == before


def test_14_review_queues_kb_closure(tmp_path, monkeypatch, capsys):
    """KB 候选队列以 KB 内 item_id 实况为准：全部在库 → QUEUE_CLOSED。"""
    r = tmp_path / "repo"
    (r / "life_kernel" / "data").mkdir(parents=True)
    kbdir = r / "audit_darwin_skill_20261230"
    kbdir.mkdir()
    (kbdir / "kb_writeback_candidates.json").write_text(json.dumps({
        "candidates": [{"item_id": "KB-EXT-DAR01"}, {"item_id": "KB-EXT-X9"}]}), encoding="utf-8")
    (r / "knowledge_base_store.json").write_text(json.dumps(
        {"items": [{"item_id": "KB-EXT-DAR01"}]}), encoding="utf-8")
    monkeypatch.setattr(AO, "ROOT", r)
    monkeypatch.setattr(AO, "KB_CANDIDATE_QUEUES",
                        ["audit_darwin_skill_20261230/kb_writeback_candidates.json"])
    monkeypatch.setattr(AO, "GUARDRAIL_QUEUES", [])
    rc = AO.main(["review-queues", "--dry-run"])
    assert rc == 0
    outp = capsys.readouterr().out
    assert "OPEN" in outp and "QUEUE_CLOSED" not in outp.split("kb_queues")[1].split("guardrail")[0]
    # 部分在库（1/2）→ OPEN，不谎报闭环
    assert "KB-EXT-DAR01" in outp


def test_15_watch_prereg_locked():
    d = ROOT / "audit_constraint_weekly_20261228" / "autonomous_ops"
    p = json.loads((d / "watch_disposition_prereg.json").read_text())
    assert p["no_evidence_rule"].startswith("仅存在 2026-12-30 一轮 L4b 时")
    run = json.loads((d / "witness_run_watch.json").read_text())
    assert run["status"] == "WITNESS_PROVEN"
