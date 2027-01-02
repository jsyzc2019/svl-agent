#!/usr/bin/env python3.11
"""ops_digest.py — 月度运维跨侧汇总器（协同总线 + 产品页，advisor-only）。

用户裁定 2026-12-31 11:50「本仓多侧从自主运维机制上在独立完善，但相互间协同、
消费上存在明显短板，要进行根治」——诊断一手证据：probe_v3_baseline 与
distill_discovery 零消费者、monthly/ 仅定义者自引用、无跨侧汇总器（59 工具
散装 JSON 落账即终点）。本工具把多侧工件聚合为单一可寻址月度视图：

  - 输入：各侧受管工件（确定性 glob 模式清单，缺失如实记 MISSING 不硬造）
  - 输出：ops_digest.json（机器可读）+ ops_digest.md（产品级月度视图）
  - 每个上游工件记录路径 + sha8（侧间互寻址），缺工件 = 协同断链可见化
  - 另报内部经验蒸馏缺口（shift_left_log 当月新增：discover 只扫 audit_*，
    运维教训不进蒸馏管道，处置路径同 AGENTS.md §13.6.②）

边界：advisor-only、不进判定链、不改冻结面、不写任何上游工件。
确定性：--now/--month 传参可复现；同输入恒同输出（md5/时间戳均取自上游文件）。
"""
import argparse
import glob
import hashlib
import json
import os
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

DIGEST_SCHEMA = "ops-digest/v1"

# 受管上游工件：glob 模式 → 侧名。按 mtime 取最新（--month 可按路径含月过滤）。
UPSTREAM_PATTERNS = [
    ("kb_consumption_probe", "audit_kb_depth_*/probe_v3_baseline*.json"),
    ("distill_discovery", "audit_kb_depth_*/distill_discovery*.json"),
    ("monthly_mechanism_review", "audit_constraint_weekly_20261228/monthly/*.json"),
    ("gain_curve", "audit_constraint_weekly_20261228/gain_curve/curve.jsonl"),
    ("organism_graph", "audit_symbiosis_*/organism_graph.json"),
    ("scheduler_runtime", "life_kernel/data/scheduler_runtime.jsonl"),
    ("dispatch_records", "life_kernel/data/dispatch_records.jsonl"),
]


def _sha8(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


def _pick_latest(pattern, month=None):
    """确定性取最新工件：按路径排序取 mtime 最新；month 过滤=路径中含 YYYY-MM。"""
    hits = sorted(glob.glob(os.path.join(ROOT, pattern)))
    if month:
        hits = [h for h in hits if month in h] or hits
    if not hits:
        return None
    return max(hits, key=lambda p: os.path.getmtime(p))


def _safe_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def collect(month=None):
    """聚合各侧工件。返回 (artifacts, digest_summary)。缺失记 MISSING。"""
    artifacts, summary = [], {}

    p = _pick_latest(UPSTREAM_PATTERNS[0][1], month)
    if p:
        d = _safe_json(p)
        c = d.get("consumption", {})
        summary["kb_consumption"] = {
            "dormant_addressable": c.get("dormant_addressable_count"),
            "consumption_freshness_days": c.get("consumption_freshness_days_since_last_event"),
            "coverage_rate": c.get("consumption_coverage_rate"),
            "practice_rate_strong": d.get("practice_rate"),
            "claim_only_landed": d.get("claim_only_landed"),
        }
    artifacts.append(_art("kb_consumption_probe", UPSTREAM_PATTERNS[0][1], p, month))

    p = _pick_latest(UPSTREAM_PATTERNS[1][1], month)
    if p:
        d = _safe_json(p)
        summary["distill_gap"] = {
            "audit_dirs_with_result": d.get("n_audit_dirs_with_result"),
            "declared": d.get("declared_count"),
            "covered_by_kb": d.get("covered_by_kb_count"),
            "undistilled": d.get("undistilled_count"),
        }
    artifacts.append(_art("distill_discovery", UPSTREAM_PATTERNS[1][1], p, month))

    p = _pick_latest(UPSTREAM_PATTERNS[2][1], month)
    if p:
        try:
            d = _safe_json(p)
            summary["monthly_review"] = {"file": os.path.basename(p),
                                         "keys": sorted(d.keys())[:10]}
        except (json.JSONDecodeError, OSError):
            pass
    artifacts.append(_art("monthly_mechanism_review", UPSTREAM_PATTERNS[2][1], p, month))

    p = _pick_latest(UPSTREAM_PATTERNS[3][1], month)
    if p:
        last = {}
        with open(p, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        last = json.loads(line)
                    except json.JSONDecodeError:
                        continue
        summary["gain_curve_latest"] = {
            "month": last.get("month") or last.get("at", "")[:7] or "unknown",
            "delta": last.get("delta") if isinstance(last.get("delta"), (int, float)) else None,
            "note": "详见 curve.jsonl（本摘要只读最后一行）",
        }
    artifacts.append(_art("gain_curve", UPSTREAM_PATTERNS[3][1], p, month))

    p = _pick_latest(UPSTREAM_PATTERNS[4][1])
    if p:
        d = _safe_json(p)
        mtr = d.get("metrics", {})
        summary["organism_graph"] = {
            "verdict": d.get("verdict"),
            "tools": mtr.get("tool_count"),
            "managed_artifacts": mtr.get("managed_artifact_count"),
            "cross_tool_edges": mtr.get("cross_tool_edge_count"),
            "orphan_artifacts": mtr.get("orphan_artifact_count"),
            "orphan_rate": mtr.get("orphan_rate"),
            "isolated_tools": mtr.get("isolated_tool_count"),
            "mutual_customer_pairs": mtr.get("mutual_customer_pair_count"),
        }
    artifacts.append(_art("organism_graph", UPSTREAM_PATTERNS[4][1], p, month))

    p = _pick_latest(UPSTREAM_PATTERNS[5][1])
    if p:
        rows = []
        with open(p, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        if rows:
            counts = {}
            for r in rows:
                counts[r.get("status")] = counts.get(r.get("status"), 0) + 1
            bad = [r for r in rows if r.get("status") in ("FAILED", "TIMEOUT", "ERROR")]
            slowest = max(rows, key=lambda r: r.get("duration_ms") or 0)
            summary["scheduler_runtime"] = {
                "runs_total": len(rows),
                "status_counts": counts,
                "failed_recent": [{"role": r.get("role"), "ts": r.get("ts"),
                                   "rc": r.get("rc"), "stderr_tail": r.get("stderr_tail")}
                                  for r in bad[-5:]],
                "slowest_run": {"role": slowest.get("role"),
                                "duration_ms": slowest.get("duration_ms")},
                "note": "调度 runtime 结构化工件（prereg 9a7cf75e，评审建议#2）",
            }
    artifacts.append(_art("scheduler_runtime", UPSTREAM_PATTERNS[5][1], p, month))

    # 轴 C · 上下文外部化：KB 引用段消费率三档（prereg 45159c28；只报数不阻断）
    p = _pick_latest("life_kernel/data/dispatch_records.jsonl")
    if p:
        rows = []
        with open(p, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    try:
                        rows.append(json.loads(line))
                    except json.JSONDecodeError:
                        continue
        if rows:
            sys.path.insert(0, ROOT)
            from tools.dispatch_template import consumption_tiers
            summary["dispatch_kb_consumption"] = consumption_tiers(rows)
    else:
        summary["dispatch_kb_consumption"] = {
            "status": "MISSING",
            "log": "life_kernel/data/dispatch_records.jsonl",
            "note": "尚无派发记录台账（轴 C 通路就绪：tools/dispatch_template.py），如实 MISSING 不硬造"}

    summary["internal_distill_gap"] = _internal_distill_gap(month)
    return artifacts, summary


def _art(name, pattern, path, month):
    if not path:
        return {"side": name, "status": "MISSING",
                "pattern": pattern, "note": "协同断链：月度工件缺席（§14 判据）"}
    return {"side": name, "status": "OK", "path": os.path.relpath(path, ROOT),
            "sha8": _sha8(path), "mtime": datetime.fromtimestamp(
                os.path.getmtime(path), tz=timezone.utc).isoformat(timespec="seconds")}


def _internal_distill_gap(month=None):
    """内部运维教训蒸馏缺口：shift_left_log 当月新增条目（discover 只扫 audit_*）。"""
    p = os.path.join(ROOT, "life_kernel/data/shift_left_log.jsonl")
    if not os.path.isfile(p):
        return {"status": "MISSING", "log": "life_kernel/data/shift_left_log.jsonl"}
    n_month, n_total = 0, 0
    with open(p, encoding="utf-8", errors="replace") as f:
        for line in f:
            if not line.strip():
                continue
            n_total += 1
            if month and month in line:
                n_month += 1
    return {"status": "OK", "shift_left_entries_total": n_total,
            "entries_in_month": n_month if month else None,
            "note": "discover 只扫 audit_*；运维教训（shift_left）是否蒸馏由 §13.6.② 处置，"
                    "此处只报缺口数字，不自动写回"}


def render_md(report):
    """确定性渲染产品级月度视图（表格）。"""
    m = report["month"]
    lines = [f"# 月度运维协同视图（ops_digest）— {m}", ""]
    lines.append(f"> 生成口径：确定性聚合多侧受管工件（advisor-only，不进判定链）。"
                 f"MISSING = 协同断链（AGENTS.md §14）。")
    lines.append("")
    lines.append("## 上游工件寻址")
    lines.append("")
    lines.append("| 侧 | 状态 | 工件 | sha8 |")
    lines.append("|---|---|---|---|")
    for a in report["artifacts"]:
        if a["status"] == "OK":
            lines.append(f"| {a['side']} | OK | `{a['path']}` | `{a['sha8']}` |")
        else:
            lines.append(f"| {a['side']} | **MISSING** | `{a['pattern']}` | — |")
    s = report["summary"]
    lines.append("")
    lines.append("## KB 消费健康度")
    kb = s.get("kb_consumption")
    if kb:
        lines.append(f"- dormant addressable: **{kb['dormant_addressable']}**，"
                     f"消费新鲜度: **{kb['consumption_freshness_days']} 天**，"
                     f"覆盖率: {kb['coverage_rate']}，"
                     f"practice_rate（strong）: {kb['practice_rate_strong']}，"
                     f"claim_only: {kb['claim_only_landed']}")
    else:
        lines.append("- MISSING（消费探针工件缺席）")
    lines.append("")
    lines.append("## 蒸馏缺口")
    dg = s.get("distill_gap")
    if dg:
        lines.append(f"- audit 目录（有结论产出）: {dg['audit_dirs_with_result']}，"
                     f"declared: {dg['declared']}，KB 已引用: {dg['covered_by_kb']}，"
                     f"**undistilled: {dg['undistilled']}**")
    else:
        lines.append("- MISSING（distill_discovery 工件缺席）")
    ig = s.get("internal_distill_gap")
    if ig.get("status") == "OK":
        lines.append(f"- 内部运维教训（shift_left）: 累计 {ig['shift_left_entries_total']} 条"
                     + (f"，本月 {ig['entries_in_month']} 条" if ig.get("entries_in_month") is not None else "")
                     + "——是否蒸馏按 §13.6.② 处置")
    og = s.get("organism_graph")
    lines.append("")
    lines.append("## 有机体器官图（互为客户，AGENTS.md §15）")
    if og:
        lines.append(f"- {og['verdict']}：工具 {og['tools']} 个，受管工件 {og['managed_artifacts']} 个，"
                     f"跨工具消费边 {og['cross_tool_edges']} 条")
        lines.append(f"- 孤儿工件: **{og['orphan_artifacts']}**（orphan_rate {og['orphan_rate']}），"
                     f"孤立工具: {og['isolated_tools']}，互为客户对: {og['mutual_customer_pairs']}")
    else:
        lines.append("- MISSING（organism_graph 工件缺席）")
    gc = s.get("gain_curve_latest")
    lines.append("")
    lines.append("## 增益曲线最新点")
    if gc:
        lines.append(f"- {gc['month']}: delta={gc['delta']}（{gc['note']}）")
    else:
        lines.append("- MISSING（curve.jsonl 缺席）")
    sr = s.get("scheduler_runtime")
    lines.append("")
    lines.append("## 调度 runtime 健康度（exit code/耗时/失败归因，AGENTS.md §18 同期评审建议#2）")
    if sr:
        counts = "，".join(f"{k}={v}" for k, v in sorted(sr["status_counts"].items()))
        lines.append(f"- 真实执行 {sr['runs_total']} 次：{counts}；"
                     f"最慢: {sr['slowest_run']['role']} ({sr['slowest_run']['duration_ms']}ms)")
        if sr["failed_recent"]:
            lines.append("- 近期失败（stderr 归因）:")
            for f5 in sr["failed_recent"]:
                lines.append(f"  - {f5['role']} @ {f5['ts']} rc={f5['rc']}"
                             + (f"｜{f5['stderr_tail']}" if f5.get("stderr_tail") else ""))
        else:
            lines.append("- 无失败记录（FAILED/TIMEOUT/ERROR = 0）")
    else:
        lines.append("- MISSING（scheduler_runtime.jsonl 缺席或空——尚无真实执行）")
    lines.append("")
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="月度运维跨侧汇总器（advisor-only）")
    ap.add_argument("--month", help="YYYY-MM（过滤与标注；缺省用当前 UTC 月）")
    ap.add_argument("--out-dir", default="audit_kb_depth_20261231",
                    help="digest 落盘目录（受管工件区，相对 ROOT）")
    ap.add_argument("--write", action="store_true", help="落盘 json+md（缺省只 stdout）")
    a = ap.parse_args(argv)

    month = a.month or datetime.now(timezone.utc).strftime("%Y-%m")
    artifacts, summary = collect(month)
    report = {"schema": DIGEST_SCHEMA, "month": month,
              "generated_from": "upstream artifacts only（确定性聚合，不新增采集）",
              "artifacts": artifacts, "summary": summary,
              "governance": {"role": "跨侧协同总线 + 月度产品页（AGENTS.md §14 承载）",
                             "not_in_verdict_chain": True,
                             "missing_policy": "工件缺席如实记 MISSING，不硬造不补采样"}}
    js = json.dumps(report, ensure_ascii=False, indent=2)
    md = render_md(report)
    if a.write:
        out = os.path.join(ROOT, a.out_dir)
        os.makedirs(out, exist_ok=True)
        jpath = os.path.join(out, f"ops_digest_{month}.json")
        mpath = os.path.join(out, f"ops_digest_{month}.md")
        with open(jpath, "w", encoding="utf-8") as f:
            f.write(js + "\n")
        with open(mpath, "w", encoding="utf-8") as f:
            f.write(md + "\n")
        print(json.dumps({"written": [os.path.relpath(jpath, ROOT),
                                      os.path.relpath(mpath, ROOT)],
                           "digest_sha8": _sha8(jpath)}, ensure_ascii=False))
    else:
        print(js)
    return 0


if __name__ == "__main__":
    sys.exit(main())
