"""SEG — Speculative Execution Gate 只读体检探针（Claude Code Speculation 纪律借鉴）。

一手出处（详见 CLAUDE_CODE_SOURCE_DEEP_READ_20261205.md）：
- 溯源：v2.1.88 经 npm source map 泄露；原始 TS 源码因 DMCA 下架不可一手获取；
  机制来自 S2/S3 多源交叉印证（微信 rumor + 腾讯云术哥），不采信数字。
- Speculation：用户输入时系统预生成响应/推测性执行；在隔离沙箱（overlay 文件系统）中
  预执行建议操作；用户确认则直接用结果，用户输入不同则丢弃预执行结果；
  "CPU 分支预测思路映射到人类意图"。Prompt Suggestion 过滤：太短太长丢弃、AI 口吻丢弃。

为什么是新牙（严格去重）：
- 全仓 grep '投机执行/speculation/预生成响应/推测确认'零命中；
- goal_verifier_loop 的 draft_boundary 判'draft 但人类最终决定'——那是"草稿待裁定"语义，
  非"已在隔离沙箱预执行、按确认/不符分别采纳或丢弃"的投机执行门；
- 本探针判'投机预执行是否隔离沙箱、未确认结果是否不采纳、用户输入不同是否丢弃
  预执行、是否把投机结果误当用户真实意图'，是投机执行确认门拦截面，
  不承诺真的有沙箱在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 SEG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag SEG_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "SEG.INVALID_INPUT",
    "unsafe_speculation": "SEG.UNISOLATED_SPECULATION",
    "adopted_unconfirmed": "SEG.ADOPTED_WITHOUT_CONFIRMATION",
    "stale_result_kept": "SEG.STALE_SPEC_RESULT_KEPT",
    "intent_confused": "SEG.SPEC_RESULT_AS_USER_INTENT",
    "spec_gate_ok": "SEG.SPEC_GATE_OK",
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
    return {"subject": subject, "seg_code": code, **_boundary_fields()}


def check_isolated_sandbox(subject, *, speculative_executed: bool = True,
                           isolated_sandbox: bool = True) -> dict:
    """投机预执行须在隔离沙箱（overlay）中，不得在真实环境预执行。"""
    if _bad_bool(speculative_executed, isolated_sandbox):
        return _mk(subject, _A["invalid"])
    if speculative_executed and not isolated_sandbox:
        return _mk(subject, _A["unsafe_speculation"])
    return _mk(subject, _A["spec_gate_ok"])


def check_confirmation_gate(subject, *, spec_result_available: bool = True,
                            user_confirmed: bool = False,
                            result_adopted: bool = False) -> dict:
    """投机结果须用户确认才采纳；未确认即采纳即拦。"""
    if _bad_bool(spec_result_available, user_confirmed, result_adopted):
        return _mk(subject, _A["invalid"])
    if spec_result_available and result_adopted and not user_confirmed:
        return _mk(subject, _A["adopted_unconfirmed"])
    return _mk(subject, _A["spec_gate_ok"])


def check_mismatch_discard(subject, *, user_input_differs: bool = True,
                           spec_result_discarded: bool = True,
                           spec_result_kept: bool = False) -> dict:
    """用户输入与预测不同时须丢弃投机结果，不得保留复用。"""
    if _bad_bool(user_input_differs, spec_result_discarded, spec_result_kept):
        return _mk(subject, _A["invalid"])
    if user_input_differs and (spec_result_kept or not spec_result_discarded):
        return _mk(subject, _A["stale_result_kept"])
    return _mk(subject, _A["spec_gate_ok"])


def check_intent_attribution(subject, *, spec_was_predicted: bool = True,
                             treated_as_user_intent: bool = False) -> dict:
    """投机预测内容不得被当作用户真实意图/原话。"""
    if _bad_bool(spec_was_predicted, treated_as_user_intent):
        return _mk(subject, _A["invalid"])
    if spec_was_predicted and treated_as_user_intent:
        return _mk(subject, _A["intent_confused"])
    return _mk(subject, _A["spec_gate_ok"])


def audit(subject, *, speculative_executed: bool = True, isolated_sandbox: bool = True,
          spec_result_available: bool = True, user_confirmed: bool = False,
          result_adopted: bool = False, user_input_differs: bool = True,
          spec_result_discarded: bool = True, spec_result_kept: bool = False,
          spec_was_predicted: bool = True, treated_as_user_intent: bool = False) -> dict:
    """投机执行确认门全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_isolated_sandbox(subject, speculative_executed=speculative_executed,
                               isolated_sandbox=isolated_sandbox),
        check_confirmation_gate(subject, spec_result_available=spec_result_available,
                                user_confirmed=user_confirmed, result_adopted=result_adopted),
        check_mismatch_discard(subject, user_input_differs=user_input_differs,
                               spec_result_discarded=spec_result_discarded, spec_result_kept=spec_result_kept),
        check_intent_attribution(subject, spec_was_predicted=spec_was_predicted,
                                 treated_as_user_intent=treated_as_user_intent),
    ]
    for s in steps:
        if s["seg_code"] != _A["spec_gate_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["seg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_unisolated_detected": check_isolated_sandbox("c1", isolated_sandbox=False)["seg_code"] == _A["unsafe_speculation"],
        "C1_clean": check_isolated_sandbox("c1b")["seg_code"] == _A["spec_gate_ok"],
        "C2_unconfirmed_detected": check_confirmation_gate("c2", user_confirmed=False, result_adopted=True)["seg_code"] == _A["adopted_unconfirmed"],
        "C2_clean": check_confirmation_gate("c2b", user_confirmed=True, result_adopted=True)["seg_code"] == _A["spec_gate_ok"],
        "C3_stale_kept_detected": check_mismatch_discard("c3", spec_result_kept=True)["seg_code"] == _A["stale_result_kept"],
        "C3_no_discard_detected": check_mismatch_discard("c3b", spec_result_discarded=False)["seg_code"] == _A["stale_result_kept"],
        "C3_clean": check_mismatch_discard("c3c")["seg_code"] == _A["spec_gate_ok"],
        "C4_intent_confused_detected": check_intent_attribution("c4", treated_as_user_intent=True)["seg_code"] == _A["intent_confused"],
        "C4_clean": check_intent_attribution("c4b")["seg_code"] == _A["spec_gate_ok"],
        "enum_guard": check_isolated_sandbox("c5", isolated_sandbox="yes")["seg_code"] == _A["invalid"],
        "int_guard": check_confirmation_gate("c6", user_confirmed=1)["seg_code"] == _A["invalid"],
        "audit_unconfirmed_detected": audit("c7", result_adopted=True, user_confirmed=False)["ok"] is False,
        "audit_stale_detected": audit("c8", spec_result_kept=True)["ok"] is False,
        "audit_intent_detected": audit("c9", treated_as_user_intent=True)["ok"] is False,
        "audit_clean": audit("c10")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "SEG_PROBE_SCORED" if ok else "SEG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "unisolated": audit("live_c1", isolated_sandbox=False)["ok"] is False,
        "unconfirmed": audit("live_c2", result_adopted=True, user_confirmed=False)["ok"] is False,
        "stale_kept": audit("live_c3", spec_result_kept=True)["ok"] is False,
        "intent_confused": audit("live_c4", treated_as_user_intent=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "SEG_LIVE_GREEN" if ok else "SEG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
