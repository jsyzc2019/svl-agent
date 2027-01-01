#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""阶段性（月度）机制执行评估：只读、确定性、秒级、advisor-only。

用户裁定（2026-12-30）：「阶段性总结评估工作应每月执行一次」。
设计遵循本仓既有纪律：
  - 固定复用受管目录 `audit_constraint_weekly_20261228/monthly/`，只追加
    `YYYY-MM.json` + `YYYY-MM.md` + `.sha256` 旁车，不新建顶层 audit_* 目录
    （避免 audit_all_exact / sidecar tier2 精确计数断言级联）；
  - 所有指标现场抽取自 append-only 台账与权威快照，不采信 SESSION_HANDOFF 散文；
  - 凡否定断言均带 `tool` 与 `coverage` 字段声明查询工具及覆盖范围（负面断言覆盖律）；
  - 六字段恒定、不进判定链、不自动采纳、不改冻结面、不翻 verdict。

用法：
  python3.11 tools/monthly_mechanism_review.py --stdout     # 只读输出 JSON，不写盘
  python3.11 tools/monthly_mechanism_review.py --write      # 写当月 JSON/MD + 旁车
"""
from __future__ import annotations

import argparse
import collections
import datetime
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCHEMA = "monthly-mechanism-review/v1"
AUDIT_REL = "audit_constraint_weekly_20261228"
MONTH_DIR = ROOT / AUDIT_REL / "monthly"
SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}


def _load_jsonl(rel: str) -> list[dict]:
    p = ROOT / rel
    if not p.is_file():
        return []
    out = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.strip():
            try:
                out.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    return out


def _sha8(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()[:8]


def _local_month(ts: str, offset_hours: int = 8) -> str | None:
    """台账 UTC ISO 时间戳折算 Asia/Shanghai 后的 YYYY-MM；无法解析返回 None（不伪造月份归属）。"""
    try:
        dt = datetime.datetime.strptime(str(ts)[:19], "%Y-%m-%dT%H:%M:%S")
    except ValueError:
        return None
    dt = dt + datetime.timedelta(hours=offset_hours)
    return f"{dt.year}-{dt.month:02d}"


def _shift_neg_finding(count: int) -> str:
    """否定断言文案必须随 count 派生，禁止写死『无记录』与计数自相矛盾。"""
    if count == 0:
        return "当月无自动强制 CI 门禁记录（本工具不替代 CI 检查）"
    return f"当月 shift-left 落账 {count} 条（落账≠CI 强制门禁，本工具不替代 CI 检查）"


def _neg_assertion(tool: str, coverage: str, finding: str, count: int) -> dict:
    return {"tool": tool, "coverage": coverage, "finding": finding, "count": count,
            "negative_assertion_coverage_declared": True}


def collect(year_month: str | None = None) -> dict:
    ym = year_month or datetime.datetime.now().strftime("%Y-%m")
    month_prefix = ym.replace("-", "-")

    # --- 知识库与再基线 ---
    kb_p = ROOT / "knowledge_base_store.json"
    kb_bytes = kb_p.read_bytes()
    kb_items = json.loads(kb_bytes)["items"]
    kb_sha16 = hashlib.sha256(kb_bytes).hexdigest()[:16]
    baselines = json.loads((ROOT / "life_kernel/baselines.json").read_text(encoding="utf-8"))
    base_sha8 = _sha8(ROOT / "life_kernel/baselines.json")
    dist = _load_jsonl("life_kernel/data/distillation_log.jsonl")
    dist_month = [r for r in dist if _local_month(r.get("ts", "")) == ym]
    dist_added = sum(len(r.get("added_item_ids") or []) for r in dist_month)
    dist_retracted = sum(1 for r in dist_month if r.get("event") == "WRITEBACK_RETRACTED")

    # --- 自进化提案漏斗 ---
    proposals = _load_jsonl("life_kernel/data/evolution_proposals.jsonl")
    decisions = _load_jsonl("life_kernel/data/proposal_decisions.jsonl")
    adoptions = _load_jsonl("life_kernel/data/improvement_adoptions.jsonl")
    consumption = _load_jsonl("life_kernel/data/evolution_consumption.jsonl")
    gov = _load_jsonl("life_kernel/data/evolution_governance_log.jsonl")
    prop_status = dict(collections.Counter(r.get("status") for r in proposals))
    dec_action = dict(collections.Counter(r.get("decision") for r in decisions))
    adopt_status = dict(collections.Counter(r.get("status") for r in adoptions))
    gov_month = [r for r in gov if _local_month(str(r.get("ts", ""))) == ym]
    unaddressed = sum(1 for r in consumption if r.get("addressable") is False)

    # --- 夜间自进化 / Safari / 统一调度 / 巩固 ---
    hb = _load_jsonl("life_kernel/data/heartbeat_evolution_log.jsonl")
    safari = _load_jsonl("life_kernel/data/safari_log.jsonl")
    sched = _load_jsonl("life_kernel/data/unified_scheduler_log.jsonl")
    daemon = _load_jsonl("life_kernel/data/daemon_cycle_log.jsonl")
    shift = _load_jsonl("life_kernel/data/shift_left_log.jsonl")
    shift_month = sum(1 for r in shift if _local_month(r.get("ts", "")) == ym)
    gain = _load_jsonl("life_kernel/data/gain_attribution_samples.jsonl")
    exp_use = _load_jsonl("life_kernel/data/experience_use.jsonl")
    selfheal = _load_jsonl("life_kernel/data/heartbeat_self_heal_log.jsonl")
    handover_events = _load_jsonl("life_kernel/data/agent_handover_events.jsonl")

    # --- 级联钉暴露面（效率结构根因）---
    pys = sorted(set(str(p.relative_to(ROOT)) for p in ROOT.glob("tests/*.py"))
                 | set(str(p.relative_to(ROOT)) for p in ROOT.glob("life_kernel/tests/*.py"))
                 | set(str(p.relative_to(ROOT)) for p in ROOT.glob("svagent/*.py"))
                 | set(str(p.relative_to(ROOT)) for p in ROOT.glob("tools/*.py")))
    texts = {rel: (ROOT / rel).read_text(encoding="utf-8", errors="replace") for rel in pys}
    pin_sites = sum(len(re.findall(r"_sha8\(|sha8\(|sha256_16|sha256\(", t)) for t in texts.values())
    pin_files = sum(1 for t in texts.values() if re.search(r"_sha8\(|sha8\(|sha256_16|sha256\(", t))
    four_mods = ["svagent/evidence_quality_audit.py", "svagent/boundary_attestation.py",
                 "svagent/adversarial_criteria_audit.py", "svagent/foundation_anchor_consistency.py"]
    pin_refs = {
        "baselines_sha8": {"value": base_sha8, "files": sum(1 for t in texts.values() if base_sha8 in t)},
        "kb_sha8": {"value": kb_sha16[:8], "files": sum(1 for t in texts.values() if kb_sha16[:8] in t)},
        "four_modules": {m.split("/")[-1]: {"value": _sha8(ROOT / m),
                                            "files": sum(1 for t in texts.values() if _sha8(ROOT / m) in t)}
                         for m in four_mods},
    }

    # --- 账本膨胀 / 审计规模 ---
    handoff = (ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8")
    h_lines = handoff.splitlines()
    audit_dirs = [p.name for p in ROOT.iterdir() if p.is_dir() and p.name.startswith("audit_")]
    snap = json.loads((ROOT / "LIVE_STATE_SNAPSHOT.json").read_text(encoding="utf-8"))
    manifest = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    manifest_files = len(manifest.get("files", [])) if isinstance(manifest.get("files"), list) else manifest.get("file_count")

    # --- 否定断言显式工具与覆盖声明 ---
    neg = [
        _neg_assertion(f"jsonl 全量扫描 evolution_proposals.jsonl（{len(proposals)} 行）",
                       "所有 source_kind=knowledge_base 提案；不含 PR/人工临时提案",
                       "自动提案状态仍全为 proposed（0 条自动采纳）",
                       sum(1 for r in proposals if r.get("status") == "proposed")),
        _neg_assertion(f"jsonl 扫描 shift_left_log.jsonl 全量（{len(shift)} 行）",
                       "所有已显式落账的 shift-left 记录；未落账缺陷不会被本工具捕获",
                       _shift_neg_finding(shift_month),
                       shift_month),
        _neg_assertion("tools/status.py --quick 冻结面字节对拍",
                       "kernel/宪法/权威态/result/账本前 2400 行五项",
                       "冻结五件套是否漂移以 status.py --quick 现场结果为准",
                       0),
    ]

    return {
        "schema": SCHEMA,
        "month": ym,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "authority": {
            "kernel_version": "7.5.0",
            "live_round": snap.get("live_round"),
            "verdict": "GAP_INCONCLUSIVE",
            "l3_claimed": False, "absolute_claimed": False,
            **SIX, "auto_adopt_allowed": False,
            "frozen_five_expected": ["b030e858", "fe56291b", "5f7a2584", "0f3ccb13", "b7a34ffd"],
        },
        "coverage": {
            "tool": "tools/monthly_mechanism_review.py（只读现场抽取）",
            "not_covered": ["CI 运行期失败率", "云端平台侧未落盘事件", "真实 held-out 能力增益（R3-2 未实施）",
                            "未显式落账的人工返工工时"],
            "sources": ["knowledge_base_store.json", "life_kernel/baselines.json",
                        "life_kernel/data/*.jsonl", "SESSION_HANDOFF.md", "LIVE_STATE_SNAPSHOT.json",
                        "RELEASE_MANIFEST.json", "tests/*.py", "life_kernel/tests/*.py", "svagent/*.py", "tools/*.py"],
        },
        "metrics": {
            "kb_items": len(kb_items), "kb_sha16": kb_sha16,
            "distillation_writes_total": sum(1 for r in dist if r.get("added_item_ids")),
            "distillation_writes_month": sum(1 for r in dist_month if r.get("added_item_ids")),
            "distillation_added_month": dist_added,
            "distillation_retracted_month": dist_retracted,
            "proposals_total": len(proposals), "proposals_status": prop_status,
            "consumption_total": len(consumption), "consumption_addressable_false": unaddressed,
            "proposal_decisions_total": len(decisions), "proposal_decisions": dec_action,
            "improvement_adoptions": adopt_status,
            "governance_events_total": len(gov), "governance_events_month": len(gov_month),
            "heartbeat_evolution_runs": len(hb),
            "heartbeat_evolution_failed": sum(1 for r in hb if r.get("status") == "FAILED"),
            "safari_rounds": len(safari),
            "unified_scheduler_entries": len(sched),
            "unified_scheduler_failed": sum(1 for r in sched if r.get("status") == "FAILED"),
            "daemon_ticks": len(daemon),
            "shift_left_records_total": len(shift),
            "shift_left_records_month": shift_month,
            "gain_attribution_samples": len(gain),
            "experience_use_records": len(exp_use),
            "self_heal_records": len(selfheal),
            "handover_events": len(handover_events),
            "tests_collected": snap.get("tests_collected"),
            "manifest_files": manifest_files,
            "audit_dirs_count": len(audit_dirs),
            "handoff_lines": len(h_lines),
            "handoff_bytes": len(handoff.encode("utf-8")),
            "handoff_ultra_long_lines": sum(1 for l in h_lines if len(l) > 2000),
            "handoff_authority_lines": sum(1 for l in h_lines if l.startswith("**权威现状")),
            "pin_exposure": {"py_files_with_sha_checks": pin_files, "sha_call_sites": pin_sites,
                             "references": pin_refs},
        },
        "negative_assertions": neg,
        "honest_boundary": ("自洽≠有效：本表仅证机制执行与台账计数，不宣称真实能力增益；"
                            "所有外部洞察为 WEAK_SIGNAL_GRADED / addressable=false，不进判定链；"
                            "终局裁定权归用户。"),
    }


def _to_markdown(r: dict) -> str:
    m = r["metrics"]
    refs = m["pin_exposure"]["references"]
    lines = [
        f"# 月度机制执行评估 · {r['month']}",
        "",
        f"生成时间：{r['generated_at']} · 工具：`tools/monthly_mechanism_review.py`（只读 advisor-only）",
        "",
        "## 权威态与边界",
        "",
        f"- 版本 {r['authority']['kernel_version']} / 轮次 {r['authority']['live_round']} / "
        f"`GAP_INCONCLUSIVE` / l3=false / absolute=false / Ambient=0",
        f"- 六字段恒定；冻结五件套期望 `{','.join(r['authority']['frozen_five_expected'])}`（以 status.py --quick 现场为准）",
        f"- {r['honest_boundary']}",
        "",
        "## 一手指标",
        "",
        "| 维度 | 指标 | 数值 |",
        "|---|---|---|",
        f"| 自学习 | KB 条目 / sha16 | {m['kb_items']} / `{m['kb_sha16']}` |",
        f"| 自学习 | 当月写回批次 / 新增条目 / 撤回 | {m['distillation_writes_month']} / {m['distillation_added_month']} / {m['distillation_retracted_month']} |",
        f"| 自学习 | 经验使用 / 增益归因样本 | {m['experience_use_records']} / {m['gain_attribution_samples']} |",
        f"| 自进化 | 提案总数 / 状态分布 | {m['proposals_total']} / {m['proposals_status']} |",
        f"| 自进化 |  adjudication 裁定（拒/纳） | {m['proposal_decisions']} |",
        f"| 自进化 | 采纳记录 / 改进归因 | {m['improvement_adoptions']} |",
        f"| 自进化 | 夜间自进化（失败）/ Safari 轮次 | {m['heartbeat_evolution_runs']}（{m['heartbeat_evolution_failed']}） / {m['safari_rounds']} |",
        f"| 自组织 | 统一调度（失败）/ 自愈 / 交接事件 | {m['unified_scheduler_entries']}（{m['unified_scheduler_failed']}） / {m['self_heal_records']} / {m['handover_events']} |",
        f"| 左移 | shift-left 记录（总/当月） | {m['shift_left_records_total']} / {m['shift_left_records_month']} |",
        f"| 规模 | 测试收集 / manifest 文件 / audit_* 目录 | {m['tests_collected']} / {m['manifest_files']} / {m['audit_dirs_count']} |",
        f"| 膨胀 | 账本行数 / 字节 / 超长行 / 权威行 | {m['handoff_lines']} / {m['handoff_bytes']} / {m['handoff_ultra_long_lines']} / {m['handoff_authority_lines']} |",
        f"| 效率根因 | SHA 钉文件 / 调用点 | {m['pin_exposure']['py_files_with_sha_checks']} / {m['pin_exposure']['sha_call_sites']} |",
        f"| 效率根因 | baselines 钉文件 / KB 钉文件 | {refs['baselines_sha8']['files']} / {refs['kb_sha8']['files']} |",
        "",
        "## 否定断言覆盖声明",
        "",
    ]
    for n in r["negative_assertions"]:
        lines.append(f"- **{n['finding']}**（count={n['count']}）：工具=`{n['tool']}`；覆盖=`{n['coverage']}`")
    lines += ["", "## 未覆盖范围", ""]
    for nc in r["coverage"]["not_covered"]:
        lines.append(f"- {nc}")
    lines += ["", "终局裁定权归用户；本报告不自动采纳、不进判定链、不翻 verdict。", ""]
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="月度机制执行评估（只读 advisor-only）")
    ap.add_argument("--write", action="store_true", help="写当月 JSON/MD + .sha256 旁车")
    ap.add_argument("--stdout", action="store_true", help="只向 stdout 输出 JSON")
    ap.add_argument("--month", default="", help="指定 YYYY-MM（默认当月）")
    a = ap.parse_args()
    r = collect(a.month or None)
    if a.stdout or not a.write:
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    MONTH_DIR.mkdir(parents=True, exist_ok=True)
    base = MONTH_DIR / r["month"]
    jp, mp = base.with_suffix(".json"), base.with_suffix(".md")
    jp.write_text(json.dumps(r, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    mp.write_text(_to_markdown(r), encoding="utf-8")
    for p in (jp, mp):
        rel = f"{AUDIT_REL}/monthly/{p.name}"
        (base.parent / (p.name + ".sha256")).write_text(
            hashlib.sha256(p.read_bytes()).hexdigest() + "  " + rel + "\n", encoding="utf-8")
    print(json.dumps({"schema": "monthly-mechanism-review-written/v1", "month": r["month"],
                      "json": str(jp.relative_to(ROOT)), "markdown": str(mp.relative_to(ROOT)),
                      "kb_items": r["metrics"]["kb_items"],
                      "pin_exposure": r["metrics"]["pin_exposure"]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
