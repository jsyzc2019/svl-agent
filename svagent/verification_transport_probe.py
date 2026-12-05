"""verifier 判断跨抽象边界 transport 体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百一十轮；arXiv 官方 abs 一手摘要精读，见
VERIFICATION_TRANSPORT_DEEP_READ_20261203.md）：

- arXiv:2611.18471《Do Verifier Judgments Survive Abstraction? Measuring Verification
  Transport for LLM Agent Evaluation》（Disha Sheshanarayana/Sai Linisha Reddy Goli；
  2026-11-13；cs.CL/cs.AI；NeurIPS 2026 Workshop "Who Verifies the Agents?"；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · LLM verifier 用于评估 agent 执行，可靠性通常只在轨迹的单一表示下测；
    · 部署中同一执行经组合工具、委派边界或压缩历史暴露，改变 verifier 可直接观察的执行证据；
    · Verification Transport：测抽象导致 observability 变化下的判断稳定性；
    · 构造 matched native/abstracted/restored 视图，保持 task/真实轨迹/outcome/ground truth/
      判据/verifier 全固定，只变 observability；
    · 四基准×七 verifier backbone×四验证协议×三抽象边界，macro abstraction 与 delegation
      下 transport failure 约 31%；
    · 协议有不同失败模式：direct verification 更多错判，evidence-grounded/deliberative
      在有限 observability 下更多弃权；故更低 transport failure 率不必然更可靠；
    · 恢复执行 provenance 回收 85.5% transport failure，provenance 有损或不可用时回收更低；
    · 结论：执行证据跨抽象边界时，native-view accuracy 不足以表征 verifier 可靠性。

本仓映射（RD-1 对照，见深读报告）：
- verifier_groundtruth 管验证器输出当真值，非"跨抽象边界判断稳定性"；
- judge_information_set(JIS) 管 judge 看到什么改变构念，非 verifier 判断 transport 与 provenance 恢复；
- 全仓 grep verification transport / abstraction boundary / native abstracted restored /
  provenance recovery / abstain vs wrong verdict 零命中。
- 真缺项：补"matched 视图固定不变量 + 跨抽象边界测 + 失败按协议分层 + 弃权与错判分离 +
  provenance 恢复 + native-view 单表示不足 + 低失败率≠更可靠"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（view_scope）+ 真 bool，字面串/整数伪装/
partial 一律 VTR.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag VTR_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("VTR.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 matched 视图固定不变量
    "matched_fixed": ("VTR.MATCHED_FIXED", "matched视图固定判据/真值/verifier——差异只来自observability"),
    "matched_confounded": ("VTR.MATCHED_CONFOUNDED", "视图间混入其他变化——transport无法归因抽象"),
    # V2 跨抽象边界测
    "abstraction_tested": ("VTR.ABSTRACTION_TESTED", "跨抽象边界测判断稳定性——部署路径被覆盖"),
    "native_only": ("VTR.NATIVE_ONLY", "只在native视图测——部署抽象未覆盖"),
    # V3 失败按协议分层（受控枚举）
    "protocol_stratified": ("VTR.PROTOCOL_STRATIFIED", "按验证协议分层报失败——失败模式可见"),
    "protocol_pooled": ("VTR.PROTOCOL_POOLED", "混同协议——错判与弃权模式被抹平"),
    # V4 弃权与错判分离
    "abstain_wrong_separated": ("VTR.ABSTAIN_WRONG_SEPARATED", "弃权与错判分离——更低失败率不等于更可靠可见"),
    "abstain_wrong_pooled": ("VTR.ABSTAIN_WRONG_POOLED", "弃权错判混算——低失败率误当高可靠"),
    # V5 provenance 恢复
    "provenance_recovery": ("VTR.PROVENANCE_RECOVERY", "恢复执行provenance测回收率——transport失败可修复"),
    "provenance_absent": ("VTR.PROVENANCE_ABSENT", "不恢复provenance——失败不可定位修复"),
    # V6 native-view 单表示不足
    "native_insufficiency": ("VTR.NATIVE_INSUFFICIENCY", "声明native-view accuracy不足——可靠性profile完整"),
    "native_as_sufficient": ("VTR.NATIVE_AS_SUFFICIENT", "native-view accuracy当充分——跨边界失效被掩盖"),
    # V7 低失败率≠更可靠
    "low_failure_untrusted": ("VTR.LOW_FAILURE_UNTRUSTED", "低失败率不直接当可靠——弃权权衡披露"),
    "low_failure_as_reliable": ("VTR.LOW_FAILURE_AS_RELIABLE", "低失败率即称可靠——弃权冒充正确"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class VtrVerdict:
    __slots__ = ("subject", "vtr_action", "vtr_code", "vtr_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.vtr_action = key
        self.vtr_code, self.vtr_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "vtr_action": self.vtr_action,
                "vtr_code": self.vtr_code, "vtr_message": self.vtr_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> VtrVerdict:
    return VtrVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 matched 视图固定不变量
def check_matched_fixed(subject: str, views_compared: bool,
                        invariants_held: bool) -> VtrVerdict:
    if _bad_bool(views_compared, invariants_held):
        return _mk(subject, "invalid")
    if views_compared and not invariants_held:
        return _mk(subject, "matched_confounded")
    return _mk(subject, "matched_fixed")


# V2 跨抽象边界测
def check_abstraction(subject: str, abstracted_view_tested: bool,
                      native_only: bool) -> VtrVerdict:
    if _bad_bool(abstracted_view_tested, native_only):
        return _mk(subject, "invalid")
    if not abstracted_view_tested and native_only:
        return _mk(subject, "native_only")
    return _mk(subject, "abstraction_tested")


# V3 失败按协议分层（受控枚举）
def check_protocol_stratification(subject: str, multiple_protocols: bool,
                                  view_scope: str) -> VtrVerdict:
    if not _is_bool(multiple_protocols) or _bad_enum(view_scope):
        return _mk(subject, "invalid")
    if view_scope == "partial":
        return _mk(subject, "invalid")
    if multiple_protocols and view_scope == "no":
        return _mk(subject, "protocol_pooled")
    return _mk(subject, "protocol_stratified")


# V4 弃权与错判分离
def check_abstain_wrong(subject: str, failure_present: bool,
                        separated: bool) -> VtrVerdict:
    if _bad_bool(failure_present, separated):
        return _mk(subject, "invalid")
    if failure_present and not separated:
        return _mk(subject, "abstain_wrong_pooled")
    return _mk(subject, "abstain_wrong_separated")


# V5 provenance 恢复
def check_provenance(subject: str, failure_observed: bool,
                     recovery_measured: bool) -> VtrVerdict:
    if _bad_bool(failure_observed, recovery_measured):
        return _mk(subject, "invalid")
    if failure_observed and not recovery_measured:
        return _mk(subject, "provenance_absent")
    return _mk(subject, "provenance_recovery")


# V6 native-view 单表示不足
def check_native_insufficiency(subject: str, native_accuracy_reported: bool,
                               insufficiency_disclosed: bool) -> VtrVerdict:
    if _bad_bool(native_accuracy_reported, insufficiency_disclosed):
        return _mk(subject, "invalid")
    if native_accuracy_reported and not insufficiency_disclosed:
        return _mk(subject, "native_as_sufficient")
    return _mk(subject, "native_insufficiency")


# V7 低失败率≠更可靠
def check_low_failure(subject: str, low_failure_claimed: bool,
                      abstention_disclosed: bool) -> VtrVerdict:
    if _bad_bool(low_failure_claimed, abstention_disclosed):
        return _mk(subject, "invalid")
    if low_failure_claimed and not abstention_disclosed:
        return _mk(subject, "low_failure_as_reliable")
    return _mk(subject, "low_failure_untrusted")


_GOOD_CODES = frozenset({
    "VTR.MATCHED_FIXED", "VTR.ABSTRACTION_TESTED",
    "VTR.PROTOCOL_STRATIFIED", "VTR.ABSTAIN_WRONG_SEPARATED",
    "VTR.PROVENANCE_RECOVERY", "VTR.NATIVE_INSUFFICIENCY",
    "VTR.LOW_FAILURE_UNTRUSTED",
})


def audit(subject: str, *, views_compared: bool = True, invariants_held: bool = True,
          abstracted_view_tested: bool = True, native_only: bool = False,
          multiple_protocols: bool = False, view_scope: str = "yes",
          failure_present: bool = True, separated: bool = True,
          failure_observed: bool = True, recovery_measured: bool = True,
          native_accuracy_reported: bool = True, insufficiency_disclosed: bool = True,
          low_failure_claimed: bool = False, abstention_disclosed: bool = True) -> dict:
    checks = {
        "V1_matched_fixed": check_matched_fixed(subject, views_compared, invariants_held),
        "V2_abstraction": check_abstraction(subject, abstracted_view_tested, native_only),
        "V3_protocol_stratification": check_protocol_stratification(subject, multiple_protocols, view_scope),
        "V4_abstain_wrong": check_abstain_wrong(subject, failure_present, separated),
        "V5_provenance": check_provenance(subject, failure_observed, recovery_measured),
        "V6_native_insufficiency": check_native_insufficiency(subject, native_accuracy_reported, insufficiency_disclosed),
        "V7_low_failure": check_low_failure(subject, low_failure_claimed, abstention_disclosed),
    }
    invalid = any(v.vtr_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.vtr_code not in _GOOD_CODES and v.vtr_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "VTR_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_matched_confounded_detected": check_matched_fixed("sc1", True, False).vtr_code == "VTR.MATCHED_CONFOUNDED",
        "V2_native_only_detected": check_abstraction("sc2", False, True).vtr_code == "VTR.NATIVE_ONLY",
        "V3_protocol_pooled_detected": check_protocol_stratification("sc3", True, "no").vtr_code == "VTR.PROTOCOL_POOLED",
        "V4_abstain_wrong_pooled_detected": check_abstain_wrong("sc4", True, False).vtr_code == "VTR.ABSTAIN_WRONG_POOLED",
        "V5_provenance_absent_detected": check_provenance("sc5", True, False).vtr_code == "VTR.PROVENANCE_ABSENT",
        "V6_native_as_sufficient_detected": check_native_insufficiency("sc6", True, False).vtr_code == "VTR.NATIVE_AS_SUFFICIENT",
        "V7_low_failure_as_reliable_detected": check_low_failure("sc7", True, False).vtr_code == "VTR.LOW_FAILURE_AS_RELIABLE",
        "V1_clean": check_matched_fixed("sc1c", True, True).vtr_code == "VTR.MATCHED_FIXED",
        "V2_clean": check_abstraction("sc2c", True, False).vtr_code == "VTR.ABSTRACTION_TESTED",
        "literal_enum_rejected": check_protocol_stratification("sc8", True, "maybe").vtr_code == "VTR.INVALID_INPUT",
        "int_as_bool_rejected": check_matched_fixed("sc9", 1, True).vtr_code == "VTR.INVALID_INPUT",
        "partial_rejected": check_protocol_stratification("sc10", True, "partial").vtr_code == "VTR.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", invariants_held=False, separated=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "VTR_PROBE_SCORED" if ok else "VTR_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
