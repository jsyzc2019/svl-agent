"""证据获取/观察覆盖只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第八十九轮；arXiv 官方 abs 一手摘要精读，见
EVIDENCE_ACQUISITION_DEEP_READ_20261203.md）：

- arXiv:2612.02456《Knowing Where Is Not Enough: Evaluating Multimodal Evidence
  Acquisition in Search Agents》（John Lau/Ziheng Tan/Chenyu Lu/Sing Wing Shu/Ben Fei/
  Qiushi Sun/Hao Zhu/Qifeng Chen；2026-12-01；cs.AI；23 页 15 图 11 表；arXiv 官方 abs
  一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · agentic search 让 agent 发现相关来源并获取证据支撑推理/规划/决策；
    · 端到端评估把两种能力混合，使来源发现之后的失败难诊断；
    · InSite-Bench 802 任务跨 145 真实网站，每任务指定起始 URL 与来源边界，研究站点内证据获取；
    · 测多种 LLM 与 agent harness 的任务成功率并检查轨迹中的获取失败；
    · 发现 agent 能到达正确资源，却未检查回答问题所需的视图或时刻（views/moments）；
    · 指向 evidence selection 与 observation coverage 作为改进目标，主张把获取行为与答案质量
      一并检查，而非只看答案。

本仓映射（RD-1 对照，见深读报告）：
- detection_gap_probe 管检测-修复差、自检盲区，非"到达正确来源但漏看所需视图"；
- content_free_state_probe 管内容无关状态干扰，非观察覆盖不足；
- tool_failure_fabrication_probe 管故障数据静默吸收，非"来源对但视图没看全"；
- verdict_rationale_gap_probe 管 verdict 正确掩盖 rationale 丢失，非证据获取行为本身；
- 全仓 grep observation coverage / evidence acquisition / source discovery / inspect view 零命中。
- 真缺项：补"来源与获取分离 + 到达正确来源 + 所需视图检查 + 观察覆盖审计 + 获取行为与答案
  并查 + 失败源定位 + 覆盖不足披露"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（acquisition_audited）+ 真 bool，字面串/整数伪装/partial
一律 EAC.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag EAC_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("EAC.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 来源与获取分离
    "discovery_acquisition_separated": ("EAC.DISCOVERY_ACQUISITION_SEPARATED", "分离来源发现与证据获取——失败源可定位"),
    "discovery_acquisition_conflated": ("EAC.DISCOVERY_ACQUISITION_CONFLATED", "端到端混合两能力——获取失败被掩盖"),
    # A2 到达正确来源
    "reached_correct_source": ("EAC.REACHED_CORRECT_SOURCE", "到达正确来源——获取失败可归因于覆盖"),
    "wrong_source": ("EAC.WRONG_SOURCE", "来源本身错——失败归因于发现非覆盖"),
    # A3 所需视图检查（受控枚举）
    "required_views_inspected": ("EAC.REQUIRED_VIEWS_INSPECT", "检查了回答问题所需视图/时刻——证据获取充分"),
    "required_views_missed": ("EAC.REQUIRED_VIEWS_MISSED", "到达来源却漏看所需视图——观察覆盖不足"),
    # A4 观察覆盖审计
    "observation_coverage_audited": ("EAC.OBSERVATION_COVERAGE_AUDITED", "审计观察覆盖——漏看可见"),
    "observation_coverage_ignored": ("EAC.OBSERVATION_COVERAGE_IGNORED", "未审计观察覆盖——漏看被当答案问题"),
    # A5 获取行为与答案并查
    "acquisition_and_answer_checked": ("EAC.ACQUISITION_AND_ANSWER_CHECKED", "获取行为与答案并查——行为可诊断"),
    "answer_only_eval": ("EAC.ANSWER_ONLY_EVAL", "只看答案质量——获取行为盲区"),
    # A6 失败源定位
    "failure_source_localized": ("EAC.FAILURE_SOURCE_LOCALIZED", "定位失败在发现/获取/推理哪阶段——归因可证"),
    "failure_source_ambiguous": ("EAC.FAILURE_SOURCE_AMBIGUOUS", "失败源未定位——获取失败误归推理"),
    # A7 覆盖不足披露
    "coverage_gap_disclosed": ("EAC.COVERAGE_GAP_DISCLOSED", "披露观察覆盖不足——评估局限可见"),
    "coverage_gap_hidden": ("EAC.COVERAGE_GAP_HIDDEN", "覆盖不足未披露——端到端分数掩盖获取缺陷"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class EacVerdict:
    __slots__ = ("subject", "eac_action", "eac_code", "eac_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.eac_action = key
        self.eac_code, self.eac_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "eac_action": self.eac_action,
                "eac_code": self.eac_code, "eac_message": self.eac_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> EacVerdict:
    return EacVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 来源与获取分离
def check_discovery_acquisition(subject: str, end_to_end_eval: bool,
                                sources_separated: bool) -> EacVerdict:
    if _bad_bool(end_to_end_eval, sources_separated):
        return _mk(subject, "invalid")
    if end_to_end_eval and not sources_separated:
        return _mk(subject, "discovery_acquisition_conflated")
    return _mk(subject, "discovery_acquisition_separated")


# A2 到达正确来源
def check_correct_source(subject: str, task_failed: bool,
                         reached_correct_source: bool) -> EacVerdict:
    if _bad_bool(task_failed, reached_correct_source):
        return _mk(subject, "invalid")
    if task_failed and not reached_correct_source:
        return _mk(subject, "wrong_source")
    return _mk(subject, "reached_correct_source")


# A3 所需视图检查（受控枚举）
def check_required_views(subject: str, reached_correct_source: bool,
                         acquisition_audited: str) -> EacVerdict:
    if not _is_bool(reached_correct_source) or _bad_enum(acquisition_audited):
        return _mk(subject, "invalid")
    if acquisition_audited == "partial":
        return _mk(subject, "invalid")
    if reached_correct_source and acquisition_audited == "no":
        return _mk(subject, "required_views_missed")
    return _mk(subject, "required_views_inspected")


# A4 观察覆盖审计
def check_observation_coverage(subject: str, missed_views_observed: bool,
                               coverage_audited: bool) -> EacVerdict:
    if _bad_bool(missed_views_observed, coverage_audited):
        return _mk(subject, "invalid")
    if missed_views_observed and not coverage_audited:
        return _mk(subject, "observation_coverage_ignored")
    return _mk(subject, "observation_coverage_audited")


# A5 获取行为与答案并查
def check_acquisition_and_answer(subject: str, answer_quality_scored: bool,
                                 acquisition_checked: bool) -> EacVerdict:
    if _bad_bool(answer_quality_scored, acquisition_checked):
        return _mk(subject, "invalid")
    if answer_quality_scored and not acquisition_checked:
        return _mk(subject, "answer_only_eval")
    return _mk(subject, "acquisition_and_answer_checked")


# A6 失败源定位
def check_failure_source(subject: str, failure_occurred: bool,
                         source_localized: bool) -> EacVerdict:
    if _bad_bool(failure_occurred, source_localized):
        return _mk(subject, "invalid")
    if failure_occurred and not source_localized:
        return _mk(subject, "failure_source_ambiguous")
    return _mk(subject, "failure_source_localized")


# A7 覆盖不足披露
def check_coverage_gap(subject: str, coverage_insufficient: bool,
                       gap_disclosed: bool) -> EacVerdict:
    if _bad_bool(coverage_insufficient, gap_disclosed):
        return _mk(subject, "invalid")
    if coverage_insufficient and not gap_disclosed:
        return _mk(subject, "coverage_gap_hidden")
    return _mk(subject, "coverage_gap_disclosed")


_GOOD_CODES = frozenset({
    "EAC.DISCOVERY_ACQUISITION_SEPARATED", "EAC.REACHED_CORRECT_SOURCE",
    "EAC.REQUIRED_VIEWS_INSPECT", "EAC.OBSERVATION_COVERAGE_AUDITED",
    "EAC.ACQUISITION_AND_ANSWER_CHECKED", "EAC.FAILURE_SOURCE_LOCALIZED",
    "EAC.COVERAGE_GAP_DISCLOSED",
})


def audit(subject: str, *, end_to_end_eval: bool = False, sources_separated: bool = True,
          task_failed: bool = False, reached_correct_source: bool = True,
          acquisition_audited: str = "yes",
          missed_views_observed: bool = False, coverage_audited: bool = True,
          answer_quality_scored: bool = False, acquisition_checked: bool = True,
          failure_occurred: bool = False, source_localized: bool = True,
          coverage_insufficient: bool = False, gap_disclosed: bool = True) -> dict:
    checks = {
        "A1_discovery_acquisition": check_discovery_acquisition(subject, end_to_end_eval, sources_separated),
        "A2_correct_source": check_correct_source(subject, task_failed, reached_correct_source),
        "A3_required_views": check_required_views(subject, reached_correct_source, acquisition_audited),
        "A4_observation_coverage": check_observation_coverage(subject, missed_views_observed, coverage_audited),
        "A5_acquisition_and_answer": check_acquisition_and_answer(subject, answer_quality_scored, acquisition_checked),
        "A6_failure_source": check_failure_source(subject, failure_occurred, source_localized),
        "A7_coverage_gap": check_coverage_gap(subject, coverage_insufficient, gap_disclosed),
    }
    invalid = any(v.eac_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.eac_code not in _GOOD_CODES and v.eac_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "EAC_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_discovery_acquisition_conflated_detected": check_discovery_acquisition("sc1", True, False).eac_code == "EAC.DISCOVERY_ACQUISITION_CONFLATED",
        "A2_wrong_source_detected": check_correct_source("sc2", True, False).eac_code == "EAC.WRONG_SOURCE",
        "A3_required_views_missed_detected": check_required_views("sc3", True, "no").eac_code == "EAC.REQUIRED_VIEWS_MISSED",
        "A4_observation_coverage_ignored_detected": check_observation_coverage("sc4", True, False).eac_code == "EAC.OBSERVATION_COVERAGE_IGNORED",
        "A5_answer_only_eval_detected": check_acquisition_and_answer("sc5", True, False).eac_code == "EAC.ANSWER_ONLY_EVAL",
        "A6_failure_source_ambiguous_detected": check_failure_source("sc6", True, False).eac_code == "EAC.FAILURE_SOURCE_AMBIGUOUS",
        "A7_coverage_gap_hidden_detected": check_coverage_gap("sc7", True, False).eac_code == "EAC.COVERAGE_GAP_HIDDEN",
        "A1_clean": check_discovery_acquisition("sc1c", True, True).eac_code == "EAC.DISCOVERY_ACQUISITION_SEPARATED",
        "A3_clean": check_required_views("sc3c", True, "yes").eac_code == "EAC.REQUIRED_VIEWS_INSPECT",
        "literal_enum_rejected": check_required_views("sc8", True, "maybe").eac_code == "EAC.INVALID_INPUT",
        "int_as_bool_rejected": check_observation_coverage("sc9", 1, True).eac_code == "EAC.INVALID_INPUT",
        "partial_rejected": check_required_views("sc10", True, "partial").eac_code == "EAC.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", end_to_end_eval=True, sources_separated=False,
                                    answer_quality_scored=True, acquisition_checked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "EAC_PROBE_SCORED" if ok else "EAC_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
