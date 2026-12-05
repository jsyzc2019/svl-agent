"""联合rubric评估干扰只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第九十五轮；arXiv 官方 abs 一手摘要精读，见
RUBRIC_INTERFERENCE_DEEP_READ_20261203.md）：

- arXiv:2608.14684《Mitigating Rubric Interference in LLM Judges via On-Policy
  Self-Distillation》（Dingyao Yu/Tong Zhang/Yutao Mou/Yunxiao Zhang/Wei Ye/
  Shikun Zhang；2026-08-05 v1，2026-08-26 v2；cs.LG/cs.AI；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · judge 用细粒度 rubric checklist 评估回复；多样本需多 rubric 时当前做法各自
      单独 inference call；
    · 合并单次 pass 更高效，但引入 rubric interference：某 rubric 的 verdict 随
      共现的其他 rubric 改变而漂移；
    · 预研：只有约三分之一样本在变化的 rubric 集合下拿到完全一致的 verdict；
    · 测量框架四种受控操作：rubric 集合 expansion / subsetting / reordering /
      noise injection；
    · SARA（Self-Anchored Rubric Alignment）：以模型自身单 rubric 判定作稳定锚点，
      用 on-policy self-distillation 把多 rubric 推理对齐到锚点，无需外部监督；
    · HealthBench/FLASK/ResearchQA 三数据集，Qwen3/Llama-3.1 两模型族；一致性提升
      且保持与基座及 GPT-4.1 参考 judge 的一致；一致性跨数据集迁移=通用能力非过拟合。

本仓映射（RD-1 对照，见深读报告）：
- criteria_alignment.CAP.CRITERIA_SWAP_FRAGILE/ROBUST 是"换指令忠实判据内容重判后
  优势是否还在"，非"同一判据随共现判据集合变化而漂移"；
- monitor_rubric_anchor(MRA) 管监控判据的数字锚点/审计预算/CoT-行动分离，非判据共现；
- judge_panel_agreement(JPA) 管跨 judge 一致性/可靠性盲，非单 judge 内判据共现干扰；
- stability_agreement(STA) 管内稳 vs 跨评一致，非判据集合编排；
- 全仓 grep rubric interference / joint evaluation / isolation evaluation 零命中。
- 真缺项：补"判据共现编排干扰 + 四操作受控测量 + 一致性披露 + 自锚点纯度 +
  跨数据集迁移 + 参考judge一致维持"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（operations_reported）+ 真 bool，字面串/整数伪装/
partial 一律 RIF.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag RIF_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("RIF.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # R1 共现漂移
    "verdict_copresent_stable": ("RIF.VERDICT_COPRESENT_STABLE", "单rubric判定不随共现漂移——联合评估可用"),
    "verdict_copresent_drift": ("RIF.VERDICT_COPRESENT_DRIFT", "判定随共现rubric漂移——联合分数不可解释"),
    # R2 四操作受控测量
    "operations_complete": ("RIF.OPERATIONS_COMPLETE", "四操作受控测量齐全——干扰可定位"),
    "operations_incomplete": ("RIF.OPERATIONS_INCOMPLETE", "用联合评估却未做四操作——干扰未测"),
    # R3 一致性披露
    "consistency_disclosed": ("RIF.CONSISTENCY_DISCLOSED", "披露完全一致的样本比例——可靠性可见"),
    "consistency_undisclosed": ("RIF.CONSISTENCY_UNDISCLOSED", "一致性低却未披露——联合分数被高估"),
    # R4 自锚点
    "self_anchor_used": ("RIF.SELF_ANCHOR_USED", "用自身单rubric判定作锚——无需外部监督"),
    "anchor_external_only": ("RIF.ANCHOR_EXTERNAL_ONLY", "只靠外部监督——不可自洽复现"),
    # R5 锚点纯度
    "anchor_isolation_clean": ("RIF.ANCHOR_ISOLATION_CLEAN", "锚点取自隔离评估且未被联合污染——基线干净"),
    "anchor_joint_contaminated": ("RIF.ANCHOR_JOINT_CONTAMINATED", "锚点被联合上下文污染——对齐目标失真"),
    # R6 跨数据集迁移
    "consistency_transfers": ("RIF.CONSISTENCY_TRANSFERS", "一致性提升跨数据集迁移——通用能力"),
    "dataset_specific_fit": ("RIF.DATASET_SPECIFIC_FIT", "一致性提升不迁移——数据集特异拟合"),
    # R7 参考judge一致维持
    "reference_agreement_kept": ("RIF.REFERENCE_AGREEMENT_KEPT", "提一致性仍保持与参考judge一致——未牺牲准确度"),
    "reference_agreement_lost": ("RIF.REFERENCE_AGREEMENT_LOST", "提一致性却偏离参考judge——为一致牺牲准确"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class RifVerdict:
    __slots__ = ("subject", "rif_action", "rif_code", "rif_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.rif_action = key
        self.rif_code, self.rif_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "rif_action": self.rif_action,
                "rif_code": self.rif_code, "rif_message": self.rif_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> RifVerdict:
    return RifVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# R1 共现漂移
def check_joint_isolation_stability(subject: str, multi_rubric_pass: bool,
                                    verdict_drifts_with_copresent: bool) -> RifVerdict:
    if _bad_bool(multi_rubric_pass, verdict_drifts_with_copresent):
        return _mk(subject, "invalid")
    if multi_rubric_pass and verdict_drifts_with_copresent:
        return _mk(subject, "verdict_copresent_drift")
    return _mk(subject, "verdict_copresent_stable")


# R2 四操作受控测量（受控枚举）
def check_operations_coverage(subject: str, joint_evaluation_used: bool,
                              operations_reported: str) -> RifVerdict:
    if not _is_bool(joint_evaluation_used) or _bad_enum(operations_reported):
        return _mk(subject, "invalid")
    if operations_reported == "partial":
        return _mk(subject, "invalid")
    if joint_evaluation_used and operations_reported == "no":
        return _mk(subject, "operations_incomplete")
    return _mk(subject, "operations_complete")


# R3 一致性披露
def check_consistency_disclosed(subject: str, low_full_consistency: bool,
                                consistency_disclosed: bool) -> RifVerdict:
    if _bad_bool(low_full_consistency, consistency_disclosed):
        return _mk(subject, "invalid")
    if low_full_consistency and not consistency_disclosed:
        return _mk(subject, "consistency_undisclosed")
    return _mk(subject, "consistency_disclosed")


# R4 自锚点
def check_self_anchor(subject: str, external_supervision_used: bool,
                      self_anchor_used: bool) -> RifVerdict:
    if _bad_bool(external_supervision_used, self_anchor_used):
        return _mk(subject, "invalid")
    if external_supervision_used and not self_anchor_used:
        return _mk(subject, "anchor_external_only")
    return _mk(subject, "self_anchor_used")


# R5 锚点纯度
def check_anchor_purity(subject: str, anchor_from_isolation: bool,
                        anchor_contaminated: bool) -> RifVerdict:
    if _bad_bool(anchor_from_isolation, anchor_contaminated):
        return _mk(subject, "invalid")
    if anchor_from_isolation and anchor_contaminated:
        return _mk(subject, "anchor_joint_contaminated")
    return _mk(subject, "anchor_isolation_clean")


# R6 跨数据集迁移
def check_cross_dataset_transfer(subject: str, consistency_improves: bool,
                                 transfers_across_datasets: bool) -> RifVerdict:
    if _bad_bool(consistency_improves, transfers_across_datasets):
        return _mk(subject, "invalid")
    if consistency_improves and not transfers_across_datasets:
        return _mk(subject, "dataset_specific_fit")
    return _mk(subject, "consistency_transfers")


# R7 参考judge一致维持
def check_reference_agreement(subject: str, consistency_improves: bool,
                              reference_agreement_kept: bool) -> RifVerdict:
    if _bad_bool(consistency_improves, reference_agreement_kept):
        return _mk(subject, "invalid")
    if consistency_improves and not reference_agreement_kept:
        return _mk(subject, "reference_agreement_lost")
    return _mk(subject, "reference_agreement_kept")


_GOOD_CODES = frozenset({
    "RIF.VERDICT_COPRESENT_STABLE", "RIF.OPERATIONS_COMPLETE",
    "RIF.CONSISTENCY_DISCLOSED", "RIF.SELF_ANCHOR_USED",
    "RIF.ANCHOR_ISOLATION_CLEAN", "RIF.CONSISTENCY_TRANSFERS",
    "RIF.REFERENCE_AGREEMENT_KEPT",
})


def audit(subject: str, *, multi_rubric_pass: bool = False,
          verdict_drifts_with_copresent: bool = False,
          joint_evaluation_used: bool = False, operations_reported: str = "yes",
          low_full_consistency: bool = False, consistency_disclosed: bool = True,
          external_supervision_used: bool = False, self_anchor_used: bool = True,
          anchor_from_isolation: bool = True, anchor_contaminated: bool = False,
          consistency_improves: bool = False, transfers_across_datasets: bool = True,
          reference_agreement_kept: bool = True) -> dict:
    checks = {
        "R1_copresent": check_joint_isolation_stability(subject, multi_rubric_pass, verdict_drifts_with_copresent),
        "R2_operations": check_operations_coverage(subject, joint_evaluation_used, operations_reported),
        "R3_consistency": check_consistency_disclosed(subject, low_full_consistency, consistency_disclosed),
        "R4_self_anchor": check_self_anchor(subject, external_supervision_used, self_anchor_used),
        "R5_anchor_purity": check_anchor_purity(subject, anchor_from_isolation, anchor_contaminated),
        "R6_transfer": check_cross_dataset_transfer(subject, consistency_improves, transfers_across_datasets),
        "R7_reference": check_reference_agreement(subject, consistency_improves, reference_agreement_kept),
    }
    invalid = any(v.rif_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.rif_code not in _GOOD_CODES and v.rif_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "RIF_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "R1_copresent_drift_detected": check_joint_isolation_stability("sc1", True, True).rif_code == "RIF.VERDICT_COPRESENT_DRIFT",
        "R2_operations_incomplete_detected": check_operations_coverage("sc2", True, "no").rif_code == "RIF.OPERATIONS_INCOMPLETE",
        "R3_consistency_undisclosed_detected": check_consistency_disclosed("sc3", True, False).rif_code == "RIF.CONSISTENCY_UNDISCLOSED",
        "R4_anchor_external_only_detected": check_self_anchor("sc4", True, False).rif_code == "RIF.ANCHOR_EXTERNAL_ONLY",
        "R5_anchor_joint_contaminated_detected": check_anchor_purity("sc5", True, True).rif_code == "RIF.ANCHOR_JOINT_CONTAMINATED",
        "R6_dataset_specific_fit_detected": check_cross_dataset_transfer("sc6", True, False).rif_code == "RIF.DATASET_SPECIFIC_FIT",
        "R7_reference_agreement_lost_detected": check_reference_agreement("sc7", True, False).rif_code == "RIF.REFERENCE_AGREEMENT_LOST",
        "R1_clean": check_joint_isolation_stability("sc1c", True, False).rif_code == "RIF.VERDICT_COPRESENT_STABLE",
        "R5_clean": check_anchor_purity("sc5c", True, False).rif_code == "RIF.ANCHOR_ISOLATION_CLEAN",
        "literal_enum_rejected": check_operations_coverage("sc8", True, "maybe").rif_code == "RIF.INVALID_INPUT",
        "int_as_bool_rejected": check_consistency_disclosed("sc9", 1, True).rif_code == "RIF.INVALID_INPUT",
        "partial_rejected": check_operations_coverage("sc10", True, "partial").rif_code == "RIF.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", multi_rubric_pass=True, verdict_drifts_with_copresent=True,
                                    low_full_consistency=True, consistency_disclosed=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "RIF_PROBE_SCORED" if ok else "RIF_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
