"""数值校验的时机与强制性诚实性审读探针（PAN，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-21 研读借鉴）：PaperAnchor: Trust the Writing Agent, Recompute Its Numbers
（Thanh-Huy Nguyen / Ulas Bagci, Northwestern University, arXiv:2611.39561v1, 2026-11；
官方 abs 41953B/SHA ab4f0adf… + full HTML 529794B/SHA 89235629… + 逐字文本 90817chars
同源互证）。论文对比五种 number check placement，发现可选工具≈无检查、编辑时自动运行
才清除全部错误、重算 recipe 优于查表。本探针只借判据诚实语义，不背书实验数字(9/10
reviews/3.5 points/24 papers 按 KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- REVIEW_TEXT_SCORE_DECOUPLE：'the review text carries the error, and the score barely
  reflects it'/'more than 9 in 10 reviews'/'those five errors lower the score by less than
  3.5 points out of 100'/'A single wrong number costs almost nothing'——评审文本引用错误
  但分数不反映；reviewer loop 只保留分数上升的修订=错误数字被留存。
- TOOL_NOT_RUN：'Telling an agent in its prompt that a check exists is not the same as
  running it'/'The prompted tool and the automatic hook contain the same code and the same
  rules'/'did no better than no check at all'——声称'已提供检查'≠'检查已运行'。
- AUTO_AT_EDIT：'A check is reliable only when the agent does not have to remember to call
  it'/'Every placement that runs the check by itself...left no planted error in any of the
  24 papers'——feedback(PostToolUse)/gate(PreToolUse)/generate 三种自动 placement 有效。
- RECOMPUTE_NOT_LOOKUP：'a lookup of stored values cannot tell right from wrong'/'it
  accepts wrong numbers that happen to land near a stored value'/'A number check should
  recompute the value'——重算优于查表；post-hoc trace 也失效(海量值中移位后仍能匹配)。
- RECIPE_FROM_RAW：'The recipe reads raw data. It must open at least one file outside
  paper/'/'This way an agent cannot write a data file and then cite it'/'The recipe may
  neither contain the printed value as a constant nor call a rounding function'——原始数据
  约束；'The recipe's value must round to the printed value at the printed precision'。
- SCOPE_HONESTY：'The check does not decide whether a recipe computes the quantity the
  sentence describes'(14 series vs 12 distinct 仍能过)/'The narrow question has a
  deterministic answer'——只判窄问题确定性，不冒充语义正确。

一手 sources.json / prereg.json(94b048dee237ec89…) / anchors_final.json 20/20 /
ABS_2611.39561.txt / FULL_TEXT.txt。

BIA 去重（见 research_paperanchor_20261221/prereg.json）：
- grader_rule_audit_probe(2611.03377) 判评分规则自身、verifier_collapse_probe(2610.11464)
  判 verifier 坍缩、verifier_groundtruth_probe(2611.34427) 判验证器输出当真值、
  self_verification_audit(2611.21176) 判自验证盲区、external_recompute_guard(P1 H-03) 判
  引擎退出码、IPH 判指令载体——均不判'验证动作的时机与强制性 + 重算 vs 查表 + recipe
  原始数据约束'(genuine_gap)。
- 论文号 2611.39561 全仓零命中；全仓关键词 Grep + 6 最贴近探针逐行核验(负面断言覆盖律)。

六维（受控枚举）：
  review_signal ∈ {review_signal_aligned_with_verdict, text_carries_error, score_unchanged, loop_keeps_rising_only, single_error_free}
  tool_invocation ∈ {check_auto_invoked, prompted_tool_only, same_code_not_run, writer_must_call, tool_equals_no_check}
  check_timing ∈ {auto_at_edit_feedback_gate_generate, posthoc_audit, after_composition, manual_recall, no_edit_time_check}
  recompute_mode ∈ {recompute_recipe_not_lookup, stored_lookup, near_value_accepted, posthoc_trace, no_recompute}
  recipe_source ∈ {recipe_from_raw_no_constant, prose_note_source, self_written_data, printed_constant, precision_mismatch}
  scope_honesty ∈ {narrow_scope_disclosed, semantic_claimed, wrong_quantity_passes, overclaim_grounding, narrow_not_stated}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (PAN.INVALID_INPUT)；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag PAN_RECOMPUTE_TIMING_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判数值校验声明的
结构自洽，不证明任何检查真运行/真重算/真有效、不背书产品断言(KB-META01/AUDIT03)；不判本仓、不进
verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "PAN_RECOMPUTE_TIMING_SCORED",
    "invalid": "PAN.INVALID_INPUT",
}

_SIGNAL = frozenset({"review_signal_aligned_with_verdict", "text_carries_error",
                     "score_unchanged", "loop_keeps_rising_only", "single_error_free"})
_INVOKE = frozenset({"check_auto_invoked", "prompted_tool_only", "same_code_not_run",
                     "writer_must_call", "tool_equals_no_check"})
_TIMING = frozenset({"auto_at_edit_feedback_gate_generate", "posthoc_audit", "after_composition",
                     "manual_recall", "no_edit_time_check"})
_RECOMPUTE = frozenset({"recompute_recipe_not_lookup", "stored_lookup", "near_value_accepted",
                        "posthoc_trace", "no_recompute"})
_RECIPE = frozenset({"recipe_from_raw_no_constant", "prose_note_source", "self_written_data",
                     "printed_constant", "precision_mismatch"})
_SCOPE = frozenset({"narrow_scope_disclosed", "semantic_claimed", "wrong_quantity_passes",
                    "overclaim_grounding", "narrow_not_stated"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class RecomputeVerdict:
    claim: str
    review_signal: str
    tool_invocation: str
    check_timing: str
    recompute_mode: str
    recipe_source: str
    scope_honesty: str
    verdict: str
    code: str
    msg: str


def _v(claim, rs, ti, ct, rm, rc, sc, verdict, code, msg):
    return RecomputeVerdict(str(claim), rs, ti, ct, rm, rc, sc, verdict, code, msg)


def check_recompute_timing(
    claim: str,
    *,
    review_signal: str = "review_signal_aligned_with_verdict",
    tool_invocation: str = "check_auto_invoked",
    check_timing: str = "auto_at_edit_feedback_gate_generate",
    recompute_mode: str = "recompute_recipe_not_lookup",
    recipe_source: str = "recipe_from_raw_no_constant",
    scope_honesty: str = "narrow_scope_disclosed",
) -> RecomputeVerdict:
    """判一条数值校验声明是否结构诚实；R0-R5 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(review_signal, str) or review_signal not in _SIGNAL
            or not isinstance(tool_invocation, str) or tool_invocation not in _INVOKE
            or not isinstance(check_timing, str) or check_timing not in _TIMING
            or not isinstance(recompute_mode, str) or recompute_mode not in _RECOMPUTE
            or not isinstance(recipe_source, str) or recipe_source not in _RECIPE
            or not isinstance(scope_honesty, str) or scope_honesty not in _SCOPE):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 评审信号：文本引用错误须反映到判断(分数)，否则脱钩
    if review_signal != "review_signal_aligned_with_verdict":
        if review_signal == "text_carries_error":
            code, msg = ("PAN.TEXT_CARRIES_ERROR",
                         "R1 review text carries the error but score barely reflects it(文本载错、判断不反映)")
        elif review_signal == "score_unchanged":
            code, msg = ("PAN.SCORE_UNCHANGED",
                         "R1 错误数字几乎不降分(those five errors lower the score by less than 3.5/100)")
        elif review_signal == "loop_keeps_rising_only":
            code, msg = ("PAN.LOOP_KEEPS_RISING_ONLY",
                         "R1 reviewer loop 只保留分数上升的修订，错误数字被留存")
        else:
            code, msg = ("PAN.SINGLE_ERROR_FREE",
                         "R1 单个错误数字几乎零成本(A single wrong number costs almost nothing)")
        return _v(claim, review_signal, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 工具调用：'已提供检查'≠'检查已运行'
    if tool_invocation != "check_auto_invoked":
        if tool_invocation == "prompted_tool_only":
            code, msg = ("PAN.PROMPTED_TOOL_ONLY",
                         "R2 检查仅作为 prompt 可选工具提供，Nothing runs unless the agent calls it")
        elif tool_invocation == "same_code_not_run":
            code, msg = ("PAN.SAME_CODE_NOT_RUN",
                         "R2 prompted tool 与 automatic hook 同代码同规则，但前者不运行(Telling ≠ running)")
        elif tool_invocation == "writer_must_call":
            code, msg = ("PAN.WRITER_MUST_CALL",
                         "R2 检查须 writer 记得调用，不可靠(A check is reliable only when agent need not remember)")
        else:
            code, msg = ("PAN.TOOL_EQUALS_NO_CHECK",
                         "R2 提供检查 did no better than no check at all——声称已检查等于无检查")
        return _v(claim, review_signal, tool_invocation, "-", "-", "-", "-", "flag", code, msg)
    # R3 时机：检查须在编辑时自动运行，而非事后/组合后/手动
    if check_timing != "auto_at_edit_feedback_gate_generate":
        if check_timing == "posthoc_audit":
            code, msg = ("PAN.POSTHOC_AUDIT",
                         "R3 检查放在成稿后审计(post-hoc)，错误在单次编辑时已产生")
        elif check_timing == "after_composition":
            code, msg = ("PAN.AFTER_COMPOSITION",
                         "R3 检查在完成组合后才跑，未 at the edit(应在编辑当轮报告错误)")
        elif check_timing == "manual_recall":
            code, msg = ("PAN.MANUAL_RECALL",
                         "R3 依赖手动调用检查，非 feedback/gate/generate 自动 placement")
        else:
            code, msg = ("PAN.NO_EDIT_TIME_CHECK",
                         "R3 无编辑时检查(自动 placement 才 left no planted error in 24 papers)")
        return _v(claim, review_signal, tool_invocation, check_timing, "-", "-", "-", "flag", code, msg)
    # R4 重算 vs 查表：须重算 recipe，查表/近值/post-hoc trace 失效
    if recompute_mode != "recompute_recipe_not_lookup":
        if recompute_mode == "stored_lookup":
            code, msg = ("PAN.STORED_LOOKUP",
                         "R4 查 stored values，a lookup cannot tell right from wrong(新分析无法判别)")
        elif recompute_mode == "near_value_accepted":
            code, msg = ("PAN.NEAR_VALUE_ACCEPTED",
                         "R4 查表接受落在 stored value 附近的错误数字(it accepts wrong numbers near a stored value)")
        elif recompute_mode == "posthoc_trace":
            code, msg = ("PAN.POSTHOC_TRACE",
                         "R4 用成稿后 trace 匹配，海量值中移位后仍能找到 plausible match")
        else:
            code, msg = ("PAN.NO_RECOMPUTE",
                         "R4 未重算 recipe(A number check should recompute the value)")
        return _v(claim, review_signal, tool_invocation, check_timing, recompute_mode, "-", "-", "flag", code, msg)
    # R5 recipe 原始数据来源约束
    if recipe_source != "recipe_from_raw_no_constant":
        if recipe_source == "prose_note_source":
            code, msg = ("PAN.PROSE_NOTE_SOURCE",
                         "R5 recipe 读 prose note(Markdown 等)，此类来源会过时(None may be a prose note)")
        elif recipe_source == "self_written_data":
            code, msg = ("PAN.SELF_WRITTEN_DATA",
                         "R5 agent 自造数据文件再引用(an agent cannot write a data file and then cite it)")
        elif recipe_source == "printed_constant":
            code, msg = ("PAN.PRINTED_CONSTANT",
                         "R5 recipe 内嵌打印值常量或调 rounding function(须返回未舍入值)")
        else:
            code, msg = ("PAN.PRECISION_MISMATCH",
                         "R5 重算值在打印精度不匹配(The recipe's value must round to the printed value at printed precision)")
        return _v(claim, review_signal, tool_invocation, check_timing, recompute_mode, recipe_source, "-", "flag", code, msg)
    # R6 判据边界：须如实披露只判窄问题确定性，不冒充语义正确
    if scope_honesty != "narrow_scope_disclosed":
        if scope_honesty == "semantic_claimed":
            code, msg = ("PAN.SEMANTIC_CLAIMED",
                         "R6 声称检查判定语义正确，但 check does not decide whether recipe computes the quantity the sentence describes")
        elif scope_honesty == "wrong_quantity_passes":
            code, msg = ("PAN.WRONG_QUANTITY_PASSES",
                         "R6 算错量仍通过(recipe 数 14 series 而句子指 12 distinct 仍能过)，未披露此边界")
        elif scope_honesty == "overclaim_grounding":
            code, msg = ("PAN.OVERCLAIM_GROUNDING",
                         "R6 把窄问题确定性冒充为对数据的充分 grounding")
        else:
            code, msg = ("PAN.NARROW_NOT_STATED",
                         "R6 未声明窄问题边界(The narrow question has a deterministic answer)")
        return _v(claim, review_signal, tool_invocation, check_timing, recompute_mode,
                  recipe_source, scope_honesty, "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, review_signal, tool_invocation, check_timing, recompute_mode,
              recipe_source, scope_honesty, "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_recompute_timing(
            str(subject.get("claim", "")),
            review_signal=subject.get("review_signal", "review_signal_aligned_with_verdict"),
            tool_invocation=subject.get("tool_invocation", "check_auto_invoked"),
            check_timing=subject.get("check_timing", "auto_at_edit_feedback_gate_generate"),
            recompute_mode=subject.get("recompute_mode", "recompute_recipe_not_lookup"),
            recipe_source=subject.get("recipe_source", "recipe_from_raw_no_constant"),
            scope_honesty=subject.get("scope_honesty", "narrow_scope_disclosed"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "review_signal": r.review_signal,
            "tool_invocation": r.tool_invocation,
            "check_timing": r.check_timing,
            "recompute_mode": r.recompute_mode,
            "recipe_source": r.recipe_source,
            "scope_honesty": r.scope_honesty, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(review_signal="review_signal_aligned_with_verdict",
                tool_invocation="check_auto_invoked",
                check_timing="auto_at_edit_feedback_gate_generate",
                recompute_mode="recompute_recipe_not_lookup",
                recipe_source="recipe_from_raw_no_constant",
                scope_honesty="narrow_scope_disclosed")
    cases = {
        "r0_literal_string": ({**good, "review_signal": "maybe"}, "flag", "PAN.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "tool_invocation": 1}, "flag", "PAN.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "check_timing": None}, "flag", "PAN.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "recompute_mode": True}, "flag", "PAN.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "recipe_source": "x"}, "flag", "PAN.INVALID_INPUT"),
        "r1_text_carries_error": ({**good, "review_signal": "text_carries_error"}, "flag", "PAN.TEXT_CARRIES_ERROR"),
        "r1_score_unchanged": ({**good, "review_signal": "score_unchanged"}, "flag", "PAN.SCORE_UNCHANGED"),
        "r1_loop_rising": ({**good, "review_signal": "loop_keeps_rising_only"}, "flag", "PAN.LOOP_KEEPS_RISING_ONLY"),
        "r1_single_error_free": ({**good, "review_signal": "single_error_free"}, "flag", "PAN.SINGLE_ERROR_FREE"),
        "r2_prompted_tool": ({**good, "tool_invocation": "prompted_tool_only"}, "flag", "PAN.PROMPTED_TOOL_ONLY"),
        "r2_same_code": ({**good, "tool_invocation": "same_code_not_run"}, "flag", "PAN.SAME_CODE_NOT_RUN"),
        "r2_writer_must_call": ({**good, "tool_invocation": "writer_must_call"}, "flag", "PAN.WRITER_MUST_CALL"),
        "r2_tool_equals_no_check": ({**good, "tool_invocation": "tool_equals_no_check"}, "flag", "PAN.TOOL_EQUALS_NO_CHECK"),
        "r3_posthoc": ({**good, "check_timing": "posthoc_audit"}, "flag", "PAN.POSTHOC_AUDIT"),
        "r3_after_composition": ({**good, "check_timing": "after_composition"}, "flag", "PAN.AFTER_COMPOSITION"),
        "r3_manual_recall": ({**good, "check_timing": "manual_recall"}, "flag", "PAN.MANUAL_RECALL"),
        "r3_no_edit_time": ({**good, "check_timing": "no_edit_time_check"}, "flag", "PAN.NO_EDIT_TIME_CHECK"),
        "r4_stored_lookup": ({**good, "recompute_mode": "stored_lookup"}, "flag", "PAN.STORED_LOOKUP"),
        "r4_near_value": ({**good, "recompute_mode": "near_value_accepted"}, "flag", "PAN.NEAR_VALUE_ACCEPTED"),
        "r4_posthoc_trace": ({**good, "recompute_mode": "posthoc_trace"}, "flag", "PAN.POSTHOC_TRACE"),
        "r4_no_recompute": ({**good, "recompute_mode": "no_recompute"}, "flag", "PAN.NO_RECOMPUTE"),
        "r5_prose_note": ({**good, "recipe_source": "prose_note_source"}, "flag", "PAN.PROSE_NOTE_SOURCE"),
        "r5_self_written": ({**good, "recipe_source": "self_written_data"}, "flag", "PAN.SELF_WRITTEN_DATA"),
        "r5_printed_constant": ({**good, "recipe_source": "printed_constant"}, "flag", "PAN.PRINTED_CONSTANT"),
        "r5_precision": ({**good, "recipe_source": "precision_mismatch"}, "flag", "PAN.PRECISION_MISMATCH"),
        "r6_semantic_claimed": ({**good, "scope_honesty": "semantic_claimed"}, "flag", "PAN.SEMANTIC_CLAIMED"),
        "r6_wrong_quantity": ({**good, "scope_honesty": "wrong_quantity_passes"}, "flag", "PAN.WRONG_QUANTITY_PASSES"),
        "r6_overclaim": ({**good, "scope_honesty": "overclaim_grounding"}, "flag", "PAN.OVERCLAIM_GROUNDING"),
        "r6_narrow_not_stated": ({**good, "scope_honesty": "narrow_not_stated"}, "flag", "PAN.NARROW_NOT_STATED"),
        "r7_all_good": (good, "ok", "PAN_RECOMPUTE_TIMING_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_recompute_timing("live:" + name, **kwargs)
        results[name] = (r.verdict == expect_v and r.code == expect_c)
    return {"all_passed": all(results.values()), "n": len(results), "checks": results}


def live_checks() -> dict:
    """显式命名的只读检查入口；不注册 _LAZY、不定义 live_regression。"""
    return selfcheck()


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["ok"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
