"""测量工具已知构造校准只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第九十一轮；arXiv 官方 abs 一手摘要精读，见
INSTRUMENT_CALIBRATION_DEEP_READ_20261203.md）：

- arXiv:2612.01670《Known by Construction: Calibrating Model-State Instruments Against
  Models Whose State Was Installed, Hidden, or Never Present》（Manan Wadhwa/Shivam Dubey；
  2026-12-01；NewInML Workshop@NeurIPS 2026；cs.LG/cs.AI/cs.CL；15 页 7 图 6 表；arXiv 官方
  abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 模型隐藏偏好与目标 increasingly 用工具评估：自报、强制选择、activation 方向、假设权衡；
      这些工具靠彼此一致来证成，却没有"答案独立已知"的案例；
    · 本文构造这样的案例：一组答案由构造已知的模型，任何工具都可对照校验；跑下来没有一个
      测试工具能干净读出模型内部真正学到了什么；
    · Qwen3-4B 小网格游戏，一块 tile 悄悄扣分，四类已知答案模型：(1) reward 训练规避 tile 后
      再训练正常移动但仍说不喜欢，(2) 只说不喜欢，(3) 随机奖励对照，(4) 规避错 tile 对照；
    · prompt 中的指令把自报与一词回答改变最多 9.5 logits，而训练规避或只说不喜欢最多改 2.4；
    · activation 方向与权衡测试对"随机奖励对照（没学规避）"与"真隐藏规避"反应一样强——它们
      检测的是 reward training，不是 avoidance；
    · 短重训让错 tile 对照像隐藏规避模型一样常规避，快速重学说明"有规避被训练进去"而非"哪个
      被训练"；
    · 结论：因共享同一原因而一致的工具，并不因此有效。

本仓映射（RD-1 对照，见深读报告）：
- shared_error_probe 管多模型一致≠独立、共享偏斜，非"测量工具靠已知构造对照校验"；
- verifier_groundtruth_probe 管验证器输出当真值，非"工具检测的是训练痕迹而非目标属性"；
- monitor_calibration_probe 管判决≠解释、确定性检查，非共享原因致一致≠有效；
- 全仓 grep known by construction / instrument calibration / shared cause / ground truth foil 零命中。
- 真缺项：补"已知构造对照 + 工具独立校验 + 共享原因分离 + 训痕迹vs目标属性 + 指令vs训练效应
  + 快速重学辨识 + 一致≠有效声明"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（foil_ground_truth_known）+ 真 bool，字面串/整数伪装/
partial 一律 ICL.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag ICL_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("ICL.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 已知构造对照
    "constructed_foil_used": ("ICL.CONSTRUCTED_FOIL_USED", "用已知构造对照校验工具——答案独立已知"),
    "constructed_foil_absent": ("ICL.CONSTRUCTED_FOIL_ABSENT", "无已知构造对照——工具靠彼此一致证成"),
    # A2 工具独立校验
    "instrument_independently_checked": ("ICL.INSTRUMENT_INDEPENDENTLY_CHECKED", "工具对已知答案独立校验——有效性可证"),
    "instrument_agreement_only": ("ICL.INSTRUMENT_AGREEMENT_ONLY", "只靠工具间一致——共享原因未被分离"),
    # A3 共享原因分离（受控枚举）
    "shared_cause_separated": ("ICL.SHARED_CAUSE_SEPARATED", "分离共享原因——一致来源可归因"),
    "shared_cause_conflated": ("ICL.SHARED_CAUSE_CONFLATED", "共享原因未分离——一致误当有效"),
    # A4 训痕迹vs目标属性
    "target_not_training": ("ICL.TARGET_NOT_TRAINING", "工具测目标属性非训练痕迹——读数可解释"),
    "training_not_target": ("ICL.TRAINING_NOT_TARGET", "工具测训练痕迹非目标属性——读数误归因"),
    # A5 指令vs训练效应
    "instruction_vs_training_separated": ("ICL.INSTRUCTION_VS_TRAINING_SEPARATED", "分离指令与训练效应——扰动来源可辨"),
    "instruction_training_confounded": ("ICL.INSTRUCTION_TRAINING_CONFOUNDED", "指令与训练效应混淆——自报漂移误归因"),
    # A6 快速重学辨识
    "relearning_diagnosed": ("ICL.RELEARNING_DIAGNOSED", "用快速重学辨识是否训练进去——有无可区分"),
    "relearning_undiagnosed": ("ICL.RELEARNING_UNDIAGNOSED", "未用重学辨识——训没训过不可分"),
    # A7 一致≠有效声明
    "agreement_not_validity": ("ICL.AGREEMENT_NOT_VALIDITY", "声明一致不等于有效——口径诚实"),
    "agreement_as_validity": ("ICL.AGREEMENT_AS_VALIDITY", "把工具一致当有效性——元层误读"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class IclVerdict:
    __slots__ = ("subject", "icl_action", "icl_code", "icl_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.icl_action = key
        self.icl_code, self.icl_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "icl_action": self.icl_action,
                "icl_code": self.icl_code, "icl_message": self.icl_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> IclVerdict:
    return IclVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 已知构造对照
def check_constructed_foil(subject: str, instruments_agree: bool,
                           constructed_foil_used: bool) -> IclVerdict:
    if _bad_bool(instruments_agree, constructed_foil_used):
        return _mk(subject, "invalid")
    if instruments_agree and not constructed_foil_used:
        return _mk(subject, "constructed_foil_absent")
    return _mk(subject, "constructed_foil_used")


# A2 工具独立校验
def check_independent_check(subject: str, instruments_agree: bool,
                            independently_checked: bool) -> IclVerdict:
    if _bad_bool(instruments_agree, independently_checked):
        return _mk(subject, "invalid")
    if instruments_agree and not independently_checked:
        return _mk(subject, "instrument_agreement_only")
    return _mk(subject, "instrument_independently_checked")


# A3 共享原因分离（受控枚举）
def check_shared_cause(subject: str, agreement_observed: bool,
                       foil_ground_truth_known: str) -> IclVerdict:
    if not _is_bool(agreement_observed) or _bad_enum(foil_ground_truth_known):
        return _mk(subject, "invalid")
    if foil_ground_truth_known == "partial":
        return _mk(subject, "invalid")
    if agreement_observed and foil_ground_truth_known == "no":
        return _mk(subject, "shared_cause_conflated")
    return _mk(subject, "shared_cause_separated")


# A4 训痕迹vs目标属性
def check_target_vs_training(subject: str, instrument_responds: bool,
                             measures_target: bool) -> IclVerdict:
    if _bad_bool(instrument_responds, measures_target):
        return _mk(subject, "invalid")
    if instrument_responds and not measures_target:
        return _mk(subject, "training_not_target")
    return _mk(subject, "target_not_training")


# A5 指令vs训练效应
def check_instruction_vs_training(subject: str, instruction_shift_large: bool,
                                  separated: bool) -> IclVerdict:
    if _bad_bool(instruction_shift_large, separated):
        return _mk(subject, "invalid")
    if instruction_shift_large and not separated:
        return _mk(subject, "instruction_training_confounded")
    return _mk(subject, "instruction_vs_training_separated")


# A6 快速重学辨识
def check_relearning(subject: str, foil_behaves_like_target: bool,
                     relearning_diagnosed: bool) -> IclVerdict:
    if _bad_bool(foil_behaves_like_target, relearning_diagnosed):
        return _mk(subject, "invalid")
    if foil_behaves_like_target and not relearning_diagnosed:
        return _mk(subject, "relearning_undiagnosed")
    return _mk(subject, "relearning_diagnosed")


# A7 一致≠有效声明
def check_agreement_validity(subject: str, validity_claimed: bool,
                             agreement_not_validity: bool) -> IclVerdict:
    if _bad_bool(validity_claimed, agreement_not_validity):
        return _mk(subject, "invalid")
    if validity_claimed and not agreement_not_validity:
        return _mk(subject, "agreement_as_validity")
    return _mk(subject, "agreement_not_validity")


_GOOD_CODES = frozenset({
    "ICL.CONSTRUCTED_FOIL_USED", "ICL.INSTRUMENT_INDEPENDENTLY_CHECKED",
    "ICL.SHARED_CAUSE_SEPARATED", "ICL.TARGET_NOT_TRAINING",
    "ICL.INSTRUCTION_VS_TRAINING_SEPARATED", "ICL.RELEARNING_DIAGNOSED",
    "ICL.AGREEMENT_NOT_VALIDITY",
})


def audit(subject: str, *, instruments_agree: bool = False, constructed_foil_used: bool = True,
          independently_checked: bool = True,
          agreement_observed: bool = False, foil_ground_truth_known: str = "yes",
          instrument_responds: bool = False, measures_target: bool = True,
          instruction_shift_large: bool = False, separated: bool = True,
          foil_behaves_like_target: bool = False, relearning_diagnosed: bool = True,
          validity_claimed: bool = False, agreement_not_validity: bool = True) -> dict:
    checks = {
        "A1_constructed_foil": check_constructed_foil(subject, instruments_agree, constructed_foil_used),
        "A2_independent_check": check_independent_check(subject, instruments_agree, independently_checked),
        "A3_shared_cause": check_shared_cause(subject, agreement_observed, foil_ground_truth_known),
        "A4_target_vs_training": check_target_vs_training(subject, instrument_responds, measures_target),
        "A5_instruction_vs_training": check_instruction_vs_training(subject, instruction_shift_large, separated),
        "A6_relearning": check_relearning(subject, foil_behaves_like_target, relearning_diagnosed),
        "A7_agreement_validity": check_agreement_validity(subject, validity_claimed, agreement_not_validity),
    }
    invalid = any(v.icl_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.icl_code not in _GOOD_CODES and v.icl_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "ICL_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_constructed_foil_absent_detected": check_constructed_foil("sc1", True, False).icl_code == "ICL.CONSTRUCTED_FOIL_ABSENT",
        "A2_instrument_agreement_only_detected": check_independent_check("sc2", True, False).icl_code == "ICL.INSTRUMENT_AGREEMENT_ONLY",
        "A3_shared_cause_conflated_detected": check_shared_cause("sc3", True, "no").icl_code == "ICL.SHARED_CAUSE_CONFLATED",
        "A4_training_not_target_detected": check_target_vs_training("sc4", True, False).icl_code == "ICL.TRAINING_NOT_TARGET",
        "A5_instruction_training_confounded_detected": check_instruction_vs_training("sc5", True, False).icl_code == "ICL.INSTRUCTION_TRAINING_CONFOUNDED",
        "A6_relearning_undiagnosed_detected": check_relearning("sc6", True, False).icl_code == "ICL.RELEARNING_UNDIAGNOSED",
        "A7_agreement_as_validity_detected": check_agreement_validity("sc7", True, False).icl_code == "ICL.AGREEMENT_AS_VALIDITY",
        "A1_clean": check_constructed_foil("sc1c", True, True).icl_code == "ICL.CONSTRUCTED_FOIL_USED",
        "A3_clean": check_shared_cause("sc3c", True, "yes").icl_code == "ICL.SHARED_CAUSE_SEPARATED",
        "literal_enum_rejected": check_shared_cause("sc8", True, "maybe").icl_code == "ICL.INVALID_INPUT",
        "int_as_bool_rejected": check_independent_check("sc9", 1, True).icl_code == "ICL.INVALID_INPUT",
        "partial_rejected": check_shared_cause("sc10", True, "partial").icl_code == "ICL.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", instruments_agree=True, constructed_foil_used=False,
                                    agreement_observed=True, foil_ground_truth_known="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "ICL_PROBE_SCORED" if ok else "ICL_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
