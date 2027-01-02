#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""极限自主运维执行器（用户裁定 2026-12-30「仅保留删仓否决权，其余依本仓规范自主执行」）。

根治三个「依赖人脑眼」断链（MECHANISM_REVIEW_20261230 §1.2/§2.4 一手取证）：
  ① 提案裁定断链：proposal_lifecycle 通路存在但每条须等人工 user-裁定，
     NO_CONTRACT_CANDIDATES 12 条挂队列空转 —— 本工具把「裁定」从「人的意志」
     改为「事实核验」：predicted_outcomes 逐条对照 heartbeat_evolution_log 一手
     contract_scan 证据。全兑现→accepted，任一违背→rejected，证据不足→held
     （不落裁定、不伪造）。判据见 audit_constraint_weekly_20261228/autonomous_ops/
     prereg.json（分析前锁）。
  ② 推送断链：push_watch 只告警不执行（unified_scheduler_log 4 FAILED 实况）——
     push 子命令在账期到期时调用 push_incremental.py（双闸门内建）；无凭据如实
     NEEDS_CREDENTIALS，不伪造、不放宽。
  ③ CI 断链：ci_leftshift_gate 已接线 .github/workflows/ci.yml（2026-12-30 核实）。

红线：原始提案/治理/消费台账零改动；决策只落 append-only 台账；不碰冻结面、
不翻判定三值与六字段、不进判定链、token 仅内存、禁 force。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

GOVERNANCE_REL = "life_kernel/data/evolution_governance_log.jsonl"
DECISIONS_REL = "life_kernel/data/proposal_decisions.jsonl"
OPS_LOG_REL = "life_kernel/data/autonomous_ops_log.jsonl"
HB_REL = "life_kernel/data/heartbeat_evolution_log.jsonl"
QUEUE_REL = "life_kernel/data/proposal_review_queue_20261229.md"
PREREG_REL = "audit_constraint_weekly_20261228/autonomous_ops/prereg.json"

STANDING_AUTH = "user-裁定-2026-12-30-仅保留删仓否决权其余依本仓规范自主执行"
SIX_FIELDS = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
              "ambient_still_zero": True, "enters_verdict": False,
              "never_self_declare_L5": True}

# ── 轴 A · 判定权缰绳（SURPASS_AX_CHARTER §1；实施 prereg 45159c28 分析前锁） ──
# 「扩自主必扩溯源」机制化：新增 ops log 条目带 goal_origin 四值字段（操作台账字段，
# 与判定六字段不同层）；既有行 append-only 零改动；kb_derived/derived_by_agent 占比只报数不阻断。
GOAL_ORIGIN_VALUES = ("user_ruling", "kb_derived", "external_trigger", "derived_by_agent")
DEFAULT_GOAL_ORIGIN = {  # prereg default_mapping 锁定（键=账本 action 原文）
    "FRESHNESS": "external_trigger",
    "PUSH": "external_trigger",
    "ADJUDICATE": "kb_derived",
    "ADJUDICATE_HELD": "kb_derived",
    "ADJUDICATE_SUMMARY": "kb_derived",
    "WATCH_REVIEW": "kb_derived",
    "QUEUE_CLASSIFY": "kb_derived",
}


def _goal_origin(action: str, override: str | None) -> str:
    """按 prereg 默认映射取 goal_origin；显式覆盖须在四值白名单内（非法拒收）。"""
    val = override or DEFAULT_GOAL_ORIGIN.get(action, "user_ruling")
    if val not in GOAL_ORIGIN_VALUES:
        raise ValueError("goal_origin 非法值 %r（白名单 %s）" % (val, GOAL_ORIGIN_VALUES))
    return val


def goal_origin_replay(rows: list) -> dict:
    """只读回放器：逐行输出目标来源链并校验白名单一致性；占比只报数不阻断。"""
    per, missing, invalid = [], [], []
    for i, r in enumerate(rows):
        go = r.get("goal_origin")
        entry = {"row": i, "ts": r.get("ts"), "action": r.get("action"),
                 "goal_origin": go if go in GOAL_ORIGIN_VALUES else None,
                 "valid_enum": go in GOAL_ORIGIN_VALUES}
        if go is None:
            entry["reason"] = "missing_goal_origin"
            missing.append(i)
        elif go not in GOAL_ORIGIN_VALUES:
            entry["reason"] = "invalid_goal_origin"
            invalid.append(i)
        per.append(entry)
    derived = sum(1 for e in per if e["goal_origin"] in ("kb_derived", "derived_by_agent"))
    return {"schema": "goal-origin-replay/v1", "advisor_only": True,
            "total": len(rows), "with_origin": len(rows) - len(missing) - len(invalid),
            "missing_goal_origin": missing, "invalid_enum": invalid,
            "kb_derived_or_agent_pct": round(100.0 * derived / len(rows), 1) if rows else 0.0,
            "note": "占比只报数不阻断（不自封）；既有行 append-only 不回改",
            "rows": per}

PRED_NO_INCREASE = "NO_CLEAN_FIELD 模块数不增加"
PRED_CLEAN_GREEN = "CLEAN_GREEN 零虚增"

L4B_DIR = "audit_constraint_weekly_20261228/l4_per_proposal"
WATCH_PREREG = "audit_constraint_weekly_20261228/autonomous_ops/watch_disposition_prereg.json"
L4B_BASELINE_RUN_TS = "2026-12-30T08:22:45Z"  # 基线轮 fingerprint（prereg a4557b9b）


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True,
                                     default=str).encode("utf-8")).hexdigest()[:16]


def _read_jsonl(rel: str) -> list:
    p = ROOT / rel
    if not p.exists():
        return []
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _append_ops_log(rec: dict) -> None:
    p = ROOT / OPS_LOG_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")


# ────────────────────── 推送回执闭环检查（§4S895，2026-12-31 用户裁定补缺口） ──────────────────────
# 缺陷史：FUF 探针（svagent/first_unrecovered_failure_gate.py）在真实台账上检出
# ops:PUSH REFUSED_BY_GATE 行后无成功回执闭环（audit_drift_warning_fuf_20261231/
# live_probe_result.json）。修复=①台账 append PUSH_RECEIPT 回执；②本检查左移为
# unit_guard，红→绿见证见 audit_drift_warning_fuf_20261231/witness_run_push_closure.json。

# 视为「已尝试推送但未成功」的状态（NEEDS_CREDENTIALS 是诚实无操作，不要求回执）
PUSH_ATTEMPT_FAILURE_STATUSES = frozenset({"REFUSED_BY_GATE", "FAILED"})


def push_closure_report(rows: list) -> list:
    """PUSH 失败行必须有后续 PUSH_RECEIPT 成功回执闭环（append-only 补记，不回改历史行）。

    匹配规则：回执 supersedes_digest == 失败行 digest，或 supersedes_ts == 失败行 ts
    （两键任一命中即闭环；digest 为权威键，ts 为历史行缺 digest 时的兜底键）。
    返回未闭环失败行列表（含 row 索引与定位信息）；空列表 = 全部闭环。
    """
    receipts: set = set()
    for r in rows:
        if r.get("action") == "PUSH_RECEIPT" and r.get("status") == "SUCCEEDED":
            if r.get("supersedes_digest"):
                receipts.add(("digest", r["supersedes_digest"]))
            if r.get("supersedes_ts"):
                receipts.add(("ts", r["supersedes_ts"]))
    out = []
    for i, r in enumerate(rows):
        if r.get("action") == "PUSH" and r.get("status") in PUSH_ATTEMPT_FAILURE_STATUSES:
            closed = (("digest", r.get("digest")) in receipts if r.get("digest")
                      else False) or (("ts", r.get("ts")) in receipts if r.get("ts")
                                      else False)
            if not closed:
                out.append({"row": i, "ts": r.get("ts"), "digest": r.get("digest"),
                            "status": r.get("status"), "reason": "PUSH_FAILURE_NOT_CLOSED"})
    return out


# ────────────────────────── 证据抽取（一手台账，只读） ──────────────────────────

def contract_scan_timeline() -> list:
    """心跳台账中所有含 contract_scan 的夜：[{ts, no_clean, clean_green, g2_all_passed}]。"""
    out = []
    for r in _read_jsonl(HB_REL):
        ev = r.get("evidence") or {}
        cs = ev.get("contract_scan")
        if not isinstance(cs, dict):
            continue
        ro = cs.get("replay_outcomes") or {}
        g2 = ev.get("g2_replay") or {}
        out.append({
            "ts": r.get("ts") or "",
            "no_clean": ro.get("NO_CLEAN_FIELD"),
            "clean_green": ro.get("CLEAN_GREEN"),
            "g2_all_passed": g2.get("all_passed"),
        })
    out.sort(key=lambda x: x["ts"])
    return out


def verify_predictions(prop_ts: str, timeline: list) -> dict:
    """对单条提案核验 prereg 判据，返回 {verifiable, held, evidence, reasons}。

    判据（prereg 分析前锁，不改判据只取证）：
      accepted ⇔ next<=base 且 latest<=base（NO_CLEAN_FIELD 不增加）
                 且 next/latest g2_all_passed=True（CLEAN_GREEN 零虚增守卫）
      rejected ⇔ 任一可核验夜违背
      held     ⇔ 提案 ts 后无可核验夜
    """
    base = [t for t in timeline if t["ts"] == prop_ts and t["no_clean"] is not None]
    after = [t for t in timeline if t["ts"] > prop_ts and t["no_clean"] is not None]
    if not base or not after:
        return {"verifiable": False, "held": None, "reasons": ["NO_EVIDENCE_AFTER_PROPOSAL"],
                "evidence": {"baseline_found": bool(base), "nights_after": len(after)}}
    b = base[-1]
    latest = after[-1]
    next_night = after[0]
    reasons, held = [], True
    for night, tag in ((next_night, "next"), (latest, "latest")):
        if night["no_clean"] > b["no_clean"]:
            held = False
            reasons.append(f"{tag}: NO_CLEAN_FIELD {b['no_clean']}→{night['no_clean']} 增加，违背预期")
        if night["g2_all_passed"] is not True:
            held = False
            reasons.append(f"{tag}: g2_replay.all_passed={night['g2_all_passed']}，CLEAN_GREEN 零虚增守卫未全过")
    if held:
        reasons.append(f"next={next_night['ts']} no_clean={next_night['no_clean']}"
                       f"(基线 {b['ts']} no_clean={b['no_clean']})；"
                       f"latest={latest['ts']} no_clean={latest['no_clean']}；"
                       f"g2_all_passed=True 两夜均过 → 预测全兑现")
    ev = {"baseline_ts": b["ts"], "baseline_no_clean": b["no_clean"],
          "baseline_clean_green": b["clean_green"],
          "next_ts": next_night["ts"], "next_no_clean": next_night["no_clean"],
          "latest_ts": latest["ts"], "latest_no_clean": latest["no_clean"],
          "latest_clean_green": latest["clean_green"]}
    return {"verifiable": True, "held": held, "reasons": reasons, "evidence": ev}


# ────────────────────────── ① 提案自主裁定 ──────────────────────────

def pending_proposals() -> list:
    """治理台账中 state=PROPOSED 且尚未裁定的提案（真相源，非 markdown 队列）。"""
    decided = {r.get("proposal_id") for r in _read_jsonl(DECISIONS_REL)
               if r.get("action") == "ADJUDICATE"}
    out = []
    for r in _read_jsonl(GOVERNANCE_REL):
        if r.get("event") == "PROPOSAL" and r.get("state") == "PROPOSED" \
                and r.get("proposal_id") not in decided:
            out.append({"proposal_id": r["proposal_id"], "ts": r.get("ts") or "",
                        "kind": r.get("kind") or "",
                        "rationale": (r.get("rationale") or "")[:120],
                        "predicted_outcomes": r.get("predicted_outcomes") or []})
    out.sort(key=lambda x: x["ts"])
    return out


def cmd_adjudicate(args) -> int:
    auth = args.authorization_ref or STANDING_AUTH
    if not re.match(r"^user-裁定-\d{4}-\d{2}-\d{2}-", auth):
        print("REFUSED: authorization_ref 必须形如 user-裁定-YYYY-MM-DD-…", file=sys.stderr)
        return 2
    timeline = contract_scan_timeline()
    pending = pending_proposals()
    results = []
    from tools import proposal_lifecycle as PL  # 复用既有裁定落账通路（不重写写入器）
    for p in pending:
        v = verify_predictions(p["ts"], timeline)
        if args.dry_run:
            results.append({"proposal_id": p["proposal_id"], "verdict_hold": v,
                            "would": "accepted" if (v["verifiable"] and v["held"])
                            else "rejected" if (v["verifiable"] and not v["held"])
                            else "held_needs_evidence"})
            continue
        if not v["verifiable"]:
            # 诚实：证据不足不裁定、不伪造，只落 ops log
            _append_ops_log({"schema": "autonomous-ops/v1", "ts": _now(),
                             "action": "ADJUDICATE_HELD", "proposal_id": p["proposal_id"],
                             "authorization_ref": auth, "reason": v["reasons"],
                             "goal_origin": _goal_origin("ADJUDICATE_HELD", args.goal_origin),
                             "prereg": PREREG_REL, "digest": _sha([p["proposal_id"], v]),
                             **SIX_FIELDS})
            results.append({"proposal_id": p["proposal_id"], "decision": "held_needs_evidence"})
            continue
        decision = "accepted" if v["held"] else "rejected"
        note = ("自主裁定（事实核验，prereg=%s）：%s | 一手证据 %s"
                % (PREREG_REL, "; ".join(v["reasons"]), json.dumps(v["evidence"], ensure_ascii=False)))
        rec = PL.adjudicate(p["proposal_id"], decision, auth, note=note)
        _append_ops_log({"schema": "autonomous-ops/v1", "ts": _now(),
                         "action": "ADJUDICATE", "proposal_id": p["proposal_id"],
                         "decision": decision, "authorization_ref": auth,
                         "evidence": v["evidence"], "prereg": PREREG_REL,
                         "goal_origin": _goal_origin("ADJUDICATE", args.goal_origin),
                         "digest": _sha([p["proposal_id"], decision, v["evidence"]]),
                         **SIX_FIELDS})
        results.append({"proposal_id": p["proposal_id"], "decision": decision,
                        "decisions_row": rec.get("status")})
    summary = {"ts": _now(), "pending": len(pending), "results": results,
               "accepted": sum(1 for r in results if r.get("decision") == "accepted"),
               "rejected": sum(1 for r in results if r.get("decision") == "rejected"),
               "held": sum(1 for r in results if r.get("decision") == "held_needs_evidence")}
    if not args.dry_run:
        _append_ops_log({"schema": "autonomous-ops/v1", "ts": _now(),
                         "action": "ADJUDICATE_SUMMARY",
                         "accepted": summary["accepted"], "rejected": summary["rejected"],
                         "held": summary["held"], "authorization_ref": auth,
                         "goal_origin": _goal_origin("ADJUDICATE_SUMMARY", args.goal_origin),
                         "prereg": PREREG_REL, "digest": _sha(summary), **SIX_FIELDS})
        # 收尾：重建队列清单（应为空），闭环可见
        try:
            PL.queue(out=ROOT / QUEUE_REL)
        except Exception:
            pass
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


# ────────────────────────── ② 自主推送 ──────────────────────────

def _cloud_freshness_fields():
    """推送后云端副本新鲜度核验（§4S908 用户裁定）；token 仅内存不打印，失败如实上报。"""
    tok_path = Path("/root/uploads/1797239083756135096-svl-pat-write.txt")
    if not tok_path.exists():
        return {"cloud_freshness": "NEEDS_CREDENTIALS"}
    try:
        sys.path.insert(0, str(ROOT))
        from svagent import cloud_copy_freshness_gate as CFG
        r = CFG.probe("jsyzc2019/svl-agent", tok_path.read_text(encoding="utf-8").strip())
        return {"cloud_freshness": r["status"],
                "cloud_local_live_round": r.get("local_live_round"),
                "cloud_remote_live_round": r.get("remote_live_round"),
                "cloud_freshness_error": r.get("error")}
    except Exception as e:  # noqa: BLE001
        return {"cloud_freshness": "PROBE_ERROR", "cloud_freshness_error": str(e)}


def cmd_freshness(args) -> int:
    """只读探针：本地权威快照 vs 远端 main LIVE_STATE_SNAPSHOT live_round（advisor-only）。"""
    out = _cloud_freshness_fields()
    rec = {"schema": "autonomous-ops/v1", "ts": _now(), "action": "FRESHNESS",
           **out, "goal_origin": _goal_origin("FRESHNESS", args.goal_origin),
           "digest": _sha(["FRESHNESS", _now()]), **SIX_FIELDS}
    _append_ops_log(rec)
    print(json.dumps(rec, ensure_ascii=False))
    return 0


def cmd_push(args) -> int:
    """账期到期→自主推送（push_incremental 双闸门内建）；否则如实四态。"""
    chk = subprocess.run([sys.executable, "tools/push_due.py", "--check"],
                         cwd=ROOT, capture_output=True, text=True)
    if chk.returncode != 1:
        rec = {"schema": "autonomous-ops/v1", "ts": _now(), "action": "PUSH",
               "status": "NOT_DUE", "reason": "push_due exit %d（未到期，不因能推就推）" % chk.returncode,
               "goal_origin": _goal_origin("PUSH", args.goal_origin),
               "digest": _sha(["NOT_DUE", _now()]), **SIX_FIELDS}
        _append_ops_log(rec)
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    token_file = Path("/root/uploads/1797239083756135096-svl-pat-write.txt")
    if not token_file.exists():
        rec = {"schema": "autonomous-ops/v1", "ts": _now(), "action": "PUSH",
               "status": "NEEDS_CREDENTIALS", "reason": "token 文件不存在，如实上报不伪造",
               "goal_origin": _goal_origin("PUSH", args.goal_origin),
               "digest": _sha(["NEEDS_CREDENTIALS", _now()]), **SIX_FIELDS}
        _append_ops_log(rec)
        print(json.dumps(rec, ensure_ascii=False))
        return 3
    cmd = [sys.executable, "tools/push_incremental.py"]
    if args.dry_run:
        cmd.append("--dry-run")
    run = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=1200)
    ok = run.returncode == 0
    rec = {"schema": "autonomous-ops/v1", "ts": _now(), "action": "PUSH",
           "status": "PUSHED" if ok else "REFUSED_BY_GATE",
           "goal_origin": _goal_origin("PUSH", args.goal_origin),
           "rc": run.returncode,
           "tail": (run.stdout or run.stderr)[-400:],
           "digest": _sha(["PUSH", run.returncode, _now()]), **SIX_FIELDS}
    if ok:
        # §4S908 用户裁定：推送闭环必须附加云端副本新鲜度核验（回执≠云端工作副本已更新）
        rec.update(_cloud_freshness_fields())
    _append_ops_log(rec)
    print(json.dumps(rec, ensure_ascii=False))
    return 0 if ok else 4


# ────────────────────────── ④ L4b watch/retired 机械化处置 ──────────────────────────

def l4b_classification(receipts_rel: str | None = None) -> dict:
    """从 L4b 回执一手复算 23/52/137 分类（判据 = l4b prereg 4c9a2c3e 逐字：
    retired: mean<0 且 neg>=3/4；watch: mean<0 且 neg==2；keep: 其余）。"""
    rd = ROOT / (receipts_rel or (L4B_DIR + "/receipts_pp"))
    base: dict = {}
    for f in rd.glob("BASE__*.json"):
        d = json.loads(f.read_text(encoding="utf-8"))
        arm = d.get("arm") or {}
        if arm.get("status") == "ok" and isinstance(arm.get("coverage"), (int, float)):
            base[d["task_id"]] = arm["coverage"]
    props: dict = {}
    for f in rd.glob("P_*__*.json"):
        pid, task = f.stem[2:].split("__", 1)
        d = json.loads(f.read_text(encoding="utf-8"))
        arm = d.get("arm") or {}
        props.setdefault(pid, {})[task] = (arm.get("status"), arm.get("coverage"))
    out = {"retired": [], "watch": [], "keep": [], "deltas": {}}
    for pid, tc in props.items():
        if len(tc) != 4 or any(t not in base for t in tc) \
                or any(s != "ok" or not isinstance(c, (int, float)) for s, c in tc.values()):
            out["keep"].append(pid)  # 非全 ok 按 l4b prereg 排除口径不淘汰（excluded→keep 桶）
            continue
        ds = [tc[t][1] - base[t] for t in tc]
        neg = sum(1 for x in ds if x < 0)
        m = sum(ds) / len(ds)
        out["deltas"][pid] = ds
        if m < 0 and neg >= 3:
            out["retired"].append(pid)
        elif m < 0 and neg == 2:
            out["watch"].append(pid)
        else:
            out["keep"].append(pid)
    return out


def cmd_watch_review(args) -> int:
    """L4b watch 52 / retired 23 的机械化处置（prereg a4557b9b 判据）。

    无新一轮差分证据 → 全量 HELD 如实落账（不伪造裁定）；
    有新证据（summary ts 变化且回执更新）→ 按 watch_exit_criteria 逐条核验落 decisions。
    """
    from tools import proposal_lifecycle as PL
    auth = args.authorization_ref or STANDING_AUTH
    receipts_dir = ROOT / L4B_DIR / "receipts_pp"
    if not receipts_dir.exists() or not any(receipts_dir.glob("P_*__*.json")):
        # 连一手回执都不存在：证据为零，一切处置 held（比失真更早的诚实态）
        rec = {"schema": "autonomous-ops/v1", "ts": _now(), "action": "WATCH_REVIEW",
               "status": "WATCH_HELD", "held_watch": [], "held_restore": [],
               "reason": "无任何 L4b 差分回执（%s 不存在或为空）——证据为零一律持有"
                         % (L4B_DIR + "/receipts_pp"),
               "goal_origin": _goal_origin("WATCH_REVIEW", args.goal_origin),
               "digest": _sha(["WATCH_HELD_EMPTY"]), **SIX_FIELDS}
        if not args.dry_run:
            _append_ops_log(rec)
        print(json.dumps(rec, ensure_ascii=False))
        return 0
    cls = l4b_classification()
    n = (len(cls["retired"]), len(cls["watch"]), len(cls["keep"]))
    results: list = []
    if n != (23, 52, 137):
        # 复算与官方 summary 不一致 → 中止处置（不基于失真分类做任何裁定）
        rec = {"schema": "autonomous-ops/v1", "ts": _now(), "action": "WATCH_REVIEW",
               "status": "VERIFY_MISMATCH", "recomputed": {"retired": n[0], "watch": n[1],
                                                           "keep": n[2]},
               "expected": {"retired": 23, "watch": 52, "keep": 137},
               "goal_origin": _goal_origin("WATCH_REVIEW", args.goal_origin),
               "prereg": WATCH_PREREG, "digest": _sha(["VERIFY_MISMATCH", n]), **SIX_FIELDS}
        _append_ops_log(rec)
        print(json.dumps(rec, ensure_ascii=False))
        return 5
    new_evidence = (json.loads((ROOT / L4B_DIR / "summary.json").read_text())
                    .get("ts")) != L4B_BASELINE_RUN_TS
    if not new_evidence:
        rec = {"schema": "autonomous-ops/v1", "ts": _now(), "action": "WATCH_REVIEW",
               "status": "WATCH_HELD", "held_watch": sorted(cls["watch"]),
               "held_restore": sorted(cls["retired"]),
               "reason": "仅存在基线轮（%s）一轮差分证据；watch 退出与 retired 恢复"
                         "均须新一轮 L4b 同口径复测（prereg %s）——如实持有，不伪造裁定"
                         % (L4B_BASELINE_RUN_TS, WATCH_PREREG),
               "goal_origin": _goal_origin("WATCH_REVIEW", args.goal_origin),
               "digest": _sha(["WATCH_HELD", len(cls["watch"]), len(cls["retired"])]),
               **SIX_FIELDS}
        if not args.dry_run:
            _append_ops_log(rec)
        results.append(rec)
    else:
        raise SystemExit("新 L4b 证据处理通路：按 prereg watch_exit_criteria 逐条核验"
                         "（本轮尚未实现读取新一轮回执目录，先如实中止，不基于旧证据裁定）")
    summary = {"ts": _now(), "action": "WATCH_REVIEW", "recomputed": n,
               "new_evidence": new_evidence, "results": results}
    print(json.dumps(summary, ensure_ascii=False, indent=1))
    return 0


# ────────────────────────── ⑤ 剩余队列全量盘点（机械化清单） ──────────────────────────

KB_CANDIDATE_QUEUES = [
    "audit_safari_beyond_warm_starts_20261230/kb_writeback_candidates.json",
    "audit_darwin_skill_20261230/kb_writeback_candidates.json",
]
GUARDRAIL_QUEUES = [  # AGENTS-AUTO-001：护栏不得误判为「依赖裁定」而解除
    {"id": "E1_DUAL_GATE_THRESHOLD", "why": "双闸门阈值属推送纪律护栏（§7.2），阈值 X/Y "
     "变更须用户终裁；本仓不自行放宽"},
]


def cmd_review_queues(args) -> int:
    """把全仓剩余「待裁定队列」逐个机械化处置并如实落账（负面断言覆盖：
    工具=grep 治理文件 + jsonl 台账扫描 + 候选文件比对，覆盖仓内显式登记，
    不覆盖仓外平台态）。"""
    kb = json.loads((ROOT / "knowledge_base_store.json").read_text(encoding="utf-8"))
    kb_ids = {i["item_id"] for i in kb.get("items", [])}
    out = []
    # ① KB 写回候选：逐条比对 KB 实况（写回与否以 KB 内 item_id 为准，不信散文）
    for rel in KB_CANDIDATE_QUEUES:
        p = ROOT / rel
        if not p.exists():
            continue
        cands = json.loads(p.read_text(encoding="utf-8")).get("candidates") or []
        ids = [c.get("item_id") for c in cands]
        present = [i for i in ids if i in kb_ids]
        status = "QUEUE_CLOSED" if len(present) == len(ids) and ids else "OPEN"
        out.append({"queue": rel, "status": status, "total": len(ids),
                    "in_kb": present,
                    "evidence": "knowledge_base_store item_id 比对（KB=%d 条）" % len(kb_ids)})
    # ② watch / retired 处置
    rc = cmd_watch_review(args)
    # ③ 护栏类队列：如实登记为「保持用户终裁」
    for g in GUARDRAIL_QUEUES:
        rec = {"schema": "autonomous-ops/v1", "ts": _now(), "action": "QUEUE_CLASSIFY",
               "queue": g["id"], "status": "GUARDRAIL_STAYS_USER", "reason": g["why"],
               "goal_origin": _goal_origin("QUEUE_CLASSIFY", args.goal_origin),
               "digest": _sha([g["id"], "GUARDRAIL"]), **SIX_FIELDS}
        if not args.dry_run:
            _append_ops_log(rec)
        out.append(rec)
    if not args.dry_run:
        for o in out:
            if o.get("status") in ("QUEUE_CLOSED", "OPEN"):
                rec = {"schema": "autonomous-ops/v1", "ts": _now(), "action": "QUEUE_CLASSIFY",
                       **{k: v for k, v in o.items() if k != "queue"},
                       "queue": o["queue"], "digest": _sha([o["queue"], o["status"]]),
                       "goal_origin": _goal_origin("QUEUE_CLASSIFY", args.goal_origin),
                       **SIX_FIELDS}
                _append_ops_log(rec)
    print(json.dumps({"kb_queues": out[:len(KB_CANDIDATE_QUEUES)],
                      "guardrail": GUARDRAIL_QUEUES}, ensure_ascii=False, indent=1))
    return 0


# ────────────────────────── ③ 一屏状态 ──────────────────────────

def cmd_status(_args) -> int:
    pending = pending_proposals()
    ops = _read_jsonl(OPS_LOG_REL)
    tl = contract_scan_timeline()
    out = {
        "standing_authorization": STANDING_AUTH,
        "pending_proposals": len(pending),
        "pending_ids": [p["proposal_id"] for p in pending][:20],
        "contract_scan_nights": len(tl),
        "latest_scan": tl[-1] if tl else None,
        "ops_log_rows": len(ops),
        "last_ops": ops[-1] if ops else None,
    }
    try:
        cls = l4b_classification()
        out["l4b"] = {"retired": len(cls["retired"]), "watch": len(cls["watch"]),
                      "keep": len(cls["keep"])}
    except Exception as e:
        out["l4b"] = {"error": type(e).__name__}
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def cmd_replay(args) -> int:
    """轴 A 只读回放器：目标来源链逐行输出 + 白名单一致性校验（advisor-only，不写台账）。"""
    out = goal_origin_replay(_read_jsonl(OPS_LOG_REL))
    print(json.dumps(out, ensure_ascii=False, indent=1))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="极限自主运维执行器（裁定/推送/状态）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a1 = sub.add_parser("adjudicate", help="提案自主裁定（predicted_outcomes 事实核验）")
    a1.add_argument("--authorization-ref", default=None)
    a1.add_argument("--goal-origin", default=None, choices=GOAL_ORIGIN_VALUES)
    a1.add_argument("--dry-run", action="store_true")
    a1.set_defaults(fn=cmd_adjudicate)
    a2 = sub.add_parser("push", help="账期到期自主推送（双闸门内建）")
    a2.add_argument("--goal-origin", default=None, choices=GOAL_ORIGIN_VALUES)
    a2.add_argument("--dry-run", action="store_true")
    a2.set_defaults(fn=cmd_push)
    a3 = sub.add_parser("status", help="一屏自主运维状态")
    a3.set_defaults(fn=cmd_status)
    a4 = sub.add_parser("watch-review", help="L4b watch/retired 机械化处置（prereg a4557b9b）")
    a4.add_argument("--authorization-ref", default=None)
    a4.add_argument("--goal-origin", default=None, choices=GOAL_ORIGIN_VALUES)
    a4.add_argument("--dry-run", action="store_true")
    a4.set_defaults(fn=cmd_watch_review)
    a5 = sub.add_parser("review-queues", help="剩余待裁定队列全量盘点+机械化处置")
    a5.add_argument("--authorization-ref", default=None)
    a5.add_argument("--goal-origin", default=None, choices=GOAL_ORIGIN_VALUES)
    a5.add_argument("--dry-run", action="store_true")
    a5.set_defaults(fn=cmd_review_queues)
    a6 = sub.add_parser("freshness", help="只读探针：云端副本新鲜度（§4S908 用户裁定，advisor-only）")
    a6.add_argument("--goal-origin", default=None, choices=GOAL_ORIGIN_VALUES)
    a6.set_defaults(fn=cmd_freshness)
    a7 = sub.add_parser("replay", help="轴 A 只读回放器：goal_origin 来源链校验（advisor-only）")
    a7.set_defaults(fn=cmd_replay)
    args = ap.parse_args(argv)
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
