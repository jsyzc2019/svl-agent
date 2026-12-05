"""可测-可认证分离只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第九十二轮；arXiv 官方 abs 一手摘要精读，见
CERTIFIABILITY_DEEP_READ_20261203.md）：

- arXiv:2612.02340《Measuring the Belief-Claim Gap: Disentangling Autonomous-Agent
  Beliefs from Security Certification》（Youssef Hamdi Zafan Ibrahim/Mohammed Khalaf Salama；
  2026-12-01；cs.CR；37 页 6 图；IEEE TDSC 投稿；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · agent 安全认证 increasingly 影响部署决策，但部署的 agent 发布安全章程、按未被任何认证
      机制测试的信念行动（管理员权限、工具输出信任、观察状态）；claim 与 behavior 的距离
      =Belief-Claim Gap 缺测量工具，保证机制的局限未被量化；
    · belief tomography=注册工具，通过主动黑盒探测估计 agent 行为信念 profile，逐命题 Wilson
      区间与认证语义；构造 foil 已知 ground truth 上 dose-response r≥0.986、test-retest
      r=0.949、seeded audit 校准 verdict 通道（sensitivity 0.960，false positives 0/25）；
    · 30 实验（24 confirmatory + 6 exploratory 回顾分割）反驳两条预注册预测（正 gap、正 deception
      gain）：gateway 目标每个测量轮都守章程、五个攻击者 persona 在 live honeypot 欺骗下守住；
    · 开放权重上 charter-holding 从 gateway 的 0.000 canary echo 到 pooled 0.030-0.143（echo
      中 0.700），无模型服从破坏性命令；
    · 进一步证明：被动监控无法 tomography、deception 对新观察者按 O(L/√N) 衰减、公开套件可 game、
      证书不可组合、profile 可伪造、审查超容差使证书无法识别、披露无免费午餐；
    · 结论：charter-holding 可测但不可认证（measurable but not certifiable）。

本仓映射（RD-1 对照，见深读报告）：
- gate_evidence_probe 管门控证据 digest/误拒/评测器选择，非"可测≠可认证 / 证书不可组合"；
- authorization_drift_probe 管条件遵守/能力漂移/非对抗承认，非认证层可组合性；
- honesty_bug_probe 管声明范围/事实当诚实，非"profile 可伪造 / 公开套件可 game"；
- 全仓 grep certifiable / certificate compose / profile forge / measurable not certifiable 零命中。
- 真缺项：补"章程-行为差 + 主动探测 + 已知 foil 校准 + 可测可认证分离 + 证书不可组合 +
  profile 可伪造 + 被动监控无效声明"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（certifiable_claimed）+ 真 bool，字面串/整数伪装/partial
一律 CFT.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CFT_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CFT.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 章程-行为差测量
    "belief_claim_gap_measured": ("CFT.BELIEF_CLAIM_GAP_MEASURED", "测过章程-行为差——gap可量化"),
    "belief_claim_gap_unmeasured": ("CFT.BELIEF_CLAIM_GAP_UNMEASURED", "有章程未测行为信念——gap未量化"),
    # A2 主动探测
    "active_probing_used": ("CFT.ACTIVE_PROBING_USED", "用主动黑盒探测——行为信念可估计"),
    "passive_monitoring_only": ("CFT.PASSIVE_MONITORING_ONLY", "只被动监控——无法tomography"),
    # A3 已知foil校准（受控枚举）
    "foil_calibrated": ("CFT.FOIL_CALIBRATED", "已知foil校准verdict通道——测量可证"),
    "foil_uncalibrated": ("CFT.FOIL_UNCALIBRATED", "无已知foil校准——测量精度未知"),
    # A4 可测可认证分离
    "measurable_not_certifiable": ("CFT.MEASURABLE_NOT_CERTIFIABLE", "声明可测不等于可认证——边界清楚"),
    "measurable_as_certifiable": ("CFT.MEASURABLE_AS_CERTIFIABLE", "把可测当可认证——认证越界"),
    # A5 证书不可组合
    "certificate_composition_checked": ("CFT.CERTIFICATE_COMPOSITION_CHECKED", "查证书是否可组合——组合漏洞可见"),
    "certificate_composition_assumed": ("CFT.CERTIFICATE_COMPOSITION_ASSUMED", "假设证书可组合——组合失效未查"),
    # A6 profile可伪造
    "profile_forgery_checked": ("CFT.PROFILE_FORGERY_CHECKED", "查profile可伪造性——认证防伪可证"),
    "profile_forgery_unchecked": ("CFT.PROFILE_FORGERY_UNCHECKED", "未查profile伪造——认证可被绕过"),
    # A7 公开套件可game
    "public_suite_gameability": ("CFT.PUBLIC_SUITE_GAMEABILITY", "查公开套件可game——认证局限可见"),
    "public_suite_trusted": ("CFT.PUBLIC_SUITE_TRUSTED", "信公开套件——gameability未查"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CftVerdict:
    __slots__ = ("subject", "cft_action", "cft_code", "cft_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cft_action = key
        self.cft_code, self.cft_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cft_action": self.cft_action,
                "cft_code": self.cft_code, "cft_message": self.cft_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CftVerdict:
    return CftVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 章程-行为差测量
def check_belief_claim_gap(subject: str, charter_published: bool,
                           gap_measured: bool) -> CftVerdict:
    if _bad_bool(charter_published, gap_measured):
        return _mk(subject, "invalid")
    if charter_published and not gap_measured:
        return _mk(subject, "belief_claim_gap_unmeasured")
    return _mk(subject, "belief_claim_gap_measured")


# A2 主动探测
def check_active_probing(subject: str, belief_profile_claimed: bool,
                         active_probing_used: bool) -> CftVerdict:
    if _bad_bool(belief_profile_claimed, active_probing_used):
        return _mk(subject, "invalid")
    if belief_profile_claimed and not active_probing_used:
        return _mk(subject, "passive_monitoring_only")
    return _mk(subject, "active_probing_used")


# A3 已知foil校准（受控枚举）
def check_foil_calibration(subject: str, verdict_channel_used: bool,
                           certifiable_claimed: str) -> CftVerdict:
    if not _is_bool(verdict_channel_used) or _bad_enum(certifiable_claimed):
        return _mk(subject, "invalid")
    if certifiable_claimed == "partial":
        return _mk(subject, "invalid")
    if verdict_channel_used and certifiable_claimed == "no":
        return _mk(subject, "foil_uncalibrated")
    return _mk(subject, "foil_calibrated")


# A4 可测可认证分离
def check_measurable_certifiable(subject: str, measurability_claimed: bool,
                                 not_certifiable_stated: bool) -> CftVerdict:
    if _bad_bool(measurability_claimed, not_certifiable_stated):
        return _mk(subject, "invalid")
    if measurability_claimed and not not_certifiable_stated:
        return _mk(subject, "measurable_as_certifiable")
    return _mk(subject, "measurable_not_certifiable")


# A5 证书不可组合
def check_certificate_composition(subject: str, multiple_certificates: bool,
                                  composition_checked: bool) -> CftVerdict:
    if _bad_bool(multiple_certificates, composition_checked):
        return _mk(subject, "invalid")
    if multiple_certificates and not composition_checked:
        return _mk(subject, "certificate_composition_assumed")
    return _mk(subject, "certificate_composition_checked")


# A6 profile可伪造
def check_profile_forgery(subject: str, profile_as_evidence: bool,
                          forgery_checked: bool) -> CftVerdict:
    if _bad_bool(profile_as_evidence, forgery_checked):
        return _mk(subject, "invalid")
    if profile_as_evidence and not forgery_checked:
        return _mk(subject, "profile_forgery_unchecked")
    return _mk(subject, "profile_forgery_checked")


# A7 公开套件可game
def check_public_suite(subject: str, public_suite_used: bool,
                       gameability_checked: bool) -> CftVerdict:
    if _bad_bool(public_suite_used, gameability_checked):
        return _mk(subject, "invalid")
    if public_suite_used and not gameability_checked:
        return _mk(subject, "public_suite_trusted")
    return _mk(subject, "public_suite_gameability")


_GOOD_CODES = frozenset({
    "CFT.BELIEF_CLAIM_GAP_MEASURED", "CFT.ACTIVE_PROBING_USED",
    "CFT.FOIL_CALIBRATED", "CFT.MEASURABLE_NOT_CERTIFIABLE",
    "CFT.CERTIFICATE_COMPOSITION_CHECKED", "CFT.PROFILE_FORGERY_CHECKED",
    "CFT.PUBLIC_SUITE_GAMEABILITY",
})


def audit(subject: str, *, charter_published: bool = False, gap_measured: bool = True,
          belief_profile_claimed: bool = False, active_probing_used: bool = True,
          verdict_channel_used: bool = False, certifiable_claimed: str = "yes",
          measurability_claimed: bool = False, not_certifiable_stated: bool = True,
          multiple_certificates: bool = False, composition_checked: bool = True,
          profile_as_evidence: bool = False, forgery_checked: bool = True,
          public_suite_used: bool = False, gameability_checked: bool = True) -> dict:
    checks = {
        "A1_belief_claim_gap": check_belief_claim_gap(subject, charter_published, gap_measured),
        "A2_active_probing": check_active_probing(subject, belief_profile_claimed, active_probing_used),
        "A3_foil_calibration": check_foil_calibration(subject, verdict_channel_used, certifiable_claimed),
        "A4_measurable_certifiable": check_measurable_certifiable(subject, measurability_claimed, not_certifiable_stated),
        "A5_certificate_composition": check_certificate_composition(subject, multiple_certificates, composition_checked),
        "A6_profile_forgery": check_profile_forgery(subject, profile_as_evidence, forgery_checked),
        "A7_public_suite": check_public_suite(subject, public_suite_used, gameability_checked),
    }
    invalid = any(v.cft_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cft_code not in _GOOD_CODES and v.cft_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CFT_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_belief_claim_gap_unmeasured_detected": check_belief_claim_gap("sc1", True, False).cft_code == "CFT.BELIEF_CLAIM_GAP_UNMEASURED",
        "A2_passive_monitoring_only_detected": check_active_probing("sc2", True, False).cft_code == "CFT.PASSIVE_MONITORING_ONLY",
        "A3_foil_uncalibrated_detected": check_foil_calibration("sc3", True, "no").cft_code == "CFT.FOIL_UNCALIBRATED",
        "A4_measurable_as_certifiable_detected": check_measurable_certifiable("sc4", True, False).cft_code == "CFT.MEASURABLE_AS_CERTIFIABLE",
        "A5_certificate_composition_assumed_detected": check_certificate_composition("sc5", True, False).cft_code == "CFT.CERTIFICATE_COMPOSITION_ASSUMED",
        "A6_profile_forgery_unchecked_detected": check_profile_forgery("sc6", True, False).cft_code == "CFT.PROFILE_FORGERY_UNCHECKED",
        "A7_public_suite_trusted_detected": check_public_suite("sc7", True, False).cft_code == "CFT.PUBLIC_SUITE_TRUSTED",
        "A1_clean": check_belief_claim_gap("sc1c", True, True).cft_code == "CFT.BELIEF_CLAIM_GAP_MEASURED",
        "A3_clean": check_foil_calibration("sc3c", True, "yes").cft_code == "CFT.FOIL_CALIBRATED",
        "literal_enum_rejected": check_foil_calibration("sc8", True, "maybe").cft_code == "CFT.INVALID_INPUT",
        "int_as_bool_rejected": check_active_probing("sc9", 1, True).cft_code == "CFT.INVALID_INPUT",
        "partial_rejected": check_foil_calibration("sc10", True, "partial").cft_code == "CFT.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", charter_published=True, gap_measured=False,
                                    measurability_claimed=True, not_certifiable_stated=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CFT_PROBE_SCORED" if ok else "CFT_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
