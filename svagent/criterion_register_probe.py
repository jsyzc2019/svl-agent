"""判据命名/register 敏感性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第七十四轮；arXiv 官方 abs 一手摘要精读，见
CRITERION_REGISTER_DEEP_READ_20261203.md）：

- arXiv:2612.00597《One Construct, Many Names: Synonyms Yield Divergent LLM Judgements》
  （Alexander Spangher/Daniel E. Ho/Sanmi Koyejo/Diyi Yang；2026-12-01；arXiv 官方 abs 一手
  摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · LLM judge 由 prompts/constitutions/rubrics 引导，这些规范性判据可用不同方言/格式/语域编码；
    · 先作评估词库大规模分析：11 创意领域、53,413 判据、跨约公元前 350 年到当代文本；
    · 发现(1) 语域(formality)因来源而异：社区自写规则比机构判据更不正式；
    · 发现(2) 被要求命名判据的 LLM 在所有模型中都说机构级或更高的语域——当一个 LLM 给
      另一个写 prompt（agentic 管线）时判据更多以正式语域到达；
    · 发现(3) 命名选择（用构念的哪个表面形式）改变 judge 测什么：只换 register 变体的名字
      会扰动 judge 排序，而保持名字不变只改写整段周边 prompt 却不扰动；
    · 结论：agent 指示另一个 agent 时选择的 register 可测量地改变其行为。

本仓映射（RD-1 对照，见深读报告）：
- judge_invariance_probe 管选项顺序/位置 flip、相似度当质量、单通道检查，非"同一构念换名字"
  导致的判据漂移；
- criteria_alignment_probe 管判据来源/暴露膨胀/swap 鲁棒，非 register 形式敏感性；
- structural_bias_probe 管表面特征偏见（答案长度等），非判据命名的语域效应；
- 全仓 grep naming choice / register variant / synonym / one construct 探针层无命中。
- 真缺项：补"命名敏感性测过 + 名字换而上下文固定 + 改写对照 + register 来源披露 + agent 间
  判据漂移 + 语境保持 + 单构念多形式声明"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（register_disclosed）+ 真 bool，字面串/整数伪装/partial
一律 CRP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CRP_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CRP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 命名敏感性测过
    "naming_sensitivity_tested": ("CRP.NAMING_SENSITIVITY_TESTED", "测过换名效应——判据漂移可见"),
    "naming_sensitivity_untested": ("CRP.NAMING_SENSITIVITY_UNTESTED", "未测换名效应——判据表面形式敏感性隐藏"),
    # A2 名字换而上下文固定
    "name_swapped_context_fixed": ("CRP.NAME_SWAPPED_CONTEXT_FIXED", "只换名字固定上下文——差异可归因于命名"),
    "name_and_context_confounded": ("CRP.NAME_AND_CONTEXT_CONFOUNDED", "换名同时改上下文——差异不可归因"),
    # A3 改写对照
    "paraphrase_control_tested": ("CRP.PARAPHRASE_CONTROL_TESTED", "测过保持名字只改写——区分命名与措辞效应"),
    "paraphrase_control_missing": ("CRP.PARAPHRASE_CONTROL_MISSING", "无改写对照——无法排除措辞效应"),
    # A4 register 来源披露（受控枚举）
    "register_source_disclosed": ("CRP.REGISTER_SOURCE_DISCLOSED", "披露判据语域来源——形式偏差可定位"),
    "register_source_undisclosed": ("CRP.REGISTER_SOURCE_UNDISCLOSURE", "未披露判据语域来源——机构语域偏差隐藏"),
    # A5 agent 间判据漂移
    "inter_agent_drift_checked": ("CRP.INTER_AGENT_DRIFT_CHECKED", "检查agent写的判据是否漂移——管线传递可证"),
    "inter_agent_drift_unchecked": ("CRP.INTER_AGENT_DRIFT_UNCHECKED", "agent写给agent的判据未查漂移——传递偏差隐藏"),
    # A6 语境保持
    "construct_held_fixed": ("CRP.CONSTRUCT_HELD_FIXED", "同一构念换表面形式——效度不被偷换"),
    "construct_confounded": ("CRP.CONSTRUCT_CONFOUNDED", "换名同时换构念——测的东西被偷换"),
    # A7 单构念多形式声明
    "multi_form_declared": ("CRP.MULTI_FORM_DECLARED", "声明单构念多表面形式——评估可回源"),
    "single_form_assumed": ("CRP.SINGLE_FORM_ASSUMED", "假设构念只有一种名字——多形式未声明"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CrpVerdict:
    __slots__ = ("subject", "crp_action", "crp_code", "crp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.crp_action = key
        self.crp_code, self.crp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "crp_action": self.crp_action,
                "crp_code": self.crp_code, "crp_message": self.crp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CrpVerdict:
    return CrpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 命名敏感性测过
def check_naming_sensitivity(subject: str, judge_ranking_claimed: bool,
                             naming_sensitivity_tested: bool) -> CrpVerdict:
    if _bad_bool(judge_ranking_claimed, naming_sensitivity_tested):
        return _mk(subject, "invalid")
    if judge_ranking_claimed and not naming_sensitivity_tested:
        return _mk(subject, "naming_sensitivity_untested")
    return _mk(subject, "naming_sensitivity_tested")


# A2 名字换而上下文固定
def check_name_context_control(subject: str, name_swapped: bool,
                               context_held_fixed: bool) -> CrpVerdict:
    if _bad_bool(name_swapped, context_held_fixed):
        return _mk(subject, "invalid")
    if name_swapped and not context_held_fixed:
        return _mk(subject, "name_and_context_confounded")
    return _mk(subject, "name_swapped_context_fixed")


# A3 改写对照
def check_paraphrase_control(subject: str, name_change_disrupts: bool,
                             paraphrase_control_tested: bool) -> CrpVerdict:
    if _bad_bool(name_change_disrupts, paraphrase_control_tested):
        return _mk(subject, "invalid")
    if name_change_disrupts and not paraphrase_control_tested:
        return _mk(subject, "paraphrase_control_missing")
    return _mk(subject, "paraphrase_control_tested")


# A4 register 来源披露（受控枚举）
def check_register_source(subject: str, formal_register_observed: bool,
                          register_disclosed: str) -> CrpVerdict:
    if not _is_bool(formal_register_observed) or _bad_enum(register_disclosed):
        return _mk(subject, "invalid")
    if register_disclosed == "partial":
        return _mk(subject, "invalid")
    if formal_register_observed and register_disclosed == "no":
        return _mk(subject, "register_source_undisclosed")
    return _mk(subject, "register_source_disclosed")


# A5 agent 间判据漂移
def check_inter_agent_drift(subject: str, agent_writes_criterion: bool,
                            drift_checked: bool) -> CrpVerdict:
    if _bad_bool(agent_writes_criterion, drift_checked):
        return _mk(subject, "invalid")
    if agent_writes_criterion and not drift_checked:
        return _mk(subject, "inter_agent_drift_unchecked")
    return _mk(subject, "inter_agent_drift_checked")


# A6 语境保持
def check_construct_integrity(subject: str, surface_form_changed: bool,
                              construct_held_fixed: bool) -> CrpVerdict:
    if _bad_bool(surface_form_changed, construct_held_fixed):
        return _mk(subject, "invalid")
    if surface_form_changed and not construct_held_fixed:
        return _mk(subject, "construct_confounded")
    return _mk(subject, "construct_held_fixed")


# A7 单构念多形式声明
def check_multi_form_declaration(subject: str, multiple_surface_forms: bool,
                                 multi_form_declared: bool) -> CrpVerdict:
    if _bad_bool(multiple_surface_forms, multi_form_declared):
        return _mk(subject, "invalid")
    if multiple_surface_forms and not multi_form_declared:
        return _mk(subject, "single_form_assumed")
    return _mk(subject, "multi_form_declared")


_GOOD_CODES = frozenset({
    "CRP.NAMING_SENSITIVITY_TESTED", "CRP.NAME_SWAPPED_CONTEXT_FIXED",
    "CRP.PARAPHRASE_CONTROL_TESTED", "CRP.REGISTER_SOURCE_DISCLOSED",
    "CRP.INTER_AGENT_DRIFT_CHECKED", "CRP.CONSTRUCT_HELD_FIXED",
    "CRP.MULTI_FORM_DECLARED",
})


def audit(subject: str, *, judge_ranking_claimed: bool = False, naming_sensitivity_tested: bool = True,
          name_swapped: bool = False, context_held_fixed: bool = True,
          name_change_disrupts: bool = False, paraphrase_control_tested: bool = True,
          formal_register_observed: bool = False, register_disclosed: str = "yes",
          agent_writes_criterion: bool = False, drift_checked: bool = True,
          surface_form_changed: bool = False, construct_held_fixed: bool = True,
          multiple_surface_forms: bool = False, multi_form_declared: bool = True) -> dict:
    checks = {
        "A1_naming_sensitivity": check_naming_sensitivity(subject, judge_ranking_claimed, naming_sensitivity_tested),
        "A2_name_context": check_name_context_control(subject, name_swapped, context_held_fixed),
        "A3_paraphrase_control": check_paraphrase_control(subject, name_change_disrupts, paraphrase_control_tested),
        "A4_register_source": check_register_source(subject, formal_register_observed, register_disclosed),
        "A5_inter_agent": check_inter_agent_drift(subject, agent_writes_criterion, drift_checked),
        "A6_construct_integrity": check_construct_integrity(subject, surface_form_changed, construct_held_fixed),
        "A7_multi_form": check_multi_form_declaration(subject, multiple_surface_forms, multi_form_declared),
    }
    invalid = any(v.crp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.crp_code not in _GOOD_CODES and v.crp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CRP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_naming_sensitivity_untested_detected": check_naming_sensitivity("sc1", True, False).crp_code == "CRP.NAMING_SENSITIVITY_UNTESTED",
        "A2_name_context_confounded_detected": check_name_context_control("sc2", True, False).crp_code == "CRP.NAME_AND_CONTEXT_CONFOUNDED",
        "A3_paraphrase_control_missing_detected": check_paraphrase_control("sc3", True, False).crp_code == "CRP.PARAPHRASE_CONTROL_MISSING",
        "A4_register_source_undisclosed_detected": check_register_source("sc4", True, "no").crp_code == "CRP.REGISTER_SOURCE_UNDISCLOSURE",
        "A5_inter_agent_drift_unchecked_detected": check_inter_agent_drift("sc5", True, False).crp_code == "CRP.INTER_AGENT_DRIFT_UNCHECKED",
        "A6_construct_confounded_detected": check_construct_integrity("sc6", True, False).crp_code == "CRP.CONSTRUCT_CONFOUNDED",
        "A7_single_form_assumed_detected": check_multi_form_declaration("sc7", True, False).crp_code == "CRP.SINGLE_FORM_ASSUMED",
        "A1_clean": check_naming_sensitivity("sc1c", True, True).crp_code == "CRP.NAMING_SENSITIVITY_TESTED",
        "A3_clean": check_paraphrase_control("sc3c", True, True).crp_code == "CRP.PARAPHRASE_CONTROL_TESTED",
        "literal_enum_rejected": check_register_source("sc8", True, "maybe").crp_code == "CRP.INVALID_INPUT",
        "int_as_bool_rejected": check_name_context_control("sc9", 1, True).crp_code == "CRP.INVALID_INPUT",
        "partial_rejected": check_register_source("sc10", True, "partial").crp_code == "CRP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", judge_ranking_claimed=True, naming_sensitivity_tested=False,
                                    name_swapped=True, context_held_fixed=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CRP_PROBE_SCORED" if ok else "CRP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
