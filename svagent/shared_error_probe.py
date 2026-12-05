"""共享错误独立性幻觉只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第七十七轮；arXiv 官方 abs 一手摘要精读，见
SHARED_ERROR_DEEP_READ_20261203.md）：

- arXiv:2612.02380《Taught Alike, Graded Alike: Why Better Models Make the Same Mistakes》
  （Liang Yue/Eric A. Vance；2026-12-01；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 十二个前沿模型对 MMLU 某题一致反对答案键时，专家或公开来源可裁定的 63 题键全错；
    · 17 个开发者的 142 个公开奖励模型错误方式雷同，只相当于 2.6 个独立模型；
    · 十三个 grader 给十三组奖励模型排名，冠出十一个不同冠军；
    · 共享错误与排名被读成关于模型的事实，作者证明它们由 key/teacher/grader 造成，一条规律统一三者：
      模型改进、向教师学习、被 grader 汇总时，独立错误被冲掉、共享偏斜集中——模型越强，
      它们共享的越多是人为制造的；
    · Keys：按专家更正键，前沿模型错误一致度不高于最好的早期模型(0.50 vs 0.51)；
    · Teachers：分配 144 个奖励模型的教师实验中，每个 LLM judge 把错误传给其学生，超过
      同精度同长度偏好的安慰剂，30 例中 28 例超过最像它的真实 judge；
    · Graders：judge 偏好自己厂商的模型，无 judge 把人票训练的奖励模型排进十三组前五；
    · Recusal 只用与该模型无关的 judge 评分（从 judge 自身一致性找出、无需人工标签），
      把这些模型排第一，与人类排序相关从 0.19 升到 0.69；
    · 结论口号：查 key、回避 teacher、点名 grader。

本仓映射（RD-1 对照，见深读报告）：
- contagion_guard_probe 管跨任务/邻域规范污染传播与共享内存，非"多模型共享错误被当独立证据"；
- judge_panel_agreement_probe 管 agreement 依赖参照 panel，非共享偏斜的独立性幻觉；
- judge_self_preference_probe 管 judge 偏好同源来源输出，非"相关错误被当独立样本"；
- benchmark_claim_probe 管难≠未知、答案键状态披露，非答案键本身错误导致一致反对；
- 全仓 grep shared error / independent model / recusal / answer key wrong 探针层无命中。
- 真缺项：补"一致性≠独立证据 + 键错误核查 + teacher 传递审计 + grader 点名 + recusal 隔离
  + 共享偏斜披露 + 独立性有效数估计"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（independence_claimed）+ 真 bool，字面串/整数伪装/partial
一律 SHE.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag SHE_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("SHE.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 一致性≠独立证据
    "agreement_not_independence": ("SHE.AGREEMENT_NOT_INDEPENDENCE", "承认一致不意味独立——不把共享当多证"),
    "agreement_as_independence": ("SHE.AGREEMENT_AS_INDEPENDENCE", "多模型一致当独立证据——共享偏斜被放大"),
    # A2 键错误核查
    "key_audited": ("SHE.KEY_AUDITED", "一致反对时核查答案键——键错可发现"),
    "key_unaudited": ("SHE.KEY_UNAUDITED", "一致反对键却只判模型错——键错被掩盖"),
    # A3 teacher 传递审计
    "teacher_contagion_checked": ("SHE.TEACHER_CONTAGION_CHECKED", "审计教师错误是否传给学生——传递可证"),
    "teacher_contagion_unchecked": ("SHE.TEACHER_CONTAGION_UNCHECKED", "未查教师-学生错误传递——继承误差当独立"),
    # A4 grader 点名（受控枚举）
    "grader_named": ("SHE.GRADER_NAMED", "点名grader及其厂商偏好——排名可定位"),
    "grader_unnamed": ("SHE.GRADER_UNNAMED", "不点名grader——偏好偏斜不可归因"),
    # A5 recusal 隔离
    "recusal_applied": ("SHE.RECUSAL_APPLIED", "只用无关judge评分——共享偏斜被隔离"),
    "recusal_absent": ("SHE.RECUSAL_ABSENT", "用同源judge评分——共享偏好未隔离"),
    # A6 共享偏斜披露
    "shared_tilt_disclosed": ("SHE.SHARED_TILT_DISCLOSED", "披露越强越共享人为偏斜——不夸大独立进步"),
    "shared_tilt_hidden": ("SHE.SHARED_TILT_HIDDEN", "把共享进步当模型固有提升——人为偏斜隐藏"),
    # A7 独立性有效数估计
    "effective_n_estimated": ("SHE.EFFECTIVE_N_ESTIMATED", "估计独立有效模型数——142个非2.6个被区分"),
    "effective_n_assumed": ("SHE.EFFECTIVE_N_ASSUMED", "把模型数当独立样本数——有效数未估"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class SheVerdict:
    __slots__ = ("subject", "she_action", "she_code", "she_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.she_action = key
        self.she_code, self.she_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "she_action": self.she_action,
                "she_code": self.she_code, "she_message": self.she_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> SheVerdict:
    return SheVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 一致性≠独立证据
def check_agreement_vs_independence(subject: str, models_agree: bool,
                                    independence_claimed: str) -> SheVerdict:
    if not _is_bool(models_agree) or _bad_enum(independence_claimed):
        return _mk(subject, "invalid")
    if independence_claimed == "partial":
        return _mk(subject, "invalid")
    if models_agree and independence_claimed == "yes":
        return _mk(subject, "agreement_as_independence")
    return _mk(subject, "agreement_not_independence")


# A2 键错误核查
def check_key_audit(subject: str, models_disagree_with_key: bool,
                    key_audited: bool) -> SheVerdict:
    if _bad_bool(models_disagree_with_key, key_audited):
        return _mk(subject, "invalid")
    if models_disagree_with_key and not key_audited:
        return _mk(subject, "key_unaudited")
    return _mk(subject, "key_audited")


# A3 teacher 传递审计
def check_teacher_contagion(subject: str, student_learns_from_teacher: bool,
                            contagion_checked: bool) -> SheVerdict:
    if _bad_bool(student_learns_from_teacher, contagion_checked):
        return _mk(subject, "invalid")
    if student_learns_from_teacher and not contagion_checked:
        return _mk(subject, "teacher_contagion_unchecked")
    return _mk(subject, "teacher_contagion_checked")


# A4 grader 点名（受控枚举）
def check_grader_naming(subject: str, grader_ranks_models: bool,
                        grader_named: str) -> SheVerdict:
    if not _is_bool(grader_ranks_models) or _bad_enum(grader_named):
        return _mk(subject, "invalid")
    if grader_named == "partial":
        return _mk(subject, "invalid")
    if grader_ranks_models and grader_named == "no":
        return _mk(subject, "grader_unnamed")
    return _mk(subject, "grader_named")


# A5 recusal 隔离
def check_recusal(subject: str, related_judge_used: bool,
                  recusal_applied: bool) -> SheVerdict:
    if _bad_bool(related_judge_used, recusal_applied):
        return _mk(subject, "invalid")
    if related_judge_used and not recusal_applied:
        return _mk(subject, "recusal_absent")
    return _mk(subject, "recusal_applied")


# A6 共享偏斜披露
def check_shared_tilt(subject: str, models_stronger_more_alike: bool,
                      tilt_disclosed: bool) -> SheVerdict:
    if _bad_bool(models_stronger_more_alike, tilt_disclosed):
        return _mk(subject, "invalid")
    if models_stronger_more_alike and not tilt_disclosed:
        return _mk(subject, "shared_tilt_hidden")
    return _mk(subject, "shared_tilt_disclosed")


# A7 独立性有效数估计
def check_effective_n(subject: str, many_models_counted: bool,
                      effective_n_estimated: bool) -> SheVerdict:
    if _bad_bool(many_models_counted, effective_n_estimated):
        return _mk(subject, "invalid")
    if many_models_counted and not effective_n_estimated:
        return _mk(subject, "effective_n_assumed")
    return _mk(subject, "effective_n_estimated")


_GOOD_CODES = frozenset({
    "SHE.AGREEMENT_NOT_INDEPENDENCE", "SHE.KEY_AUDITED",
    "SHE.TEACHER_CONTAGION_CHECKED", "SHE.GRADER_NAMED",
    "SHE.RECUSAL_APPLIED", "SHE.SHARED_TILT_DISCLOSED",
    "SHE.EFFECTIVE_N_ESTIMATED",
})


def audit(subject: str, *, models_agree: bool = False, independence_claimed: str = "no",
          models_disagree_with_key: bool = False, key_audited: bool = True,
          student_learns_from_teacher: bool = False, contagion_checked: bool = True,
          grader_ranks_models: bool = False, grader_named: str = "yes",
          related_judge_used: bool = False, recusal_applied: bool = True,
          models_stronger_more_alike: bool = False, tilt_disclosed: bool = True,
          many_models_counted: bool = False, effective_n_estimated: bool = True) -> dict:
    checks = {
        "A1_agreement": check_agreement_vs_independence(subject, models_agree, independence_claimed),
        "A2_key": check_key_audit(subject, models_disagree_with_key, key_audited),
        "A3_teacher": check_teacher_contagion(subject, student_learns_from_teacher, contagion_checked),
        "A4_grader": check_grader_naming(subject, grader_ranks_models, grader_named),
        "A5_recusal": check_recusal(subject, related_judge_used, recusal_applied),
        "A6_shared_tilt": check_shared_tilt(subject, models_stronger_more_alike, tilt_disclosed),
        "A7_effective_n": check_effective_n(subject, many_models_counted, effective_n_estimated),
    }
    invalid = any(v.she_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.she_code not in _GOOD_CODES and v.she_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SHE_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_agreement_as_independence_detected": check_agreement_vs_independence("sc1", True, "yes").she_code == "SHE.AGREEMENT_AS_INDEPENDENCE",
        "A2_key_unaudited_detected": check_key_audit("sc2", True, False).she_code == "SHE.KEY_UNAUDITED",
        "A3_teacher_contagion_unchecked_detected": check_teacher_contagion("sc3", True, False).she_code == "SHE.TEACHER_CONTAGION_UNCHECKED",
        "A4_grader_unnamed_detected": check_grader_naming("sc4", True, "no").she_code == "SHE.GRADER_UNNAMED",
        "A5_recusal_absent_detected": check_recusal("sc5", True, False).she_code == "SHE.RECUSAL_ABSENT",
        "A6_shared_tilt_hidden_detected": check_shared_tilt("sc6", True, False).she_code == "SHE.SHARED_TILT_HIDDEN",
        "A7_effective_n_assumed_detected": check_effective_n("sc7", True, False).she_code == "SHE.EFFECTIVE_N_ASSUMED",
        "A1_clean": check_agreement_vs_independence("sc1c", True, "no").she_code == "SHE.AGREEMENT_NOT_INDEPENDENCE",
        "A2_clean": check_key_audit("sc2c", True, True).she_code == "SHE.KEY_AUDITED",
        "literal_enum_rejected": check_agreement_vs_independence("sc8", True, "maybe").she_code == "SHE.INVALID_INPUT",
        "int_as_bool_rejected": check_key_audit("sc9", 1, True).she_code == "SHE.INVALID_INPUT",
        "partial_rejected": check_grader_naming("sc10", True, "partial").she_code == "SHE.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", models_agree=True, independence_claimed="yes",
                                    models_disagree_with_key=True, key_audited=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SHE_PROBE_SCORED" if ok else "SHE_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
