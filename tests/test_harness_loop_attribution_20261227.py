#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S827 守卫：Harness Loop 归因与受控修改（快手电商导购实践借鉴落地）。

覆盖：锚点/前锁旁车、前锁拟真（probe 不存在）、AST 纯净性、六机制确定性、
真实台账只读姿态、心跳接线事件六字段守恒、冻结面与判定三值不动。
"""
import ast
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
A = ROOT / "audit_harness_loop_kuaishou_20261227"
SIX = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
       "enters_verdict", "never_self_declare_L5")
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def _load(name):
    return json.loads((A / name).read_text(encoding="utf-8"))


def _rows(rel):
    return [json.loads(l) for l in (ROOT / rel).read_text(encoding="utf-8").splitlines() if l.strip()]


def _sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _six_ok(d):
    return d.get("verdict") == "GAP_INCONCLUSIVE" and all(d.get(k) == v for k, v in EXPECTED_SIX.items())


def test_01_anchors_and_prereg_locked():
    pre = _load("prereg.json")
    anchors = _load("anchors.json")
    src = (A / "sources" / "article_webfetch.txt").read_text(encoding="utf-8")
    assert pre["probe_file_exists_at_lock"] is False
    assert pre["source_one_handed"]["anchors_sha8"] == _sha(A / "anchors.json")[:8]
    assert anchors["count"] == 40 and anchors["all_passed"] is True
    assert len(anchors["anchors"]) == 40
    seen = set()
    for a in anchors["anchors"]:
        assert a["id"] not in seen
        seen.add(a["id"])
        assert src.count(a["text"]) == 1, a["id"]
    assert len({a["text"] for a in anchors["anchors"]}) == 40
    for f in ("prereg.json", "anchors.json", "baseline.json", "ablation_result.json",
              "sources/article_webfetch.txt"):
        side = A / (f + ".sha256") if (A / (f + ".sha256")).exists() else A / "sources" / (Path(f).name + ".sha256")
        assert side.exists() and side.read_text(encoding="utf-8").split()[0] == _sha(A / f)


def test_02_baseline_first_hand_gaps():
    b = _load("baseline.json")
    assert b["probe_exists_at_lock"] is False
    assert b["guard_test_exists_at_lock"] is False
    assert all(v["count"] == 0 for v in b["scan"]["terms"].values())
    assert b["scan"]["knowledge_base_term_counts"] == {k: 0 for k in b["scan"]["knowledge_base_term_counts"]}
    assert len(b["gaps"]) == 7
    assert b["existing_structure"]["dev_heldout_split_line"] is not None
    for rel, sha8 in b["frozen_five"].items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8] == sha8


def test_03_probe_ast_purity_no_network_no_io_no_lazy():
    src = (ROOT / "tools/harness_loop_attribution.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    mods = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            mods |= {a.name.split(".")[0] for a in n.names}
        elif isinstance(n, ast.ImportFrom) and n.module:
            mods.add(n.module.split(".")[0])
    assert mods <= {"hashlib", "json", "__future__"}
    banned_names = {"open", "eval", "exec", "compile", "__import__", "input"}
    assert not (banned_names & {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)})
    # 代码级（非 docstring）不注册 _LAZY / 不定义 live_regression
    code_names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    code_defs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    assert "_LAZY" not in code_names and "live_regression" not in code_defs
    assert "subprocess" not in src and "urllib" not in src and "requests" not in src
    assert "os." not in src and "socket" not in src


def test_04_classify_failure_constraint():
    from tools import harness_loop_attribution as H
    r = H.classify_failure({"signals": ["HEARTBEAT_FAILED", "HEARTBEAT_STALL", "QUOTA_FULL"]})
    assert r["status"] == "CLASSIFIED"
    assert len(r["candidates"]) <= 2
    assert r["candidates"][0]["module"] == "scheduler"
    assert _six_ok(r)
    r2 = H.classify_failure({"signals": ["HEARTBEAT_FAILED", "HEARTBEAT_STALL", "QUOTA_FULL"]})
    assert json.dumps(r, sort_keys=True, ensure_ascii=False) == json.dumps(
        r2, sort_keys=True, ensure_ascii=False)
    r3 = H.classify_failure({"signals": ["totally_unknown_signal"]})
    assert r3["status"] == "NEEDS_EVIDENCE" and r3["candidates"] == []
    r4 = H.classify_failure("not-a-dict")
    assert r4["status"] == "INVALID_INPUT"
    # 3 个模块信号同时出现时仍须收敛到 ≤2，余下如实列 truncated
    r5 = H.classify_failure({"signals": ["EVO_ADOPTED", "PROPOSAL", "QUOTA_FULL",
                                         "MANIFEST_MISMATCH", "ANCHOR_MISS"]})
    assert len(r5["candidates"]) == 2 and r5["truncated_modules"]
    assert r5["status"] == "CLASSIFIED"


def test_05_evidence_plan_within_candidates():
    from tools import harness_loop_attribution as H
    c = H.classify_failure({"signals": ["EVO_ADOPTED", "PROPOSAL", "QUOTA_FULL"]})
    plan = H.evidence_plan(c["candidates"])
    mods = [x["module"] for x in c["candidates"]]
    assert set(plan["modules"]) == set(mods)
    for m in mods:
        for q in H.MODULE_BOUNDARIES[m]["evidence_queries"]:
            assert q in plan["queries"]
    assert plan["readonly"] is True and plan["within_converged_scope"] is True
    assert _six_ok(plan)


def test_06_preprocess_and_collapse():
    from tools import harness_loop_attribution as H
    gov = [
        {"event": "EVO_JUDGEMENT", "adopted": False, "criteria": {"a": False}, "ts": "2026-12-26T00:00:00Z"},
        {"event": "EVO_JUDGEMENT", "adopted": False, "criteria": {"a": False}, "ts": "2026-12-26T00:00:00Z"},
        {"event": "EVO_JUDGEMENT", "adopted": False, "criteria": {"a": False}, "ts": "2026-12-27T00:00:00Z"},
        {"event": "META_DUPLICATE", "ts": "2026-12-27T00:00:00Z"},
    ]
    hb = [{"status": "FAILED"}, {"status": "SUCCESS"}]
    before = json.dumps([gov, hb], sort_keys=True)
    out = H.preprocess_trajectory(gov, hb)
    assert json.dumps([gov, hb], sort_keys=True) == before  # 不修改入参
    assert out["raw_rows"] == 6
    nodes = out["abnormal_nodes"]
    # 同 (source,mechanism,trigger,ts) 折叠：首个 EVO_NOT_ADOPTED 节点 collapsed_count=2
    j = [n for n in nodes if n["mechanism"] == "EVO_NOT_ADOPTED"]
    assert len(j) == 2 and sorted(n["collapsed_count"] for n in j) == [1, 2]
    assert out["collapsed_duplicates"] == 1
    hbf = [n for n in nodes if n["source"] == "heartbeat"]
    assert len(hbf) == 1 and hbf[0]["module"] == "scheduler" and hbf[0]["severity"] == 3
    assert out["diagnostic_scope"] == "anomaly_nodes_only"
    assert all(_six_ok(n) for n in [out])


def test_07_co_cause_merge_semantics():
    from tools import harness_loop_attribution as H
    nodes = [
        {"source": "governance", "row_index": i, "ts": t, "module": "explorer",
         "mechanism": "EVO_NOT_ADOPTED", "trigger": "c", "severity": 2, "collapsed_count": 1}
        for i, t in enumerate(("2026-12-25T00:00:00Z", "2026-12-26T00:00:00Z", "2026-12-27T00:00:00Z"))
    ]
    nodes.append({"source": "governance", "row_index": 9, "ts": "2026-12-27T01:00:00Z",
                  "module": "explorer", "mechanism": "OTHER", "trigger": "x",
                  "severity": 1, "collapsed_count": 1})
    out = H.co_cause_merge(nodes)
    assert out["co_cause_count"] == 1 and out["special_case_count"] == 1
    co = [c for c in out["cards"] if c["is_co_cause"]][0]
    assert co["distinct_cases"] == 3 and co["instances"] == 3
    assert co["eligible_for_general_fix"] is True and co["generalization_required"] is True
    single = [c for c in out["cards"] if not c["is_co_cause"]][0]
    assert single["eligible_for_general_fix"] is False and single["distinct_cases"] == 1
    # 同 ts 重复不算多个独立案例
    same = [dict(nodes[0]), dict(nodes[0], row_index=99)]
    out2 = H.co_cause_merge(same)
    assert out2["co_cause_count"] == 0 and out2["special_case_count"] == 1
    assert json.dumps(H.co_cause_merge(nodes), sort_keys=True) == json.dumps(out, sort_keys=True)


def test_08_repair_tendency_guard():
    from tools import harness_loop_attribution as H
    # 倾向层 + 无证据 → 拒
    r = H.repair_tendency_guard({"proposal_id": "p1", "change_layer": "PROMPT_CONSTRAINT",
                                 "evidence_layers": [], "evidence_refs": []})
    assert r["guard_verdict"] == "REJECTED_NO_EVIDENCE" and r["allowed"] is False
    # 倾向层 + 证据在别层（Tool 校验）→ 层错配拒（原文 A21 真实反例）
    r2 = H.repair_tendency_guard({"proposal_id": "p2", "change_layer": "PROMPT_CONSTRAINT",
                                  "evidence_layers": ["TOOL_VALIDATION"], "evidence_refs": ["g#1"]})
    assert r2["guard_verdict"] == "REJECTED_LAYER_MISMATCH" and r2["allowed"] is False
    # 倾向层 + 同层直接证据 → 放行（但要求可证伪验收）
    r3 = H.repair_tendency_guard({"proposal_id": "p3", "change_layer": "PROMPT_CONSTRAINT",
                                  "evidence_layers": ["PROMPT_CONSTRAINT"], "evidence_refs": ["g#2"]})
    assert r3["guard_verdict"] == "PASS" and r3["allowed"] is True
    assert r3["falsifiable_acceptance_required"] is True
    # 非倾向层 Harness 机制 + 证据 → 放行
    r4 = H.repair_tendency_guard({"proposal_id": "p4", "change_layer": "HARNESS_MECHANISM",
                                  "evidence_layers": ["HARNESS_MECHANISM"], "evidence_refs": ["g#3"]})
    assert r4["allowed"] is True
    assert H.repair_tendency_guard({"change_layer": "NOPE"})["guard_verdict"] == "REJECTED_INVALID"


def test_09_modification_tier_fail_closed():
    from tools import harness_loop_attribution as H
    assert H.modification_tier({"paths": ["life_kernel/kernel.py"], "scope": "TEXT_ONLY"})["tier"] == "FORBIDDEN_AUTO"
    assert H.modification_tier({"paths": ["life_kernel/pre_patch_x/k.py"]})["tier"] == "FORBIDDEN_AUTO"
    assert H.modification_tier({"paths": ["audit_l3_gap_targeted/result.json"]})["tier"] == "FORBIDDEN_AUTO"
    assert H.modification_tier({"paths": ["tools/self_evolution_engine.py"], "scope": "STRATEGY"})["tier"] == "HUMAN_REVIEW_REQUIRED"
    # 声明 TEXT_ONLY 但路径是受保护治理层 → 仍人工（fail-closed）
    assert H.modification_tier({"paths": ["tools/status.py"], "scope": "TEXT_ONLY"})["tier"] == "HUMAN_REVIEW_REQUIRED"
    assert H.modification_tier({"paths": ["notes/rule.md"], "scope": "TEXT_ONLY"})["tier"] == "AUTO_SANDBOX"
    auto = H.modification_tier({"paths": ["notes/rule.md"], "scope": "TEXT_ONLY"})
    assert auto["auto_allowed"] is True and auto["sandbox_required"] is True
    assert H.modification_tier({"paths": ["tools/new_thing.py"], "scope": "TEXT_ONLY"})["tier"] == "HUMAN_REVIEW_REQUIRED"
    assert H.modification_tier({})["tier"] == "HUMAN_REVIEW_REQUIRED"
    assert H.modification_tier({"paths": ["x"], "scope": "STRATEGY"})["reviewer"] == "USER"


def test_10_verification_three_checks_and_independent_set():
    from tools import harness_loop_attribution as H
    bad = H.independent_set_ok(["b1", "b2"], ["b2", "v1"])
    assert bad["ok"] is False and bad["overlap"] == ["b2"]
    assert H.independent_set_ok([], ["v1"])["ok"] is False
    good = H.independent_set_ok(["a1", "a2"], ["v1", "v2"])
    assert good["ok"] is True
    v = H.verification_check({}, analysis_case_ids=["a1", "a2"], eval_case_ids=["v1", "v2"],
                             full_regression_ok=True,
                             stability_metrics={"latency": 12, "cost": 3, "ok": True},
                             improvement_delta=1)
    assert v["all_ok"] is True and v["missing"] == []
    # 交集 → 独立集失败
    v2 = H.verification_check({}, analysis_case_ids=["a1", "v1"], eval_case_ids=["v1"],
                              full_regression_ok=True,
                              stability_metrics={"latency": 1, "cost": 1, "ok": True},
                              improvement_delta=2)
    assert v2["all_ok"] is False and "independent_bad_case_set" in v2["missing"]
    # 无稳定性指标（时延/成本）→ 未验证
    v3 = H.verification_check({}, analysis_case_ids=["a1"], eval_case_ids=["v1"],
                              full_regression_ok=True, stability_metrics={"ok": True},
                              improvement_delta=1)
    assert v3["all_ok"] is False and "stability_metrics_present" in v3["missing"]
    # 全量回归失败 → 未验证
    v4 = H.verification_check({}, analysis_case_ids=["a1"], eval_case_ids=["v1"],
                              full_regression_ok=False,
                              stability_metrics={"latency": 1, "cost": 1, "ok": True},
                              improvement_delta=1)
    assert v4["all_ok"] is False and "no_full_regression" in v4["missing"]


def test_11_generalization_check():
    from tools import harness_loop_attribution as H
    co = {"is_co_cause": True}
    assert H.generalization_check(co, ["t1", "t2"])["generalization_verdict"] == "GENERALIZES"
    assert H.generalization_check(co, ["t1"])["generalization_verdict"] == "SPECIAL_CASE_ONLY"
    assert H.generalization_check({"is_co_cause": False}, ["t1", "t2"])["generalization_verdict"] == "SPECIAL_CASE_ONLY"


def test_12_ablation_matrix_and_result_file():
    from tools import harness_loop_attribution as H
    m = H.ablation_matrix()
    assert m["row_count"] == 6 and m["all_degrades"] is True
    assert [r["id"] for r in m["rows"]] == [
        "E1_classification_constraint", "E2_co_cause_merge", "E3_repair_tendency_guard",
        "E4_modification_tier", "E5_independent_eval_set", "E6_trajectory_preprocess"]
    assert all(r["ablation_verdict"] == "degrades" for r in m["rows"])
    saved = _load("ablation_result.json")
    assert saved["all_degrades"] is True and saved["row_count"] == 6
    assert json.dumps(saved["matrix"], sort_keys=True, ensure_ascii=False) == json.dumps(
        m, sort_keys=True, ensure_ascii=False)
    rp = saved["real_ledger_probe"]
    assert rp["raw_rows"] == rp["governance_rows"] + rp["heartbeat_rows"]
    assert 0 < rp["abnormal_nodes"] < rp["raw_rows"]
    assert rp["co_cause_count"] >= 1
    assert rp["diagnostic_scope"] == "anomaly_nodes_only"


def test_13_real_ledger_posture_read_only():
    from tools import harness_loop_attribution as H
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    hb = _rows("life_kernel/data/heartbeat_evolution_log.jsonl")
    snap = json.dumps([gov, hb], sort_keys=True)
    p1 = H.harness_loop_posture(gov, hb)
    p2 = H.harness_loop_posture(gov, hb)
    assert json.dumps([gov, hb], sort_keys=True) == snap
    assert json.dumps(p1, sort_keys=True) == json.dumps(p2, sort_keys=True)
    assert p1["status"] == "OBSERVED"
    assert p1["abnormal_nodes"] > 0 and p1["raw_rows"] > p1["abnormal_nodes"]
    assert p1["co_cause_count"] >= 1
    assert p1["auto_adopt_allowed"] is False
    assert _six_ok(p1)
    for c in p1["top_co_causes"]:
        assert "module_hint_status" in c and c["generalization_required"] is True


def test_14_heartbeat_wiring_in_isolated_ledger(tmp_path):
    from tools import heartbeat_evolution as HE
    from tools import evolution_governance as G
    gov = tmp_path / "evolution_governance_log.jsonl"
    hb = tmp_path / "heartbeat_evolution_log.jsonl"
    seed = {"event": "EVO_JUDGEMENT", "ts": "2026-12-27T19:00:00Z", "night_key": "2026-12-27",
            "adopted": False, "status": "JUDGED",
            "criteria": {"full_real_pairs_strict_improvement": False},
            "auto_accepted": False, "proposal_id": None, "signal_sha": "seed"}
    seed.update(EXPECTED_SIX)
    seed["verdict"] = "GAP_INCONCLUSIVE"
    gov.write_text(json.dumps(seed, ensure_ascii=False) + "\n", encoding="utf-8")
    ev = HE.criterion_improve_once("2026-12-27T20:40:00Z", "2026-12-28",
                                   governance_path=str(gov), heartbeat_path=str(hb),
                                   vendor_channel=None)
    assert ev["status"] == "SUCCESS" and _six_ok(ev)
    assert "harness_loop" in ev["self_evolution"]
    assert ev["self_evolution"]["harness_loop"]["diagnostic_scope"] == "anomaly_nodes_only"
    events = [e for e in ev["governance_events"] if e.get("event") == "HARNESS_LOOP_ATTRIBUTION"]
    assert len(events) == 1
    e = events[0]
    assert _six_ok(e) and e["auto_accepted"] is False
    assert e["diagnostic_scope"] == "anomaly_nodes_only"
    assert e["raw_rows"] >= e["abnormal_nodes"] >= 1
    # 落隔离台账后幂等：同夜重放不重复入账
    G.append_events(ev["governance_events"], str(gov))
    added = G.append_events(ev["governance_events"], str(gov))
    assert added == 0
    rows = G.read_ledger(str(gov))
    assert all(_six_ok(r) for r in rows if r.get("verdict") == "GAP_INCONCLUSIVE")
    loop_rows = [r for r in rows if r.get("event") == "HARNESS_LOOP_ATTRIBUTION"]
    assert len(loop_rows) == 1


def test_15_posture_surface_and_six_fields():
    from tools import evolution_cycle as E
    p = E.heuristic_infra_posture()
    assert "harness_loop_attribution_events" in p
    assert p["harness_loop_six_field_violations"] == 0
    assert p["all_ok"] is True
    assert p["self_evolution_adopted"] >= 1


def test_16_real_ledger_new_event_conserved_if_present():
    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    hits = [r for r in gov if r.get("event") == "HARNESS_LOOP_ATTRIBUTION"]
    if not hits:
        # 负面断言覆盖律：未观测即如实 0，不冒充已生效；接线已由隔离台账测试 14 证明
        assert hits == []
        return
    for r in hits:
        assert _six_ok(r) and r.get("auto_accepted") is False
        assert r.get("diagnostic_scope") == "anomaly_nodes_only"
        assert r.get("raw_rows", 0) >= r.get("abnormal_nodes", 0)


def test_17_frozen_and_verdict_boundary():
    b = _load("baseline.json")
    for rel, sha8 in b["frozen_five"].items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8] == sha8
    res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    assert res["verdict"] == "GAP_INCONCLUSIVE"
    assert res.get("l3_claimed") is False and res.get("absolute_claimed") is False


def test_18_sidecar_coverage():
    for f in sorted(A.glob("*.json")) + sorted(A.glob("*.py")):
        side = f.with_name(f.name + ".sha256")
        assert side.exists(), f.name
        assert side.read_text(encoding="utf-8").split()[0] == _sha(f), f.name
    src = A / "sources" / "article_webfetch.txt"
    side = src.with_name(src.name + ".sha256")
    assert side.exists() and side.read_text(encoding="utf-8").split()[0] == _sha(src)
