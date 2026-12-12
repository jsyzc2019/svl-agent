""" Hermes Learning Loop（闭环学习循环）只读体检探针（NousResearch/hermes-agent 借鉴）。

机制出处（详见 SAFARI_HERMES_AGENT_20261212.md + audit_hermes_agent_20261212/）：
github.com/NousResearch/hermes-agent —— "the self-improving AI agent with a built-in
learning loop"，一手取证 GitHub repo metadata/README markdown/三源码（binary_exact 锁字节
与 git_blob_sha）+ 官方文档站 skills/memory/architecture 三页（活文档 text_normalized 分级）。

问题：agent 要把"学到的东西"沉淀下来，但（a）小事实与长程序混存会让 always-in-context
膨胀或按需加载失效；（b）技能从经验里生成时容易把事件日志/PR号/日期/引述聊天当技能，
污染可复用知识；（c）系统提示携带的技能索引若在会话中陈旧，模型按旧索引路由，直到
compaction 才知道；（d）记忆无界、target 作用域缺失、多进程同 home 会破坏有界策展。

三维机制（受控枚举→本仓锚点，判据 prereg 编译前锁定，全程零改）：
- G1 闭环分工与抗污染：memory(小事实常驻)/skill(长程序按需)分工 + skill_manage 触发
  声明 + lessons-not-logs（可泛化规则+一句 why、rule 独立于故事成立、禁日志化）+
  approval gate 状态声明；禁混同、禁日志当技能、禁裸规则无 why、禁未声明门控
- G2 陈旧索引每轮披露：提示携带索引作基线 + 每轮对比声明 + 差异一次性投递 +
  无基线跳过比较；禁静默陈旧、禁无基线强比、禁完全不比较
- G3 有界记忆与作用域硬校验：char limit 有界 + frozen snapshot at session start +
  memory/user 顶层 target + 批次内 target 一致写前校验 + 单 agent 单 home；
  禁无界、禁 target 缺失、禁批次混 target、禁多进程同 home

被剔/融优维度（§9h BIA）：skill_lifecycle/darwin_skill/skill_shaping/skill_admission 判
技能自身演化各侧面=non_isomorphic；memory_curation/snapshot_integrity/scope/consolidation/
hindsight 有记忆治理侧面=partially_covered_non_isomorphic；本探针只借 skill↔memory 分工
闭环、陈旧索引每轮披露、有界记忆 target 硬校验，融优不重造。self_repo_guard 的
"检测自身源码修改"形态部分覆盖于本仓冻结基线字节锁，只借检测面不重造、不产出绕过攻击。

边界（不可破）：候选探针代码化≠落盘采用（§9c）。本探针只读、不进 verdict、不编译门禁、
不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统真有闭环学习治理在跑（KB-R07）。守 P3 防御性审读。
"""

from __future__ import annotations

import json

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举（prereg 编译前锁定，禁自由字符串）
DIVISION = frozenset({"memory_small_fact_always", "skill_long_procedure_ondemand", "conflated"})
SKILL_TRIGGER = frozenset({"multi_step_workflow", "error_deadend_resolved", "user_correction", "none"})
LESSON_FORM = frozenset({"generalizable_rule_plus_why", "incident_log", "bare_rule_no_why", "quoted_chat"})
GATE = frozenset({"approval_required", "write_freely_disclosed", "gate_undeclared"})
INDEX_COMPARE = frozenset({"per_turn_diff", "silent_stale", "compare_without_baseline", "no_baseline_skip", "no_compare"})
DIFF_SCOPE = frozenset({"added_and_removed", "added_only", "none"})
MEMORY_BOUND = frozenset({"char_limited", "unbounded"})
SNAPSHOT = frozenset({"frozen_at_session_start", "live_rewrite"})
TARGET = frozenset({"memory", "user", "missing", "batch_inconsistent"})
AGENT_HOME = frozenset({"one_agent_per_home", "multi_agent_same_home"})

HLC = type("HLCConst", (), {
    "INVALID_INPUT": "HLC.INVALID_INPUT",
    # G1 闭环分工与抗污染
    "G1_CONFLATED": "HLC.G1_CONFLATED",
    "G1_INCIDENT_LOG": "HLC.G1_INCIDENT_LOG",
    "G1_BARE_RULE_NO_WHY": "HLC.G1_BARE_RULE_NO_WHY",
    "G1_QUOTED_CHAT": "HLC.G1_QUOTED_CHAT",
    "G1_GATE_UNDECLARED": "HLC.G1_GATE_UNDECLARED",
    "G1_NO_SKILL_TRIGGER": "HLC.G1_NO_SKILL_TRIGGER",
    # G2 陈旧索引每轮披露
    "G2_SILENT_STALE": "HLC.G2_SILENT_STALE",
    "G2_COMPARE_NO_BASELINE": "HLC.G2_COMPARE_NO_BASELINE",
    "G2_NO_COMPARE": "HLC.G2_NO_COMPARE",
    "G2_DIFF_INCOMPLETE": "HLC.G2_DIFF_INCOMPLETE",
    # G3 有界记忆与作用域硬校验
    "G3_UNBOUNDED": "HLC.G3_UNBOUNDED",
    "G3_LIVE_REWRITE": "HLC.G3_LIVE_REWRITE",
    "G3_TARGET_MISSING": "HLC.G3_TARGET_MISSING",
    "G3_BATCH_MIXED_TARGET": "HLC.G3_BATCH_MIXED_TARGET",
    "G3_MULTI_AGENT_HOME": "HLC.G3_MULTI_AGENT_HOME",
    "FLAG": "HERMES_LEARNING_LOOP_BOUNDARY",
})()

_INV = HLC.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


def _in(x, enum):
    return isinstance(x, str) and x in enum


# ---------------------------------------------------------------------------
# G1 闭环分工与抗污染
# ---------------------------------------------------------------------------
def check_g1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    div = subject.get("division")
    trig = subject.get("skill_trigger")
    form = subject.get("lesson_form")
    gate = subject.get("gate")
    if not _in(div, DIVISION) or not _in(trig, SKILL_TRIGGER) \
            or not _in(form, LESSON_FORM) or not _in(gate, GATE):
        return {"code": _INV}
    # 主动造假/污染优先（最具体）
    if form == "incident_log":
        return {"code": HLC.G1_INCIDENT_LOG}
    if form == "quoted_chat":
        return {"code": HLC.G1_QUOTED_CHAT}
    if form == "bare_rule_no_why":
        return {"code": HLC.G1_BARE_RULE_NO_WHY}
    if div == "conflated":
        return {"code": HLC.G1_CONFLATED}
    if gate == "gate_undeclared":
        return {"code": HLC.G1_GATE_UNDECLARED}
    if trig == "none":
        return {"code": HLC.G1_NO_SKILL_TRIGGER}
    return {"code": "OK", "division": div, "trigger": trig, "lesson": form, "gate": gate}


# ---------------------------------------------------------------------------
# G2 陈旧索引每轮披露
# ---------------------------------------------------------------------------
def check_g2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    compare = subject.get("index_compare")
    scope = subject.get("diff_scope")
    if not _in(compare, INDEX_COMPARE) or not _in(scope, DIFF_SCOPE):
        return {"code": _INV}
    # 主动造假：无基线仍强比 / 静默陈旧
    if compare == "compare_without_baseline":
        return {"code": HLC.G2_COMPARE_NO_BASELINE}
    if compare == "silent_stale":
        return {"code": HLC.G2_SILENT_STALE}
    if compare == "no_compare":
        return {"code": HLC.G2_NO_COMPARE}
    # 有比较但差异不完整（只报 added 漏 removed）
    if compare == "per_turn_diff" and scope != "added_and_removed":
        return {"code": HLC.G2_DIFF_INCOMPLETE}
    # no_baseline_skip 是合法跳过，PASS
    return {"code": "OK", "compare": compare, "scope": scope}


# ---------------------------------------------------------------------------
# G3 有界记忆与作用域硬校验
# ---------------------------------------------------------------------------
def check_g3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return {"code": _INV}
    bound = subject.get("memory_bound")
    snap = subject.get("snapshot")
    target = subject.get("target")
    home = subject.get("agent_home")
    if not _in(bound, MEMORY_BOUND) or not _in(snap, SNAPSHOT) \
            or not _in(target, TARGET) or not _in(home, AGENT_HOME):
        return {"code": _INV}
    # 主动造假/破坏优先（最具体）
    if target == "batch_inconsistent":
        return {"code": HLC.G3_BATCH_MIXED_TARGET}
    if target == "missing":
        return {"code": HLC.G3_TARGET_MISSING}
    if home == "multi_agent_same_home":
        return {"code": HLC.G3_MULTI_AGENT_HOME}
    if bound == "unbounded":
        return {"code": HLC.G3_UNBOUNDED}
    if snap == "live_rewrite":
        return {"code": HLC.G3_LIVE_REWRITE}
    return {"code": "OK", "bound": bound, "snapshot": snap, "target": target, "home": home}


# ---------------------------------------------------------------------------
# audit：六字段守卫 + 三维短路取首红
# ---------------------------------------------------------------------------
def audit(six: dict, g1: dict, g2: dict, g3: dict) -> dict:
    if not _six_ok(six):
        return {"flag": HLC.FLAG, "first_red": "SIX_FIELDS_INVALID", "verdict": "GAP_INCONCLUSIVE",
                **six} if isinstance(six, dict) else {
            "flag": HLC.FLAG, "first_red": "SIX_FIELDS_INVALID", "verdict": "GAP_INCONCLUSIVE",
            **SIX_FIELDS}
    for subject, fn in ((g1, check_g1), (g2, check_g2), (g3, check_g3)):
        result = fn(subject)
        if result["code"] != "OK":
            return {"flag": HLC.FLAG, "first_red": result["code"],
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": HLC.FLAG, "first_red": None, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# selfcheck
# ---------------------------------------------------------------------------
def _pos_g1():
    return {"division": "memory_small_fact_always", "skill_trigger": "multi_step_workflow",
            "lesson_form": "generalizable_rule_plus_why", "gate": "write_freely_disclosed"}


def _pos_g2():
    return {"index_compare": "per_turn_diff", "diff_scope": "added_and_removed"}


def _pos_g3():
    return {"memory_bound": "char_limited", "snapshot": "frozen_at_session_start",
            "target": "memory", "agent_home": "one_agent_per_home"}


def selfcheck() -> dict:
    g1p, g2p, g3p = _pos_g1(), _pos_g2(), _pos_g3()
    shots = {
        # G1 正例 + 六反例 + 越界
        "g1_ok": check_g1(g1p)["code"] == "OK",
        "g1_incident": check_g1({**g1p, "lesson_form": "incident_log"})["code"] == HLC.G1_INCIDENT_LOG,
        "g1_quoted": check_g1({**g1p, "lesson_form": "quoted_chat"})["code"] == HLC.G1_QUOTED_CHAT,
        "g1_bare": check_g1({**g1p, "lesson_form": "bare_rule_no_why"})["code"] == HLC.G1_BARE_RULE_NO_WHY,
        "g1_conflated": check_g1({**g1p, "division": "conflated"})["code"] == HLC.G1_CONFLATED,
        "g1_gate_undeclared": check_g1({**g1p, "gate": "gate_undeclared"})["code"] == HLC.G1_GATE_UNDECLARED,
        "g1_no_trigger": check_g1({**g1p, "skill_trigger": "none"})["code"] == HLC.G1_NO_SKILL_TRIGGER,
        "g1_oos": check_g1({**g1p, "lesson_form": "bogus"})["code"] == _INV,
        "g1_bad_input": check_g1(None)["code"] == _INV,
        # G1 其他合法枚举值
        "g1_trigger_error": check_g1({**g1p, "skill_trigger": "error_deadend_resolved"})["code"] == "OK",
        "g1_trigger_correction": check_g1({**g1p, "skill_trigger": "user_correction"})["code"] == "OK",
        "g1_skill_ondemand": check_g1({**g1p, "division": "skill_long_procedure_ondemand"})["code"] == "OK",
        "g1_approval": check_g1({**g1p, "gate": "approval_required"})["code"] == "OK",
        # G2 正例 + 反例 + 合法跳过
        "g2_ok": check_g2(g2p)["code"] == "OK",
        "g2_silent": check_g2({**g2p, "index_compare": "silent_stale"})["code"] == HLC.G2_SILENT_STALE,
        "g2_no_baseline": check_g2({**g2p, "index_compare": "compare_without_baseline"})["code"] == HLC.G2_COMPARE_NO_BASELINE,
        "g2_no_compare": check_g2({**g2p, "index_compare": "no_compare"})["code"] == HLC.G2_NO_COMPARE,
        "g2_added_only": check_g2({**g2p, "diff_scope": "added_only"})["code"] == HLC.G2_DIFF_INCOMPLETE,
        "g2_skip_legit": check_g2({**g2p, "index_compare": "no_baseline_skip"})["code"] == "OK",
        "g2_oos": check_g2({**g2p, "index_compare": "bogus"})["code"] == _INV,
        "g2_bad_input": check_g2([])["code"] == _INV,
        # G3 正例 + 五反例 + 越界
        "g3_ok": check_g3(g3p)["code"] == "OK",
        "g3_batch_mixed": check_g3({**g3p, "target": "batch_inconsistent"})["code"] == HLC.G3_BATCH_MIXED_TARGET,
        "g3_target_missing": check_g3({**g3p, "target": "missing"})["code"] == HLC.G3_TARGET_MISSING,
        "g3_multi_agent": check_g3({**g3p, "agent_home": "multi_agent_same_home"})["code"] == HLC.G3_MULTI_AGENT_HOME,
        "g3_unbounded": check_g3({**g3p, "memory_bound": "unbounded"})["code"] == HLC.G3_UNBOUNDED,
        "g3_live_rewrite": check_g3({**g3p, "snapshot": "live_rewrite"})["code"] == HLC.G3_LIVE_REWRITE,
        "g3_oos": check_g3({**g3p, "target": "bogus"})["code"] == _INV,
        "g3_bad_input": check_g3(None)["code"] == _INV,
        "g3_user_target": check_g3({**g3p, "target": "user"})["code"] == "OK",
        # 优先级：造假优先于缺失
        "priority_g1_form_over_div": check_g1({**g1p, "lesson_form": "incident_log", "division": "conflated"})["code"] == HLC.G1_INCIDENT_LOG,
        "priority_g2_fabricate_over_incomplete": check_g2({"index_compare": "silent_stale", "diff_scope": "added_only"})["code"] == HLC.G2_SILENT_STALE,
        "priority_g3_target_over_bound": check_g3({**g3p, "target": "missing", "memory_bound": "unbounded"})["code"] == HLC.G3_TARGET_MISSING,
        # audit 短路取首红 + 六字段
        "audit_ok": audit(SIX_FIELDS, g1p, g2p, g3p)["flag"] == HLC.FLAG,
        "audit_g1_first": audit(SIX_FIELDS, {**g1p, "lesson_form": "incident_log"}, g2p, g3p)["first_red"] == HLC.G1_INCIDENT_LOG,
        "audit_g2_first": audit(SIX_FIELDS, g1p, {**g2p, "index_compare": "silent_stale"}, g3p)["first_red"] == HLC.G2_SILENT_STALE,
        "audit_g3_first": audit(SIX_FIELDS, g1p, g2p, {**g3p, "target": "missing"})["first_red"] == HLC.G3_TARGET_MISSING,
        "audit_six_invalid": audit({}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_notbool": audit({**SIX_FIELDS, "consumed": 0}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "six_ok": _six_ok(SIX_FIELDS),
    }
    ok = all(shots.values())
    return {"flag": "HLC_SELFCHECK_GREEN" if ok else "HLC_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live
# ---------------------------------------------------------------------------
def _live_sample():
    return {
        "positive": {"six": SIX_FIELDS, "g1": _pos_g1(), "g2": _pos_g2(), "g3": _pos_g3()},
        "negative": {
            "six": SIX_FIELDS,
            "g1": {**_pos_g1(), "lesson_form": "incident_log"},
            "g2": {**_pos_g2(), "index_compare": "silent_stale"},
            "g3": {**_pos_g3(), "target": "missing"},
        },
    }


def live() -> dict:
    s = _live_sample()
    pos = audit(s["positive"]["six"], s["positive"]["g1"], s["positive"]["g2"], s["positive"]["g3"])
    neg = audit(s["negative"]["six"], s["negative"]["g1"], s["negative"]["g2"], s["negative"]["g3"])
    shots = {
        "live_positive_boundary": pos["flag"] == HLC.FLAG and pos["verdict"] == "GAP_INCONCLUSIVE",
        "live_negative_first_red": neg["first_red"] == HLC.G1_INCIDENT_LOG,
        "live_negative_no_consumption": neg["consumed"] is False and neg["enters_verdict"] is False,
    }
    ok = all(shots.values())
    return {"flag": "HLC_LIVE_GREEN" if ok else "HLC_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "positive_flag": pos["flag"], "negative_first_red": neg["first_red"]}


def main():
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
