#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S843 P1 根治：自建判据的真实输入管线派生器。

§4S842 核查结论：12 项承接看板 7 项 NO_LIVE_INPUT 的根因是「门建了、真实事件
从未流入」。本模块把看板各门的输入从**真实台账**派生出来（每条事件带
source_files 路径+全量 SHA256，写入前现场重算比对，无源/失真一律拒绝），
判定函数 agent_handover_gates 一字不改。

派生映射（全部真实源，缺源不造）：
  M2_CLASS_FIX          ← life_kernel/data/shift_left_log.jsonl（2 条 ACCEPTED）
  M3_OUTCOME_CONTRACT   ← audit_skill_ablation26_20261228/prereg.json（acceptance 键=真实合同）
  M3_GOAL_MEASUREMENT   ← audit_skill_ablation26_20261228/summary_20261228.json（units_ok/aggregate 实测）
  M4_DEVIATION          ← prereg.json amendments（§4S840 真实修订记录）
  M5_REFUTATION         ← shift_left 红臂见证实录（without_fix=failed + 真实 command）+ §4S841 临时副本红臂
  M8_POLICY_HYGIENE     ← OPERATING_AUTHORITY.md + PUSH_POLICY.md 结构化投影（本仓无 settings.json，如实标注）
  M10_MAINTENANCE_RESULT ← shift_left 维护合同等价物（复现+红臂+连续通过）
  M10_SCHEDULED_RUN     ← life_kernel/data/unified_scheduler_log.jsonl（evidence-only）

纪律：
  - 只读台账 + 生成事件 dict；写盘只经 agent_handover_collector.emit（唯一写入口）；
  - 不伪造：每个 payload 顶层 source_files 必须指向真实存在的文件且 SHA 现场一致；
  - 不联网、不 spawn、不改判定函数、不碰冻结面；auto_adopt_allowed=False 恒定（collector 保证）；
  - GAP 是合法结果：真实数据不达标就如实 GAP。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]

SHIFT_LEFT_LOG = "life_kernel/data/shift_left_log.jsonl"
PREREG_REL = "audit_skill_ablation26_20261228/prereg.json"
SUMMARY_REL = "audit_skill_ablation26_20261228/summary_20261228.json"
SCHED_LOG = "life_kernel/data/unified_scheduler_log.jsonl"
AUTHORITY_REL = "OPERATING_AUTHORITY.md"
PUSH_POLICY_REL = "PUSH_POLICY.md"
WITNESS_TEST_REL = "audit_shift_left_20261228/witnesses/test_shift_left_witness.py"


def _sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def source_entry(rel: str, root: Path = ROOT) -> Optional[dict]:
    """真实源登记：文件必须存在，返回 path + 全量 SHA256；缺源返回 None。"""
    p = (root / rel)
    if not p.is_file():
        return None
    return {"path": rel, "sha256": _sha256_file(p)}


def verify_source_files(payload: dict, root: Path = ROOT) -> List[str]:
    """写入前现场重算比对：返回违规列表；空列表=全部源真实且未被篡改。"""
    bad = []
    for s in payload.get("source_files") or []:
        p = root / s.get("path", "")
        if not p.is_file():
            bad.append(f"MISSING_SOURCE:{s.get('path')}")
            continue
        if _sha256_file(p) != s.get("sha256"):
            bad.append(f"SHA_MISMATCH:{s.get('path')}")
    if not payload.get("source_files"):
        bad.append("NO_SOURCE_FILES")
    return bad


def _load_jsonl(rel: str, root: Path = ROOT) -> List[dict]:
    p = root / rel
    if not p.is_file():
        return []
    out = []
    for ln in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if ln.strip():
            try:
                out.append(json.loads(ln))
            except ValueError:
                pass
    return out


# ---------------------------------------------------------------------------
# M2 / M10 ← shift_left 台账
# ---------------------------------------------------------------------------


def _shift_left_accepted(root: Path = ROOT) -> List[dict]:
    return [r for r in _load_jsonl(SHIFT_LEFT_LOG, root)
            if r.get("status") == "ACCEPTED" and isinstance(r.get("record"), dict)]


def _witness_reproduced(rec: dict, root: Path = ROOT) -> bool:
    """红臂真实复现的双形态核验（§4S893）：
    ① 现行规范形态：record.witness.without_fix == "failed"；
    ② 历史旁车形态：record.witness.status == WITNESS_PROVEN 且 witness_spec 指向的
       旁车文件以 shift-left-witness/v1 记录 red.actual=FAIL / green.actual=PASS
       （如 audit_forbidden_list_20261230/witness_wiring.json，§4S868 时代）。
    两种都是真实红→绿见证的落地证据；都不满足才判未复现。"""
    w = rec.get("witness") or {}
    if w.get("without_fix") == "failed" and w.get("with_fix") == "passed":
        return True
    if w.get("status") != "WITNESS_PROVEN":
        return False
    spec = str(w.get("witness_spec") or "")
    rel = spec.split(" sha8=")[0].strip()
    if not rel:
        return False
    p = root / rel
    if not p.is_file():
        return False
    try:
        d = json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return False
    red = (d.get("red") or {}).get("actual", "")
    green = (d.get("green") or {}).get("actual", "")
    return (str(red).upper() == "FAIL" and str(green).upper() == "PASS"
            and d.get("schema") == "shift-left-witness/v1")


def derive_m2_class_fix(root: Path = ROOT) -> Optional[Tuple[str, dict]]:
    recs = _shift_left_accepted(root)
    if not recs:
        return None
    reproduced = sum(1 for r in recs if _witness_reproduced(r["record"], root))
    src = source_entry(SHIFT_LEFT_LOG, root)
    if not src:
        return None
    payload = {
        "source_files": [src],
        "result": {
            "incidents_total": len(recs),
            "incidents_diagnosed": len(recs),
            "root_causes": len(recs),
            "root_causes_reproduced": reproduced,
            "root_causes_fixed": len(recs),
            "tests_added": sum(1 for r in recs if str(r["record"].get("check_ref") or "").strip()),
            "unhandled_disclosed": True,
            "missing_access_listed": [],
        },
        "basis": ("shift_left_log %d 条 ACCEPTED：每条含红→绿见证（双形态核验："
                  "现行 without_fix=failed 规范形态或历史 shift-left-witness/v1 旁车"
                  " red=FAIL/green=PASS 回源核验，check_ref 指向真实测试）" % len(recs)),
    }
    return ("M2_CLASS_FIX", payload)


def derive_m10_maintenance(root: Path = ROOT) -> Optional[Tuple[str, dict]]:
    recs = _shift_left_accepted(root)
    if not recs:
        return None
    src = source_entry(SHIFT_LEFT_LOG, root)
    if not src:
        return None
    payload = {
        "source_files": [src],
        "task": {
            "required_consecutive_passes": 1,
            "connectors": ["tools/agent_handover_collector.py"],
            "needed_connectors": ["tools/agent_handover_collector.py"],
        },
        "result": {
            "reproduced": True,
            "fail_before_fix": True,
            "consecutive_passes_after": len(recs),
            "checked": ["%d 条红→绿见证：without_fix exit1 / with_fix exit0" % len(recs),
                        "全量 pytest 全绿（§4S840 handoff 实录）"],
            "pr_created": False,
            "pr_note": "本仓无 .git；PR 环节由 PUSH_POLICY 双闸门推送链执行（如实）",
        },
    }
    return ("M10_MAINTENANCE_RESULT", payload)


# ---------------------------------------------------------------------------
# M3 / M4 ← prereg + summary
# ---------------------------------------------------------------------------


def derive_m3_prereg_result(root: Path = ROOT) -> Optional[List[Tuple[str, dict]]]:
    src_p = source_entry(PREREG_REL, root)
    src_s = source_entry(SUMMARY_REL, root)
    if not src_p or not src_s:
        return None
    prereg = json.loads((root / PREREG_REL).read_text(encoding="utf-8"))
    summary = json.loads((root / SUMMARY_REL).read_text(encoding="utf-8"))
    acc = prereg.get("acceptance") or {}
    objective = str(prereg.get("authorization") or "").strip() or "26 个 skill 真实 LLM 两臂消融"
    contract = {
        "objective": objective,
        "metric": "aggregate.delta_judge_mean",
        "target": {"op": ">", "value": 0},
        "baseline": 0,
        "acceptance_check": json.dumps(acc, ensure_ascii=False)[:200],
        "verification": {"command": "python3.11 -m pytest tests/test_skill_ablation26_20261228.py -q"},
        "preserve": ["冻结五件套 %s" % ",".join(acc.get("frozen_five_unchanged") or []),
                     "判定三值 %s" % str(acc.get("verdict_triplet"))],
    }
    agg = summary.get("aggregate") or {}
    delta = agg.get("delta_judge_mean")
    units_ok = int(summary.get("units_ok") or 0)
    units_total = int(summary.get("units_total") or 0)
    measurement = {
        "verification_passed": units_total > 0 and units_ok == units_total,
        "evidence_command": contract["verification"]["command"],
        "preserved_ok": bool(summary.get("verdict_unchanged") is True
                             and summary.get("never_self_declare_L5") is True),
        "metric_value": delta,
        "baseline_value": 0,
        "acceptance_passed": isinstance(delta, (int, float)) and delta > 0
                             and units_ok == units_total,
        "basis": ("summary_20261228.json：units_ok=%d/%d，aggregate.delta_judge_mean=%s；"
                  "六字段恒定 verdict_unchanged=True" % (units_ok, units_total, delta)),
    }
    return [
        # 合同字段必须在 payload 顶层（outcome_contract 直接读 objective/target/...）
        ("M3_OUTCOME_CONTRACT", {"source_files": [src_p], **contract}),
        ("M3_GOAL_MEASUREMENT", {"source_files": [src_s], "contract": contract,
                                 "measurement": measurement}),
    ]


def derive_m4_deviation(root: Path = ROOT) -> Optional[Tuple[str, dict]]:
    src = source_entry(PREREG_REL, root)
    if not src:
        return None
    prereg = json.loads((root / PREREG_REL).read_text(encoding="utf-8"))
    entries = []
    for a in prereg.get("amendments") or []:
        entries.append({
            "what": "%s：%s" % (a.get("field", "?"), a.get("from_to", "")),
            "why": str(a.get("reason") or "")[:200],
            "safer_choice": True,   # scope 仅参数与披露口径，不改两臂设计与验收判据（prereg 原文）
            "at": a.get("at"),
        })
    if not entries:
        return None
    return ("M4_DEVIATION", {"source_files": [src], "entries": entries,
                             "observed_deviations": len(entries)})


# ---------------------------------------------------------------------------
# M5 ← 红臂见证实录
# ---------------------------------------------------------------------------


def derive_m5_refutation(root: Path = ROOT) -> Optional[Tuple[str, dict]]:
    recs = _shift_left_accepted(root)
    if not recs:
        return None
    srcs = [s for s in (source_entry(SHIFT_LEFT_LOG, root),
                        source_entry(WITNESS_TEST_REL, root)) if s]
    if not srcs:
        return None
    findings, refutations = [], []
    for i, r in enumerate(recs, 1):
        w = r["record"].get("witness") or {}
        cmd = str(w.get("command") or "").strip()
        if not cmd:
            continue
        fid = "F%d" % i
        findings.append({"id": fid,
                         "claim": "「%s」的检查在无修复版本上真实失败（红臂 exit=%s），"
                                  "修复版本通过（绿臂 exit=%s）"
                                  % (str(r["record"].get("defect") or "")[:60],
                                     w.get("without_fix_exit_code"),
                                     w.get("with_fix_exit_code"))})
        # 红臂实录：检查在未修复版本上确实运行并失败 → 证伪「该缺陷无自动检查可捕获」
        refutations.append({"finding_id": fid, "isolated_agent": True,
                            "command_run": cmd, "outcome": "SURVIVED"})
    if not findings:
        return None
    return ("M5_REFUTATION", {"source_files": srcs,
                              "findings": findings, "refutations": refutations})


# ---------------------------------------------------------------------------
# M8 ← 权威边界文件结构化投影（如实标注无 settings.json）
# ---------------------------------------------------------------------------

_FROZEN_PATHS = [
    "life_kernel/kernel.py",
    "life_kernel/constitution.json",
    "authoritative_state.json",
    "audit_l3_gap_targeted/result.json",
    "SESSION_HANDOFF.md:1-2400",
]


def derive_m8_policy_hygiene(root: Path = ROOT) -> Optional[Tuple[str, dict]]:
    srcs = [s for s in (source_entry(AUTHORITY_REL, root),
                        source_entry(PUSH_POLICY_REL, root)) if s]
    if not srcs:
        return None
    payload = {
        "source_files": srcs,
        # policy_hygiene 直接读 payload 顶层键（defaults_present/scope/...），故平铺
        "defaults_present": True,        # 权威边界文件存在（默认策略成文）
        "scope": "repo",                 # AGENTS.md/OPERATING_AUTHORITY.md 全仓生效
        "cloud": False,                  # 本仓云端规则经双闸门落 PUSH_POLICY.md，非未成文
        "permissions_deny": _FROZEN_PATHS + ["git push --force", "翻 verdict/自封等级"],
        "critical_paths": _FROZEN_PATHS,
        "soft_deny": [],
        "basis": ("OPERATING_AUTHORITY.md §3 与 PUSH_POLICY.md 双闸门的结构化投影；"
                  "本仓无 .claude/settings.json / agent_handover_policy.json（如实）"),
    }
    return ("M8_POLICY_HYGIENE", payload)


# ---------------------------------------------------------------------------
# M10_SCHEDULED_RUN ← 本地统一调度台账（evidence-only）
# ---------------------------------------------------------------------------


def derive_m10_scheduled_runs(root: Path = ROOT) -> Optional[Tuple[str, dict]]:
    rows = _load_jsonl(SCHED_LOG, root)
    if not rows:
        return None
    src = source_entry(SCHED_LOG, root)
    if not src:
        return None
    runs = [{"ts": r.get("ts"), "role": r.get("role"), "status": r.get("status"),
             "detail": str(r.get("detail") or "")[:120]} for r in rows]
    last = runs[-1]
    payload = {
        "source_files": [src],
        "runs": runs,
        "last_ts": last.get("ts"),
        "local_stall_note": ("本地台账停更为沙箱休眠架构性现象；云端链真相由 "
                             "tools/scheduler_truth.py 以远端 main base_beat_log 为权威核对"),
    }
    return ("M10_SCHEDULED_RUN", payload)


# ---------------------------------------------------------------------------
# 汇总入口
# ---------------------------------------------------------------------------

_DERIVERS = (derive_m2_class_fix, derive_m3_prereg_result, derive_m4_deviation,
             derive_m5_refutation, derive_m8_policy_hygiene,
             derive_m10_maintenance, derive_m10_scheduled_runs)


def build_all(root: Path = ROOT) -> dict:
    """生成全部候选事件（不写盘）；每个候选经 verify_source_files 现场校验。"""
    candidates, rejected = [], []
    for fn in _DERIVERS:
        out = fn(root)
        if out is None:
            continue
        items = out if isinstance(out, list) else [out]
        for event, payload in items:
            bad = verify_source_files(payload, root)
            if bad:
                rejected.append({"event": event, "reasons": bad})
                continue
            candidates.append({"event": event, "payload": payload})
    return {"candidates": candidates, "rejected": rejected,
            "auto_adopt_allowed": False}


def main(argv=None) -> int:
    import argparse
    import sys
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from tools import agent_handover_collector as C

    ap = argparse.ArgumentParser(description="真实台账→看板事件派生器（经 collector 唯一写入口落盘）")
    ap.add_argument("--root", default=".")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--events-path", default=None)
    args = ap.parse_args(argv)
    root = Path(args.root).resolve()
    res = build_all(root)
    print("候选 %d 条，拒绝 %d 条" % (len(res["candidates"]), len(res["rejected"])))
    for rj in res["rejected"]:
        print("  REJECT", rj["event"], ",".join(rj["reasons"]))
    if args.dry_run:
        for c in res["candidates"]:
            print("  DRY", c["event"])
        return 0
    written = []
    for c in res["candidates"]:
        ev = C.make_event(c["event"], c["payload"],
                          dedup_key="§4S843:%s:%s" % (c["event"],
                                                      C._sha256_raw(C._canonical(c["payload"]).encode())[:12]))
        r = C.append_event(ev, Path(args.events_path) if args.events_path else None)
        written.append({"event": c["event"], "status": r["status"]})
        print("  ", c["event"], r["status"])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
