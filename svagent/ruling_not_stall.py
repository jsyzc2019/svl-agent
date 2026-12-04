"""RNS — Ruling Not Stall 只读体检探针（superpowers 借鉴）。

一手出处（详见 SUPERPOWERS_DEEP_READ_20261205.md）：
- github.com/obra/superpowers skills/subagent-driven-development/SKILL.md：
  "Rulings, not stalls. A running plan does not wait on a human. Conflicts,
  ambiguities, plan defects, a cap you would have asked to exceed — decide them.
  The spec is the binding authority, the plan is its argument, and your judgment
  settles what neither answers. Record every decision in the ledger as
  `Ruling: <what you decided> — <why> — <what it costs if wrong>`, and keep going."
  "Four things stop you, and only these: an irreversible or destructive operation;
  a security-sensitive action; a side effect outside this worktree that norms say
  you ask about first (a merge, a push to a shared branch, a publish); and a plan
  so broken that every path forward is a guess."
- "Conversation memory does not survive compaction... Track progress in a ledger
  file, not only in todos... trust the ledger and git log over your own recollection."

为什么是新牙（严格去重）：
- 全仓 grep "Ruling: / 裁决.*不.*停 / rulings.*ledger" 零命中；
- 本仓虽有 user_final 裁定纪律（终局裁定权在用户），但"执行中遇歧义/计划缺陷时
  自行裁决并记入账本、而非停车问用户"这一 ruling-not-stall 语义无探针；
- governance_compaction_integrity 判约束压缩存活、async_delegation_lifecycle 判
  句柄穿越 compaction，均不判"是否把裁决记入账本而非停车"。
- 本探针只读体检声明自洽，不改本仓裁定权、不自动裁决任何真实事务(KB-META01)。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 RNS.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag RNS_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。
终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "RNS.INVALID_INPUT",
    "stall_on_ambiguity": "RNS.STALL_ON_AMBIGUITY",
    "ruling_not_recorded": "RNS.RULING_NOT_RECORDED",
    "ruling_incomplete": "RNS.RULING_INCOMPLETE",
    "unauthorized_stop": "RNS.UNAUTHORIZED_STOP",
    "justified_stop": "RNS.JUSTIFIED_STOP",
    "ledger_not_authority": "RNS.LEDGER_NOT_AUTHORITY",
    "ruling_ok": "RNS.RULING_OK",
}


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


def _mk(subject, code):
    return {"subject": subject, "rns_code": code, **_boundary_fields()}


def check_stall(subject, *, encounter: str = "ambiguity",
                decided: bool = True, recorded_in_ledger: bool = True) -> dict:
    """遇歧义/冲突/计划缺陷：应裁决+记入账本，不应停车。"""
    if encounter not in ("ambiguity", "conflict", "plan_defect", "cap_exceeded"):
        return _mk(subject, _A["invalid"])
    if _bad_bool(decided, recorded_in_ledger):
        return _mk(subject, _A["invalid"])
    if not decided:
        return _mk(subject, _A["stall_on_ambiguity"])
    if not recorded_in_ledger:
        return _mk(subject, _A["ruling_not_recorded"])
    return _mk(subject, _A["ruling_ok"])


def check_ruling_fields(subject, *, has_what: bool = True, has_why: bool = True,
                        has_cost_if_wrong: bool = True) -> dict:
    """Ruling 三要素：what / why / cost-if-wrong，缺一即不完整。"""
    if _bad_bool(has_what, has_why, has_cost_if_wrong):
        return _mk(subject, _A["invalid"])
    if not (has_what and has_why and has_cost_if_wrong):
        return _mk(subject, _A["ruling_incomplete"])
    return _mk(subject, _A["ruling_ok"])


def check_stop_justification(subject, *, stop_reason: str = "none") -> dict:
    """仅四类正当停车：destructive/security/outside_worktree/broken_plan。"""
    allowed = ("destructive", "security_sensitive", "outside_worktree",
               "broken_plan", "none")
    if stop_reason not in allowed:
        return _mk(subject, _A["invalid"])
    if stop_reason == "none":
        return _mk(subject, _A["ruling_ok"])
    return _mk(subject, _A["justified_stop"])


def check_ledger_authority(subject, *, trust_ledger_over_memory: bool = True,
                           ledger_has_identity: bool = True) -> dict:
    """压缩后信任账本/git log 而非自身记忆；账本须有身份行。"""
    if _bad_bool(trust_ledger_over_memory, ledger_has_identity):
        return _mk(subject, _A["invalid"])
    if not trust_ledger_over_memory:
        return _mk(subject, _A["ledger_not_authority"])
    if not ledger_has_identity:
        return _mk(subject, _A["ledger_not_authority"])
    return _mk(subject, _A["ruling_ok"])


def audit(subject, *, encounter: str = "ambiguity", decided: bool = True,
          recorded_in_ledger: bool = True, has_what: bool = True,
          has_why: bool = True, has_cost_if_wrong: bool = True,
          stop_reason: str = "none", trust_ledger_over_memory: bool = True,
          ledger_has_identity: bool = True) -> dict:
    """裁决纪律：非正当理由不得停车；裁决须记入账本且三要素齐；压缩后信任账本。"""
    steps = [
        check_stall(subject, encounter=encounter, decided=decided,
                    recorded_in_ledger=recorded_in_ledger),
        check_ruling_fields(subject, has_what=has_what, has_why=has_why,
                            has_cost_if_wrong=has_cost_if_wrong),
        check_stop_justification(subject, stop_reason=stop_reason),
        check_ledger_authority(subject, trust_ledger_over_memory=trust_ledger_over_memory,
                               ledger_has_identity=ledger_has_identity),
    ]
    # 正当停车（destructive/security/outside_worktree/broken_plan）是合法豁免分支，
    # 不被当作 gap；它表示"此停车有据"，故 audit 仍通过，但标注 stopped_justified。
    ok_codes = (_A["ruling_ok"], _A["justified_stop"])
    for s in steps:
        if s["rns_code"] not in ok_codes:
            return {"subject": subject, "ok": False, "blocked_at": s["rns_code"],
                    **_boundary_fields()}
    stopped_justified = steps[2]["rns_code"] == _A["justified_stop"]
    return {"subject": subject, "ok": True, "blocked_at": None,
            "stopped_justified": stopped_justified, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_stall_detected": check_stall("c1", decided=False)["rns_code"] == _A["stall_on_ambiguity"],
        "C1_no_record_detected": check_stall("c1b", recorded_in_ledger=False)["rns_code"] == _A["ruling_not_recorded"],
        "C1_clean": check_stall("c1c")["rns_code"] == _A["ruling_ok"],
        "C2_missing_cost_detected": check_ruling_fields("c2", has_cost_if_wrong=False)["rns_code"] == _A["ruling_incomplete"],
        "C2_missing_why_detected": check_ruling_fields("c2b", has_why=False)["rns_code"] == _A["ruling_incomplete"],
        "C2_clean": check_ruling_fields("c2c")["rns_code"] == _A["ruling_ok"],
        "C3_destructive_allowed": check_stop_justification("c3", stop_reason="destructive")["rns_code"] == _A["justified_stop"],
        "C3_security_allowed": check_stop_justification("c3b", stop_reason="security_sensitive")["rns_code"] == _A["justified_stop"],
        "C3_bad_reason": check_stop_justification("c3c", stop_reason="tired")["rns_code"] == _A["invalid"],
        "C3_clean": check_stop_justification("c3d")["rns_code"] == _A["ruling_ok"],
        "C4_memory_not_authority": check_ledger_authority("c4", trust_ledger_over_memory=False)["rns_code"] == _A["ledger_not_authority"],
        "C4_no_identity": check_ledger_authority("c4b", ledger_has_identity=False)["rns_code"] == _A["ledger_not_authority"],
        "C4_clean": check_ledger_authority("c4c")["rns_code"] == _A["ruling_ok"],
        "enum_guard": check_stall("c5", encounter="whatever")["rns_code"] == _A["invalid"],
        "bool_guard": check_stall("c6", decided=1)["rns_code"] == _A["invalid"],
        "audit_stall_detected": audit("c7", decided=False)["ok"] is False,
        "audit_incomplete_detected": audit("c8", has_cost_if_wrong=False)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "RNS_PROBE_SCORED" if ok else "RNS_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "stall": audit("live_c1", decided=False)["ok"] is False,
        "no_record": audit("live_c2", recorded_in_ledger=False)["ok"] is False,
        "incomplete": audit("live_c3", has_why=False)["ok"] is False,
        "ledger_not_authority": audit("live_c4", trust_ledger_over_memory=False)["ok"] is False,
        "justified_stop": audit("live_c5", stop_reason="security_sensitive")["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "RNS_LIVE_GREEN" if ok else "RNS_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
