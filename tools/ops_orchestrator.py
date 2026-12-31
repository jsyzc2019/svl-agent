#!/usr/bin/env python3.11
"""ops_orchestrator.py — 运维统筹层（规划/协调/评估/监督，orchestrator/v1，advisor-only）。

用户裁定 2026-12-31 12:21 GMT+8：
「本仓Agent有个致命的不足，基础层统筹协调能力缺乏，应强化其规划、协调、评估、
监督等综合能力，否则总线机制就又成了空炮，自主运维也只是玩具而已。」

诊断一手证据（同日）：ops_digest 全仓仅自引用——总线发现项（dormant 321/
undistilled 79/orphan 23）零机制下游，无工单化通路；predicted_outcome 核验
只存在于提案层工具，运维工件层无闭环承载。

四个能力位的机制落点：
  plan      规划：从总线工件确定性生成工单（发现项→带执行者与 predicted_outcome）
  (plan 内含) 协调：每张工单绑定执行者命令/执行位与优先级、来源工件寻址
  verify    评估：执行后按 predicted_outcome 对照一手台账证据确定性核验
            （VERIFIED / NOT_MET / NOT_EXECUTED / PENDING，不伪造）
  supervise 监督：append-only 台账 life_kernel/data/orchestrator_log.jsonl
            跟踪跨周期未决工单与逾期

边界：advisor-only、不进判定链、不改冻结面、不自动执行工单（执行仍由月度
任务/会话按既有通路做）；verify 只核验不补救；确定性可复现（--now/--month）。
"""
from __future__ import annotations

import argparse
import glob
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCHEMA = "orchestrator/v1"
LOG_PATH = os.path.join(ROOT, "life_kernel/data/orchestrator_log.jsonl")
DISPATCH_LOG = os.path.join(ROOT, "life_kernel/data/order_dispatch_log.jsonl")

# 派发白名单：仅 advisor-only 受管工具可被调度角色自动执行（§16.4 统筹层不自动
# 执行判据的收窄实现：机器可执行的只有只读/重建类探针；写回类一律 DELEGATED）
RUNNABLE_WHITELIST = [
    "python3.11 tools/symbiosis_probe.py",
    "python3.11 tools/ops_digest.py --write",
    "python3.11 tools/kb_mass_sweep.py dormant",
    "python3.11 tools/kb_mass_sweep.py undistilled",
    "python3.11 tools/criteria_practice_probe.py",
]


def _sha8(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


def _latest(pattern):
    hits = sorted(glob.glob(os.path.join(ROOT, pattern)))
    return max(hits, key=os.path.getmtime) if hits else None


def _load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_plan(month):
    """从总线工件确定性生成工单：发现项→工单（执行者+predicted_outcome）。"""
    items = []
    digest_path = _latest("audit_kb_depth_*/ops_digest_%s.json" % month)
    if digest_path:
        d = _load(digest_path)
        src = {"path": os.path.relpath(digest_path, ROOT), "sha8": _sha8(digest_path)}
        # P0：协同断链（MISSING 工件）——重跑对应侧属主工具
        for a in d.get("artifacts", []):
            if a.get("status") == "MISSING":
                items.append({
                    "id": "ORCH-%s-MISSING-%s" % (month, a["side"]),
                    "priority": "P0", "kind": "coordination_gap",
                    "title": "协同断链：%s 工件缺席（§14 MISSING）" % a["side"],
                    "source": src,
                    "executor": "会话/月度任务按该侧属主工具重跑对应步骤，报因不硬造",
                    "predicted_outcome": {"any_of": [
                        {"kind": "pattern_present", "pattern": a.get("pattern", "")},
                        {"kind": "ledger_note", "path": "SESSION_HANDOFF.md",
                         "needle": "MISSING 处置"},
                    ]},
                })
        # P1：孤儿工件接线（§15.3 两条路径；互为客户对须逐月增长 §15.4）
        og_path = _latest("audit_symbiosis_*/organism_graph.json")
        if og_path:
            og = _load(og_path)
            m = og.get("metrics", {})
            src2 = {"path": os.path.relpath(og_path, ROOT), "sha8": _sha8(og_path)}
            if m.get("orphan_artifact_count"):
                pairs = m.get("mutual_customer_pair_count", 0)
                items.append({
                    "id": "ORCH-%s-ORPHAN-WIRE" % month,
                    "priority": "P1", "kind": "wiring",
                    "title": "孤儿工件 %d 个（orphan_rate %s）：接下游客具或账本注明依据，"
                             "互为客户对至少 +1" % (m["orphan_artifact_count"],
                                                    m.get("orphan_rate")),
                    "source": src2,
                    "executor": "会话/月度任务：为至多 3 个高价值孤儿接线 digest/相邻工具，"
                                "其余按 §13.6.② 账本注明；接线须真实落账",
                    "predicted_outcome": {"any_of": [
                        {"kind": "metric_ge",
                         "path": src2["path"], "key": "metrics.mutual_customer_pair_count",
                         "value": pairs + 1},
                        {"kind": "ledger_note", "path": "SESSION_HANDOFF.md",
                         "needle": "orphan 处置"},
                    ]},
                })
        # P1：蒸馏缺口补写回（§13.6.②）
        dg = d.get("summary", {}).get("distill_gap", {})
        und = dg.get("undistilled")
        if und:
            dd_path = _latest("audit_kb_depth_*/distill_discovery*.json")
            src3 = ({"path": os.path.relpath(dd_path, ROOT), "sha8": _sha8(dd_path)}
                    if dd_path else None)
            items.append({
                "id": "ORCH-%s-DISTILL" % month,
                "priority": "P1", "kind": "distillation",
                "title": "undistilled %d 个：至多 3 个高价值目录补蒸馏（SHA 深度闸门）"
                         "或账本注明依据" % und,
                "source": src3,
                "executor": "tools/memory_distiller.py ingest --write（过 SKIP_MISSING_"
                            "FIRST_HAND_SHA 闸门），其余按 §13.6.② 注明",
                "predicted_outcome": {"any_of": [
                    {"kind": "metric_le", "path": os.path.relpath(dd_path, ROOT),
                     "key": "undistilled_count", "value": und - 3} if dd_path else None,
                    {"kind": "ledger_note", "path": "SESSION_HANDOFF.md",
                     "needle": "undistilled 处置"},
                ]},
            })
        # P2：dormant 深读复检 + 真实消费（§13.3）
        kb = d.get("summary", {}).get("kb_consumption", {})
        if kb.get("dormant_addressable"):
            items.append({
                "id": "ORCH-%s-DORMANT" % month,
                "priority": "P2", "kind": "kb_revival",
                "title": "dormant addressable %d 个：至多 5 条 full_text 级深读复检，"
                         "本月运维真实用到判据 ≥1 条消费事件落账" % kb["dormant_addressable"],
                "source": src,
                "executor": "月度任务第 4 步：深读复检 append-only 落账；消费事件入 "
                            "evolution_consumption.jsonl（登记性补记无效）",
                "predicted_outcome": {"any_of": [
                    {"kind": "consumption_events_min", "path":
                     "life_kernel/data/evolution_consumption.jsonl",
                     "month": month, "min_new": 1},
                    {"kind": "ledger_note", "path": "SESSION_HANDOFF.md",
                     "needle": "dormant 复检"},
                ]},
            })
    else:
        items.append({
            "id": "ORCH-%s-DIGEST-ABSENT" % month,
            "priority": "P0", "kind": "coordination_gap",
            "title": "总线工件 ops_digest_%s.json 缺席：协同层未启动" % month,
            "source": None,
            "executor": "先跑 tools/ops_digest.py --write，再重跑本 plan",
            "predicted_outcome": {"any_of": [
                {"kind": "pattern_present",
                 "pattern": "audit_kb_depth_*/ops_digest_%s.json" % month}]},
        })
    for it in items:
        it["predicted_outcome"]["any_of"] = [
            o for o in it["predicted_outcome"]["any_of"] if o]
        it["status"] = "PENDING"
    return {"schema": SCHEMA, "month": month,
            "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "governance": {"role": "运维统筹层（AGENTS.md §16 承载）",
                           "not_in_verdict_chain": True, "advisor_only": True,
                           "no_auto_execute": "工单不自动执行，执行走既有通路"},
            "items": items}


def check_outcome(o, month):
    """单条 predicted_outcome 的一手核验。返回 (ok, evidence)。"""
    k = o.get("kind")
    if k == "pattern_present":
        hits = glob.glob(os.path.join(ROOT, o.get("pattern", "")))
        return (bool(hits), "glob %s -> %d hits" % (o.get("pattern"), len(hits)))
    if k == "artifact_exists":
        p = os.path.join(ROOT, o.get("path", ""))
        if not os.path.isfile(p):
            return (False, "missing %s" % o.get("path"))
        want = o.get("sha8")
        got = _sha8(p)
        return (want is None or got == want, "sha8=%s want=%s" % (got, want))
    if k in ("metric_lt", "metric_le", "metric_ge"):
        p = os.path.join(ROOT, o.get("path", ""))
        if not os.path.isfile(p):
            return (False, "missing %s" % o.get("path"))
        d = _load(p)
        cur = d
        for part in o.get("key", "").split("."):
            cur = cur.get(part) if isinstance(cur, dict) else None
            if cur is None:
                break
        if not isinstance(cur, (int, float)):
            return (False, "metric %s not numeric (=%r)" % (o.get("key"), cur))
        op = {"metric_lt": "<", "metric_le": "<=", "metric_ge": ">="}[k]
        ok = {"metric_lt": cur < o["value"], "metric_le": cur <= o["value"],
              "metric_ge": cur >= o["value"]}[k]
        return (ok, "%s=%s %s %s" % (o.get("key"), cur, op, o["value"]))
    if k == "jsonl_lines_min":
        p = os.path.join(ROOT, o.get("path", ""))
        if not os.path.isfile(p):
            return (False, "missing %s" % o.get("path"))
        needle = o.get("contains")
        n = 0
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                if line.strip() and (not needle or needle in line):
                    n += 1
        return (n >= o.get("value", 1), "%d lines (min %s%s)"
                % (n, o.get("value"), ", contains=%s" % needle if needle else ""))
    if k == "consumption_events_min":
        p = os.path.join(ROOT, o.get("path", ""))
        if not os.path.isfile(p):
            return (False, "missing %s" % o.get("path"))
        n = 0
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                if o.get("month") in line and line.strip():
                    n += 1
        return (n >= o.get("min_new", 1), "%d events in %s (min %s)"
                % (n, o.get("month"), o.get("min_new")))
    if k == "ledger_note":
        p = os.path.join(ROOT, o.get("path", ""))
        if not os.path.isfile(p):
            return (False, "missing %s" % o.get("path"))
        needle = o.get("needle", "")
        with open(p, encoding="utf-8", errors="replace") as f:
            for line in f:
                if needle in line:
                    return (True, "needle %r found in %s" % (needle, o.get("path")))
        return (False, "needle %r absent in %s" % (needle, o.get("path")))
    return (False, "unknown outcome kind %r" % k)


def verify_plan(plan_path, month=None):
    """评估位：逐工单按 predicted_outcome（any_of）对照一手证据核验，append-only 落账。"""
    plan = _load(plan_path)
    month = month or plan.get("month")
    results = []
    for it in plan.get("items", []):
        outcomes = it.get("predicted_outcome", {}).get("any_of", [])
        verdict, ev = "NOT_EXECUTED", "no outcome alternatives"
        any_missing = False
        if outcomes:
            verdict, ev = "NOT_MET", ""
            for o in outcomes:
                ok, evidence = check_outcome(o, month)
                if ok:
                    verdict, ev = "VERIFIED", evidence
                    break
                if "missing " in evidence or "absent in" in evidence:
                    any_missing = True
                ev = evidence
            if verdict != "VERIFIED" and any_missing:
                verdict = "NOT_EXECUTED"
        results.append({"item_id": it["id"], "priority": it.get("priority"),
                        "verdict": verdict if outcomes else "PENDING",
                        "evidence": ev})
    rows = []
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    for r in results:
        row = {"at": now, "action": "verify", "item_id": r["item_id"],
               "month": month, "verdict": r["verdict"], "evidence": r["evidence"]}
        rows.append(row)
        with open(LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {"schema": SCHEMA, "plan": os.path.relpath(plan_path, ROOT),
            "plan_sha8": _sha8(plan_path), "month": month, "results": results,
            "summary": {
                "verified": sum(1 for r in results if r["verdict"] == "VERIFIED"),
                "not_met": sum(1 for r in results if r["verdict"] == "NOT_MET"),
                "not_executed": sum(1 for r in results if r["verdict"] == "NOT_EXECUTED"),
                "pending": sum(1 for r in results if r["verdict"] == "PENDING"),
            },
            "governance": {"not_in_verdict_chain": True,
                           "note": "评估只核验不补救；verdict 如实记录不伪造"}}


def _last_verdicts():
    out = {}
    if not os.path.isfile(LOG_PATH):
        return out
    with open(LOG_PATH, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            out[r["item_id"]] = r["verdict"]
    return out


def dispatch(month=None, plan_path=None, dry_run=False):
    """派发位：未决工单→白名单机器执行（advisor-only 工具）或 DELEGATED 如实转月度/会话。"""
    month = month or datetime.now(timezone.utc).strftime("%Y-%m")
    if not plan_path:
        hits = sorted(glob.glob(os.path.join(ROOT, "audit_ops_orchestrator_*/plan_*.json")),
                      key=os.path.getmtime)
        if not hits:
            return {"schema": SCHEMA, "error": "no plan found"}
        plan_path = hits[-1]
    plan = _load(plan_path)
    last = _last_verdicts()
    now = datetime.now(timezone.utc).isoformat(timespec="seconds")
    results = []
    for it in plan.get("items", []):
        iid = it["id"]
        if last.get(iid) == "VERIFIED":
            results.append({"item_id": iid, "verdict": "ALREADY_VERIFIED",
                            "evidence": "orchestrator_log 最近核验已通过"})
            continue
        executor = str(it.get("executor") or "")
        cmd = next((w for w in RUNNABLE_WHITELIST if executor.lstrip().startswith(w)
                    or w.split(" ", 1)[-1] in executor), None)
        if cmd is None:
            verdict, ev = "DELEGATED", "executor 非白名单机器命令（写回类/会话类）→ 转月度任务/会话通路"
        elif dry_run:
            verdict, ev = "WOULD_RUN", cmd
        else:
            import subprocess
            p = subprocess.run([sys.executable] + cmd.split()[1:],
                               cwd=ROOT, capture_output=True, text=True, timeout=300)
            verdict = "EXECUTED" if p.returncode == 0 else "FAILED"
            ev = "%s exit=%d" % (cmd, p.returncode)
        if not dry_run:
            row = {"at": now, "action": "dispatch", "item_id": iid, "month": month,
                   "verdict": verdict, "evidence": ev}
            with open(DISPATCH_LOG, "a", encoding="utf-8") as f:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        results.append({"item_id": iid, "verdict": verdict, "evidence": ev})
    return {"schema": SCHEMA, "plan": os.path.relpath(plan_path, ROOT), "month": month,
            "dry_run": dry_run, "results": results,
            "summary": {v: sum(1 for r in results if r["verdict"] == v)
                        for v in ("EXECUTED", "FAILED", "DELEGATED",
                                  "ALREADY_VERIFIED", "WOULD_RUN") if
                        any(r["verdict"] == v for r in results)},
            "governance": {"whitelist": RUNNABLE_WHITELIST,
                           "note": "白名单外一律 DELEGATED 不硬跑；写回类不自动执行"}}



def supervise():
    """监督位：台账内未决/未达工单按月盘点（逾期=跨月仍 NOT_MET/NOT_EXECUTED）。"""
    if not os.path.isfile(LOG_PATH):
        return {"schema": SCHEMA, "open_items": [], "note": "台账尚未建立"}
    by_item = {}
    with open(LOG_PATH, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            r = json.loads(line)
            by_item.setdefault(r["item_id"], []).append(r)
    open_items = []
    for iid, rs in sorted(by_item.items()):
        last = rs[-1]
        if last["verdict"] in ("VERIFIED",):
            continue
        months_seen = sorted({r["month"] for r in rs})
        overdue = len(months_seen) > 1 and last["verdict"] in ("NOT_MET", "NOT_EXECUTED")
        open_items.append({"item_id": iid, "last_verdict": last["verdict"],
                           "months_seen": months_seen, "overdue": overdue,
                           "last_evidence": last["evidence"]})
    return {"schema": SCHEMA, "open_item_count": len(open_items),
            "overdue_count": sum(1 for o in open_items if o["overdue"]),
            "open_items": open_items,
            "governance": {"note": "监督只盘点上报；逾期工单进月报，不自动放水不自动销单"}}


def render_md(plan):
    m = plan["month"]
    L = ["# 运维统筹工单（orchestrator）— %s" % m, ""]
    L.append("> 规划/协调：总线发现项→工单（advisor-only，不进判定链，不自动执行）。")
    L.append("")
    L.append("| 优先级 | 工单 | 执行者 | 来源工件 |")
    L.append("|---|---|---|---|")
    for it in plan["items"]:
        s = it.get("source") or {}
        src = "`%s`（%s）" % (s.get("path", "—"), s.get("sha8", "—")) if s else "—"
        L.append("| %s | %s | %s | %s |" % (it["priority"], it["title"],
                                            it["executor"], src))
    L.append("")
    L.append("## predicted_outcome（评估判据，一手可核）")
    L.append("")
    for it in plan["items"]:
        L.append("- **%s**: `%s`" % (it["id"],
                  json.dumps(it["predicted_outcome"]["any_of"], ensure_ascii=False)))
    return "\n".join(L)


def main(argv=None):
    ap = argparse.ArgumentParser(description="运维统筹层 orchestrator/v1（advisor-only）")
    ap.add_argument("cmd", choices=["plan", "verify", "supervise", "dispatch"])
    ap.add_argument("--month", default=None)
    ap.add_argument("--plan", default=None, help="verify 的工单文件路径")
    ap.add_argument("--dry-run", action="store_true", help="dispatch 只判定不执行")
    ap.add_argument("--out-dir", default="audit_ops_orchestrator_20261231")
    ap.add_argument("--write", action="store_true")
    a = ap.parse_args(argv)
    month = a.month or datetime.now(timezone.utc).strftime("%Y-%m")
    if a.cmd == "plan":
        plan = build_plan(month)
        js = json.dumps(plan, ensure_ascii=False, indent=2)
        md = render_md(plan)
        if a.write:
            out = os.path.join(ROOT, a.out_dir)
            os.makedirs(out, exist_ok=True)
            jp = os.path.join(out, "plan_%s.json" % month)
            mp = os.path.join(out, "plan_%s.md" % month)
            with open(jp, "w", encoding="utf-8") as f:
                f.write(js + "\n")
            with open(mp, "w", encoding="utf-8") as f:
                f.write(md + "\n")
            print(json.dumps({"written": [os.path.relpath(jp, ROOT),
                                          os.path.relpath(mp, ROOT)],
                              "plan_sha8": _sha8(jp),
                              "items": len(plan["items"]),
                              "by_priority": {p: sum(1 for i in plan["items"]
                                                     if i["priority"] == p)
                                              for p in ("P0", "P1", "P2")}},
                             ensure_ascii=False, indent=2))
        else:
            print(js)
    elif a.cmd == "verify":
        plan_path = a.plan or os.path.join(
            ROOT, "audit_ops_orchestrator_20261231", "plan_%s.json" % month)
        if not os.path.isfile(plan_path):
            print(json.dumps({"error": "plan missing", "path": plan_path},
                             ensure_ascii=False))
            return 1
        print(json.dumps(verify_plan(plan_path, month), ensure_ascii=False, indent=2))
    elif a.cmd == "dispatch":
        print(json.dumps(dispatch(month=month, dry_run=a.dry_run), ensure_ascii=False, indent=2))
    else:
        print(json.dumps(supervise(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
