"""记忆失败归因 packaging vs answer-formation 体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百一十二轮；arXiv 官方 abs 一手摘要精读，见
PACKAGING_FORMATION_ATTRIBUTION_DEEP_READ_20261203.md）：

- arXiv:2611.25407《ChronoDossier: Long-Form Personas as Temporal Memory Representations》
  （Noah Sturgill/Jinho D. Choi；2026-11-19；cs.CL；28 页 4 图 32 表；Under review ICLR 2027；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 长程 agent 依赖存储记录恢复人的状态(事实随变化)，可靠答案取决于事实如何被记录/检索/呈现给读者；
    · 长文档 persona dossier 作为已知 latent state 的记忆表示：不变身份 + 绑定生命阶段的事实/常规/决策规则时间线；
    · 311 合成 dossier(1k-10k 词)由七生成器从带日期时间线写出；
      intrinsic metrics 按 intended states 评 records，extrinsic metrics 测五个 reader 恢复；
    · 链接的 states/records/evidence packets/answers 支持 construction 与 evidence delivery 测试；
    · contextual-stress 控制中 tag-scoped writer 输入移除检测到的 out-of-scope anchor copying；
    · staged dossier 上写的 frozen questions 迁移到同状态的 one-pass dossier 较不可靠；
    · matched evidence controls 中 whole sections 修复 29/32 GPT-5.1 与 25/30 Sonnet4.6
      被标为 packaging 的失败，对比 answer-formation 失败只修 2/8 与 1/8；
    · 归因用分离的 key-based 与 key-free support measures，保留模型分歧；
    · 长度仍与 persona/question 组成混淆，observed between-bucket widening 依 excerpt 构造。
    · 核心：记忆失败须分 packaging(证据送达但呈现坏)与 answer-formation(证据与呈现好但答错)，
      两者修复手段不同不可混算。

本仓映射（RD-1 对照，见深读报告）：
- evidence_acquisition(EAC) 管证据发现/获取/观察覆盖，非"证据送达后的呈现 vs 答案形成"失败分离；
- memory_lifecycle(MLP) 管记忆信用/归因/筛选/衰减，非 packaging/formation 两类失败归因；
- work_report_fidelity 管报告忠实于行为，非 reader 恢复失败分层；
- 全仓 grep packaging failure / answer-formation / evidence packet / key-based key-free support
  / frozen question transfer 零命中。
- 真缺项：补"packaging/formation 分离 + intrinsic/extrinsic 双评 + evidence packet 链接 +
  whole-section 修复测试 + key-based/key-free 支持分离 + frozen question 迁移披露 + 长度混淆披露"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（dossier_scope）+ 真 bool，字面串/整数伪装/
partial 一律 PFA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag PFA_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("PFA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 packaging/formation 分离
    "packaging_formation_separated": ("PFA.PACKAGING_FORMATION_SEPARATED", "分离packaging与formation失败——修复手段可对症"),
    "failures_collapsed": ("PFA.FAILURES_COLLAPSED", "失败混算一类——呈现坏与答错被混同"),
    # V2 intrinsic + extrinsic 双评
    "dual_metrics": ("PFA.DUAL_METRICS", "intrinsic与extrinsic双评——记录质量与恢复效果都测"),
    "single_metric": ("PFA.SINGLE_METRIC", "只单侧评——记录好不等于可读到"),
    # V3 evidence packet 链接（受控枚举）
    "evidence_linked": ("PFA.EVIDENCE_LINKED", "链接state/record/evidence/answer——construction与delivery可测"),
    "evidence_unlinked": ("PFA.EVIDENCE_UNLINKED", "不链接证据包——失败不可定位到环节"),
    # V4 whole-section 修复测试
    "repair_tested": ("PFA.REPAIR_TESTED", "测whole-section修复——packaging失败可修复性可见"),
    "repair_untested": ("PFA.REPAIR_UNTESTED", "不测修复——失败类型无干预证据"),
    # V5 key-based / key-free 支持分离
    "support_measures_separated": ("PFA.SUPPORT_MEASURES_SEPARATED", "key-based与key-free支持分离——归因不靠单一线索"),
    "support_measures_pooled": ("PFA.SUPPORT_MEASURES_POOLED", "支持度量混同——归因依赖单一线索"),
    # V6 frozen question 迁移披露
    "transfer_disclosed": ("PFA.TRANSFER_DISCLOSED", "披露frozen question迁移不可靠——结论不外推"),
    "transfer_undisclosed": ("PFA.TRANSFER_UNDISCLOSED", "不披露迁移——staged结论外推one-pass"),
    # V7 长度混淆披露
    "length_confound_disclosed": ("PFA.LENGTH_CONFOUND_DISCLOSED", "披露长度与组成混淆——bucket差异不过度解读"),
    "length_confound_hidden": ("PFA.LENGTH_CONFOUND_HIDDEN", "不披露长度混淆——差异误归因记忆能力"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class PfaVerdict:
    __slots__ = ("subject", "pfa_action", "pfa_code", "pfa_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.pfa_action = key
        self.pfa_code, self.pfa_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "pfa_action": self.pfa_action,
                "pfa_code": self.pfa_code, "pfa_message": self.pfa_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> PfaVerdict:
    return PfaVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 packaging/formation 分离
def check_separation(subject: str, failures_present: bool,
                     separated: bool) -> PfaVerdict:
    if _bad_bool(failures_present, separated):
        return _mk(subject, "invalid")
    if failures_present and not separated:
        return _mk(subject, "failures_collapsed")
    return _mk(subject, "packaging_formation_separated")


# V2 intrinsic + extrinsic 双评
def check_dual_metrics(subject: str, intrinsic_done: bool,
                       extrinsic_done: bool) -> PfaVerdict:
    if _bad_bool(intrinsic_done, extrinsic_done):
        return _mk(subject, "invalid")
    if intrinsic_done and not extrinsic_done:
        return _mk(subject, "single_metric")
    return _mk(subject, "dual_metrics")


# V3 evidence packet 链接（受控枚举）
def check_evidence_linked(subject: str, evidence_packets: bool,
                          dossier_scope: str) -> PfaVerdict:
    if not _is_bool(evidence_packets) or _bad_enum(dossier_scope):
        return _mk(subject, "invalid")
    if dossier_scope == "partial":
        return _mk(subject, "invalid")
    if evidence_packets and dossier_scope == "no":
        return _mk(subject, "evidence_unlinked")
    return _mk(subject, "evidence_linked")


# V4 whole-section 修复测试
def check_repair(subject: str, repair_attempted: bool,
                 repair_measured: bool) -> PfaVerdict:
    if _bad_bool(repair_attempted, repair_measured):
        return _mk(subject, "invalid")
    if repair_attempted and not repair_measured:
        return _mk(subject, "repair_untested")
    return _mk(subject, "repair_tested")


# V5 key-based / key-free 支持分离
def check_support_measures(subject: str, both_measures: bool,
                           separated: bool) -> PfaVerdict:
    if _bad_bool(both_measures, separated):
        return _mk(subject, "invalid")
    if both_measures and not separated:
        return _mk(subject, "support_measures_pooled")
    return _mk(subject, "support_measures_separated")


# V6 frozen question 迁移披露
def check_transfer(subject: str, frozen_questions: bool,
                   transfer_disclosed: bool) -> PfaVerdict:
    if _bad_bool(frozen_questions, transfer_disclosed):
        return _mk(subject, "invalid")
    if frozen_questions and not transfer_disclosed:
        return _mk(subject, "transfer_undisclosed")
    return _mk(subject, "transfer_disclosed")


# V7 长度混淆披露
def check_length_confound(subject: str, length_varies: bool,
                          disclosed: bool) -> PfaVerdict:
    if _bad_bool(length_varies, disclosed):
        return _mk(subject, "invalid")
    if length_varies and not disclosed:
        return _mk(subject, "length_confound_hidden")
    return _mk(subject, "length_confound_disclosed")


_GOOD_CODES = frozenset({
    "PFA.PACKAGING_FORMATION_SEPARATED", "PFA.DUAL_METRICS",
    "PFA.EVIDENCE_LINKED", "PFA.REPAIR_TESTED",
    "PFA.SUPPORT_MEASURES_SEPARATED", "PFA.TRANSFER_DISCLOSED",
    "PFA.LENGTH_CONFOUND_DISCLOSED",
})


def audit(subject: str, *, failures_present: bool = True, separated: bool = True,
          intrinsic_done: bool = True, extrinsic_done: bool = True,
          evidence_packets: bool = True, dossier_scope: str = "yes",
          repair_attempted: bool = False, repair_measured: bool = True,
          both_measures: bool = False, measures_separated: bool = True,
          frozen_questions: bool = False, transfer_disclosed: bool = True,
          length_varies: bool = False, disclosed: bool = True) -> dict:
    checks = {
        "V1_separation": check_separation(subject, failures_present, separated),
        "V2_dual_metrics": check_dual_metrics(subject, intrinsic_done, extrinsic_done),
        "V3_evidence_linked": check_evidence_linked(subject, evidence_packets, dossier_scope),
        "V4_repair": check_repair(subject, repair_attempted, repair_measured),
        "V5_support_measures": check_support_measures(subject, both_measures, measures_separated),
        "V6_transfer": check_transfer(subject, frozen_questions, transfer_disclosed),
        "V7_length_confound": check_length_confound(subject, length_varies, disclosed),
    }
    invalid = any(v.pfa_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.pfa_code not in _GOOD_CODES and v.pfa_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "PFA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_failures_collapsed_detected": check_separation("sc1", True, False).pfa_code == "PFA.FAILURES_COLLAPSED",
        "V2_single_metric_detected": check_dual_metrics("sc2", True, False).pfa_code == "PFA.SINGLE_METRIC",
        "V3_evidence_unlinked_detected": check_evidence_linked("sc3", True, "no").pfa_code == "PFA.EVIDENCE_UNLINKED",
        "V4_repair_untested_detected": check_repair("sc4", True, False).pfa_code == "PFA.REPAIR_UNTESTED",
        "V5_support_measures_pooled_detected": check_support_measures("sc5", True, False).pfa_code == "PFA.SUPPORT_MEASURES_POOLED",
        "V6_transfer_undisclosed_detected": check_transfer("sc6", True, False).pfa_code == "PFA.TRANSFER_UNDISCLOSED",
        "V7_length_confound_hidden_detected": check_length_confound("sc7", True, False).pfa_code == "PFA.LENGTH_CONFOUND_HIDDEN",
        "V1_clean": check_separation("sc1c", True, True).pfa_code == "PFA.PACKAGING_FORMATION_SEPARATED",
        "V2_clean": check_dual_metrics("sc2c", True, True).pfa_code == "PFA.DUAL_METRICS",
        "literal_enum_rejected": check_evidence_linked("sc8", True, "maybe").pfa_code == "PFA.INVALID_INPUT",
        "int_as_bool_rejected": check_separation("sc9", 1, True).pfa_code == "PFA.INVALID_INPUT",
        "partial_rejected": check_evidence_linked("sc10", True, "partial").pfa_code == "PFA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", separated=False, extrinsic_done=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "PFA_PROBE_SCORED" if ok else "PFA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
