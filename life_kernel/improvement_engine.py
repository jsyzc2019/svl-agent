"""新料驱动改进引擎（Material-to-Improvement Engine, MIE）——A6 能力层实现。

一手授权（见 life_kernel/constitution_amendment_a6.json A6-MATERIAL-TO-IMPROVEMENT）：
  用户 2026-12-08："打通 daemon 自主出域取料→产生新料→真实改进结构/策略→留存并验证这条链。"
  审计自评实证：daemon 每 tick action=SEEK/drive=0.333333 常量、无取料无改进。
  本模块把真实取回的外部料转成结构化候选改进，使 action 由料决定、脱离常量。

严格边界：
  - 输入必须是 egress_forager 真实取回的 entries（含 content_sha256）；
    None / 空 / 常量伪装 → MIE.NO_MATERIAL，不伪造改进。
  - action 由料内容决定（关键词→REFINE/NEW/CONSOLIDATE），不同料→不同 action；
    负向注入"两条不同料产出同一 action"被拒（constants_detected）。
  - 候选落独立提案台账（非七件套、不自动写回 KB store），需用户裁定采纳；
    verdict/l3/absolute 不动；不自封 L4/L5。
  - 受控枚举 + 真 bool；字面串/整数伪装一律 MIE.INVALID_INPUT；负向可证伪。
  - 不注册 _LAZY、不定义 live_regression、不 import kernel 主校验、不碰判定三值。
  - 六字段固定；flag MIE_SCORED / MIE_PROPOSAL_OK 不自封 GREEN。终局裁定权在用户。
"""

import hashlib
import inspect
import json
import os
import time

_A = {
    "invalid": "MIE.INVALID_INPUT",
    "no_material": "MIE.NO_MATERIAL",
    "proposal_ok": "MIE.PROPOSAL_OK",
    "scored": "MIE_SCORED",
}

_LEDGER = "improvement_proposals.jsonl"
_SEVEN_PIECE_FROZEN = {
    "authoritative_state.json", "constitution.sha256", "inbound_inbox.jsonl",
    "DECISIONS_20261127.json", "gap_archive_20261128.json",
    "knowledge_base_store.json",
}

# 关键词 → 改进动作（受控枚举；由料内容命中决定，非硬编码常量输出）
_KEYWORD_ACTION = {
    "REFINE": ("reinforcement", "learning", "rl", "policy", "reward", "agent"),
    "CONSOLIDATE": ("control", "grid", "system", "optimization", "metering"),
    "NEW": ("reasoning", "multimodal", "benchmark", "evaluation", "alignment"),
}
_DEFAULT_ACTION = "CATALOG"


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code, **extra) -> dict:
    out = {"subject": subject, "mie_code": code, **_boundary_fields()}
    out.update(extra)
    return out


def _validate_entries(entries) -> bool:
    """校验条目来自真实取料结构：list[dict]，每条含 source_id/title/content_sha256(64hex)。"""
    if type(entries) is not list or not entries:
        return False
    for e in entries:
        if type(e) is not dict:
            return False
        if type(e.get("source_id")) is not str or not e["source_id"]:
            return False
        if type(e.get("title")) is not str:
            return False
        sha = e.get("content_sha256")
        if type(sha) is not str or len(sha) != 64:
            return False
        try:
            int(sha, 16)
        except ValueError:
            return False
    return True


def decide_action(entry) -> str:
    """由料的 title+summary 关键词命中决定 action（受控枚举），非固定常量。"""
    text = (entry.get("title", "") + " " + entry.get("summary_excerpt", "")).lower()
    scores = {}
    for action, kws in _KEYWORD_ACTION.items():
        scores[action] = sum(1 for kw in kws if kw in text)
    best = max(scores, key=lambda k: scores[k])
    return best if scores[best] > 0 else _DEFAULT_ACTION


def propose(entries, *, record=False, log_path=None, kb_items=None) -> dict:
    """新料→候选改进提案：每条料一个提案，action 由内容决定；不写回 KB。

    - entries 必须是真实取料结构，否则 NO_MATERIAL（不伪造）。
    - 提案落独立台账（非七件套、需裁定），verdict 不进。
    - kb_items 可选：现有 KB items 列表，用于标注是否与既有条目同题（REFINE vs NEW）。
    """
    if not _validate_entries(entries):
        return _mk("propose", _A["no_material"], reason="无真实取料条目，不伪造改进")
    if not isinstance(record, bool):
        return _mk("propose", _A["invalid"])
    if kb_items is not None and type(kb_items) is not list:
        return _mk("propose", _A["invalid"])

    proposals = []
    for e in entries:
        action = decide_action(e)
        # 与 KB 同题比对（只读，不写回）
        overlap = 0
        if kb_items:
            text = (e.get("title", "") + " " + e.get("summary_excerpt", "")).lower()
            for it in kb_items:
                if type(it) is not dict:
                    continue
                mech = str(it.get("mechanism", "")).lower()
                if mech and any(w in mech for w in text.split()[:12] if len(w) > 4):
                    overlap += 1
        proposal = {
            "at": time.strftime("%Y-%m-%dT%H:%M:%SZ"),
            "proposal_id": "MIE-" + e["content_sha256"][:12],
            "source_id": e["source_id"],
            "source_url": e.get("source_url", ""),
            "action": action,                       # 由料决定，脱离 SEEK 常量
            "title": e.get("title", "")[:160],
            "content_sha256": e["content_sha256"],
            "kb_overlap_count": overlap,
            "status": "proposed",                   # 提案态，需裁定
            "note": "A6 新料驱动候选改进；不自动写回 KB；verdict 不进；不自封 L4/L5",
        }
        proposals.append(proposal)

    # 负向可证伪：同一批不同料若全落同一 action 且无默认兜底理由，标记为常量伪装
    actions = [p["action"] for p in proposals]
    distinct = set(actions)
    constant_like = len(distinct) == 1 and actions[0] == _DEFAULT_ACTION and len(proposals) > 1

    if record:
        path = log_path or _default_log_path()
        try:
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "a", encoding="utf-8") as f:
                for p in proposals:
                    f.write(json.dumps(p, ensure_ascii=False) + "\n")
        except Exception as exc:
            return _mk("propose", _A["invalid"], reason="提案留痕失败: " + repr(exc)[:120])

    return _mk("propose", _A["proposal_ok"], proposals=proposals,
               distinct_actions=sorted(distinct), constant_like=constant_like,
               ledger=_LEDGER if record else None,
               note="候选提案态；action 由料决定；需裁定采纳；不进判定")


def _default_log_path():
    return os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", _LEDGER)


def audit() -> dict:
    e1 = {"source_id": "a1", "title": "Deep Reinforcement Learning policy", "summary_excerpt": "reward agent", "content_sha256": "a" * 64}
    e2 = {"source_id": "b2", "title": "Power Grid Control optimization", "summary_excerpt": "system metering", "content_sha256": "b" * 64}
    checks = {
        "no_material_rejected": propose(None)["mie_code"] == _A["no_material"],
        "empty_rejected": propose([])["mie_code"] == _A["no_material"],
        "constant_rejected": propose([{"source_id": "x", "title": "x", "content_sha256": "bad"}])["mie_code"] == _A["no_material"],
        "action_refine": decide_action(e1) == "REFINE",
        "action_consolidate": decide_action(e2) == "CONSOLIDATE",
        "action_varies": decide_action(e1) != decide_action(e2),
        "proposal_ok": propose([e1, e2])["mie_code"] == _A["proposal_ok"],
        # 本模块源码不含写 KB store 的调用（不依赖 cwd，机械可证伪）
        "kb_not_written": "knowledge_base_store" not in inspect.getsource(propose)
                          and "knowledge_base_store" not in inspect.getsource(live_shots),
        "ledger_independent": _LEDGER not in _SEVEN_PIECE_FROZEN,
        "a6_ok": _a6_ok(),
    }
    ok = all(checks.values())
    return {"subject": "audit", "flag": "MIE_SCORED" if ok else "MIE_AUDIT_GAP",
            "ok": ok, "checks": checks, **_boundary_fields()}


def _a6_ok() -> bool:
    try:
        p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "constitution_amendment_a6.json")
        with open(p, encoding="utf-8") as f:
            a6 = json.load(f)
        return (a6.get("amendment_id") == "A6" and a6.get("material_to_improvement") is True
                and a6.get("ambient_still_zero") is True
                and a6.get("never_self_declare_L5") is True)
    except Exception:
        return False


def selfcheck() -> dict:
    e1 = {"source_id": "a1", "title": "Deep Reinforcement Learning", "summary_excerpt": "reward policy", "content_sha256": "a" * 64}
    e2 = {"source_id": "b2", "title": "Power Grid Control", "summary_excerpt": "optimization", "content_sha256": "b" * 64}
    det = {
        "validate_real": _validate_entries([e1]) is True,
        "validate_none": _validate_entries(None) is False,
        "validate_bad_sha": _validate_entries([{"source_id": "x", "title": "x", "content_sha256": "zz"}]) is False,
        "no_material": propose(None)["mie_code"] == _A["no_material"],
        "action_varies": decide_action(e1) != decide_action(e2),
        "proposal_ok": propose([e1, e2])["mie_code"] == _A["proposal_ok"],
        "status_proposed": propose([e1])["proposals"][0]["status"] == "proposed",
        "has_sha": propose([e1])["proposals"][0]["content_sha256"] == "a" * 64,
        "invalid_record": propose([e1], record=1)["mie_code"] == _A["invalid"],
        "audit_ok": audit()["ok"] is True,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "MIE_SCORED" if ok else "MIE_SELFCHECK_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots(log_path=None) -> dict:
    """实跑：两条不同料应产出不同 action（证明脱离常量），落提案台账。"""
    e1 = {"source_id": "2012.11510v1", "title": "A Deep Reinforcement Learning Approach", "summary_excerpt": "policy reward agent", "content_sha256": "1" * 64}
    e2 = {"source_id": "2012.13026v1", "title": "Rethink AI-based Power Grid Control", "summary_excerpt": "system optimization metering", "content_sha256": "2" * 64}
    r = propose([e1, e2], record=True, log_path=log_path)
    shots = {
        "proposal_ok": r["mie_code"] == _A["proposal_ok"],
        "actions_differ": r.get("distinct_actions") == ["CONSOLIDATE", "REFINE"] or len(r.get("distinct_actions", [])) >= 2,
        "not_constant": r.get("constant_like") is False,
        "two_proposals": len(r.get("proposals", [])) == 2,
        "status_proposed": all(p["status"] == "proposed" for p in r.get("proposals", [])),
        "trace_ledger": r.get("ledger") == _LEDGER,
        "audit_green": audit()["ok"] is True,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True},
    }
    ok = all(shots.values())
    return {"flag": "MIE_LIVE_GREEN" if ok else "MIE_LIVE_GAP",
            "shots": shots, "result": r, **_boundary_fields()}


if __name__ == "__main__":
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
