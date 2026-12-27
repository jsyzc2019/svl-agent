#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S831 守卫：LoopForge 深挖第二层机制（判据回测/内容指纹漂移/声明—引用一致性/Beta 样本量/轨迹折叠/显式降级）。

覆盖：46 锚点唯一命中 / 前锁旁车 / AST 纯净性 / 六机制确定性 / 真实台账只读姿态 /
隔离台账心跳接线 / posture 面六字段 / 冻结面与判定三值不动 / 旁车覆盖。
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
A = ROOT / "audit_loopforge_deep_20261227"
MOD = ROOT / "tools/deep_mechanisms.py"
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def _load(name):
    return json.loads((A / name).read_text(encoding="utf-8"))


def _rows(rel):
    return [json.loads(l) for l in (ROOT / rel).read_text(encoding="utf-8").splitlines() if l.strip()]


def _sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _six_ok(d):
    return d.get("verdict") == "GAP_INCONCLUSIVE" and all(d.get(k) == v for k, v in EXPECTED_SIX.items())


def test_01_anchors_and_prereg_locked():
    pre = _load("prereg.json")
    anchors = _load("anchors.json")
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["anchors_sha8"] == _sha(A / "anchors.json")[:8]
    assert anchors["count"] == 46 and anchors["all_passed"] is True and len(anchors["anchors"]) == 46
    seen = set()
    for a in anchors["anchors"]:
        assert a["id"] not in seen, a["id"]
        seen.add(a["id"])
        target = ROOT / a["file"]
        assert target.exists(), a["file"]
        assert target.read_text(encoding="utf-8").count(a["text"]) == 1, a["id"]
    assert len({a["text"] for a in anchors["anchors"]}) == 46
    for f in ("prereg.json", "anchors.json", "baseline.json", "sources.json", "ablation_result.json"):
        side = A / (f + ".sha256")
        assert side.exists() and side.read_text(encoding="utf-8").split()[0] == _sha(A / f), f


def test_02_baseline_gaps_and_near_neighbors():
    b = _load("baseline.json")
    assert b["probe_exists_at_lock"] is False
    assert b["guard_test_exists_at_lock"] is False
    assert [g["id"] for g in b["gaps"]] == ["G1", "G2", "G3", "G4", "G5", "G6", "G7", "G8"]
    assert b["scan_nonzero"] == {"drift_guard": 32}  # anti_drift_guardrail 词形，语义不同构
    nn = {n["file"]: n for n in b["near_neighbors"]}
    assert "svagent/backtest_integrity.py" in nn and nn["svagent/backtest_integrity.py"]["exists"] is True
    assert "svagent/judge_invariance_probe.py" in nn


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
    for bad in ("open", "eval", "exec", "compile", "subprocess", "urllib", "socket", "requests", "os", "re"):
        assert bad not in names, bad
    assert "_LAZY" not in names and "_LAZY" not in funcs
    assert "live_regression" not in funcs and "live_regression" not in names
    assert "life_kernel" not in mods


def test_04_criterion_backtest_verdicts():
    from tools import deep_mechanisms as D
    samples = [{"id": "a", "fields": {"x": 1}}, {"id": "b", "fields": {"x": 2}},
                {"id": "c", "fields": {"x": 1}}]
    usable = D.criterion_backtest({"id": "u", "kind": "equals", "path": "x", "expected": 1}, samples)
    assert usable["verdict"] == "USABLE" and usable["tested"] == 3 and usable["passed"] == 2
    assert usable["rate"] == round(2 / 3, 6)
    unsat = D.criterion_backtest({"id": "n", "kind": "equals", "path": "x", "expected": 99}, samples)
    assert unsat["verdict"] == "UNSATISFIABLE" and unsat["passed"] == 0
    taut = D.criterion_backtest({"id": "t", "kind": "ge", "path": "x", "expected": 0}, samples)
    assert taut["verdict"] == "TAUTOLOGY" and taut["passed"] == taut["tested"]
    untested = D.criterion_backtest({"id": "z", "kind": "equals", "path": "nope", "expected": 1}, samples)
    assert untested["verdict"] == "UNTESTED" and untested["tested"] == 0
    assert D.criterion_backtest({"id": "u", "kind": "equals", "path": "x", "expected": 1},
                                samples)["auto_adopt_allowed"] is False


def test_05_diagnose_unsatisfiable_actions():
    from tools import deep_mechanisms as D
    samples = [{"id": "a", "fields": {"x": 1}}, {"id": "b", "fields": {"x": 2}}]
    out = D.diagnose_unsatisfiable([{"id": "bad", "kind": "equals", "path": "x", "expected": 9},
                                    {"id": "taut", "kind": "ge", "path": "x", "expected": 0},
                                    {"id": "usable", "kind": "equals", "path": "x", "expected": 1}], samples)
    ids = {o["id"]: o for o in out}
    assert "bad" in ids and ids["bad"]["action"] == "PAUSE_AUTOMATION_UNTIL_FIXED"
    assert "0/2" in ids["bad"]["detail"]
    assert ids["taut"]["action"] == "KEEP_AS_INVARIANT_NOT_CRITERION"
    assert "usable" not in ids  # 可满足且有区分度 → 不进诊断清单


def test_06_suggest_conservative_criteria():
    from tools import deep_mechanisms as D
    samples = [{"id": "a", "fields": {"kind": "bug", "sev": 3}},
               {"id": "b", "fields": {"kind": "doc", "sev": 3}},
               {"id": "c", "fields": {"kind": "doc", "sev": 3}}]
    out = D.suggest_conservative_criteria(samples)
    paths = {o["path"] for o in out}
    assert "kind" not in paths and "sev" in paths
    assert all(o["support"] == 3 for o in out)
    assert D.suggest_conservative_criteria([]) == []


def test_07_content_fingerprint_ignores_display_fields():
    from tools import deep_mechanisms as D
    spec = {"rule_id": "r1", "prompt": "判定规则", "description": "展示说明",
            "version": 3, "updated_at": "2026-12-27T00:00:00Z"}
    fp1 = D.content_fingerprint(spec)
    spec2 = dict(spec, description="改了展示文案", version=9, updated_at="2027-01-01T00:00:00Z")
    assert D.content_fingerprint(spec2) == fp1
    spec3 = dict(spec, prompt="改了实质规则")
    assert D.content_fingerprint(spec3) != fp1


def test_08_replay_drift_guard_fail_closed():
    from tools import deep_mechanisms as D
    spec = {"rule_id": "r1", "prompt": "x"}
    fp = D.content_fingerprint(spec)
    ok = D.replay_drift_guard(fp, spec)
    assert ok["allowed"] is True and ok["reason"] == "FINGERPRINT_MATCH"
    drift = D.replay_drift_guard(fp, dict(spec, prompt="y"))
    assert drift["allowed"] is False and drift["reason"] == "FINGERPRINT_DRIFT"
    missing = D.replay_drift_guard("", spec)
    assert missing["allowed"] is False and missing["reason"] == "MISSING_EXPECTED_FINGERPRINT"


def test_09_validate_references_violations():
    from tools import deep_mechanisms as D
    good = {"nodes": [{"id": "n1", "type": "agent", "artifact_outputs": ["a.json"]}],
            "edges": [{"id": "e1", "source": "n1", "target": "n2",
                       "condition": {"type": "artifact", "artifact": "a.json",
                                     "pointer": "/size", "equals": 3}}]}
    assert D.validate_references(good)["ok"] is True
    bad = {"nodes": [{"id": "n1", "type": "agent", "artifact_outputs": []}],
           "edges": [{"id": "e1", "source": "n1", "target": "n2",
                      "condition": {"type": "artifact", "artifact": "a.json",
                                    "pointer": "size", "equals": {"a": 1}}}]}
    res = D.validate_references(bad)
    codes = set(res["violation_codes"])
    assert res["ok"] is False
    assert {"UNDECLARED_REFERENCE", "INVALID_JSON_POINTER", "NON_SCALAR_COMPARISON"} <= codes
    dup = {"nodes": [{"id": "n1", "type": "agent", "artifact_outputs": ["a.json"]}],
           "edges": [{"id": "e1", "source": "n1", "target": "n2",
                      "condition": {"type": "route", "values": ["a"]}},
                     {"id": "e1", "source": "n1", "target": "n3",
                      "condition": {"type": "route", "values": ["a"]}}]}
    assert "DUPLICATE_EDGE_ID" in D.validate_references(dup)["violation_codes"]
    dflt = {"nodes": [{"id": "n1", "type": "agent", "artifact_outputs": []}],
            "edges": [{"id": "e1", "source": "n1", "target": "n2", "default": True,
                       "condition": {"type": "route", "values": ["a"]}}]}
    assert "DEFAULT_EDGE_HAS_CONDITION" in D.validate_references(dflt)["violation_codes"]
    scope = {"nodes": [{"id": "n1", "type": "script", "execution_scope": "repositories",
                        "artifact_outputs": ["a.json"]}],
             "edges": [{"id": "e1", "source": "n1", "target": "n2",
                        "condition": {"type": "artifact", "artifact": "a.json", "equals": 1}}]}
    assert "AMBIGUOUS_SCOPE_REFERENCE" in D.validate_references(scope)["violation_codes"]
    alias = {"nodes": [{"id": "n1", "type": "audit", "artifact_outputs": ["ablation_result.json"],
                        "explained_aliases": {"result.json": "ablation_result.json"}}],
             "edges": [{"id": "e1", "source": "n1", "target": "x",
                        "condition": {"type": "artifact", "artifact": "result.json", "equals": True}}]}
    ares = D.validate_references(alias)
    assert ares["ok"] is True and ares["explained_aliases"][0]["referenced"] == "result.json"


def test_10_extract_reference_paths_filters_prose():
    from tools import deep_mechanisms as D
    doc = {"a": "sources/abs.html", "b": "prereg.json（本文件，编译前锁）",
           "c": "svagent/foo.py", "d": "普通中文说明", "e": "anchors.json"}
    out = D.extract_reference_paths(doc)
    assert "sources/abs.html" in out and "anchors.json" in out and "svagent/foo.py" in out
    assert "prereg.json（本文件，编译前锁）" not in out and "普通中文说明" not in out
    assert D.looks_like_path("a.json") is True and D.looks_like_path("a b.json") is False


def test_11_beta_cdf_numeric():
    from tools import deep_mechanisms as D
    assert abs(D.beta_cdf(0.5, 2, 3) - 0.6875) < 1e-9
    assert abs(D.beta_cdf(0.5, 3, 2) - 0.3125) < 1e-9
    assert D.beta_cdf(0.0, 2, 3) == 0.0 and D.beta_cdf(1.0, 2, 3) == 1.0


def test_12_beta_quantile_monotone():
    from tools import deep_mechanisms as D
    q10 = D.beta_quantile(0.1, 2, 3)
    q50 = D.beta_quantile(0.5, 2, 3)
    q90 = D.beta_quantile(0.9, 2, 3)
    assert q10 < q50 < q90
    assert abs(D.beta_cdf(q50, 2, 3) - 0.5) < 1e-6


def test_13_posterior_shrinks_to_baseline():
    from tools import deep_mechanisms as D
    p0 = 0.2
    few = D.posterior_summary(2, 2, p0)
    many = D.posterior_summary(40, 40, p0)
    assert abs(few["rate"] - p0) < abs(many["rate"] - p0)
    assert few["low"] <= few["rate"] <= few["high"]
    assert 0.0 <= few["prob_worse"] <= 1.0


def test_14_runs_to_decide():
    from tools import deep_mechanisms as D
    assert D.runs_to_decide(5.0, 5.0, 0.5) == 0  # 均值不高于基线
    post = D.posterior_summary(4, 3, 0.5)
    n1 = D.runs_to_decide(post["a"], post["b"], 0.5)
    assert n1 > 0
    assert D.runs_to_decide(post["a"], post["b"], 0.5, threshold=0.99) >= n1
    assert D.runs_to_decide(post["a"], post["b"], 0.5, max_runs=10) == 0


def test_15_triage_verdict_levels():
    from tools import deep_mechanisms as D
    post = D.posterior_summary(40, 40, 0.1)
    fix = D.triage_verdict(post, weekly_excess=5.0)
    assert fix["verdict"] == "FIX" and fix["score"] > 0
    noise = D.triage_verdict(D.posterior_summary(40, 4, 0.1), weekly_excess=0.0)
    assert noise["verdict"] == "NOISE"


def test_16_tool_signature_normalization():
    from tools import deep_mechanisms as D
    assert D.normalize_tool_signature("Read", "  /a/b  ") == "read|/a/b"
    assert D.normalize_tool_signature("Read", "") == ""
    assert D.normalize_tool_signature("", "/a") == ""
    assert D.normalize_tool_signature("Bash", "ls   -la") == "bash|ls -la"


def test_17_collapse_tool_calls():
    from tools import deep_mechanisms as D
    events = [
        {"tool": "Read", "target": "/a/b", "failed": False},
        {"tool": "Read", "target": "/a/b", "failed": True},
        {"tool": "Read", "target": "/a/b", "failed": False},
        {"tool": "Bash", "target": "pytest -q", "failed": False, "output_bytes": 9000},
        {"tool": "Bash", "target": "other", "failed": False},
    ]
    out = D.collapse_tool_calls(events)
    assert out["status"] == "OBSERVED" and out["total_calls"] == 5
    assert out["distinct_signatures"] == 3
    assert out["max_repeat"] == 3
    assert out["failure_count"] == 1
    rep = {r["signature"]: r for r in out["repeated"]}
    assert rep["read|/a/b"]["count"] == 3 and rep["read|/a/b"]["failures"] == 1
    assert D.collapse_tool_calls([])["status"] == "NOT_OBSERVED"


def test_18_capability_degradation_notice():
    from tools import deep_mechanisms as D
    ok = D.capability_degradation_notice(["vendor"], ["vendor", "kb"])
    assert ok["degraded"] is False and ok["missing"] == [] and ok["notice"] == ""
    miss = D.capability_degradation_notice(["vendor", "kb"], ["kb"])
    assert miss["degraded"] is True and miss["missing"] == ["vendor"]
    assert "vendor" in miss["notice"] and miss["silently_downgraded"] is False


def test_19_posture_real_ledger_readonly():
    from tools import deep_mechanisms as D
    gov_p = ROOT / "life_kernel/data/evolution_governance_log.jsonl"
    hb_p = ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"
    before = (_sha(gov_p), _sha(hb_p))
    post = D.posture(_rows("life_kernel/data/evolution_governance_log.jsonl"),
                     _rows("life_kernel/data/heartbeat_evolution_log.jsonl"))
    after = (_sha(gov_p), _sha(hb_p))
    assert before == after
    assert post["raw_rows"] == post["governance_rows"] + post["heartbeat_rows"]
    assert post["auto_adopt_allowed"] is False and post["auto_accepted"] is False
    assert post["criterion_backtest"]["sample_count"] >= 1
    assert post["triage"]["samples"] >= 1 and post["triage"]["runs_to_decide"] >= 0
    assert post["tool_call_collapse"]["status"] == "NOT_OBSERVED"
    assert D.posture(_rows("life_kernel/data/evolution_governance_log.jsonl"),
                     _rows("life_kernel/data/heartbeat_evolution_log.jsonl")) == post


def test_20_heartbeat_wiring_isolated_ledger(tmp_path):
    from tools import heartbeat_evolution as HE
    from tools import evolution_governance as G
    gov = tmp_path / "evolution_governance_log.jsonl"
    hb = tmp_path / "heartbeat_evolution_log.jsonl"
    rows = []
    for i in range(3):
        s = {"event": "EVO_JUDGEMENT", "ts": f"2026-12-26T1{i}:00:00Z", "night_key": "2026-12-26",
             "adopted": False, "status": "JUDGED", "criteria": {}, "auto_accepted": False,
             "proposal_id": None, "signal_sha": f"seed{i}"}
        s.update(EXPECTED_SIX)
        s["verdict"] = "GAP_INCONCLUSIVE"
        rows.append(s)
    rows.append({"event": "SYNC_CLOSEOUT", "ts": "2026-12-27T00:00:00Z", "section": "§4S830",
                 "old": 164, "new": 165, "proposal_id": "p1", "verdict": "GAP_INCONCLUSIVE", **EXPECTED_SIX})
    gov.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    ev = HE.criterion_improve_once("2026-12-27T20:40:00Z", "2026-12-28",
                                   governance_path=str(gov), heartbeat_path=str(hb), vendor_channel=None)
    assert ev["status"] == "SUCCESS" and _six_ok(ev)
    dm = ev["self_evolution"]["deep_mechanism"]
    assert dm["auto_adopt_allowed"] is False
    assert dm["reference_validation"]["ok"] is True
    events = [e for e in ev["governance_events"] if e.get("event") == "DEEP_MECHANISM_POSTURE"]
    assert len(events) == 1
    e = events[0]
    assert _six_ok(e) and e["auto_accepted"] is False and e["auto_adopt_allowed"] is False
    assert e["reference_validation_ok"] is True and e["reference_violations"] == 0
    assert e["criterion_backtest_samples"] == 1
    assert e["runs_to_decide"] >= 0
    G.append_events(ev["governance_events"], str(gov))
    added = G.append_events(ev["governance_events"], str(gov))
    assert added == 0


def test_21_posture_surface_and_six_fields():
    from tools import evolution_cycle as E
    p = E.heuristic_infra_posture()
    assert "deep_mechanism_events" in p and "deep_mechanism_six_field_violations" in p
    assert p["deep_mechanism_six_field_violations"] == 0
    assert p["deep_mechanism_reference_violations"] == 0
    assert p["all_ok"] is True


def test_22_real_ledger_event_conserved_if_present():
    rows = _rows("life_kernel/data/evolution_governance_log.jsonl")
    hits = [r for r in rows if r.get("event") == "DEEP_MECHANISM_POSTURE"]
    if not hits:
        assert hits == []
        return
    for r in hits:
        assert _six_ok(r) and r.get("auto_accepted") is False and r.get("auto_adopt_allowed") is False
        assert r.get("raw_rows", 0) == r.get("governance_rows", 0) + r.get("heartbeat_rows", 0)
        assert r.get("reference_validation_ok") is True


def test_23_frozen_and_verdict_boundary():
    b = _load("baseline.json")
    for rel, sha8 in b["frozen_five"].items():
        if rel.endswith("#head2400"):
            head = b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400])
            assert hashlib.sha256(head).hexdigest()[:8] == sha8
        else:
            assert _sha(ROOT / rel)[:8] == sha8, rel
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


def test_25_ablation_result_all_degrades():
    res = _load("ablation_result.json")
    assert res["row_count"] == 5 and res["all_degrades"] is True
    assert [r["id"] for r in res["rows"]] == ["E1", "E2", "E3", "E4", "E5"]
    assert all(r["degrades"] is True for r in res["rows"])
    assert res["not_landed_because_duplicate"] == ["换序双评一致性门禁（LoopForge semantic_judge）"]
