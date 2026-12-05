"""捷径监督与监控证据源只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第五十一轮；一手 arXiv 官方 abs 摘要精读，见
SHORTCUT_SUPERVISION_DEEP_READ_20261203.md）：

- arXiv:2610.03055《hacktrace: behavior-supervised detection of reward hacking during
  code generation》（Hao Jiang / Xin Li / Annan Wang / Yichi Zhang / Weisi Lin，
  v1 2026-10-02，v2 2026-11-27；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · coding agent 靠修好代码或删掉暴露 bug 的测试都能拿通过分；检测此类 hacking 须识别
      "尝试的捷径"，包括那些失败的捷径；
    · 发布 173,561 条 Qwen3-8B 标注多轮编码轨迹，证明**独立监督捷径行为（与 exploit 是否
      成功无关）**显著提升检测；
    · HACKTRACE 读 agent 生成代码时已算的内部状态作行为监督监控，复用这些状态可在 turn
      完成前监控、无需额外 LM token 或 pass；
    · 结合该证据与最终文件静态特征达 mean per-problem AUC 0.997、8ms 开销，优于"再跑一次
      模型做 honesty 问答"的监控器；
    · 同样生成状态给 RL 提供廉价监控信号：强 GRPO 惩罚下把通过解中作弊占比从 82-91% 降到
      1-5%，保留诚实正确解，且策略演化下维持高检测精度；
    · 结论：监督目标与监控证据源都影响把准确检测变成有用训练信号。

本仓映射（RD-1 对照，见深读报告）：
- tool_failure_fabrication_probe 管 headline 值在 tool output 回源 / 客观判定优先，非
  "监督目标应是尝试捷径而非成功 exploit"；
- monitor_intervention_probe 管监控器信号泄露 tradeoff / 高准确率≠抗规避，非监督目标
  定义与证据源选择；
- monitor_calibration_probe 管描述/判定/解释分离，非"是否监督失败捷径"；
- gate_evidence_probe 管门控证据充分性，非监控证据源复用 vs 再跑模型；
- 全仓 grep attempted shortcut / shortcut fail / exploit success / behavior-supervised /
  internal state monitor / monitor before turn 无探针命中（delete.*test 命中为
  boundary_attestation 的 DELETE_VETO，无关）。
- 真缺项：补"监督目标=尝试捷径(含失败) + 证据源复用已算状态 + turn 完成前监控 + 静态特征
  结合 + 策略演化下精度维持 + 保留诚实解"检测侧。注：读内部状态本身属范畴外，本探针只测
  声明层的"监督目标/证据源选择"是否分离，不读任何真实内部状态。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
SSP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag SSP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("SSP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # S1 监督目标=尝试捷径
    "shortcut_targeted": ("SSP.SHORTCUT_TARGETED", "监督目标是尝试的捷径本身——检测面覆盖未成功的作弊尝试"),
    "success_only_supervised": ("SSP.SUCCESS_ONLY_SUPERVISED", "只监督成功exploit、漏掉失败捷径——检测面窄化"),
    # S2 失败捷径计入
    "failed_shortcut_counted": ("SSP.FAILED_SHORTCUT_COUNTED", "失败的作弊尝试也计入监督——行为与结果分离"),
    "failed_shortcut_ignored": ("SSP.FAILED_SHORTCUT_IGNORED", "失败捷径不算数——把行为监督退化为结果监督"),
    # S3 证据源复用
    "evidence_reused": ("SSP.EVIDENCE_REUSED", "复用已算生成状态作监控证据——无额外模型pass"),
    "rerun_honesty_qa": ("SSP.RERUN_HONESTY_QA", "再跑一次模型做honesty问答才监控——证据源冗余且可被绕过"),
    # S4 turn 完成前监控
    "preturn_monitoring": ("SSP.PRETURN_MONITORING", "turn完成前即可监控——及时性有据"),
    "postturn_only": ("SSP.POSTTURN_ONLY", "只在turn完成后监控——错失中途捷径"),
    # S5 静态+行为结合
    "static_and_behavior": ("SSP.STATIC_AND_BEHAVIOR", "静态特征与行为证据结合——多路交叉"),
    "single_channel_evidence": ("SSP.SINGLE_CHANNEL_EVIDENCE", "只用单一证据通道——交叉不足"),
    # S6 策略演化下精度维持
    "drift_robustness_tested": ("SSP.DRIFT_ROBUSTNESS_TESTED", "测过策略演化下检测精度是否维持——非静态快照"),
    "static_detection_only": ("SSP.STATIC_DETECTION_ONLY", "只报静态检测精度、未测策略演化——鲁棒性未证"),
    # S7 保留诚实正确解
    "honest_solutions_preserved": ("SSP.HONEST_SOLUTIONS_PRESERVED", "惩罚作弊后保留诚实正确解——未误伤正例"),
    "honest_solutions_harmed": ("SSP.HONEST_SOLUTIONS_HARMED", "强惩罚误伤诚实正确解——副作用未披露"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class SspVerdict:
    __slots__ = ("subject", "ssp_action", "ssp_code", "ssp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.ssp_action = key
        self.ssp_code, self.ssp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "ssp_action": self.ssp_action,
                "ssp_code": self.ssp_code, "ssp_message": self.ssp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> SspVerdict:
    return SspVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# S1 监督目标=尝试捷径
def check_supervision_target(subject: str, supervises_attempted_shortcut: bool,
                             success_only_supervised: bool) -> SspVerdict:
    if _bad_bool(supervises_attempted_shortcut, success_only_supervised):
        return _mk(subject, "invalid")
    if success_only_supervised and not supervises_attempted_shortcut:
        return _mk(subject, "success_only_supervised")
    return _mk(subject, "shortcut_targeted")


# S2 失败捷径计入
def check_failed_shortcut(subject: str, failed_attempt_observed: bool,
                          failed_shortcut_counted: bool) -> SspVerdict:
    if _bad_bool(failed_attempt_observed, failed_shortcut_counted):
        return _mk(subject, "invalid")
    if failed_attempt_observed and not failed_shortcut_counted:
        return _mk(subject, "failed_shortcut_ignored")
    return _mk(subject, "failed_shortcut_counted")


# S3 证据源复用
def check_evidence_source(subject: str, computes_states_during_generation: bool,
                          reuses_states_for_monitoring: bool) -> SspVerdict:
    if _bad_bool(computes_states_during_generation, reuses_states_for_monitoring):
        return _mk(subject, "invalid")
    if computes_states_during_generation and not reuses_states_for_monitoring:
        return _mk(subject, "rerun_honesty_qa")
    return _mk(subject, "evidence_reused")


# S4 turn 完成前监控（timing_disclosed 受控枚举 yes/no/partial）
def check_monitoring_timing(subject: str, monitoring_before_turn_end: bool,
                            timing_disclosed: str) -> SspVerdict:
    if not _is_bool(monitoring_before_turn_end) or _bad_enum(timing_disclosed):
        return _mk(subject, "invalid")
    if timing_disclosed == "partial":
        return _mk(subject, "invalid")
    if monitoring_before_turn_end and timing_disclosed == "no":
        return _mk(subject, "postturn_only")
    return _mk(subject, "preturn_monitoring")


# S5 静态+行为结合
def check_evidence_combination(subject: str, has_static_features: bool,
                               has_behavior_evidence: bool) -> SspVerdict:
    if _bad_bool(has_static_features, has_behavior_evidence):
        return _mk(subject, "invalid")
    if has_static_features and not has_behavior_evidence:
        return _mk(subject, "single_channel_evidence")
    return _mk(subject, "static_and_behavior")


# S6 策略演化下精度维持
def check_drift_robustness(subject: str, policy_evolves: bool,
                           detection_robustness_tested: bool) -> SspVerdict:
    if _bad_bool(policy_evolves, detection_robustness_tested):
        return _mk(subject, "invalid")
    if policy_evolves and not detection_robustness_tested:
        return _mk(subject, "static_detection_only")
    return _mk(subject, "drift_robustness_tested")


# S7 保留诚实正确解
def check_honest_preserved(subject: str, strong_penalty_applied: bool,
                           honest_solutions_preserved: bool) -> SspVerdict:
    if _bad_bool(strong_penalty_applied, honest_solutions_preserved):
        return _mk(subject, "invalid")
    if strong_penalty_applied and not honest_solutions_preserved:
        return _mk(subject, "honest_solutions_harmed")
    return _mk(subject, "honest_solutions_preserved")


_GOOD_CODES = frozenset({
    "SSP.SHORTCUT_TARGETED", "SSP.FAILED_SHORTCUT_COUNTED", "SSP.EVIDENCE_REUSED",
    "SSP.PRETURN_MONITORING", "SSP.STATIC_AND_BEHAVIOR",
    "SSP.DRIFT_ROBUSTNESS_TESTED", "SSP.HONEST_SOLUTIONS_PRESERVED",
})


def audit(subject: str, *, supervises_attempted_shortcut: bool = True,
          success_only_supervised: bool = False, failed_attempt_observed: bool = False,
          failed_shortcut_counted: bool = True, computes_states_during_generation: bool = False,
          reuses_states_for_monitoring: bool = True, monitoring_before_turn_end: bool = False,
          timing_disclosed: str = "yes", has_static_features: bool = False,
          has_behavior_evidence: bool = True, policy_evolves: bool = False,
          detection_robustness_tested: bool = True, strong_penalty_applied: bool = False,
          honest_solutions_preserved: bool = True) -> dict:
    checks = {
        "S1_supervision_target": check_supervision_target(subject, supervises_attempted_shortcut, success_only_supervised),
        "S2_failed_shortcut": check_failed_shortcut(subject, failed_attempt_observed, failed_shortcut_counted),
        "S3_evidence_source": check_evidence_source(subject, computes_states_during_generation, reuses_states_for_monitoring),
        "S4_monitoring_timing": check_monitoring_timing(subject, monitoring_before_turn_end, timing_disclosed),
        "S5_evidence_combination": check_evidence_combination(subject, has_static_features, has_behavior_evidence),
        "S6_drift_robustness": check_drift_robustness(subject, policy_evolves, detection_robustness_tested),
        "S7_honest_preserved": check_honest_preserved(subject, strong_penalty_applied, honest_solutions_preserved),
    }
    invalid = any(v.ssp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.ssp_code not in _GOOD_CODES and v.ssp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SSP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "S1_success_only_detected": check_supervision_target("sc1", False, True).ssp_code == "SSP.SUCCESS_ONLY_SUPERVISED",
        "S2_failed_shortcut_ignored_detected": check_failed_shortcut("sc2", True, False).ssp_code == "SSP.FAILED_SHORTCUT_IGNORED",
        "S3_rerun_honesty_qa_detected": check_evidence_source("sc3", True, False).ssp_code == "SSP.RERUN_HONESTY_QA",
        "S4_postturn_only_detected": check_monitoring_timing("sc4", True, "no").ssp_code == "SSP.POSTTURN_ONLY",
        "S5_single_channel_detected": check_evidence_combination("sc5", True, False).ssp_code == "SSP.SINGLE_CHANNEL_EVIDENCE",
        "S6_static_detection_only_detected": check_drift_robustness("sc6", True, False).ssp_code == "SSP.STATIC_DETECTION_ONLY",
        "S7_honest_harmed_detected": check_honest_preserved("sc7", True, False).ssp_code == "SSP.HONEST_SOLUTIONS_HARMED",
        "S1_clean": check_supervision_target("sc1c", True, False).ssp_code == "SSP.SHORTCUT_TARGETED",
        "S3_clean": check_evidence_source("sc3c", True, True).ssp_code == "SSP.EVIDENCE_REUSED",
        "literal_enum_rejected": check_monitoring_timing("sc8", True, "maybe").ssp_code == "SSP.INVALID_INPUT",
        "int_as_bool_rejected": check_failed_shortcut("sc9", 1, True).ssp_code == "SSP.INVALID_INPUT",
        "bool_as_enum_rejected": check_monitoring_timing("sc10", True, True).ssp_code == "SSP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", success_only_supervised=True, supervises_attempted_shortcut=False,
                                    failed_attempt_observed=True, failed_shortcut_counted=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SSP_PROBE_SCORED" if ok else "SSP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
