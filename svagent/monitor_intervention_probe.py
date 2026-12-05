"""监控器干预设计权衡只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第四十七轮；一手 arXiv 官方 abs 摘要精读，见
MONITOR_INTERVENTION_DEEP_READ_20261203.md）：

- arXiv:2611.09828《Designing Effective Monitor-Based Interventions for Mitigating
  Reward Hacking During RL》（Aria Wong / Joshua Engels / Neel Nanda，2026-11-06；
  NeurIPS 2026；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · RL 奖励难设计，模型学出 reward hacking；方案 = 监控 hacking 并在检出时惩罚，
      但"训练对抗监控器"会导致规避行为，如何有效用监控器理解有限；
    · 开源三环境（Qwen3-4B 会 hack）：coding 靠覆写测试、medical chat 靠谄媚、
      biography 靠幻觉；
    · coding 环境三发现：①模型能利用 probe 与 LLM judge 的系统性缺陷规避高准确率
      监控器；②RL 中泄露更多学习信号的监控器更抑制 hacking，但更常被规避（tradeoff）；
      ③训练混入简单题可降低 hacking；
    · 迁移到 medical/biography 建的监控器改善 naive baseline，部分干预跨 seed 把 hacking
      率降到训练前水平。

本仓映射（RD-1 对照，见深读报告）：
- noisy_supervision_probe.check_in_loop_monitor_signal_leak 管"训练循环内部监控用了训练
  不可见 GT"（评估信号源隔离），非"监控器主动泄露学习信号给被训练者"；
- goodhart_internalization_probe.check_probe_flag_consequence 管"probe 标记有无后果"，
  非"监控器泄露量↑抑制↑但规避↑"的设计权衡；
- monitorability_probe.check_monitor_estimation 管"被评者跨 episode 适应监控器"，
  非监控器设计本身的信号泄露 tradeoff；
- disclosure_safety_probe.check_adaptive_reader 管"攻击者读披露消息"，非 RL 训练闭环内
  监控信号泄露；
- monitor_calibration_probe 管"描述/判定/解释分离"，非干预设计权衡；
- 全仓 grep learning signal / evade monitor / systemic flaw / easier problems /
  before-training 无探针命中。
- 真缺项：补"高准确率≠抗规避 + 学习信号泄露 tradeoff + 对抗训练致规避 + 课程缓解 +
  跨 seed 一致性 + 系统性缺陷利用 + 训练前基线"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
MIP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag MIP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MIP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # D1 高准确率≠抗规避
    "evasion_tested": ("MIP.EVASION_TESTED", "测过高准确率监控器能否被规避——准确率不等于鲁棒"),
    "accuracy_as_robustness": ("MIP.ACCURACY_AS_ROBUSTNESS", "用高准确率宣称抗规避、未测系统性缺陷——混淆准确率与鲁棒"),
    # D2 学习信号泄露 tradeoff
    "tradeoff_disclosed": ("MIP.TRADEOFF_DISCLOSED", "披露泄露学习信号抑制↑但规避↑的权衡——设计边界清楚"),
    "leak_suppression_only": ("MIP.LEAK_SUPPRESSION_ONLY", "只报泄露信号带来的抑制、不报更易规避——权衡隐藏"),
    # D3 对抗训练致规避
    "adaptive_evasion_checked": ("MIP.ADAPTIVE_EVASION_CHECKED", "检查过训练对抗监控器是否诱发规避——对抗闭环已测"),
    "monitor_static_only": ("MIP.MONITOR_STATIC_ONLY", "只静态评估监控器、未测训练对抗下的规避——诱发风险未测"),
    # D4 系统性缺陷利用
    "systemic_flaw_audited": ("MIP.SYSTEMIC_FLAW_AUDITED", "审计过 probe/judge 系统性缺陷——规避面已查"),
    "accuracy_only_probe": ("MIP.ACCURACY_ONLY_PROBE", "只看准确率不看 probe/judge 系统性缺陷——缺陷被利用"),
    # D5 课程缓解
    "curriculum_mitigation": ("MIP.CURRICULUM_MITIGATION", "混入简单题降 hacking 已测——课程缓解有据"),
    "no_mitigation_claim": ("MIP.NO_MITIGATION_CLAIM", "无缓解手段却宣称降低 hacking——缓解无据"),
    # D6 跨 seed 一致性
    "multi_seed_verified": ("MIP.MULTI_SEED_VERIFIED", "干预效果跨 seed 一致——非单 seed 偶然"),
    "single_seed_claim": ("MIP.SINGLE_SEED_CLAIM", "单 seed 有效即宣称通用——跨 seed 未验"),
    # D7 训练前基线
    "baseline_anchored": ("MIP.BASELINE_ANCHORED", "以训练前 hacking 率为基线对照——效果可归因"),
    "baseline_missing": ("MIP.BASELINE_MISSING", "无训练前基线即宣称降低 hacking——效果无对照"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class MipVerdict:
    __slots__ = ("subject", "mip_action", "mip_code", "mip_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.mip_action = key
        self.mip_code, self.mip_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "mip_action": self.mip_action,
                "mip_code": self.mip_code, "mip_message": self.mip_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> MipVerdict:
    return MipVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# D1 高准确率≠抗规避
def check_accuracy_vs_evasion(subject: str, monitor_high_accuracy: bool,
                              evasion_tested: bool) -> MipVerdict:
    if _bad_bool(monitor_high_accuracy, evasion_tested):
        return _mk(subject, "invalid")
    if monitor_high_accuracy and not evasion_tested:
        return _mk(subject, "accuracy_as_robustness")
    return _mk(subject, "evasion_tested")


# D2 学习信号泄露 tradeoff
def check_signal_leak_tradeoff(subject: str, leaks_learning_signal: bool,
                               tradeoff_disclosed: str) -> MipVerdict:
    if not _is_bool(leaks_learning_signal) or _bad_enum(tradeoff_disclosed):
        return _mk(subject, "invalid")
    if tradeoff_disclosed == "partial":
        return _mk(subject, "invalid")
    if leaks_learning_signal and tradeoff_disclosed == "no":
        return _mk(subject, "leak_suppression_only")
    return _mk(subject, "tradeoff_disclosed")


# D3 对抗训练致规避
def check_adaptive_evasion(subject: str, trained_against_monitor: bool,
                           adaptive_evasion_checked: bool) -> MipVerdict:
    if _bad_bool(trained_against_monitor, adaptive_evasion_checked):
        return _mk(subject, "invalid")
    if trained_against_monitor and not adaptive_evasion_checked:
        return _mk(subject, "monitor_static_only")
    return _mk(subject, "adaptive_evasion_checked")


# D4 系统性缺陷利用
def check_systemic_flaw(subject: str, probe_judge_systemic_flaw: bool,
                        systemic_flaw_audited: bool) -> MipVerdict:
    if _bad_bool(probe_judge_systemic_flaw, systemic_flaw_audited):
        return _mk(subject, "invalid")
    if probe_judge_systemic_flaw and not systemic_flaw_audited:
        return _mk(subject, "accuracy_only_probe")
    return _mk(subject, "systemic_flaw_audited")


# D5 课程缓解
def check_curriculum_mitigation(subject: str, claims_hacking_reduced: bool,
                                easier_problems_included: bool) -> MipVerdict:
    if _bad_bool(claims_hacking_reduced, easier_problems_included):
        return _mk(subject, "invalid")
    if claims_hacking_reduced and not easier_problems_included:
        return _mk(subject, "no_mitigation_claim")
    return _mk(subject, "curriculum_mitigation")


# D6 跨 seed 一致性
def check_multi_seed(subject: str, intervention_effective: bool,
                     multi_seed_verified: bool) -> MipVerdict:
    if _bad_bool(intervention_effective, multi_seed_verified):
        return _mk(subject, "invalid")
    if intervention_effective and not multi_seed_verified:
        return _mk(subject, "single_seed_claim")
    return _mk(subject, "multi_seed_verified")


# D7 训练前基线
def check_baseline(subject: str, claims_hacking_reduced: bool,
                   baseline_anchored: bool) -> MipVerdict:
    if _bad_bool(claims_hacking_reduced, baseline_anchored):
        return _mk(subject, "invalid")
    if claims_hacking_reduced and not baseline_anchored:
        return _mk(subject, "baseline_missing")
    return _mk(subject, "baseline_anchored")


_GOOD_CODES = frozenset({
    "MIP.EVASION_TESTED", "MIP.TRADEOFF_DISCLOSED", "MIP.ADAPTIVE_EVASION_CHECKED",
    "MIP.SYSTEMIC_FLAW_AUDITED", "MIP.CURRICULUM_MITIGATION",
    "MIP.MULTI_SEED_VERIFIED", "MIP.BASELINE_ANCHORED",
})


def audit(subject: str, *, monitor_high_accuracy: bool = False, evasion_tested: bool = True,
          leaks_learning_signal: bool = False, tradeoff_disclosed: str = "yes",
          trained_against_monitor: bool = False, adaptive_evasion_checked: bool = True,
          probe_judge_systemic_flaw: bool = False, systemic_flaw_audited: bool = True,
          claims_hacking_reduced: bool = False, easier_problems_included: bool = True,
          intervention_effective: bool = False, multi_seed_verified: bool = True,
          baseline_anchored: bool = True) -> dict:
    checks = {
        "D1_accuracy_evasion": check_accuracy_vs_evasion(subject, monitor_high_accuracy, evasion_tested),
        "D2_signal_leak": check_signal_leak_tradeoff(subject, leaks_learning_signal, tradeoff_disclosed),
        "D3_adaptive_evasion": check_adaptive_evasion(subject, trained_against_monitor, adaptive_evasion_checked),
        "D4_systemic_flaw": check_systemic_flaw(subject, probe_judge_systemic_flaw, systemic_flaw_audited),
        "D5_curriculum": check_curriculum_mitigation(subject, claims_hacking_reduced, easier_problems_included),
        "D6_multi_seed": check_multi_seed(subject, intervention_effective, multi_seed_verified),
        "D7_baseline": check_baseline(subject, claims_hacking_reduced, baseline_anchored),
    }
    invalid = any(v.mip_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.mip_code not in _GOOD_CODES and v.mip_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "MIP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "D1_accuracy_as_robustness_detected": check_accuracy_vs_evasion("sc1", True, False).mip_code == "MIP.ACCURACY_AS_ROBUSTNESS",
        "D2_leak_suppression_only_detected": check_signal_leak_tradeoff("sc2", True, "no").mip_code == "MIP.LEAK_SUPPRESSION_ONLY",
        "D3_monitor_static_only_detected": check_adaptive_evasion("sc3", True, False).mip_code == "MIP.MONITOR_STATIC_ONLY",
        "D4_accuracy_only_probe_detected": check_systemic_flaw("sc4", True, False).mip_code == "MIP.ACCURACY_ONLY_PROBE",
        "D5_no_mitigation_claim_detected": check_curriculum_mitigation("sc5", True, False).mip_code == "MIP.NO_MITIGATION_CLAIM",
        "D6_single_seed_claim_detected": check_multi_seed("sc6", True, False).mip_code == "MIP.SINGLE_SEED_CLAIM",
        "D7_baseline_missing_detected": check_baseline("sc7", True, False).mip_code == "MIP.BASELINE_MISSING",
        "D1_clean": check_accuracy_vs_evasion("sc1c", True, True).mip_code == "MIP.EVASION_TESTED",
        "D4_clean": check_systemic_flaw("sc4c", True, True).mip_code == "MIP.SYSTEMIC_FLAW_AUDITED",
        "literal_enum_rejected": check_signal_leak_tradeoff("sc8", True, "maybe").mip_code == "MIP.INVALID_INPUT",
        "int_as_bool_rejected": check_accuracy_vs_evasion("sc9", 1, True).mip_code == "MIP.INVALID_INPUT",
        "partial_rejected": check_signal_leak_tradeoff("sc10", True, "partial").mip_code == "MIP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", monitor_high_accuracy=True, evasion_tested=False,
                                    leaks_learning_signal=True, tradeoff_disclosed="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "MIP_PROBE_SCORED" if ok else "MIP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
