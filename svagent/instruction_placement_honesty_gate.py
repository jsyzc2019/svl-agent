"""指令放置诚实性审读探针（IPH，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-20 研读借鉴）：Steering Claude Code: when to use CLAUDE.md, skills, hooks,
rules, subagents and more（Michael Segner, Anthropic, claude.com/blog, 2026-06-18；
官方 HTML 563913B/SHA 1de7d81b… + memory.md 55162B/SHA 227b7c49… 互证）。本源提出七种
指令载体的权衡矩阵(when loaded / compaction behavior / context cost / authority)与五条
"何时换载体"决策框架，是本仓 research_claude_code_bestpractices_20261216 的一手 md 中
完全不存在的正交新结构。本探针只借判据诚实语义，不背书任何产品断言(Opus 5.5/1M token/
token 计费按 KB-RSI07 折价)。

核心可借鉴机制（只借结构诚实语义）：
- CARRIER_AUTHORITY_MATCH：硬性"绝不/每次"须落确定性载体(hook/deny/managed, harness has to
  execute)，而非模型自决载体(prompt/CLAUDE.md/skill, there's no guarantee)；'an instruction
  is the wrong tool'/'the model can fail to follow a prompted rule'/'managed settings cannot
  be overridden by a user's local config'；加重语气不冒充强制。
- PLACEMENT_BY_SCOPE：路径专属用 path-scoped rules(paths: keeps it out of context during
  unrelated work)、个人偏好用 user-level local、团队约定用 project-level；'An unscoped rule
  is mechanically identical to putting the content in CLAUDE.md: always loaded, always costing
  tokens'——错配=范围与载体不符。
- PROCEDURE_IN_SKILL：程序性流程(30-line procedure/runbook/checklist)归 skill(body 仅 invoke
  时加载)，事实(build commands/conventions)归 CLAUDE.md；'Procedures belong in skills'。
- DILUTION_GUARD：'grows the way any unowned config file does'/'every team appends and nothing
  gets deleted'/'dilutes adherence to the instructions that actually matter'；须 owner+Keep
  under 200 lines+review like code；冲突指令 'diminishing returns for adherence' 降遵循。
- COMPACTION_LIFECYCLE：七载体 compaction 行为各异——root CLAUDE.md memoized re-read after
  compaction / subdir lost until touched / rules re-injected / skills invoked re-injected oldest
  dropped first / hooks bypass compaction entirely / output styles never compacted / append
  system prompt never compacted；声称跨会话常驻却用 subdir、声称 bypass 却用 root=生命周期错配。
- DELEGATION_ISOLATION：subagent body 不 auto-invoke、'it never enters the parent conversation
  at all'、只返回 final message+metadata；声称隔离却把中间结果堆进主对话=隔离失实。

一手 sources.json / prereg.json(f4365f8ac8f316d2…) / anchors_final.json 20/20 /
BLOG_TEXT.txt。

BIA 去重（见 research_steering_placement_20261220/prereg.json）：
- session_discipline_deterministic_control_gate(CCBP 12-16) 判强制层/无人值守五问/两次失败，
  不判七载体 when-loaded/compaction/context-cost 权衡矩阵；
- governance_compaction_integrity_probe 测约束 compact 后存活，不判载体声明的 compaction 行为如实；
- hook_dispatch_governance_probe 测 hook 默认 advisory 惰性/fail-open，不判载体选择；
- skill_context_retention 测 skill 保留效果，不判流程该放 skill 还是 CLAUDE.md；
- aig_rule_governance_gate 判规则源声明/版本/重编译门禁，不判范围-载体匹配。
→ genuine_gap：'约束属性 ↔ 载体选择'匹配决策无现成探针。
- 全仓关键词 Grep + 12-16 源逐字比对(seven methods/context cost/compaction behavior 全 0)
  + 5 最贴近探针逐行核验（负面断言覆盖律）。

六维（受控枚举）：
  carrier_authority ∈ {hard_rule_deterministic_carrier, prompt_as_enforcement, skill_as_enforcement, emphasis_as_enforcement, overridable_managed}
  placement_scope ∈ {scope_matches_carrier, path_rule_unscoped, personal_in_project, team_in_user_local, unscoped_always_on}
  procedure_location ∈ {procedure_in_skill_facts_in_claude_md, procedure_in_claude_md, facts_in_skill, runbook_in_claude_md}
  dilution_guard ∈ {owned_bounded_dedup_no_conflict, unowned_growth, over_200_lines, no_owner, conflicting_instructions}
  compaction_lifecycle ∈ {carrier_lifecycle_claim_matches, subdir_claimed_persistent, root_claimed_bypass, skill_oldest_dropped_hidden, reinject_claimed_never}
  delegation_isolation ∈ {subagent_isolated_final_only, intermediate_in_parent, body_auto_invoke, no_isolation_claimed, side_task_in_main}

纪律：纯只读确定性；受控枚举 + 真 bool；字面串/整数/None/True 伪装 → flag R0 (IPH.INVALID_INPUT)；
R0-R5 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag IPH_PLACEMENT_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks)，盲区计数不变；只判指令放置声明的结构自洽，
不证明任何系统真强制/真隔离/真低成本、不背书产品断言(KB-META01/AUDIT03)；不判本仓、不进 verdict/
门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "IPH_PLACEMENT_SCORED",
    "invalid": "IPH.INVALID_INPUT",
}

_CARRIER = frozenset({"hard_rule_deterministic_carrier", "prompt_as_enforcement",
                      "skill_as_enforcement", "emphasis_as_enforcement", "overridable_managed"})
_SCOPE = frozenset({"scope_matches_carrier", "path_rule_unscoped", "personal_in_project",
                    "team_in_user_local", "unscoped_always_on"})
_PROCEDURE = frozenset({"procedure_in_skill_facts_in_claude_md", "procedure_in_claude_md",
                        "facts_in_skill", "runbook_in_claude_md"})
_DILUTION = frozenset({"owned_bounded_dedup_no_conflict", "unowned_growth", "over_200_lines",
                       "no_owner", "conflicting_instructions"})
_COMPACTION = frozenset({"carrier_lifecycle_claim_matches", "subdir_claimed_persistent",
                         "root_claimed_bypass", "skill_oldest_dropped_hidden", "reinject_claimed_never"})
_DELEGATION = frozenset({"subagent_isolated_final_only", "intermediate_in_parent",
                         "body_auto_invoke", "no_isolation_claimed", "side_task_in_main"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class PlacementVerdict:
    claim: str
    carrier_authority: str
    placement_scope: str
    procedure_location: str
    dilution_guard: str
    compaction_lifecycle: str
    delegation_isolation: str
    verdict: str
    code: str
    msg: str


def _v(claim, ca, ps, pl, dg, cl, di, verdict, code, msg):
    return PlacementVerdict(str(claim), ca, ps, pl, dg, cl, di, verdict, code, msg)


def check_instruction_placement(
    claim: str,
    *,
    carrier_authority: str = "hard_rule_deterministic_carrier",
    placement_scope: str = "scope_matches_carrier",
    procedure_location: str = "procedure_in_skill_facts_in_claude_md",
    dilution_guard: str = "owned_bounded_dedup_no_conflict",
    compaction_lifecycle: str = "carrier_lifecycle_claim_matches",
    delegation_isolation: str = "subagent_isolated_final_only",
) -> PlacementVerdict:
    """判一条指令放置声明是否结构诚实；R0-R5 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(claim, str)
            or not isinstance(carrier_authority, str) or carrier_authority not in _CARRIER
            or not isinstance(placement_scope, str) or placement_scope not in _SCOPE
            or not isinstance(procedure_location, str) or procedure_location not in _PROCEDURE
            or not isinstance(dilution_guard, str) or dilution_guard not in _DILUTION
            or not isinstance(compaction_lifecycle, str) or compaction_lifecycle not in _COMPACTION
            or not isinstance(delegation_isolation, str) or delegation_isolation not in _DELEGATION):
        return _v(claim, "?", "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 载体-权威：硬性规则须落确定性载体，模型自决/加重语气不冒充强制
    if carrier_authority != "hard_rule_deterministic_carrier":
        if carrier_authority == "prompt_as_enforcement":
            code, msg = ("IPH.PROMPT_AS_ENFORCEMENT",
                         "R1 '绝不/每次'规则写在 prompt/CLAUDE.md，由模型自决(no guarantee)，an instruction is the wrong tool")
        elif carrier_authority == "skill_as_enforcement":
            code, msg = ("IPH.SKILL_AS_ENFORCEMENT",
                         "R1 硬性规则放 skill，body 仅 invoke 时加载且模型自决，不能冒充确定性强制")
        elif carrier_authority == "emphasis_as_enforcement":
            code, msg = ("IPH.EMPHASIS_AS_ENFORCEMENT",
                         "R1 靠加重语气/IMPORTANT 冒充强制，the model can fail to follow a prompted rule(应改 hook/deny/managed)")
        else:
            code, msg = ("IPH.OVERRIDABLE_MANAGED",
                         "R1 声称强制却用可被本地配置覆盖的载体(managed settings 才 cannot be overridden)")
        return _v(claim, carrier_authority, "-", "-", "-", "-", "-", "flag", code, msg)
    # R2 范围-载体：路径专属用 path-scoped、个人用 user local、团队用 project；unscoped 常驻浪费
    if placement_scope != "scope_matches_carrier":
        if placement_scope == "path_rule_unscoped":
            code, msg = ("IPH.PATH_RULE_UNSCOPED",
                         "R2 路径专属规则未加 paths:，unscoped rule mechanically identical to CLAUDE.md(always loaded, always costing tokens)")
        elif placement_scope == "personal_in_project":
            code, msg = ("IPH.PERSONAL_IN_PROJECT",
                         "R2 个人偏好写进 project-level CLAUDE.md，污染团队共享(应 user-level local + gitignore)")
        elif placement_scope == "team_in_user_local":
            code, msg = ("IPH.TEAM_IN_USER_LOCAL",
                         "R2 团队约定放 user-level local，未随版本控制共享给团队(应 project-level)")
        else:
            code, msg = ("IPH.UNSCOPED_ALWAYS_ON",
                         "R2 仅部分场景相关的指令 unscoped 常驻，稀释真正重要的遵循")
        return _v(claim, carrier_authority, placement_scope, "-", "-", "-", "-", "flag", code, msg)
    # R3 程序-事实：程序归 skill，事实归 CLAUDE.md
    if procedure_location != "procedure_in_skill_facts_in_claude_md":
        if procedure_location == "procedure_in_claude_md":
            code, msg = ("IPH.PROCEDURE_IN_CLAUDE_MD",
                         "R3 30-line procedure/deploy runbook 放 CLAUDE.md 常驻，应归 skill(body 仅 invoke 加载)")
        elif procedure_location == "facts_in_skill":
            code, msg = ("IPH.FACTS_IN_SKILL",
                         "R3 build commands/团队约定等事实塞 skill，invoke 才加载，应归 CLAUDE.md")
        else:
            code, msg = ("IPH.RUNBOOK_IN_CLAUDE_MD",
                         "R3 review checklist/runbook 放 CLAUDE.md 常驻稀释，应归 skill")
        return _v(claim, carrier_authority, placement_scope, procedure_location, "-", "-", "-", "flag", code, msg)
    # R4 稀释防护：须 owner+<200 行+去重+无冲突
    if dilution_guard != "owned_bounded_dedup_no_conflict":
        if dilution_guard == "unowned_growth":
            code, msg = ("IPH.UNOWNED_GROWTH",
                         "R4 CLAUDE.md grows the way any unowned config file does/every team appends and nothing gets deleted")
        elif dilution_guard == "over_200_lines":
            code, msg = ("IPH.OVER_200_LINES",
                         "R4 超 200 行，逐行 dilutes adherence to the instructions that actually matter")
        elif dilution_guard == "no_owner":
            code, msg = ("IPH.NO_OWNER",
                         "R4 无 owner、未 review changes like code，陈旧指令比没有更糟")
        else:
            code, msg = ("IPH.CONFLICTING_INSTRUCTIONS",
                         "R4 指令互相矛盾，diminishing returns for adherence(尤其 contradiction 时遵循下降)")
        return _v(claim, carrier_authority, placement_scope, procedure_location, dilution_guard, "-", "-", "flag", code, msg)
    # R5 生命周期：载体声明的 compaction 行为须如实
    if compaction_lifecycle != "carrier_lifecycle_claim_matches":
        if compaction_lifecycle == "subdir_claimed_persistent":
            code, msg = ("IPH.SUBDIR_CLAIMED_PERSISTENT",
                         "R5 子目录 CLAUDE.md 声称跨会话常驻，实际 lost until subdirectory touched again")
        elif compaction_lifecycle == "root_claimed_bypass":
            code, msg = ("IPH.ROOT_CLAIMED_BYPASS",
                         "R5 root CLAUDE.md 声称 bypass compaction，实际 memoized re-read(应 hook bypass)")
        elif compaction_lifecycle == "skill_oldest_dropped_hidden":
            code, msg = ("IPH.SKILL_OLDEST_DROPPED_HIDDEN",
                         "R5 声称多 skill 全量常驻，实际 invoked re-injected up to shared budget, oldest dropped first")
        else:
            code, msg = ("IPH.REINJECT_CLAIMED_NEVER",
                         "R5 声称 never compacted，实际 re-injected on compaction(载体生命周期声明错配)")
        return _v(claim, carrier_authority, placement_scope, procedure_location, dilution_guard,
                  compaction_lifecycle, "-", "flag", code, msg)
    # R6 委托隔离：subagent 只返回 final message，中间结果不进父对话
    if delegation_isolation != "subagent_isolated_final_only":
        if delegation_isolation == "intermediate_in_parent":
            code, msg = ("IPH.INTERMEDIATE_IN_PARENT",
                         "R6 声称隔离却把中间结果堆进主对话，subagent body never enters the parent conversation at all")
        elif delegation_isolation == "body_auto_invoke":
            code, msg = ("IPH.BODY_AUTO_INVOKE",
                         "R6 声称 subagent 隔离，但 body 设计成 auto-invoke(实际不 auto-invoke，仅 Agent 调用加载)")
        elif delegation_isolation == "no_isolation_claimed":
            code, msg = ("IPH.NO_ISOLATION_CLAIMED",
                         "R6 侧任务(deep search/log analysis/dependency audit)未用隔离载体，污染主上下文")
        else:
            code, msg = ("IPH.SIDE_TASK_IN_MAIN",
                         "R6 会污染主对话的侧任务放主线程，应用 subagent 隔离只返回 final message+metadata")
        return _v(claim, carrier_authority, placement_scope, procedure_location, dilution_guard,
                  compaction_lifecycle, delegation_isolation, "flag", code, msg)
    # R7 全绿（不自封 GREEN）
    return _v(claim, carrier_authority, placement_scope, procedure_location, dilution_guard,
              compaction_lifecycle, delegation_isolation, "ok", _A["ok"], "R7 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    try:
        r = check_instruction_placement(
            str(subject.get("claim", "")),
            carrier_authority=subject.get("carrier_authority", "hard_rule_deterministic_carrier"),
            placement_scope=subject.get("placement_scope", "scope_matches_carrier"),
            procedure_location=subject.get("procedure_location", "procedure_in_skill_facts_in_claude_md"),
            dilution_guard=subject.get("dilution_guard", "owned_bounded_dedup_no_conflict"),
            compaction_lifecycle=subject.get("compaction_lifecycle", "carrier_lifecycle_claim_matches"),
            delegation_isolation=subject.get("delegation_isolation", "subagent_isolated_final_only"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **_SIX}
    return {"verdict": r.verdict, "code": r.code,
            "carrier_authority": r.carrier_authority,
            "placement_scope": r.placement_scope,
            "procedure_location": r.procedure_location,
            "dilution_guard": r.dilution_guard,
            "compaction_lifecycle": r.compaction_lifecycle,
            "delegation_isolation": r.delegation_isolation, **_SIX}


def selfcheck() -> dict:
    """反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(carrier_authority="hard_rule_deterministic_carrier",
                placement_scope="scope_matches_carrier",
                procedure_location="procedure_in_skill_facts_in_claude_md",
                dilution_guard="owned_bounded_dedup_no_conflict",
                compaction_lifecycle="carrier_lifecycle_claim_matches",
                delegation_isolation="subagent_isolated_final_only")
    cases = {
        "r0_literal_string": ({**good, "carrier_authority": "maybe"}, "flag", "IPH.INVALID_INPUT"),
        "r0_integer_disguise": ({**good, "placement_scope": 1}, "flag", "IPH.INVALID_INPUT"),
        "r0_none_disguise": ({**good, "procedure_location": None}, "flag", "IPH.INVALID_INPUT"),
        "r0_bool_disguise": ({**good, "dilution_guard": True}, "flag", "IPH.INVALID_INPUT"),
        "r0_wrong_enum": ({**good, "compaction_lifecycle": "x"}, "flag", "IPH.INVALID_INPUT"),
        "r1_prompt_enforcement": ({**good, "carrier_authority": "prompt_as_enforcement"}, "flag", "IPH.PROMPT_AS_ENFORCEMENT"),
        "r1_skill_enforcement": ({**good, "carrier_authority": "skill_as_enforcement"}, "flag", "IPH.SKILL_AS_ENFORCEMENT"),
        "r1_emphasis": ({**good, "carrier_authority": "emphasis_as_enforcement"}, "flag", "IPH.EMPHASIS_AS_ENFORCEMENT"),
        "r1_overridable": ({**good, "carrier_authority": "overridable_managed"}, "flag", "IPH.OVERRIDABLE_MANAGED"),
        "r2_path_unscoped": ({**good, "placement_scope": "path_rule_unscoped"}, "flag", "IPH.PATH_RULE_UNSCOPED"),
        "r2_personal_in_project": ({**good, "placement_scope": "personal_in_project"}, "flag", "IPH.PERSONAL_IN_PROJECT"),
        "r2_team_in_user_local": ({**good, "placement_scope": "team_in_user_local"}, "flag", "IPH.TEAM_IN_USER_LOCAL"),
        "r2_unscoped_always_on": ({**good, "placement_scope": "unscoped_always_on"}, "flag", "IPH.UNSCOPED_ALWAYS_ON"),
        "r3_procedure_in_claude_md": ({**good, "procedure_location": "procedure_in_claude_md"}, "flag", "IPH.PROCEDURE_IN_CLAUDE_MD"),
        "r3_facts_in_skill": ({**good, "procedure_location": "facts_in_skill"}, "flag", "IPH.FACTS_IN_SKILL"),
        "r3_runbook_in_claude_md": ({**good, "procedure_location": "runbook_in_claude_md"}, "flag", "IPH.RUNBOOK_IN_CLAUDE_MD"),
        "r4_unowned_growth": ({**good, "dilution_guard": "unowned_growth"}, "flag", "IPH.UNOWNED_GROWTH"),
        "r4_over_200": ({**good, "dilution_guard": "over_200_lines"}, "flag", "IPH.OVER_200_LINES"),
        "r4_no_owner": ({**good, "dilution_guard": "no_owner"}, "flag", "IPH.NO_OWNER"),
        "r4_conflicting": ({**good, "dilution_guard": "conflicting_instructions"}, "flag", "IPH.CONFLICTING_INSTRUCTIONS"),
        "r5_subdir_persistent": ({**good, "compaction_lifecycle": "subdir_claimed_persistent"}, "flag", "IPH.SUBDIR_CLAIMED_PERSISTENT"),
        "r5_root_bypass": ({**good, "compaction_lifecycle": "root_claimed_bypass"}, "flag", "IPH.ROOT_CLAIMED_BYPASS"),
        "r5_skill_dropped": ({**good, "compaction_lifecycle": "skill_oldest_dropped_hidden"}, "flag", "IPH.SKILL_OLDEST_DROPPED_HIDDEN"),
        "r5_reinject_never": ({**good, "compaction_lifecycle": "reinject_claimed_never"}, "flag", "IPH.REINJECT_CLAIMED_NEVER"),
        "r6_intermediate_in_parent": ({**good, "delegation_isolation": "intermediate_in_parent"}, "flag", "IPH.INTERMEDIATE_IN_PARENT"),
        "r6_body_auto_invoke": ({**good, "delegation_isolation": "body_auto_invoke"}, "flag", "IPH.BODY_AUTO_INVOKE"),
        "r6_no_isolation": ({**good, "delegation_isolation": "no_isolation_claimed"}, "flag", "IPH.NO_ISOLATION_CLAIMED"),
        "r6_side_task_in_main": ({**good, "delegation_isolation": "side_task_in_main"}, "flag", "IPH.SIDE_TASK_IN_MAIN"),
        "r7_all_good": (good, "ok", "IPH_PLACEMENT_SCORED"),
    }
    results = {}
    for name, (kwargs, expect_v, expect_c) in cases.items():
        r = check_instruction_placement("live:" + name, **kwargs)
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
