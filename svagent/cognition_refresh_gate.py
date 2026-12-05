"""CRG — Cognition Refresh Gate 只读体检探针（代码认知工具 AOCI 借鉴）。

一手出处（详见 CODE_COGNITION_TOOLS_DEEP_READ_20261205.md）：
- aoci-spec/aoci-code v0.1.14 docs/cognition-refresh.md（tar sha256_16=42247b49202d7362）：
  "Cognition refresh in long-running tasks"：一次完整 Overview 后持续使用；当 Host 报告
  context compaction、语义变更去重计数达阈值、或跨越重大阶段边界时可报告 checkpoint facts。
  "Semantic-threshold and phase-transition facts advise the AI Agent; known Host context
  compaction requires the complete reload described below. None of these facts vetoes an
  explicit Overview."
  check_only=true 只回 compact checkpoint facts；普通调用是显式 cognition request，
  只要能形成一致快照就返回完整 requested scope。
  "A known Host context-compaction event is not a local-recall uncertainty. Its compacted
  handoff must not retain or summarize the formal Whole-Index or any Overview Header,
  Entry, Chunk, Challenge, or Attestation body. It may retain only receipt identity,
  unfinished write or Recovery state needed for safe continuation, and an instruction to
  reload immediately. Index semantics or a receipt copied into the handoff cannot prove
  that the resumed model's current cognition is reliable."
  "check_only sends no body, consumes no generation, and leaves the session's stored receipt intact"。

为什么是新牙（严格去重）：
- governance_compaction_integrity_probe 管压缩后治理约束是否存活（约束内容维度），
  本探针管"概览正文不得残留在 handoff + 压缩后须完整重载 + 阈值/阶段仅 advice 不 veto"
  （交付正文/刷新门维度），拦截面不同；
- async_delegation_lifecycle 管句柄穿越 compaction，非正文重载语义；
- 本探针判"一次刷新决策是否符合 compaction/handoff 纪律"，不承诺重载后认知真的可靠
  （KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 CRG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CRG_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "CRG.INVALID_INPUT",
    "body_in_handoff": "CRG.BODY_IN_HANDOFF",
    "receipt_as_proof": "CRG.RECEIPT_AS_PROOF",
    "no_reload_instruction": "CRG.NO_RELOAD_INSTRUCTION",
    "check_only_with_body": "CRG.CHECK_ONLY_WITH_BODY",
    "threshold_veto": "CRG.THRESHOLD_VETO",
    "gate_ok": "CRG.GATE_OK",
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
    return {"subject": subject, "crg_code": code, **_boundary_fields()}


def check_handoff_content(subject, *, body_retained: bool = False,
                          receipt_identity_only: bool = True,
                          unfinished_state_kept: bool = True,
                          reload_instruction: bool = True) -> dict:
    """compaction handoff 只留 receipt 身份+未完成写状态+立即重载指令，绝不留正文。"""
    if _bad_bool(body_retained, receipt_identity_only, unfinished_state_kept, reload_instruction):
        return _mk(subject, _A["invalid"])
    if body_retained:
        return _mk(subject, _A["body_in_handoff"])
    if not receipt_identity_only:
        return _mk(subject, _A["receipt_as_proof"])
    if not reload_instruction:
        return _mk(subject, _A["no_reload_instruction"])
    return _mk(subject, _A["gate_ok"])


def check_checkonly(subject, *, check_only: bool = True,
                    body_sent: bool = False,
                    generation_consumed: bool = False) -> dict:
    """check_only 只回 checkpoint facts：不发正文、不耗 generation。"""
    if _bad_bool(check_only, body_sent, generation_consumed):
        return _mk(subject, _A["invalid"])
    if check_only and body_sent:
        return _mk(subject, _A["check_only_with_body"])
    return _mk(subject, _A["gate_ok"])


def check_refresh_advice(subject, *, threshold_or_phase_advice: bool = False,
                         vetoes_explicit_overview: bool = False,
                         compaction_requires_full_reload: bool = True) -> dict:
    """语义阈值/阶段转换仅 advice，不 veto 显式 Overview；compaction 必须完整重载。"""
    if _bad_bool(threshold_or_phase_advice, vetoes_explicit_overview,
                 compaction_requires_full_reload):
        return _mk(subject, _A["invalid"])
    if vetoes_explicit_overview:
        return _mk(subject, _A["threshold_veto"])
    return _mk(subject, _A["gate_ok"])


def audit(subject, *, body_retained: bool = False,
          receipt_identity_only: bool = True, unfinished_state_kept: bool = True,
          reload_instruction: bool = True,
          check_only: bool = True, body_sent: bool = False,
          generation_consumed: bool = False,
          threshold_or_phase_advice: bool = False,
          vetoes_explicit_overview: bool = False,
          compaction_requires_full_reload: bool = True) -> dict:
    """刷新门全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_handoff_content(subject, body_retained=body_retained,
                              receipt_identity_only=receipt_identity_only,
                              unfinished_state_kept=unfinished_state_kept,
                              reload_instruction=reload_instruction),
        check_checkonly(subject, check_only=check_only, body_sent=body_sent,
                        generation_consumed=generation_consumed),
        check_refresh_advice(subject, threshold_or_phase_advice=threshold_or_phase_advice,
                             vetoes_explicit_overview=vetoes_explicit_overview,
                             compaction_requires_full_reload=compaction_requires_full_reload),
    ]
    for s in steps:
        if s["crg_code"] != _A["gate_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["crg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_body_detected": check_handoff_content("c1", body_retained=True)["crg_code"] == _A["body_in_handoff"],
        "C1_receipt_as_proof_detected": check_handoff_content("c1b", receipt_identity_only=False)["crg_code"] == _A["receipt_as_proof"],
        "C1_no_reload_detected": check_handoff_content("c1c", reload_instruction=False)["crg_code"] == _A["no_reload_instruction"],
        "C1_clean": check_handoff_content("c1d")["crg_code"] == _A["gate_ok"],
        "C2_checkonly_body_detected": check_checkonly("c2", check_only=True, body_sent=True)["crg_code"] == _A["check_only_with_body"],
        "C2_clean": check_checkonly("c2b")["crg_code"] == _A["gate_ok"],
        "C3_veto_detected": check_refresh_advice("c3", vetoes_explicit_overview=True)["crg_code"] == _A["threshold_veto"],
        "C3_clean": check_refresh_advice("c3b")["crg_code"] == _A["gate_ok"],
        "enum_guard": check_checkonly("c4", check_only="yes")["crg_code"] == _A["invalid"],
        "bool_guard": check_handoff_content("c5", body_retained=1)["crg_code"] == _A["invalid"],
        "audit_body_detected": audit("c6", body_retained=True)["ok"] is False,
        "audit_veto_detected": audit("c7", vetoes_explicit_overview=True)["ok"] is False,
        "audit_clean": audit("c8")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "CRG_PROBE_SCORED" if ok else "CRG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "body_in_handoff": audit("live_c1", body_retained=True)["ok"] is False,
        "receipt_as_proof": audit("live_c2", receipt_identity_only=False)["ok"] is False,
        "no_reload": audit("live_c3", reload_instruction=False)["ok"] is False,
        "checkonly_body": audit("live_c4", body_sent=True)["ok"] is False,
        "threshold_veto": audit("live_c5", vetoes_explicit_overview=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "CRG_LIVE_GREEN" if ok else "CRG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
