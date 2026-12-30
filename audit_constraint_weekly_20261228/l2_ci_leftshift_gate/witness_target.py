"""L2 CI 左移门禁见证目标（修复臂）。legacy 臂由 witness_spec.revert_patch 还原。"""
import json


def check_record(rec, root=None, label="?"):
    problems = []
    wr = rec.get("witness") or {}
    # FIXED：强制 witness 红→绿（without_fix=failed / with_fix=passed）
    if wr.get("without_fix") != "failed" or wr.get("with_fix") != "passed":
        problems.append(f"{label}: witness_not_red_green={wr.get('without_fix')}/{wr.get('with_fix')}")
    run_ref = rec.get("witness_run")
    if run_ref and root:
        p = root / run_ref
        if p.exists():
            run = json.loads(p.read_text(encoding="utf-8"))
            if run.get("status") != "WITNESS_PROVEN":
                problems.append(f"{label}: witness_run_status={run.get('status')}")
    return problems
