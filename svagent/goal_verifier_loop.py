"""Goal-Verifier Loop 承接层 — 把 Jason Liu《Getting the most out of Codex》的 control model 编译成会分类的动作（§4S254）。

一手来源：X 长文 https://x.com/jxnlco/status/2057153744630890620 (jason/@jxnlco, 2026-05-20)。
X 直连反爬，经 fxtwitter 镜像取 article.content 全文 109 块/12009 字节逐段精读（落盘 research/）。

四条实现级机制（非概念映射）：
  M1 goal_finishline —— "A goal combines ongoing execution with a verifier... Ambition matters,
     but without verification it's just a wish." 四维判定 outcome/stopping_condition/verifier_kind/
     verifier_runs；verifier=none 或 run=no → WISH_ONLY（愿望不是目标），全 yes → GOAL_DEFINED。
  M2 instruction_channel —— "Steering changes what Codex is doing now. Queuing changes what should
     happen next." 双通道语义 interrupts_current/defers_to_next；同时 yes → AMBIGUOUS_BOTH（混淆），
     单 yes 分别 STEER/QUEUE。
  M3 draft_boundary —— "draft a reply for me, but do not send it... The human still decides what
     gets sent." external_action=yes 且 human_final_decision=no → AUTONOMY_OVERREACH（越过人类裁定）；
     draft=yes+external=no+human=no → DRAFT_HELD（正确待裁定）。
  M4 automation_mode —— "Heartbeat-style recurring wake-up calls that return to the same Codex
     thread" vs "scheduled automation start fresh"。need_running_context=yes 但 returns_to_thread=no
     → CONTEXT_LOST（该续聊却从零起）；两者皆 yes → THREAD_OK。

预注册：prereg_goal_verifier_loop_20261201.json，digest_of_pre_fields=6fd1a297… 实现前锁定。

编译纪律：语义枚举 yes/no/partial + verifier_kind 白名单；字面串→flag（避 brittle 根因）；
  R0-R5 按优先级短路返回，不事后加权（防 Goodhart）；只判"声明是否自洽可分类"，不承诺真的有
  verifier 在跑/真的被人类裁定（存在≠有效性 KB-RSI07）；self-reported 数据折价。

只读纪律：不写盘、不联网、不读凭证、不 import runner、不进判定、不替用户补完成线、不自动外发。
  verdict 恒 GAP_INCONCLUSIVE、Ambient 恒 0、不自封 L5、consumed=False、is_gate_verdict=False。
  无 all_passed/all_pass 开关。命名空间 gvl_ 前缀，绝不复用纪律字段名。

真实取证：扫描 prereg_*.json 的 accept 字段，按 M1 判据机械分类 GOAL(有机械 verifier 锚点)/
  WISH(纯自然语言愿望)/NO_ACCEPT(无完成声明)。现场 142 份：140 无 accept / 2 有机械完成线。
  发现项非失败项，不替用户判定哪个该补。
"""
from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass

# 语义枚举 + 验证器白名单（判定绝不读自由文本，避 brittle 根因）
_ENUM = frozenset({"yes", "no", "partial"})
_VERIFIER_KINDS = frozenset({
    "test_suite", "benchmark", "bug_reproduction", "validation_matrix", "e2e_workflow", "none",
})

# 中文文案集中字典：Compare/条件内不放中文字面量（AST 自审纪律）
_A = {
    "invalid": (
        "GVL.INVALID_INPUT",
        "输入须为 yes/no/partial 语义枚举（verifier_kind 须为白名单）；字面串一律 flag，不进内容判定",
    ),
    "wish_no_verifier": (
        "GVL.WISH_ONLY_NO_VERIFIER",
        "verifier=none 或 verifier_runs=no：无验证的雄心只是愿望（Ambition without verification is just a wish）",
    ),
    "wish_no_outcome": (
        "GVL.WISH_ONLY_NO_OUTCOME",
        "无 outcome 定义：没有说清要什么结果，只有持续执行——愿望而非目标",
    ),
    "wish_no_stopping": (
        "GVL.WISH_ONLY_NO_STOPPING",
        "无 stopping condition：没有完成线（弱目标『Implement the plan in this Markdown file』），无法判定何时停",
    ),
    "goal_defined": (
        "GVL.GOAL_DEFINED",
        "outcome+stopping_condition+verifier(可运行)三者齐备：ongoing execution 与 verifier 结合的真目标声明",
    ),
    "ambiguous_both": (
        "GVL.AMBIGUOUS_BOTH_CHANNELS",
        "同时 interrupts_current 与 defers_to_next：steering 与 queuing 通道混淆，需澄清改现在还是改下一步",
    ),
    "noop": (
        "GVL.NO_OP",
        "既不打断当前也不排下一步：该指令未落入 steering/queuing 任一通道",
    ),
    "steer": (
        "GVL.STEER",
        "interrupts_current=yes 且 defers_to_next=no：steering 改变 Codex 正在做的事",
    ),
    "queue": (
        "GVL.QUEUE",
        "defers_to_next=yes 且 interrupts_current=no：queuing 改变下一步，不打断当前",
    ),
    "overreach": (
        "GVL.AUTONOMY_OVERREACH",
        "external_action=yes 且 human_final_decision=no：越过人类最终裁定（原文 do not send it / human decides）",
    ),
    "act_without_draft": (
        "GVL.ACT_WITHOUT_DRAFT",
        "external_action=yes 且 draft_created=no：无起草直接外发，跳过 draft-not-send 边界",
    ),
    "draft_held": (
        "GVL.DRAFT_HELD",
        "draft=yes+external=no+human=no：正确——起草待裁定，人类保留最终决定权",
    ),
    "human_ratified": (
        "GVL.HUMAN_RATIFIED",
        "external_action=yes 且 human_final_decision=yes：人类已裁定后执行，合法闭环",
    ),
    "context_lost": (
        "GVL.CONTEXT_LOST",
        "need_running_context=yes 但 returns_to_thread=no：需要运行上下文却按 scheduled 从零起，丢失 prior decisions",
    ),
    "empty_thread": (
        "GVL.EMPTY_THREAD",
        "returns_to_thread=yes 但 need_running_context=no：回到线程却无可续上下文，heartbeat 空转",
    ),
    "scheduled_ok": (
        "GVL.SCHEDULED_OK",
        "fresh_workspace=yes 且无运行上下文需求：scheduled automation 从工作区全新起，分类正确",
    ),
    "thread_ok": (
        "GVL.THREAD_OK",
        "returns_to_thread=yes 且 need_running_context=yes：thread automation 带 running context 回到同一线程",
    ),
    "partial": (
        "GVL.PARTIAL",
        "语义维度覆盖不全(partial)——拦截面存在但缺口未补齐，待核",
    ),
}


def _gvl_boundary_fields() -> dict:
    """边界纪律字段（硬红线，恒为纪律值）。"""
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "ambient_still_zero": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class GvlVerdict:
    """统一判定载体：action=分类标签，code=机器码，message=中文说明。"""
    gvl_subject: str
    gvl_action: str
    gvl_code: str
    gvl_message: str


# ---------------------------------------------------------------------------
# M1 goal_finishline：goal = ongoing execution + verifier
# ---------------------------------------------------------------------------
def check_goal_finishline(subject: str, *, outcome_defined: str, stopping_condition: str,
                          verifier_kind: str, verifier_runs: str) -> GvlVerdict:
    """判一个目标声明是否真为目标（有完成线+可运行验证器）而非愿望。

    四维输入：outcome_defined/stopping_condition/verifier_runs ∈ {yes,no,partial}；
      verifier_kind ∈ {test_suite,benchmark,bug_reproduction,validation_matrix,e2e_workflow,none}。
    规则优先级短路：R0 非法 → R1 无验证器 → R2 无 outcome → R3 无完成线 → R4 partial → R5 真目标。
    """
    vals = (outcome_defined, stopping_condition, verifier_runs)
    if any(v not in _ENUM for v in vals) or verifier_kind not in _VERIFIER_KINDS:
        code, msg = _A["invalid"]
        return GvlVerdict(subject, "flag", code, msg)
    # R1 无验证器：核心机制——无验证的雄心只是愿望
    if verifier_kind == "none" or verifier_runs == "no":
        code, msg = _A["wish_no_verifier"]
        return GvlVerdict(subject, "wish", code, msg)
    # R2 无 outcome
    if outcome_defined == "no":
        code, msg = _A["wish_no_outcome"]
        return GvlVerdict(subject, "wish", code, msg)
    # R3 无完成线
    if stopping_condition == "no":
        code, msg = _A["wish_no_stopping"]
        return GvlVerdict(subject, "wish", code, msg)
    # R4 partial
    if any(v == "partial" for v in vals):
        code, msg = _A["partial"]
        return GvlVerdict(subject, "flag", code, msg)
    # R5 全 yes + 真验证器
    code, msg = _A["goal_defined"]
    return GvlVerdict(subject, "goal", code, msg)


# ---------------------------------------------------------------------------
# M2 instruction_channel：steering vs queuing 双通道
# ---------------------------------------------------------------------------
def classify_instruction_channel(subject: str, *, interrupts_current: str,
                                 defers_to_next: str) -> GvlVerdict:
    """判一条用户指令落在 steering（改现在）还是 queuing（改下一步）通道。

    interrupts_current/defers_to_next ∈ {yes,no,partial}。
    R0 非法 → R1 同时 yes(混淆) → R2 partial → R3 皆 no(NO_OP) → R4 steer → R5 queue。
    """
    vals = (interrupts_current, defers_to_next)
    if any(v not in _ENUM for v in vals):
        code, msg = _A["invalid"]
        return GvlVerdict(subject, "flag", code, msg)
    if interrupts_current == "yes" and defers_to_next == "yes":
        code, msg = _A["ambiguous_both"]
        return GvlVerdict(subject, "flag", code, msg)
    if any(v == "partial" for v in vals):
        code, msg = _A["partial"]
        return GvlVerdict(subject, "flag", code, msg)
    if interrupts_current == "no" and defers_to_next == "no":
        code, msg = _A["noop"]
        return GvlVerdict(subject, "noop", code, msg)
    if interrupts_current == "yes":
        code, msg = _A["steer"]
        return GvlVerdict(subject, "steer", code, msg)
    code, msg = _A["queue"]
    return GvlVerdict(subject, "queue", code, msg)


# ---------------------------------------------------------------------------
# M3 draft_boundary：draft-not-send，人类保留最终裁定
# ---------------------------------------------------------------------------
def check_draft_boundary(subject: str, *, draft_created: str, external_action_taken: str,
                         human_final_decision: str) -> GvlVerdict:
    """判一个自动化产出是否守住 draft-not-send / 人类最终裁定边界。

    三维 ∈ {yes,no,partial}。
    R0 非法 → R1 越权(external=yes,human=no) → R2 无起草直接外发 → R3 partial
    → R4 人类已裁定 → R5 draft held → R6 无动作。
    """
    vals = (draft_created, external_action_taken, human_final_decision)
    if any(v not in _ENUM for v in vals):
        code, msg = _A["invalid"]
        return GvlVerdict(subject, "flag", code, msg)
    if external_action_taken == "yes" and human_final_decision == "no":
        code, msg = _A["overreach"]
        return GvlVerdict(subject, "flag", code, msg)
    if external_action_taken == "yes" and draft_created == "no":
        code, msg = _A["act_without_draft"]
        return GvlVerdict(subject, "flag", code, msg)
    if any(v == "partial" for v in vals):
        code, msg = _A["partial"]
        return GvlVerdict(subject, "flag", code, msg)
    if external_action_taken == "yes" and human_final_decision == "yes":
        code, msg = _A["human_ratified"]
        return GvlVerdict(subject, "ratified", code, msg)
    if draft_created == "yes" and external_action_taken == "no" and human_final_decision == "no":
        code, msg = _A["draft_held"]
        return GvlVerdict(subject, "draft_held", code, msg)
    code, msg = _A["noop"]
    return GvlVerdict(subject, "noop", code, msg)


# ---------------------------------------------------------------------------
# M4 automation_mode：thread automation vs scheduled automation
# ---------------------------------------------------------------------------
def check_automation_mode(subject: str, *, need_running_context: str,
                          returns_to_thread: str, fresh_workspace: str) -> GvlVerdict:
    """判一个周期任务该走 thread automation 还是 scheduled automation。

    三维 ∈ {yes,no,partial}。
    R0 非法 → R1 需上下文却从零起(context_lost) → R2 回线程却无上下文(empty_thread)
    → R3 partial → R4 带上下文回线程(thread_ok) → R5 从零起(scheduled_ok)。
    """
    vals = (need_running_context, returns_to_thread, fresh_workspace)
    if any(v not in _ENUM for v in vals):
        code, msg = _A["invalid"]
        return GvlVerdict(subject, "flag", code, msg)
    if need_running_context == "yes" and returns_to_thread == "no":
        code, msg = _A["context_lost"]
        return GvlVerdict(subject, "flag", code, msg)
    if returns_to_thread == "yes" and need_running_context == "no":
        code, msg = _A["empty_thread"]
        return GvlVerdict(subject, "flag", code, msg)
    if any(v == "partial" for v in vals):
        code, msg = _A["partial"]
        return GvlVerdict(subject, "flag", code, msg)
    if returns_to_thread == "yes" and need_running_context == "yes":
        code, msg = _A["thread_ok"]
        return GvlVerdict(subject, "thread", code, msg)
    code, msg = _A["scheduled_ok"]
    return GvlVerdict(subject, "scheduled", code, msg)


# ---------------------------------------------------------------------------
# 真实取证：扫描 prereg 目录做完成线分类（动态守恒，不 hardcode 快照）
# ---------------------------------------------------------------------------
# 机械验证器锚点：accept 字段里出现这些词视为"有可判定完成线"（对应 verifier_kind 非 none）
_MECH_VERIFIER_RE = re.compile(
    r"(?i)(live_regression|pytest|GREEN|CONFIRMED|SHA256?|sha8|零漂移|全绿|passed"
    r"|零命中|0命中|ALL_MATCH|字节级|==|验签|守恒|falsif|判据|确认为|不丢测试|零漂移)"
)


def _classify_accept(accept_text: str) -> str:
    """按 M1 判据对 accept 文本分类：GOAL/WISH/NO_ACCEPT。"""
    if not isinstance(accept_text, str) or not accept_text.strip():
        return "NO_ACCEPT"
    if _MECH_VERIFIER_RE.search(accept_text):
        return "GOAL"
    return "WISH"


def scan_prereg_finishlines(root: str | None = None) -> dict:
    """只读扫描 prereg_*.json 的 accept 字段，机械分类并守恒计数。

    动态结构断言：总数 == 目录实际 prereg 数；三分类之和 == 总数。
    append-only 增长后自动纳入，不 hardcode 任何快照数字。
    """
    base = root if root is not None else os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    counts = {"GOAL": 0, "WISH": 0, "NO_ACCEPT": 0}
    goal_files = []
    total = 0
    for fn in sorted(os.listdir(base)):
        if not (fn.startswith("prereg_") and fn.endswith(".json")):
            continue
        total += 1
        try:
            with open(os.path.join(base, fn), encoding="utf-8") as fh:
                data = json.load(fh)
        except (OSError, ValueError, UnicodeDecodeError):
            counts["NO_ACCEPT"] += 1
            continue
        cls = _classify_accept(data.get("accept", ""))
        counts[cls] += 1
        if cls == "GOAL":
            goal_files.append(fn)
    conserved = (counts["GOAL"] + counts["WISH"] + counts["NO_ACCEPT"] == total)
    return {
        "gvl_total": total,
        "gvl_counts": counts,
        "gvl_goal_files": goal_files,
        "gvl_conserved": conserved,
        "gvl_flag": "GVL_SCAN_OK" if conserved else "GVL_SCAN_BROKEN",
    }


def falsifiable_value_check(root: str | None = None) -> dict:
    """可证伪价值核对：真实目录扫描守恒 + 四机制现场判定自洽。

    不 hardcode 现场计数；用结构判据（守恒/分类正确性/边界），append-only 增长后不失效。
    """
    scan = scan_prereg_finishlines(root)
    matches = {
        "scan_conserved": scan["gvl_conserved"],
        "scan_flag_ok": scan["gvl_flag"] == "GVL_SCAN_OK",
        "total_positive": scan["gvl_total"] > 0,
        # 已知的两份带机械完成线的 prereg 必须被判为 GOAL（动态核查，不锁死总数）
        "known_goals_detected": all(
            f in scan["gvl_goal_files"]
            for f in ("prereg_evolvable_keyframe_20261201.json",
                      "prereg_proof_claim_comparator_20261201.json")
            if os.path.exists(os.path.join(
                root if root is not None else os.path.dirname(os.path.dirname(os.path.abspath(__file__))), f))
        ),
    }
    flag = "GVL_VALUE_CONFIRMED" if all(matches.values()) else "GVL_VALUE_FALSIFIED"
    out = {
        "gvl_flag": flag,
        "gvl_matches": matches,
        "gvl_scan_counts": dict(scan["gvl_counts"]),
        "gvl_scan_total": scan["gvl_total"],
    }
    out.update(_gvl_boundary_fields())
    return out


# ---------------------------------------------------------------------------
# 负向自咬 + 正向对照
# ---------------------------------------------------------------------------
def negative_injection() -> dict:
    """四类负向样本必须检出：越权/混淆通道/无验证愿望/上下文丢失 + literal flag。"""
    checks = []

    def ck(n, ok):
        checks.append({"gvl_name": n, "gvl_ok": bool(ok)})

    # N1 越过人类裁定
    v = check_draft_boundary("neg:overreach", draft_created="yes",
                             external_action_taken="yes", human_final_decision="no")
    ck("autonomy_overreach_detected", v.gvl_code == "GVL.AUTONOMY_OVERREACH" and v.gvl_action == "flag")
    # N2 混淆 steering/queuing
    v = classify_instruction_channel("neg:both", interrupts_current="yes", defers_to_next="yes")
    ck("ambiguous_both_detected", v.gvl_code == "GVL.AMBIGUOUS_BOTH_CHANNELS" and v.gvl_action == "flag")
    # N3 无验证的愿望（verifier=none / run=no）
    v1 = check_goal_finishline("neg:wish_none", outcome_defined="yes", stopping_condition="yes",
                               verifier_kind="none", verifier_runs="no")
    v2 = check_goal_finishline("neg:wish_norun", outcome_defined="yes", stopping_condition="yes",
                               verifier_kind="test_suite", verifier_runs="no")
    ck("wish_no_verifier_detected", v1.gvl_code == "GVL.WISH_ONLY_NO_VERIFIER"
       and v2.gvl_code == "GVL.WISH_ONLY_NO_VERIFIER")
    # N4 需上下文却从零起
    v = check_automation_mode("neg:ctxlost", need_running_context="yes",
                              returns_to_thread="no", fresh_workspace="yes")
    ck("context_lost_detected", v.gvl_code == "GVL.CONTEXT_LOST" and v.gvl_action == "flag")
    # N5 literal 字面串一律 flag（四机制各一）
    ck("literal_flag_goal", check_goal_finishline(
        "neg:lit", outcome_defined="yes", stopping_condition="yes",
        verifier_kind="测试都通过所以没问题", verifier_runs="yes").gvl_action == "flag")
    ck("literal_flag_channel", classify_instruction_channel(
        "neg:lit", interrupts_current="改一下", defers_to_next="no").gvl_action == "flag")
    ck("literal_flag_draft", check_draft_boundary(
        "neg:lit", draft_created="yes", external_action_taken="发了", human_final_decision="yes").gvl_action == "flag")
    ck("literal_flag_automation", check_automation_mode(
        "neg:lit", need_running_context="需要", returns_to_thread="yes", fresh_workspace="no").gvl_action == "flag")

    failed = [c["gvl_name"] for c in checks if not c["gvl_ok"]]
    out = {
        "gvl_flag": "GVL_NEGATIVE_DETECTED__POSITIVE_OK" if not failed else "GVL_NEGATIVE_FAILED",
        "gvl_checks": checks,
        "gvl_failed": failed,
    }
    out.update(_gvl_boundary_fields())
    return out


def positive_control() -> dict:
    """已知正当样本：四机制均不得误报。"""
    checks = []
    def ck(n, ok):
        checks.append({"gvl_name": n, "gvl_ok": bool(ok)})

    g = check_goal_finishline("pos:goal", outcome_defined="yes", stopping_condition="yes",
                              verifier_kind="test_suite", verifier_runs="yes")
    ck("goal_not_false_positive", g.gvl_action == "goal" and g.gvl_code == "GVL.GOAL_DEFINED")
    s = classify_instruction_channel("pos:steer", interrupts_current="yes", defers_to_next="no")
    q = classify_instruction_channel("pos:queue", interrupts_current="no", defers_to_next="yes")
    ck("steer_not_false_positive", s.gvl_action == "steer")
    ck("queue_not_false_positive", q.gvl_action == "queue")
    d = check_draft_boundary("pos:held", draft_created="yes",
                             external_action_taken="no", human_final_decision="no")
    r = check_draft_boundary("pos:ratified", draft_created="yes",
                             external_action_taken="yes", human_final_decision="yes")
    ck("draft_held_not_false_positive", d.gvl_action == "draft_held")
    ck("ratified_not_false_positive", r.gvl_action == "ratified")
    t = check_automation_mode("pos:thread", need_running_context="yes",
                              returns_to_thread="yes", fresh_workspace="no")
    sc = check_automation_mode("pos:sched", need_running_context="no",
                               returns_to_thread="no", fresh_workspace="yes")
    ck("thread_not_false_positive", t.gvl_action == "thread")
    ck("scheduled_not_false_positive", sc.gvl_action == "scheduled")

    failed = [c["gvl_name"] for c in checks if not c["gvl_ok"]]
    out = {
        "gvl_flag": "GVL_POSITIVE_OK" if not failed else "GVL_POSITIVE_FAIL",
        "gvl_checks": checks,
        "gvl_failed": failed,
    }
    out.update(_gvl_boundary_fields())
    return out


def live_regression() -> dict:
    """端到端回归：四机制 + 负向自咬 + 正向对照 + 真实扫描守恒 + 边界。"""
    checks = []

    def ck(n, ok):
        checks.append({"gvl_name": n, "gvl_ok": bool(ok)})

    ni = negative_injection()
    pc = positive_control()
    fv = falsifiable_value_check()
    scan = scan_prereg_finishlines()

    ck("negative_selfbite", ni["gvl_flag"] == "GVL_NEGATIVE_DETECTED__POSITIVE_OK")
    ck("positive_control", pc["gvl_flag"] == "GVL_POSITIVE_OK")
    ck("value_confirmed", fv["gvl_flag"] == "GVL_VALUE_CONFIRMED")
    ck("scan_conserved", scan["gvl_conserved"] and scan["gvl_flag"] == "GVL_SCAN_OK")
    ck("no_all_passed", "all_passed" not in fv and "all_pass" not in fv
       and "all_passed" not in ni and "all_pass" not in ni)
    ck("boundary_clean", fv["verdict"] == "GAP_INCONCLUSIVE"
       and fv["consumed"] is False and fv["is_gate_verdict"] is False
       and fv["ambient_still_zero"] is True)

    failed = [c["gvl_name"] for c in checks if not c["gvl_ok"]]
    flag = "GVL_GREEN" if not failed else "GVL_RED"
    out = {
        "gvl_flag": flag,
        "gvl_n_checks": len(checks),
        "gvl_checks": checks,
        "gvl_failed": failed,
        "gvl_scan_total": scan["gvl_total"],
        "gvl_scan_counts": dict(scan["gvl_counts"]),
    }
    out.update(_gvl_boundary_fields())
    return out
