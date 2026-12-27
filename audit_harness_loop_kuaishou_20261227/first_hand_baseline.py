#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S827 分析前一手基线：本仓在借鉴落地前「归因/共因/修复倾向/受控修改/独立验证集」现状。

只读、不写盘（除本目录 baseline.json + 旁车），不联网、不 spawn、不读凭据。
负面断言覆盖律：每个「无/0」都先声明扫描范围与工具（rglob 全仓文本 + 指定文件逐行），
命中即如实记录（如 harness_loop 词形命中既有旧报告，不算新机制）。
"""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = Path(__file__).resolve().parent
SKIP_DIRS = {"__pycache__", ".pytest_cache", "node_modules"}
SELF_REL = "audit_harness_loop_kuaishou_20261227"

TERMS = ["共因", "分类约束", "修复倾向", "受控修改", "独立 Bad Case", "分层修改",
         "co_cause", "co-cause", "共因归并", "repair_tendency", "modification_tier",
         "Golden 回归集", "golden 回归集", "归因三步", "独立 BadCase 集"]


def _text_files():
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix not in (".py", ".md", ".json", ".txt", ".yml"):
            continue
        if any(part in SKIP_DIRS for part in p.parts):
            continue
        if p.relative_to(ROOT).as_posix().startswith(SELF_REL):
            continue
        yield p


def _term_scan():
    hits = {t: [] for t in TERMS}
    for p in _text_files():
        try:
            s = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for t in TERMS:
            if t in s:
                hits[t].append(p.relative_to(ROOT).as_posix())
    return {t: {"count": len(v), "files": v[:8]} for t, v in hits.items()}


def _jsonl(rel):
    p = ROOT / rel
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def _event_counts(rows):
    out = {}
    for r in rows:
        k = r.get("event") or r.get("status") or r.get("action_kind") or "UNKNOWN"
        out[k] = out.get(k, 0) + 1
    return out


def main() -> int:
    se = (ROOT / "tools/self_evolution_engine.py").read_text(encoding="utf-8")
    hb = (ROOT / "tools/heartbeat_evolution.py").read_text(encoding="utf-8")
    gov_rows = _jsonl("life_kernel/data/evolution_governance_log.jsonl")
    hb_rows = _jsonl("life_kernel/data/heartbeat_evolution_log.jsonl")
    kb_path = ROOT / "knowledge_base_store.json"
    kb_hits = {}
    if kb_path.exists():
        kb_text = kb_path.read_text(encoding="utf-8", errors="ignore")
        for t in ["共因", "修复倾向", "受控修改", "分类约束", "Golden 回归集", "独立 Bad Case"]:
            kb_hits[t] = kb_text.count(t)

    se_src = se.splitlines()
    split_line = next((i + 1 for i, l in enumerate(se_src) if "dev, heldout = pairs[:m // 2]" in l), None)
    detect_line = next((i + 1 for i, l in enumerate(se_src) if "def detect_failure_modes(" in l), None)

    baseline = {
        "schema": "harness_loop_borrow_baseline_v1",
        "probe_exists_at_lock": (ROOT / "tools/harness_loop_attribution.py").exists(),
        "guard_test_exists_at_lock": (ROOT / "tests/test_harness_loop_attribution_20261227.py").exists(),
        "scan": {
            "scope": "全仓 .py/.md/.json/.txt/.yml（排除 __pycache__ 与本轮审计目录）rglob 逐文件 in 子串",
            "terms": _term_scan(),
            "knowledge_base_term_counts": kb_hits,
            "note": "词形命中只作去重参考；是否已有机制以代码入口/接线为准（见 gaps）。"
        },
        "ledger_snapshot": {
            "governance_rows": len(gov_rows),
            "governance_event_counts": _event_counts(gov_rows),
            "heartbeat_evolution_rows": len(hb_rows),
            "heartbeat_action_counts": _event_counts(hb_rows),
        },
        "existing_structure": {
            "self_evolution_engine_functions": re.findall(r"^def (\w+)\(", se, re.M),
            "self_evolution_engine_lines": len(se_src),
            "dev_heldout_split_line": split_line,
            "dev_heldout_split_source": "dev, heldout = pairs[:m // 2], pairs[m // 2:]",
            "detect_failure_modes_line": detect_line,
            "heartbeat_calls_search_and_judge": "SE.search_and_judge(pairs, baseline, extra_rules=extra_rules)" in hb,
            "heartbeat_file_lines": len(hb.splitlines()),
        },
        "gaps": {
            "G1_no_module_classification_constraint": {
                "fact": "detect_failure_modes 输出扁平 mode 列表（mode+count+evidence+action），无「先收敛到 ≤2 模块」的分类约束步骤",
                "evidence": f"tools/self_evolution_engine.py:{detect_line} detect_failure_modes 返回项仅含 mode/count/evidence/action",
            },
            "G2_no_co_cause_merge": {
                "fact": "无按 (模块,失效机制,触发条件) 聚合的共因归并，也无「单例=特例不得按共因修复」判据",
                "evidence": "词形扫描 共因/共因归并/co_cause=0；self_evolution_engine 无聚合函数",
            },
            "G3_no_repair_tendency_guard": {
                "fact": "无「加 Prompt 约束/调大上限/加重试」倾向护栏；模型式递归提案的修复层选择不受确定性约束",
                "evidence": "词形扫描 修复倾向/repair_tendency=0",
            },
            "G4_no_modification_tiering": {
                "fact": "无按影响范围分层的修改权限判定（文本类可改 vs Context/Memory/策略须人工）；现有门禁是全局冻结面",
                "evidence": "词形扫描 受控修改/分层修改/modification_tier=0",
            },
            "G5_no_independent_eval_set_disjoint_check": {
                "fact": "验证无「评估集不得与分析/归因集重叠」的确定性检查；search_and_judge 每夜对同一 pairs 列表重新二等分（dev/heldout）",
                "evidence": f"tools/self_evolution_engine.py:{split_line} 每轮 pairs[:m//2] / pairs[m//2:]，无已用/未用隔离集",
            },
            "G6_no_trajectory_anomaly_preprocess": {
                "fact": "无「读取台账前先提取异常节点+初步归因+共性折叠」的前置处理层；detect_failure_modes 直接全量扫描行",
                "evidence": f"tools/self_evolution_engine.py:{detect_line} 全量遍历 governance/heartbeat 行构造 modes",
            },
            "G7_no_verification_three_checks": {
                "fact": "无「独立 Bad Case 集改善 + 全量回归 + 稳定性指标（时延/成本）」三件套的结构化验证清单",
                "evidence": "词形扫描 独立 Bad Case / Golden 回归集=0；现有为全量 pytest + status --quick",
            },
        },
        "frozen_five": {
            "life_kernel/kernel.py": hashlib.sha256((ROOT / "life_kernel/kernel.py").read_bytes()).hexdigest()[:8],
            "life_kernel/constitution.json": hashlib.sha256((ROOT / "life_kernel/constitution.json").read_bytes()).hexdigest()[:8],
            "authoritative_state.json": hashlib.sha256((ROOT / "authoritative_state.json").read_bytes()).hexdigest()[:8],
            "audit_l3_gap_targeted/result.json": hashlib.sha256((ROOT / "audit_l3_gap_targeted/result.json").read_bytes()).hexdigest()[:8],
        },
    }
    (D / "baseline.json").write_text(json.dumps(baseline, ensure_ascii=False, indent=2) + "\n",
                                     encoding="utf-8")
    for f in (D / "baseline.json", Path(__file__)):
        h = hashlib.sha256(f.read_bytes()).hexdigest()
        f.with_name(f.name + ".sha256").write_text(f"{h}  {f.name}\n", encoding="utf-8")
    print(json.dumps({
        "terms_nonzero": {k: v["count"] for k, v in baseline["scan"]["terms"].items() if v["count"]},
        "governance_rows": len(gov_rows),
        "split_line": split_line,
        "probe_exists": baseline["probe_exists_at_lock"],
    }, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
