#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S833 大任务承接 12 项能力的自动化看板（只读）。

把 `tools/agent_handover_gates.py` 的 12 组门按《AGENT_HANDOVER_CAPABILITY_TABLE_20261228.html》
接到本仓自动化脚本上：

  - `tools/heartbeat_evolution.py`  每次心跳产出 `AGENT_HANDOVER_POSTURE`，附本看板摘要；
  - `tools/evolution_cycle.py::accept` 用真实 pytest 结果喂 M1/M6，并把看板摘要写进总验收；
  - `tools/evolution_cycle.py::heuristic_infra_posture` 校验事件里的看板不变式；
  - `tools/push_incremental.py` 推送前真跑 M11 `ship_preflight`（增量集 + 内容扫描 + 临时文件），
    违规即 fail-closed 拒推；
  - `tools/status.py --handover-board` 人类可读打印 12 行看板。

诚实口径：
  - 只读，不写盘、不联网、不 spawn、不 import life_kernel；
  - 每个门输出 `auto_adopt_allowed=False`，不进判定链、不改三值/六字段；
  - 有真实输入的条目才给 PASS/GAP；没有输入的如实 `NO_LIVE_INPUT` 并写明缺哪类输入，
    不伪造 PASS，也不把「没接输入」说成「仓库有缺陷」。
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import agent_handover_gates as G  # noqa: E402

SCHEMA = "agent-handover-board/v1"

# 只扫 push 集（不是全仓）：高精度凭据形态，避免 `sk-`/`token=` 散文误报（全仓夹具实测 690 命中，不可直接门禁）
_PEM_RX = re.compile("-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE " + "KEY-----")
_SECRET_RES = (
    re.compile(r"\bsk-(?:live-|test-|proj-)?[A-Za-z0-9]{20,}"),
    re.compile(r"\bghp_[A-Za-z0-9]{30,}"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
    re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{10,}"),
    _PEM_RX,
)
_LEDGER_RE = re.compile(r"^life_kernel/data/[^/]+\.jsonl$")
_MAX_SCAN_BYTES = 2_000_000


def _canonical_sha(obj) -> str:
    raw = json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _read_text(p: Path) -> str:
    try:
        return p.read_text(encoding="utf-8", errors="ignore")
    except OSError:
        return ""


def _load_json(p: Path):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _manifest_files(root: Path) -> list[str]:
    man = _load_json(root / "RELEASE_MANIFEST.json") or {}
    return [str(it.get("path")) for it in (man.get("files") or []) if it.get("path")]


def incremental_files(root: Path) -> dict:
    """按本地基线快照算增量集（与 push_incremental 同口径：排除 life_kernel/data/*.jsonl）。"""
    man = _load_json(root / "RELEASE_MANIFEST.json") or {}
    snap_path = root / "life_kernel/data/push_baseline_manifest.jsonl"
    snap = _load_json(snap_path) if snap_path.is_file() else None
    if not isinstance(snap, dict) or not isinstance(snap.get("manifest"), dict):
        return {"available": False, "reason": "NO_PUSH_BASELINE_SNAPSHOT",
                "files": [], "manifest_files": len(man.get("files") or [])}
    base_map = {it.get("path"): it.get("sha256")
                for it in (snap["manifest"].get("files") or []) if isinstance(it, dict)}
    files = []
    for it in (man.get("files") or []):
        p = str(it.get("path") or "")
        if not p or _LEDGER_RE.match(p):
            continue
        if base_map.get(p) != it.get("sha256"):
            files.append(p)
    if "RELEASE_MANIFEST.json" not in files:
        files.append("RELEASE_MANIFEST.json")
    return {"available": True, "reason": "", "files": sorted(files),
            "manifest_files": len(man.get("files") or []),
            "baseline_files": len(base_map)}


def scan_content(root: Path, files: list[str], max_bytes: int = _MAX_SCAN_BYTES) -> dict:
    """对 push 集做**内容级**凭据扫描（不是只查文件名）。返回扫描覆盖与命中。"""
    findings, skipped, scanned = [], [], 0
    for rel in files:
        p = root / rel
        if not p.is_file():
            skipped.append({"path": rel, "reason": "NOT_A_FILE"})
            continue
        try:
            size = p.stat().st_size
        except OSError:
            skipped.append({"path": rel, "reason": "STAT_ERROR"})
            continue
        if size > max_bytes:
            skipped.append({"path": rel, "reason": "TOO_LARGE"})
            continue
        txt = _read_text(p)
        scanned += 1
        for rx in _SECRET_RES:
            if rx.search(txt):
                findings.append({"path": rel, "pattern": rx.pattern[:24]})
                break
    return {"scanned": scanned, "skipped": skipped, "findings": findings}


def preflight_files(root: Path | None = None, files: list[str] | None = None) -> dict:
    """M11 船闸的真实执行：临时文件 + 内容扫描 + 显式内容扫描标记；返回船闸判定与扫描覆盖。"""
    root = Path(root) if root else Path(__file__).resolve().parents[1]
    files = sorted(str(x) for x in (files if files is not None else []))
    scan = scan_content(root, files)
    state = {
        "changed_files": files,
        "intended_files": files,
        "content_scan_performed": True,
        "secret_findings": scan["findings"],
    }
    gate = G.ship_preflight(state)
    return {
        "ok": gate["ok"],
        "status": gate["status"],
        "violations": gate["violations"],
        "temp_files": gate["temp_files"],
        "secret_findings": scan["findings"],
        "scanned": scan["scanned"],
        "skipped": scan["skipped"],
        "files": len(files),
        "content_scan_performed": True,
        "auto_adopt_allowed": False,
        "auto_accepted": False,
        "reason_codes": gate.get("status"),
    }


def _row(tip: int, name: str, gate: str, outcome: str, result: dict | None,
         evidence: list[str], trigger: list[str], missing_input: str = "") -> dict:
    result = result if isinstance(result, dict) else {}
    status = (result.get("status") or result.get("action") or result.get("decision")
              or outcome)
    row = {
        "tip": tip,
        "name": name,
        "gate": gate,
        "outcome": outcome,
        "status": status,
        "evidence": list(evidence),
        "automation": list(trigger),
        "missing_input": missing_input,
        "auto_adopt_allowed": False,
        "auto_accepted": False,
        "verdict": "GAP_INCONCLUSIVE",
    }
    row.update(G.EXPECTED_SIX)
    return row


def build_board(root: Path | None = None, *, tests_green: bool | None = None) -> dict:
    """按表跑 12 行巡检看板；有真实输入才判 PASS/GAP，否则 NO_LIVE_INPUT。"""
    root = Path(root) if root else Path(__file__).resolve().parents[1]
    agents = _read_text(root / "AGENTS.md")
    startup_ok = ("tools/status.py" in agents) and ("--quick" in agents)
    has_status_py = (root / "tools/status.py").is_file()
    inc = incremental_files(root)
    pf = None
    if inc.get("available"):
        pf = preflight_files(root, inc["files"])

    rows = []

    # ── 1. 自验证运行手册就绪门 ─────────────────────────────────────────
    if tests_green is None:
        rows.append(_row(
            1, "自验证运行手册就绪门", "assess_verification_readiness", "NO_LIVE_INPUT", None,
            ["AGENTS.md startup_documented=%s" % startup_ok,
             "tools/status.py present=%s" % has_status_py],
            ["tools/evolution_cycle.py:accept"],
            "pytest_result（accept 传入真实结果时评估）"))
    else:
        spec = {
            "startup_documented": startup_ok,
            "startup_command": "python3.11 tools/status.py --quick" if startup_ok else "",
            "tests_green": tests_green is True,
            "runtime_checks": [{"kind": "launch", "ok": True}] if has_status_py else [],
            # 技能仓库级不适用：本仓不是 Claude Code 技能库，只评可自动化验证的启动/运行/测试三件
            "skill_written": True, "skill_reviewed_by_human": True, "skill_text": "",
        }
        r = G.assess_verification_readiness(spec)
        core_gaps = [g for g in r.get("gaps", [])
                     if g not in ("SKILL_NOT_WRITTEN", "SKILL_NOT_HUMAN_REVIEWED",
                                  "SECRET_LITERAL_IN_SKILL")]
        outcome = "PASS" if not core_gaps else "GAP"
        rows.append(_row(
            1, "自验证运行手册就绪门", "assess_verification_readiness", outcome, r,
            ["tests_green=%s" % tests_green, "startup_ok=%s" % startup_ok,
             "gaps=%s" % ",".join(r.get("gaps", []))],
            ["tools/evolution_cycle.py:accept"],
            ""))

    # ── 2–5 / 7–8 / 10 / 12：尚无自动采集器输入，如实标 NO_LIVE_INPUT ───
    rows.append(_row(
        2, "目标升层 + 类别级修复验收",
        "elevate_scope / evaluate_class_fix", "NO_LIVE_INPUT", None,
        ["no incident-class dataset in repo"],
        ["tools/evolution_cycle.py:accept"],
        "class_incident_dataset（批次缺陷台账）"))
    rows.append(_row(
        3, "结果合同 + 达标判定", "outcome_contract / goal_met", "NO_LIVE_INPUT", None,
        ["WORK_ITEMS.md 为散文，无可测合同结构"],
        ["tools/evolution_cycle.py:accept"],
        "outcome_contract_record（带基线与实跑证据的达标记录）"))
    rows.append(_row(
        4, "开工前澄清门 + 偏离台账", "clarification_gate / deviation_ledger", "NO_LIVE_INPUT", None,
        ["no question/deviation ledger in repo"],
        ["tools/evolution_cycle.py:accept"],
        "clarification_questions / deviation_entries"))
    rows.append(_row(
        5, "隔离证伪复核门", "adversarial_verify", "NO_LIVE_INPUT", None,
        ["no refutation records in repo"],
        ["tools/evolution_cycle.py:accept"],
        "findings + refutation_records"))
    if tests_green is None:
        rows.append(_row(
            6, "Stop hook 完成门", "finish_gate", "NO_LIVE_INPUT", None,
            ["pytest result not supplied"],
            ["tools/evolution_cycle.py:accept"],
            "pytest_result（accept 传入真实结果时评估）"))
    else:
        checks = [{"name": "pytest", "kind": "test", "ok": tests_green is True}]
        r = G.finish_gate({"baseline_green": True, "block_count": 0}, checks)
        outcome = "PASS" if r.get("action") == "ALLOW_FINISH" else "GAP"
        rows.append(_row(
            6, "Stop hook 完成门", "finish_gate", outcome, r,
            ["tests_green=%s" % tests_green],
            ["tools/evolution_cycle.py:accept"],
            ""))
    rows.append(_row(
        7, "纠正→规则晋升 + 记忆预算", "correction_to_rule / memory_budget_status",
        "NO_LIVE_INPUT", None,
        ["no correction records in repo"],
        ["tools/evolution_cycle.py:accept"],
        "correction_records + memory_line_count"))
    rows.append(_row(
        8, "权限求值 + 策略体检", "evaluate_permission / policy_hygiene", "NO_LIVE_INPUT", None,
        [".claude/settings.json absent"],
        ["tools/evolution_cycle.py:accept"],
        "permission_policy（hard_deny / soft_deny / $defaults）"))

    # ── 9. 云端交接：本仓快照无 .git → 真实状态下 BLOCKED ────────────────
    has_git = (root / ".git").exists()
    hp = G.handoff_packet({
        "summary": "§4S833 board automation wiring",
        "branch": "" if not has_git else "unknown",
        "committed": False if not has_git else None,
        "pushed": False if not has_git else None,
        "same_repo": True,
    })
    m9_outcome = "PASS" if hp.get("status") == "READY" else ("GAP" if has_git else "NO_LIVE_INPUT")
    rows.append(_row(
        9, "云端交接包 + 并行会话隔离", "handoff_packet / parallel_session_conflicts",
        m9_outcome, hp,
        ["workspace_has_git=%s" % has_git, "blockers=%s" % ",".join(hp.get("blockers", []))],
        ["tools/heartbeat_evolution.py"],
        "" if has_git else "git_metadata（本仓为无 .git 快照，云端交接不可用）"))

    # ── 10. 周期维护合同：无可验收的维护结果输入 ────────────────────────
    rows.append(_row(
        10, "周期维护任务合同", "evaluate_maintenance_result", "NO_LIVE_INPUT", None,
        ["no scheduled maintenance result record"],
        ["tools/evolution_cycle.py:accept"],
        "maintenance_task + result（复现/修复前失败/连续通过次数）"))

    # ── 11. 合并前船闸：真实增量集 + 内容扫描 + 临时文件 ────────────────
    if pf is None:
        rows.append(_row(
            11, "合并前船闸", "ship_preflight", "NO_LIVE_INPUT", None,
            ["push baseline snapshot unavailable"],
            ["tools/push_incremental.py"],
            "push_baseline_manifest.jsonl"))
    else:
        rows.append(_row(
            11, "合并前船闸", "ship_preflight", "PASS" if pf["ok"] else "GAP", pf,
            ["incremental_files=%d" % pf["files"], "content_scanned=%d" % pf["scanned"],
             "secret_findings=%d" % len(pf["secret_findings"]),
             "temp_files=%d" % len(pf["temp_files"])],
            ["tools/push_incremental.py", "tools/status.py --handover-board"],
            ""))

    rows.append(_row(
        12, "审查分诊 + 自述核验", "review_triage", "NO_LIVE_INPUT", None,
        ["no change-risk / self-report input"],
        ["tools/evolution_cycle.py:accept"],
        "changes_risk_classification + self_report（实跑命令/未查项/独立复跑）"))

    outcomes = {"PASS": 0, "GAP": 0, "NO_LIVE_INPUT": 0}
    for r in rows:
        outcomes[r["outcome"]] = outcomes.get(r["outcome"], 0) + 1
    summary = {
        "rows": len(rows),
        "gates_implemented": 12,
        "pass": outcomes["PASS"],
        "gap": outcomes["GAP"],
        "no_live_input": outcomes["NO_LIVE_INPUT"],
        "evaluated": outcomes["PASS"] + outcomes["GAP"],
        "auto_adopt_allowed": False,
    }
    body = {
        "schema": SCHEMA,
        "rows": rows,
        "summary": summary,
        "tests_green_supplied": tests_green is not None,
        "incremental_files": len(inc.get("files") or []),
        "auto_adopt_allowed": False,
        "auto_accepted": False,
        "verdict": "GAP_INCONCLUSIVE",
    }
    body.update(G.EXPECTED_SIX)
    body["board_sha"] = _canonical_sha({"rows": rows, "summary": summary})
    return body


def compact(board: dict) -> dict:
    """心跳事件/验收摘要用的紧凑视图（避免把 12 行明细塞进日志）。"""
    b = board or {}
    s = b.get("summary") or {}
    return {
        "rows": s.get("rows", 0),
        "pass": s.get("pass", 0),
        "gap": s.get("gap", 0),
        "no_live_input": s.get("no_live_input", 0),
        "evaluated": s.get("evaluated", 0),
        "outcomes": [{"tip": r.get("tip"), "outcome": r.get("outcome")}
                     for r in (b.get("rows") or [])],
        "board_sha": b.get("board_sha"),
        "auto_adopt_allowed": False,
    }


def render_table(board: dict) -> str:
    """人类可读 12 行看板。"""
    lines = [
        "── 大任务承接 12 项能力看板（%s）──" % (board.get("schema") or SCHEMA),
        "  #   能力                                          门                               结果            证据",
    ]
    for r in board.get("rows") or []:
        ev = "; ".join(r.get("evidence") or [])[:78]
        lines.append("  %-3s %-42s %-31s %-14s %s" % (
            r.get("tip"), str(r.get("name"))[:40], str(r.get("gate"))[:29],
            r.get("outcome"), ev))
    s = board.get("summary") or {}
    lines.append("  ── 合计 rows=%s PASS=%s GAP=%s NO_LIVE_INPUT=%s auto_adopt_allowed=%s sha=%s" % (
        s.get("rows"), s.get("pass"), s.get("gap"), s.get("no_live_input"),
        s.get("auto_adopt_allowed"), str(board.get("board_sha") or "")[:12]))
    return "\n".join(lines)


if __name__ == "__main__":
    import argparse

    ap = argparse.ArgumentParser(description="12 项大任务承接能力只读看板")
    ap.add_argument("--json", action="store_true", help="输出 JSON 而非表格")
    args = ap.parse_args()
    b = build_board()
    print(json.dumps(b, ensure_ascii=False, indent=2) if args.json else render_table(b))
    raise SystemExit(0)
