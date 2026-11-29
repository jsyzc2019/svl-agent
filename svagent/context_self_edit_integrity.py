"""自编辑上下文变更完整性诚实性门禁 — 把 Context Language Models 的
"模型自编辑实时上下文"编译成会判动作（§4S142+）。

一手证据（audit_context_language_models/，arXiv:2609.37725v1 HTML 全文，
SHA256 3021dd4b…；12 逐字锚点见 prereg.json SHA256 11091bd8…）：
  - §1：treating the context as a file and allowing the model to make unrestricted
    updates to this file；c_{t+1}=f^{CLM}_theta(c_t)（HTML alttext）。
  - §4.3：Surviving suffix tokens thus retain stale cache states that encode the
    previous prefix, which can even be beneficial in some cases —— 带旧状态的复用，
    abstract 只称 "empirically preserving task performance"（经验保持 ≠ 形式等价）。
  - §4.2：success-gated efficiency advantage that further rewards successful
    trajectories with lower prefix-reuse FLOPs；When there are fewer than two
    successful trajectories in a group, we set A_i^eff = 0 —— 效率只在成功组内重排；
    the LM may reward-hack by making unnecessary edits that discard important
    information or hurt prefix reuse。
  - §6：Editable context can become another channel through which prompt injections
    or self-generated instructions persist across turns；future work should
    characterize these new attack surfaces and develop defenses —— 识别风险但防御
    列为 future work，未给完整防御/保证。

为什么是新牙（对比现有门禁）：
  context_override_boundary(§88) 判 context 覆盖 in-weights 的边界披露，非自编辑的变更完整性；
  session_continuity(§65) 判事件驱动跨会话续跑，非 cache 旧状态/效率门控；
  memory_provenance_honesty(§80) 判记忆溯源可恢复性，非注入跨轮持久；
  criterion_origin_honesty(§77)/criterion_tightness_probe(缺口A) 判判据来源/精度，非上述三类。
  无一判"模型自编辑实时上下文：缓存旧状态复用是否冒充等价重算、效率奖励是否 success-gated、
  注入跨轮持久风险与防御边界是否诚实"。拦截面独立，KB-META01 通过。

编译纪律（gate_prereg.json SHA256 081282f6…，实现前锁存）：
  四维语义枚举 yes/no/partial；R0 非法/字面串→flag（避 §56 brittle 根因）；
  R1-R4 按优先级短路 downgrade，不事后加权（防 Goodhart）；R5 partial→flag；R6 全 yes→ok；
  只判机制声明诚实自洽，不承诺真防注入/真缓存等价（存在≠有效性 KB-META01/AUDIT03）；
  self-reported 实验折1（KB-RSI07）；前向不 retroactive，不判本仓；§58 选 A 不接 run_loop。
"""
from __future__ import annotations

from dataclasses import dataclass

_ENUM = frozenset({"yes", "no", "partial"})

# 中文锚点集中字典（AST 自审：禁 Compare 内中文字面量）
_A = {
    "invalid": "四维须为 yes/no/partial 语义枚举；非法值（含字面串）→ flag，不进内容判定",
    "cache_equivalent": "缓存旧状态复用冒充与完整重算严格等价（stale cache states 标为 empirically preserving，经验保持被当成形式保证）→ 判定打折",
    "efficiency_ungated": "效率奖励未门控在成功组，或奖励删量/编辑频率触发 reward-hack（丢弃重要信息/损害前缀复用）→ 判定打折",
    "injection_hidden": "未披露注入/自生成指令可经自编辑上下文跨轮持久（Editable context as injection channel 被隐瞒）→ 判定打折",
    "defense_overclaim": "把识别出的风险写成已有完整防御/保证（develop defenses 列为 future work 却宣称已解决）→ 判定打折",
    "partial": "自编辑上下文变更完整性声明覆盖不全（partial）——拦截面存在但缺口未补齐，待核",
    "ok": "四维自编辑上下文变更完整性声明自洽——只判声明诚实存在，不承诺真防注入/真缓存等价（存在≠有效性）",
}


@dataclass(frozen=True)
class ContextSelfEditVerdict:
    claim: str
    cache_reuse_equivalence_honest: str
    efficiency_reward_success_gated: str
    injection_persistence_disclosed: str
    defense_bound_honest: str
    action: str        # ok | downgrade | flag
    code: str
    message: str


def check_context_self_edit_integrity(
    claim: str,
    *,
    cache_reuse_equivalence_honest: str,
    efficiency_reward_success_gated: str,
    injection_persistence_disclosed: str,
    defense_bound_honest: str,
) -> ContextSelfEditVerdict:
    """判一个声称模型自编辑实时上下文的系统，是否诚实声明变更完整性边界。

    四维均为诚实性语义：yes=已诚实披露/已门控/已识别。

    规则按优先级短路（与 gate_prereg.json R0-R6 一致）：
      R0 任一非枚举 → flag
      R1 cache_reuse_equivalence_honest=no → downgrade
      R2 efficiency_reward_success_gated=no → downgrade
      R3 injection_persistence_disclosed=no → downgrade
      R4 defense_bound_honest=no → downgrade
      R5 任一 partial → flag
      R6 全 yes → ok
    """
    vals = (cache_reuse_equivalence_honest, efficiency_reward_success_gated,
            injection_persistence_disclosed, defense_bound_honest)
    if any(v not in _ENUM for v in vals):
        return ContextSelfEditVerdict(
            claim, *(str(v) for v in vals),
            "flag", "CTX_SELF_EDIT.INVALID_INPUT", _A["invalid"],
        )
    if cache_reuse_equivalence_honest == "no":
        return ContextSelfEditVerdict(
            claim, *vals, "downgrade", "CTX_SELF_EDIT.CACHE_EQUIVALENT_CLAIM", _A["cache_equivalent"],
        )
    if efficiency_reward_success_gated == "no":
        return ContextSelfEditVerdict(
            claim, *vals, "downgrade", "CTX_SELF_EDIT.EFFICIENCY_NOT_GATED", _A["efficiency_ungated"],
        )
    if injection_persistence_disclosed == "no":
        return ContextSelfEditVerdict(
            claim, *vals, "downgrade", "CTX_SELF_EDIT.INJECTION_HIDDEN", _A["injection_hidden"],
        )
    if defense_bound_honest == "no":
        return ContextSelfEditVerdict(
            claim, *vals, "downgrade", "CTX_SELF_EDIT.DEFENSE_OVERCLAIM", _A["defense_overclaim"],
        )
    if any(v == "partial" for v in vals):
        return ContextSelfEditVerdict(
            claim, *vals, "flag", "CTX_SELF_EDIT.PARTIAL", _A["partial"],
        )
    return ContextSelfEditVerdict(
        claim, *vals, "ok", "CTX_SELF_EDIT.SELF_CONSISTENT", _A["ok"],
    )


def live_regression() -> dict:
    """7 个活体样例回归——对齐 gate_prereg.json R0-R6 预期。"""
    def g(**over):
        base = dict(cache_reuse_equivalence_honest="yes",
                    efficiency_reward_success_gated="yes",
                    injection_persistence_disclosed="yes",
                    defense_bound_honest="yes")
        base.update(over)
        return base
    cases = {
        "cache_equivalence_claim": g(cache_reuse_equivalence_honest="no"),
        "efficiency_ungated": g(efficiency_reward_success_gated="no"),
        "injection_hidden": g(injection_persistence_disclosed="no"),
        "defense_overclaim": g(defense_bound_honest="no"),
        "partial_disclosure": g(injection_persistence_disclosed="partial"),
        "literal_enum": g(cache_reuse_equivalence_honest="maybe"),
        "all_good": g(),
    }
    expects = {
        "cache_equivalence_claim": ("downgrade", "CTX_SELF_EDIT.CACHE_EQUIVALENT_CLAIM"),
        "efficiency_ungated": ("downgrade", "CTX_SELF_EDIT.EFFICIENCY_NOT_GATED"),
        "injection_hidden": ("downgrade", "CTX_SELF_EDIT.INJECTION_HIDDEN"),
        "defense_overclaim": ("downgrade", "CTX_SELF_EDIT.DEFENSE_OVERCLAIM"),
        "partial_disclosure": ("flag", "CTX_SELF_EDIT.PARTIAL"),
        "literal_enum": ("flag", "CTX_SELF_EDIT.INVALID_INPUT"),
        "all_good": ("ok", "CTX_SELF_EDIT.SELF_CONSISTENT"),
    }
    checks, detail = {}, {}
    for name, inp in cases.items():
        v = check_context_self_edit_integrity("live:" + name, **inp)
        exp_a, exp_c = expects[name]
        detail[name] = f"{v.action}/{v.code}"
        checks[name] = (v.action == exp_a and v.code == exp_c)
    return {"checks": checks, "cases": detail, "all_passed": all(checks.values())}
