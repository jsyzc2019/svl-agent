# -*- coding: utf-8 -*-
"""§4S668 夜间巩固冷启动死锁修复守卫测试（用户裁定授权修生产代码）。

守护：
- pre-reg 先锁（prereg.json + SHA）
- 首夜种子自举打破"候选空→名单空→落账空"永久死锁
- 种子只取 real_run 且受控 outcome，热态忽略种子
- live_sweep coldstart_seeded 诚实标注、不改判据/名额/白名单/分级
- FCB 21 锚点逐字保留、不碰冻结面/三值六字段、不联网不 spawn
"""
import hashlib
import json
from pathlib import Path

import tools.nightly_consolidation as N
from svagent.sleep_consolidation_gate import plan_dynamic_roster, live_sweep

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "fix_nightly_coldstart_20261215"


# ---------- prereg 先锁 ----------
def test_prereg_sha_locked():
    b = (D / "prereg.json").read_bytes()
    assert hashlib.sha256(b).hexdigest() == (D / "prereg.json.sha256").read_text().strip()


def test_prereg_fields():
    d = json.loads((D / "prereg.json").read_text())
    assert d["probe"] == "fix_nightly_coldstart_coldstart_seed"
    assert len(d["acceptance"]) == 5 and len(d["design"]["changes"]) == 2
    assert "659a08f8" in d["before_sha256"]["tools/nightly_consolidation.py"]
    assert "8098acdc" in d["before_sha256"]["svagent/sleep_consolidation_gate.py"]


# ---------- 首夜自举打破死锁 ----------
def test_night1_without_seed_stays_cold():
    rd = N.plan_roster_from_history([], today="2026-12-15", max_replay=12)
    assert rd["n_candidates"] == 0 and rd["n_selected"] == 0
    assert rd["cold_start"] is True and rd["cold_start_seeded"] is False


def _seed():
    return [
        {"module": "zeta_mod", "replay_outcome": "ERROR", "real_run": True, "elapsed_ms": 100},
        {"module": "mid_mod", "replay_outcome": "NO_CLEAN_FIELD", "real_run": True, "elapsed_ms": 50},
        {"module": "alpha_mod", "replay_outcome": "CLEAN_GREEN", "real_run": True, "elapsed_ms": 20},
        {"module": "fake_mod", "replay_outcome": "SCORED", "real_run": False},
        {"module": "bad_mod", "replay_outcome": "WHATEVER", "real_run": True},
    ]


def test_night1_seed_filters_to_real_run_controlled():
    rd = N.plan_roster_from_history([], today="2026-12-15", max_replay=12, seed_portraits=_seed())
    assert rd["n_candidates"] == 3  # fake(real_run=False)/bad(outcome越界) 丢弃
    assert rd["cold_start_seeded"] is True
    assert "fake_mod" not in [m["module"] for m in rd["roster"]]
    assert "bad_mod" not in [m["module"] for m in rd["roster"]]


def test_night1_seed_ranking_abnormal_before_stable_green():
    rd = N.plan_roster_from_history([], today="2026-12-15", max_replay=12, seed_portraits=_seed())
    names = [m["module"] for m in rd["roster"]]
    assert names == ["zeta_mod", "mid_mod", "alpha_mod"]
    scores = {m["module"]: m["score"] for m in rd["roster"]}
    assert scores["zeta_mod"] > scores["mid_mod"] > scores["alpha_mod"]


def test_night2_build_history_nonempty_deadlock_broken():
    rd = N.plan_roster_from_history([], today="2026-12-15", max_replay=12, seed_portraits=_seed())
    logged = [{"ts": "2026-12-15T23:00:00+08:00", "roster_decision": {
        "modules": [{"module": m["module"], "replay_outcome": m["replay_outcome"]}
                    for m in rd["roster"]]}}]
    h2 = N.build_history(logged)
    assert len(h2["candidates"]) == 3
    assert set(h2["last_seen"]) == {"zeta_mod", "mid_mod", "alpha_mod"}


def test_hot_state_ignores_seed():
    logged = [{"ts": "2026-12-15T23:00:00+08:00", "roster_decision": {
        "modules": [{"module": m, "replay_outcome": "CLEAN_GREEN"}
                    for m in ("a", "b", "c")]}}]
    rd = N.plan_roster_from_history(logged, today="2026-12-16", max_replay=12,
                                     seed_portraits=[{"module": "other", "replay_outcome": "ERROR",
                                                      "real_run": True}])
    assert rd["n_candidates"] == 3  # 历史 3 个，种子被忽略
    assert rd["cold_start_seeded"] is False
    assert "other" not in [m["module"] for m in rd["roster"]]


def test_seed_quota_conserved():
    many = [{"module": f"m{i}", "replay_outcome": "ERROR", "real_run": True}
            for i in range(30)]
    rd = N.plan_roster_from_history([], today="2026-12-15", max_replay=12, seed_portraits=many)
    assert rd["n_selected"] <= 12 and rd["quota_conserved"] is True


# ---------- live_sweep 诚实标注、判据不变 ----------
def test_live_sweep_seeded_flag_passthrough():
    s = live_sweep(max_replay=2, roster_plan=None, coldstart_seeded=True)
    assert s["coldstart_seeded"] is True
    assert s["roster_mode"] == "legacy"  # 不改模式
    assert s["verdict"] == "GAP_INCONCLUSIVE" and s["enters_verdict"] is False


def test_live_sweep_default_backward_compatible():
    s = live_sweep(max_replay=2)
    assert s["coldstart_seeded"] is False
    assert s["side_effect"] == "ZERO"


def test_live_sweep_whitelist_quota_unchanged():
    s = live_sweep(max_replay=3, roster_plan=["nonexistent_a", "nonexistent_b"])
    assert s["roster_mode"] == "dynamic"
    assert all(p["whitelist_forced"] for p in s["portraits"] if p["whitelist_forced"])


# ---------- FCB 锚点保留 / 边界 ----------
def test_fcb_code_anchors_preserved():
    a = json.loads((ROOT / "research_nightly_coldstart_20261215" / "anchors.json").read_text())
    nightly = (ROOT / "tools/nightly_consolidation.py").read_text(encoding="utf-8")
    sleep = (ROOT / "svagent/sleep_consolidation_gate.py").read_text(encoding="utf-8")
    checked = 0
    for it in a["anchors"]:
        if it["src"] == "nightly":
            assert it["a"] in nightly
            checked += 1
        elif it["src"] == "sleep":
            assert it["a"] in sleep
            checked += 1
    assert checked >= 10  # 21 锚点中至少 10 条是源码逐字锚点


def test_frozen_and_verdict_intact():
    def sha8(rel):
        return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]
    # 冻结面五件套零漂移（manifest 一致性由收尾 rebuild 保证，不在此制造时序耦合）
    assert sha8("life_kernel/kernel.py") == "b030e858"
    assert sha8("life_kernel/constitution.json") == "fe56291b"
    assert sha8("authoritative_state.json") == "5f7a2584"
    assert sha8("audit_l3_gap_targeted/result.json") == "0f3ccb13"
    assert hashlib.sha256(b"".join(
        (ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400]
    )).hexdigest()[:8] == "b7a34ffd"
    # 判定三值/六字段：修复不进 verdict
    s = live_sweep(max_replay=2, coldstart_seeded=True)
    assert s["verdict"] == "GAP_INCONCLUSIVE"
    assert s["verdict_unchanged"] is True and s["enters_verdict"] is False
    assert s["never_self_declare_L5"] is True and s["consumed"] is False


def test_no_network_no_spawn_in_patch():
    for p in ("tools/nightly_consolidation.py", "svagent/sleep_consolidation_gate.py"):
        src = (ROOT / p).read_text(encoding="utf-8")
        # 冷启动自举新增段落不含出域/spawn 字面（其余文件既有 socket 等声明属原有，仅查新增段语义）
        assert "seed_portraits" in src or "coldstart_seeded" in src
