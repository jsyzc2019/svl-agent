#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S810 自进化治理闭环守卫测试（Ratchet / SIM / MetaSkill / RecurSciBench 借鉴）。"""
from __future__ import annotations

import ast
import datetime
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import evolution_governance as G  # noqa: E402
import heartbeat_evolution as HE  # noqa: E402


def _six_ok(d: dict) -> bool:
    return (d.get("verdict") == "GAP_INCONCLUSIVE"
            and d.get("verdict_unchanged") is True
            and d.get("consumed") is False
            and d.get("is_gate_verdict") is False
            and d.get("ambient_still_zero") is True
            and d.get("enters_verdict") is False
            and d.get("never_self_declare_L5") is True)


def _proposal(**kw):
    base = dict(kind="NO_CONTRACT_CANDIDATES", source="heartbeat_evolution",
                rationale="真无契约模块维持 NO_CLEAN_FIELD",
                predicted_outcomes=["下一夜 NO_CLEAN_FIELD 模块数不增加"],
                eval_context={"night_key": "2026-12-27"},
                now="2026-12-26T16:30:00Z")
    base.update(kw)
    return G.propose([], **base)


def test_01_ratchet_judge_reliability_gate():
    ok = G.judge_reliability_gate({"s1": True, "s2": True, "s3": True, "s4": True, "s5": True})
    assert ok["gate"] == "RELIABLE" and ok["retirement_allowed"] is True
    assert ok["estimated_fpr"] == 0.0 and abs(ok["fpr_ceiling"] - 0.1) < 1e-9
    bad = G.judge_reliability_gate({"s1": True, "s2": False, "s3": True})
    assert bad["gate"] == "UNPROVEN" and bad["retirement_allowed"] is False
    assert bad["failed_shots"] == ["s2"]
    empty = G.judge_reliability_gate({})
    assert empty["retirement_allowed"] is False and _six_ok(empty)
    # 定理：误判率 >= (1-τ)/2 时禁止淘汰
    assert G.judge_reliability_gate({"a": True, "b": False}, tau=0.8)["retirement_allowed"] is False


def test_02_proposal_idempotent_sim_and_cap():
    p = _proposal()
    assert p["event"] == "PROPOSAL" and p["state"] == "PROPOSED"
    assert p["sim"]["falsifiable"] is True and p["sim"]["prediction_hit_rate"] is None
    assert p["auto_accepted"] is False and _six_ok(p)
    dup = G.propose([p], kind=p["kind"], source=p["source"], rationale=p["rationale"],
                    predicted_outcomes=p["predicted_outcomes"],
                    eval_context=p["evaluation_context"], now="2026-12-27T16:30:00Z")
    assert dup["event"] == "PROPOSAL_DUPLICATE" and dup["proposal_id"] == p["proposal_id"]
    # 保守有界上限：满额拒新，不误删未成熟项
    rows = [dict(p, proposal_id=f"p{i}", ts="2026-12-26T16:30:00Z") for i in range(G.ACTIVE_CAP)]
    blocked = G.propose(rows, kind="NEW_KIND", source="s", rationale="r",
                        predicted_outcomes=["pred"], eval_context={"night_key": "x"},
                        now="2026-12-27T16:30:00Z")
    assert blocked["event"] == "PROPOSAL_CAP_BLOCKED" and blocked["active"] == G.ACTIVE_CAP
    try:
        G.propose([], kind="K", source="s", rationale="", predicted_outcomes=["p"],
                  eval_context={})
        raise AssertionError("空 rationale 必须拒绝")
    except ValueError:
        pass


def test_03_observation_regression_and_causality():
    p = _proposal()
    ok = G.observe([p], p["proposal_id"], observed_fixed=["下一夜 NO_CLEAN_FIELD 模块数不增加"],
                   observed_broken=[], status="ACCEPTED", now="2026-12-26T18:00:00Z")
    assert ok["event"] == "OBSERVATION" and ok["state"] == "ACCEPTED"
    assert ok["sim"]["prediction_hit_rate"] == 1.0 and ok["sim"]["causality_ok"] is True
    blocked = G.observe([p], p["proposal_id"], observed_fixed=[],
                        observed_broken=["新增回归"], status="ACCEPTED",
                        now="2026-12-26T18:00:00Z")
    assert blocked["state"] == "REJECTED" and blocked["regression_blocked"] is True
    assert blocked["sim"]["has_regression"] is True
    early = G.observe([p], p["proposal_id"], observed_fixed=[], observed_broken=[],
                      status="ACCEPTED", now="2026-12-26T10:00:00Z")
    assert early["event"] == "OBSERVE_CAUSALITY_VIOLATION"
    closed = G.observe([p, ok], p["proposal_id"], observed_fixed=[], observed_broken=[],
                       status="REJECTED", now="2026-12-27T18:00:00Z")
    assert closed["event"] == "OBSERVE_ALREADY_CLOSED"
    unknown = G.observe([], "no-such-id", observed_fixed=[], observed_broken=[], status="ACCEPTED")
    assert unknown["event"] == "OBSERVE_UNKNOWN_ID"


def test_04_retire_stale_judge_gate():
    old = _proposal(now="2026-12-01T00:00:00Z")
    reliable = G.judge_reliability_gate({"s1": True, "s2": True})
    rows = G.retire_stale([old], judge_reliability=reliable, now="2026-12-10T00:00:00Z")
    assert len(rows) == 1 and rows[0]["event"] == "RETIREMENT" and rows[0]["state"] == "RETIRED"
    blocked = G.retire_stale([old], judge_reliability=G.judge_reliability_gate({"s": False}),
                             now="2026-12-10T00:00:00Z")
    assert blocked[0]["event"] == "RETIRE_BLOCKED"
    fresh = G.retire_stale([_proposal(now="2026-12-09T00:00:00Z")],
                           judge_reliability=reliable, now="2026-12-10T00:00:00Z")
    assert fresh == []


def test_05_pairwise_regression_deltas_and_attribution():
    before = {"counterexample_passed": 1, "self_bite_passed": 1, "error_modules": 0}
    same = G.pairwise_regression(before, dict(before),
                                 counterexample_shots={"s1": True}, self_bite={"b1": True})
    assert same["status"] == "NO_REGRESSION" and same["auto_adopt_allowed"] is True
    worse = G.pairwise_regression(before, {"counterexample_passed": 0, "self_bite_passed": 1,
                                           "error_modules": 2},
                                  counterexample_shots={"s1": True, "s2": False},
                                  self_bite={"b1": True})
    assert worse["status"] == "REGRESSION_DETECTED" and worse["auto_adopt_allowed"] is False
    keys = {r["key"] for r in worse["regressions"]}
    assert {"counterexample_passed", "error_modules", "counterexample_shots"} <= keys
    assert worse["deltas"]["error_modules"]["delta"] == 2
    assert _six_ok(worse)


def test_06_safari_dedup_and_repo_hits():
    sig1 = G.dedup_safari([], arxiv_id="http://arxiv.org/abs/2605.22148v1",
                          title="Ratchet", url="https://export.arxiv.org/api/query?id_list=2605.22148",
                          source_sha256="a" * 64, repo_dirs=["audit_ratchet_2605.22148_20261226"],
                          now="2026-12-26T16:00:00Z")
    assert sig1["event"] == "SAFARI_SIGNAL" and sig1["arxiv_id"] == "2605.22148"
    assert sig1["borrow_stage"] == "SIGNAL" and sig1["auto_compiled"] is False
    assert sig1["repo_id_hits"] == ["audit_ratchet_2605.22148_20261226"]
    dup = G.dedup_safari([sig1], arxiv_id="2605.22148", title="Ratchet",
                         url="https://export.arxiv.org/api/query?id_list=2605.22148",
                         source_sha256="b" * 64, now="2026-12-27T16:00:00Z")
    assert dup["event"] == "SAFARI_DUPLICATE" and dup["first_seen"] == sig1["ts"]
    assert _six_ok(sig1) and _six_ok(dup)


def test_07_meta_slow_cycle_and_idempotent():
    skip = G.meta_cycle([], fast_cycle_count=1, night_key="2026-12-27")
    assert skip["event"] == "META_SKIP"
    rows = [{"event": "PAIRWISE_SNAPSHOT", "ts": "2026-12-26T16:30:00Z"},
            {"event": "PAIRWISE_CHECK", "status": "REGRESSION_DETECTED", "ts": "2026-12-26T16:30:00Z"},
            _proposal()]
    m = G.meta_cycle(rows, fast_cycle_count=2, night_key="2026-12-27")
    assert m["event"] == "META_PROPOSAL" and m["stats"]["regression_events"] == 1
    assert m["auto_modified_production_criteria"] is False and _six_ok(m)
    assert G.meta_cycle(rows + [m], fast_cycle_count=2, night_key="2026-12-27")["event"] == "META_DUPLICATE"


def test_08_append_events_idempotent_and_ledger_excluded(tmp_path):
    p = G.propose([], kind="K", source="s", rationale="r", predicted_outcomes=["p"],
                  eval_context={"night_key": "x"}, now="2026-12-26T16:30:00Z")
    led = tmp_path / "evolution_governance_log.jsonl"
    assert G.append_events([p], str(led)) == 1
    assert G.append_events([p], str(led)) == 0
    assert G.append_events([p], str(led)) == 0
    assert len(G.read_ledger(str(led))) == 1
    from sync_via_api import LEDGER_RE
    assert LEDGER_RE.match("life_kernel/data/evolution_governance_log.jsonl")
    import release_manifest as RM
    assert RM.LEDGER_RE.match("life_kernel/data/evolution_governance_log.jsonl")


def test_09_heartbeat_wiring_and_boundary(monkeypatch, tmp_path):
    hb = tmp_path / "hb.jsonl"
    gov = tmp_path / "evolution_governance_log.jsonl"
    import heartbeat_evolution as HE
    ATOM = (b'<?xml version="1.0" encoding="UTF-8"?><feed xmlns="http://www.w3.org/2005/Atom">'
            b'<entry><id>http://arxiv.org/abs/2612.99999v1</id>'
            b'<title>A deterministic offline fixture, not external evidence.</title>'
            b'<summary>offline</summary><published>2026-12-26T00:00:00Z</published></entry></feed>')
    monkeypatch.setattr(HE.urllib.request, "urlopen", lambda *a, **k: __import__("contextlib").nullcontext(
        type("R", (), {"status": 200, "read": lambda self: ATOM})()))
    r1 = HE.run_beat_evolution(now="2026-12-26T16:30:00Z", action_override="CRITERION_IMPROVE",
                               ledger_path=str(hb))
    assert r1["status"] == "SUCCESS" and _six_ok(r1)
    g1 = r1["evidence"]["governance"]
    assert g1["judge_reliability"]["gate"] == "RELIABLE"
    assert g1["pairwise"]["status"] == "NO_REGRESSION"
    assert any(e["event"] == "PAIRWISE_SNAPSHOT" for e in r1["evidence"]["governance_events"])
    r2 = HE.run_beat_evolution(now="2026-12-27T16:30:00Z", action_override="CRITERION_IMPROVE",
                               ledger_path=str(hb))
    assert r2["status"] == "SUCCESS"
    assert any(e["event"] == "META_PROPOSAL" for e in r2["evidence"]["governance_events"])
    r3 = HE.run_beat_evolution(now="2026-12-26T15:30:00Z", action_override="SAFARI",
                               ledger_path=str(hb))
    assert r3["status"] == "SUCCESS" and r3["evidence"]["candidate_governance"]["event"] == "SAFARI_SIGNAL"
    r4 = HE.run_beat_evolution(now="2026-12-26T15:30:00Z", action_override="SAFARI",
                               ledger_path=str(hb))
    assert r4["evidence"]["candidate_governance"]["event"] == "SAFARI_DUPLICATE"
    rows = G.read_ledger(str(gov))
    assert len(rows) >= 6 and all(_six_ok(r) for r in rows)
    # 判据自咬：每夜 PAIRWISE_CHECK 必须带独立 ts，不得被幂等去重吞掉
    checks = [r for r in rows if r.get("event") == "PAIRWISE_CHECK"]
    assert len(checks) == 2 and checks[0]["ts"] != checks[1]["ts"] and all(r["ts"] for r in checks)
    # 不消耗夜间配额（MANUAL）
    assert all(r["quota_consumed"] is False for r in HE.read_ledger(str(hb)))
    src = (ROOT / "tools/evolution_governance.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    imports = [ast.unparse(n) for n in ast.walk(tree)
               if isinstance(n, (ast.Import, ast.ImportFrom))]
    assert not any("life_kernel.kernel" in s or "urllib" in s or "requests" in s or "subprocess" in s
                   for s in imports)


def test_10_prereg_and_external_borrowing_one_hand():
    aud = ROOT / "audit_self_evolution_deepening_20261226"
    pre = json.loads((aud / "prereg.json").read_text(encoding="utf-8"))
    ext = json.loads((aud / "external_borrowing.json").read_text(encoding="utf-8"))
    ev = json.loads((aud / "first_hand_evidence.json").read_text(encoding="utf-8"))
    assert pre["probe_file_exists_at_lock"] is False and pre["anchors_sha8"] == "87b8ae30"
    assert ext["verbatim_anchors_all_ok"] is True and len(ext["found"]) == 6
    assert ev["gaps"]["G1_proposal_lifecycle"]["status_distribution"] == {"proposed": 212}
    assert all(v is False for v in ev["gaps"]["G3_non_regression_pairwise"]
               if isinstance(v, bool) and "frozen" not in v)
