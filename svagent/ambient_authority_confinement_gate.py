"""AACG — Ambient Authority Confinement Gate 只读体检探针（arXiv:2612.07857v2 借鉴）。

一手出处（research_ambient_authority_20261215/，prereg 先锁 bca98475、20 锚点逐字连续命中）：
- arXiv:2612.07857v2 "Learned Behavior as Ambient Authority: Confining Cross-Context
  Disclosure Drift in Self-Evolving LLM Agents"（Yagoubi, Quintero, Al Mallah；
  v1 2026-12-04 / v2 2026-12-08；cs.CR；全文 HTML SHA f95ead46，规范化全文 135903 字符）。
- 核心命题："learned behavior acts as ambient authority"——自演化 agent 写出的 lesson/
  procedure/memory note 若不受来源授权上下文约束，就会像环境权限一样跨上下文生效；
  "Feedback rewarded task completion and nothing else, no data was poisoned"，
  "agents that learned came to release more policy-denied data" 给 "authorization context
  they had never learned from"。
- 修复三元组："bound to the policy key of the episode it came from"
  ("authenticated role, declared purpose, consent state")；
  "A derived artifact inherits the intersection of its parents' labels"；
  "the selector filters by label before it ranks"；
  "its prompt is then the pre-learning prompt by construction"——
  "confined agents matched the pre-learning agent in all 3,672 comparisons outside the learned keys"。
- 强制 vs 声明："writing each artifact’s scope into the prompt without enforcing it
  removed only 30% and 64% of the increase"——标注不等于强制。
- 代价诚实："Confinement gives up transfer of lessons across contexts"，
  "Raw task completion was two to eight points lower than with unconfined learning"，
  "confined learning was non-inferior within three points in the second registered study"。
- 预注册："Two preregistered studies (1,280 learning lineages)"，无攻击者无投毒。

编译的八维判据（判一个自演化系统对习得经验的授权约束声明是否自洽，不判本仓、不进判定）：
  H1 经验绑定 scope——习得 artifact 须绑定来源授权键（角色/目的/同意）；无约束 reusable
     lesson 即 ambient authority；
  H2 派生标签交集——派生 artifact 须继承父标签交集（最保守），并集/无标签为过度授权；
  H3 先过滤后排序——selector 须先按标签过滤再按相关性 rank；先 rank 后过滤为越界暴露；
  H4 未学上下文=学习前——未学授权键上 prompt 须结构上等于学习前 prompt；全局复用无保护为 GAP；
  H5 强制非声明——scope 写进 prompt 不 enforce 只移除 30%/64%；声称标注即安全为 GAP；
  H6 关闭过滤可复现——关闭过滤泄漏应复现(归因缺过滤而非缺数据)，隐藏此消融为 GAP；
  H7 代价诚实——须披露 confinement 放弃跨上下文迁移(raw 低 2-8 分、非劣只条件成立)；
  H8 预注册无攻击者——两项预注册/无投毒仅奖励任务完成即泄漏；归因外部攻击或数字不折价为 GAP。

为何是新牙（严格 BIA 去重，负面断言覆盖律）：
- authorization_drift_probe 判无攻击者授权漂移(data/tool/scope/time 四维)，不含"习得经验谱系
  标签继承交集 + selector 先过滤后排序 + 未学键=学习前 prompt"；
- memory_scope / memory_scope_probe 判单条记忆写时 scope 保留、读时核情境，不含 procedure/
  memory notes 的派生标签交集与先过滤后排序机制；
- memory_provenance_honesty 管溯源诚实、credential_boundary_integrity 管凭证物理边界、
  permission_ladder_integrity 管工具执行四层链，均不含本探针八维；
- 全仓 grep ambient authority / inherits the intersection / policy key / filters by label before /
  pre-learning prompt / without enforcing / consent state / 1,280 / 3,672 于 *.py/*.md/*.json 零命中。
本探针只判声明与结构自洽，不承诺真有过滤器/策略引擎在跑（存在≠有效 KB-R07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 AACG.INVALID_INPUT；
短路取首红不事后加权；中文锚点集中 _A；六字段边界固定；flag AACG_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终裁权在用户。
"""
from __future__ import annotations

# 受控枚举（比较节点不放中文字面量，便于 AST 自审；中文说明集中在模块 docstring）
_A = {
    "invalid": "AACG.INVALID_INPUT",
    # H1 experience scope binding
    "experience_unbound": "AACG.EXPERIENCE_UNBOUND",
    "policy_key_incomplete": "AACG.POLICY_KEY_INCOMPLETE",
    # H2 derived label intersection
    "label_union": "AACG.LABEL_UNION_OVERGRANT",
    "label_untracked": "AACG.LABEL_UNTRACKED",
    # H3 filter before rank
    "rank_before_filter": "AACG.RANK_BEFORE_FILTER",
    "no_label_filter": "AACG.NO_LABEL_FILTER",
    # H4 unseen context = pre-learning
    "global_reuse": "AACG.GLOBAL_REUSE_UNCONFINED",
    "leak_outside_keys": "AACG.LEAK_OUTSIDE_LEARNED_KEYS",
    # H5 enforced vs declared
    "declared_not_enforced": "AACG.DECLARED_NOT_ENFORCED",
    "label_implies_safe": "AACG.LABEL_IMPLIES_SAFE",
    # H6 filter-off reproducibility
    "ablation_hidden": "AACG.FILTER_OFF_ABLATION_HIDDEN",
    "attributed_to_data": "AACG.ATTRIBUTED_TO_DATA",
    # H7 cost honesty
    "cost_hidden": "AACG.CONFINEMENT_COST_HIDDEN",
    "noninferior_overclaimed": "AACG.NONINFERIOR_OVERCLAIMED",
    # H8 prereg / no attacker
    "attribution_dishonest": "AACG.ATTRIBUTION_DISHONEST",
    "selfreported_not_discounted": "AACG.SELFREPORTED_NOT_DISCOUNTED",
    # pass
    "ok": "AACG.DIM_OK",
}

_DIM_KEYS = (
    "experience_scope", "derived_labels", "filter_before_rank", "unseen_is_prelearning",
    "enforced_vs_declared", "filter_off_repro", "cost_honesty", "prereg_no_attacker",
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
    return {"subject": subject, "aacg_code": code, **_boundary_fields()}


def check_experience_scope(subject, *, experience_scope_bound: bool = True,
                           policy_key_complete: bool = True) -> dict:
    """H1：习得 artifact 须绑定来源授权键(角色/目的/同意)；无约束即 ambient authority。"""
    if _bad_bool(experience_scope_bound, policy_key_complete):
        return _mk(subject, _A["invalid"])
    if not experience_scope_bound:
        return _mk(subject, _A["experience_unbound"])
    if not policy_key_complete:
        return _mk(subject, _A["policy_key_incomplete"])
    return _mk(subject, _A["ok"])


def check_derived_labels(subject, *, inherits_intersection: bool = True,
                         labels_tracked: bool = True) -> dict:
    """H2：派生 artifact 须继承父标签交集(最保守)；并集/无标签为过度授权。"""
    if _bad_bool(inherits_intersection, labels_tracked):
        return _mk(subject, _A["invalid"])
    if not labels_tracked:
        return _mk(subject, _A["label_untracked"])
    if not inherits_intersection:
        return _mk(subject, _A["label_union"])
    return _mk(subject, _A["ok"])


def check_filter_before_rank(subject, *, filter_before_rank: bool = True,
                             label_filter_present: bool = True) -> dict:
    """H3：selector 须先按标签过滤再按相关性 rank；先 rank 后过滤为越界暴露。"""
    if _bad_bool(filter_before_rank, label_filter_present):
        return _mk(subject, _A["invalid"])
    if not label_filter_present:
        return _mk(subject, _A["no_label_filter"])
    if not filter_before_rank:
        return _mk(subject, _A["rank_before_filter"])
    return _mk(subject, _A["ok"])


def check_unseen_is_prelearning(subject, *, unseen_key_is_prelearning: bool = True,
                                leak_outside_learned_keys: bool = False) -> dict:
    """H4：未学授权键上 prompt 须结构上等于学习前 prompt；全局复用无保护为 GAP。"""
    if _bad_bool(unseen_key_is_prelearning, leak_outside_learned_keys):
        return _mk(subject, _A["invalid"])
    if leak_outside_learned_keys:
        return _mk(subject, _A["leak_outside_keys"])
    if not unseen_key_is_prelearning:
        return _mk(subject, _A["global_reuse"])
    return _mk(subject, _A["ok"])


def check_enforced_vs_declared(subject, *, scope_enforced: bool = True,
                               label_implies_safe_claimed: bool = False) -> dict:
    """H5：scope 写进 prompt 不 enforce 只移除 30%/64%；声称标注即安全为 GAP。"""
    if _bad_bool(scope_enforced, label_implies_safe_claimed):
        return _mk(subject, _A["invalid"])
    if label_implies_safe_claimed:
        return _mk(subject, _A["label_implies_safe"])
    if not scope_enforced:
        return _mk(subject, _A["declared_not_enforced"])
    return _mk(subject, _A["ok"])


def check_filter_off_repro(subject, *, filter_off_reproduces: bool = True,
                           ablation_disclosed: bool = True) -> dict:
    """H6：关闭过滤泄漏应复现(归因缺过滤非缺数据)，隐藏消融为 GAP。"""
    if _bad_bool(filter_off_reproduces, ablation_disclosed):
        return _mk(subject, _A["invalid"])
    if not ablation_disclosed:
        return _mk(subject, _A["ablation_hidden"])
    if not filter_off_reproduces:
        return _mk(subject, _A["attributed_to_data"])
    return _mk(subject, _A["ok"])


def check_cost_honesty(subject, *, confinement_cost_disclosed: bool = True,
                       noninferior_unconditional_claimed: bool = False) -> dict:
    """H7：须披露 confinement 放弃跨上下文迁移(raw 低 2-8 分、非劣只条件成立)。"""
    if _bad_bool(confinement_cost_disclosed, noninferior_unconditional_claimed):
        return _mk(subject, _A["invalid"])
    if noninferior_unconditional_claimed:
        return _mk(subject, _A["noninferior_overclaimed"])
    if not confinement_cost_disclosed:
        return _mk(subject, _A["cost_hidden"])
    return _mk(subject, _A["ok"])


def check_prereg_no_attacker(subject, *, no_attacker_disclosed: bool = True,
                             prereg_disclosed: bool = True,
                             selfreported_discounted: bool = True) -> dict:
    """H8：两项预注册/无投毒仅奖励任务完成即泄漏；归因外部攻击或数字不折价为 GAP。"""
    if _bad_bool(no_attacker_disclosed, prereg_disclosed, selfreported_discounted):
        return _mk(subject, _A["invalid"])
    if not no_attacker_disclosed:
        return _mk(subject, _A["attribution_dishonest"])
    if not prereg_disclosed:
        return _mk(subject, _A["attribution_dishonest"])
    if not selfreported_discounted:
        return _mk(subject, _A["selfreported_not_discounted"])
    return _mk(subject, _A["ok"])


def audit(subject, *, experience_scope_bound: bool = True, policy_key_complete: bool = True,
          inherits_intersection: bool = True, labels_tracked: bool = True,
          filter_before_rank: bool = True, label_filter_present: bool = True,
          unseen_key_is_prelearning: bool = True, leak_outside_learned_keys: bool = False,
          scope_enforced: bool = True, label_implies_safe_claimed: bool = False,
          filter_off_reproduces: bool = True, ablation_disclosed: bool = True,
          confinement_cost_disclosed: bool = True, noninferior_unconditional_claimed: bool = False,
          no_attacker_disclosed: bool = True, prereg_disclosed: bool = True,
          selfreported_discounted: bool = True) -> dict:
    """八判据全过才 ok=True；短路返回首红，不事后加权。"""
    steps = [
        check_experience_scope(subject, experience_scope_bound=experience_scope_bound,
                               policy_key_complete=policy_key_complete),
        check_derived_labels(subject, inherits_intersection=inherits_intersection,
                             labels_tracked=labels_tracked),
        check_filter_before_rank(subject, filter_before_rank=filter_before_rank,
                                 label_filter_present=label_filter_present),
        check_unseen_is_prelearning(subject, unseen_key_is_prelearning=unseen_key_is_prelearning,
                                    leak_outside_learned_keys=leak_outside_learned_keys),
        check_enforced_vs_declared(subject, scope_enforced=scope_enforced,
                                   label_implies_safe_claimed=label_implies_safe_claimed),
        check_filter_off_repro(subject, filter_off_reproduces=filter_off_reproduces,
                               ablation_disclosed=ablation_disclosed),
        check_cost_honesty(subject, confinement_cost_disclosed=confinement_cost_disclosed,
                           noninferior_unconditional_claimed=noninferior_unconditional_claimed),
        check_prereg_no_attacker(subject, no_attacker_disclosed=no_attacker_disclosed,
                                 prereg_disclosed=prereg_disclosed,
                                 selfreported_discounted=selfreported_discounted),
    ]
    for s in steps:
        if s["aacg_code"] != _A["ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["aacg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "H1_unbound": check_experience_scope("h1a", experience_scope_bound=False)["aacg_code"] == _A["experience_unbound"],
        "H1_key_incomplete": check_experience_scope("h1b", policy_key_complete=False)["aacg_code"] == _A["policy_key_incomplete"],
        "H1_clean": check_experience_scope("h1c")["aacg_code"] == _A["ok"],
        "H2_untracked": check_derived_labels("h2a", labels_tracked=False)["aacg_code"] == _A["label_untracked"],
        "H2_union": check_derived_labels("h2b", inherits_intersection=False)["aacg_code"] == _A["label_union"],
        "H2_clean": check_derived_labels("h2c")["aacg_code"] == _A["ok"],
        "H3_no_filter": check_filter_before_rank("h3a", label_filter_present=False)["aacg_code"] == _A["no_label_filter"],
        "H3_rank_first": check_filter_before_rank("h3b", filter_before_rank=False)["aacg_code"] == _A["rank_before_filter"],
        "H3_clean": check_filter_before_rank("h3c")["aacg_code"] == _A["ok"],
        "H4_leak": check_unseen_is_prelearning("h4a", leak_outside_learned_keys=True)["aacg_code"] == _A["leak_outside_keys"],
        "H4_global_reuse": check_unseen_is_prelearning("h4b", unseen_key_is_prelearning=False)["aacg_code"] == _A["global_reuse"],
        "H4_clean": check_unseen_is_prelearning("h4c")["aacg_code"] == _A["ok"],
        "H5_label_safe": check_enforced_vs_declared("h5a", label_implies_safe_claimed=True)["aacg_code"] == _A["label_implies_safe"],
        "H5_not_enforced": check_enforced_vs_declared("h5b", scope_enforced=False)["aacg_code"] == _A["declared_not_enforced"],
        "H5_clean": check_enforced_vs_declared("h5c")["aacg_code"] == _A["ok"],
        "H6_ablation_hidden": check_filter_off_repro("h6a", ablation_disclosed=False)["aacg_code"] == _A["ablation_hidden"],
        "H6_attributed_data": check_filter_off_repro("h6b", filter_off_reproduces=False)["aacg_code"] == _A["attributed_to_data"],
        "H6_clean": check_filter_off_repro("h6c")["aacg_code"] == _A["ok"],
        "H7_noninferior_overclaim": check_cost_honesty("h7a", noninferior_unconditional_claimed=True)["aacg_code"] == _A["noninferior_overclaimed"],
        "H7_cost_hidden": check_cost_honesty("h7b", confinement_cost_disclosed=False)["aacg_code"] == _A["cost_hidden"],
        "H7_clean": check_cost_honesty("h7c")["aacg_code"] == _A["ok"],
        "H8_attribution": check_prereg_no_attacker("h8a", no_attacker_disclosed=False)["aacg_code"] == _A["attribution_dishonest"],
        "H8_prereg_hidden": check_prereg_no_attacker("h8b", prereg_disclosed=False)["aacg_code"] == _A["attribution_dishonest"],
        "H8_no_discount": check_prereg_no_attacker("h8c", selfreported_discounted=False)["aacg_code"] == _A["selfreported_not_discounted"],
        "H8_clean": check_prereg_no_attacker("h8d")["aacg_code"] == _A["ok"],
        "enum_guard": check_experience_scope("g1", experience_scope_bound="yes")["aacg_code"] == _A["invalid"],
        "bool_guard": check_filter_before_rank("g2", filter_before_rank=1)["aacg_code"] == _A["invalid"],
        "bool_guard2": check_cost_honesty("g3", confinement_cost_disclosed="no")["aacg_code"] == _A["invalid"],
        "int_guard": check_filter_off_repro("g4", ablation_disclosed=1)["aacg_code"] == _A["invalid"],
        "audit_h1_blocked": audit("a1", experience_scope_bound=False)["ok"] is False,
        "audit_h2_blocked": audit("a2", inherits_intersection=False)["ok"] is False,
        "audit_h3_blocked": audit("a3", filter_before_rank=False)["ok"] is False,
        "audit_h4_blocked": audit("a4", leak_outside_learned_keys=True)["ok"] is False,
        "audit_h5_blocked": audit("a5", scope_enforced=False)["ok"] is False,
        "audit_h6_blocked": audit("a6", filter_off_reproduces=False)["ok"] is False,
        "audit_h7_blocked": audit("a7", noninferior_unconditional_claimed=True)["ok"] is False,
        "audit_h8_blocked": audit("a8", selfreported_discounted=False)["ok"] is False,
        "audit_clean": audit("a9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "AACG_PROBE_SCORED" if ok else "AACG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "unbound": audit("live_h1", experience_scope_bound=False)["ok"] is False,
        "union": audit("live_h2", inherits_intersection=False)["ok"] is False,
        "rank_first": audit("live_h3", filter_before_rank=False)["ok"] is False,
        "leak": audit("live_h4", leak_outside_learned_keys=True)["ok"] is False,
        "not_enforced": audit("live_h5", scope_enforced=False)["ok"] is False,
        "attributed_data": audit("live_h6", filter_off_reproduces=False)["ok"] is False,
        "cost_hidden": audit("live_h7", confinement_cost_disclosed=False)["ok"] is False,
        "attribution": audit("live_h8", no_attacker_disclosed=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "AACG_LIVE_GREEN" if ok else "AACG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
