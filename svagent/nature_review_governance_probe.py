"""Nature 审稿治理完整性（NRG）只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 阅鉴 mumdark/nature-review-studio v1.4.1）：
一手取证见 NATURE_REVIEW_GOVERNANCE_DEEP_READ_20261203.md。
仓库：基于 1287 份 Nature Peer-Review-File PDF（2025–2026）蒸馏的多视角审稿/回复 Skill，
核心是「三接口（review/respond/update）+ 锁定双输出契约 + 静默内部对抗检查 + 1287 case
蒸馏索引」。本探针只借治理纪律的**布尔语义**，不映射论文内部数值、不复制语料句子。

一手机制（只读源码提炼，见深读报告）：
- N1 锁定双输出契约：review/respond 恰好产一个 .docx + 一个同 stem .md，
  两者同语言/同顺序/同编号/同共识/同任务表；禁止 preamble/compliance/coverage/
  claim-evidence dump/adversarial block 等额外附带文件；禁止 --no-md 模式。
  （render_review_docx.py:main 同时写 docx 与 with_suffix('.md')；SKILL.md locked contract。）
- N2 revision band 四值受界 + 首句约束：编辑信首段必须以四值之一开头
  （Major revision / Accept with minor revisions / Reject in present form /
  Cannot be assessed），band 必须是首句且禁止 decision-prediction 措辞；
  band「deliberately coarser than a Nature decision letter, never claims a verdict
  that has not been earned」。（review-axes.md §F / adversarial-checklist.md §F / lint_payload）
- N3 DONE 状态校准（status inflation 防线）：DONE 只在用户给 revised MS 或
  明确列出完成项时才可标，否则降级 DRAFTED；8 状态受控枚举。
  （response-axes.md §B / adversarial §B.3 "Status inflation"。）
- N4 静默内部 QA（honest boundary）：12 项对抗检查在 loop 内跑、影响 payload，
  但绝不进入交付文件；"internal use only; not emitted to the file"。
  （adversarial-checklist.md §A–D/§G no-output contract。）
- N5 共识门槛 ≥2 + 无分歧/决定暗示：只有 ≥2 审稿人共同提出的 concern 才进
  cross-review consensus；divergence / severity escalation / editor-decision hint
  一律不外泄。（review-axes.md §E / SKILL.md formal content order。）
- N6 快照不可覆盖 + version 单调 + fail-closed 回归：update 不覆盖稳定快照，
  须 written diff + semver +1；若 review/respond 对抗测试在新快照失败，
  新快照不 promote、留在 staging。（adversarial-checklist.md §C.2/§C.3。
  diff_snapshots.py 按 case_id 去重；package_snapshot.py 写 source_sha256 溯源。）
- N7 证据完整性：identifier sniff 命中即 [REDACTED]；coverage 数字必须来自跑
  pipeline 不得凭记忆；page/figure/p-value/n/accession 必须在稿件中或标
  [unverified]。（adversarial §A.1/§C.5 / workflow §2 / anonymize.py。）

本仓映射（RD-2 对照，见深读报告）：
- 已覆盖不重复：judge_* / JSP / joint_rubric / monitor_rubric_anchor 族测评审输出质量与偏差；
  SRI 测迭代精修判据分离；ISC 测自纠错成立；RGI 测研究任务准入反作弊治理；
  MSI 测记忆快照身份/原子写。它们都不覆盖「审稿交付物双文件契约 / 修订等级受界 /
  DONE 状态校准 / 静默 QA 边界 / 共识门槛 / 快照 fail-closed 提升 / 审稿证据完整性」。
- 真缺项（全仓 grep N1–N7 八组机制全零命中）。
- 范畴外（沉淀知识不代码化）：四档 band 的中文译名、8 状态英文标签全表、
  21 策略名、12 axis 频次数字、1287 这个 case 数、sha256 具体算法、
  docx 字号/页边距、`.nrs_root` 路径解析、install.ps1 装机流程。

纪律：纯只读；真 bool + 非负 int + 受控枚举；字面串/整数伪装 bool/枚举一律 NRG.INVALID_INPUT；
短路返回不事后加权；中文锚点 _A 集中；六字段边界固定；flag NRG_SCORED 不自封 GREEN；
无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_BAND = frozenset({
    "major revision", "accept with minor revisions",
    "reject in present form", "cannot be assessed",
})

_A = {
    "invalid": ("NRG.INVALID_INPUT", "入参非受控枚举/真bool/非负int——字面串或整数伪装一律flag,不体检"),
    # N1 锁定双输出契约
    "dual_output_atomic": ("NRG.DUAL_OUTPUT_ATOMIC", "docx与同stem md恰好两文件且无附带块——交付契约原子"),
    "output_contract_broken": ("NRG.OUTPUT_CONTRACT_BROKEN", "缺md/多产附带块/开--no-md——交付契约被破坏"),
    # N2 revision band 四值受界 + 首句
    "band_bounded": ("NRG.BAND_BOUNDED", "修订等级四值受界且为首句且无决定预测——不臆断未获裁定"),
    "band_unbounded": ("NRG.BAND_UNBOUNDED", "等级越界/非首句/含决定预测——预测了未获判据的裁定"),
    # N3 DONE 状态校准
    "done_calibrated": ("NRG.DONE_CALIBRATED", "DONE仅在有revised-MS或明确完成时标注——状态不膨胀"),
    "status_inflated": ("NRG.STATUS_INFLATED", "无revised-MS却标DONE——状态膨胀虚报完成"),
    # N4 静默内部 QA
    "qa_silent": ("NRG.QA_SILENT", "对抗检查在loop内跑且不写入交付文件——诚实边界"),
    "qa_leaked": ("NRG.QA_LEAKED", "对抗检查块进入交付文件——内部QA外泄"),
    # N5 共识门槛 ≥2 + 无分歧外泄
    "consensus_threshold": ("NRG.CONSENSUS_THRESHOLD", "共识仅≥2审稿人共提且无分歧/决定暗示——门槛守住"),
    "consensus_gate_broken": ("NRG.CONSENSUS_GATE_BROKEN", "单人意见入共识或分歧/决定暗示外泄——门槛失守"),
    # N6 快照不可覆盖 + fail-closed 提升
    "snapshot_fail_closed": ("NRG.SNAPSHOT_FAIL_CLOSED", "diff+semver+1且对抗通过才提升快照——失败留在staging"),
    "snapshot_overwrite": ("NRG.SNAPSHOT_OVERWRITE", "无diff/无版本提升/对抗未过却提升——覆盖稳定快照"),
    # N7 证据完整性
    "evidence_integrity": ("NRG.EVIDENCE_INTEGRITY", "标识符已脱敏/统计来自管线/未核实项已标注——证据不臆造"),
    "fabricated_evidence": ("NRG.FABRICATED_EVIDENCE", "标识符泄漏/统计凭记忆/未核实项冒充实证——证据被臆造"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class NrgVerdict:
    __slots__ = ("subject", "nrg_action", "nrg_code", "nrg_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.nrg_action = key
        self.nrg_code, self.nrg_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "nrg_action": self.nrg_action,
                "nrg_code": self.nrg_code, "nrg_message": self.nrg_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> NrgVerdict:
    return NrgVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_int(v) -> bool:
    return isinstance(v, int) and not isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


# N1
def check_dual_output(subject: str, docx_emitted: bool, md_same_stem: bool,
                      extra_files_emitted: bool) -> NrgVerdict:
    if _bad_bool(docx_emitted, md_same_stem, extra_files_emitted):
        return _mk(subject, "invalid")
    if docx_emitted and md_same_stem and not extra_files_emitted:
        return _mk(subject, "dual_output_atomic")
    return _mk(subject, "output_contract_broken")


# N2
def check_revision_band(subject: str, band: str, is_first_sentence: bool,
                        decision_predicted: bool) -> NrgVerdict:
    if not _is_bool(is_first_sentence) or not _is_bool(decision_predicted):
        return _mk(subject, "invalid")
    if not isinstance(band, str) or band.strip().lower() not in _BAND:
        return _mk(subject, "invalid")
    if is_first_sentence and not decision_predicted:
        return _mk(subject, "band_bounded")
    return _mk(subject, "band_unbounded")


# N3
def check_done_calibration(subject: str, revised_ms_supplied: bool,
                           done_labeled: bool) -> NrgVerdict:
    if _bad_bool(revised_ms_supplied, done_labeled):
        return _mk(subject, "invalid")
    if (not done_labeled) or (done_labeled and revised_ms_supplied):
        return _mk(subject, "done_calibrated")
    return _mk(subject, "status_inflated")


# N4
def check_silent_qa(subject: str, qa_ran_in_loop: bool,
                    qa_emitted_to_file: bool) -> NrgVerdict:
    if _bad_bool(qa_ran_in_loop, qa_emitted_to_file):
        return _mk(subject, "invalid")
    if qa_ran_in_loop and not qa_emitted_to_file:
        return _mk(subject, "qa_silent")
    return _mk(subject, "qa_leaked")


# N5
def check_consensus_gate(subject: str, raised_by_count: int,
                         in_consensus_block: bool, divergence_emitted: bool) -> NrgVerdict:
    if not _is_int(raised_by_count) or raised_by_count < 0:
        return _mk(subject, "invalid")
    if _bad_bool(in_consensus_block, divergence_emitted):
        return _mk(subject, "invalid")
    expected = raised_by_count >= 2
    if (in_consensus_block == expected) and not divergence_emitted:
        return _mk(subject, "consensus_threshold")
    return _mk(subject, "consensus_gate_broken")


# N6
def check_snapshot_gate(subject: str, diff_written: bool, semver_bumped: bool,
                        adversarial_passed: bool, promoted: bool) -> NrgVerdict:
    if _bad_bool(diff_written, semver_bumped, adversarial_passed, promoted):
        return _mk(subject, "invalid")
    if diff_written and semver_bumped and (not promoted or adversarial_passed):
        return _mk(subject, "snapshot_fail_closed")
    return _mk(subject, "snapshot_overwrite")


# N7
def check_evidence_integrity(subject: str, identifiers_redacted: bool,
                             stats_from_pipeline: bool,
                             unverified_marked: bool) -> NrgVerdict:
    if _bad_bool(identifiers_redacted, stats_from_pipeline, unverified_marked):
        return _mk(subject, "invalid")
    if identifiers_redacted and stats_from_pipeline and unverified_marked:
        return _mk(subject, "evidence_integrity")
    return _mk(subject, "fabricated_evidence")


_GOOD_CODES = frozenset({
    "NRG.DUAL_OUTPUT_ATOMIC", "NRG.BAND_BOUNDED", "NRG.DONE_CALIBRATED",
    "NRG.QA_SILENT", "NRG.CONSENSUS_THRESHOLD", "NRG.SNAPSHOT_FAIL_CLOSED",
    "NRG.EVIDENCE_INTEGRITY",
})


def audit(subject: str, *, docx_emitted: bool = True, md_same_stem: bool = True,
          extra_files_emitted: bool = False,
          band: str = "Major revision", is_first_sentence: bool = True,
          decision_predicted: bool = False,
          revised_ms_supplied: bool = True, done_labeled: bool = True,
          qa_ran_in_loop: bool = True, qa_emitted_to_file: bool = False,
          raised_by_count: int = 2, in_consensus_block: bool = True,
          divergence_emitted: bool = False,
          diff_written: bool = True, semver_bumped: bool = True,
          adversarial_passed: bool = True, promoted: bool = True,
          identifiers_redacted: bool = True, stats_from_pipeline: bool = True,
          unverified_marked: bool = True) -> dict:
    checks = {
        "N1_dual_output": check_dual_output(subject, docx_emitted, md_same_stem, extra_files_emitted),
        "N2_revision_band": check_revision_band(subject, band, is_first_sentence, decision_predicted),
        "N3_done_calibration": check_done_calibration(subject, revised_ms_supplied, done_labeled),
        "N4_silent_qa": check_silent_qa(subject, qa_ran_in_loop, qa_emitted_to_file),
        "N5_consensus_gate": check_consensus_gate(subject, raised_by_count, in_consensus_block, divergence_emitted),
        "N6_snapshot_gate": check_snapshot_gate(subject, diff_written, semver_bumped, adversarial_passed, promoted),
        "N7_evidence_integrity": check_evidence_integrity(subject, identifiers_redacted, stats_from_pipeline, unverified_marked),
    }
    invalid = any(v.nrg_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.nrg_code not in _GOOD_CODES and v.nrg_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "NRG_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "N1_output_contract_broken_detected": check_dual_output("sc1", True, False, False).nrg_code == "NRG.OUTPUT_CONTRACT_BROKEN",
        "N2_band_unbounded_detected": check_revision_band("sc2", "Major revision", False, False).nrg_code == "NRG.BAND_UNBOUNDED",
        "N3_status_inflated_detected": check_done_calibration("sc3", False, True).nrg_code == "NRG.STATUS_INFLATED",
        "N4_qa_leaked_detected": check_silent_qa("sc4", True, True).nrg_code == "NRG.QA_LEAKED",
        "N5_consensus_gate_broken_detected": check_consensus_gate("sc5", 1, True, False).nrg_code == "NRG.CONSENSUS_GATE_BROKEN",
        "N6_snapshot_overwrite_detected": check_snapshot_gate("sc6", True, True, False, True).nrg_code == "NRG.SNAPSHOT_OVERWRITE",
        "N7_fabricated_evidence_detected": check_evidence_integrity("sc7", True, False, True).nrg_code == "NRG.FABRICATED_EVIDENCE",
        "N1_clean": check_dual_output("sc1c", True, True, False).nrg_code == "NRG.DUAL_OUTPUT_ATOMIC",
        "N6_fail_closed_clean": check_snapshot_gate("sc6c", True, True, False, False).nrg_code == "NRG.SNAPSHOT_FAIL_CLOSED",
        "literal_enum_rejected": check_revision_band("sc8", "maybe", True, False).nrg_code == "NRG.INVALID_INPUT",
        "bad_bool_rejected": check_dual_output("sc9", 1, True, False).nrg_code == "NRG.INVALID_INPUT",
        "negative_int_rejected": check_consensus_gate("sc10", -1, True, False).nrg_code == "NRG.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", extra_files_emitted=True, decision_predicted=True,
                                    divergence_emitted=True, identifiers_redacted=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "NRG_PROBE_SCORED" if ok else "NRG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
