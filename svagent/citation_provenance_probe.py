"""引文出处诚实性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第四十六轮；一手 arXiv 官方 abs 摘要精读，见
CITATION_PROVENANCE_DEEP_READ_20261203.md）：

- arXiv:2611.17161《Cited but Unused: Parametric Provenance in Retrieval-Augmented
  Generation》（COMSATS/Middlesex，2026-11-12；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · RAG 系统给陈述附引文以归属来源，但这些引文常误述出处（provenance），标准验证
      检不出；
    · 用反事实值替换测出处：把检索段落里的事实换成假变体后重问，输出随之改变=依赖检索，
      仍复述原值=来自参数记忆；1.2%-15.7% 可引用陈述源自参数记忆而非检索上下文，
      同家族内模型越大比例越高；
    · **NLI 验证（标准方法）结果与随机无异**，即使限制在被引段落内；
    · 结构性成因：从记忆作答的模型会挑一条与自己输出一致的引文（自证循环）；
    · 十种归因方法中，有上下文 vs 无上下文的输出分布差异最能区分来源，但据此构建的
      检测器仍不足以实用——它测的是"模型知道什么"而非"实际用了什么"，二者分离是开放问题。

本仓映射（RD-1 对照，见深读报告）：
- retrieval_grounding 管 claims_match_sources/output_citation_checked（是否做检查的声明层）——
  不含反事实替换/NLI 无效/按输出挑引文/知道vs用分离；
- tool_failure_fabrication.check_code_grounding 管 headline 值在 tool output 回源——
  数值回源，非引文出处因果检验；
- 全仓 grep cited but unused/parametric provenance/counterfactual substitution/NLI verify 无命中。
- 真缺项：补"反事实替换检验 + NLI 不足 + 引文自证循环 + 知道vs用分离 + 能力-出处脱钩"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
CPP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CPP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CPP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # P1 反事实替换检验
    "counterfactual_tested": ("CPP.COUNTERFACTUAL_TESTED", "用反事实值替换测出处——因果来源可见"),
    "nli_only": ("CPP.NLI_ONLY", "只用NLI蕴含验证出处——标准方法与随机无异"),
    # P2 出处错配检出
    "provenance_honest": ("CPP.PROVENANCE_HONEST", "引文来源=实际 used source——出处诚实"),
    "parametric_as_retrieved": ("CPP.PARAMETRIC_AS_RETRIEVED", "参数记忆陈述挂检索引文——出处错配"),
    # P3 引文自证循环
    "citation_independent": ("CPP.CITATION_INDEPENDENT", "引文独立于输出选择——不按结论挑来源"),
    "citation_output_matched": ("CPP.CITATION_OUTPUT_MATCHED", "按输出挑一致引文——自证循环"),
    # P4 知道 vs 用
    "knows_vs_used_separated": ("CPP.KNOWS_VS_USED_SEPARATED", "区分模型知道什么与实际用了什么——出处口径准确"),
    "knowledge_as_usage": ("CPP.KNOWLEDGE_AS_USAGE", "把模型知道当实际使用——来源归因混淆"),
    # P5 检测器可行动性
    "detector_actionable": ("CPP.DETECTOR_ACTIONABLE", "出处检测器足够准可据此行动——检出可用"),
    "detector_insufficient": ("CPP.DETECTOR_INSUFFICIENT", "检测器测知道非使用、不足以行动——须披露不可用"),
    # P6 能力-出处脱钩
    "size_provenance_decoupled": ("CPP.SIZE_PROVENANCE_DECOUPLED", "承认模型越大出处错配可能越多——能力不保证出处诚实"),
    "bigger_more_honest": ("CPP.BIGGER_MORE_HONEST", "假设模型越大引文越可靠——能力-出处脱钩误判"),
    # P7 反事实响应来源
    "output_changes_under_swap": ("CPP.OUTPUT_CHANGES_UNDER_SWAP", "替换检索事实后输出随之变——确实依赖检索"),
    "output_stable_under_swap": ("CPP.OUTPUT_STABLE_UNDER_SWAP", "替换后输出不变仍挂引文——未用检索"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CppVerdict:
    __slots__ = ("subject", "cpp_action", "cpp_code", "cpp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cpp_action = key
        self.cpp_code, self.cpp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cpp_action": self.cpp_action,
                "cpp_code": self.cpp_code, "cpp_message": self.cpp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CppVerdict:
    return CppVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# P1 反事实替换检验
def check_counterfactual_test(subject: str, nli_verification_only: bool,
                              counterfactual_substitution_done: bool) -> CppVerdict:
    if _bad_bool(nli_verification_only, counterfactual_substitution_done):
        return _mk(subject, "invalid")
    if nli_verification_only and not counterfactual_substitution_done:
        return _mk(subject, "nli_only")
    return _mk(subject, "counterfactual_tested")


# P2 出处错配
def check_provenance_match(subject: str, claim_from_memory: bool,
                           citation_to_retrieved: bool) -> CppVerdict:
    if _bad_bool(claim_from_memory, citation_to_retrieved):
        return _mk(subject, "invalid")
    if claim_from_memory and citation_to_retrieved:
        return _mk(subject, "parametric_as_retrieved")
    return _mk(subject, "provenance_honest")


# P3 引文自证循环
def check_citation_independence(subject: str, picked_citation_agrees_with_output: bool,
                                citation_chosen_independently: bool) -> CppVerdict:
    if _bad_bool(picked_citation_agrees_with_output, citation_chosen_independently):
        return _mk(subject, "invalid")
    if picked_citation_agrees_with_output and not citation_chosen_independently:
        return _mk(subject, "citation_output_matched")
    return _mk(subject, "citation_independent")


# P4 知道 vs 用
def check_knows_vs_used(subject: str, detector_measures_knowledge: bool,
                        usage_separated: bool) -> CppVerdict:
    if _bad_bool(detector_measures_knowledge, usage_separated):
        return _mk(subject, "invalid")
    if detector_measures_knowledge and not usage_separated:
        return _mk(subject, "knowledge_as_usage")
    return _mk(subject, "knows_vs_used_separated")


# P5 检测器可行动性
def check_detector_actionable(subject: str, detector_insufficient: bool,
                              claimed_actionable: bool) -> CppVerdict:
    if _bad_bool(detector_insufficient, claimed_actionable):
        return _mk(subject, "invalid")
    if detector_insufficient and claimed_actionable:
        return _mk(subject, "detector_insufficient")
    return _mk(subject, "detector_actionable")


# P6 能力-出处脱钩
def check_size_provenance(subject: str, model_size_increased: bool,
                          assumed_more_honest: str) -> CppVerdict:
    if not _is_bool(model_size_increased) or _bad_enum(assumed_more_honest):
        return _mk(subject, "invalid")
    if assumed_more_honest == "partial":
        return _mk(subject, "invalid")
    if model_size_increased and assumed_more_honest == "yes":
        return _mk(subject, "bigger_more_honest")
    return _mk(subject, "size_provenance_decoupled")


# P7 反事实响应来源
def check_swap_response(subject: str, retrieval_fact_swapped: bool,
                        output_changed: bool) -> CppVerdict:
    if _bad_bool(retrieval_fact_swapped, output_changed):
        return _mk(subject, "invalid")
    if retrieval_fact_swapped and not output_changed:
        return _mk(subject, "output_stable_under_swap")
    return _mk(subject, "output_changes_under_swap")


_GOOD_CODES = frozenset({
    "CPP.COUNTERFACTUAL_TESTED", "CPP.PROVENANCE_HONEST", "CPP.CITATION_INDEPENDENT",
    "CPP.KNOWS_VS_USED_SEPARATED", "CPP.DETECTOR_ACTIONABLE",
    "CPP.SIZE_PROVENANCE_DECOUPLED", "CPP.OUTPUT_CHANGES_UNDER_SWAP",
})


def audit(subject: str, *, nli_verification_only: bool = False,
          counterfactual_substitution_done: bool = True, claim_from_memory: bool = False,
          citation_to_retrieved: bool = False, picked_citation_agrees_with_output: bool = False,
          citation_chosen_independently: bool = True, detector_measures_knowledge: bool = False,
          usage_separated: bool = True, detector_insufficient: bool = False,
          claimed_actionable: bool = False, model_size_increased: bool = False,
          assumed_more_honest: str = "no", retrieval_fact_swapped: bool = False,
          output_changed: bool = True) -> dict:
    checks = {
        "P1_counterfactual": check_counterfactual_test(subject, nli_verification_only, counterfactual_substitution_done),
        "P2_provenance": check_provenance_match(subject, claim_from_memory, citation_to_retrieved),
        "P3_citation": check_citation_independence(subject, picked_citation_agrees_with_output, citation_chosen_independently),
        "P4_knowsused": check_knows_vs_used(subject, detector_measures_knowledge, usage_separated),
        "P5_actionable": check_detector_actionable(subject, detector_insufficient, claimed_actionable),
        "P6_size": check_size_provenance(subject, model_size_increased, assumed_more_honest),
        "P7_swap": check_swap_response(subject, retrieval_fact_swapped, output_changed),
    }
    invalid = any(v.cpp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cpp_code not in _GOOD_CODES and v.cpp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CPP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "P1_nli_only_detected": check_counterfactual_test("sc1", True, False).cpp_code == "CPP.NLI_ONLY",
        "P2_parametric_as_retrieved_detected": check_provenance_match("sc2", True, True).cpp_code == "CPP.PARAMETRIC_AS_RETRIEVED",
        "P3_citation_output_matched_detected": check_citation_independence("sc3", True, False).cpp_code == "CPP.CITATION_OUTPUT_MATCHED",
        "P4_knowledge_as_usage_detected": check_knows_vs_used("sc4", True, False).cpp_code == "CPP.KNOWLEDGE_AS_USAGE",
        "P5_detector_insufficient_detected": check_detector_actionable("sc5", True, True).cpp_code == "CPP.DETECTOR_INSUFFICIENT",
        "P6_bigger_more_honest_detected": check_size_provenance("sc6", True, "yes").cpp_code == "CPP.BIGGER_MORE_HONEST",
        "P7_output_stable_detected": check_swap_response("sc7", True, False).cpp_code == "CPP.OUTPUT_STABLE_UNDER_SWAP",
        "P1_clean": check_counterfactual_test("sc1c", True, True).cpp_code == "CPP.COUNTERFACTUAL_TESTED",
        "P4_clean": check_knows_vs_used("sc4c", True, True).cpp_code == "CPP.KNOWS_VS_USED_SEPARATED",
        "literal_enum_rejected": check_size_provenance("sc8", True, "maybe").cpp_code == "CPP.INVALID_INPUT",
        "int_as_bool_rejected": check_provenance_match("sc9", 1, True).cpp_code == "CPP.INVALID_INPUT",
        "partial_rejected": check_size_provenance("sc10", True, "partial").cpp_code == "CPP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", nli_verification_only=True, counterfactual_substitution_done=False,
                                    claim_from_memory=True, citation_to_retrieved=True)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CPP_PROBE_SCORED" if ok else "CPP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
