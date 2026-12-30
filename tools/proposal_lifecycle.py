#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S844 P1 根治：自进化提案采纳通路（212→0 空转修复，用户裁定纳入 P1）。

§4S843 核查诊断（三源分层）：
  A. life_kernel/data/evolution_proposals.jsonl 212 条 —— 全部生成于 2026-11-30
     同一秒（source_kind=knowledge_base，HISTORICAL_REPLAY），内容是知识条目句子
     （只有 mechanism+note），**无方案/无证据/无可执行动作**，status 全 proposed；
  B. evolution_governance_log.jsonl 12 条 PROPOSAL（新引擎 2026-12-27 起，
     kind=NO_CONTRACT_CANDIDATES，含 rationale/predicted_outcomes/evaluation_context）
     —— 质量合格但挂 state=PROPOSED，引擎 detect_failure_modes 已登记
     PROPOSAL_NEVER_ADOPTED 模式；
  C. improvement_proposals.jsonl 3 条 MIE-* —— 2026-12-08 用户裁定采纳
     （adopted_strategy.jsonl authorization_ref 可查），证明通路用过一次后中断。

断点：提案 →（证据补全 → 排队 → **用户裁定** → 落地 → 验证）的中间环节不存在。
本工具补齐该通路，红线内运行：
  - 采纳/拒绝必须 --authorization-ref（格式 user-裁定-YYYY-MM-DD-…），无授权 exit 2
    拒绝执行（不自动采纳是本仓硬约束，工具只是记录者，裁定权在用户）；
  - 原始台账（evolution_proposals/governance/improvement_proposals）一律不改；
    所有裁定/归档决定落独立 append-only 台账 life_kernel/data/proposal_decisions.jsonl；
  - 归档不是采纳也不是拒绝：仅机械分类（无方案→ARCHIVED_INEXECUTABLE），可逆可审计；
  - 不碰冻结面、不翻三值六字段、不联网、不 spawn；
  - GAP/ARCHIVED/REJECTED 是合法结果：提案质量不达标如实归档/拒绝，不硬凑 PASS。

子命令：
  inventory            三源盘点（机械分类统计，只读）
  archive-inexecutable 不可执行提案批量归档（幂等，原始台账不动）
  queue [--out PATH]   生成《待用户裁定清单》（可执行提案按证据强度排序）
  adjudicate --proposal-id ID --decision accepted|rejected
             --authorization-ref "user-裁定-YYYY-MM-DD-…" [--note ...]
                        落 decisions 台账 + improvement_adoptions 追踪行
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

DECISIONS_REL = "life_kernel/data/proposal_decisions.jsonl"
PROPOSALS_REL = "life_kernel/data/evolution_proposals.jsonl"
GOVERNANCE_REL = "life_kernel/data/evolution_governance_log.jsonl"
IMPROVEMENT_REL = "life_kernel/data/improvement_proposals.jsonl"

SIX_FIELDS = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
              "ambient_still_zero": True, "enters_verdict": False,
              "never_self_declare_L5": True}
AUTH_PATTERN = re.compile(
    r"^user-裁定-(\d{4})-(0[1-9]|1[0-2])-(0[1-9]|[12]\d|3[01])[-\S]*$")


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False)
                          .encode("utf-8")).hexdigest()


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _read_jsonl(rel: str, root: Path = ROOT) -> list:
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


def _append_decision(rec: dict, root: Path = ROOT) -> dict:
    """decisions 台账 append-only；同 digest 幂等。"""
    p = root / DECISIONS_REL
    p.parent.mkdir(parents=True, exist_ok=True)
    digest = rec["digest"]
    if p.is_file():
        for ln in p.read_text(encoding="utf-8").splitlines():
            if ln.strip():
                try:
                    if json.loads(ln).get("digest") == digest:
                        return {"status": "DUPLICATE", "digest": digest}
                except ValueError:
                    pass
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False, sort_keys=True) + "\n")
    return {"status": "APPENDED", "digest": digest}


# ---------------------------------------------------------------------------
# 机械分类：可执行性判据（constraint 清单）
# ---------------------------------------------------------------------------


def _is_executable_proposal(r: dict) -> tuple[bool, list]:
    """可执行提案机械判据（全部满足才算）：
    ①有唯一 proposal_id；②有方案字段（action 或 predicted_outcomes）；
    ③有证据字段（evaluation_context 或 content_sha256 或 rationale）。
    缺任何一项 → 不可执行（如实归档，不硬凑）。
    """
    missing = []
    if not str(r.get("proposal_id") or r.get("item_id") or "").strip():
        missing.append("NO_ID")
    if not (r.get("action") or r.get("predicted_outcomes")):
        missing.append("NO_PLAN")
    if not (r.get("evaluation_context") or r.get("content_sha256")
            or str(r.get("rationale") or "").strip()):
        missing.append("NO_EVIDENCE")
    return (not missing, missing)


def inventory(root: Path = ROOT) -> dict:
    kb_rows = _read_jsonl(PROPOSALS_REL, root)
    gov = [r for r in _read_jsonl(GOVERNANCE_REL, root) if r.get("event") == "PROPOSAL"]
    mie = _read_jsonl(IMPROVEMENT_REL, root)
    kb_exec = [_is_executable_proposal(r) for r in kb_rows]
    return {
        "schema": "proposal-inventory/v1",
        "ts": _now(),
        "kb_replay_batch": {"total": len(kb_rows),
                            "executable": sum(1 for ok, _ in kb_exec if ok),
                            "inexecutable": sum(1 for ok, _ in kb_exec if not ok),
                            "generated_at": (kb_rows[0].get("at") if kb_rows else None)},
        "governance_proposals": {"total": len(gov),
                                 "states": sorted({str(p.get("state")) for p in gov}),
                                 "kinds": sorted({str(p.get("kind")) for p in gov})},
        "improvement_proposals": {"total": len(mie),
                                  "status": sorted({str(p.get("status")) for p in mie})},
        "auto_adopt_allowed": False, **SIX_FIELDS,
    }


def archive_inexecutable(root: Path = ROOT) -> dict:
    """212 条知识句回放批量归档：机械判据不达标 → ARCHIVED_INEXECUTABLE（幂等）。"""
    kb_rows = _read_jsonl(PROPOSALS_REL, root)
    inexec = [r for r in kb_rows if not _is_executable_proposal(r)[0]]
    if not inexec:
        return {"status": "NOTHING_TO_ARCHIVE"}
    rec = {
        "schema": "proposal-decision/v1",
        "ts": _now(),
        "action": "ARCHIVE_INEXECUTABLE_BATCH",
        "scope": PROPOSALS_REL,
        "count": len(inexec),
        "criteria": "机械判据缺①ID②方案③证据之一即归档；原始台账逐字不动（append-only 纪律）",
        "basis": "HISTORICAL_REPLAY 2026-11-30 一次性知识句回放；§4S844 用户裁定纳入 P1 根治",
        "digest": _sha(["ARCHIVE_INEXECUTABLE_BATCH", len(inexec),
                        (kb_rows[0].get("at") if kb_rows else None)]),
        "auto_adopt_allowed": False, **SIX_FIELDS,
    }
    r = _append_decision(rec, root)
    return {"status": r["status"], "count": len(inexec), "digest": rec["digest"]}


def queue(root: Path = ROOT, out: Path | None = None) -> dict:
    """待用户裁定清单：governance 可执行提案按证据字段排序 + 未决 MIE-*。"""
    gov = [r for r in _read_jsonl(GOVERNANCE_REL, root) if r.get("event") == "PROPOSAL"
           and str(r.get("state")) == "PROPOSED"]
    decided = {d.get("proposal_id") for d in _read_jsonl(DECISIONS_REL, root)
               if d.get("proposal_id")}
    items = []
    for p in gov:
        ok, missing = _is_executable_proposal(p)
        if p.get("proposal_id") in decided:
            continue
        items.append({
            "proposal_id": p.get("proposal_id"),
            "kind": p.get("kind"),
            "rationale": str(p.get("rationale") or "")[:120],
            "predicted_outcomes": p.get("predicted_outcomes") or [],
            "executable": ok, "missing": missing,
            "ts": p.get("ts"),
        })
    items.sort(key=lambda x: (not x["executable"], x["ts"] or ""))
    # 同类合并：同 kind+rationale 的重复触发合并为一组（RECURRING_PROPOSAL_KIND 降噪）
    groups: dict = {}
    for it in items:
        key = _sha([it["kind"], it["rationale"]])[:12]
        groups.setdefault(key, {"kind": it["kind"], "rationale": it["rationale"],
                                "predicted_outcomes": it["predicted_outcomes"],
                                "ids": [], "ts_min": it["ts"]})
        groups[key]["ids"].append(it["proposal_id"])
    lines = ["# 待用户裁定提案清单（%s）" % _now(), "",
             "> 裁定命令示例：`python3.11 tools/proposal_lifecycle.py adjudicate "
             "--proposal-id <ID> --decision accepted|rejected "
             "--authorization-ref \"user-裁定-YYYY-MM-DD-<主题>\"`", ""]
    n = 0
    for g in groups.values():
        n += 1
        many = "（同类重复 %d 条，合并裁定）" % len(g["ids"]) if len(g["ids"]) > 1 else ""
        lines.append("## %d. %s (%s) %s" % (n, g["ids"][0], g["kind"], many))
        if len(g["ids"]) > 1:
            lines.append("- 同组其余 id：%s" % ", ".join(g["ids"][1:]))
        lines.append("- 时间：%s" % g["ts_min"])
        lines.append("- 理由：%s" % g["rationale"])
        for o in g["predicted_outcomes"]:
            lines.append("- 预期：%s" % o)
        lines.append("")
    text = "\n".join(lines) or "# 待用户裁定提案清单：空"
    if out:
        out.write_text(text, encoding="utf-8")
    return {"total": len(items), "groups": len(groups),
            "executable": sum(1 for i in items if i["executable"]),
            "text": text}


def adjudicate(proposal_id: str, decision: str, authorization_ref: str,
               note: str = "", root: Path = ROOT) -> dict:
    """落裁定记录；无授权/授权格式不符 → exit 2（红线守卫，不做任何写入）。"""
    if decision not in ("accepted", "rejected"):
        raise SystemExit("decision 只允许 accepted|rejected")
    if not AUTH_PATTERN.match(authorization_ref or ""):
        raise SystemExit("authorization-ref 必须形如 user-裁定-YYYY-MM-DD-<主题>"
                         "（裁定权归用户；无授权不采纳）→ exit 2")
    # 提案必须真实存在（三源之一），防对幽灵提案裁定
    kb = [r for r in _read_jsonl(PROPOSALS_REL, root) if r.get("item_id") == proposal_id]
    gov = [r for r in _read_jsonl(GOVERNANCE_REL, root)
           if r.get("event") == "PROPOSAL" and r.get("proposal_id") == proposal_id]
    mie = [r for r in _read_jsonl(IMPROVEMENT_REL, root)
           if r.get("proposal_id") == proposal_id]
    src = ("governance" if gov else "kb_replay" if kb else
           "improvement" if mie else None)
    if src is None:
        raise SystemExit("proposal_id 不存在于任何提案源，拒绝裁定幽灵提案")
    rec = {
        "schema": "proposal-decision/v1",
        "ts": _now(),
        "action": "ADJUDICATE",
        "proposal_id": proposal_id,
        "source": src,
        "decision": decision,
        "authorization_ref": authorization_ref,
        "note": note,
        "digest": _sha([proposal_id, decision, authorization_ref, note]),
        "auto_adopt_allowed": False, **SIX_FIELDS,
    }
    r = _append_decision(rec, root)
    # §4S851 通路根治：裁定后落 STATE_TRANSITION 事件到 governance log
    # （append-only，原 PROPOSAL 行不动），使 G.propose 活跃统计能排除已裁定，
    # 修复「已裁定提案占满 ACTIVE_CAP 堵塞新提案」缺陷。
    transition = None
    if r["status"] == "APPENDED":
        transition = {
            "event": "PROPOSAL_STATE_TRANSITION",
            "ts": rec["ts"],
            "proposal_id": proposal_id,
            "from_state": "PROPOSED",
            "to_state": "ACCEPTED" if decision == "accepted" else "REJECTED",
            "decision": decision,
            "authorization_ref": authorization_ref,
            "digest": _sha(["TRANSITION", proposal_id, decision]),
            "auto_adopt_allowed": False,
            "verdict": "GAP_INCONCLUSIVE",  # §4S855：STATE_TRANSITION 行补判定三值字段
            **SIX_FIELDS,
        }
        gov_path = root / GOVERNANCE_REL
        with gov_path.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(transition, ensure_ascii=False, sort_keys=True) + "\n")
    # accepted → improvement_adoptions 追踪行（带授权引用，落地闭环起点）
    adoption = None
    if decision == "accepted" and r["status"] == "APPENDED":
        tr = {"proposal_id": proposal_id, "status": "adopted",
              "ts": rec["ts"], "authorization": authorization_ref,
              "note": "采纳后落地须走 shift-left 红→绿见证（§4S839）",
              "auto_adopt_allowed": False, **SIX_FIELDS}
        pa = root / "life_kernel/data/improvement_adoptions.jsonl"
        with pa.open("a", encoding="utf-8") as fh:
            fh.write(json.dumps(tr, ensure_ascii=False, sort_keys=True) + "\n")
        adoption = {"status": "TRACKED", "path": str(pa)}
    return {"decision_record": r, "transition": transition,
            "adoption": adoption, "source": src}


def adjudicate_batch(ids: list[str], decision: str, authorization_ref: str,
                     note: str = "", root: Path = ROOT) -> dict:
    """§4S851 批量裁定接口（钥匙授权落地的通路件）：一次裁定多条同类提案。

    守卫与单条完全一致（授权格式、幽灵拒绝、幂等去重），任一条拒绝不影响
    其他条；汇总逐条状态。authorization_ref 溯源到用户裁定原文。
    """
    if not ids or not isinstance(ids, list):
        raise SystemExit("ids 必须为非空列表")
    results = []
    for pid in ids:
        try:
            r = adjudicate(pid, decision, authorization_ref, note=note, root=root)
            results.append({"proposal_id": pid,
                            "status": r["decision_record"]["status"]})
        except SystemExit as exc:
            results.append({"proposal_id": pid,
                            "status": "REFUSED",
                            "reason": str(exc).strip()[:120]})
    return {"batch": len(ids), "decision": decision,
            "authorization_ref": authorization_ref,
            "appended": sum(1 for x in results if x["status"] == "APPENDED"),
            "duplicate": sum(1 for x in results if x["status"] == "DUPLICATE"),
            "refused": sum(1 for x in results if x["status"] == "REFUSED"),
            "results": results, **SIX_FIELDS}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="自进化提案生命周期（裁定权归用户）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("inventory")
    a = sub.add_parser("archive-inexecutable")
    a.add_argument("--dry-run", action="store_true")
    q = sub.add_parser("queue")
    q.add_argument("--out", default=None)
    adj = sub.add_parser("adjudicate")
    adj.add_argument("--proposal-id", required=True)
    adj.add_argument("--decision", required=True, choices=["accepted", "rejected"])
    adj.add_argument("--authorization-ref", required=True)
    adj.add_argument("--note", default="")
    adjb = sub.add_parser("adjudicate-batch")
    adjb.add_argument("--proposal-ids", required=True, help="逗号分隔多个 id")
    adjb.add_argument("--decision", required=True, choices=["accepted", "rejected"])
    adjb.add_argument("--authorization-ref", required=True)
    adjb.add_argument("--note", default="")
    args = ap.parse_args(argv)
    if args.cmd == "inventory":
        print(json.dumps(inventory(), ensure_ascii=False, indent=2))
    elif args.cmd == "archive-inexecutable":
        if args.dry_run:
            inv = inventory()
            print(json.dumps({"would_archive": inv["kb_replay_batch"]["inexecutable"],
                              "criteria": "缺ID/方案/证据之一"}, ensure_ascii=False))
        else:
            print(json.dumps(archive_inexecutable(), ensure_ascii=False))
    elif args.cmd == "queue":
        out = Path(args.out) if args.out else None
        r = queue(out=out)
        print("待裁定 %d 条（可执行 %d）" % (r["total"], r["executable"]))
        if out:
            print("清单已写：", out)
        else:
            print(r["text"])
    elif args.cmd == "adjudicate":
        r = adjudicate(args.proposal_id, args.decision, args.authorization_ref, args.note)
        print(json.dumps(r, ensure_ascii=False, indent=2))
    elif args.cmd == "adjudicate-batch":
        ids = [x.strip() for x in args.proposal_ids.split(",") if x.strip()]
        r = adjudicate_batch(ids, args.decision, args.authorization_ref, args.note)
        print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
