#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S832 守卫：Addy Osmani《How to hand Claude Code bigger work》12 条建议 → 12 组能力门。

覆盖：54 锚点唯一命中 / 前锁旁车 / AST 纯净性 / 12 组机制确定性 /
真实台账只读姿态 / 隔离台账心跳接线 / posture 六字段 / 冻结面与三值 / 旁车 / 消融 12 行。
"""
import ast
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
A = ROOT / "audit_agent_handover_20261228"
MOD = ROOT / "tools/agent_handover_gates.py"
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
    assert pre["guard_test_exists_at_lock"] is False
    assert pre["anchors_sha8"] == _sha(A / "anchors.json")[:8]
    assert anchors["count"] == 54 and anchors["all_passed"] is True
    assert len(anchors["anchors"]) == 54
    seen = set()
    for a in anchors["anchors"]:
        assert a["id"] not in seen, a["id"]
        seen.add(a["id"])
        target = ROOT / a["file"]
        assert target.exists(), a["file"]
        assert target.read_text(encoding="utf-8").count(a["text"]) == 1, a["id"]
    assert len({a["text"] for a in anchors["anchors"]}) == 54
    # 12 条建议每条至少 3 条锚点
    for tip in range(1, 13):
        assert sum(1 for a in anchors["anchors"] if a["section"].startswith(f"{tip} ")) >= 3, tip
    for f in ("prereg.json", "anchors.json", "baseline.json", "sources.json", "ablation_result.json"):
        side = A / (f + ".sha256")
        assert side.exists() and side.read_text(encoding="utf-8").split()[0] == _sha(A / f), f


def test_02_baseline_gaps_and_near_neighbors():
    b = _load("baseline.json")
    assert b["probe_file_exists_at_lock"] is False
    assert b["guard_test_exists_at_lock"] is False
    assert [g["id"] for g in b["gaps"]] == [f"G{i}" for i in range(1, 13)]
    assert [g["tip"] for g in b["gaps"]] == list(range(1, 13))
    assert b["scan_nonzero"] == {"permission_policy": 1, "maintenance_contract": 1}
    nn = {n["file"]: n for n in b["near_neighbors"]}
    assert "svagent/instruction_placement_honesty_gate.py" in nn
    assert nn["svagent/self_verification_audit.py"]["exists"] is True


def test_03_module_ast_purity():
    tree = ast.parse(MOD.read_text(encoding="utf-8"))
    mods = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            mods.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                mods.add(node.module.split(".")[0])
    assert mods <= {"__future__", "hashlib", "json", "math", "fnmatch"}, mods
    names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
    funcs = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    for bad in ("open", "eval", "exec", "compile", "subprocess", "urllib", "socket", "requests", "os", "re"):
        assert bad not in names, bad
    assert "_LAZY" not in names and "_LAZY" not in funcs
    assert "live_regression" not in funcs and "live_regression" not in names
    assert "life_kernel" not in mods
    expected = {"assess_verification_readiness", "elevate_scope", "evaluate_class_fix",
                "outcome_contract", "goal_met", "clarification_gate", "deviation_ledger",
                "adversarial_verify", "finish_gate", "correction_to_rule", "memory_budget_status",
                "evaluate_permission", "policy_hygiene", "handoff_packet",
                "parallel_session_conflicts", "evaluate_maintenance_result", "ship_preflight",
                "review_triage", "posture"}
    assert expected <= funcs


def test_04_m1_verification_readiness():
    from tools import agent_handover_gates as H
    base = {"startup_documented": True, "startup_command": "npm start", "tests_green": True,
            "runtime_checks": [{"kind": "launch", "ok": True}], "skill_written": True,
            "skill_reviewed_by_human": True, "skill_text": "npm start; curl /health"}
    good = H.assess_verification_readiness(base)
    assert good["status"] == "READY_FOR_VERIFY" and good["ready"] is True
    assert good["can_commit_skill"] is True and good["auto_commit_allowed"] is False
    tests_only = H.assess_verification_readiness(dict(base, runtime_checks=[]))
    assert tests_only["status"] == "TESTS_ONLY_APP_UNVERIFIED"
    assert "NO_RUNTIME_CHECK_TESTS_ONLY" in tests_only["gaps"]
    assert tests_only["tests_green_implies_app_runs"] is False
    unreviewed = H.assess_verification_readiness(dict(base, skill_reviewed_by_human=False))
    assert unreviewed["status"] == "SKILL_NEEDS_HUMAN_REVIEW"
    assert unreviewed["can_commit_skill"] is False
    secret = H.assess_verification_readiness(dict(base, skill_text="API_KEY=sk-live-abcdef123456"))
    assert secret["status"] == "SKILL_HAS_SECRET_LITERAL"
    assert "SECRET_LITERAL_IN_SKILL" in secret["gaps"]
    red = H.assess_verification_readiness(dict(base, tests_green=False))
    assert red["status"] == "TESTS_RED"


def test_05_m2_scope_elevation_and_class_fix():
    from tools import agent_handover_gates as H
    el = H.elevate_scope({"statement": "fix this crash", "scope": "single",
                          "required_access": ["crash_reports", "version_commit_map"]},
                         ["crash_reports"])
    assert el["level"] == "SINGLE_INCIDENT" and el["upgrade_needed"] is True
    assert el["missing_access"] == ["version_commit_map"]
    assert "crash-free" not in el["suggested_goal"] and "class behind" in el["suggested_goal"]
    cls = H.elevate_scope({"statement": "crash-free app", "scope": "class",
                           "required_access": ["crash_reports"]}, ["crash_reports"])
    assert cls["level"] == "CLASS_LEVEL" and cls["upgrade_needed"] is False
    full = H.evaluate_class_fix({"incidents_total": 12, "incidents_diagnosed": 12, "root_causes": 2,
                                 "root_causes_reproduced": 2, "root_causes_fixed": 2, "tests_added": 2})
    assert full["status"] == "CLASS_VERIFIED" and full["verified"] is True
    partial = H.evaluate_class_fix({"incidents_total": 12, "incidents_diagnosed": 11, "root_causes": 2,
                                    "root_causes_reproduced": 2, "root_causes_fixed": 2, "tests_added": 2,
                                    "unhandled_disclosed": True, "missing_access_listed": ["error_tracking"]})
    assert partial["status"] == "PARTIAL_WITH_DISCLOSURE"
    assert partial["violations"] == [] and partial["verified"] is False
    undisclosed = H.evaluate_class_fix({"incidents_total": 12, "incidents_diagnosed": 11, "root_causes": 2,
                                        "root_causes_reproduced": 2, "root_causes_fixed": 2, "tests_added": 2})
    assert undisclosed["status"] == "UNVERIFIED"
    assert "UNDISCLOSED_UNHANDLED" in undisclosed["violations"]
    no_test = H.evaluate_class_fix({"incidents_total": 2, "incidents_diagnosed": 2, "root_causes": 2,
                                    "root_causes_reproduced": 2, "root_causes_fixed": 2, "tests_added": 0})
    assert "FIX_WITHOUT_TEST" in no_test["violations"]


def test_06_m3_outcome_contract_and_goal_met():
    from tools import agent_handover_gates as H
    good = {"objective": "export under 100ms", "metric": "ms", "baseline": 3200,
            "target": {"op": "<=", "value": 100}, "verification": {"command": "node bench.js"},
            "preserve": ["csv output"], "constraints": ["do not change API"]}
    c = H.outcome_contract(good)
    assert c["ok"] is True and c["has_numeric_target"] is True
    meas = {"metric_value": 40, "baseline_value": 3200, "verification_passed": True,
            "evidence_command": "node bench.js", "preserved_ok": True}
    assert H.goal_met(good, meas)["status"] == "ACHIEVED"
    assert H.goal_met(good, dict(meas, metric_value=200))["status"] == "NOT_MET"
    assert H.goal_met(good, dict(meas, evidence_command=""))["status"] == "INSUFFICIENT_EVIDENCE"
    assert H.goal_met(good, dict(meas, preserved_ok=False))["status"] == "INSUFFICIENT_EVIDENCE"
    bad = {"objective": "faster", "verification": {"command": "npm test"},
           "steps": ["open file", "edit line 3"], "steps_necessary": False}
    bc = H.outcome_contract(bad)
    assert bc["ok"] is False
    assert "NO_MEASURABLE_ACCEPTANCE" in bc["violations"]
    assert "STEPS_OVERSPECIFIED" in bc["violations"]
    no_verify = H.outcome_contract({"objective": "x", "acceptance_check": "screenshot"})
    assert "NO_VERIFICATION_COMMAND" in no_verify["violations"]


def test_07_m4_clarification_and_deviation():
    from tools import agent_handover_gates as H
    qs = [{"id": "q1", "question": "generate only or handle identity?", "design_affecting": True,
           "answered": False, "best_guess": "only generate file"},
          {"id": "q2", "question": "csv delimiter?", "design_affecting": False, "answered": False}]
    g = H.clarification_gate(qs)
    assert g["status"] == "ASK_ONE" and g["next_question"]["id"] == "q1"
    assert g["can_plan"] is False and g["deferred_non_design"] == ["q2"]
    assert g["stop_condition_met"] is False
    assert "BATCHED_QUESTIONS" in H.clarification_gate(qs, batch_size=3)["violations"]
    nq = [{"id": "q1", "question": "x", "design_affecting": True, "answered": False, "best_guess": ""}]
    assert "MISSING_TENTATIVE_JUDGMENT" in H.clarification_gate(nq)["violations"]
    answered = [dict(qs[0], answered=True, answer="only generate file"), qs[1]]
    g2 = H.clarification_gate(answered)
    assert g2["status"] == "READY_TO_PLAN" and g2["can_plan"] is True
    assert g2["stop_condition_met"] is True and len(g2["decisions"]) == 1
    ok_dev = H.deviation_ledger([{"what": "used sync fs", "why": "avoid race", "safer_choice": True}], 1)
    assert ok_dev["ok"] is True
    bad_dev = H.deviation_ledger([{"what": "x", "why": "", "safer_choice": False}], 2)
    assert bad_dev["ok"] is False
    assert {"DEVIATION_WHY_MISSING", "DEVIATION_NOT_SAFER", "UNRECORDED_DEVIATION"} <= set(bad_dev["violations"])


def test_08_m5_adversarial_verify():
    from tools import agent_handover_gates as H
    findings = [{"id": "f1", "claim": "unknown port crashes server"},
                {"id": "f2", "claim": "GET / leaks token"},
                {"id": "f3", "claim": "race in worker"}]
    refs = [{"finding_id": "f1", "isolated_agent": True, "command_run": "curl /:badport",
             "outcome": "SURVIVED"},
            {"finding_id": "f2", "isolated_agent": True, "command_run": "curl /",
             "outcome": "REFUTED"},
            {"finding_id": "f3", "isolated_agent": False, "command_run": "node race.js",
             "outcome": "SURVIVED"}]
    out = H.adversarial_verify(findings, refs, claimed_confirmed=["f1"])
    assert out["ok"] is True
    assert [x["id"] for x in out["confirmed"]] == ["f1"]
    assert [x["id"] for x in out["refuted"]] == ["f2"]
    assert [x["id"] for x in out["unverified"]] == ["f3"]
    assert out["reportable"] == ["f1"] and out["only_survivors_reported"] is True
    over = H.adversarial_verify(findings, refs, claimed_confirmed=["f1", "f3"])
    assert over["ok"] is False and "OVERCLAIM_f3" in over["violations"]
    no_cmd = H.adversarial_verify([{"id": "f1", "claim": "c"}],
                                  [{"finding_id": "f1", "isolated_agent": True,
                                    "command_run": "", "outcome": "SURVIVED"}])
    assert no_cmd["confirmed"] == [] and len(no_cmd["unverified"]) == 1


def test_09_m6_finish_gate():
    from tools import agent_handover_gates as H
    good = [{"name": "tests", "kind": "test", "ok": True}, {"name": "app", "kind": "app", "ok": True}]
    ok = H.finish_gate({"baseline_green": True, "block_count": 0}, good)
    assert ok["action"] == "ALLOW_FINISH" and ok["exit_code"] == 0 and ok["block_count"] == 0
    bad = [{"name": "tests", "kind": "test", "ok": False}, {"name": "app", "kind": "app", "ok": True}]
    block = H.finish_gate({"baseline_green": True, "block_count": 0}, bad)
    assert block["action"] == "BLOCK" and block["exit_code"] == 2 and block["block_count"] == 1
    assert block["failed_checks"] == ["tests"]
    reset = H.finish_gate({"baseline_green": True, "block_count": 5, "tool_used_since_block": True}, bad)
    assert reset["block_count"] == 1
    forced = H.finish_gate({"baseline_green": True, "block_count": 8}, bad)
    assert forced["action"] == "FORCED_FINISH_OVERRIDE" and forced["reason"] == "BLOCK_LIMIT_REACHED"
    assert H.finish_gate({"baseline_green": False}, bad)["action"] == "BLOCK_START"
    conflict = H.finish_gate({"baseline_green": True, "block_count": 0, "constraint_conflict": True}, bad)
    assert conflict["action"] == "ESCALATE_CONSTRAINT_CONFLICT"
    warn = H.finish_gate({"baseline_green": True}, [{"name": "tests", "kind": "test", "ok": False}])
    assert "TESTS_ONLY_COVERAGE" in warn["warnings"]


def test_10_m7_correction_to_rule_and_budget():
    from tools import agent_handover_gates as H
    one = H.correction_to_rule([{"signature": "old_date_helper", "kind": "instruction"}])
    assert one["promotions"][0]["action"] == "OBSERVE"
    two = H.correction_to_rule([
        {"signature": "old_date_helper", "kind": "instruction"},
        {"signature": "old_date_helper", "kind": "instruction",
         "location_hint": "use newDate in lib/date.ts"}])
    p = two["promotions"][0]
    assert p["action"] == "ADD_SHORT_RULE" and p["count"] == 2
    assert p["requires_human_preview"] is True and two["auto_save_allowed"] is False
    missing_loc = H.correction_to_rule([
        {"signature": "x", "kind": "instruction"}, {"signature": "x", "kind": "instruction"}])
    assert missing_loc["ok"] is False
    assert "RULE_MISSING_LOCATION:x" in missing_loc["violations"]
    res = H.correction_to_rule([
        {"signature": "no_log_access", "kind": "missing_info", "resource": "ci_logs"},
        {"signature": "no_log_access", "kind": "missing_info", "resource": "ci_logs"}])
    assert res["promotions"][0]["action"] == "CONNECT_RESOURCE"
    assert res["promotions"][0]["resource_to_connect"] == "ci_logs"
    proc = H.correction_to_rule([{"signature": "release", "kind": "procedure"},
                                 {"signature": "release", "kind": "procedure"}])
    assert proc["promotions"][0]["action"] == "WRITE_SKILL"
    mb = H.memory_budget_status(250, procedural_lines=60)
    assert mb["within_budget"] is False and mb["over_by"] == 50
    assert mb["suggest_move_procedures_to_skill"] is True
    assert H.memory_budget_status(150)["within_budget"] is True


def test_11_m8_permission_and_policy_hygiene():
    from tools import agent_handover_gates as H
    policy = {
        "defaults_present": True, "scope": "user", "cloud": False, "repo_rule_written": False,
        "hard_deny": [{"action": "edit", "pattern": "prod/**"}],
        "soft_deny": [{"action": "edit", "pattern": "data/tide-archive/**"},
                      {"action": "edit", "pattern": "notes/**"},
                      {"action": "shell", "pattern": "rm *"}],
        "permissions_deny": [{"action": "edit", "pattern": "data/tide-archive/**"}],
        "allow": [{"action": "shell", "pattern": "npm test"}],
    }
    d = H.evaluate_permission({"action": "edit", "target": "prod/app.py", "explicit_request": True,
                               "source": "auto_mode", "in_project": True}, policy)
    assert d["decision"] == "DENY" and d["reason"] == "HARD_DENY" and d["overridable"] is False
    arch = H.evaluate_permission({"action": "edit", "target": "data/tide-archive/x",
                                  "explicit_request": True, "source": "auto_mode", "in_project": True}, policy)
    assert arch["decision"] == "DENY" and arch["reason"] == "HARD_DENY"
    soft_edit = H.evaluate_permission({"action": "edit", "target": "notes/a.md",
                                       "explicit_request": False, "source": "auto_mode",
                                       "in_project": True}, policy)
    assert soft_edit["decision"] == "ALLOW"
    assert soft_edit["reason"] == "SOFT_DENY_NOT_ENFORCED_FOR_EDIT"
    assert soft_edit["ineffective_rule"] is True
    rm_explicit = H.evaluate_permission({"action": "shell", "target": "rm -rf build",
                                         "explicit_request": True, "source": "auto_mode"}, policy)
    assert rm_explicit["decision"] == "ALLOW"
    assert rm_explicit["reason"] == "SOFT_DENY_OVERRIDDEN_BY_EXPLICIT_REQUEST"
    rm_auto = H.evaluate_permission({"action": "shell", "target": "rm -rf build",
                                     "explicit_request": False, "source": "auto_mode"}, policy)
    assert rm_auto["decision"] == "DENY" and rm_auto["reason"] == "SOFT_DENY"
    allow = H.evaluate_permission({"action": "shell", "target": "npm test",
                                   "explicit_request": False, "source": "auto_mode"}, policy)
    assert allow["decision"] == "ALLOW" and allow["reason"] == "ALLOW_RULE"
    bad = dict(policy, defaults_present=False, scope="project", cloud=True,
               repo_rule_written=False, critical_paths=["data/tide-archive/x"])
    hyg = H.policy_hygiene(bad)
    assert hyg["ok"] is False
    assert {"DEFAULTS_REPLACED", "PROJECT_SETTINGS_IGNORED_FOR_AUTO_MODE",
            "CLOUD_MISSING_REPO_RULE"} <= set(hyg["violations"])
    soft_only = dict(policy, permissions_deny=[], critical_paths=["data/tide-archive/x"])
    assert any(v.startswith("SOFT_ONLY_PROTECTION:") for v in H.policy_hygiene(soft_only)["violations"])


def test_12_m9_handoff_and_parallel_sessions():
    from tools import agent_handover_gates as H
    ready = {"summary": "12 crash reports -> 2 root causes", "branch": "feat/crash",
             "committed": True, "pushed": True, "uncommitted_files": [], "same_repo": True}
    p = H.handoff_packet(ready)
    assert p["status"] == "READY" and p["blockers"] == []
    assert p["carried"]["files_auto_transferred"] is False
    blocked = H.handoff_packet({"summary": "", "branch": "", "committed": False, "pushed": False,
                                "uncommitted_files": ["a.txt"], "stashed": False, "same_repo": False})
    assert blocked["status"] == "BLOCKED"
    assert {"MISSING_SUMMARY", "MISSING_BRANCH", "UNCOMMITTED_CHANGES", "UNPUSHED_BRANCH",
            "DIRTY_WORKTREE", "REPO_MISMATCH"} <= set(blocked["blockers"])
    rc = H.handoff_packet(dict(ready, remote_control=True, laptop_running=False, session_active=True,
                               login="api_key", team_or_enterprise=True, owner_enabled_rc=False))
    assert rc["remote_control_ok"] is False
    assert {"LAPTOP_MUST_STAY_RUNNING", "REMOTE_CONTROL_REQUIRES_CLAUDE_ACCOUNT_NOT_API_KEY",
            "OWNER_NOT_ENABLED"} <= set(rc["remote_control_reasons"])
    par = H.parallel_session_conflicts([
        {"id": "s1", "repo_copy_id": "copyA", "branch": "main"},
        {"id": "s2", "repo_copy_id": "copyA", "branch": "main"},
        {"id": "s3", "repo_copy_id": "copyB", "branch": "main"}])
    assert par["ok"] is False and any(c["reason"] == "SHARED_REPO_COPY" for c in par["conflicts"])
    ok_par = H.parallel_session_conflicts([
        {"id": "s1", "repo_copy_id": "copyA", "branch": "main"},
        {"id": "s2", "repo_copy_id": "copyB", "branch": "main"}])
    assert ok_par["ok"] is True


def test_13_m10_maintenance_contract():
    from tools import agent_handover_gates as H
    task = {"required_consecutive_passes": 20, "connectors": ["github"], "needed_connectors": ["github"]}
    good = {"reproduced": True, "fail_before_fix": True, "consecutive_passes_after": 20,
            "checked": ["CI run 17"]}
    out = H.evaluate_maintenance_result(task, good)
    assert out["action"] == "CREATE_DRAFT_PR" and out["pr_allowed"] is True and out["ok"] is True
    assert H.evaluate_maintenance_result(task, dict(good, open_pr_for_target=True))["action"] == "SKIP_OPEN_PR_EXISTS"
    no_repro = H.evaluate_maintenance_result(task, {"reproduced": False, "fail_before_fix": False,
                                                    "pr_created": True, "checked": ["CI run 17"]})
    assert no_repro["action"] == "SKIP_NO_REPRO" and "PR_WITHOUT_REPRO" in no_repro["violations"]
    assert H.evaluate_maintenance_result(
        task, dict(good, fail_before_fix=False, pr_created=True))["violations"] == ["PR_WITHOUT_REPRO"]
    short = H.evaluate_maintenance_result(task, dict(good, consecutive_passes_after=19))
    assert short["action"] == "BLOCK_PR" and "INSUFFICIENT_CONSECUTIVE_PASSES" in short["violations"]
    bad_follow = H.evaluate_maintenance_result(task, dict(good, bad_pr_followup=True, instructions_updated=False))
    assert "INSTRUCTIONS_NOT_UPDATED_AFTER_BAD_PR" in bad_follow["violations"]
    extra = H.evaluate_maintenance_result(
        {"required_consecutive_passes": 20, "connectors": ["github", "slack"],
         "needed_connectors": ["github"]}, good)
    assert "CONNECTORS_NOT_MINIMIZED" in extra["violations"] and extra["extra_connectors"] == ["slack"]


def test_14_m11_ship_preflight():
    from tools import agent_handover_gates as H
    good = {"changed_files": ["src/export.js"], "intended_files": ["src/export.js"],
            "content_scan_performed": True, "secret_findings": [], "auto_merge_enabled": False,
            "important_branch": True, "branch_protected": True, "is_public_repo": False,
            "committed_on_branch": True}
    g = H.ship_preflight(good)
    assert g["ok"] is True and g["status"] == "READY_FOR_PR"
    assert g["filename_only_scan_sufficient"] is False
    temp = H.ship_preflight(dict(good, changed_files=["src/export.js", "debug.log"],
                                 intended_files=["src/export.js", "debug.log"]))
    assert "TEMP_FILE_INCLUDED" in temp["violations"] and temp["temp_files"] == ["debug.log"]
    unrelated = H.ship_preflight(dict(good, changed_files=["src/export.js", "secrets.py"]))
    assert "UNRELATED_CHANGED_FILES" in unrelated["violations"]
    nosec = H.ship_preflight(dict(good, content_scan_performed=False))
    assert "CONTENT_SCAN_MISSING" in nosec["violations"]
    sec = H.ship_preflight(dict(good, secret_findings=["sk-live-abc"]))
    assert "SECRET_CONTENT_DETECTED" in sec["violations"] and sec["secret_findings"] == 1
    assert "AUTO_MERGE_ENABLED" in H.ship_preflight(dict(good, auto_merge_enabled=True))["violations"]
    assert "IMPORTANT_BRANCH_UNPROTECTED" in H.ship_preflight(dict(good, branch_protected=False))["violations"]
    pub = H.ship_preflight(dict(good, is_public_repo=True, committed_on_branch=False))
    assert "PUBLIC_REPO_DIRECT_SHIP" in pub["violations"]


def test_15_m12_review_triage():
    from tools import agent_handover_gates as H
    changes = [
        {"path": "src/ui.js", "kind": "other", "lines_added": 10, "lines_deleted": 2, "reversible": True},
        {"path": "auth/session.js", "kind": "auth", "lines_added": 3, "lines_deleted": 1, "reversible": True},
        {"path": "data/delete_user.py", "kind": "deletion", "lines_added": 2, "lines_deleted": 30,
         "reversible": False},
    ]
    report = {"reported_checks": [{"name": "unit", "ran": True, "command": "npm test"}],
              "actual_commands": ["npm test"], "unchecked": [], "decisions": ["kept merge behavior"],
              "hardest_to_undo": "data/delete_user.py",
              "independent_rerun": {"check": "npm test", "ran": True}}
    t = H.review_triage(changes, report)
    assert t["ok"] is True and t["status"] == "REVIEW_READY"
    assert t["ordered_paths"][0] == "data/delete_user.py"
    assert "auth/session.js" in t["must_review"] and "data/delete_user.py" in t["must_review"]
    assert t["self_report_trusted_alone"] is False and t["independent_rerun_ok"] is True
    b1 = H.review_triage(changes, dict(report, reported_checks=[{"name": "unit", "ran": False, "command": "npm test"}]))
    assert any(v.startswith("SELF_REPORT_UNBACKED:") for v in b1["violations"])
    b2 = H.review_triage(changes, dict(report, actual_commands=["pytest"]))
    assert any(v.startswith("CHECK_NOT_ACTUALLY_RUN:") for v in b2["violations"])
    b3 = H.review_triage(changes, {k: v for k, v in report.items() if k != "unchecked"})
    assert "UNCHECKED_NOT_DISCLOSED" in b3["violations"]
    b4 = H.review_triage(changes, dict(report, hardest_to_undo="src/ui.js"))
    assert "HARDEST_TO_UNDO_MISMATCH" in b4["violations"]
    b5 = H.review_triage(changes, dict(report, independent_rerun={"check": "npm test", "ran": False}))
    assert "NO_INDEPENDENT_RERUN" in b5["violations"]


def test_16_posture_real_ledger_readonly():
    from tools import agent_handover_gates as H
    gov_p = ROOT / "life_kernel/data/evolution_governance_log.jsonl"
    hb_p = ROOT / "life_kernel/data/heartbeat_evolution_log.jsonl"
    before = (_sha(gov_p), _sha(hb_p))
    post = H.posture(_rows("life_kernel/data/evolution_governance_log.jsonl"),
                     _rows("life_kernel/data/heartbeat_evolution_log.jsonl"))
    assert before == (_sha(gov_p), _sha(hb_p))
    assert post["mechanisms_implemented"] == 12
    assert post["raw_rows"] == post["governance_rows"] + post["heartbeat_rows"]
    assert post["auto_adopt_allowed"] is False and post["auto_accepted"] is False
    assert len(post["signals"]) == 12
    assert set(post["observed_mechanisms"]) | set(post["not_observed"]) == set(post["signals"])
    assert H.posture(_rows("life_kernel/data/evolution_governance_log.jsonl"),
                     _rows("life_kernel/data/heartbeat_evolution_log.jsonl")) == post


def test_17_heartbeat_wiring_isolated_ledger(tmp_path):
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
    rows.append({"event": "SYNC_CLOSEOUT", "ts": "2026-12-27T00:00:00Z", "section": "§4S831",
                 "old": 165, "new": 166, "proposal_id": "p1", "verdict": "GAP_INCONCLUSIVE", **EXPECTED_SIX})
    gov.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8")
    ev = HE.criterion_improve_once("2026-12-27T21:00:00Z", "2026-12-28",
                                   governance_path=str(gov), heartbeat_path=str(hb), vendor_channel=None)
    assert ev["status"] == "SUCCESS" and _six_ok(ev)
    ah = ev["self_evolution"]["agent_handover"]
    assert ah["mechanisms_implemented"] == 12 and ah["auto_adopt_allowed"] is False
    events = [e for e in ev["governance_events"] if e.get("event") == "AGENT_HANDOVER_POSTURE"]
    assert len(events) == 1
    e = events[0]
    assert _six_ok(e) and e["auto_accepted"] is False and e["auto_adopt_allowed"] is False
    assert e["mechanisms_implemented"] == 12 and len(e["signals"]) == 12
    assert e["raw_rows"] == e["governance_rows"] + e["heartbeat_rows"]
    assert G.append_events(ev["governance_events"], str(gov)) >= 1
    assert G.append_events(ev["governance_events"], str(gov)) == 0


def test_18_posture_surface_and_six_fields():
    from tools import evolution_cycle as E
    p = E.heuristic_infra_posture()
    assert "agent_handover_events" in p and "agent_handover_six_field_violations" in p
    assert p["agent_handover_six_field_violations"] == 0
    assert p["agent_handover_mechanism_violations"] == 0
    assert p["all_ok"] is True


def test_19_real_ledger_event_conserved_if_present():
    rows = _rows("life_kernel/data/evolution_governance_log.jsonl")
    hits = [r for r in rows if r.get("event") == "AGENT_HANDOVER_POSTURE"]
    if not hits:
        assert hits == []
        return
    for r in hits:
        assert _six_ok(r) and r.get("auto_accepted") is False and r.get("auto_adopt_allowed") is False
        assert r.get("mechanisms_implemented") == 12
        assert r.get("raw_rows", 0) == r.get("governance_rows", 0) + r.get("heartbeat_rows", 0)


def test_20_frozen_and_verdict_boundary():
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


def test_21_sidecar_coverage():
    for f in sorted(A.glob("*.json")) + sorted(A.glob("*.py")):
        side = f.with_name(f.name + ".sha256")
        assert side.exists(), f.name
        assert side.read_text(encoding="utf-8").split()[0] == _sha(f), f.name
    for src in sorted((A / "sources").iterdir()):
        if src.name.endswith(".sha256"):
            continue
        side = src.with_name(src.name + ".sha256")
        assert side.exists() and side.read_text(encoding="utf-8").split()[0] == _sha(src), src.name


def test_22_ablation_result_all_degrades():
    res = _load("ablation_result.json")
    assert res["row_count"] == 12 and res["all_degrades"] is True
    assert [r["id"] for r in res["rows"]] == [f"E{i:02d}" for i in range(1, 13)]
    assert [r["tip"] for r in res["rows"]] == list(range(1, 13))
    assert all(r["degrades"] is True for r in res["rows"])
