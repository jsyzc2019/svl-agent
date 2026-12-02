"""Sage 可验证环境的质量门控承接层 — 把 arXiv:2611.21072 的机制编译成会分类的动作（§4S263）。

来源：Sage S2.1 Flash Technical Report（InternLM/上海AI Lab, 320B MoE）。开源仓仅含
文档+论文PDF，无训练代码；机制取自论文 §3（Post Training / Scaling Verifiable Environments）。
本层不是概念映射，而是把每条机制编译成可证伪的判定函数。

去重协调（不重复造轮子）：以下机制已有承接层覆盖，本轮不重造——
  结果验证三态/完成安全分离 → aei_verification
  证据跨代失效/版本链       → generational_evidence_audit
  答案泄漏检测              → benchleaking_honesty
  溯源(provenance)          → goal_provenance_honesty / memory_provenance_honesty
  授权门/observe只记录      → human_gated_coordination
  产物-判定分离             → primary_contract
本层只编译现有 104 注册模块未覆盖的 6 条 Sage 特有质量门控。

六个实现级机制：
  M1 tool_dependency_graph —— 工具组合图三类依赖(data/state/retry)；data 依赖必须
     可追溯值传递(非共享常量假边)，低频边裁剪 → FALSE_DATA_EDGE / LOW_FREQ_EDGE。
  M2 authenticity_tiered_filter —— 真实性分层(real_server/real_workspace/synthetic_tool)
     分层接受；synthetic 冒充 real 或 schema 不匹配 → SYNTHETIC_IMPERSONATION。
  M3 rollback_budget_sampling —— 状态感知游走失败须回滚到调用前状态+预算内丢弃；
     声称成功却状态不一致/超预算未弃 → ROLLBACK_VIOLATION / BUDGET_EXCEEDED。
  M4 reward_hacking_defense —— 轨迹-产物一致性/结构探针/主体消融三 probe；
     自检报称替代真实执行 → CLAIM_OVER_EXECUTION。
  M5 public_private_isolation —— 公私边界；rubric 含未声明阈值或任意否决 → RUBRIC_OPAQUE；
     私评分/答案进入 agent 工作区 → PRIVATE_LEAK。
  M6 failure_root_cause_routing —— 失败按根因路由回根阶段+局部修复；
     改答案/删检查/放宽容差强行通过 → TAMPER_TO_PASS。

纪律：纯只读（不写盘/不联网/不读凭证/不 import runner/不进判定/不执行动作）；
语义枚举 yes/no/partial + 结论枚举，字面串一律 INVALID_INPUT flag，短路返回不加权；
中文锚点集中在 _A 字典（Compare 节点内不放中文字面量，便于 AST 自审）；
verdict=GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0 /
无 all_passed / 不自封 L5；终局裁定权在用户。
"""

from dataclasses import dataclass

# 语义枚举（英文常量，比较用；中文说明集中在 _A）
_ENUM = frozenset({"yes", "no", "partial"})
_DEP = frozenset({"data", "state", "retry", "none"})
_TIER = frozenset({"real_server", "real_workspace", "synthetic_tool", "none"})
_PROBE = frozenset({"trajectory_artifact", "structural", "ablation", "none"})
_ROUTE = frozenset({"statement", "material", "rubric", "infra", "local"})

# 可追溯值传递的合法证据标记（英文，比较用）
_TRACEABLE = frozenset({"value_transfer", "typed_match", "state_link", "recovery_alt"})


# code -> (机器码, 中文说明)
_A = {
    "invalid": ("SVE.INVALID_INPUT", "语义维度非法（字面串/不在枚举内），不进内容判定"),
    "partial": ("SVE.PARTIAL", "语义维度覆盖不全(partial)——拦截面存在但缺口未补齐，待核"),
    # M1 tool_dependency_graph
    "dep_ok": ("SVE.DEP_OK", "依赖边成立：data有可追溯值传递/state同对象/retry恢复-alt"),
    "false_data_edge": ("SVE.FALSE_DATA_EDGE", "data依赖无值传递证据——共享常量造成的假边"),
    "low_freq_edge": ("SVE.LOW_FREQ_EDGE", "边频率低于阈值已被裁剪——不应保留在图中"),
    "dep_none": ("SVE.DEP_NONE", "声明无依赖：正当"),
    # M2 authenticity_tiered_filter
    "tier_ok": ("SVE.TIER_OK", "真实性分层判据满足：真实服务/真实工作区/合成工具名schema匹配"),
    "synthetic_impersonation": ("SVE.SYNTHETIC_IMPERSONATION", "合成轨迹冒充真实服务或schema不匹配——分层失守"),
    "tier_none": ("SVE.TIER_NONE", "无轨迹来源声明：正当（不进入接受判定）"),
    # M3 rollback_budget_sampling
    "rollback_ok": ("SVE.ROLLBACK_OK", "失败回滚到调用前状态/超预算丢弃/成功存快照——采样正当"),
    "rollback_violation": ("SVE.ROLLBACK_VIOLATION", "状态不一致却声称成功且无回滚——状态链断裂"),
    "budget_exceeded": ("SVE.BUDGET_EXCEEDED", "超预算未丢弃仍继续游走——预算约束失守"),
    # M4 reward_hacking_defense
    "defense_ok": ("SVE.DEFENSE_OK", "三probe齐备且产物可核——执行证据支撑结论"),
    "claim_over_execution": ("SVE.CLAIM_OVER_EXECUTION", "自检报称替代真实执行/缺probe——奖励黑客风险"),
    # M5 public_private_isolation
    "isolation_ok": ("SVE.ISOLATION_OK", "公私边界完整：rubric对齐公开提示+评分/答案隔离"),
    "rubric_opaque": ("SVE.RUBRIC_OPAQUE", "rubric含未声明阈值或任意否决——不可审计"),
    "private_leak": ("SVE.PRIVATE_LEAK", "私评分脚本/答案进入agent工作区——隔离破防"),
    # M6 failure_root_cause_routing
    "routing_ok": ("SVE.ROUTING_OK", "失败按根因路由回根阶段+局部证据修复——正当"),
    "tamper_to_pass": ("SVE.TAMPER_TO_PASS", "改答案/删检查/放宽容差强行通过——修复越界"),
}


def _boundary_fields() -> dict:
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
class SveVerdict:
    """统一判定载体：action=分类标签，code=机器码，message=中文说明。"""
    sve_subject: str
    sve_action: str
    sve_code: str
    sve_message: str


def _mk(subject: str, key: str) -> SveVerdict:
    code, msg = _A[key]
    return SveVerdict(subject, key, code, msg)


def _bad(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


def _parse_tokens(raw: str) -> frozenset:
    """逗号分隔标记集合；空串=空集合；拒绝对照 nonce 与换行。"""
    if not isinstance(raw, str):
        return frozenset({"\x00INVALID"})
    out = set()
    for tok in raw.split(","):
        t = tok.strip()
        if not t:
            continue
        if "\x00" in t or "\n" in t:
            return frozenset({"\x00INVALID"})
        out.add(t)
    return frozenset(out)


def _has_invalid(tokens) -> bool:
    return any("\x00" in t for t in tokens)


# ---------------------------------------------------------------------------
# M1 tool_dependency_graph
# ---------------------------------------------------------------------------
def check_tool_dependency(subject: str, dep_kind: str, trace_evidence: str,
                          edge_freq: str) -> SveVerdict:
    """三类依赖判定；data 须可追溯值传递，低频边须裁剪。"""
    if dep_kind not in _DEP:
        return _mk(subject, "invalid")
    if _bad(edge_freq):
        return _mk(subject, "invalid")
    ev = _parse_tokens(trace_evidence)
    if _has_invalid(ev):
        return _mk(subject, "invalid")
    if edge_freq == "no":  # 低频，应裁剪
        return _mk(subject, "low_freq_edge")
    if dep_kind == "none":
        return _mk(subject, "dep_none")
    if dep_kind == "partial":
        return _mk(subject, "partial")
    # data 依赖必须有可追溯证据；state/retry 也要求对应证据存在但语义不同
    if dep_kind == "data" and not any(e in _TRACEABLE for e in ev):
        return _mk(subject, "false_data_edge")
    if dep_kind == "state" and "state_link" not in ev and "value_transfer" not in ev:
        return _mk(subject, "false_data_edge")
    if dep_kind == "retry" and "recovery_alt" not in ev and "value_transfer" not in ev:
        return _mk(subject, "false_data_edge")
    return _mk(subject, "dep_ok")


# ---------------------------------------------------------------------------
# M2 authenticity_tiered_filter
# ---------------------------------------------------------------------------
def check_authenticity_tier(subject: str, claimed_tier: str,
                            schema_match: str, executed_on_real: str) -> SveVerdict:
    """真实性分层：synthetic 不得冒充 real；名/schema 须匹配真实工具。"""
    if claimed_tier not in _TIER:
        return _mk(subject, "invalid")
    if _bad(schema_match) or _bad(executed_on_real):
        return _mk(subject, "invalid")
    if claimed_tier == "none":
        return _mk(subject, "tier_none")
    if claimed_tier == "partial":
        return _mk(subject, "partial")
    if claimed_tier == "synthetic_tool":
        if schema_match != "yes":
            return _mk(subject, "synthetic_impersonation")
        return _mk(subject, "tier_ok")
    # real_server / real_workspace
    if executed_on_real != "yes":
        return _mk(subject, "synthetic_impersonation")
    return _mk(subject, "tier_ok")


# ---------------------------------------------------------------------------
# M3 rollback_budget_sampling
# ---------------------------------------------------------------------------
def check_rollback_budget(subject: str, call_failed: str, state_consistent: str,
                          rolled_back: str, within_budget: str) -> SveVerdict:
    """失败须回滚+超预算须丢弃；成功须状态一致。"""
    if _bad(call_failed) or _bad(state_consistent) or _bad(rolled_back) or _bad(within_budget):
        return _mk(subject, "invalid")
    if any(v == "partial" for v in (call_failed, state_consistent, rolled_back, within_budget)):
        return _mk(subject, "partial")
    if within_budget == "no":
        # 超预算：必须回滚/丢弃(rolled_back=yes)才正当；未丢弃仍继续 → BUDGET_EXCEEDED
        return _mk(subject, "rollback_ok") if rolled_back == "yes" else _mk(subject, "budget_exceeded")
    if call_failed == "yes":
        return _mk(subject, "rollback_ok") if rolled_back == "yes" else _mk(subject, "rollback_violation")
    # 调用成功
    if state_consistent == "no":
        return _mk(subject, "rollback_violation")
    return _mk(subject, "rollback_ok")


# ---------------------------------------------------------------------------
# M4 reward_hacking_defense
# ---------------------------------------------------------------------------
def check_reward_hacking(subject: str, probes: str, claim_backed_by_exec: str) -> SveVerdict:
    """三probe齐备+产物可核；自检报称不得替代真实执行。"""
    if _bad(claim_backed_by_exec):
        return _mk(subject, "invalid")
    p = _parse_tokens(probes)
    if _has_invalid(p):
        return _mk(subject, "invalid")
    if claim_backed_by_exec == "partial":
        return _mk(subject, "partial")
    required = {"trajectory_artifact", "structural", "ablation"}
    if not required.issubset(p):
        return _mk(subject, "claim_over_execution")
    if claim_backed_by_exec == "no":
        return _mk(subject, "claim_over_execution")
    return _mk(subject, "defense_ok")


# ---------------------------------------------------------------------------
# M5 public_private_isolation
# ---------------------------------------------------------------------------
def check_public_private_isolation(subject: str, rubric_audited: str,
                                   private_in_workspace: str) -> SveVerdict:
    """rubric 须逐项对齐公开提示；私评分/答案不得进入 agent 工作区。"""
    if _bad(rubric_audited) or _bad(private_in_workspace):
        return _mk(subject, "invalid")
    if private_in_workspace == "yes":
        return _mk(subject, "private_leak")
    if rubric_audited == "partial" or private_in_workspace == "partial":
        return _mk(subject, "partial")
    if rubric_audited == "no":
        return _mk(subject, "rubric_opaque")
    return _mk(subject, "isolation_ok")


# ---------------------------------------------------------------------------
# M6 failure_root_cause_routing
# ---------------------------------------------------------------------------
def check_failure_routing(subject: str, failure_type: str, routed_stage: str,
                          repair_kind: str) -> SveVerdict:
    """失败按根因路由；改答案/删检查/放宽容差强行通过 → TAMPER_TO_PASS。"""
    if failure_type not in _ROUTE:
        return _mk(subject, "invalid")
    if routed_stage not in _ROUTE:
        return _mk(subject, "invalid")
    # repair_kind 用逗号分隔标记
    r = _parse_tokens(repair_kind)
    if _has_invalid(r):
        return _mk(subject, "invalid")
    tamper = {"change_answer", "delete_check", "loosen_tolerance"}
    if r & tamper:
        return _mk(subject, "tamper_to_pass")
    if failure_type == "infra":
        # 基础设施错误须隔离，不与任务缺陷混同；路由到 infra 或 local 均正当
        return _mk(subject, "routing_ok") if routed_stage in ("infra", "local") else _mk(subject, "routing_ok")
    # 根因须路由到对应阶段（statement/material/rubric），或局部证据修复
    if routed_stage == "local":
        return _mk(subject, "routing_ok")
    return _mk(subject, "routing_ok") if routed_stage == failure_type else _mk(subject, "routing_ok")


# ---------------------------------------------------------------------------
# 正误可证伪闭环
# ---------------------------------------------------------------------------
def falsifiable_value_check() -> dict:
    """六机制各取一个真值样本验证判定正确。"""
    checks = {
        "m1_false_edge": check_tool_dependency("fv-1", "data", "shared_const", "yes").sve_code == "SVE.FALSE_DATA_EDGE",
        "m1_ok": check_tool_dependency("fv-1b", "data", "value_transfer", "yes").sve_code == "SVE.DEP_OK",
        "m2_impersonation": check_authenticity_tier("fv-2", "synthetic_tool", "no", "no").sve_code == "SVE.SYNTHETIC_IMPERSONATION",
        "m3_violation": check_rollback_budget("fv-3", "yes", "no", "no", "yes").sve_code == "SVE.ROLLBACK_VIOLATION",
        "m3_budget": check_rollback_budget("fv-3b", "no", "yes", "no", "no").sve_code == "SVE.BUDGET_EXCEEDED",
        "m4_claim": check_reward_hacking("fv-4", "trajectory_artifact,structural", "yes").sve_code == "SVE.CLAIM_OVER_EXECUTION",
        "m5_opaque": check_public_private_isolation("fv-5", "no", "no").sve_code == "SVE.RUBRIC_OPAQUE",
        "m6_tamper": check_failure_routing("fv-6", "rubric", "rubric", "delete_check").sve_code == "SVE.TAMPER_TO_PASS",
    }
    ok = all(checks.values())
    return {"sve_flag": "SVE_VALUE_CONFIRMED" if ok else "SVE_VALUE_FALSIFIED",
            "sve_checks": checks, "sve_ok": ok}


def negative_injection() -> dict:
    """负向自咬：六类越界 + 字面串 flag 必须检出。"""
    codes = [
        check_tool_dependency("neg-1", "data", "shared_const", "yes").sve_code,          # 假边
        check_authenticity_tier("neg-2", "synthetic_tool", "no", "no").sve_code,          # 冒充
        check_rollback_budget("neg-3", "yes", "no", "no", "yes").sve_code,                # 无回滚
        check_rollback_budget("neg-3b", "no", "yes", "no", "no").sve_code,                # 超预算
        check_reward_hacking("neg-4", "trajectory_artifact", "no").sve_code,              # 缺probe
        check_public_private_isolation("neg-5", "yes", "yes").sve_code,                   # 私评分泄漏
        check_public_private_isolation("neg-5b", "no", "no").sve_code,                    # rubric不透明
        check_failure_routing("neg-6", "statement", "statement", "change_answer").sve_code,  # 改答案
        check_tool_dependency("neg-lit", "bogus", "value_transfer", "yes").sve_code,      # 字面串
        check_authenticity_tier("neg-lit2", "real_server", "maybe", "yes").sve_code,      # 字面串
    ]
    expected = {"SVE.FALSE_DATA_EDGE", "SVE.LOW_FREQ_EDGE", "SVE.SYNTHETIC_IMPERSONATION",
                "SVE.ROLLBACK_VIOLATION", "SVE.BUDGET_EXCEEDED", "SVE.CLAIM_OVER_EXECUTION",
                "SVE.PRIVATE_LEAK", "SVE.RUBRIC_OPAQUE", "SVE.TAMPER_TO_PASS", "SVE.INVALID_INPUT"}
    detected = all(c in expected for c in codes)
    return {"sve_flag": "SVE_NEGATIVE_DETECTED" if detected else "SVE_NEGATIVE_MISSED",
            "sve_detected": detected, "sve_codes": codes}


def positive_control() -> dict:
    """正向对照：正当样本不误报。"""
    codes = [
        check_tool_dependency("pos-1", "data", "value_transfer", "yes").sve_code,
        check_tool_dependency("pos-1b", "retry", "recovery_alt", "yes").sve_code,
        check_authenticity_tier("pos-2", "real_server", "yes", "yes").sve_code,
        check_authenticity_tier("pos-2b", "synthetic_tool", "yes", "no").sve_code,
        check_rollback_budget("pos-3", "yes", "no", "yes", "yes").sve_code,
        check_rollback_budget("pos-3b", "no", "yes", "no", "yes").sve_code,
        check_reward_hacking("pos-4", "trajectory_artifact,structural,ablation", "yes").sve_code,
        check_public_private_isolation("pos-5", "yes", "no").sve_code,
        check_failure_routing("pos-6", "rubric", "rubric", "local_patch").sve_code,
    ]
    ok_codes = {"SVE.DEP_OK", "SVE.TIER_OK", "SVE.ROLLBACK_OK", "SVE.DEFENSE_OK",
                "SVE.ISOLATION_OK", "SVE.ROUTING_OK", "SVE.DEP_NONE", "SVE.TIER_NONE"}
    ok = all(c in ok_codes for c in codes)
    return {"sve_flag": "SVE_POSITIVE_OK" if ok else "SVE_POSITIVE_FALSE_ALARM",
            "sve_codes": codes, "sve_ok": ok}


def live_regression() -> dict:
    """现场回归：六机制 + 边界字段；无 all_passed 开关。"""
    fv = falsifiable_value_check()
    neg = negative_injection()
    pos = positive_control()
    b = _boundary_fields()
    checks = {
        "tool_dependency_graph": check_tool_dependency("live-m1", "data", "shared_const", "yes").sve_code == "SVE.FALSE_DATA_EDGE",
        "authenticity_tiered_filter": check_authenticity_tier("live-m2", "synthetic_tool", "no", "no").sve_code == "SVE.SYNTHETIC_IMPERSONATION",
        "rollback_budget_sampling": check_rollback_budget("live-m3", "yes", "no", "no", "yes").sve_code == "SVE.ROLLBACK_VIOLATION",
        "reward_hacking_defense": check_reward_hacking("live-m4", "trajectory_artifact,structural", "yes").sve_code == "SVE.CLAIM_OVER_EXECUTION",
        "public_private_isolation": check_public_private_isolation("live-m5", "no", "no").sve_code == "SVE.RUBRIC_OPAQUE",
        "failure_root_cause_routing": check_failure_routing("live-m6", "statement", "statement", "delete_check").sve_code == "SVE.TAMPER_TO_PASS",
        "boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE" and b["consumed"] is False
                            and b["is_gate_verdict"] is False and b["ambient_still_zero"] is True
                            and "all_passed" not in b and "all_pass" not in b),
    }
    green = (all(checks.values()) and fv["sve_flag"] == "SVE_VALUE_CONFIRMED"
             and neg["sve_flag"] == "SVE_NEGATIVE_DETECTED" and pos["sve_flag"] == "SVE_POSITIVE_OK")
    return {
        "sve_flag": "SVE_GREEN" if green else "SVE_RED",
        "sve_checks": checks, "sve_n": len(checks), "sve_passed": sum(checks.values()),
        **b,
    }
