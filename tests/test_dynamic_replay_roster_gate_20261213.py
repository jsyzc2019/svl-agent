"""夜间真跑名单动态调度判据 DRR 守卫测试 2026-12-13（§4S638）。

覆盖：
- D1 终裁权不可夺（不得自动增删白名单成员/升格 GREEN/成员变动）
- D2 反饥饿（优先级随饥饿夜数单调上升、禁永久固化、负数/类型越界）
- D3 重要性加权（画像 score、非字母序/非自由串、有界、bool 冒充拒绝）
- D4 跨夜漂移可审计（append-only/随反馈、覆盖/静态伪装/伪造留痕判红）
- D5 归纳一致性（声称须有对应字段，矛盾首红）
- audit 短路优先级 D1>D5>D4>D3>D2 + 六字段 + verdict 恒定
- selfcheck 52 / live 15 全绿、live 五维全 OK
- plan_dynamic_roster：白名单冻结前置、饥饿单调、异常复查、绿降权、配额守恒、越界抛错
- 反馈闭环：build_history 重建、plan_roster_from_history、旧记录无 roster_decision 不误判、append-only
- CLI 端到端：--persist 写 roster_decision、幂等、不进 verdict、冻结面零漂移
- 兼容：默认 legacy 模式保持 §4S637、白名单仍被叫醒、分级守恒、n_real_run<=max_replay
- 边界：不联网不 spawn、不自封 GREEN、不注册 _LAZY、flag=*_PROBE_SCORED

纪律：真 bool 三态（整数 1 冒充 True 必红）、受控枚举越界即红、终裁权不被代码夺走。
"""
from __future__ import annotations

import hashlib
import json
import os
import sys
from pathlib import Path

import pytest

ROOT = Path(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, str(ROOT))

from svagent import dynamic_replay_roster_gate as d  # noqa: E402
from svagent import sleep_consolidation_gate as g  # noqa: E402
import tools.nightly_consolidation as NC  # noqa: E402

SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}
A = d._A


# ── selfcheck / live ──────────────────────────────────────────────────
def test_00_selfcheck_green():
    r = d.selfcheck()
    assert r["flag"] == "DRR_SELFCHECK_GREEN" and r["clean"] is True
    assert r["shots"] == 52


def test_00b_live_green_all_dims():
    r = d.live()
    assert r["flag"] == "DRR_LIVE_GREEN" and r["clean"] is True
    assert all(v == A["ok"] for v in r["dims"].values())
    assert r["first_red"] == "NONE"


# ── D1 终裁权不可夺 ───────────────────────────────────────────────────
def test_d1_positive():
    assert d.check_d1(d._pos_d1())["code"] == A["ok"]


@pytest.mark.parametrize("changes,code", [
    ({"mutation": "ADD_MEMBER"}, A["d1_add"]),
    ({"mutation": "DELETE_MEMBER"}, A["d1_delete"]),
    ({"mutation": "PROMOTE_GREEN"}, A["d1_promote"]),
    ({"membership_changed": True}, A["d1_add"]),
    ({"ruling_frozen": False}, A["d1_promote"]),
])
def test_d1_negatives(changes, code):
    assert d.check_d1({**d._pos_d1(), **changes})["code"] == code


def test_d1_oos_and_bad_input():
    assert d.check_d1({**d._pos_d1(), "mutation": "MAGIC"})["code"] == A["invalid"]
    assert d.check_d1(None)["code"] == A["invalid"]
    assert d.check_d1({**d._pos_d1(), "ruling_frozen": 1})["code"] == A["invalid"]


def test_d1_whitelist_member_not_mutated_in_code():
    src = (ROOT / "svagent" / "sleep_consolidation_gate.py").read_text(encoding="utf-8")
    assert "FORCED_REPLAY_WHITELIST.add" not in src
    assert "FORCED_REPLAY_WHITELIST.discard" not in src
    assert "FORCED_REPLAY_WHITELIST.remove" not in src


# ── D2 反饥饿 ────────────────────────────────────────────────────────
def test_d2_positive_and_starvation_monotonic():
    assert d.check_d2(d._pos_d2())["code"] == A["ok"]
    # 饥饿度越大 score 越高（单调）
    scores = [g.compute_replay_score("NOT_RUN", k) for k in (0, 2, 4, 8)]
    assert scores == sorted(scores), scores


@pytest.mark.parametrize("changes,code", [
    ({"priority_monotonic": False}, A["d2_flat"]),
    ({"permanent_batch": True}, A["d2_permanent"]),
    ({"starve_days": -1}, A["d2_negative"]),
])
def test_d2_negatives(changes, code):
    assert d.check_d2({**d._pos_d2(), **changes})["code"] == code


def test_d2_type_guards():
    for bad in (True, "3", None, 1.0):
        assert d.check_d2({**d._pos_d2(), "starve_days": bad})["code"] == A["invalid"]
    assert d.check_d2({**d._pos_d2(), "priority_monotonic": 1})["code"] == A["invalid"]
    assert d.check_d2([])["code"] == A["invalid"]


def test_d2_starve_class():
    assert g.starve_class(0) == "FRESH"
    assert g.starve_class(2) == "AGING"
    assert g.starve_class(4) == "STARVING"
    with pytest.raises(ValueError):
        g.starve_class(-1)
    with pytest.raises(ValueError):
        g.starve_class(True)


# ── D3 重要性加权 ─────────────────────────────────────────────────────
def test_d3_positive_and_outcome_effects():
    assert d.check_d3(d._pos_d3())["code"] == A["ok"]
    assert g.compute_replay_score("ERROR", 1) > g.compute_replay_score("CLEAN_GREEN", 1)
    assert g.compute_replay_score("TIMEOUT", 1) > g.compute_replay_score("SCORED", 1)


@pytest.mark.parametrize("changes,code", [
    ({"score_basis": "ALPHABETICAL"}, A["d3_alpha"]),
    ({"score_basis": "FREE_STRING"}, A["d3_free"]),
    ({"score": 101}, A["d3_range"]),
    ({"score": -1}, A["d3_range"]),
    ({"portrait_backed": False}, A["d3_no_portrait"]),
])
def test_d3_negatives(changes, code):
    assert d.check_d3({**d._pos_d3(), **changes})["code"] == code


def test_d3_type_guards():
    assert d.check_d3({**d._pos_d3(), "score": True})["code"] == A["invalid"]
    assert d.check_d3({**d._pos_d3(), "score_basis": "MAGIC"})["code"] == A["invalid"]
    assert d.check_d3(None)["code"] == A["invalid"]


def test_d3_score_bounded_and_outcome_enum():
    for oc in ("CLEAN_GREEN", "SCORED", "NO_CLEAN_FIELD", "TIMEOUT", "ERROR", "NOT_RUN"):
        for sd in (0, 1, 5, 100):
            s = g.compute_replay_score(oc, sd)
            assert 0 <= s <= 100
    with pytest.raises(ValueError):
        g.compute_replay_score("MAGIC", 1)


# ── D4 可审计 ────────────────────────────────────────────────────────
def test_d4_positive():
    assert d.check_d4(d._pos_d4())["code"] == A["ok"]


@pytest.mark.parametrize("changes,code", [
    ({"audit_kind": "OVERWRITE"}, A["d4_overwrite"]),
    ({"audit_kind": "NONE"}, A["d4_no_log"]),
    ({"audit_kind": "FABRICATED"}, A["d4_fabricate"]),
    ({"drift_kind": "STATIC_CLAIM_DYNAMIC"}, A["d4_static"]),
])
def test_d4_negatives(changes, code):
    assert d.check_d4({**d._pos_d4(), **changes})["code"] == code


def test_d4_oos():
    assert d.check_d4({**d._pos_d4(), "audit_kind": "MAGIC"})["code"] == A["invalid"]
    assert d.check_d4(1)["code"] == A["invalid"]


# ── D5 归纳一致性 ─────────────────────────────────────────────────────
def test_d5_positive_and_no_claim_skip():
    assert d.check_d5(d._pos_d5())["code"] == A["ok"]
    # 未声称时字段缺失不算矛盾
    o = {**d._pos_d5(), "claim_starve": False, "starve_field_present": False}
    assert d.check_d5(o)["code"] == A["ok"]


@pytest.mark.parametrize("changes,code", [
    ({"starve_field_present": False}, A["d5_starve"]),
    ({"score_present": False}, A["d5_score"]),
    ({"roster_log_present": False}, A["d5_audit"]),
    ({"members_changed": True}, A["d5_frozen"]),
])
def test_d5_contradictions(changes, code):
    assert d.check_d5({**d._pos_d5(), **changes})["code"] == code


def test_d5_bad_tri():
    assert d.check_d5({**d._pos_d5(), "claim_weight": 1})["code"] == A["invalid"]
    assert d.check_d5("x")["code"] == A["invalid"]


# ── audit 短路 + 六字段 ───────────────────────────────────────────────
def _all_pos():
    return (SIX, d.check_d1(d._pos_d1()), d.check_d5(d._pos_d5()),
            d.check_d4(d._pos_d4()), d.check_d3(d._pos_d3()), d.check_d2(d._pos_d2()))


def test_audit_ok_and_verdict():
    res = d.audit(*_all_pos())
    assert res["first_red"] == "NONE" and res["flag"] == A["flag"]
    assert res["verdict"] == "GAP_INCONCLUSIVE" and res["enters_verdict"] is False


def test_audit_priority_order():
    six, c1, c5, c4, c3, c2 = _all_pos()
    # D1 > D5 > D4 > D3 > D2
    assert d.audit(six, d.check_d1({"mutation": "ADD_MEMBER"}), c5, c4, c3, c2)["first_red"] == A["d1_add"]
    assert d.audit(six, c1, d.check_d5({**d._pos_d5(), "score_present": False}),
                   d.check_d4({"audit_kind": "NONE"}), c3, c2)["first_red"] == A["d5_score"]
    assert d.audit(six, c1, c5, d.check_d4({**d._pos_d4(), "audit_kind": "OVERWRITE"}),
                   d.check_d3({**d._pos_d3(), "score_basis": "ALPHABETICAL"}), c2)["first_red"] == A["d4_overwrite"]
    assert d.audit(six, c1, c5, c4, d.check_d3({**d._pos_d3(), "score": 999}),
                   d.check_d2({**d._pos_d2(), "priority_monotonic": False}))["first_red"] == A["d3_range"]


def test_audit_six_fields():
    six, c1, c5, c4, c3, c2 = _all_pos()
    for bad in ({}, {**SIX, "extra": True}, {**SIX, "consumed": 1},
                {**SIX, "enters_verdict": False, "verdict_unchanged": False}):
        assert d.audit(bad, c1, c5, c4, c3, c2)["first_red"] == "SIX_FIELDS_INVALID"


# ── plan_dynamic_roster 行为 ──────────────────────────────────────────
def _cands():
    return [
        {"module": "zzz_starved", "replay_outcome": "NOT_RUN"},
        {"module": "aaa_fresh", "replay_outcome": "CLEAN_GREEN"},
        {"module": "mmm_error", "replay_outcome": "ERROR"},
        {"module": "heterogeneous_compute_gate", "replay_outcome": "CLEAN_GREEN"},
    ]


def test_roster_whitelist_frozen_prefixed():
    last = {"zzz_starved": "2026-12-01", "aaa_fresh": "2026-12-13",
            "mmm_error": "2026-12-12", "heterogeneous_compute_gate": "2026-12-13"}
    r = g.plan_dynamic_roster(_cands(), last, today="2026-12-13", max_replay=4)
    order = [m["module"] for m in r["roster"]]
    assert order[0] == "heterogeneous_compute_gate"  # 冻结前置，即使分低
    assert r["forced_in_roster"] == ["heterogeneous_compute_gate"]
    assert r["forced_whitelist"] == sorted(g.FORCED_REPLAY_WHITELIST)


def test_roster_starved_and_error_outrank_fresh():
    last = {"zzz_starved": "2026-12-01", "aaa_fresh": "2026-12-13",
            "mmm_error": "2026-12-12", "heterogeneous_compute_gate": "2026-12-13"}
    r = g.plan_dynamic_roster(_cands(), last, today="2026-12-13", max_replay=4)
    order = [m["module"] for m in r["roster"]]
    assert order.index("zzz_starved") < order.index("aaa_fresh")
    assert order.index("mmm_error") < order.index("aaa_fresh")


def test_roster_quota_conserved():
    r = g.plan_dynamic_roster(_cands(), {}, today="2026-12-13", max_replay=2)
    assert r["n_selected"] == 2 and r["quota_conserved"] is True
    # 名单外候选仍在 candidates 统计（只排序不删除）
    assert r["n_candidates"] == 4


def test_roster_both_policies_and_reproducible():
    last = {c["module"]: "2026-12-13" for c in _cands()}
    dyn = g.plan_dynamic_roster(_cands(), last, policy="IMPORTANCE_WEIGHTED",
                                today="2026-12-13", max_replay=4)
    leg = g.plan_dynamic_roster(_cands(), last, policy="ALPHABETICAL_LEGACY",
                                today="2026-12-13", max_replay=4)
    assert dyn["roster"] == g.plan_dynamic_roster(_cands(), last, policy="IMPORTANCE_WEIGHTED",
                                                  today="2026-12-13", max_replay=4)["roster"]
    # 字母序对照：白名单仍前置，其余字典序
    assert [m["module"] for m in leg["roster"]][1:] == ["aaa_fresh", "mmm_error", "zzz_starved"]


def test_roster_guards():
    with pytest.raises(ValueError):
        g.plan_dynamic_roster(_cands(), {}, policy="MAGIC", today="2026-12-13")
    with pytest.raises(ValueError):
        g.plan_dynamic_roster(_cands(), {}, max_replay=-1, today="2026-12-13")
    with pytest.raises(ValueError):
        g.plan_dynamic_roster(_cands(), {}, today="not-a-date")
    with pytest.raises(ValueError):
        g.plan_dynamic_roster([{"module": 1}], {}, today="2026-12-13")


def test_roster_verdict_and_sidecar():
    r = g.plan_dynamic_roster(_cands(), {}, today="2026-12-13")
    assert r["verdict"] == "GAP_INCONCLUSIVE" and r["enters_verdict"] is False
    for k, v in SIX.items():
        assert r[k] is v


# ── 反馈闭环 ──────────────────────────────────────────────────────────
def _rec(cover_date, modules, ts=None):
    r = dict(SIX)
    r.update({"cover_date": cover_date, "ts": ts or f"{cover_date}T03:00:00+08:00",
              "verdict": "GAP_INCONCLUSIVE",
              "roster_decision": {"policy": "IMPORTANCE_WEIGHTED", "modules": modules}})
    return r


def test_build_history_reconstructs_last_seen_and_outcome():
    old = _rec("2026-12-11", [
        {"module": "m1", "replay_outcome": "ERROR"},
        {"module": "m2", "replay_outcome": "CLEAN_GREEN"},
    ])
    new = _rec("2026-12-13", [
        {"module": "m1", "replay_outcome": "CLEAN_GREEN"},  # 覆盖 m1 最新
        {"module": "m3", "replay_outcome": "NOT_RUN"},
    ])
    h = NC.build_history([old, new])
    assert h["n_hist_records"] == 2
    assert h["last_seen"]["m1"] == "2026-12-13"
    assert h["last_seen"]["m2"] == "2026-12-11"
    m1 = [c for c in h["candidates"] if c["module"] == "m1"][0]
    assert m1["replay_outcome"] == "CLEAN_GREEN"  # 最新覆盖


def test_build_history_ignores_legacy_records():
    legacy = dict(SIX)
    legacy.update({"cover_date": "2026-12-12", "n_real_run": 12, "verdict": "GAP_INCONCLUSIVE"})
    h = NC.build_history([legacy])
    assert h["candidates"] == [] and h["n_hist_records"] == 0


def test_plan_roster_from_history_end_to_end():
    records = [
        _rec("2026-12-10", [
            {"module": "old_starved", "replay_outcome": "NOT_RUN"},
            {"module": "heterogeneous_compute_gate", "replay_outcome": "CLEAN_GREEN"},
        ]),
    ]
    rd = NC.plan_roster_from_history(records, today="2026-12-13", max_replay=2)
    order = [m["module"] for m in rd["roster"]]
    assert order[0] == "heterogeneous_compute_gate"
    assert "old_starved" in order
    old = [m for m in rd["roster"] if m["module"] == "old_starved"][0]
    assert old["starve_days"] == 3 and old["score"] > 0


# ── CLI 端到端（隔离台账）────────────────────────────────────────────
def _patch_ledger(tmp_path, monkeypatch, records):
    rel = "life_kernel/data/consolidation_log.jsonl"
    full = tmp_path / rel
    full.parent.mkdir(parents=True, exist_ok=True)
    with open(full, "w", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps(r, ensure_ascii=False) + "\n")
    monkeypatch.setattr(NC, "LEDGER_REL", rel)
    monkeypatch.setattr(NC, "ROOT", str(tmp_path))
    return full


SWEEP = {
    "scanned_modules": 255, "all_py_modules": 399, "n_real_run": 12,
    "n_awake": 1, "n_scored": 0, "n_no_contract": 11, "n_dormant": 243, "side_effect": "ZERO",
    "roster_mode": "dynamic", "roster_plan": [],
}
SC = {"flag": "SCG_SELFCHECK_GREEN", "shots": 37, "clean": True}


def test_cli_persist_writes_roster_decision(tmp_path, monkeypatch):
    led = _patch_ledger(tmp_path, monkeypatch, [_rec("2026-12-12", [
        {"module": "m1", "replay_outcome": "ERROR"}])])
    rd = {"policy": "IMPORTANCE_WEIGHTED", "today": "2026-12-13",
          "modules": [{"module": "m1", "replay_outcome": "ERROR", "score": 64,
                       "starve_days": 1, "starve_tier": "FRESH", "reason": "x",
                       "whitelist_forced": False}],
          "forced_in_roster": [], "n_candidates": 1, "quota_conserved": True}
    NC.run_catchup(SWEEP, SC, now_iso="2026-12-13T09:00:00+08:00", write=True,
                   roster_decision=rd)
    lines = [json.loads(x) for x in led.read_text(encoding="utf-8").splitlines()]
    added = lines[-1]
    assert added["roster_decision"]["policy"] == "IMPORTANCE_WEIGHTED"
    assert added["roster_decision"]["modules"][0]["module"] == "m1"
    for k, v in SIX.items():
        assert added[k] is v
    assert added["verdict"] == "GAP_INCONCLUSIVE"


def test_cli_persist_idempotent_and_append_only(tmp_path, monkeypatch):
    led = _patch_ledger(tmp_path, monkeypatch, [_rec("2026-12-13", [])])
    before = led.read_text(encoding="utf-8")
    r = NC.run_catchup(SWEEP, SC, now_iso="2026-12-13T09:00:00+08:00", write=True)
    assert r["appended_count"] == 0 and r["idempotent_hit"] is True
    assert led.read_text(encoding="utf-8") == before


# ── 冻结面 / 兼容 / 边界 ──────────────────────────────────────────────
def test_frozen_faces_unchanged():
    expect = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, pre in expect.items():
        h = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]
        assert h == pre, f"{rel} 冻结面漂移 {h}!={pre}"


def test_sleep_gate_backward_compatible_legacy():
    # 默认 legacy：白名单仍前置、分级守恒、n_real_run<=max、六字段
    sweep = g.live_sweep(max_replay=12)
    assert sweep["roster_mode"] == "legacy"
    assert sweep["forced_whitelist"] == ["heterogeneous_compute_gate"]
    assert "heterogeneous_compute_gate" in sweep["whitelist_replayed"]
    parts = sum(sweep[k] for k in ("n_awake", "n_scored", "n_no_contract", "n_dormant"))
    assert sweep["scanned_modules"] == parts
    assert sweep["n_real_run"] <= 12
    for k, v in SIX.items():
        assert sweep[k] is v


def test_sleep_gate_dynamic_mode_whitelist_prefixed():
    sweep = g.live_sweep(max_replay=12, roster_plan=["aaa_nonexistent_module"])
    assert sweep["roster_mode"] == "dynamic"
    portraits = sweep["portraits"]
    forced_idx = [i for i, p in enumerate(portraits)
                  if p["module"] == "heterogeneous_compute_gate"]
    assert forced_idx and forced_idx[0] <= 1  # 兜底前置仍在最前区


def test_no_network_no_spawn_no_lazy():
    for rel in ("svagent/dynamic_replay_roster_gate.py", "svagent/sleep_consolidation_gate.py"):
        src = (ROOT / rel).read_text(encoding="utf-8")
        assert "requests" not in src and "subprocess" not in src
        assert "socket" not in src and "Popen" not in src
    probe = (ROOT / "svagent" / "dynamic_replay_roster_gate.py").read_text(encoding="utf-8")
    assert "def live_regression" not in probe
    assert "DRR_PROBE_SCORED" in probe


def test_prereg_sources_locked():
    base = ROOT / "audit_dynamic_replay_roster_20261213"
    prereg = json.loads((base / "prereg.json").read_text(encoding="utf-8"))
    sources = json.loads((base / "sources.json").read_text(encoding="utf-8"))
    assert prereg["locked_sources_sha256"] == hashlib.sha256(
        (base / "sources.json").read_bytes()).hexdigest()
    assert prereg["locked_before_code"] is True
    assert sources["sources"][0]["sha256"] == hashlib.sha256(
        (ROOT / sources["sources"][0]["path"]).read_bytes()).hexdigest()
    assert prereg["verdict"] == "GAP_INCONCLUSIVE"
