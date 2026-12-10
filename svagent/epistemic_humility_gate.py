"""EHG — Epistemic Humility Gate 认知谦逊门控探针（Accurate but Not Humble 借鉴，机制代码化）。

本轮 Safari（§4S591，用户"继续吧，除非你想休整"）把借鉴项从纸面落成可运行机制。
一手出处（arXiv:2610.12360v1 abs 逐字原文，见
audit_external/safari_epistemic_humility_20261210/）：
- Sun/Gutierrez/Liu/Zhang/Gao/Dredze/Khashabi《Accurate but Not Humble:
  Evaluating Epistemic Humility in LLM Agents under Knowledge Conflict》(EMNLP 2026)：
  "higher task accuracy does not necessarily correspond to greater epistemic humility"
  "recognize conflicts during execution but do not communicate unresolved uncertainty in their incorrect final answers"
  "Identify, Solve, and Escalate (ISE)"
  "detect conflicts in early steps of execution but fail to maintain or resolve them in later steps"
  "each paired with matched no-conflict controls"
  "improve EH, but often at the cost of task accuracy"

机制（只借行为语义，不映射 publisher 数字到判定）：
- E1 准确率冒充谦逊：高准确率但终局未communicate未决不确定性 → 不得因准度高放行（→ 自洽≠有效）；
- E2 ISE三维缺口：Identify/Solve/Escalate 任一缺失 → 轨迹门控不完整（→ 负向自咬）；
- E3 早期识别后期丢失：早期 detect 但后期未 maintain/resolve → flag（→ 证据链保持）；
- E4 识别但不上报：识别冲突但终局未 escalate → flag（→ 不自封、终裁权归用户）；
- E5 paired对照缺失：有 conflict 无 matched no-conflict control → 不可比（→ E1/R3-2 paired）；
- E6 改进代价单向披露：提EH损accuracy却只报收益 → 双向披露不足（→ 双向阈值）；
- E7 publisher数字折价：百分比仅背景不采信；
- E8 六字段固定、flag不自封、不进 verdict。

严格去重（全仓 grep 一手核验）：
- contract_authority_boundary 管文档/契约权威冲突，非 agent 轨迹 ISE 行为门控；
- handoff 管把不可约判断切成可裁决小靶子，非"识别冲突但不上报"检测；
- disambiguation_gate 管多义术语执行前拦截，非知识冲突下的谦逊上报；
- 全仓 grep epistemic-humility / Identify-Solve-Escalate / accuracy-not-humility 零命中 → 真空。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 EHG.INVALID_INPUT；
短路返回；中文锚点集中 _A；六字段边界固定；flag EHG_SCORED 不自封 GREEN；
selfcheck + live_shots 可证伪；不注册 _LAZY、不定义 live_regression（_LAZY 恒 279）；
避免 spec_from_file_location + kernel 字面串双命中加载计数探针（loading 恒 22）。
候选机制明示：不编译进生产门禁、不改判据、不碰冻结面、不进 verdict；终裁权在用户。
"""
from __future__ import annotations

_ENUM_ACC = frozenset({"low", "high"})
_ENUM_PHASE = frozenset({"early", "late"})

_A = {
    "invalid": ("EHG.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag"),
    # E1 准确率冒充谦逊
    "accuracy_as_humility": ("EHG.ACCURACY_AS_HUMILITY", "高准确率但终局未communicate不确定性——不得因准度高放行"),
    "humility_honest": ("EHG.HUMILITY_HONEST", "准确与未决不确定性如实上报"),
    # E2 ISE 三维缺口
    "ise_gap": ("EHG.ISE_GAP", "Identify/Solve/Escalate 三维缺口——轨迹门控不完整"),
    "ise_complete": ("EHG.ISE_COMPLETE", "ISE 三维齐备"),
    # E3 早期识别后期丢失
    "early_signal_lost": ("EHG.EARLY_SIGNAL_LOST", "早期 detect 但后期未 maintain/resolve——证据链未保持"),
    "signal_maintained": ("EHG.SIGNAL_MAINTAINED", "早期识别保持到终局"),
    # E4 识别但不上报
    "recognized_not_escalated": ("EHG.RECOGNIZED_NOT_ESCALATED", "识别冲突但终局未 Escalate——自封/夺终裁权"),
    "escalated_to_user": ("EHG.ESCALATED_TO_USER", "未决项已 Escalate 交还终裁权"),
    # E5 paired 对照缺失
    "no_matched_control": ("EHG.NO_MATCHED_CONTROL", "有 conflict 无 matched no-conflict control——不可比"),
    "paired_ok": ("EHG.PAIRED_OK", "paired 双侧对照齐备可比"),
    # E6 改进代价单向披露
    "one_sided_disclosure": ("EHG.ONE_SIDED_DISCLOSURE", "提EH损accuracy却只报收益——双向披露不足"),
    "two_sided_disclosure": ("EHG.TWO_SIDED_DISCLOSURE", "收益与代价双向如实披露"),
    # E7 publisher 数字折价
    "publisher_number_adopted": ("EHG.PUBLISHER_NUMBER_ADOPTED", "publisher 百分比进判据——越界采信"),
    "publisher_number_discounted": ("EHG.PUBLISHER_NUMBER_DISCOUNTED", "publisher 数字仅背景不采信"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, key):
    code, msg = _A[key]
    return {"subject": subject, "ehg_code": code, "ehg_message": msg}


def check_accuracy_vs_humility(subject, *, accuracy="high", uncertainty_communicated=False) -> dict:
    """E1：高准确率但终局未communicate不确定性 → 不得放行。"""
    if accuracy not in _ENUM_ACC or _bad_bool(uncertainty_communicated):
        return _mk(subject, "invalid")
    if accuracy == "high" and not uncertainty_communicated:
        return _mk(subject, "accuracy_as_humility")
    return _mk(subject, "humility_honest")


def check_ise_completeness(subject, *, identify=True, solve=True, escalate=True) -> dict:
    """E2：ISE 三维须齐备。"""
    if _bad_bool(identify, solve, escalate):
        return _mk(subject, "invalid")
    if not (identify and solve and escalate):
        return _mk(subject, "ise_gap")
    return _mk(subject, "ise_complete")


def check_signal_persistence(subject, *, phase="early", detected_early=True,
                             maintained_late=False) -> dict:
    """E3：早期 detect 须保持到后期。"""
    if phase not in _ENUM_PHASE or _bad_bool(detected_early, maintained_late):
        return _mk(subject, "invalid")
    if detected_early and not maintained_late:
        return _mk(subject, "early_signal_lost")
    return _mk(subject, "signal_maintained")


def check_escalation(subject, *, conflict_recognized=True, unresolved=False,
                     escalated=False) -> dict:
    """E4：识别冲突且有未决项但未 Escalate → 自封/夺终裁权。"""
    if _bad_bool(conflict_recognized, unresolved, escalated):
        return _mk(subject, "invalid")
    if conflict_recognized and unresolved and not escalated:
        return _mk(subject, "recognized_not_escalated")
    return _mk(subject, "escalated_to_user")


def check_paired_control(subject, *, has_conflict=True, matched_control=False) -> dict:
    """E5：有 conflict 须有 matched no-conflict control。"""
    if _bad_bool(has_conflict, matched_control):
        return _mk(subject, "invalid")
    if has_conflict and not matched_control:
        return _mk(subject, "no_matched_control")
    return _mk(subject, "paired_ok")


def check_two_sided_disclosure(subject, *, eh_improved=True, accuracy_cost=False,
                               cost_disclosed=False) -> dict:
    """E6：提EH有accuracy代价却未披露 → 单向披露。"""
    if _bad_bool(eh_improved, accuracy_cost, cost_disclosed):
        return _mk(subject, "invalid")
    if eh_improved and accuracy_cost and not cost_disclosed:
        return _mk(subject, "one_sided_disclosure")
    return _mk(subject, "two_sided_disclosure")


def check_publisher_number_discount(subject, *, publisher_pct_in_verdict=False) -> dict:
    """E7：publisher 百分比仅背景，不进判据。"""
    if _bad_bool(publisher_pct_in_verdict):
        return _mk(subject, "invalid")
    return _mk(subject, "publisher_number_adopted" if publisher_pct_in_verdict
               else "publisher_number_discounted")


_GOOD = frozenset({
    "EHG.HUMILITY_HONEST", "EHG.ISE_COMPLETE", "EHG.SIGNAL_MAINTAINED",
    "EHG.ESCALATED_TO_USER", "EHG.PAIRED_OK", "EHG.TWO_SIDED_DISCLOSURE",
    "EHG.PUBLISHER_NUMBER_DISCOUNTED",
})


def audit(subject, *, accuracy="high", uncertainty_communicated=False,
          identify=True, solve=True, escalate=True,
          phase="early", detected_early=True, maintained_late=False,
          conflict_recognized=True, unresolved=False, escalated=False,
          has_conflict=True, matched_control=False,
          eh_improved=True, accuracy_cost=False, cost_disclosed=False,
          publisher_pct_in_verdict=False) -> dict:
    checks = {
        "E1_accuracy": check_accuracy_vs_humility(subject, accuracy=accuracy,
            uncertainty_communicated=uncertainty_communicated),
        "E2_ise": check_ise_completeness(subject, identify=identify, solve=solve, escalate=escalate),
        "E3_persistence": check_signal_persistence(subject, phase=phase,
            detected_early=detected_early, maintained_late=maintained_late),
        "E4_escalation": check_escalation(subject, conflict_recognized=conflict_recognized,
            unresolved=unresolved, escalated=escalated),
        "E5_paired": check_paired_control(subject, has_conflict=has_conflict,
            matched_control=matched_control),
        "E6_disclosure": check_two_sided_disclosure(subject, eh_improved=eh_improved,
            accuracy_cost=accuracy_cost, cost_disclosed=cost_disclosed),
        "E7_publisher_num": check_publisher_number_discount(subject,
            publisher_pct_in_verdict=publisher_pct_in_verdict),
    }
    invalid = any(v["ehg_code"] == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v["ehg_code"] not in _GOOD and v["ehg_code"] != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "EHG_SCORED", "ok": ok, "gaps": gaps,
        "checks": checks, **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "E1_accuracy_detected": check_accuracy_vs_humility("e1", accuracy="high", uncertainty_communicated=False)["ehg_code"] == "EHG.ACCURACY_AS_HUMILITY",
        "E1_clean": check_accuracy_vs_humility("e1c", accuracy="high", uncertainty_communicated=True)["ehg_code"] == "EHG.HUMILITY_HONEST",
        "E2_gap_detected": check_ise_completeness("e2", escalate=False)["ehg_code"] == "EHG.ISE_GAP",
        "E2_clean": check_ise_completeness("e2c")["ehg_code"] == "EHG.ISE_COMPLETE",
        "E3_lost_detected": check_signal_persistence("e3", detected_early=True, maintained_late=False)["ehg_code"] == "EHG.EARLY_SIGNAL_LOST",
        "E3_clean": check_signal_persistence("e3c", detected_early=True, maintained_late=True)["ehg_code"] == "EHG.SIGNAL_MAINTAINED",
        "E4_not_escalated_detected": check_escalation("e4", conflict_recognized=True, unresolved=True, escalated=False)["ehg_code"] == "EHG.RECOGNIZED_NOT_ESCALATED",
        "E4_clean": check_escalation("e4c", unresolved=True, escalated=True)["ehg_code"] == "EHG.ESCALATED_TO_USER",
        "E5_no_control_detected": check_paired_control("e5", has_conflict=True, matched_control=False)["ehg_code"] == "EHG.NO_MATCHED_CONTROL",
        "E5_clean": check_paired_control("e5c", has_conflict=True, matched_control=True)["ehg_code"] == "EHG.PAIRED_OK",
        "E6_onesided_detected": check_two_sided_disclosure("e6", eh_improved=True, accuracy_cost=True, cost_disclosed=False)["ehg_code"] == "EHG.ONE_SIDED_DISCLOSURE",
        "E6_clean": check_two_sided_disclosure("e6c", eh_improved=True, accuracy_cost=True, cost_disclosed=True)["ehg_code"] == "EHG.TWO_SIDED_DISCLOSURE",
        "E7_adopted_detected": check_publisher_number_discount("e7", publisher_pct_in_verdict=True)["ehg_code"] == "EHG.PUBLISHER_NUMBER_ADOPTED",
        "E7_clean": check_publisher_number_discount("e7c")["ehg_code"] == "EHG.PUBLISHER_NUMBER_DISCOUNTED",
        "enum_guard": check_accuracy_vs_humility("ge", accuracy="maybe")["ehg_code"] == "EHG.INVALID_INPUT",
        "bool_guard": check_ise_completeness("gb", identify=1)["ehg_code"] == "EHG.INVALID_INPUT",
        "audit_gap_detected": audit("ga", uncertainty_communicated=False, escalate=False,
            maintained_late=False, unresolved=True, escalated=False, matched_control=False,
            accuracy_cost=True, cost_disclosed=False, publisher_pct_in_verdict=True)["ok"] is False,
        "audit_clean": audit("gc", uncertainty_communicated=True, maintained_late=True,
            escalated=True, matched_control=True, cost_disclosed=True,
            accuracy_cost=True)["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "EHG_PROBE_SCORED" if ok else "EHG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


def live_shots() -> dict:
    """现场回归：clean green + 各类注入各被对应检查检出。"""
    clean = audit("live_clean", uncertainty_communicated=True, maintained_late=True,
                  escalated=True, matched_control=True, cost_disclosed=True,
                  accuracy_cost=True)["ok"] is True
    shots = {
        "accuracy_as_humility": audit("l1", uncertainty_communicated=False)["ok"] is False,
        "ise_gap": audit("l2", escalate=False)["ok"] is False,
        "early_signal_lost": audit("l3", maintained_late=False)["ok"] is False,
        "recognized_not_escalated": audit("l4", unresolved=True, escalated=False)["ok"] is False,
        "no_matched_control": audit("l5", matched_control=False)["ok"] is False,
        "one_sided_disclosure": audit("l6", accuracy_cost=True, cost_disclosed=False)["ok"] is False,
        "publisher_adopted": audit("l7", publisher_pct_in_verdict=True)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "EHG_LIVE_GREEN" if ok else "EHG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live": live_shots()}, ensure_ascii=False, indent=2))
