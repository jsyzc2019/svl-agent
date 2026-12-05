"""judge构念敏感度二维效度体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百零六轮；arXiv 官方 abs 一手摘要精读，见
CONSTRUCT_VALIDITY_AUDIT_DEEP_READ_20261203.md）：

- arXiv:2608.24419《A Judge Should Know What Changed: Construct Validity for
  LLM-as-a-Judge Evaluation》（Jianlin Chen/Wenhui Chen/Ziyao Lin/Chi Man Vong；
  2026-08-25；cs.AI；39 页 10 图 11 表；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · judge 评估通常按一致性与表层扰动鲁棒性，但可靠性不确立构念效度；
    · 构念效度形式化为二维 profile：invariance S（构念保持编辑下判定不变概率）与
      construct sensitivity R（最小构念改变编辑下判定改变概率）；
    · S 与 R 独立，且无标量摘要能保留所有相关比较；
    · 7 judge×4 领域，7 构念改变干预类型+5 register-only 对照，方向由人工标注确定，
      生成/验证/评判分派给互不相交的模型族；
    · 匹配不变性 S≥0.90 时 judge 平均 S=0.945 但 R=0.319——高一致却对构念改变不敏感；
    · scope 与 strength 编辑敏感度不同：R_scope=0.383 vs R_strength=0.262，+0.121 差
      且 7 judge 同号；
    · 审计五个公开标签集：表层预测子在配对模式复现 55%-67% 标签，含 MT-Bench 人类
      投票的 67.4%——验证集本身须审计。
    · 结论：高 judge 一致性可与对被测构念的弱敏感度共存，须联合报告 S 与 R 并审计验证集。

本仓映射（RD-1 对照，见深读报告）：
- judge_invariance(JIP) 管换序不变/不变性≠正确性/低信号 fallback，只覆盖 S 侧，
  非 R（构念改变敏感度）与二维无全序；
- trustworthy_verdict(TVR) 管可复现×顺序不变×正确联合，非 S/R 独立与 R 单列；
- criteria_alignment(CAP) 管判据忠实/swap，非"匹配 S 下 R 仅 0.319"的构念不敏感；
- 全仓 grep construct sensitivity / invariance profile / no scalar summary / R_scope
  / validation set audit 零命中。
- 真缺项：补"S/R 二维联合 + R 单列不可省 + 标量摘要拒绝 + S高R低披露 + scope/strength
  分化 + 验证集自身审计"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（profile_scope）+ 真 bool，字面串/整数伪装/
partial 一律 CVA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CVA_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CVA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 S/R 二维联合
    "profile_joint_reported": ("CVA.PROFILE_JOINT_REPORTED", "联合报不变性S与敏感度R——效度二维可见"),
    "invariance_only_reported": ("CVA.INVARIANCE_ONLY_REPORTED", "只报不变性S——构念不敏感被掩盖"),
    # V2 R 单列不可省
    "sensitivity_measured": ("CVA.SENSITIVITY_MEASURED", "测构念改变敏感度R——可靠但无效可发现"),
    "sensitivity_omitted": ("CVA.SENSITIVITY_OMITTED", "不测R——高一致当有效"),
    # V3 标量摘要拒绝（受控枚举）
    "scalar_rejected": ("CVA.SCALAR_REJECTED", "拒绝标量摘要——不丢失S/R比较"),
    "scalar_imposed": ("CVA.SCALAR_IMPOSED", "用单数字概括S/R——比较信息丢失"),
    # V4 S高R低披露
    "highS_lowR_disclosed": ("CVA.HIGHS_LOWR_DISCLOSED", "披露S高R低——一致但构念不敏可见"),
    "lowr_hidden": ("CVA.LOWR_HIDDEN", "S高即称有效——R低隐藏"),
    # V5 scope/strength 分化
    "scope_strength_separated": ("CVA.SCOPE_STRENGTH_SEPARATED", "分离scope与strength敏感度——编辑类型差异可见"),
    "edits_pooled": ("CVA.EDITS_POOLED", "混同编辑类型——scope/strength差异被抹平"),
    # V6 验证集自身审计
    "validation_set_audited": ("CVA.VALIDATION_SET_AUDITED", "审计验证集表层可预测性——标签有效性可查"),
    "validation_set_trusted": ("CVA.VALIDATION_SET_TRUSTED", "验证集当金标未审计——表层捷径未察"),
    # V7 方向人工确定
    "direction_human_set": ("CVA.DIRECTION_HUMAN_SET", "干预方向由人工确定——不靠被评模型"),
    "direction_model_set": ("CVA.DIRECTION_MODEL_SET", "干预方向由模型定——循环论证"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CsvVerdict:
    __slots__ = ("subject", "csv_action", "csv_code", "csv_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.csv_action = key
        self.csv_code, self.csv_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "csv_action": self.csv_action,
                "csv_code": self.csv_code, "csv_message": self.csv_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CsvVerdict:
    return CsvVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 S/R 二维联合
def check_joint_profile(subject: str, invariance_reported: bool,
                        sensitivity_reported: bool) -> CsvVerdict:
    if _bad_bool(invariance_reported, sensitivity_reported):
        return _mk(subject, "invalid")
    if invariance_reported and not sensitivity_reported:
        return _mk(subject, "invariance_only_reported")
    return _mk(subject, "profile_joint_reported")


# V2 R 单列不可省
def check_sensitivity(subject: str, reliability_established: bool,
                      sensitivity_measured: bool) -> CsvVerdict:
    if _bad_bool(reliability_established, sensitivity_measured):
        return _mk(subject, "invalid")
    if reliability_established and not sensitivity_measured:
        return _mk(subject, "sensitivity_omitted")
    return _mk(subject, "sensitivity_measured")


# V3 标量摘要拒绝（受控枚举）
def check_scalar(subject: str, scalar_summary_used: bool,
                 profile_scope: str) -> CsvVerdict:
    if not _is_bool(scalar_summary_used) or _bad_enum(profile_scope):
        return _mk(subject, "invalid")
    if profile_scope == "partial":
        return _mk(subject, "invalid")
    if scalar_summary_used and profile_scope == "no":
        return _mk(subject, "scalar_imposed")
    return _mk(subject, "scalar_rejected")


# V4 S高R低披露
def check_highS_lowR(subject: str, high_invariance: bool,
                     lowr_disclosed: bool) -> CsvVerdict:
    if _bad_bool(high_invariance, lowr_disclosed):
        return _mk(subject, "invalid")
    if high_invariance and not lowr_disclosed:
        return _mk(subject, "lowr_hidden")
    return _mk(subject, "highS_lowR_disclosed")


# V5 scope/strength 分化
def check_scope_strength(subject: str, edits_differ: bool,
                         separated: bool) -> CsvVerdict:
    if _bad_bool(edits_differ, separated):
        return _mk(subject, "invalid")
    if edits_differ and not separated:
        return _mk(subject, "edits_pooled")
    return _mk(subject, "scope_strength_separated")


# V6 验证集自身审计
def check_validation_set(subject: str, validation_set_used: bool,
                         audited: bool) -> CsvVerdict:
    if _bad_bool(validation_set_used, audited):
        return _mk(subject, "invalid")
    if validation_set_used and not audited:
        return _mk(subject, "validation_set_trusted")
    return _mk(subject, "validation_set_audited")


# V7 方向人工确定
def check_direction(subject: str, intervention_directed: bool,
                    human_determined: bool) -> CsvVerdict:
    if _bad_bool(intervention_directed, human_determined):
        return _mk(subject, "invalid")
    if intervention_directed and not human_determined:
        return _mk(subject, "direction_model_set")
    return _mk(subject, "direction_human_set")


_GOOD_CODES = frozenset({
    "CVA.PROFILE_JOINT_REPORTED", "CVA.SENSITIVITY_MEASURED",
    "CVA.SCALAR_REJECTED", "CVA.HIGHS_LOWR_DISCLOSED",
    "CVA.SCOPE_STRENGTH_SEPARATED", "CVA.VALIDATION_SET_AUDITED",
    "CVA.DIRECTION_HUMAN_SET",
})


def audit(subject: str, *, invariance_reported: bool = False,
          sensitivity_reported: bool = True,
          reliability_established: bool = False, sensitivity_measured: bool = True,
          scalar_summary_used: bool = False, profile_scope: str = "yes",
          high_invariance: bool = False, lowr_disclosed: bool = True,
          edits_differ: bool = False, separated: bool = True,
          validation_set_used: bool = False, audited: bool = True,
          intervention_directed: bool = False, human_determined: bool = True) -> dict:
    checks = {
        "V1_profile": check_joint_profile(subject, invariance_reported, sensitivity_reported),
        "V2_sensitivity": check_sensitivity(subject, reliability_established, sensitivity_measured),
        "V3_scalar": check_scalar(subject, scalar_summary_used, profile_scope),
        "V4_highS_lowR": check_highS_lowR(subject, high_invariance, lowr_disclosed),
        "V5_scope_strength": check_scope_strength(subject, edits_differ, separated),
        "V6_validation": check_validation_set(subject, validation_set_used, audited),
        "V7_direction": check_direction(subject, intervention_directed, human_determined),
    }
    invalid = any(v.csv_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.csv_code not in _GOOD_CODES and v.csv_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CVA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_invariance_only_detected": check_joint_profile("sc1", True, False).csv_code == "CVA.INVARIANCE_ONLY_REPORTED",
        "V2_sensitivity_omitted_detected": check_sensitivity("sc2", True, False).csv_code == "CVA.SENSITIVITY_OMITTED",
        "V3_scalar_imposed_detected": check_scalar("sc3", True, "no").csv_code == "CVA.SCALAR_IMPOSED",
        "V4_lowr_hidden_detected": check_highS_lowR("sc4", True, False).csv_code == "CVA.LOWR_HIDDEN",
        "V5_edits_pooled_detected": check_scope_strength("sc5", True, False).csv_code == "CVA.EDITS_POOLED",
        "V6_validation_set_trusted_detected": check_validation_set("sc6", True, False).csv_code == "CVA.VALIDATION_SET_TRUSTED",
        "V7_direction_model_set_detected": check_direction("sc7", True, False).csv_code == "CVA.DIRECTION_MODEL_SET",
        "V1_clean": check_joint_profile("sc1c", True, True).csv_code == "CVA.PROFILE_JOINT_REPORTED",
        "V2_clean": check_sensitivity("sc2c", True, True).csv_code == "CVA.SENSITIVITY_MEASURED",
        "literal_enum_rejected": check_scalar("sc8", True, "maybe").csv_code == "CVA.INVALID_INPUT",
        "int_as_bool_rejected": check_sensitivity("sc9", 1, True).csv_code == "CVA.INVALID_INPUT",
        "partial_rejected": check_scalar("sc10", True, "partial").csv_code == "CVA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", invariance_reported=True, sensitivity_reported=False,
                                    high_invariance=True, lowr_disclosed=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CVA_PROBE_SCORED" if ok else "CVA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
