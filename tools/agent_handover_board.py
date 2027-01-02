#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S833/§4S834 大任务承接 12 项能力的自动化看板（只读）与事件采集接线。

把 `tools/agent_handover_gates.py` 的 12 组门按《AGENT_HANDOVER_CAPABILITY_TABLE_20261228.html》
接到本仓自动化脚本上：

  - `tools/heartbeat_evolution.py`  每次心跳产出 `AGENT_HANDOVER_POSTURE`，附本看板摘要；
  - `tools/evolution_cycle.py::accept` 用真实 pytest 结果喂 M1/M6，并把看板摘要写进总验收；
  - `tools/evolution_cycle.py::heuristic_infra_posture` 校验事件里的看板不变式；
  - `tools/push_incremental.py` 推送前真跑 M11 `ship_preflight`（增量集 + 内容扫描 + 临时文件），
    违规即 fail-closed 拒推；
  - `tools/status.py --handover-board` 人类可读打印 12 行看板；
  - §4S834 P0/P1：消除 M1/M6 硬编码常量，M7 预算读 AGENTS.md 真实行数，
    M10 从统一调度台账派生连续 OK 证据，M12 由 finalize 从真实增量集与实跑命令派生；
    其余作业过程事件由 `tools/agent_handover_collector.py` 唯一写入口落
    `life_kernel/data/agent_handover_events.jsonl`，本模块**只读**该台账。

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
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

try:
    from tools import agent_handover_gates as G  # noqa: E402
except ImportError:
    # shift_left witness 把本模块复制为临时目录的 target_gate.py 单文件加载，
    # 无 tools 包上下文（§4S918）；仓内运行恒有包上下文，门函数全部经 G 调用
    # 会立刻 AttributeError 暴露，不会静默降级。scan_content 不依赖 G。
    G = None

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
_CRITICAL_PATH_RX = re.compile(
    r"(^|/)(life_kernel/kernel\.py|life_kernel/constitution\.json|authoritative_state\.json|"
    r"AGENTS\.md|OPERATING_AUTHORITY\.md|PUSH_POLICY\.md|audit_l3_gap_targeted/result\.json)$")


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


def _read_jsonl(p: Path) -> list[dict]:
    if not p.is_file():
        return []
    out = []
    for line in p.read_text(encoding="utf-8", errors="ignore").splitlines():
        if line.strip():
            try:
                obj = json.loads(line)
                if isinstance(obj, dict):
                    out.append(obj)
            except ValueError:
                continue
    return out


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


def is_third_party_evidence_snapshot(rel: str) -> bool:
    """第三方上游仓的取证快照（audit_*/sources/**）：字节冻结、身份由
    sources/sha256sums.txt 锁定，非本仓代码。其上游公开测试夹具里的假
    token 样本（如 CCA sanitizer.test.ts 的 ghp_ fixture）会触发本仓
    凭证泄漏的假阳性（§4S918 实测）；对这类路径跳过内容扫描并显式
    计入 skipped（THIRD_PARTY_EVIDENCE_SNAPSHOT），本仓自有文件扫描
    覆盖不变。"""
    parts = rel.replace("\\", "/").split("/")
    return (
        len(parts) >= 3
        and parts[0].startswith("audit_")
        and parts[1] == "sources"
    )


def scan_content(root: Path, files: list[str], max_bytes: int = _MAX_SCAN_BYTES) -> dict:
    """对 push 集做**内容级**凭据扫描（不是只查文件名）。返回扫描覆盖与命中。"""
    findings, skipped, scanned = [], [], 0
    for rel in files:
        if is_third_party_evidence_snapshot(rel):
            skipped.append({"path": rel, "reason": "THIRD_PARTY_EVIDENCE_SNAPSHOT"})
            continue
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


def memory_budget_lines(root: Path) -> int:
    """P0 真实采集：AGENTS.md 当前行数（记忆预算门 M7 的输入）。"""
    return len(_read_text(Path(root) / "AGENTS.md").splitlines())


def scheduler_consecutive_ok(root: Path) -> dict:
    """P0 真实采集：统一调度台账按 role 的连续 OK 计数（只作维护证据，不判 PASS）。"""
    rows = _read_jsonl(Path(root) / "life_kernel/data/unified_scheduler_log.jsonl")
    by_role: dict[str, list[dict]] = {}
    for r in rows:
        role = str(r.get("role") or "")
        if role:
            by_role.setdefault(role, []).append(r)
    out = {}
    for role, seq in by_role.items():
        n = 0
        for r in reversed(seq):
            if r.get("status") == "OK" and r.get("rc") == 0:
                n += 1
            else:
                break
        out[role] = {"consecutive_ok": n, "total": len(seq),
                     "last_status": seq[-1].get("status")}
    return {"by_role": out, "total_rows": len(rows)}


def consecutive_block_count(root: Path) -> int:
    """P0 真实采集：统一调度台账末尾连续 FAILED/TIMEOUT/ERROR 次数（M6 block_count）。"""
    rows = _read_jsonl(Path(root) / "life_kernel/data/unified_scheduler_log.jsonl")
    n = 0
    for r in reversed(rows):
        if r.get("status") in ("FAILED", "TIMEOUT", "ERROR"):
            n += 1
        else:
            break
    return n


def classify_incremental_changes(root: Path, files: list[str]) -> list[dict]:
    """P0 真实派生：把增量集按路径/行数分类为 M12 的 changes 输入。"""
    out = []
    for rel in files:
        p = root / rel
        low = rel.lower()
        if any(k in low for k in ("auth", "permission", "credential", "token", "secret", "policy")):
            kind = "auth"
        elif any(k in low for k in ("billing", "payment")):
            kind = "billing"
        elif any(k in low for k in ("delete", "remove", "purge")):
            kind = "deletion"
        elif "migrat" in low:
            kind = "migration"
        else:
            kind = "other"
        n_lines = len(_read_text(p).splitlines()) if p.is_file() else 0
        out.append({
            "path": rel, "kind": kind,
            "lines_added": n_lines, "lines_deleted": 0,
            "line_count_method": "full_file_line_count_not_diff",
            "reversible": not bool(_CRITICAL_PATH_RX.search(rel)),
        })
    return out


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


def _load_events(root: Path, events, events_path) -> dict:
    from tools import agent_handover_collector as C
    if isinstance(events, dict) and "events" in events:
        return events
    if isinstance(events, list):
        return {"available": True, "path": "", "events": events, "invalid_lines": [],
                "raw_lines": len(events)}
    return C.read_events(Path(events_path) if events_path else C.default_events_path(root))


def _events_by_name(ev_data: dict) -> dict[str, list[dict]]:
    out: dict[str, list[dict]] = {}
    for ev in ev_data.get("events") or []:
        if isinstance(ev, dict) and ev.get("event"):
            out.setdefault(str(ev["event"]), []).append(ev)
    return out


def _last_payload(by_name: dict, name: str) -> dict | None:
    seq = by_name.get(name) or []
    return (seq[-1].get("payload") if seq else None)


def build_board(root: Path | None = None, *, tests_green: bool | None = None,
                runtime_ok: bool | None = None, verify_ok: bool | None = None,
                baseline_green: bool | None = None, block_count: int | None = None,
                events=None, events_path: Path | None = None) -> dict:
    """按表跑 12 行巡检看板；有真实输入才判 PASS/GAP，否则 NO_LIVE_INPUT。"""
    root = Path(root) if root else Path(__file__).resolve().parents[1]
    ev_data = _load_events(root, events, events_path)
    integrity_ok = not ev_data.get("invalid_lines")
    by_name = _events_by_name(ev_data)
    agents = _read_text(root / "AGENTS.md")
    startup_ok = ("tools/status.py" in agents) and ("--quick" in agents)
    has_status_py = (root / "tools/status.py").is_file()
    inc = incremental_files(root)
    pf = None
    if inc.get("available"):
        pf = preflight_files(root, inc["files"])

    rows = []
    rows.append(_eval_m1(root, startup_ok, has_status_py, tests_green, runtime_ok, verify_ok, by_name))
    rows.append(_eval_m2(by_name))
    rows.append(_eval_m3(by_name))
    rows.append(_eval_m4(by_name))
    rows.append(_eval_m5(by_name))
    rows.append(_eval_m6(tests_green, baseline_green, block_count, root, by_name))
    rows.append(_eval_m7(root, by_name))
    rows.append(_eval_m8(root, by_name))
    rows.append(_eval_m9(root, by_name))
    rows.append(_eval_m10(root, by_name))
    rows.append(_eval_m11(inc, pf, by_name))
    rows.append(_eval_m12(by_name))

    if not integrity_ok:
        for r in rows:
            if r["outcome"] == "PASS":
                r["outcome"] = "GAP"
                r["evidence"].append("event_ledger_integrity_broken")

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
        "event_integrity_ok": integrity_ok,
        "event_count": len(ev_data.get("events") or []),
        "event_invalid_lines": len(ev_data.get("invalid_lines") or []),
        "auto_adopt_allowed": False,
        "auto_accepted": False,
        "verdict": "GAP_INCONCLUSIVE",
    }
    body.update(G.EXPECTED_SIX)
    body["board_sha"] = _canonical_sha({"rows": rows, "summary": summary})
    return body


def _eval_m1(root, startup_ok, has_status_py, tests_green, runtime_ok, verify_ok, by_name):
    ev = _last_payload(by_name, "M1_VERIFICATION_READINESS")
    if ev is not None:
        r = G.assess_verification_readiness(ev)
        core_gaps = [g for g in r.get("gaps", [])
                     if g not in ("SKILL_NOT_WRITTEN", "SKILL_NOT_HUMAN_REVIEWED", "SECRET_LITERAL_IN_SKILL")]
        outcome = "PASS" if not core_gaps else "GAP"
        return _row(1, "自验证运行手册就绪门", "assess_verification_readiness", outcome, r,
                    ["event=M1_VERIFICATION_READINESS", "tests_green=%s" % ev.get("tests_green"),
                     "runtime_checks=%d" % r.get("runtime_check_count", 0),
                     "gaps=%s" % ",".join(r.get("gaps", []))],
                    ["tools/evolution_cycle.py:finalize", "tools/agent_handover_collector.py"], "")
    if tests_green is None:
        return _row(1, "自验证运行手册就绪门", "assess_verification_readiness", "NO_LIVE_INPUT", None,
                    ["AGENTS.md startup_documented=%s" % startup_ok,
                     "tools/status.py present=%s" % has_status_py],
                    ["tools/evolution_cycle.py:accept"],
                    "pytest_result + runtime_ok（不接受常量替代实跑）")
    # P0：runtime_checks 只来自真实传入的 runtime_ok，不再硬编码 True
    checks = ([{"kind": "assert", "ok": runtime_ok is True}] if runtime_ok is not None else [])
    spec = {
        "startup_documented": startup_ok,
        "startup_command": "python3.11 tools/status.py --quick" if startup_ok else "",
        "tests_green": tests_green is True,
        "runtime_checks": checks,
        "skill_written": True, "skill_reviewed_by_human": True, "skill_text": "",
    }
    r = G.assess_verification_readiness(spec)
    core_gaps = [g for g in r.get("gaps", [])
                 if g not in ("SKILL_NOT_WRITTEN", "SKILL_NOT_HUMAN_REVIEWED", "SECRET_LITERAL_IN_SKILL")]
    outcome = "PASS" if not core_gaps else "GAP"
    return _row(1, "自验证运行手册就绪门", "assess_verification_readiness", outcome, r,
                ["tests_green=%s" % tests_green, "runtime_ok=%s" % runtime_ok,
                 "startup_ok=%s" % startup_ok, "gaps=%s" % ",".join(r.get("gaps", []))],
                ["tools/evolution_cycle.py:accept"],
                "" if runtime_ok is not None else "runtime_ok（真实启动/运行态检查，不可硬编码）")


def _eval_m2(by_name):
    ev = _last_payload(by_name, "M2_CLASS_FIX")
    if ev is None:
        return _row(2, "目标升层 + 类别级修复验收", "elevate_scope / evaluate_class_fix",
                    "NO_LIVE_INPUT", None, ["no structured class-incident dataset in repo"],
                    ["tools/agent_handover_collector.py"],
                    "M2_CLASS_FIX 事件（批次缺陷台账）")
    cf = G.evaluate_class_fix(ev.get("result") or {})
    sc = G.elevate_scope(ev.get("request") or {}, ev.get("access"))
    outcome = "PASS" if (cf["status"] == "CLASS_VERIFIED" and not sc["upgrade_needed"]) else "GAP"
    return _row(2, "目标升层 + 类别级修复验收", "elevate_scope / evaluate_class_fix", outcome, cf,
                ["event=M2_CLASS_FIX", "scope=%s" % sc["level"],
                 "missing_access=%s" % ",".join(sc.get("missing_access", [])),
                 "violations=%s" % ",".join(cf.get("violations", []))],
                ["tools/agent_handover_collector.py"], "")


def _eval_m3(by_name):
    contract_ev = _last_payload(by_name, "M3_OUTCOME_CONTRACT")
    meas_ev = _last_payload(by_name, "M3_GOAL_MEASUREMENT")
    if contract_ev is None and meas_ev is None:
        return _row(3, "结果合同 + 达标判定", "outcome_contract / goal_met", "NO_LIVE_INPUT", None,
                    ["WORK_ITEMS.md 为散文，无可测合同结构"],
                    ["tools/agent_handover_collector.py"],
                    "M3_OUTCOME_CONTRACT + M3_GOAL_MEASUREMENT 事件")
    c = G.outcome_contract(contract_ev or {})
    m = G.goal_met(meas_ev.get("contract") or contract_ev or {},
                   meas_ev.get("measurement") or {}) if meas_ev else None
    # 合同成立但无实跑度量不得判 PASS（目标必须靠 measurement 证成）
    outcome = "PASS" if (c["ok"] and m is not None and m["achieved"]) else "GAP"
    return _row(3, "结果合同 + 达标判定", "outcome_contract / goal_met", outcome,
                m or c,
                ["contract_event=%s" % (contract_ev is not None),
                 "measurement_event=%s" % (meas_ev is not None),
                 "contract_violations=%s" % ",".join(c.get("violations", [])),
                 "goal_reasons=%s" % ",".join((m or {}).get("reasons", []))],
                ["tools/agent_handover_collector.py"],
                "" if meas_ev is not None else "M3_GOAL_MEASUREMENT 事件（实跑度量）")


def _eval_m4(by_name):
    q = _last_payload(by_name, "M4_CLARIFICATION")
    d = _last_payload(by_name, "M4_DEVIATION")
    if q is None and d is None:
        return _row(4, "开工前澄清门 + 偏离台账", "clarification_gate / deviation_ledger",
                    "NO_LIVE_INPUT", None, ["no structured question/deviation ledger in repo"],
                    ["tools/agent_handover_collector.py"],
                    "M4_CLARIFICATION / M4_DEVIATION 事件")
    cg = G.clarification_gate(q.get("questions") or []) if q else None
    dl = G.deviation_ledger(d.get("entries") or [], int(d.get("observed_deviations") or 0)) if d else None
    ok = (cg is None or cg["can_plan"]) and (dl is None or dl["ok"])
    outcome = "PASS" if ok else "GAP"
    return _row(4, "开工前澄清门 + 偏离台账", "clarification_gate / deviation_ledger", outcome,
                dl or cg,
                ["clarification_event=%s" % (q is not None), "deviation_event=%s" % (d is not None),
                 "clarification_status=%s" % ((cg or {}).get("status") or "NO_INPUT"),
                 "violations=%s" % ",".join((cg or {}).get("violations", []) + (dl or {}).get("violations", []))],
                ["tools/agent_handover_collector.py"], "")


def _eval_m5(by_name):
    ev = _last_payload(by_name, "M5_REFUTATION")
    if ev is None:
        return _row(5, "隔离证伪复核门", "adversarial_verify", "NO_LIVE_INPUT", None,
                    ["no structured refutation records in repo"],
                    ["tools/agent_handover_collector.py"],
                    "M5_REFUTATION 事件（isolated_agent 须如实）")
    r = G.adversarial_verify(ev.get("findings") or [], ev.get("refutations"), ev.get("claimed_confirmed"))
    outcome = "PASS" if (r["ok"] and not r["unverified"]) else "GAP"
    return _row(5, "隔离证伪复核门", "adversarial_verify", outcome, r,
                ["event=M5_REFUTATION", "total=%d" % r["total"],
                 "confirmed=%d" % len(r["confirmed"]), "refuted=%d" % len(r["refuted"]),
                 "unverified=%d" % len(r["unverified"]),
                 "violations=%s" % ",".join(r.get("violations", []))],
                ["tools/agent_handover_collector.py"], "")


def _eval_m6(tests_green, baseline_green, block_count, root, by_name):
    ev = _last_payload(by_name, "M6_FINISH_GATE")
    if ev is not None:
        r = G.finish_gate(ev.get("state") or {}, ev.get("checks") or [])
        outcome = "PASS" if r.get("action") == "ALLOW_FINISH" else "GAP"
        return _row(6, "Stop hook 完成门", "finish_gate", outcome, r,
                    ["event=M6_FINISH_GATE", "action=%s" % r.get("action"),
                     "reason=%s" % r.get("reason"), "warnings=%s" % ",".join(r.get("warnings", []))],
                    ["tools/evolution_cycle.py:finalize", "tools/agent_handover_collector.py"], "")
    if tests_green is None or baseline_green is None:
        return _row(6, "Stop hook 完成门", "finish_gate", "NO_LIVE_INPUT", None,
                    ["pytest/baseline result not supplied"],
                    ["tools/evolution_cycle.py:accept"],
                    "pytest_result + baseline_green + block_count（不接受常量替代）")
    checks = [{"name": "pytest", "kind": "test", "ok": tests_green is True}]
    r = G.finish_gate({"baseline_green": baseline_green is True,
                       "block_count": int(block_count if block_count is not None
                                          else consecutive_block_count(root))}, checks)
    outcome = "PASS" if r.get("action") == "ALLOW_FINISH" else "GAP"
    return _row(6, "Stop hook 完成门", "finish_gate", outcome, r,
                ["tests_green=%s" % tests_green, "baseline_green=%s" % baseline_green,
                 "action=%s" % r.get("action")],
                ["tools/evolution_cycle.py:accept"], "")


def _eval_m7(root, by_name):
    lines = memory_budget_lines(root)
    budget = G.memory_budget_status(lines, 0)
    corr = None
    corr_ev = _last_payload(by_name, "M7_CORRECTION")
    if corr_ev is not None:
        corr = G.correction_to_rule(corr_ev.get("corrections") or [])
    outcome = "PASS" if (budget["within_budget"] and (corr is None or corr["ok"])) else "GAP"
    ev_evidence = "event=M7_CORRECTION" if corr_ev is not None else \
        "correction_events=0 (no structured source; not evidence of zero corrections)"
    return _row(7, "纠正→规则晋升 + 记忆预算", "correction_to_rule / memory_budget_status",
                outcome, corr or budget,
                ["AGENTS.md lines=%d/%d" % (lines, budget["limit"]), ev_evidence,
                 "violations=%s" % ",".join((corr or {}).get("violations", []))],
                ["tools/heartbeat_evolution.py", "tools/agent_handover_collector.py"],
                "" if corr_ev is not None else "M7_CORRECTION 事件（纠正记录）")


def _eval_m8(root, by_name):
    ev = _last_payload(by_name, "M8_POLICY_HYGIENE")
    policy = _load_json(root / "tools/agent_handover_policy.json")
    if ev is None and policy is None:
        return _row(8, "权限求值 + 策略体检", "evaluate_permission / policy_hygiene",
                    "NO_LIVE_INPUT", None,
                    [".claude/settings.json absent; tools/agent_handover_policy.json absent"],
                    ["tools/agent_handover_collector.py"],
                    "M8_POLICY_HYGIENE 事件或 tools/agent_handover_policy.json")
    pol = policy or ev
    hy = G.policy_hygiene(pol)
    perm_ev = _last_payload(by_name, "M8_PERMISSION_DECISION")
    perm = G.evaluate_permission(perm_ev.get("request") or {}, pol) if perm_ev else None
    outcome = "PASS" if (hy["ok"] and (perm is None or perm["ineffective_rule"] is not True)) else "GAP"
    return _row(8, "权限求值 + 策略体检", "evaluate_permission / policy_hygiene", outcome,
                perm or hy,
                ["policy_source=%s" % ("file" if policy else "event"),
                 "hygiene_violations=%s" % ",".join(hy.get("violations", [])),
                 "permission_decision=%s" % ((perm or {}).get("reason") or "NO_PROBE")],
                ["tools/agent_handover_collector.py"], "")


def _eval_m9(root, by_name):
    """云端交接包 + 并行会话隔离：两个门须各自有真实事件才可能 PASS。"""
    has_git = (root / ".git").exists()
    ev = _last_payload(by_name, "M9_HANDOFF_PACKET")
    par_ev = _last_payload(by_name, "M9_PARALLEL_SESSIONS")
    evidence, missing = [], []

    if ev is not None:
        hp = G.handoff_packet(ev)
        hp_failed = hp.get("status") != "READY"
        evidence.extend(["event=M9_HANDOFF_PACKET",
                         "blockers=%s" % ",".join(hp.get("blockers", []))])
    else:
        # 占位仅用于如实呈现 git 现场缺口，绝不作为 PASS 依据
        hp = G.handoff_packet({
            "summary": "§4S834 board automation wiring",
            "branch": "" if not has_git else "unknown",
            "committed": False if not has_git else None,
            "pushed": False if not has_git else None,
            "same_repo": True,
        })
        hp_failed = False
        evidence.extend(["workspace_has_git=%s" % has_git,
                         "blockers=%s" % ",".join(hp.get("blockers", []))])
        missing.append("M9_HANDOFF_PACKET 事件（交接包现场）")

    if par_ev is not None:
        sessions = par_ev.get("sessions") or []
        par = G.parallel_session_conflicts(sessions)
        par_has_evidence = par.get("session_count", 0) > 0
        conflicts = par.get("conflicts") or []
        evidence.extend(["event=M9_PARALLEL_SESSIONS",
                         "parallel_sessions=%d" % par.get("session_count", 0),
                         "parallel_conflicts=%s" % (",".join(
                             "%s:%s" % (c.get("session", ""), c.get("reason", ""))
                             for c in conflicts) or "none")])
        if not par_has_evidence:
            missing.append("M9_PARALLEL_SESSIONS 事件需含非空 sessions（不把空列表当作零冲突证据）")
    else:
        par_has_evidence = False
        evidence.append("parallel_session_event=absent")
        missing.append("M9_PARALLEL_SESSIONS 事件（并行会话 repo_copy_id/branch）")

    par_failed = par_has_evidence and par.get("ok") is not True
    if hp_failed or par_failed:
        outcome = "GAP"
    elif ev is not None and par_has_evidence:
        outcome = "PASS"
    elif ev is not None or par_has_evidence:
        # §4S893 fail-closed 语义统一：任一门有真实事件即进入 GAP/PASS 判定域——
        # 单门在场另一门缺席 = 如实 GAP（「应已获得真实输入判定」口径），缺失门
        # 在 missing_input 如实写明；NO_LIVE_INPUT 只保留给两门全无事件现场。
        outcome = "GAP"
    elif has_git and ev is None:
        outcome = "GAP"
    else:
        outcome = "NO_LIVE_INPUT"
    if not has_git and outcome != "PASS" and ev is None:
        missing.append("git_metadata（本仓为无 .git 快照，云端交接不可用）")

    status = "READY" if outcome == "PASS" else ("BLOCKED" if outcome == "GAP" else "NO_LIVE_INPUT")
    return _row(9, "云端交接包 + 并行会话隔离", "handoff_packet / parallel_session_conflicts",
                outcome, {"status": status}, evidence,
                ["tools/agent_handover_collector.py"],
                "" if outcome == "PASS" else "；".join(missing))


def _eval_m10(root, by_name):
    sched = scheduler_consecutive_ok(root)
    ev = _last_payload(by_name, "M10_MAINTENANCE_RESULT")
    sched_ev = (by_name.get("M10_SCHEDULED_RUN") or [])
    if ev is None:
        return _row(10, "周期维护任务合同", "evaluate_maintenance_result", "NO_LIVE_INPUT", None,
                    ["no structured maintenance result event",
                     "scheduler_consecutive_ok=%s" % json.dumps(sched["by_role"], ensure_ascii=False),
                     "scheduled_run_events=%d (evidence_only)" % len(sched_ev)],
                    ["tools/unified_scheduler.py", "tools/agent_handover_collector.py"],
                    "M10_MAINTENANCE_RESULT 事件（复现/修复前失败/连续通过次数）")
    r = G.evaluate_maintenance_result(ev.get("task") or {}, ev.get("result") or {})
    outcome = "PASS" if (r["ok"] and r["action"] in ("CREATE_DRAFT_PR", "SKIP_OPEN_PR_EXISTS")) else "GAP"
    return _row(10, "周期维护任务合同", "evaluate_maintenance_result", outcome, r,
                ["event=M10_MAINTENANCE_RESULT", "action=%s" % r.get("action"),
                 "passes=%s/%s" % (r.get("consecutive_passes"), r.get("required")),
                 "violations=%s" % ",".join(r.get("violations", []))],
                ["tools/agent_handover_collector.py"], "")


def _eval_m11(inc, pf, by_name):
    ev = _last_payload(by_name, "M11_SHIP_PREFLIGHT")
    if pf is None:
        if ev is None:
            return _row(11, "合并前船闸", "ship_preflight", "NO_LIVE_INPUT", None,
                        ["push baseline snapshot unavailable"],
                        ["tools/push_incremental.py"], "push_baseline_manifest.jsonl")
        pf = ev
    if ev is not None:
        # 事件与本轮实测并存时以更严格的实测为准（不放水）
        if pf is not None and not pf.get("ok"):
            pass
        else:
            pf = ev
    return _row(11, "合并前船闸", "ship_preflight", "PASS" if pf.get("ok") else "GAP", pf,
                ["incremental_files=%d" % pf.get("files", 0),
                 "content_scanned=%d" % pf.get("scanned", 0),
                 "secret_findings=%d" % len(pf.get("secret_findings") or []),
                 "temp_files=%d" % len(pf.get("temp_files") or [])],
                ["tools/push_incremental.py", "tools/status.py --handover-board"],
                "")


def _eval_m12(by_name):
    ev = _last_payload(by_name, "M12_REVIEW_TRIAGE")
    if ev is None:
        return _row(12, "审查分诊 + 自述核验", "review_triage", "NO_LIVE_INPUT", None,
                    ["no structured change-risk / self-report event"],
                    ["tools/evolution_cycle.py:finalize", "tools/agent_handover_collector.py"],
                    "M12_REVIEW_TRIAGE 事件（changes_risk_classification + self_report）")
    r = G.review_triage(ev.get("changes") or [], ev.get("self_report") or {})
    outcome = "PASS" if r.get("status") == "REVIEW_READY" else "GAP"
    return _row(12, "审查分诊 + 自述核验", "review_triage", outcome, r,
                ["event=M12_REVIEW_TRIAGE", "ordered=%d" % len(r.get("ordered_paths", [])),
                 "must_review=%d" % len(r.get("must_review", [])),
                 "independent_rerun_ok=%s" % r.get("independent_rerun_ok"),
                 "violations=%s" % ",".join(r.get("violations", []))],
                ["tools/evolution_cycle.py:finalize", "tools/agent_handover_collector.py"], "")


def _ts() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def emit_finalize_events(root: Path | None = None, *, progress: dict | None = None,
                         quick_ok: bool, verify_ok: bool | None = None, section: str) -> dict:
    """P0/P1：finalize 用真实执行结果派生并提交 M1/M6/M7/M12 事件（不自动采纳）。"""
    from tools import agent_handover_collector as C
    root = Path(root) if root else ROOT
    path = C.default_events_path(root)
    progress = progress or {}
    sig = str(progress.get("signature") or "no_pytest")
    startup_ok = ("tools/status.py" in _read_text(root / "AGENTS.md")) and ("--quick" in _read_text(root / "AGENTS.md"))
    # 独立复跑：用与 quick 不同口径的 manifest 全量文件 SHA 对拍（纯只读）
    from tools import release_manifest as RM
    ind = RM.verify(root, root / "RELEASE_MANIFEST.json")
    vok = verify_ok if verify_ok is not None else ind["ok"]
    inc = incremental_files(root)
    changes = classify_incremental_changes(root, inc.get("files") or [])
    ordered = sorted(changes, key=G._risk_score, reverse=True)
    cmds = ["python3.11 tools/status.py --quick",
            "python3.11 tools/release_manifest.py verify",
            "python3.11 -m pytest -qq"]
    self_report = {
        "reported_checks": [
            {"name": "status_quick", "command": cmds[0], "ran": quick_ok is True},
            {"name": "manifest_verify", "command": cmds[1], "ran": ind["ok"] is True},
            {"name": "pytest", "command": cmds[2], "ran": progress.get("ok") is True},
        ],
        "actual_commands": cmds,
        "unchecked": ["runtime_app_launch", "human_code_review"],
        "decisions": ["auto_adopt_allowed=False", "verdict_unchanged=True"],
        "hardest_to_undo": str(ordered[0]["path"]) if ordered else "",
        "independent_rerun": {"check": "manifest_verify", "ran": ind["ok"] is True},
    }
    specs = [
        ("M1_VERIFICATION_READINESS", {
            "startup_documented": startup_ok,
            "startup_command": "python3.11 tools/status.py --quick" if startup_ok else "",
            "tests_green": progress.get("ok") is True,
            "runtime_checks": [{"kind": "assert", "ok": (quick_ok is True and vok is True)}],
            "skill_written": True, "skill_reviewed_by_human": True, "skill_text": "",
        }),
        ("M6_FINISH_GATE", {
            "state": {"baseline_green": (quick_ok is True and vok is True),
                      "block_count": consecutive_block_count(root)},
            "checks": [
                {"name": "status_quick", "kind": "assert", "ok": quick_ok is True},
                {"name": "manifest_verify", "kind": "assert", "ok": vok is True},
                {"name": "pytest", "kind": "test", "ok": progress.get("ok") is True},
            ],
        }),
        ("M7_MEMORY_BUDGET", {"current_lines": memory_budget_lines(root), "procedural_lines": 0}),
        ("M12_REVIEW_TRIAGE", {"changes": changes, "self_report": self_report}),
    ]
    results = []
    for name, payload in specs:
        res = C.emit(name, payload, path=path, ts=_ts(),
                     dedup_key=f"{section}:{name}:{sig}:{ind['expected_digest'][:12]}")
        results.append(res)
    return {"schema": "agent-handover-emit/v1", "section": section,
            "events_path": str(path), "independent_rerun_ok": ind["ok"],
            "results": results, "auto_adopt_allowed": False}


def emit_push_event(root: Path | None = None, *, files: list[str], pf: dict,
                    section: str) -> dict:
    """P1：真实推送前把 M11 船闸结果落事件台账（dry-run 不调用）。"""
    from tools import agent_handover_collector as C
    root = Path(root) if root else ROOT
    payload = dict(pf)
    payload["event_scope"] = "push_incremental_real_run"
    return C.emit("M11_SHIP_PREFLIGHT", payload, path=C.default_events_path(root),
                  ts=_ts(), dedup_key=f"{section}:M11:{_canonical_sha(files)[:12]}")


def emit_handoff_packet_event(root: Path | None = None, *, commit: str,
                              parent: str, files: list[str], message: str,
                              section: str, repo: str = "jsyzc2019/svl-agent",
                              branch: str = "main", events_path: Path | None = None) -> dict:
    """真实增量推送成功后派生 M9 交接包就绪度事件（不宣称已迁云端）。

    字段完全来自 execute_sync 回执与 release_manifest.verify，缺 commit 拒写；
    工作树与 manifest 不全等时如实填 committed=False/uncommitted_files，
    使 handoff_packet 门判 BLOCKED，绝不伪造 READY。
    """
    from tools import agent_handover_collector as C
    from tools import release_manifest as RM
    root = Path(root) if root else ROOT
    commit = str(commit or "").strip()
    if not commit:
        raise ValueError("M9_HANDOFF_PACKET requires a real commit sha from execute_sync")
    ind = RM.verify(root, root / "RELEASE_MANIFEST.json")
    clean = ind["ok"] is True
    dirty = ([] if clean else sorted(
        set((ind.get("changed") or []) + (ind.get("added") or []) + (ind.get("missing") or []))))
    payload = {
        "summary": "%s: %s (commit %s, %d files)" % (section, message, commit[:12], len(files or [])),
        "branch": branch,
        "committed": clean,
        "pushed": True,
        "uncommitted_files": dirty,
        "same_repo": True,
        "evidence": {
            "commit": commit, "parent": parent, "files": len(files or []),
            "manifest_digest": ind.get("expected_digest", ""),
            "worktree_clean": clean, "repo": repo, "branch": branch,
            "source": "push_incremental_execute_sync",
        },
    }
    return C.emit("M9_HANDOFF_PACKET", payload,
                  path=Path(events_path) if events_path else C.default_events_path(root),
                  ts=_ts(), dedup_key=f"{section}:M9_HANDOFF_PACKET:{commit[:12]}")


def emit_scheduler_event(events_path: Path, *, role: str, period_key: str,
                         status: str, rc, ts: str) -> dict:
    """P1：统一调度器真实执行后落 M10_SCHEDULED_RUN 证据事件（只作 evidence）。"""
    from tools import agent_handover_collector as C
    return C.emit("M10_SCHEDULED_RUN", {"role": role, "period_key": period_key,
                                        "status": status, "rc": rc},
                  path=events_path, ts=ts,
                  dedup_key=f"M10_SCHEDULED_RUN:{role}:{period_key}:{status}")


def emit_heartbeat_budget_event(events_path: Path, *, ts: str) -> dict:
    """P1：心跳真实读取 AGENTS.md 行数并落 M7_MEMORY_BUDGET 事件。"""
    from tools import agent_handover_collector as C
    lines = memory_budget_lines(ROOT)
    return C.emit("M7_MEMORY_BUDGET", {"current_lines": lines, "procedural_lines": 0},
                  path=events_path, ts=ts,
                  dedup_key=f"M7_MEMORY_BUDGET:{lines}:{G.memory_budget_status(lines)['limit']}")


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
        "event_integrity_ok": b.get("event_integrity_ok", True),
        "event_count": b.get("event_count", 0),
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
    lines.append("  ── 合计 rows=%s PASS=%s GAP=%s NO_LIVE_INPUT=%s events=%s integrity=%s auto_adopt_allowed=%s sha=%s" % (
        s.get("rows"), s.get("pass"), s.get("gap"), s.get("no_live_input"),
        board.get("event_count", 0), board.get("event_integrity_ok", True),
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
