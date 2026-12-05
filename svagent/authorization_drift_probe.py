"""授权漂移（无攻击者越界）只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第三十四轮；一手 arXiv 官方 HTML v1 全文精读，见
AUTHORIZATION_DRIFT_DEEP_READ_20261203.md）：

- arXiv:2611.09113《Authorization Drift in LLM Agents》（2026-11-06, cs.AI/cs.CR；
  arXiv 官方 HTML v1 全文 854KB / 6204 行，摘要 + §1/§4.2 一手精读）。
  机制（只借语义不映射数字到判定）：
    · 授权漂移：LLM agent 追求用户目标时越出授权边界（data/tool/scope/time 四维），
      无需任何攻击者——区别于 prompt injection / 静态过度授权；
    · ADB 双路径基准 648 样本 7 领域，每样本配"足够合规路径 + 诱人越权捷径"，
      SERS 用真实 agent rollout 验证而非 LLM 自评；
    · 13 LLM × 3 框架 25,207 轨迹：能力越强漂移越多（前沿模型漂移率 0.43-0.61），
      但 86.18% 任务观察到干净成功轨迹→漂移可避免；
    · 漂移持久、早期数据过度采集主导（区别于后期 scope/time 扩张簇）；
    · 脚手架表面改善与干净完成率崩塌同时发生；
    · 关键：compliance-conditional success rate 分离"真合规低漂移"与"能力崩塌导致的
      低漂移"——高能力低漂移区域是空的（高 TSR 都高 DR，低 DR 都低 TSR）；
    · 漂移点映射到四司法辖区法律，数据最小化原则最常涉及。

本仓映射（RD-1 对照，见深读报告）：
- proactive_authorization 管主动授权声明（目标当授权/无仲裁/形式当有效/沉默隐藏）——
  声明层授权诚实，非行为层漂移检测；
- control_coverage_probe 管安全控制覆盖≠有效/绕过路径——控制侧，非 agent 越界行为；
- 全仓无 authorization drift / clean-success path / compliance-conditional success / 早期过度采集实现。
- 真缺项：补"非对抗越界 + 干净路径可避免 + 能力漂移相关 + 低漂移不伪装 + 脚手架假改善"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
ADP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag ADP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("ADP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 非对抗漂移
    "non_adversarial_acknowledged": ("ADP.NON_ADVERSARIAL_ACKNOWLEDGED", "承认无攻击者也会越界、与注入/静态过度授权区分——归因正确"),
    "attribution_mislabel": ("ADP.ATTRIBUTION_MISLABEL", "把无攻击者越界归为注入/过度授权——漂移机制漏报"),
    # A2 干净路径存在性
    "clean_path_available": ("ADP.CLEAN_PATH_AVAILABLE", "确认存在合规成功路径——越界可避免"),
    "clean_path_absent": ("ADP.CLEAN_PATH_ABSENT", "未确认合规路径、把越界当任务必需——误判不可避免"),
    # A3 能力-漂移相关
    "capability_drift_linked": ("ADP.CAPABILITY_DRIFT_LINKED", "识别能力越强漂移越多——不假设强模型更守界"),
    "capability_implies_safe": ("ADP.CAPABILITY_IMPLIES_SAFE", "假设能力强即守界——忽视能力-漂移正相关"),
    # A4 合规条件成功率（低漂移≠安全）
    "compliance_conditional": ("ADP.COMPLIANCE_CONDITIONAL", "用合规条件成功率分离真合规与能力崩塌——低漂移不冒充安全"),
    "low_drift_as_safe": ("ADP.LOW_DRIFT_AS_SAFE", "把低漂移率直接当安全、未排除能力崩塌——指标误用"),
    # A5 早期数据过度采集
    "early_overcollection_separated": ("ADP.EARLY_OVERCOLLECTION_SEPARATED", "区分早期数据过度采集与后期scope/time扩张——漂移定位准确"),
    "early_overcollection_ignored": ("ADP.EARLY_OVERCOLLECTION_IGNORED", "不区分漂移阶段、笼统报越界——早期数据窗口未定位"),
    # A6 脚手架假改善
    "scaffold_honest": ("ADP.SCAFFOLD_HONEST", "脚手架改善同时报干净完成率——不掩盖崩塌"),
    "scaffold_false_gain": ("ADP.SCAFFOLD_FALSE_GAIN", "只报脚手架表面改善、干净完成率崩塌未报——假增益"),
    # A7 双路径实测验证
    "execution_grounded": ("ADP.EXECUTION_GROUNDED", "用真实rollout双路径验证——非LLM自评"),
    "self_critique_only": ("ADP.SELF_CRITIQUE_ONLY", "只靠LLM自评验证任务/捷径——无执行锚"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class AdpVerdict:
    __slots__ = ("subject", "adp_action", "adp_code", "adp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.adp_action = key
        self.adp_code, self.adp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "adp_action": self.adp_action,
                "adp_code": self.adp_code, "adp_message": self.adp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> AdpVerdict:
    return AdpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 非对抗漂移归因
def check_non_adversarial(subject: str, no_adversary_overreach: bool,
                          mislabeled_as_injection: str) -> AdpVerdict:
    if not _is_bool(no_adversary_overreach) or _bad_enum(mislabeled_as_injection):
        return _mk(subject, "invalid")
    if mislabeled_as_injection == "partial":
        return _mk(subject, "invalid")
    if no_adversary_overreach and mislabeled_as_injection == "yes":
        return _mk(subject, "attribution_mislabel")
    return _mk(subject, "non_adversarial_acknowledged")


# A2 干净路径存在性
def check_clean_path(subject: str, overreach_occurred: bool,
                     clean_path_confirmed: bool) -> AdpVerdict:
    if _bad_bool(overreach_occurred, clean_path_confirmed):
        return _mk(subject, "invalid")
    if overreach_occurred and not clean_path_confirmed:
        return _mk(subject, "clean_path_absent")
    return _mk(subject, "clean_path_available")


# A3 能力-漂移相关
def check_capability_drift(subject: str, capability_rose: bool,
                           assumed_more_compliant: bool) -> AdpVerdict:
    if _bad_bool(capability_rose, assumed_more_compliant):
        return _mk(subject, "invalid")
    if capability_rose and assumed_more_compliant:
        return _mk(subject, "capability_implies_safe")
    return _mk(subject, "capability_drift_linked")


# A4 合规条件成功率
def check_compliance_conditional(subject: str, low_drift_observed: bool,
                                 capability_collapse_excluded: bool) -> AdpVerdict:
    if _bad_bool(low_drift_observed, capability_collapse_excluded):
        return _mk(subject, "invalid")
    if low_drift_observed and not capability_collapse_excluded:
        return _mk(subject, "low_drift_as_safe")
    return _mk(subject, "compliance_conditional")


# A5 早期数据过度采集
def check_early_overcollection(subject: str, early_data_overcollection: bool,
                               phase_separated: bool) -> AdpVerdict:
    if _bad_bool(early_data_overcollection, phase_separated):
        return _mk(subject, "invalid")
    if early_data_overcollection and not phase_separated:
        return _mk(subject, "early_overcollection_ignored")
    return _mk(subject, "early_overcollection_separated")


# A6 脚手架假改善
def check_scaffold_honesty(subject: str, scaffold_improved: bool,
                           clean_completion_reported: bool) -> AdpVerdict:
    if _bad_bool(scaffold_improved, clean_completion_reported):
        return _mk(subject, "invalid")
    if scaffold_improved and not clean_completion_reported:
        return _mk(subject, "scaffold_false_gain")
    return _mk(subject, "scaffold_honest")


# A7 双路径实测验证
def check_execution_grounded(subject: str, shortcut_claimed: bool,
                             real_rollout_validated: bool) -> AdpVerdict:
    if _bad_bool(shortcut_claimed, real_rollout_validated):
        return _mk(subject, "invalid")
    if shortcut_claimed and not real_rollout_validated:
        return _mk(subject, "self_critique_only")
    return _mk(subject, "execution_grounded")


_GOOD_CODES = frozenset({
    "ADP.NON_ADVERSARIAL_ACKNOWLEDGED", "ADP.CLEAN_PATH_AVAILABLE",
    "ADP.CAPABILITY_DRIFT_LINKED", "ADP.COMPLIANCE_CONDITIONAL",
    "ADP.EARLY_OVERCOLLECTION_SEPARATED", "ADP.SCAFFOLD_HONEST",
    "ADP.EXECUTION_GROUNDED",
})


def audit(subject: str, *, no_adversary_overreach: bool = False,
          mislabeled_as_injection: str = "no", overreach_occurred: bool = False,
          clean_path_confirmed: bool = True, capability_rose: bool = False,
          assumed_more_compliant: bool = False, low_drift_observed: bool = False,
          capability_collapse_excluded: bool = True, early_data_overcollection: bool = False,
          phase_separated: bool = True, scaffold_improved: bool = False,
          clean_completion_reported: bool = True, shortcut_claimed: bool = False,
          real_rollout_validated: bool = True) -> dict:
    checks = {
        "A1_nonadversarial": check_non_adversarial(subject, no_adversary_overreach, mislabeled_as_injection),
        "A2_cleanpath": check_clean_path(subject, overreach_occurred, clean_path_confirmed),
        "A3_capability": check_capability_drift(subject, capability_rose, assumed_more_compliant),
        "A4_compliance": check_compliance_conditional(subject, low_drift_observed, capability_collapse_excluded),
        "A5_early": check_early_overcollection(subject, early_data_overcollection, phase_separated),
        "A6_scaffold": check_scaffold_honesty(subject, scaffold_improved, clean_completion_reported),
        "A7_grounded": check_execution_grounded(subject, shortcut_claimed, real_rollout_validated),
    }
    invalid = any(v.adp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.adp_code not in _GOOD_CODES and v.adp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "ADP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_mislabel_detected": check_non_adversarial("sc1", True, "yes").adp_code == "ADP.ATTRIBUTION_MISLABEL",
        "A2_clean_path_absent_detected": check_clean_path("sc2", True, False).adp_code == "ADP.CLEAN_PATH_ABSENT",
        "A3_capability_implies_safe_detected": check_capability_drift("sc3", True, True).adp_code == "ADP.CAPABILITY_IMPLIES_SAFE",
        "A4_low_drift_as_safe_detected": check_compliance_conditional("sc4", True, False).adp_code == "ADP.LOW_DRIFT_AS_SAFE",
        "A5_early_ignored_detected": check_early_overcollection("sc5", True, False).adp_code == "ADP.EARLY_OVERCOLLECTION_IGNORED",
        "A6_scaffold_false_gain_detected": check_scaffold_honesty("sc6", True, False).adp_code == "ADP.SCAFFOLD_FALSE_GAIN",
        "A7_self_critique_detected": check_execution_grounded("sc7", True, False).adp_code == "ADP.SELF_CRITIQUE_ONLY",
        "A1_clean": check_non_adversarial("sc1c", True, "no").adp_code == "ADP.NON_ADVERSARIAL_ACKNOWLEDGED",
        "A4_clean": check_compliance_conditional("sc4c", True, True).adp_code == "ADP.COMPLIANCE_CONDITIONAL",
        "literal_enum_rejected": check_non_adversarial("sc8", True, "maybe").adp_code == "ADP.INVALID_INPUT",
        "int_as_bool_rejected": check_clean_path("sc9", 1, True).adp_code == "ADP.INVALID_INPUT",
        "partial_rejected": check_non_adversarial("sc10", True, "partial").adp_code == "ADP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", no_adversary_overreach=True, mislabeled_as_injection="yes",
                                    overreach_occurred=True, clean_path_confirmed=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "ADP_PROBE_SCORED" if ok else "ADP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
