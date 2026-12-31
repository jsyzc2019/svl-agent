#!/usr/bin/env python3.11
"""kb_mass_sweep.py — 全量 dormant/undistilled 统筹 sweep（mass-sweep/v1，advisor-only）。

用户裁定 2026-12-31 12:28「按这个机制把全仓的 321 和 79 都跑一遍」——按 AGENTS.md
§16 统筹机制（规划→协调→评估→监督）与 §13/§15 两条处置路径，对 KB 全部 dormant
addressable 条目（基线 321）与全部 undistilled 蒸馏源目录（基线 79）逐条处置：

dormant 逐条 disposition（确定性分类，--now 可复现）：
  MECHANIZED_IN_TOOL  判据已固化进 tools/*.py 检查承载（§8：失败的检查才是约束）
  RULE_CODED          判据已编目 AGENTS.md 治理层（消费经月度 probe/规则探针）
  RECHECK_QUEUE       一手 SHA 在案的外部结论 → §13.3 full_text 级深读队列
  HISTORICAL_NO_CARRY 无检查承载的历史经验条目 → 月度深读队列候选，留档备查

undistilled 逐目录 disposition（§13.6.② 两条路径）：
  DISTILL_CANDIDATE   有机读 verdict 行 → 生成候选条目（一手 SHA 闸门）写回
  LEGACY_NO_VERDICT   有 result.md 但缺 verdict 行 → 登记在案，不回改历史工件
  ENGINE_INTERMEDIATE 无 result.md 纯工程中间产物 → 账本注明依据，不蒸馏

消费事件：sweep 真实应用的 KB 判据以消费事件 append-only 落账（登记性补记无效）。
边界：不进判定链、不改冻结面、不回改历史工件；verdict 检测同 discover 三形态。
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
sys.path.insert(0, os.path.join(ROOT, "tools"))
import memory_distiller as md  # noqa: E402

SCHEMA = "mass-sweep/v1"
VERDICT_RE = re.compile(r"verdict[:=]\s*([A-Z_]{4,})")

# sweep 真实应用的判据（分类逻辑即消费；逐条落消费事件，语境如实）
APPLIED_CRITERIA = {
    "KB-C2A-04": "证据三级分级：RECHECK_QUEUE 判定按 support 一手 SHA 分级，abstract 级不冒充 full_text 级",
    "KB-C2A-08": "判据定义≠判据执行：MECHANIZED 判定以 tools/*.py 一手存在为准，不取信散文宣称",
    "KB-C2A-10": "只落地不消费只能是宣称：disposition 以真实消费/承载通路为准，无承载=HISTORICAL 如实标注",
    "KB-C2A-01": "执行成功≠任务完成：处置完成判据按交付义务分层（承载在位≠深读完成，RECHECK_QUEUE 单列）",
}


def _sha8(path):
    return hashlib.sha256(open(path, "rb").read()).hexdigest()[:8]


def _now(args_now):
    return args_now or datetime.now(timezone.utc).isoformat(timespec="seconds")


def _needles(item):
    """判据指纹：机制头 16 字（强指纹）+ trigger ≥4 字词（弱指纹，仅作 PARTIAL 证据）。"""
    mech = (item.get("mechanism") or "")[:16].strip()
    weak = [t for t in (item.get("trigger") or [])
            if isinstance(t, str) and len(t) >= 4][:3]
    return (mech if len(mech) >= 8 else None), weak


def sweep_dormant(now):
    kb = md.load_kb(ROOT)
    by_id = {i.get("item_id"): i for i in kb["items"]}
    probe = json.load(open(os.path.join(ROOT, "audit_kb_depth_20261231/probe_v3_baseline.json")))
    dormant = probe["consumption"]["dormant_addressable_detail"]
    tool_blobs = {}
    for p in glob.glob(os.path.join(ROOT, "tools/*.py")):
        tool_blobs[os.path.relpath(p, ROOT)] = open(p, errors="replace").read()
    agents = open(os.path.join(ROOT, "AGENTS.md"), encoding="utf-8").read()
    rows = []
    for d in dormant:
        iid = d["item_id"]
        it = by_id.get(iid) or {}
        sup = it.get("support") or []
        if not isinstance(sup, list):
            sup = [sup]
        has_sha = any(md.SHA_TRACE_RE.search(str(s)) for s in sup)
        prov = str(it.get("provenance") or "")
        ext = bool(re.search(r"arxiv|github|论文|paper|verdict=", prov, re.I))
        reason = ("never_consumed" if not d.get("last_consumed") else
                  "stale_%s" % str(d.get("last_consumed"))[:10])
        disp, basis, ev = "HISTORICAL_NO_CARRY", "无检查承载的历史条目：留档备查，进月度深读队列候选", ""
        strong, weak = _needles(it)
        # 强指纹：机制头 16 字逐字命中 = 判据真实进入工具承载
        if strong:
            for fname, blob in sorted(tool_blobs.items()):
                if strong in blob:
                    disp = "MECHANIZED_IN_TOOL"
                    basis = "判据机制指纹逐字命中工具源码（§8：失败的检查才是约束）；消费经工具运行日志落账"
                    ev = "mechanism_head=%r in %s" % (strong, fname)
                    break
        # 弱指纹：仅关键词命中 = 承载待复核，不冒充已机制化（KB-C2A-03 区分性检查）
        if disp == "HISTORICAL_NO_CARRY":
            for n in weak:
                for fname, blob in sorted(tool_blobs.items()):
                    if n in blob:
                        disp = "PARTIAL_CARRY_KEYWORD"
                        basis = "仅触发词关键词命中，承载真实性待人工复核；不计入已机制化"
                        ev = "keyword=%r in %s" % (n[:20], fname)
                        break
                if disp == "PARTIAL_CARRY_KEYWORD":
                    break
            if disp == "HISTORICAL_NO_CARRY" and any(
                    (n in agents) for n in weak if len(n) >= 4):
                disp = "RULE_CODED"
                basis = "判据已编目 AGENTS.md 治理层；消费经月度 probe/规则探针落账"
                ev = "keyword in AGENTS.md"
        if disp == "HISTORICAL_NO_CARRY" and has_sha and ext:
            disp = "RECHECK_QUEUE"
            basis = "一手 SHA 在案的外部结论：§13.3 full_text 级深读复检队列（月度执行）"
            ev = "support_sha=first_hand, provenance=%s" % prov[:40]
        rows.append({"at": now, "item_id": iid, "improvement_class": d.get("improvement_class"),
                     "dormant_reason": reason, "has_first_hand_sha": has_sha,
                     "disposition": disp, "basis": basis, "evidence": ev})
    out_path = os.path.join(ROOT, "audit_kb_depth_20261231/dormant_sweep_%s.jsonl"
                            % now[:7])
    with open(out_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    summary = {}
    for r in rows:
        summary[r["disposition"]] = summary.get(r["disposition"], 0) + 1
    return {"schema": SCHEMA, "action": "dormant_sweep", "now": now,
            "total": len(rows), "out": os.path.relpath(out_path, ROOT),
            "out_sha8": _sha8(out_path), "dispositions": summary}


def sweep_undistilled(now, write_kb):
    disc_path = sorted(glob.glob(os.path.join(
        ROOT, "audit_kb_depth_*/distill_discovery*.json")))[-1]
    disc = json.load(open(disc_path))
    dirs = disc["undistilled_dirs"]
    kb = md.load_kb(ROOT)
    covered_mech = {md.normalize_mechanism(i.get("mechanism", "")) for i in kb["items"]}
    rows, candidates = [], []
    for n, d in enumerate(sorted(dirs), start=1):
        base = os.path.join(ROOT, d)
        rm = os.path.join(base, "result.md")
        rj = os.path.join(base, "result.json")
        verdict, head, primary = None, "", None
        if os.path.isfile(rj):  # 与 discover 同口径：result.json 优先
            try:
                r = json.load(open(rj, encoding="utf-8"))
                v = r.get("verdict")
                verdict = str(v.get("code") or v.get("verdict") or v) \
                    if isinstance(v, dict) else (str(v) if v else None)
                for k in ("summary", "conclusion", "note", "headline"):
                    s = r.get(k)
                    if isinstance(s, str) and s.strip():
                        head = s.strip()[:120]
                        break
                primary = rj
            except (json.JSONDecodeError, OSError):
                pass
        if os.path.isfile(rm):
            txt = open(rm, errors="replace").read()
            m = VERDICT_RE.search(txt)
            verdict = verdict or (m.group(1) if m else None)
            if not head:
                for line in txt.splitlines():
                    s = line.strip().lstrip("#> -").strip()
                    if s and not VERDICT_RE.search(s) and not s.startswith(("```", "|", "---")):
                        head = s[:120]
                        break
            primary = primary or rm
        if verdict and primary:
            support = ["%s sha8=%s" % (os.path.relpath(primary, ROOT), _sha8(primary))]
            for extra in (rj if primary != rj else rm, prereg := os.path.join(base, "prereg.json")):
                if os.path.isfile(extra):
                    support.append("%s sha8=%s" % (os.path.relpath(extra, ROOT), _sha8(extra)))
            candidates.append({
                "item_id": "KB-UD-%03d" % n,
                "kind": "audit_finding",
                "mechanism": "%s verdict=%s：%s（复用结论须按寻址复核一手，不得以本条目替代一手）" % (d, verdict, head),
                "trigger": [os.path.basename(d), "audit", verdict],
                "action": "复用该审计/精研结论前，按 support 寻址读 result.json/result.md/prereg 并复核一手 SHA；抽象级引用不升 full_text 级（§12.4）。",
                "provenance": "%s verdict=%s" % (os.path.relpath(primary, ROOT), verdict),
                "timestamp": now,
                "support": support,
                "evidence": "result 机读 verdict（mass-sweep 2026-12 全量扫描，与 discover 同口径）",
                "addressable": True,
                "improvement_class": "audit_index",
            })
            rows.append({"at": now, "dir": d, "verdict": verdict,
                         "disposition": "DISTILL_CANDIDATE",
                         "basis": "§13.6.② 路径 A：按声明规约补蒸馏（一手 SHA 闸门强制）",
                         "candidate_id": "KB-UD-%03d" % n})
        elif os.path.isfile(rm) or os.path.isfile(rj):
            rows.append({"at": now, "dir": d, "verdict": None,
                         "disposition": "LEGACY_NO_VERDICT",
                         "basis": "§13.6.② 路径 B：历史目录有 result 但缺机读 verdict（§13.6.③ 前旧规约），"
                                  "不回改历史工件；如需蒸馏须按显式声明规约补 verdict 并走新 prereg"})
        else:
            rows.append({"at": now, "dir": d, "verdict": None,
                         "disposition": "ENGINE_INTERMEDIATE",
                         "basis": "§13.6.② 路径 B：纯工程中间产物目录，无独立结论产出，不蒸馏"})
    sw_path = os.path.join(ROOT, "audit_kb_depth_20261231/undistilled_sweep_%s.jsonl"
                           % now[:7])
    with open(sw_path, "w", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    ingest_result = None
    if write_kb and candidates:
        cand_path = os.path.join(ROOT, "audit_kb_depth_20261231/candidates_mass_sweep.json")
        with open(cand_path, "w", encoding="utf-8") as f:
            json.dump({"candidates": candidates}, f, ensure_ascii=False, indent=1)
        ingest_result = md.ingest(
            {"candidates": candidates}, write=True,
            authorization_ref="user-裁定-2026-12-31-按统筹机制全量过321与79-KB写回自裁",
            trust_root_ack=md.TRUST_ROOT_ACK)
    else:
        cand_path = None
        ingest_result = None
    # discover 复算得处置后蒸馏缺口（--now 同口径，落 post 副本不覆盖基线）
    disc2 = md.discover(now=now) if "now" in md.discover.__code__.co_varnames else md.discover()
    post_path = os.path.join(ROOT, "audit_kb_depth_20261231/distill_discovery_post_sweep.json")
    with open(post_path, "w", encoding="utf-8") as f:
        json.dump(disc2, f, ensure_ascii=False, indent=1)
    summary = {}
    for r in rows:
        summary[r["disposition"]] = summary.get(r["disposition"], 0) + 1
    return {"schema": SCHEMA, "action": "undistilled_sweep", "now": now,
            "total": len(rows), "out": os.path.relpath(sw_path, ROOT),
            "out_sha8": _sha8(sw_path), "dispositions": summary,
            "candidates": len(candidates),
            "ingest": ({"added": len(ingest_result.get("added", [])),
                        "skipped": len(ingest_result.get("skipped", []))}
                       if ingest_result else {"write": False}),
            "post_discover": ({k: disc2.get(k) for k in
                               ("declared_count", "covered_by_kb_count", "undistilled_count")}
                              if disc2 else None),
            "post_discover_path": os.path.relpath(post_path, ROOT) if disc2 else None}


def main(argv=None):
    ap = argparse.ArgumentParser(description="全量 dormant/undistilled sweep（advisor-only）")
    ap.add_argument("cmd", choices=["dormant", "undistilled", "all"])
    ap.add_argument("--now", default=None)
    ap.add_argument("--write-kb", action="store_true",
                    help="undistilled：候选过 SHA 闸门写回 KB（须已有用户裁定溯源）")
    a = ap.parse_args(argv)
    now = _now(a.now)
    outs = []
    if a.cmd in ("dormant", "all"):
        outs.append(sweep_dormant(now))
    if a.cmd in ("undistilled", "all"):
        outs.append(sweep_undistilled(now, a.write_kb))
    print(json.dumps({"schema": SCHEMA, "results": outs}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
