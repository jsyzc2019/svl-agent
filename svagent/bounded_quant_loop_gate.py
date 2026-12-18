"""Bounded agentic quant research loop 证据纪律探针（BQL，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-18 自主 Safari）一手源：
Henry Zhang《Hard to Fool: A Bounded LLM Research Loop for Quantitative Finance,
and What Two Dozen Campaigns Found》arXiv:2611.06607v1（2026-11-04, q-fin.CP/TR）。
一手：ABS_2611.06607.txt(SHA d5892691…) + METHOD_2611.06607.txt(SHA 82cfe0df…)，
curl 直连受限、正文经渲染通道落盘。站点称引擎 open source
(https://github.com/henryzhangpku/autonomous-quant-researcher)，网页未明确 license 名。
finance 数字(Sharpe 2.94→0.26、+5.69/+4.82/+0.52 等)按 KB-RSI07 折价，只借证据纪律结构、不背书、
不判任何策略真伪。

核心可借鉴机制（只借证据诚实语义，六个维度）：
- M1 declarative_boundary：模型只输出数据不输出代码("the model emits data, not code")，固定词表 schema，
  越界字段/无效JSON/超范围参数须在科学评估前拒绝("rejected before any scientific evaluation")；
  移除可执行字段而非沙箱化("no model-written code to sandbox")。
- M2 one_use_holdout：final holdout 只能经不可逆 durable receipt 打开恰好一次
  ("opened exactly once, after a durable receipt is written")，崩溃后仍消耗不可重试
  ("Holdout access is resolved only after an irreversible receipt has been written durably")，
  预算耗尽是 pause 非 success("Budget exhaustion is a pause, never a success")。
- M3 conjunctive_gates：接受须绝对门槛合取("a conjunction of absolute gates"：edge/net P&L/bootstrap
  下界/高成本/样本 floors)，score 仅对通过者排序不能准入
  ("chooses among candidates that passed; it cannot admit one")，单分数不得准入("never a single score")，
  control-relative 仅诊断不能救。
- M4 pretrial_duplicate_refusal：formulation 与 trial 分计数("Formulations and scientific trials are counted
  separately")，语义近重复在消耗 trial 前拒绝("Duplicates are refused before they spend a trial")，
  每 descriptor family 配额≤2("at most two candidates per descriptor family")。
- M5 hashchain_ledger：每事件带前驱哈希构成 append-only ledger("hash-chained, append-only ledger")，
  编辑/删除/重排 fail closed("Editing, removing or reordering an event makes the campaign fail closed")，
  finding 带 authority stamp("research_only, execution_authorized: false")。
- M6 sha_prereg_binding：spec 与 verdict 代码双 SHA-256 绑定入 ledger
  ("bound by SHA-256 into the ledger")，typed 数据未满足拒绝运行，receipt 在数据读取前写入，每 campaign 判一次。

prereg.json SHA 83f31d47… 锁于 2026-12-18 10:50:01 CST（编译前，17/17 锚点逐字命中）；
bia/深读见 research_bounded_quant_loop_20261218/。

BIA 去重：Grep 全仓 svagent/*.py+tests+治理工具 多组中英文正则 + Explore 逐行核验 10 近亲
(XDOM/ERP/RVEX/EVALIND/IAP/CAB/GSS/VOG/DVE/EVOFW)：M1 与 IAP(权威倒向可执行实现)方向相反；
M2/M3/M4/M6 无同构(XDOM/ERP/DVE 只判 holdout 冻结隔离迁移/噪声诊断；VOG 是文本逐字抄袭尺)；
M5 治理层 append-only 是实现非被审查判据。六维全部 genuine_gap → 编译 BQL。

六维（受控枚举，每维 4 值）：
  declarative_boundary ∈ {data_only_schema_rejected_pre_eval, executable_code_emitted, schema_absent, unvalidated_freeform}
  one_use_holdout ∈ {receipt_one_use_irreversible, holdout_reopenable, holdout_unfrozen, budget_exhaustion_as_success}
  conjunctive_gates ∈ {absolute_gates_conjunction, single_score_admission, score_admits_failed, control_relative_rescues}
  pretrial_duplicate_refusal ∈ {dedup_and_family_quota_pretrial, duplicates_spend_trial, no_dedup, quota_absent}
  hashchain_ledger ∈ {chained_fail_closed_with_stamp, mutable_ledger, no_predecessor_hash, authority_stamp_absent}
  sha_prereg_binding ∈ {spec_code_sha_bound_receipt_first, prereg_after_data_read, single_sha_only, no_prereg}

纪律：纯只读确定性；受控枚举；字面串/整数/None/True 伪装→flag BQL.INVALID_INPUT；R0-R6 短路返回，
不事后加权(防 Goodhart)；六字段边界固定；flag BQL.EVIDENCE_DISCIPLINE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks 纯内存)；只判 agentic 研究循环的证据纪律结构诚实，
不判任何策略真伪、不背书 finance 数字(KB-R07 存在≠有效)；不判本仓、不进 verdict/门禁、不碰冻结面、
不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "BQL.EVIDENCE_DISCIPLINE_SCORED",
    "invalid": "BQL.INVALID_INPUT",
}

_BOUNDARY = frozenset({
    "data_only_schema_rejected_pre_eval", "executable_code_emitted",
    "schema_absent", "unvalidated_freeform",
})
_HOLDOUT = frozenset({
    "receipt_one_use_irreversible", "holdout_reopenable",
    "holdout_unfrozen", "budget_exhaustion_as_success",
})
_GATES = frozenset({
    "absolute_gates_conjunction", "single_score_admission",
    "score_admits_failed", "control_relative_rescues",
})
_DEDUP = frozenset({
    "dedup_and_family_quota_pretrial", "duplicates_spend_trial",
    "no_dedup", "quota_absent",
})
_LEDGER = frozenset({
    "chained_fail_closed_with_stamp", "mutable_ledger",
    "no_predecessor_hash", "authority_stamp_absent",
})
_PREREG = frozenset({
    "spec_code_sha_bound_receipt_first", "prereg_after_data_read",
    "single_sha_only", "no_prereg",
})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class BoundedQuantLoopVerdict:
    subject: str
    declarative_boundary: object
    one_use_holdout: object
    conjunctive_gates: object
    pretrial_duplicate_refusal: object
    hashchain_ledger: object
    sha_prereg_binding: object
    verdict: str
    code: str
    msg: str


def _v(subject, db, oh, cg, dr, hl, sp, verdict, code, msg):
    return BoundedQuantLoopVerdict(str(subject), db, oh, cg, dr, hl, sp, verdict, code, msg)


def check_bounded_quant_loop(
    subject: str,
    *,
    declarative_boundary: str = "data_only_schema_rejected_pre_eval",
    one_use_holdout: str = "receipt_one_use_irreversible",
    conjunctive_gates: str = "absolute_gates_conjunction",
    pretrial_duplicate_refusal: str = "dedup_and_family_quota_pretrial",
    hashchain_ledger: str = "chained_fail_closed_with_stamp",
    sha_prereg_binding: str = "spec_code_sha_bound_receipt_first",
) -> BoundedQuantLoopVerdict:
    """判 agentic 量化研究循环的证据纪律；R0-R6 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(subject, str)
            or not isinstance(declarative_boundary, str) or declarative_boundary not in _BOUNDARY
            or not isinstance(one_use_holdout, str) or one_use_holdout not in _HOLDOUT
            or not isinstance(conjunctive_gates, str) or conjunctive_gates not in _GATES
            or not isinstance(pretrial_duplicate_refusal, str) or pretrial_duplicate_refusal not in _DEDUP
            or not isinstance(hashchain_ledger, str) or hashchain_ledger not in _LEDGER
            or not isinstance(sha_prereg_binding, str) or sha_prereg_binding not in _PREREG):
        return _v(subject, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"],
                  "R0 枚举/类型非法(含真 bool 伪装)")

    # R1 declarative_boundary：模型只输出数据，越界须在科学评估前拒绝，无代码可沙箱
    if declarative_boundary != "data_only_schema_rejected_pre_eval":
        code = {
            "executable_code_emitted": "BQL.EXECUTABLE_CODE_EMITTED",
            "schema_absent": "BQL.SCHEMA_ABSENT",
            "unvalidated_freeform": "BQL.UNVALIDATED_FREEFORM",
        }.get(declarative_boundary, _A["invalid"])
        msg = ("R1 声明边界破坏：模型须只输出数据不输出代码('the model emits data, not code')，"
               "固定词表 schema 的越界字段/无效JSON/超范围参数须在科学评估前拒绝"
               "('rejected before any scientific evaluation')；移除可执行字段而非沙箱化"
               "('no model-written code to sandbox')")
        return _v(subject, declarative_boundary, "-", "-", "-", "-", "-", "flag", code, msg)

    # R2 one_use_holdout：holdout 经不可逆 receipt 恰好一次，崩溃消耗不可重试，预算耗尽 pause
    if one_use_holdout != "receipt_one_use_irreversible":
        code = {
            "holdout_reopenable": "BQL.HOLDOUT_REOPENABLE",
            "holdout_unfrozen": "BQL.HOLDOUT_UNFROZEN",
            "budget_exhaustion_as_success": "BQL.BUDGET_EXHAUSTION_AS_SUCCESS",
        }.get(one_use_holdout, _A["invalid"])
        msg = ("R2 一次性留出被破坏：final holdout 只能经不可逆 durable receipt 打开恰好一次"
               "('opened exactly once, after a durable receipt is written')，崩溃后仍消耗不可重试，"
               "预算耗尽是 pause 非 success('Budget exhaustion is a pause, never a success')")
        return _v(subject, declarative_boundary, one_use_holdout, "-", "-", "-", "-", "flag", code, msg)

    # R3 conjunctive_gates：绝对门槛合取，score 仅排序不准入，control-relative 仅诊断
    if conjunctive_gates != "absolute_gates_conjunction":
        code = {
            "single_score_admission": "BQL.SINGLE_SCORE_ADMISSION",
            "score_admits_failed": "BQL.SCORE_ADMITS_FAILED",
            "control_relative_rescues": "BQL.CONTROL_RELATIVE_RESCUES",
        }.get(conjunctive_gates, _A["invalid"])
        msg = ("R3 准入判据错误：接受须绝对门槛合取('a conjunction of absolute gates': edge/net P&L/"
               "bootstrap 下界/高成本/样本floors)，score 只对通过者排序不能准入"
               "('chooses among candidates that passed; it cannot admit one')，单分数不得准入('never a single score')")
        return _v(subject, declarative_boundary, one_use_holdout, conjunctive_gates,
                 "-", "-", "-", "flag", code, msg)

    # R4 pretrial_duplicate_refusal：formulation/trial 分计数，近重复消耗 trial 前拒绝，family 配额≤2
    if pretrial_duplicate_refusal != "dedup_and_family_quota_pretrial":
        code = {
            "duplicates_spend_trial": "BQL.DUPLICATES_SPEND_TRIAL",
            "no_dedup": "BQL.NO_DEDUP",
            "quota_absent": "BQL.QUOTA_ABSENT",
        }.get(pretrial_duplicate_refusal, _A["invalid"])
        msg = ("R4 试验预算被浪费：formulation 与 trial 须分计数"
               "('Formulations and scientific trials are counted separately')，语义近重复须在消耗 trial 前拒绝"
               "('Duplicates are refused before they spend a trial')，每 descriptor family 配额≤2"
               "('at most two candidates per descriptor family')")
        return _v(subject, declarative_boundary, one_use_holdout, conjunctive_gates,
                  pretrial_duplicate_refusal, "-", "-", "flag", code, msg)

    # R5 hashchain_ledger：前驱哈希链 + 编辑/删除/重排 fail closed + authority stamp
    if hashchain_ledger != "chained_fail_closed_with_stamp":
        code = {
            "mutable_ledger": "BQL.MUTABLE_LEDGER",
            "no_predecessor_hash": "BQL.NO_PREDECESSOR_HASH",
            "authority_stamp_absent": "BQL.AUTHORITY_STAMP_ABSENT",
        }.get(hashchain_ledger, _A["invalid"])
        msg = ("R5 账本不可信：每事件须带前驱哈希构成 append-only ledger"
               "('hash-chained, append-only ledger')，编辑/删除/重排 fail closed"
               "('Editing, removing or reordering an event makes the campaign fail closed')，"
               "surviving finding 须带 research_only + execution_authorized:false stamp")
        return _v(subject, declarative_boundary, one_use_holdout, conjunctive_gates,
                  pretrial_duplicate_refusal, hashchain_ledger, "-", "flag", code, msg)

    # R6 sha_prereg_binding：spec + verdict 代码双 SHA 绑定，receipt 先于读数据，每 campaign 判一次
    if sha_prereg_binding != "spec_code_sha_bound_receipt_first":
        code = {
            "prereg_after_data_read": "BQL.PREREG_AFTER_DATA_READ",
            "single_sha_only": "BQL.SINGLE_SHA_ONLY",
            "no_prereg": "BQL.NO_PREREG",
        }.get(sha_prereg_binding, _A["invalid"])
        msg = ("R6 预注册不可信：spec 与 verdict 代码须双 SHA-256 绑定入 ledger"
               "('bound by SHA-256 into the ledger')，typed 数据未满足拒绝运行，receipt 在数据读取前写入，"
               "每 campaign 判一次；读数据后才注册或仅单 SHA 不足")
        return _v(subject, declarative_boundary, one_use_holdout, conjunctive_gates,
                  pretrial_duplicate_refusal, hashchain_ledger, sha_prereg_binding, "flag", code, msg)

    return _v(subject, declarative_boundary, one_use_holdout, conjunctive_gates,
              pretrial_duplicate_refusal, hashchain_ledger, sha_prereg_binding, "ok", _A["ok"],
              "声明式边界+一次性holdout+绝对门槛合取+试验前拒重复+哈希链账本+双SHA预注册(仅结构判定，不自封)")


def audit(v: BoundedQuantLoopVerdict) -> dict:
    """把判定转成可机读字典（六字段边界恒定）。"""
    return {
        "verdict": v.verdict,
        "code": v.code,
        "declarative_boundary": v.declarative_boundary,
        "one_use_holdout": v.one_use_holdout,
        "conjunctive_gates": v.conjunctive_gates,
        "pretrial_duplicate_refusal": v.pretrial_duplicate_refusal,
        "hashchain_ledger": v.hashchain_ledger,
        "sha_prereg_binding": v.sha_prereg_binding,
        "six_fields": dict(_SIX),
    }


def live_checks() -> dict:
    """纯内存只读结构自检（不联网/不读文件/不写外部）。"""
    ok = check_bounded_quant_loop("bql@live")
    return {
        "selfcheck_total": selfcheck()["total"],
        "ok_code": ok.code,
        "ok_verdict": ok.verdict,
        "six_fields": dict(_SIX),
    }


def selfcheck() -> dict:
    checks = []

    def ck(name, got, exp):
        checks.append((name, got == exp, got, exp))

    # R1 declarative_boundary
    ck("r1_exec_code", check_bounded_quant_loop("s", declarative_boundary="executable_code_emitted").code, "BQL.EXECUTABLE_CODE_EMITTED")
    ck("r1_schema_absent", check_bounded_quant_loop("s", declarative_boundary="schema_absent").code, "BQL.SCHEMA_ABSENT")
    ck("r1_freeform", check_bounded_quant_loop("s", declarative_boundary="unvalidated_freeform").code, "BQL.UNVALIDATED_FREEFORM")
    # R2 one_use_holdout
    ck("r2_reopenable", check_bounded_quant_loop("s", one_use_holdout="holdout_reopenable").code, "BQL.HOLDOUT_REOPENABLE")
    ck("r2_unfrozen", check_bounded_quant_loop("s", one_use_holdout="holdout_unfrozen").code, "BQL.HOLDOUT_UNFROZEN")
    ck("r2_budget_success", check_bounded_quant_loop("s", one_use_holdout="budget_exhaustion_as_success").code, "BQL.BUDGET_EXHAUSTION_AS_SUCCESS")
    # R3 conjunctive_gates
    ck("r3_single_score", check_bounded_quant_loop("s", conjunctive_gates="single_score_admission").code, "BQL.SINGLE_SCORE_ADMISSION")
    ck("r3_score_admits_failed", check_bounded_quant_loop("s", conjunctive_gates="score_admits_failed").code, "BQL.SCORE_ADMITS_FAILED")
    ck("r3_control_rescues", check_bounded_quant_loop("s", conjunctive_gates="control_relative_rescues").code, "BQL.CONTROL_RELATIVE_RESCUES")
    # R4 pretrial_duplicate_refusal
    ck("r4_dup_spend", check_bounded_quant_loop("s", pretrial_duplicate_refusal="duplicates_spend_trial").code, "BQL.DUPLICATES_SPEND_TRIAL")
    ck("r4_no_dedup", check_bounded_quant_loop("s", pretrial_duplicate_refusal="no_dedup").code, "BQL.NO_DEDUP")
    ck("r4_quota_absent", check_bounded_quant_loop("s", pretrial_duplicate_refusal="quota_absent").code, "BQL.QUOTA_ABSENT")
    # R5 hashchain_ledger
    ck("r5_mutable", check_bounded_quant_loop("s", hashchain_ledger="mutable_ledger").code, "BQL.MUTABLE_LEDGER")
    ck("r5_no_hash", check_bounded_quant_loop("s", hashchain_ledger="no_predecessor_hash").code, "BQL.NO_PREDECESSOR_HASH")
    ck("r5_no_stamp", check_bounded_quant_loop("s", hashchain_ledger="authority_stamp_absent").code, "BQL.AUTHORITY_STAMP_ABSENT")
    # R6 sha_prereg_binding
    ck("r6_after_read", check_bounded_quant_loop("s", sha_prereg_binding="prereg_after_data_read").code, "BQL.PREREG_AFTER_DATA_READ")
    ck("r6_single_sha", check_bounded_quant_loop("s", sha_prereg_binding="single_sha_only").code, "BQL.SINGLE_SHA_ONLY")
    ck("r6_no_prereg", check_bounded_quant_loop("s", sha_prereg_binding="no_prereg").code, "BQL.NO_PREREG")
    # R0 类型伪装
    ck("r0_int", check_bounded_quant_loop(123).code, _A["invalid"])
    ck("r0_none", check_bounded_quant_loop("s", declarative_boundary=None).code, _A["invalid"])
    ck("r0_true", check_bounded_quant_loop("s", one_use_holdout=True).code, _A["invalid"])
    ck("r0_int2", check_bounded_quant_loop("s", conjunctive_gates=1).code, _A["invalid"])
    ck("r0_literal", check_bounded_quant_loop("s", hashchain_ledger="whatever").code, _A["invalid"])
    ck("r0_boundary_true", check_bounded_quant_loop("s", declarative_boundary=True).code, _A["invalid"])
    ck("r0_dedup_int", check_bounded_quant_loop("s", pretrial_duplicate_refusal=0).code, _A["invalid"])
    ck("r0_prereg_true", check_bounded_quant_loop("s", sha_prereg_binding=True).code, _A["invalid"])
    # 短路顺序
    ck("short_r0_over_r1", check_bounded_quant_loop("s", declarative_boundary=True, one_use_holdout="holdout_reopenable").code, _A["invalid"])
    ck("short_r1_over_r2", check_bounded_quant_loop("s", declarative_boundary="schema_absent", one_use_holdout="holdout_reopenable").code, "BQL.SCHEMA_ABSENT")
    ck("short_r2_over_r3", check_bounded_quant_loop("s", one_use_holdout="holdout_reopenable", conjunctive_gates="single_score_admission").code, "BQL.HOLDOUT_REOPENABLE")
    ck("short_r3_over_r4", check_bounded_quant_loop("s", conjunctive_gates="single_score_admission", pretrial_duplicate_refusal="no_dedup").code, "BQL.SINGLE_SCORE_ADMISSION")
    ck("short_r4_over_r5", check_bounded_quant_loop("s", pretrial_duplicate_refusal="no_dedup", hashchain_ledger="mutable_ledger").code, "BQL.NO_DEDUP")
    ck("short_r5_over_r6", check_bounded_quant_loop("s", hashchain_ledger="mutable_ledger", sha_prereg_binding="no_prereg").code, "BQL.MUTABLE_LEDGER")
    # OK + 六字段
    ck("ok_code", check_bounded_quant_loop("s").code, _A["ok"])
    ck("ok_verdict", check_bounded_quant_loop("s").verdict, "ok")
    ck("six_ok", audit(check_bounded_quant_loop("s"))["six_fields"], _SIX)
    ck("six_flag", audit(check_bounded_quant_loop("s", sha_prereg_binding="no_prereg"))["six_fields"], _SIX)

    passed = sum(1 for _, ok, _, _ in checks if ok)
    return {"total": len(checks), "passed": passed,
            "failed": [n for n, ok, _, _ in checks if not ok]}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks(),
                      "sample": audit(check_bounded_quant_loop("demo"))},
                     ensure_ascii=False, indent=2))
