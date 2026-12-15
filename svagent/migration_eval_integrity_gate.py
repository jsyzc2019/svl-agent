"""MEI — Migration Eval Integrity Gate 只读体检探针（Anthropic single-agent-loop-kit + 官方文章借鉴）。

一手出处（详见 SAFARI_MIGRATION_EVAL_INTEGRITY_20261213.md）：
- claude.com《Building agents: When to fold subagents into your main agent loop》(2026-10-22)：
  "measure, change one thing at a time, and keep what holds up"；
  "don't just examine the final score, take a look at which tasks flipped"；
  "run each task more than once, since a break like this one only showed up in one run out of two"；
  "One central team should own end-to-end quality and the system prompt"。
- github.com/anthropics/single-agent-loop-kit (Python, 643★, Apache-2.0, release, ref impl not maintained)：
  skill/scripts/chain_coverage.py："Exit status is 1 when a chain has no task, so it can gate a change."
  "an empty table must not read as 'everything is covered'"；
  compare.py："if the changed version completes fewer tasks than the version before it, the change does not hold"
  + grade "not a finite number" → Fix the grader and rerun；
  coupling_map.py 共现 merge 候选阈值；step03_fold.md："A change measured on an eval that cannot see its chains has not been measured."

为什么是新牙（严格去重）：
- improvement_memory 判改前预期 vs 实测+回归登记（事后记述），component_attribution 判失败归因+低频用途，
  evaluation_reliability/judge_invariance/eval_objective_isolation 判评估可信度，
  agent_report_diff_guard/autopilot_regression 判报告真实性/性能回退，
  control_coverage_probe/verifier_collapse_probe 判运行时控制/ verifier 有效性 —— 均不判
  「架构变更前的 handoff 链覆盖前置门 + 变更后的 task-completion 完成数裁决 + 翻转 task 检查 + 多 rep 复现」这组迁移评测治理语义。
  全仓 grep：完成数=0 / 完成变少=0 / dropped handoff=0 / 无覆盖拦=0 / chain coverage=0。

纪律：纯只读受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/非有限数字 grade→MEI.INVALID_INPUT flag；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag MEI_PROBE_SCORED/MEI_LIVE_GREEN 不自封 GREEN；
不注册 _LAZY、不定义 live_regression、不进 verdict、不联网不 spawn、不写外部。终局裁定权在用户。
"""

from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MEI.INVALID_INPUT", "入参非受控枚举/真bool/非有限数字——字面串或整数伪装一律flag，不体检"),
    # D1 链覆盖前置门
    "chain_gap": ("MEI.CHAIN_COVERAGE_GAP", "生产 handoff 链在 baseline eval 无任务覆盖——变更可能丢失 handoff 而 eval 看不见"),
    "empty_as_full": ("MEI.EMPTY_TABLE_AS_FULL", "空链表/零任务被读作全覆盖——空表不得读作一切已覆盖"),
    "chain_covered": ("MEI.CHAIN_COVERAGE_OK", "每条生产链都有覆盖整条链并判其末端的任务"),
    # D2 完成数裁决
    "completion_regressed": ("MEI.COMPLETION_REGRESSED", "变更后完成任务数少于变更前——变更不成立（优先于总分/延迟/成本）"),
    "completion_holds": ("MEI.COMPLETION_HOLDS", "变更后完成任务数不少于变更前，变更在完成数上成立"),
    # D3 翻转 task 检查
    "flipped_unreviewed": ("MEI.FLIPPED_UNREVIEWED", "存在翻转/变坏的 task 未检查逐 task 轨迹——只看总分不足以裁决"),
    "flipped_reviewed": ("MEI.FLIPPED_REVIEWED", "每个翻转/变坏的 task 都逐条读过轨迹与原因"),
    # D4 多 rep 复现
    "single_rep": ("MEI.SINGLE_REP", "每 task 只跑一次——偶发回归（一次两次才现）无法暴露"),
    "multi_rep": ("MEI.MULTI_REP_OK", "每 task 多次 rep，偶发回归可暴露"),
    # D5 输入护栏（前置：非数字 grade / 空表误读 / task id 报告同形）
    "bad_grade": ("MEI.NON_NUMERIC_GRADE", "grade 非有限数字——停手修 grader 后重跑，不参与比较"),
    "ambiguous_id": ("MEI.AMBIGUOUS_TASK_ID", "两个 task id 报告中同形——改名，否则无法区分谁翻转"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(not isinstance(v, bool) for v in vals)


def _mk(subject, code_key: str):
    return {"subject": subject, "mei_code": _A[code_key][0], **_boundary_fields()}


def check_chain_coverage_gate(subject, *, chains_covered: bool = True,
                              empty_table_claimed_full: bool = False) -> dict:
    """D1：生产每条 handoff 链在 baseline eval 有覆盖整条链的任务；空表≠全覆盖。"""
    if _bad_bool(chains_covered, empty_table_claimed_full):
        return _mk(subject, "invalid")
    if empty_table_claimed_full:
        return _mk(subject, "empty_as_full")
    if not chains_covered:
        return _mk(subject, "chain_gap")
    return _mk(subject, "chain_covered")


def check_task_completion_verdict(subject, *, changed_completes_fewer: bool = False) -> dict:
    """D2：变更后完成任务数变少 → 不成立，优先于总分/延迟/成本改善。"""
    if _bad_bool(changed_completes_fewer):
        return _mk(subject, "invalid")
    if changed_completes_fewer:
        return _mk(subject, "completion_regressed")
    return _mk(subject, "completion_holds")


def check_flipped_tasks_reviewed(subject, *, flipped_present: bool = False,
                                 flipped_reviewed: bool = True) -> dict:
    """D3：存在翻转/变坏 task 时须逐条读轨迹；不只看总分。"""
    if _bad_bool(flipped_present, flipped_reviewed):
        return _mk(subject, "invalid")
    if flipped_present and not flipped_reviewed:
        return _mk(subject, "flipped_unreviewed")
    return _mk(subject, "flipped_reviewed")


def check_multi_rep(subject, *, reps_per_task: int = 2) -> dict:
    """D4：每 task 多次 rep，暴露一次两次才现的偶发回归。"""
    if not isinstance(reps_per_task, int) or isinstance(reps_per_task, bool):
        return _mk(subject, "invalid")
    if reps_per_task < 2:
        return _mk(subject, "single_rep")
    return _mk(subject, "multi_rep")


def check_honest_input_guard(subject, *, grade_finite: bool = True,
                             ids_unambiguous: bool = True) -> dict:
    """D5（前置护栏）：非有限数字 grade / task id 报告同形 → 停手。"""
    if _bad_bool(grade_finite, ids_unambiguous):
        return _mk(subject, "invalid")
    if not grade_finite:
        return _mk(subject, "bad_grade")
    if not ids_unambiguous:
        return _mk(subject, "ambiguous_id")
    return _mk(subject, "chain_covered")  # 护栏通过无独立 ok 码，复用占位，audit 只看非 invalid 时不在此停


def audit(subject, *, chains_covered: bool = True, empty_table_claimed_full: bool = False,
          changed_completes_fewer: bool = False, flipped_present: bool = False,
          flipped_reviewed: bool = True, reps_per_task: int = 2,
          grade_finite: bool = True, ids_unambiguous: bool = True) -> dict:
    """全部门过才 ok=True；首红序 SIX→D5→D1→D2→D3→D4（护栏与前置覆盖门优先），短路不加权。"""
    steps = [
        check_honest_input_guard(subject, grade_finite=grade_finite, ids_unambiguous=ids_unambiguous),
        check_chain_coverage_gate(subject, chains_covered=chains_covered,
                                  empty_table_claimed_full=empty_table_claimed_full),
        check_task_completion_verdict(subject, changed_completes_fewer=changed_completes_fewer),
        check_flipped_tasks_reviewed(subject, flipped_present=flipped_present,
                                     flipped_reviewed=flipped_reviewed),
        check_multi_rep(subject, reps_per_task=reps_per_task),
    ]
    for s in steps:
        if s["mei_code"] in (_A["invalid"][0], _A["empty_as_full"][0], _A["chain_gap"][0],
                              _A["completion_regressed"][0], _A["flipped_unreviewed"][0],
                              _A["single_rep"][0], _A["bad_grade"][0], _A["ambiguous_id"][0]):
            return {"subject": subject, "ok": False, "blocked_at": s["mei_code"],
                    "blocked_msg": _A[[k for k, v in _A.items() if v[0] == s["mei_code"]][0]][1],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def _finite_number(v) -> bool:
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    import math
    return math.isfinite(v)


def evaluate_migration(baseline_rows, changed_rows, *, production_chains,
                       eval_task_agents, reps_per_task=2, exclude=("router", "main")) -> dict:
    """纯函数执行器：从两轮 eval 行 + 生产链 + 任务覆盖 agent 集合，算出 MEI 五维所需事实。

    - baseline_rows/changed_rows: [{task, grade:number, ok:bool}, ...]（ok=完成任务）
    - production_chains: [set/list of agent names, ...]（每条生产 trace 的 agent 集，已去重）
    - eval_task_agents: {task: set/list of agent names}（baseline run 记录的任务调用 agent）
    不改入参；空链表不得读作全覆盖；非有限 grade / 报告同形 task id 一律 valid=False。
    """
    if not isinstance(baseline_rows, list) or not isinstance(changed_rows, list):
        return {"valid": False, "reason": "rows_not_list", **_boundary_fields()}
    if not isinstance(production_chains, (list, tuple)) or not isinstance(eval_task_agents, dict):
        return {"valid": False, "reason": "chains_or_tasks_bad", **_boundary_fields()}
    if not isinstance(reps_per_task, int) or isinstance(reps_per_task, bool) or reps_per_task < 1:
        return {"valid": False, "reason": "bad_reps", **_boundary_fields()}
    ex = set(exclude)
    # grade 有限数字 + task id 报告同形（简单归一：小写+去空白）
    seen_norm = {}
    for row in list(baseline_rows) + list(changed_rows):
        if not isinstance(row, dict):
            return {"valid": False, "reason": "row_not_dict", **_boundary_fields()}
        if not _finite_number(row.get("grade")):
            return {"valid": False, "reason": "non_finite_grade", **_boundary_fields()}
        task = row.get("task")
        if not isinstance(task, str) or not task.strip():
            return {"valid": False, "reason": "bad_task", **_boundary_fields()}
        norm = "".join(task.lower().split())
        if norm in seen_norm and seen_norm[norm] != task:
            return {"valid": False, "reason": "ambiguous_task_id", **_boundary_fields()}
        seen_norm[norm] = task
    # 空链表：不得读作全覆盖
    norm_chains = []
    for ch in production_chains:
        if not isinstance(ch, (list, tuple, set, frozenset)):
            return {"valid": False, "reason": "chain_not_iterable", **_boundary_fields()}
        s = frozenset(str(a) for a in ch) - ex
        if s:
            norm_chains.append(s)
    if not norm_chains:
        return {"valid": False, "reason": "empty_chain_table_not_full", **_boundary_fields()}
    # 任务覆盖：任务调用 agent 集 ⊇ 链集
    task_agents = {}
    for t, agents in eval_task_agents.items():
        if not isinstance(t, str) or not isinstance(agents, (list, tuple, set, frozenset)):
            return {"valid": False, "reason": "bad_task_agents", **_boundary_fields()}
        task_agents[t] = frozenset(str(a) for a in agents) - ex
    uncovered = []
    for ch in norm_chains:
        covering = [t for t, ag in task_agents.items() if ch <= ag]
        if not covering:
            uncovered.append(ch)
    chains_covered = not uncovered

    # 完成数：按 task 聚合，某 task 的全部 rep ok=True 才算该 task 完成
    def _done(rows):
        by = {}
        for r in rows:
            by.setdefault(r["task"], []).append(r.get("ok") is True)
        return {t: all(oks) for t, oks in by.items()}

    base_done = _done(baseline_rows)
    changed_done = _done(changed_rows)
    base_completed = sum(1 for v in base_done.values() if v)
    changed_completed = sum(1 for v in changed_done.values() if v)
    changed_fewer = changed_completed < base_completed
    # 翻转 task：基线完成但变更后未完成
    flipped = sorted(t for t, done in base_done.items() if done and not changed_done.get(t, False))
    return {
        "valid": True,
        "chains": len(norm_chains),
        "uncovered_chains": len(uncovered),
        "chains_covered": chains_covered,
        "baseline_completed": base_completed,
        "changed_completed": changed_completed,
        "changed_completes_fewer": changed_fewer,
        "flipped_tasks": flipped,
        "flipped_present": bool(flipped),
        "reps_per_task": reps_per_task,
        "multi_rep": reps_per_task >= 2,
        **_boundary_fields(),
    }


def _no_mutate_probe() -> bool:
    bc = [{"task": "t1", "grade": 1, "ok": True}]
    ec = [{"task": "t1", "grade": 1, "ok": True}]
    evaluate_migration(bc, ec, production_chains=[{"orders"}],
                       eval_task_agents={"t1": ["orders"]})
    return bc[0]["grade"] == 1 and ec[0]["grade"] == 1


def selfcheck() -> dict:
    det = {
        "bool_guard": check_chain_coverage_gate("c1a", chains_covered=1)["mei_code"] == _A["invalid"][0],
        "empty_guard": check_chain_coverage_gate("c1b", empty_table_claimed_full=1)["mei_code"] == _A["invalid"][0],
        "chain_gap_detected": check_chain_coverage_gate("c1c", chains_covered=False)["mei_code"] == _A["chain_gap"][0],
        "empty_as_full_detected": check_chain_coverage_gate("c1d", empty_table_claimed_full=True)["mei_code"] == _A["empty_as_full"][0],
        "chain_ok": check_chain_coverage_gate("c1e")["mei_code"] == _A["chain_covered"][0],
        "completion_regress_detected": check_task_completion_verdict("c2a", changed_completes_fewer=True)["mei_code"] == _A["completion_regressed"][0],
        "completion_hold": check_task_completion_verdict("c2b")["mei_code"] == _A["completion_holds"][0],
        "completion_bool_guard": check_task_completion_verdict("c2c", changed_completes_fewer=1)["mei_code"] == _A["invalid"][0],
        "flipped_unreviewed_detected": check_flipped_tasks_reviewed("c3a", flipped_present=True, flipped_reviewed=False)["mei_code"] == _A["flipped_unreviewed"][0],
        "flipped_same_ok": check_flipped_tasks_reviewed("c3b", flipped_present=True, flipped_reviewed=True)["mei_code"] == _A["flipped_reviewed"][0],
        "flip_bool_guard": check_flipped_tasks_reviewed("c3c", flipped_present="yes")["mei_code"] == _A["invalid"][0],
        "single_rep_detected": check_multi_rep("c4a", reps_per_task=1)["mei_code"] == _A["single_rep"][0],
        "multi_rep_ok": check_multi_rep("c4b", reps_per_task=3)["mei_code"] == _A["multi_rep"][0],
        "rep_bool_guard": check_multi_rep("c4c", reps_per_task=True)["mei_code"] == _A["invalid"][0],
        "rep_str_guard": check_multi_rep("c4d", reps_per_task="2")["mei_code"] == _A["invalid"][0],
        "bad_grade_guard": check_honest_input_guard("c5a", grade_finite=False)["mei_code"] == _A["bad_grade"][0],
        "ambiguous_id_guard": check_honest_input_guard("c5b", ids_unambiguous=False)["mei_code"] == _A["ambiguous_id"][0],
        "audit_chain_gap_first": audit("a1", chains_covered=False, changed_completes_fewer=True)["blocked_at"] == _A["chain_gap"][0],
        "audit_bad_grade_first": audit("a2", grade_finite=False, chains_covered=False)["blocked_at"] == _A["bad_grade"][0],
        "audit_empty_first": audit("a3", empty_table_claimed_full=True, chains_covered=False)["blocked_at"] == _A["empty_as_full"][0],
        "audit_completion_regressed": audit("a4", changed_completes_fewer=True)["ok"] is False,
        "audit_flipped_unreviewed": audit("a5", flipped_present=True, flipped_reviewed=False)["ok"] is False,
        "audit_single_rep": audit("a6", reps_per_task=1)["ok"] is False,
        "audit_clean": audit("a7")["ok"] is True,
        "exec_clean": evaluate_migration(
            [{"task": "t1", "grade": 1, "ok": True}],
            [{"task": "t1", "grade": 1, "ok": True}],
            production_chains=[{"orders", "shipping"}],
            eval_task_agents={"t1": ["orders", "shipping"]},
        )["valid"] is True,
        "exec_empty_chain": evaluate_migration([], [], production_chains=[], eval_task_agents={})["reason"] == "empty_chain_table_not_full",
        "exec_non_finite_grade": evaluate_migration(
            [{"task": "t1", "grade": float("nan"), "ok": True}],
            [], production_chains=[{"orders"}], eval_task_agents={},
        )["reason"] == "non_finite_grade",
        "exec_ambiguous_id": evaluate_migration(
            [{"task": "t 1", "grade": 1, "ok": True}, {"task": "t1", "grade": 1, "ok": True}],
            [], production_chains=[{"orders"}], eval_task_agents={},
        )["reason"] == "ambiguous_task_id",
        "exec_chain_gap": evaluate_migration(
            [{"task": "t1", "grade": 1, "ok": True}],
            [{"task": "t1", "grade": 1, "ok": True}],
            production_chains=[{"orders", "shipping"}],
            eval_task_agents={"t1": ["orders"]},
        )["chains_covered"] is False,
        "exec_completion_regressed": evaluate_migration(
            [{"task": "t1", "grade": 1, "ok": True}, {"task": "t2", "grade": 1, "ok": True}],
            [{"task": "t1", "grade": 1, "ok": True}, {"task": "t2", "grade": 0, "ok": False}],
            production_chains=[{"orders"}], eval_task_agents={"t1": ["orders"], "t2": ["orders"]},
        )["changed_completes_fewer"] is True,
        "exec_flipped": evaluate_migration(
            [{"task": "t1", "grade": 1, "ok": True}],
            [{"task": "t1", "grade": 0, "ok": False}],
            production_chains=[{"orders"}], eval_task_agents={"t1": ["orders"]},
        )["flipped_tasks"] == ["t1"],
        "exec_no_mutate": _no_mutate_probe(),
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "MEI_PROBE_SCORED" if ok else "MEI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "chain_gap": audit("live_c1", chains_covered=False)["ok"] is False,
        "empty_as_full": audit("live_c2", empty_table_claimed_full=True)["ok"] is False,
        "completion_regressed": audit("live_c3", changed_completes_fewer=True)["ok"] is False,
        "flipped_unreviewed": audit("live_c4", flipped_present=True, flipped_reviewed=False)["ok"] is False,
        "single_rep": audit("live_c5", reps_per_task=1)["ok"] is False,
        "exec_non_finite": evaluate_migration(
            [{"task": "t1", "grade": "x", "ok": True}], [],
            production_chains=[{"orders"}], eval_task_agents={})["reason"] == "non_finite_grade",
    }
    ok = clean and all(shots.values())
    return {"flag": "MEI_LIVE_GREEN" if ok else "MEI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
