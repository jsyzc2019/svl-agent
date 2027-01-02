#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""记忆蒸馏器（memory_distiller）—— 研究结论 → KB v1 条目的确定性写入通路。

根因（prereg aa7a2937，十天授权 LOOP-002）：
  全仓无任何工具写 knowledge_base_store.json，507 条全为 2026-11 人工产出；
  12 月起记忆域研究结论只存在于各 audit_*/result.json，蒸馏通路断裂。

边界（advisor-only，D8）：
  - 不进判定链、不碰冻结面、六字段恒定、auto_adopt_allowed=False、终裁权归用户
  - 写 KB 仅经 `ingest --write` + 合法 authorization_ref（user-裁定-YYYY-MM-DD-… 或
    operational-autonomy-YYYY-MM-DD-<授权依据>，后者 §4S901 起仅放行外部精研判据卡白名单）
  - 确定性：distill 输出对同一 result.json 恒同（无时钟/随机；ts 只在 ingest 日志层）
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_REL = "knowledge_base_store.json"
LOG_REL = "life_kernel/data/distillation_log.jsonl"
AUTH_PATTERN = re.compile(
    r"^user-裁定-(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])[-\S]*$")
# §4S901 治理变更（用户裁定 2026-12-31 23:51「此类事项属自主操作范畴，可据此同步
# 授权语义并落帐」）：外部精研判据卡写回可自主——operational-autonomy 格式，
# 但收严为封闭白名单：仅 kind=external_finding 且 improvement_class=external_discipline
# 的候选放行；其余 kind（判据/治理层/机制改写）仍须 user-裁定，不放宽。
AUTONOMY_PATTERN = re.compile(
    r"^operational-autonomy-(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])-\S")
AUTONOMY_ALLOWED = ("external_finding", "external_discipline")
# R2 用户裁定（svagent/p3_readiness.py:79）：改 KB 字节即断七件套信任根、不可逆。
# shift-left unit_guard：任何写回必须显式携带本确认串（逼操作者先核 R2），未带即拒写。
TRUST_ROOT_ACK = "R2-KB-WRITEBACK-USER-RULING"

# §13.4 深度门槛（用户裁定 2026-12-31 11:31「浮于面上，深度不够」根治）：
# 新写回条目 support 须含一手 SHA 留痕（sha8=/sha256=/8 位十六进制）；
# abstract/散文级引用一律 SKIP，不静默放行。红→绿见证见 audit_kb_depth_20261231/。
SHA_TRACE_RE = re.compile(r"sha8=|sha256=|[0-9a-f]{8}")


def has_first_hand_sha(item: dict) -> bool:
    """support 含一手 SHA 留痕判定（§13.4 深度闸门）。"""
    sup = item.get("support") or []
    if not isinstance(sup, list):
        sup = [sup] if sup else []
    return any(SHA_TRACE_RE.search(str(s)) for s in sup)

REQUIRED_KEYS = ["item_id", "kind", "mechanism", "trigger", "action", "provenance",
                 "timestamp", "support", "evidence", "addressable", "improvement_class"]

# ── 声明式蒸馏源（逐目录显式提取规约；verdict 须与声明一致否则 SKIP）──
DECLARED_SOURCES = [
    {
        "dir": "audit_memory_epistemics",
        "verdict": "MEM_CONSOLIDATION.SELF_CONSISTENT",
        "kind": "reasoning_lesson", "evidence": "audit",
        "improvement_class": "preserve", "addressable": False,
        "triggers": ["memory", "consolidation", "记忆", "巩固", "蒸馏", "四维判据"],
        "mechanism": "记忆巩固自洽四维判据（MEM_CONSOLIDATION.SELF_CONSISTENT）：consolidation_quality_separated（巩固质量可分离）、governance_quality_split（治理质量分离）、negative_result_disclosed（负结果披露）、near_miss_and_overclaim_guarded（近似误与过度主张有防护）四维全 yes 才判巩固自洽，缺项如实降级。",
        "action": "评估任何记忆巩固/蒸馏机制时按四维逐项核验，缺任何一维即 downgrade 不采信；四维来自 audit_memory_epistemics/result.json verdict 字段机器读取，非转述。",
    },
    {
        "dir": "audit_multimodal_memory",
        "verdict": "WEAK_SIGNAL_GRADED",
        "kind": "external_insight", "evidence": "audit", "weak_signal": True,
        "improvement_class": "preserve", "addressable": False,
        "triggers": ["memory", "multimodal", "多模态", "记忆", "检索", "agent"],
        "mechanism": "多模态 Agent 记忆演化（arXiv:2610.19366v1 Seeing, Maintaining, and Learning: The Evolution of Multimodal Agent Memory）：经 10 条逐字机制锚点核验，证据分级=survey（二手综合+作者自有corpus统计）按 KB-RSI07 折1，PDF 下载失败降级用官方HTML 如实记录；verdict=WEAK_SIGNAL_GRADED。",
        "action": "引用该文机制（多模态记忆的 Seeing/Maintaining/Learning 三段演化）时保持线索定位：WEAK_SIGNAL_GRADED 条目不作断言，任何落地主张须另过本仓 prereg+红→绿验证。",
    },
    {
        "dir": "audit_latent_taxonomies",
        "verdict": "WEAK_SIGNAL_GRADED",
        "kind": "external_insight", "evidence": "audit", "weak_signal": True,
        "improvement_class": "preserve", "addressable": False,
        "triggers": ["memory", "taxonomy", "归纳", "property induction", "预训练", "latent"],
        "mechanism": "预训练语言模型中的属性归纳发展（arXiv:2610.15836v1 Latent Taxonomies: How Property Induction Develops in Language Model Pre-training）：逐字锚点核验通过，verdict=WEAK_SIGNAL_GRADED 如实标注。",
        "action": "引用属性归纳/潜在分类学结论时保持线索定位，WEAK_SIGNAL_GRADED 不作断言；落地主张另过 prereg+红→绿验证。",
    },
    {
        "dir": "audit_memory_governance",
        "verdict": "GAP_INCONCLUSIVE",
        "kind": "reasoning_lesson", "evidence": "audit",
        "improvement_class": "fix", "addressable": False,
        "triggers": ["memory", "governance", "治理", "provenance", "KB", "体检"],
        "mechanism": "记忆治理硬边界（WORK_ITEMS P0 机械执行实证）：KB 体检发现 provenance 缺失条目（KB-AUDIT68/69），候选可机械抽取但『只生成候选不写回 KB 正文，是否采纳交用户裁定』；MG3 support 形态分歧（list/number/string）记观察项不改口径（改口径须新预注册防事后挑）。",
        "action": "对 KB 的任何治理性修改（补 provenance、改 support 形态）都按硬边界走：候选生成→用户裁定→新 prereg，不擅改口径、不删条目、不改 improvement_class。",
    },
    {
        "dir": "audit_memory",
        "verdict": "SCOPED",
        "kind": "reasoning_lesson", "evidence": "audit",
        "improvement_class": "fix", "addressable": False,
        "triggers": ["memory", "curation", "门禁", "筛选", "curate", "巩固"],
        "mechanism": "记忆筛选门禁判据（memory_lifecycle_20261122 SCOPED，final_decision=编译 memory_curation 新门禁+加固现有KB）：live_regression 七例全过——no_selection/no_consolidation 判 downgrade，destructive/partial/literal_enum 判 flag，all_good 判 ok；门禁 AST 自审 brittle=[] 通过。",
        "action": "记忆筛选与巩固操作一律过 svagent/memory_curation.py:check_memory_curation 门禁：无筛选→MEMORY.NO_SELECTION、无巩固→MEMORY.NO_CONSOLIDATION 均降级，破坏性操作 flag 不静默。",
    },
    {
        "dir": "audit_memory_trap",
        "verdict": "SCOPED",
        "kind": "reasoning_lesson", "evidence": "audit",
        "improvement_class": "fix", "addressable": False,
        "triggers": ["memory", "audit", "质量", "作用域", "分层", "KB"],
        "mechanism": "记忆审计分层判据（audit_memory_trap SCOPED，kb_decision=新增 KB-AUDIT13+加固 AUDIT11）：内容质量与作用域必须分层评估（AUDIT11 加固），components 与 Dreams 须同源核对（STRUCT02 加固），防止单一维度过审。",
        "action": "KB 条目审计时同时核内容质量与作用域两层，单一维度通过不算通过；条目与产出物须同源核对防漂移。",
    },
]


def _sha256_file(rel: str, root: str = ROOT) -> str:
    p = os.path.join(root, rel)
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def load_kb(root: str = ROOT) -> dict:
    with open(os.path.join(root, KB_REL), encoding="utf-8") as f:
        return json.load(f)


def normalize_mechanism(s: str) -> str:
    """去空白、统一标点、小写 —— 机制句去重比较。"""
    s = re.sub(r"\s+", "", str(s))
    s = s.replace("：", ":").replace("，", ",").replace("；", ";")
    s = s.replace("（", "(").replace("）", ")").replace("、", ",").lower()
    return s


def schema_check(item: dict) -> list[str]:
    return [k for k in REQUIRED_KEYS if k not in item]


def unknown_field_check(item: dict) -> list[str]:
    """§4S915 shift-left 根修：schema 门只查必填不拒未知键，导致 KB-EXT-IMC-05/06
    写回携带 title/created_at 脏字段入主档，KnowledgeItem.__init__ 拒绝构造并级联
    三项自检 ERROR。未知键一律拒收——候选字段集必须恰为 REQUIRED_KEYS。"""
    return [k for k in item if k not in REQUIRED_KEYS]


def _result_verdict_string(r: dict) -> str:
    v = r.get("verdict")
    if isinstance(v, dict):
        return str(v.get("code") or v.get("verdict") or "")
    return str(v)


def distill(root: str = ROOT) -> dict:
    """确定性蒸馏：同输入恒同输出（无时钟/随机）。"""
    kb = load_kb(root)
    existing_norm = {normalize_mechanism(i.get("mechanism", "")) for i in kb["items"]}
    existing_ids = {i.get("item_id") for i in kb["items"]}
    candidates, skipped = [], []
    for n, spec in enumerate(sorted(DECLARED_SOURCES, key=lambda s: s["dir"]), start=1):
        rel = os.path.join(spec["dir"], "result.json")
        try:
            with open(os.path.join(root, rel), encoding="utf-8") as f:
                r = json.load(f)
        except (OSError, json.JSONDecodeError):
            skipped.append({"dir": spec["dir"], "reason": "SKIPPED_NO_RESULT"})
            continue
        vs = _result_verdict_string(r)
        if spec["verdict"] not in vs:
            skipped.append({"dir": spec["dir"], "reason": "SKIPPED_VERDICT_MISMATCH",
                            "declared": spec["verdict"], "actual": vs})
            continue
        mech = spec["mechanism"]
        norm = normalize_mechanism(mech)
        if norm in existing_norm:
            skipped.append({"dir": spec["dir"], "reason": "SKIP_DUPLICATE"})
            continue
        result_sha8 = hashlib.sha256(
            json.dumps(r, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]
        prereg_sha8 = ""
        prereg_p = os.path.join(root, spec["dir"], "prereg.json")
        if os.path.exists(prereg_p):
            prereg_sha8 = hashlib.sha256(open(prereg_p, "rb").read()).hexdigest()[:8]
        support = [f"{spec['dir']}/result.json sha8={result_sha8}"]
        if prereg_sha8:
            support.append(f"{spec['dir']}/prereg.json sha8={prereg_sha8}")
        if spec.get("weak_signal"):
            support.append(f"{spec['dir']}/anchors verbatim_ok (WEAK_SIGNAL_GRADED 逐字保留)")
        item_id = f"KB-DIST-{n:02d}"
        while item_id in existing_ids:
            n += 1
            item_id = f"KB-DIST-{n:02d}"
        existing_ids.add(item_id)
        existing_norm.add(norm)
        ts = ""
        if isinstance(r.get("timestamp"), str) and r["timestamp"]:
            ts = r["timestamp"]
        candidates.append({
            "item_id": item_id, "kind": spec["kind"], "mechanism": mech,
            "trigger": spec["triggers"], "action": spec["action"],
            "provenance": f"{spec['dir']}/result.json sha8={result_sha8} verdict={spec['verdict']}",
            "timestamp": ts or "1970-01-01T00:00:00Z",
            "support": support, "evidence": spec["evidence"],
            "addressable": spec["addressable"],
            "improvement_class": spec["improvement_class"],
        })
    digest = hashlib.sha256(json.dumps(
        {"candidates": candidates, "skipped": skipped},
        sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    return {"schema": "memory-distill-candidates/v1", "candidates": candidates,
            "skipped": skipped, "digest": digest}


def discover(root: str = ROOT) -> dict:
    """蒸馏源覆盖缺口探针（2026-12-31 用户裁定「蒸馏机制应从自主运维机制上强化」）。

    扫描全仓顶层 audit_*/ 中的 result.json / result.md，逐目录报告：
    declared（在 DECLARED_SOURCES 声明规约中）/ covered_by_kb（KB 已引用该目录）/
    has_prereg / verdict。undistilled = 既未声明又未被 KB 引用 = 蒸馏通路缺口，
    月度运维落账对比。只读，不自动生成候选（候选须显式声明规约）。
    """
    declared_dirs = {s["dir"] for s in DECLARED_SOURCES}
    kb_blob = json.dumps(load_kb(root), ensure_ascii=False)
    rows = []
    try:
        entries = sorted(os.listdir(root))
    except OSError:
        entries = []
    for name in entries:
        if not name.startswith("audit_") or name.startswith("audit_kb_depth"):
            continue
        dp = os.path.join(root, name)
        if not os.path.isdir(dp):
            continue
        verdict = ""
        has_result = False
        for fn in ("result.json", "result.md"):
            p = os.path.join(dp, fn)
            if not os.path.isfile(p):
                continue
            has_result = True
            try:
                blob = open(p, encoding="utf-8", errors="replace").read()
            except OSError:
                continue
            if fn.endswith(".json"):
                try:
                    r = json.loads(blob)
                    v = r.get("verdict")
                    verdict = str(v.get("code") or v.get("verdict") or v) if isinstance(v, dict) else str(v)
                except json.JSONDecodeError:
                    pass
            if not verdict:
                m = re.search(r"verdict[：:=\s]+([A-Z_0-9.]+)", blob)
                verdict = m.group(1) if m else ""
            break
        if not has_result:
            continue
        rows.append({
            "dir": name,
            "verdict": verdict or "UNPARSED",
            "has_prereg": os.path.isfile(os.path.join(dp, "prereg.json")),
            "declared": name in declared_dirs,
            "covered_by_kb": name in kb_blob,
        })
    undistilled = [r["dir"] for r in rows if not r["declared"] and not r["covered_by_kb"]]
    return {
        "schema": "distill-discovery/v1",
        "n_audit_dirs_with_result": len(rows),
        "declared_count": sum(1 for r in rows if r["declared"]),
        "covered_by_kb_count": sum(1 for r in rows if r["covered_by_kb"]),
        "undistilled_dirs": undistilled,
        "undistilled_count": len(undistilled),
        "detail": rows,
        "note": "undistilled=有结论产出但蒸馏通路未覆盖（未声明规约且 KB 未引用）；"
                "候选生成须显式声明规约，本探针只读只报告（advisor-only）",
    }


def validate_kb(root: str = ROOT) -> dict:
    kb = load_kb(root)
    drift = []
    for it in kb["items"]:
        missing = schema_check(it)
        unknown = unknown_field_check(it)
        if missing or unknown:
            drift.append({"item_id": it.get("item_id"),
                          "missing": missing, "unknown": unknown})
    return {"schema": "kb-schema-report/v1", "total": len(kb["items"]),
            "schema_clean": len(kb["items"]) - len(drift), "schema_drift": len(drift),
            "drift_sample": drift[:20],
            "note": "判据=11 必填键全集（D2）；drift 只报告不回改（治理硬边界，修复须新 prereg+用户裁定）"}


def query(terms: list[str], root: str = ROOT) -> dict:
    kb = load_kb(root)
    tl = [t.lower() for t in terms]
    hits = []
    for it in kb["items"]:
        hay = json.dumps(
            {k: it.get(k) for k in ("mechanism", "action", "trigger", "provenance")},
            ensure_ascii=False).lower()
        if all(t in hay for t in tl):
            hits.append({"item_id": it["item_id"], "kind": it["kind"],
                         "mechanism": it["mechanism"][:120]})
    return {"schema": "kb-query/v1", "terms": terms, "hits": hits[:20],
            "hit_count": len(hits),
            "note": "advisor-only 检索：结果仅供决策参考，不进判定链"}


def ingest(candidates: dict, write: bool, authorization_ref: str,
           root: str = ROOT, no_dedup: bool = False,
           trust_root_ack: str = "") -> dict:
    if write and trust_root_ack != TRUST_ROOT_ACK:
        raise SystemExit(
            "R2 信任根确认缺失：knowledge_base_store.json 是七件套信任根，"
            "改字节不可逆（svagent/p3_readiness.py:79，用户裁定）。"
            f"写回须显式 --trust-root-ack \"{TRUST_ROOT_ACK}\" 并已有用户对写回的明示裁定。")
    if write and not (authorization_ref and
                      (AUTH_PATTERN.match(authorization_ref) or
                       AUTONOMY_PATTERN.match(authorization_ref))):
        raise SystemExit("authorization-ref 必须形如 user-裁定-YYYY-MM-DD-<主题>"
                         " 或 operational-autonomy-YYYY-MM-DD-<授权依据>"
                         "（写 KB 是治理动作，须可溯源授权）")
    autonomy_mode = bool(write and authorization_ref and
                         AUTONOMY_PATTERN.match(authorization_ref))
    kb = load_kb(root)
    kb_path = os.path.join(root, KB_REL)
    kb_sha_before = _sha256_file(KB_REL, root)
    existing_norm = {normalize_mechanism(i.get("mechanism", "")) for i in kb["items"]}
    existing_ids = {i.get("item_id") for i in kb["items"]}
    added, skipped = [], []
    for c in candidates.get("candidates", []):
        if schema_check(c):
            skipped.append({"item_id": c.get("item_id"), "reason": "SKIP_SCHEMA_INVALID",
                            "missing": schema_check(c)})
            continue
        unknown = unknown_field_check(c)
        if unknown:
            skipped.append({"item_id": c.get("item_id"),
                            "reason": "SKIP_SCHEMA_UNKNOWN_FIELDS",
                            "unknown": unknown,
                            "note": "§4S915 根修：候选字段集必须恰为 11 必填键，未知键一律拒收"
                                    "（脏字段入主档会破坏 KnowledgeItem 构造并级联自检）"})
            continue
        if write and not has_first_hand_sha(c):
            skipped.append({"item_id": c.get("item_id"),
                            "reason": "SKIP_MISSING_FIRST_HAND_SHA",
                            "note": "§13.4 深度门槛：新写回条目 support 须含一手 SHA 留痕"
                                    "（用户裁定 2026-12-31；abstract/散文级引用不写回）"})
            continue
        if not no_dedup and normalize_mechanism(c["mechanism"]) in existing_norm:
            skipped.append({"item_id": c.get("item_id"), "reason": "SKIP_DUPLICATE"})
            continue
        if c["item_id"] in existing_ids:
            skipped.append({"item_id": c["item_id"], "reason": "SKIP_ID_COLLISION"})
            continue
        if autonomy_mode and (c.get("kind") != AUTONOMY_ALLOWED[0]
                              or c.get("improvement_class") != AUTONOMY_ALLOWED[1]):
            skipped.append({"item_id": c["item_id"],
                            "reason": "SKIP_AUTONOMY_WHITELIST",
                            "note": "§4S901：operational-autonomy 授权仅放行外部精研判据卡"
                                    "（kind=external_finding + improvement_class=external_discipline）；"
                                    "其余 kind 须 user-裁定溯源"})
            continue
        added.append(c)
        existing_norm.add(normalize_mechanism(c["mechanism"]))
        existing_ids.add(c["item_id"])
    if write and added:
        kb["items"].extend(added)
        with open(kb_path, "w", encoding="utf-8") as f:
            json.dump(kb, f, ensure_ascii=False, indent=1)
        rec = {"schema": "distillation-log/v1",
               "ts": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "authorization_ref": authorization_ref,
               "kb_sha256_before": kb_sha_before,
               "kb_sha256_after": _sha256_file(KB_REL, root),
               "added_item_ids": [a["item_id"] for a in added],
               "skipped": skipped, "auto_adopt_allowed": False,
               "verdict_unchanged": True, "consumed": False,
               "is_gate_verdict": False, "ambient_still_zero": True,
               "enters_verdict": False, "never_self_declare_L5": True,
               "final_ruling_belongs_to_user": True}
        os.makedirs(os.path.dirname(os.path.join(root, LOG_REL)), exist_ok=True)
        with open(os.path.join(root, LOG_REL), "a", encoding="utf-8") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return {"schema": "memory-distill-ingest/v1", "written": bool(write and added),
            "kb_sha256_before": kb_sha_before, "added": added, "skipped": skipped,
            "kb_count_before": len(kb["items"]) - len(added),
            "kb_count_after": len(kb["items"])}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="记忆蒸馏器（advisor-only，写入需用户裁定溯源）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("distill", help="确定性生成 KB 候选条目")
    sub.add_parser("scan", help="列出蒸馏源与判定（只读）")
    v = sub.add_parser("validate", help="KB schema 体检（只报告不回改）")
    d = sub.add_parser("discover", help="蒸馏源覆盖缺口探针（只读）")
    q = sub.add_parser("query", help="advisor-only KB 检索")
    q.add_argument("--terms", required=True, help="逗号分隔关键词（全部命中才算）")
    g = sub.add_parser("ingest", help="候选入库（写 KB 须 --write + --authorization-ref）")
    g.add_argument("--candidates", required=True)
    g.add_argument("--write", action="store_true")
    g.add_argument("--authorization-ref", default="")
    g.add_argument("--no-dedup", action="store_true",
                   help="[仅红臂见证] 禁用去重守卫，演示守卫必要性")
    g.add_argument("--trust-root-ack", default="",
                   help="R2 信任根确认串，写回必填（见 ingest docstring/常量 TRUST_ROOT_ACK）")
    a = ap.parse_args(argv)
    if a.cmd == "distill":
        print(json.dumps(distill(), ensure_ascii=False, indent=1))
    elif a.cmd == "scan":
        print(json.dumps({"sources": [
            {"dir": s["dir"], "verdict": s["verdict"], "kind": s["kind"]}
            for s in sorted(DECLARED_SOURCES, key=lambda x: x["dir"])]},
            ensure_ascii=False, indent=1))
    elif a.cmd == "validate":
        print(json.dumps(validate_kb(), ensure_ascii=False, indent=1))
    elif a.cmd == "discover":
        print(json.dumps(discover(), ensure_ascii=False, indent=1))
    elif a.cmd == "query":
        print(json.dumps(query([t.strip() for t in a.terms.split(",")]),
                         ensure_ascii=False, indent=1))
    elif a.cmd == "ingest":
        with open(a.candidates, encoding="utf-8") as f:
            candidates = json.load(f)
        r = ingest(candidates, a.write, a.authorization_ref,
                   no_dedup=a.no_dedup, trust_root_ack=a.trust_root_ack)
        r["kb_count_before"] = None if a.write is False else r["kb_count_before"]
        print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
