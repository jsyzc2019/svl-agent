#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S830 守卫：LoopForge RSI 工作台机制借鉴落地（审计目录锁定 + 纯函数机制 + 真实接线）。

覆盖：45 锚点唯一命中 / 前锁旁车 / AST 纯净性 / 九机制确定性 / 消融 9/9 /
真实台账只读姿态 / 隔离台账心跳接线 / posture 面六字段 / 冻结面与判定三值不动。
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
A = ROOT / "audit_loopforge_rsi_20261227"
MOD = ROOT / "tools/rsi_evolution_loop.py"
SIX = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
       "enters_verdict", "never_self_declare_L5")
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
TS = "2026-12-27T00:00:00Z"


def _load(name):
    return json.loads((A / name).read_text(encoding="utf-8"))


def _rows(rel):
    return [json.loads(l) for l in (ROOT / rel).read_text(encoding="utf-8").splitlines() if l.strip()]


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _six_ok(d):
    return d.get("verdict") == "GAP_INCONCLUSIVE" and all(d.get(k) == v for k, v in EXPECTED_SIX.items())


def _frozen_ok(rel, sha8):
    if rel.endswith("#head2400"):
        head = b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400])
        return hashlib.sha256(head).hexdigest()[:8] == sha8
    return _sha(ROOT / rel)[:8] == sha8


def test_01_anchors_and_prereg_locked():
    pre = _load("prereg.json")
    anchors = _load("anchors.json")
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["anchors_sha8"] == _sha(A / "anchors.json")[:8]
    assert anchors["count"] == 45 and anchors["all_passed"] is True and len(anchors["anchors"]) == 45
    seen = set()
    for a in anchors["anchors"]:
        assert a["id"] not in seen, a["id"]
        seen.add(a["id"])
        target = ROOT / a["file"]
        assert target.exists(), a["file"]
        assert target.read_text(encoding="utf-8").count(a["text"]) == 1, a["id"]
    assert len({a["text"] for a in anchors["anchors"]}) == 45
    for f in ("prereg.json", "anchors.json", "baseline.json", "sources.json", "ablation_result.json"):
        side = A / (f + ".sha256")
        assert side.exists() and side.read_text(encoding="utf-8").split()[0] == _sha(A / f), f


def test_02_baseline_gaps_first_hand():
    b = _load("baseline.json")
    assert b["probe_exists_at_lock"] is False
    assert b["guard_test_exists_at_lock"] is False
    assert b["scan_nonzero"] == {}
    assert [g["id"] for g in b["gaps"]] == ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8", "G9", "G10"]
    for rel, sha8 in b["frozen_five"].items():
        assert _frozen_ok(rel, sha8), rel


def test_03_module_ast_purity():
    src = MOD.read_text(encoding="utf-8")
    tree = ast.parse(src)
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "hashlib", "json", "math", "datetime"}, mods
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    funcs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for bad in ("open", "eval", "exec", "compile", "subprocess", "urllib", "socket", "requests", "os"):
        assert bad not in names, bad
    assert "_LAZY" not in names and "_LAZY" not in funcs
    assert "live_regression" not in funcs and "live_regression" not in names
    assert "life_kernel" not in mods


def test_04_preferences_normalization_and_guidance():
    from tools import rsi_evolution_loop as R
    assert R.normalize_preferences([]) == ["tokens"]
    assert R.normalize_preferences(["tools", "tools", "bogus", "tokens"]) == ["tools", "tokens"]
    g1 = R.preference_guidance(["clean"])
    assert g1["primary"] == "clean" and "首要目标（P1）" in g1["guidance"]
    g2 = R.preference_guidance(["tokens", "tools", "duration"])
    assert g2["priority_text"] == "P1 减少 Token 消耗 > P2 减少工具调用次数 > P3 缩短执行耗时"
    assert "优先保障靠前顺位" in g2["guidance"] and "不得破坏产物正确性与验收门禁" in g2["guidance"]


def test_05_pick_bottleneck_priority():
    from tools import rsi_evolution_loop as R
    actors = [
        {"name": "planner", "tokens": 120000, "tools": 5, "duration_s": 60, "runs": 1, "clean": 1},
        {"name": "coder", "tokens": 80000, "tools": 30, "duration_s": 30, "runs": 1, "clean": 1},
    ]
    assert R.pick_bottleneck(actors, ["tokens", "tools"])["bottleneck"] == "planner"
    assert R.pick_bottleneck(actors, ["tools", "tokens"])["bottleneck"] == "coder"
    low_clean = [
        {"name": "a", "tokens": 1, "tools": 1, "duration_s": 1, "runs": 4, "clean": 4},
        {"name": "b", "tokens": 1, "tools": 1, "duration_s": 1, "runs": 4, "clean": 1},
    ]
    assert R.pick_bottleneck(low_clean, ["clean"])["bottleneck"] == "b"
    assert R.pick_bottleneck([], ["tokens"])["bottleneck"] is None


def test_06_heuristic_score_formula_and_order_check():
    from tools import rsi_evolution_loop as R
    assert R.heuristic_score("failed", repeats=0, tool_fails=0)["score"] == 18
    assert R.heuristic_score("failed", repeats=4, tool_fails=5)["score"] == 8
    assert R.heuristic_score("clean", repeats=0, tool_fails=0, tokens=0, tools=0, duration_s=0)["score"] == 83
    assert R.heuristic_score("clean", repeats=0, tool_fails=0, tokens=1, tools=0.1, duration_s=0.001)["score"] == 100
    chk = R.upstream_score_order_check()
    assert chk["failed_below_reworked"] is True
    assert chk["reworked_below_clean"] is False
    assert chk["holds_universally"] is False
    assert chk["values"]["reworked_max"] > chk["values"]["clean_min"]
    assert chk["values"] == {"failed_max": 18, "reworked_min": 28, "reworked_max": 69,
                             "clean_min": 65, "clean_floor": 65, "clean_max": 100}
    assert R.heuristic_score("failed")["auto_adopt_allowed"] is False


def test_07_static_check_five_violations():
    from tools import rsi_evolution_loop as R
    base = "你是审查者，请基于 {{input}} 与 {{context}} 给出结论。" + "详细规则说明。" * 30
    assert R.static_check(base, "")["code"] == "EMPTY"
    assert R.static_check(base, base)["code"] == "UNCHANGED"
    assert R.static_check(base, base + "x " * 40000)["code"] == "OVERSIZED"
    shrunk = R.static_check(base, base[: max(10, len(base) // 5)])
    assert shrunk["code"] == "SHRUNK"
    missing = R.static_check(base, base.replace("{{input}}", "输入") + "补充")
    assert missing["code"] == "MISSING_PLACEHOLDER" and "{{input}}" in missing["violations"][0]["missing"]
    assert R.static_check(base, base + " 追加一句")["ok"] is True
    assert R.static_check("短文本 {{x}}", "短文本")["code"] == "MISSING_PLACEHOLDER"


def test_08_sleep_backoff_progression():
    from tools import rsi_evolution_loop as R
    p = R.new_policy()
    p = R.apply_outcome(p, gained=False, now=TS)
    p = R.apply_outcome(p, gained=False, now=TS)
    assert p["consecutive_no_gain"] == 2 and p["sleep_stage"] == 0 and p["sleeping_until"] is None
    p = R.apply_outcome(p, gained=False, now=TS, reason="回归未达标")
    assert p["sleep_stage"] == 1 and p["sleeping_until"].startswith("2026-12-28T00:00:00Z")
    assert R.is_sleeping(p, "2026-12-27T12:00:00Z") is True
    assert R.is_sleeping(p, "2026-12-28T00:00:00Z") is False
    stages = []
    for _ in range(3):
        p = R.apply_outcome(p, gained=False, now=TS)
        stages.append(p["sleep_stage"])
    assert stages == [2, 3, 4]
    assert R.next_sleep_days(1) == 1 and R.next_sleep_days(2) == 3
    assert R.next_sleep_days(3) == 7 and R.next_sleep_days(4) == 14 and R.next_sleep_days(9) == 14
    w = R.wake_policy(p)
    assert w["sleep_stage"] == 0 and w["consecutive_no_gain"] == 0 and w["sleeping_until"] is None
    g = R.apply_outcome(p, gained=True, now=TS)
    assert g["sleep_stage"] == 0 and g["consecutive_no_gain"] == 0 and g["sleeping_until"] is None


def test_09_canary_bucket_and_clamp():
    from tools import rsi_evolution_loop as R
    assert R.canary_bucket("run-1", "prop-a") == R.canary_bucket("run-1", "prop-a")
    b = R.canary_bucket("run-1", "prop-a")
    assert 0 <= b < 100
    arms = {R.canary_arm(f"r{i}", "p")["arm"] for i in range(60)}
    assert arms <= {"candidate", "control"} and len(arms) == 2
    assert R.clamp_canary(0, 0) == (50, 5)
    assert R.clamp_canary(5, 2) == (10, 3)
    assert R.clamp_canary(99, 999) == (90, 50)


def test_10_prob_worse_beta():
    from tools import rsi_evolution_loop as R
    pw = R.prob_worse({"clean": 0, "runs": 5}, {"clean": 5, "runs": 5})
    assert pw > 0.99
    assert abs(R.prob_worse({"clean": 2, "runs": 4}, {"clean": 2, "runs": 4}) - 0.5) < 1e-9
    a = R.prob_worse({"clean": 3, "runs": 5}, {"clean": 2, "runs": 5})
    b = R.prob_worse({"clean": 2, "runs": 5}, {"clean": 3, "runs": 5})
    assert abs(a + b - 1.0) < 1e-9
    assert pw == R.prob_worse({"clean": 0, "runs": 5}, {"clean": 5, "runs": 5})


def test_11_judge_canary_states():
    from tools import rsi_evolution_loop as R
    early = R.judge_canary({"candidate": {"clean": 0, "runs": 3}, "control": {"clean": 3, "runs": 3}}, ["tokens"])
    assert early["status"] == "FAILED" and early["reason"] == "EARLY_STOP_WORSE"
    running = R.judge_canary({"candidate": {"clean": 2, "runs": 2}, "control": {"clean": 2, "runs": 2}}, ["tokens"])
    assert running["status"] == "RUNNING" and running["reason"] == "INSUFFICIENT_RUNS"
    worse = R.judge_canary({"candidate": {"clean": 1, "runs": 6}, "control": {"clean": 4, "runs": 6}}, ["tokens"])
    assert worse["status"] == "FAILED" and worse["reason"] in ("WORSE_PROB", "EARLY_STOP_WORSE")
    goal_missed = R.judge_canary(
        {"candidate": {"clean": 5, "runs": 5, "avg_tokens": 100000},
         "control": {"clean": 5, "runs": 5, "avg_tokens": 100000}}, ["tokens"])
    assert goal_missed["status"] == "FAILED" and goal_missed["reason"] == "GOAL_MISSED"
    goal_met = R.judge_canary(
        {"candidate": {"clean": 5, "runs": 5, "avg_tokens": 94000},
         "control": {"clean": 5, "runs": 5, "avg_tokens": 100000}}, ["tokens"])
    assert goal_met["status"] == "PASSED" and goal_met["reason"] == "GOAL_MET"
    tools_goal = R.judge_canary(
        {"candidate": {"clean": 5, "runs": 5, "avg_tools": 8.2},
         "control": {"clean": 5, "runs": 5, "avg_tools": 9.0}}, ["tools"])
    assert tools_goal["status"] == "PASSED" and tools_goal["reason"] == "GOAL_MET"
    plain = R.judge_canary({"candidate": {"clean": 4, "runs": 5}, "control": {"clean": 4, "runs": 5}}, [])
    assert plain["status"] == "PASSED" and plain["reason"] == "NOT_WORSE"


def test_12_replay_summary_dual_gate():
    from tools import rsi_evolution_loop as R
    assert R.replay_summary([], ["tokens"])["reason"] == "NO_SAMPLES"
    inprog = R.replay_summary([{"group": "holdout", "source_score": 1, "outcome": ""}], ["tokens"])
    assert inprog["reason"] == "IN_PROGRESS" and inprog["passed"] is False
    aff = R.replay_summary([{"group": "holdout", "source_score": 1, "outcome": "fixed",
                             "assertions_configured": True, "assertions_passed": False}], ["tokens"])
    assert aff["reason"] == "ASSERTIONS_FAILED" and aff["passed"] is False
    reps = ([{"group": "holdout", "source_score": 1, "outcome": "fixed"} for _ in range(3)]
            + [{"group": "holdout", "source_score": 1, "outcome": "regressed"} for _ in range(2)])
    too_many = R.replay_summary(reps, ["tokens"])
    assert too_many["passed"] is False and too_many["reason"] == "TOO_MANY_REGRESS"
    ok = R.replay_summary([{"group": "holdout", "source_score": 1, "outcome": "fixed"},
                           {"group": "holdout", "source_score": 1, "outcome": "fixed"},
                           {"group": "holdout", "source_score": 1, "outcome": "regressed"}], ["tokens"])
    assert ok["passed"] is True and ok["reason"] == "FIXED_TOLERABLE_REGRESS"
    nogo = R.replay_summary([{"group": "holdout", "source_score": 1, "outcome": "unchanged"}], ["tokens"])
    assert nogo["passed"] is False and nogo["reason"] == "NO_FIX"
    goal_missed = R.replay_summary(
        [{"group": "holdout", "source_score": 2, "outcome": "unchanged",
          "measurements": {"before": {"tokens": 100000}, "after": {"tokens": 98000}}}], ["tokens"])
    assert goal_missed["passed"] is False and goal_missed["reason"] == "GOAL_MISSED"
    goal_met = R.replay_summary(
        [{"group": "holdout", "source_score": 2, "outcome": "unchanged",
          "measurements": {"before": {"tokens": 100000}, "after": {"tokens": 91000}}}], ["tokens"])
    assert goal_met["passed"] is True and goal_met["reason"] == "PASSED_GOAL_MET"


def test_13_replay_admission_fail_closed():
    from tools import rsi_evolution_loop as R
    clean_wf = {"repo_bound": False, "nodes": [
        {"id": "n1", "type": "agent", "agent_id": "a1"},
        {"id": "n2", "type": "approval"}, {"id": "n3", "type": "", "agent_id": "a2"}],
        "candidate_assets": [{"id": "p", "kind": "prompt", "scope": "private"}]}
    agents = {"a1": {"hooks": [], "verification": []},
              "a2": {"hooks": [], "verification": [{"mode": "command", "commands": ["pytest"]}]}}
    allowed = R.replay_admission(clean_wf, agents, {"mode": "docker", "privileged": False,
                                                    "isolated_command_gate_supported": True})
    assert allowed["allowed"] is True and allowed["rejected"] == []
    denied = R.replay_admission(clean_wf, agents, {"mode": "docker", "privileged": True,
                                                   "isolated_command_gate_supported": True})
    assert denied["allowed"] is False and "COMMAND_GATE_NOT_ISOLATED" in denied["reason_codes"]
    runner = R.replay_admission(clean_wf, agents, {"mode": "docker", "remote_runner": True,
                                                   "isolated_command_gate_supported": True})
    assert runner["allowed"] is False and "COMMAND_GATE_NOT_ISOLATED" in runner["reason_codes"]
    native = R.replay_admission(clean_wf, agents, {"mode": "native",
                                                   "isolated_command_gate_supported": True})
    assert native["allowed"] is False
    bad_wf = {"repo_bound": True, "nodes": [
        {"id": "n1", "type": "script"},
        {"id": "n2", "type": "agent", "agent_id": "a1", "credential_env": {"TOKEN": "x"}}],
        "candidate_assets": [{"id": "r", "kind": "rule", "scope": "platform"}]}
    bad = R.replay_admission(bad_wf, {"a1": {"hooks": ["pre"], "verification": [{"mode": "mr"}]}}, {})
    assert bad["allowed"] is False and bad["fail_closed"] is True
    codes = set(bad["reason_codes"])
    assert {"REPO_BOUND", "ASSET_SCOPE_FORBIDDEN", "NODE_TYPE_UNSUPPORTED",
            "CREDENTIAL_ENV", "AGENT_HOOKS", "MR_GATE"} <= codes
    missing = R.replay_admission({"nodes": [{"id": "n", "type": "agent", "agent_id": "nope"}]}, {})
    assert missing["allowed"] is False and "AGENT_NOT_FOUND" in missing["reason_codes"]


def test_14_asset_versions_immutable_rollback():
    from tools import rsi_evolution_loop as R
    v1 = R.append_asset_version([], body="版本一", source="initial", actor="u", now=TS)
    hist = v1["history"]
    v2 = R.append_asset_version(hist, body="版本二", source="release", actor="u", now=TS)
    assert len(hist) == 1 and len(v2["history"]) == 2  # 输入不被就地改写
    rb = R.rollback_asset(v2["history"], to_version=1, actor="u", now="2026-12-27T01:00:00Z")
    assert len(rb["history"]) == 3
    assert rb["record"]["source"] == "rollback" and rb["record"]["rollback_of"] == 1
    assert rb["record"]["body"] == "版本一"
    assert any(h["body"] == "版本二" for h in rb["history"])  # 历史不丢失
    ver = R.verify_immutable_history(rb["history"])
    assert ver["ok"] is True and ver["rollback_entries"] == 1 and ver["head_version"] == 3
    try:
        R.append_asset_version(rb["history"], body="x", source="hack", actor="u", now=TS)
        assert False, "未知来源应拒绝"
    except ValueError:
        pass
    try:
        R.rollback_asset(rb["history"], to_version=99, actor="u", now=TS)
        assert False, "不存在版本应拒绝"
    except ValueError:
        pass
    tampered = [dict(h) for h in rb["history"]]
    tampered[0]["body"] = "被篡改"
    assert R.verify_immutable_history(tampered)["ok"] is False


def test_15_optimize_trigger_debounce():
    from tools import rsi_evolution_loop as R
    assert R.optimize_trigger(pending_runs=9, batch_size=10, now=TS)["reason"] == "INSUFFICIENT_PENDING"
    assert R.optimize_trigger(pending_runs=10, batch_size=10, now=TS)["reason"] == "BATCH_READY"
    cool = R.optimize_trigger(pending_runs=10, batch_size=10, now=TS,
                              last_failed_at="2026-12-26T23:55:00Z")
    assert cool["trigger"] is False and cool["reason"] == "COOLDOWN"
    retry = R.optimize_trigger(pending_runs=10, batch_size=10, now=TS,
                               last_failed_at="2026-12-26T23:55:00Z", new_runs_since_failure=1)
    assert retry["trigger"] is True and retry["reason"] == "RETRY_AFTER_FAILURE"
    later = R.optimize_trigger(pending_runs=10, batch_size=10, now="2026-12-27T00:20:00Z",
                               last_failed_at="2026-12-26T23:55:00Z")
    assert later["trigger"] is True and later["reason"] == "RETRY_AFTER_FAILURE"
    assert R.optimize_trigger(pending_runs=10, batch_size=10, now=TS,
                              manual_retry=True)["reason"] == "MANUAL_RETRY"
    assert R.optimize_trigger(pending_runs=10, batch_size=10, now=TS,
                              sleeping=True)["reason"] == "SLEEPING"
    assert R.settle_proposal(9, succeeded=False) == {"pending_runs": 9, "preserved": True}
    assert R.settle_proposal(9, succeeded=True) == {"pending_runs": 0, "preserved": False}


def test_16_budget_precheck():
    from tools import rsi_evolution_loop as R
    assert R.budget_precheck(spent_today=1, spent_month=1) ["allowed"] is True
    assert R.budget_precheck(spent_today=50000, spent_month=50000,
                             daily_limit=50000)["paused"] is True
    m = R.budget_precheck(spent_today=1, spent_month=150000, daily_limit=50000, monthly_limit=100000)
    assert m["allowed"] is False and m["reasons"] == ["MONTHLY_EXCEEDED"]
    z = R.budget_precheck(spent_today=999, spent_month=999, daily_limit=0, monthly_limit=-1)
    assert z["allowed"] is True


def test_17_determine_stage():
    from tools import rsi_evolution_loop as R
    assert R.determine_stage([])["stage"] == "MONITOR"
    props = [{"id": "p1", "status": "DRAFTING", "updated_at": "2026-12-27T01:00:00Z"}]
    assert R.determine_stage(props)["stage"] == "OPTIMIZE"
    props.append({"id": "p2", "status": "CANARY", "updated_at": "2026-12-27T00:00:00Z"})
    st = R.determine_stage(props)
    assert st["stage"] == "GRAY" and st["proposal_id"] == "p2"
    props.append({"id": "p3", "status": "RELEASED", "updated_at": "2026-12-27T02:00:00Z"})
    st2 = R.determine_stage(props)
    assert st2["stage"] == "GRAY" and st2["proposal_id"] == "p2"  # GRAY 优先于 OPTIMIZE
    done = [{"id": "p9", "status": "RELEASED", "updated_at": "2026-12-27T03:00:00Z"}]
    d = R.determine_stage(done)
    assert d["stage"] == "MONITOR" and d["last_proposal_id"] == "p9"


def test_18_ablation_matrix_and_result_file():
    from tools import rsi_evolution_loop as R
    res = _load("ablation_result.json")
    assert res["row_count"] == 9 and res["all_degrades"] is True and res["degrades_count"] == 9
    assert [r["id"] for r in res["rows"]] == ["E1", "E2", "E3", "E4", "E5", "E6", "E7", "E8", "E9"]
    assert all(r["degrades"] is True for r in res["rows"])
    assert R.ablation_matrix() and len(R.ablation_matrix()) == 9
    assert res["real_ledger_probe"]["real_ledger_readonly"] is True


def test_19_posture_real_ledger_readonly():
    from tools import rsi_evolution_loop as R
    gov_p = ROOT / "life_kernel/data/evolution_governance_log.jsonl"
    hb_p = ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"
    before = ((_sha(gov_p), _sha(hb_p)))
    post = R.posture(_rows("life_kernel/data/evolution_governance_log.jsonl"),
                     _rows("life_kernel/data/heartbeat_evolution_log.jsonl"))
    after = ((_sha(gov_p), _sha(hb_p)))
    assert before == after
    assert post["raw_rows"] == post["governance_rows"] + post["heartbeat_rows"]
    assert post["governance_rows"] >= 284 and post["heartbeat_rows"] >= 28
    assert post["stage_hint"] in ("MONITOR", "OPTIMIZE", "GRAY")
    assert post["auto_adopt_allowed"] is False
    assert post["sleep_stage"] >= 1 and post["sleep_backoff_days"] == R.next_sleep_days(post["sleep_stage"])
    post2 = R.posture(_rows("life_kernel/data/evolution_governance_log.jsonl"),
                      _rows("life_kernel/data/heartbeat_evolution_log.jsonl"))
    assert post == post2  # 确定性


def test_20_heartbeat_wiring_isolated_ledger(tmp_path):
    from tools import heartbeat_evolution as HE
    from tools import evolution_governance as G
    gov = tmp_path / "evolution_governance_log.jsonl"
    hb = tmp_path / "heartbeat_evolution_log.jsonl"
    seeds = []
    for i in range(3):
        s = {"event": "EVO_JUDGEMENT", "ts": f"2026-12-26T1{i}:00:00Z", "night_key": "2026-12-26",
             "adopted": False, "status": "JUDGED", "criteria": {"full_real_pairs_strict_improvement": False},
             "auto_accepted": False, "proposal_id": None, "signal_sha": f"seed{i}"}
        s.update(EXPECTED_SIX)
        s["verdict"] = "GAP_INCONCLUSIVE"
        seeds.append(s)
    gov.write_text("".join(json.dumps(s, ensure_ascii=False) + "\n" for s in seeds), encoding="utf-8")
    ev = HE.criterion_improve_once("2026-12-27T20:40:00Z", "2026-12-28",
                                   governance_path=str(gov), heartbeat_path=str(hb), vendor_channel=None)
    assert ev["status"] == "SUCCESS" and _six_ok(ev)
    assert ev["self_evolution"]["rsi_loop"]["stage_hint"] in ("MONITOR", "OPTIMIZE", "GRAY")
    assert ev["self_evolution"]["rsi_loop"]["auto_adopt_allowed"] is False
    events = [e for e in ev["governance_events"] if e.get("event") == "RSI_LOOP_POSTURE"]
    assert len(events) == 1
    e = events[0]
    assert _six_ok(e) and e["auto_accepted"] is False and e["auto_adopt_allowed"] is False
    assert e["consecutive_no_gain"] == 3 and e["sleep_stage"] == 1
    assert e["sleep_posture"] == "SLEEPING_SIMULATED" and e["sleep_backoff_days"] == 1
    assert e["raw_rows"] == 3
    G.append_events(ev["governance_events"], str(gov))
    added = G.append_events(ev["governance_events"], str(gov))
    assert added == 0
    rows = G.read_ledger(str(gov))
    rsi_rows = [r for r in rows if r.get("event") == "RSI_LOOP_POSTURE"]
    assert len(rsi_rows) == 1 and _six_ok(rsi_rows[0])


def test_21_posture_surface_and_six_fields():
    from tools import evolution_cycle as E
    p = E.heuristic_infra_posture()
    assert "rsi_loop_events" in p and "rsi_loop_six_field_violations" in p
    assert p["rsi_loop_six_field_violations"] == 0
    assert p["all_ok"] is True


def test_22_real_ledger_event_conserved_if_present():
    rows = _rows("life_kernel/data/evolution_governance_log.jsonl")
    hits = [r for r in rows if r.get("event") == "RSI_LOOP_POSTURE"]
    if not hits:
        assert hits == []
        return
    for r in hits:
        assert _six_ok(r) and r.get("auto_accepted") is False and r.get("auto_adopt_allowed") is False
        assert r.get("raw_rows", 0) == r.get("governance_rows", 0) + r.get("heartbeat_rows", 0)
        assert r.get("sleep_stage", 0) >= 0
        assert r.get("stage_hint") in ("MONITOR", "OPTIMIZE", "GRAY")


def test_23_frozen_and_verdict_boundary():
    b = _load("baseline.json")
    for rel, sha8 in b["frozen_five"].items():
        assert _frozen_ok(rel, sha8), rel
    res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    assert res["verdict"] == "GAP_INCONCLUSIVE"
    assert res.get("l3_claimed") is False and res.get("absolute_claimed") is False


def test_24_sidecar_coverage():
    for f in sorted(A.glob("*.json")) + sorted(A.glob("*.py")):
        side = f.with_name(f.name + ".sha256")
        assert side.exists(), f.name
        assert side.read_text(encoding="utf-8").split()[0] == _sha(f), f.name
    for src in sorted((A / "sources").iterdir()):
        if src.name.endswith(".sha256"):
            continue
        side = src.with_name(src.name + ".sha256")
        assert side.exists() and side.read_text(encoding="utf-8").split()[0] == _sha(src), src.name


def test_25_no_auto_adopt_surface():
    from tools import rsi_evolution_loop as R
    assert R.heuristic_score("clean")["auto_adopt_allowed"] is False
    assert R.judge_canary({"candidate": {"clean": 5, "runs": 5}, "control": {"clean": 5, "runs": 5}})["auto_adopt_allowed"] is False
    assert R.replay_summary([{"group": "holdout", "source_score": 2, "outcome": "unchanged"}], [])["auto_adopt_allowed"] is False
    assert R.replay_admission({"nodes": []}, {})["auto_adopt_allowed"] is False
    assert R.posture([], [])["auto_adopt_allowed"] is False
    assert R.posture([], [])["auto_accepted"] is False
