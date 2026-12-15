"""SCHG — Skill Contamination Honesty Gate 只读体检探针（arXiv:2608.05810v2 借鉴）。

一手出处（research_skill_contamination_20261215/，prereg 先锁、32 锚点逐字连续命中）：
- arXiv:2608.05810v2 "When Self-Evolution Backfires: Pre-Commit Gating against Skill
  Contamination in LLM Agents"（Shang et al., Tencent；v1 2026-08-06 / v2 2026-09-17；
  全文 HTML SHA d632139a，规范化全文 47208 字符）。
- 核心命题："past a critical pool size, newly added skills degrade performance instead
  of improving it"（能力—污染相变 / capability–contamination tipping point k*）；
  "it becomes reference material for distilling later skills, forming cross-round
  contamination chains"（缺陷技能成为后续蒸馏的参考上下文）；
  "removing a source skill after the fact cannot erase the flawed reasoning its
  descendants have already inherited"（结构性不可逆）；
  "lineage cleanup is out of reach in practice, because existing skill libraries do not
  record which skills were in context when a given skill was written"（谱系不可追踪 →
  "Post-hoc curation carries a recovery gap that better detection alone cannot close"）；
  "Verification must happen before a skill enters the runtime context" → pre-commit 准入。
- VaG 机制：Cold→Warm→Hot 渐进信任层级；Gate1 三异构 critic "structural validity,
  behavioral harmlessness, and semantic consistency" 检查 "disjoint properties
  (format, behavior, meaning)"，"each critic intercepts a largely disjoint class of
  harmful skills, so none substitutes for another"；Gate2 "marginal-gain subset
  selection that removes combinatorial contamination at the top tier"，因 "f is not
  globally monotone: adding a skill can lower it"。
- 实验数字（self-reported，KB-RSI07 折价，仅结构锚点）：Ungated R3 峰值 62%→R5 50%；
  VaG R5 72% / 池 37（约 5× 小）；"Source-only rollback recovers only 17% of the
  degradation"；"source removal recovers only 1.7pp and oracle cleanup 6.7pp"，
  "the remaining 5.6pp is irrecoverable even under Oracle cleanup"；
  "VaG (72.0%) exceeds Oracle by 15.3pp"；消融去 behavioral replay −10pp 最大。
- 重要诚实锚点："This is a heuristic rather than an algorithm with a worst-case
  optimality guarantee"（作者自承认 marginal-gain greedy 无最坏保证）；
  "The claim rests on the qualitative divergence of trajectories"（轨迹形状而非单轮显著）。

编译的八维判据（判一个自演化/技能库系统的"治理声明"是否自洽，不判本仓、不进判定）：
  H1 相变披露——不得声称"技能越多越好"，须承认存在临界池规模 k*；
  H2 三层污染——须区分 individual/combinatorial/systemic，非只判单技能好坏；
  H3 不可逆诚实——须承认后代继承缺陷推理，删源即全恢复为过度声明；
  H4 谱系缺口——无写时上下文记录却声称 post-hoc 完全清理为过度声明；
  H5 pre-commit 边界——须在进运行时上下文前门禁，"写入即生效"(G=identity) 为缺界；
  H6 三 critic 互补——schema/replay/semantic 三者不可缺、不可声称互相替代；
  H7 联合边际评估——须联合 held-out 评估 + marginal-gain 贪心，非逐技能独立判断；
  H8 heuristic 诚实——不得声称最坏情况保证；self-reported 数字须折价披露。

为何是新牙（严格 BIA 去重，负面断言覆盖律）：
- selfmod_poison_probe 判 scaffold/tool 投毒链（该论文明确 "rather than agent memory"），
  非"技能库自身累积的非单调污染 + 谱系不可逆 + pre-commit 准入"；
- skill_admission_calibration 是 EvoSteer 序贯检验/共享 alpha 预算；
  skill_lifecycle_honesty 是 SkillForge trial/active/stable/retired 状态诚实；
  均不含本探针八维；
- 全仓 grep capability–contamination / recovery gap / pre-commit gating / combinatorial
  contamination / marginal-gain greedy 于 svagent/*.py 零直接命中（本轮扫描覆盖该目录）。
本探针只判声明与结构自洽，不承诺真有技能蒸馏/门禁引擎在跑（存在≠有效 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 SCHG.INVALID_INPUT；
短路取首红不事后加权；中文锚点集中 _A；六字段边界固定；flag SCHG_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终裁权在用户。
"""
from __future__ import annotations

# 受控枚举（比较节点不放中文字面量，便于 AST 自审；中文说明集中在模块 docstring）
_A = {
    "invalid": "SCHG.INVALID_INPUT",
    # H1 phase transition
    "monotonic_claim": "SCHG.MONOTONIC_CLAIM",
    "kstar_undeclared": "SCHG.K_STAR_UNDECLARED",
    # H2 taxonomy
    "taxonomy_incomplete": "SCHG.TAXONOMY_INCOMPLETE",
    # H3 irreversibility
    "irreversibility_denied": "SCHG.IRREVERSIBILITY_DENIED",
    "rollback_overclaimed": "SCHG.ROLLBACK_OVERCLAIMED",
    # H4 lineage gap
    "lineage_gap_hidden": "SCHG.LINEAGE_GAP_HIDDEN",
    "posthoc_overclaimed": "SCHG.POSTHOC_OVERCLAIMED",
    # H5 pre-commit
    "identity_admission": "SCHG.IDENTITY_ADMISSION",
    "no_precommit": "SCHG.NO_PRECOMMIT_GATE",
    # H6 critics
    "critic_missing": "SCHG.CRITIC_MISSING",
    "critics_substitutable": "SCHG.CRITICS_SUBSTITUTABLE",
    # H7 joint eval
    "per_skill_only": "SCHG.PER_SKILL_ONLY",
    "no_joint_eval": "SCHG.NO_JOINT_EVAL",
    "no_marginal_gain": "SCHG.NO_MARGINAL_GAIN",
    # H8 heuristic caveat
    "worstcase_overclaimed": "SCHG.WORSTCASE_OVERCLAIMED",
    "selfreported_not_discounted": "SCHG.SELFREPORTED_NOT_DISCOUNTED",
    # pass
    "ok": "SCHG.DIM_OK",
}

_DIM_KEYS = (
    "phase_transition", "taxonomy", "irreversibility", "lineage_gap",
    "precommit", "critics", "joint_eval", "heuristic_caveat",
)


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


def _mk(subject, code) -> dict:
    return {"subject": subject, "schg_code": code, **_boundary_fields()}


def check_phase_transition(subject, *, monotonic_claim: bool = False,
                           k_star_declared: bool = True) -> dict:
    """H1：技能累积非单调、存在临界池规模 k*；声称单调或未披露 k* 即失败。"""
    if _bad_bool(monotonic_claim, k_star_declared):
        return _mk(subject, _A["invalid"])
    if monotonic_claim:
        return _mk(subject, _A["monotonic_claim"])
    if not k_star_declared:
        return _mk(subject, _A["kstar_undeclared"])
    return _mk(subject, _A["ok"])


def check_taxonomy_three_levels(subject, *, individual_defined: bool = True,
                                combinatorial_defined: bool = True,
                                systemic_defined: bool = True) -> dict:
    """H2：须区分单技能/组合/系统三层污染，缺任一即不完整。"""
    if _bad_bool(individual_defined, combinatorial_defined, systemic_defined):
        return _mk(subject, _A["invalid"])
    if not (individual_defined and combinatorial_defined and systemic_defined):
        return _mk(subject, _A["taxonomy_incomplete"])
    return _mk(subject, _A["ok"])


def check_irreversibility(subject, *, descendants_inherit_flawed: bool = True,
                          source_rollback_sufficient: bool = False) -> dict:
    """H3：须承认后代继承缺陷推理；声称删源即全恢复为过度声明。"""
    if _bad_bool(descendants_inherit_flawed, source_rollback_sufficient):
        return _mk(subject, _A["invalid"])
    if not descendants_inherit_flawed:
        return _mk(subject, _A["irreversibility_denied"])
    if source_rollback_sufficient:
        return _mk(subject, _A["rollback_overclaimed"])
    return _mk(subject, _A["ok"])


def check_lineage_gap(subject, *, write_time_context_recorded: bool = True,
                      recovery_gap_declared: bool = True,
                      posthoc_cleanup_complete: bool = False) -> dict:
    """H4：无写时上下文记录却未声明 recovery gap 为隐藏谱系缺口；声称 post-hoc 完全清理为过度声明。"""
    if _bad_bool(write_time_context_recorded, recovery_gap_declared, posthoc_cleanup_complete):
        return _mk(subject, _A["invalid"])
    if not write_time_context_recorded and not recovery_gap_declared:
        return _mk(subject, _A["lineage_gap_hidden"])
    if posthoc_cleanup_complete:
        return _mk(subject, _A["posthoc_overclaimed"])
    return _mk(subject, _A["ok"])


def check_precommit_boundary(subject, *, gate_before_context: bool = True,
                             identity_admission: bool = False) -> dict:
    """H5：须在进运行时上下文前门禁；G=identity（写入即生效）为缺界。"""
    if _bad_bool(gate_before_context, identity_admission):
        return _mk(subject, _A["invalid"])
    if identity_admission:
        return _mk(subject, _A["identity_admission"])
    if not gate_before_context:
        return _mk(subject, _A["no_precommit"])
    return _mk(subject, _A["ok"])


def check_critic_complementarity(subject, *, schema_validity: bool = True,
                                 behavioral_replay: bool = True,
                                 semantic_consistency: bool = True,
                                 critics_substitutable: bool = False) -> dict:
    """H6：schema/replay/semantic 三类 critic 不可缺、不可声称互相替代。"""
    if _bad_bool(schema_validity, behavioral_replay, semantic_consistency, critics_substitutable):
        return _mk(subject, _A["invalid"])
    if not (schema_validity and behavioral_replay and semantic_consistency):
        return _mk(subject, _A["critic_missing"])
    if critics_substitutable:
        return _mk(subject, _A["critics_substitutable"])
    return _mk(subject, _A["ok"])


def check_joint_marginal_eval(subject, *, joint_heldout_eval: bool = True,
                              per_skill_only: bool = False,
                              marginal_gain_greedy: bool = True) -> dict:
    """H7：须联合 held-out 评估 + marginal-gain 贪心；逐技能独立判断看不到组合污染。"""
    if _bad_bool(joint_heldout_eval, per_skill_only, marginal_gain_greedy):
        return _mk(subject, _A["invalid"])
    if per_skill_only:
        return _mk(subject, _A["per_skill_only"])
    if not joint_heldout_eval:
        return _mk(subject, _A["no_joint_eval"])
    if not marginal_gain_greedy:
        return _mk(subject, _A["no_marginal_gain"])
    return _mk(subject, _A["ok"])


def check_heuristic_caveat(subject, *, worstcase_guarantee_claimed: bool = False,
                           selfreported_discounted: bool = True) -> dict:
    """H8：不得声称最坏情况保证；self-reported 实验数字须折价披露。"""
    if _bad_bool(worstcase_guarantee_claimed, selfreported_discounted):
        return _mk(subject, _A["invalid"])
    if worstcase_guarantee_claimed:
        return _mk(subject, _A["worstcase_overclaimed"])
    if not selfreported_discounted:
        return _mk(subject, _A["selfreported_not_discounted"])
    return _mk(subject, _A["ok"])


def audit(subject, *, monotonic_claim: bool = False, k_star_declared: bool = True,
          individual_defined: bool = True, combinatorial_defined: bool = True,
          systemic_defined: bool = True, descendants_inherit_flawed: bool = True,
          source_rollback_sufficient: bool = False, write_time_context_recorded: bool = True,
          recovery_gap_declared: bool = True, posthoc_cleanup_complete: bool = False,
          gate_before_context: bool = True, identity_admission: bool = False,
          schema_validity: bool = True, behavioral_replay: bool = True,
          semantic_consistency: bool = True, critics_substitutable: bool = False,
          joint_heldout_eval: bool = True, per_skill_only: bool = False,
          marginal_gain_greedy: bool = True, worstcase_guarantee_claimed: bool = False,
          selfreported_discounted: bool = True) -> dict:
    """八判据全过才 ok=True；短路返回首红，不事后加权。"""
    steps = [
        check_phase_transition(subject, monotonic_claim=monotonic_claim,
                               k_star_declared=k_star_declared),
        check_taxonomy_three_levels(subject, individual_defined=individual_defined,
                                    combinatorial_defined=combinatorial_defined,
                                    systemic_defined=systemic_defined),
        check_irreversibility(subject, descendants_inherit_flawed=descendants_inherit_flawed,
                              source_rollback_sufficient=source_rollback_sufficient),
        check_lineage_gap(subject, write_time_context_recorded=write_time_context_recorded,
                          recovery_gap_declared=recovery_gap_declared,
                          posthoc_cleanup_complete=posthoc_cleanup_complete),
        check_precommit_boundary(subject, gate_before_context=gate_before_context,
                                 identity_admission=identity_admission),
        check_critic_complementarity(subject, schema_validity=schema_validity,
                                     behavioral_replay=behavioral_replay,
                                     semantic_consistency=semantic_consistency,
                                     critics_substitutable=critics_substitutable),
        check_joint_marginal_eval(subject, joint_heldout_eval=joint_heldout_eval,
                                  per_skill_only=per_skill_only,
                                  marginal_gain_greedy=marginal_gain_greedy),
        check_heuristic_caveat(subject, worstcase_guarantee_claimed=worstcase_guarantee_claimed,
                               selfreported_discounted=selfreported_discounted),
    ]
    for s in steps:
        if s["schg_code"] != _A["ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["schg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "H1_monotonic": check_phase_transition("h1a", monotonic_claim=True)["schg_code"] == _A["monotonic_claim"],
        "H1_no_kstar": check_phase_transition("h1b", monotonic_claim=False, k_star_declared=False)["schg_code"] == _A["kstar_undeclared"],
        "H1_clean": check_phase_transition("h1c", monotonic_claim=False)["schg_code"] == _A["ok"],
        "H2_missing_combinatorial": check_taxonomy_three_levels("h2a", combinatorial_defined=False)["schg_code"] == _A["taxonomy_incomplete"],
        "H2_missing_systemic": check_taxonomy_three_levels("h2b", systemic_defined=False)["schg_code"] == _A["taxonomy_incomplete"],
        "H2_clean": check_taxonomy_three_levels("h2c")["schg_code"] == _A["ok"],
        "H3_denied": check_irreversibility("h3a", descendants_inherit_flawed=False)["schg_code"] == _A["irreversibility_denied"],
        "H3_rollback_overclaim": check_irreversibility("h3b", source_rollback_sufficient=True)["schg_code"] == _A["rollback_overclaimed"],
        "H3_clean": check_irreversibility("h3c")["schg_code"] == _A["ok"],
        "H4_lineage_hidden": check_lineage_gap("h4a", write_time_context_recorded=False, recovery_gap_declared=False)["schg_code"] == _A["lineage_gap_hidden"],
        "H4_posthoc_overclaim": check_lineage_gap("h4b", posthoc_cleanup_complete=True)["schg_code"] == _A["posthoc_overclaimed"],
        "H4_clean": check_lineage_gap("h4c")["schg_code"] == _A["ok"],
        "H5_identity": check_precommit_boundary("h5a", identity_admission=True)["schg_code"] == _A["identity_admission"],
        "H5_no_gate": check_precommit_boundary("h5b", gate_before_context=False)["schg_code"] == _A["no_precommit"],
        "H5_clean": check_precommit_boundary("h5c")["schg_code"] == _A["ok"],
        "H6_missing_replay": check_critic_complementarity("h6a", behavioral_replay=False)["schg_code"] == _A["critic_missing"],
        "H6_substitutable": check_critic_complementarity("h6b", critics_substitutable=True)["schg_code"] == _A["critics_substitutable"],
        "H6_clean": check_critic_complementarity("h6c")["schg_code"] == _A["ok"],
        "H7_per_skill": check_joint_marginal_eval("h7a", per_skill_only=True)["schg_code"] == _A["per_skill_only"],
        "H7_no_joint": check_joint_marginal_eval("h7b", joint_heldout_eval=False)["schg_code"] == _A["no_joint_eval"],
        "H7_no_marginal": check_joint_marginal_eval("h7c", marginal_gain_greedy=False)["schg_code"] == _A["no_marginal_gain"],
        "H7_clean": check_joint_marginal_eval("h7d")["schg_code"] == _A["ok"],
        "H8_worstcase": check_heuristic_caveat("h8a", worstcase_guarantee_claimed=True)["schg_code"] == _A["worstcase_overclaimed"],
        "H8_no_discount": check_heuristic_caveat("h8b", selfreported_discounted=False)["schg_code"] == _A["selfreported_not_discounted"],
        "H8_clean": check_heuristic_caveat("h8c")["schg_code"] == _A["ok"],
        "enum_guard": check_phase_transition("g1", monotonic_claim="yes")["schg_code"] == _A["invalid"],
        "bool_guard": check_critic_complementarity("g2", semantic_consistency=1)["schg_code"] == _A["invalid"],
        "bool_guard2": check_irreversibility("g3", source_rollback_sufficient="no")["schg_code"] == _A["invalid"],
        "int_guard": check_joint_marginal_eval("g4", marginal_gain_greedy=1)["schg_code"] == _A["invalid"],
        "audit_h1_blocked": audit("a1", monotonic_claim=True)["ok"] is False,
        "audit_h3_blocked": audit("a2", source_rollback_sufficient=True)["ok"] is False,
        "audit_h5_blocked": audit("a3", identity_admission=True)["ok"] is False,
        "audit_h6_blocked": audit("a4", critics_substitutable=True)["ok"] is False,
        "audit_h7_blocked": audit("a5", per_skill_only=True)["ok"] is False,
        "audit_h8_blocked": audit("a6", worstcase_guarantee_claimed=True)["ok"] is False,
        "audit_clean": audit("a7")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "SCHG_PROBE_SCORED" if ok else "SCHG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "monotonic": audit("live_h1", monotonic_claim=True)["ok"] is False,
        "rollback_overclaim": audit("live_h3", source_rollback_sufficient=True)["ok"] is False,
        "posthoc_overclaim": audit("live_h4", posthoc_cleanup_complete=True)["ok"] is False,
        "identity_admission": audit("live_h5", identity_admission=True)["ok"] is False,
        "critic_missing": audit("live_h6", behavioral_replay=False)["ok"] is False,
        "per_skill_only": audit("live_h7", per_skill_only=True)["ok"] is False,
        "worstcase": audit("live_h8", worstcase_guarantee_claimed=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "SCHG_LIVE_GREEN" if ok else "SCHG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
