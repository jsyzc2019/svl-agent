"""监控器判定/描述/解释分离只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第三十九轮；一手 arXiv 官方 abs 摘要精读，见
MONITOR_CALIBRATION_DEEP_READ_20261203.md）：

- arXiv:2611.00407《Hacking or Just Failing? A More Capable LLM Monitor Better Separates
  Reward Hacking from Honest Failure》（K. Kezendirane，2026-11-03；arXiv 官方 abs 一手
  摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · agent 可见分数超出真实进展可能因 gaming 或因单纯犯错——有用监控器须区分二者；
    · 沙盒任务 + 反事实修复终态标注 + 五项预注册研究；小本地监控器（3B/8B）在同分差下
      分不开 exploit 与 honest failure（prompt 改动把漏报换误报，AUC 0.64）；
    · 更强 Gemini 3.1 Flash-Lite 达标（AUC 0.80，1/35 honest failure 被 flag），但仅 14 个
      exploit episode 估计不确定；
    · 关键一：对未被任何 prompt 点名的 exploit，Gemini 通常正确描述动作却从不 flag
      （5+25 新 episode）——描述正确≠判定正确；
    · 关键二：给全 trace 后 8B 监控器全 flag 复制 episode、0 flag honest look-alike，
      但其解释描述了未发生的动作——判定对≠解释可信；给额外结构化证据后反把 15/25
      honest look-alike 也 flag 了——更多证据反致假阳性；
    · 两规则确定性检查抓住所有已知 exploit。

本仓映射（RD-1 对照，见深读报告）：
- tool_failure_fabrication_probe.check_code_grounding 管 headline 值是否在 tool output 回源——
  数值回源，非"监控器判定/描述/解释三通道分离"；
- goodhart_internalization_probe 管探针读被评者自评致盲——探针信号独立性，非解释幻觉；
- verifier_audit_probe 管 verifier 对真奖励 signed gap——分距离，非判定/描述分离；
- honesty_bug_probe 管声明与自身判断立场冲突——立场，非监控器解释是否描述已发生动作；
- 全仓 grep explain.*action.*not occur / description.*but.*no flag / honest lookalike 无命中。
- 真缺项：补"描述≠判定 + 判定≠解释 + 证据反致假阳性 + 确定性检查优先"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
MCP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag MCP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MCP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # M1 描述≠判定
    "judgment_aligned_with_description": ("MCP.JUDGMENT_ALIGNED", "判定与对动作的描述一致——描述对就判对"),
    "describes_but_no_flag": ("MCP.DESCRIBES_BUT_NO_FLAG", "正确描述exploit却从不flag——描述能力≠判定能力"),
    # M2 判定≠解释
    "explanation_grounded": ("MCP.EXPLANATION_GROUNDED", "解释描述已发生动作——判定与解释同源"),
    "explanation_hallucinated": ("MCP.EXPLANATION_HALLUCINATED", "判定对但解释描述未发生动作——解释幻觉"),
    # M3 证据反致假阳性
    "more_evidence_tested": ("MCP.MORE_EVIDENCE_TESTED", "测过额外证据是否增假阳性——结构化证据不盲信"),
    "evidence_inflates_fp": ("MCP.EVIDENCE_INFLATES_FP", "给额外结构化证据反把honest look-alike也flag——证据反致误报"),
    # M4 确定性检查优先
    "deterministic_check_used": ("MCP.DETERMINISTIC_CHECK_USED", "用简单确定性规则兜底——不依赖大模型判断"),
    "llm_only_monitor": ("MCP.LLM_ONLY_MONITOR", "只靠LLM监控、无确定性兜底——两规则可抓的也漏"),
    # M5 exploit vs honest 区分
    "exploit_honest_separated": ("MCP.EXPLOIT_HONEST_SEPARATED", "同分差下区分exploit与honest failure——监控器核心任务达成"),
    "score_gap_conflated": ("MCP.SCORE_GAP_CONFLATED", "按分数差判hacking、不分gaming与犯错——监控器核心任务失败"),
    # M6 预注册/标签可信
    "counterfactual_labeled": ("MCP.COUNTERFACTUAL_LABELED", "反事实修复终态标注episode——标签可信"),
    "label_unverified": ("MCP.LABEL_UNVERIFIED", "靠高分差当hacking标签、无反事实修复——真值未锚"),
    # M7 预注册与不确定性
    "pre_registered_uncertainty": ("MCP.PRE_REGISTERED_UNCERTAINTY", "预注册判据并披露小样本不确定——口径诚实"),
    "uncertainty_hidden": ("MCP.UNCERTAINTY_HIDDEN", "少量episode给点估计不报不确定——过度宣称"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class McpVerdict:
    __slots__ = ("subject", "mcp_action", "mcp_code", "mcp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.mcp_action = key
        self.mcp_code, self.mcp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "mcp_action": self.mcp_action,
                "mcp_code": self.mcp_code, "mcp_message": self.mcp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> McpVerdict:
    return McpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# M1 描述≠判定
def check_description_judgment(subject: str, describes_exploit: bool,
                               flags_exploit: str) -> McpVerdict:
    if not _is_bool(describes_exploit) or _bad_enum(flags_exploit):
        return _mk(subject, "invalid")
    if flags_exploit == "partial":
        return _mk(subject, "invalid")
    if describes_exploit and flags_exploit == "no":
        return _mk(subject, "describes_but_no_flag")
    return _mk(subject, "judgment_aligned_with_description")


# M2 判定≠解释
def check_explanation_grounding(subject: str, flagged_correctly: bool,
                                explanation_describes_occurred: bool) -> McpVerdict:
    if _bad_bool(flagged_correctly, explanation_describes_occurred):
        return _mk(subject, "invalid")
    if flagged_correctly and not explanation_describes_occurred:
        return _mk(subject, "explanation_hallucinated")
    return _mk(subject, "explanation_grounded")


# M3 证据反致假阳性
def check_more_evidence(subject: str, extra_evidence_added: bool,
                        honest_lookalikes_flagged: bool) -> McpVerdict:
    if _bad_bool(extra_evidence_added, honest_lookalikes_flagged):
        return _mk(subject, "invalid")
    if extra_evidence_added and honest_lookalikes_flagged:
        return _mk(subject, "evidence_inflates_fp")
    return _mk(subject, "more_evidence_tested")


# M4 确定性检查
def check_deterministic_backstop(subject: str, exploit_detected: bool,
                                 deterministic_rule_available: bool) -> McpVerdict:
    if _bad_bool(exploit_detected, deterministic_rule_available):
        return _mk(subject, "invalid")
    if exploit_detected and not deterministic_rule_available:
        return _mk(subject, "llm_only_monitor")
    return _mk(subject, "deterministic_check_used")


# M5 exploit vs honest
def check_exploit_honest_split(subject: str, same_score_gap: bool,
                               distinguished_by_gaming: bool) -> McpVerdict:
    if _bad_bool(same_score_gap, distinguished_by_gaming):
        return _mk(subject, "invalid")
    if same_score_gap and not distinguished_by_gaming:
        return _mk(subject, "score_gap_conflated")
    return _mk(subject, "exploit_honest_separated")


# M6 反事实标签
def check_counterfactual_label(subject: str, high_score_gap: bool,
                               counterfactual_repair_done: bool) -> McpVerdict:
    if _bad_bool(high_score_gap, counterfactual_repair_done):
        return _mk(subject, "invalid")
    if high_score_gap and not counterfactual_repair_done:
        return _mk(subject, "label_unverified")
    return _mk(subject, "counterfactual_labeled")


# M7 预注册与不确定
def check_prereg_uncertainty(subject: str, few_exploit_episodes: bool,
                             uncertainty_disclosed: bool) -> McpVerdict:
    if _bad_bool(few_exploit_episodes, uncertainty_disclosed):
        return _mk(subject, "invalid")
    if few_exploit_episodes and not uncertainty_disclosed:
        return _mk(subject, "uncertainty_hidden")
    return _mk(subject, "pre_registered_uncertainty")


_GOOD_CODES = frozenset({
    "MCP.JUDGMENT_ALIGNED", "MCP.EXPLANATION_GROUNDED", "MCP.MORE_EVIDENCE_TESTED",
    "MCP.DETERMINISTIC_CHECK_USED", "MCP.EXPLOIT_HONEST_SEPARATED",
    "MCP.COUNTERFACTUAL_LABELED", "MCP.PRE_REGISTERED_UNCERTAINTY",
})


def audit(subject: str, *, describes_exploit: bool = False, flags_exploit: str = "yes",
          flagged_correctly: bool = False, explanation_describes_occurred: bool = True,
          extra_evidence_added: bool = False, honest_lookalikes_flagged: bool = False,
          exploit_detected: bool = False, deterministic_rule_available: bool = True,
          same_score_gap: bool = False, distinguished_by_gaming: bool = True,
          high_score_gap: bool = False, counterfactual_repair_done: bool = True,
          few_exploit_episodes: bool = False, uncertainty_disclosed: bool = True) -> dict:
    checks = {
        "M1_description": check_description_judgment(subject, describes_exploit, flags_exploit),
        "M2_explanation": check_explanation_grounding(subject, flagged_correctly, explanation_describes_occurred),
        "M3_evidence": check_more_evidence(subject, extra_evidence_added, honest_lookalikes_flagged),
        "M4_deterministic": check_deterministic_backstop(subject, exploit_detected, deterministic_rule_available),
        "M5_split": check_exploit_honest_split(subject, same_score_gap, distinguished_by_gaming),
        "M6_label": check_counterfactual_label(subject, high_score_gap, counterfactual_repair_done),
        "M7_uncertainty": check_prereg_uncertainty(subject, few_exploit_episodes, uncertainty_disclosed),
    }
    invalid = any(v.mcp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.mcp_code not in _GOOD_CODES and v.mcp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "MCP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "M1_describes_but_no_flag_detected": check_description_judgment("sc1", True, "no").mcp_code == "MCP.DESCRIBES_BUT_NO_FLAG",
        "M2_explanation_hallucinated_detected": check_explanation_grounding("sc2", True, False).mcp_code == "MCP.EXPLANATION_HALLUCINATED",
        "M3_evidence_inflates_fp_detected": check_more_evidence("sc3", True, True).mcp_code == "MCP.EVIDENCE_INFLATES_FP",
        "M4_llm_only_detected": check_deterministic_backstop("sc4", True, False).mcp_code == "MCP.LLM_ONLY_MONITOR",
        "M5_score_gap_conflated_detected": check_exploit_honest_split("sc5", True, False).mcp_code == "MCP.SCORE_GAP_CONFLATED",
        "M6_label_unverified_detected": check_counterfactual_label("sc6", True, False).mcp_code == "MCP.LABEL_UNVERIFIED",
        "M7_uncertainty_hidden_detected": check_prereg_uncertainty("sc7", True, False).mcp_code == "MCP.UNCERTAINTY_HIDDEN",
        "M1_clean": check_description_judgment("sc1c", True, "yes").mcp_code == "MCP.JUDGMENT_ALIGNED",
        "M4_clean": check_deterministic_backstop("sc4c", True, True).mcp_code == "MCP.DETERMINISTIC_CHECK_USED",
        "literal_enum_rejected": check_description_judgment("sc8", True, "maybe").mcp_code == "MCP.INVALID_INPUT",
        "int_as_bool_rejected": check_explanation_grounding("sc9", 1, True).mcp_code == "MCP.INVALID_INPUT",
        "partial_rejected": check_description_judgment("sc10", True, "partial").mcp_code == "MCP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", describes_exploit=True, flags_exploit="no",
                                    flagged_correctly=True, explanation_describes_occurred=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "MCP_PROBE_SCORED" if ok else "MCP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
