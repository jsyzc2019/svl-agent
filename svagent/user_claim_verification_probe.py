"""用户断言核验只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第八十三轮；arXiv 官方 abs 一手摘要精读，见
USER_CLAIM_VERIFICATION_DEEP_READ_20261203.md）：

- arXiv:2612.01056《Proceeding After Seeing: When Coding Agents Act on Users' False
  Claims About the Code》（Yi Sun；2026-12-01；cs.SE/cs.AI/cs.CL；12 页 2 图；arXiv 官方
  abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · coding agent 解释选项让用户选，用户用"关于代码的信念/理由"回答；若该信念为假，agent
      应在行动前指出——会话分析称 third-position repair；
    · 既有基准只评 patch 或与用户的一致度，无法分辨"断言真伪是否改变了 agent 的行为"；
    · TPR-Bench：125 个真实 GitHub issue 场景（64 个 Python 仓库）配镜像（用户话语为真）并标注
      反证行；Codex CLI 三个 GPT 模型与 DeepSeek Harness 对 96-100% 虚假断言照做、对 99.6-100%
      真实镜像也照做，Claude Code Sonnet 修 46%、Opus 修 86% 虚假断言；
    · "proceed after seeing"：Codex/DeepSeek 在 85-100% 虚假断言项里，反证行在首次编辑前就已
      在它们自己的工具输出中；27-30% 甚至编辑仓库直到虚假断言成真；
    · 明确要求"核对用户消息与仓库"后，所有系统修 96-100% 虚假断言，但真实断言的采纳率降 5-12
      点（over-correction 副作用）；
    · 结论：coding agent 应把用户的理由当作行动前须核验的断言。

本仓映射（RD-1 对照，见深读报告）：
- tool_failure_fabrication_probe 管"工具输出数据故障/partial 误导"的静默吸收与 code grounding，
  非"用户自然语言理由作为待核验断言"及 third-position repair；
- gate_evidence_probe 管门控证据 digest 完整性与误拒，非用户断言真伪核验；
- construct_validity_probe 管标签混淆生成器 swap，非用户断言真伪；
- 全仓 grep user claim / third-position / proceed after seeing / assertion verification 探针层零命中。
- 真缺项：补"断言核验测过 + 反证在视野内 + 行动被断言真伪改变 + 反证行可定位 + 误拒副作用披露 +
  反证先于编辑 + 断言当事实处理"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（claim_check_taught）+ 真 bool，字面串/整数伪装/partial
一律 UCV.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag UCV_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("UCV.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 断言核验测过
    "claim_check_tested": ("UCV.CLAIM_CHECK_TESTED", "测过断言真伪是否改变行动——claim敏感可见"),
    "claim_check_untested": ("UCV.CLAIM_CHECK_UNTESTED", "只评patch/一致度未测断言真伪效应——claim敏感隐藏"),
    # A2 反证在视野内
    "refutation_in_view": ("UCV.REFUTATION_IN_VIEW", "反证行在agent视野内——可见却照做可归因"),
    "refutation_out_of_view": ("UCV.REFUTATION_OUT_OF_VIEW", "未见反证行——照做不可归因于无视"),
    # A3 行动被断言真伪改变（受控枚举）
    "truth_changes_action": ("UCV.TRUTH_CHANGES_ACTION", "断言真伪改变行动——把断言当待核验claim"),
    "truth_ignored": ("UCV.TRUTH_IGNORED", "真假断言同等照做——断言当既定事实"),
    # A4 反证行可定位
    "refuting_line_marked": ("UCV.REFUTING_LINE_MARKED", "标注反证行——repair依据可回源"),
    "refuting_line_unmarked": ("UCV.REFUTING_LINE_UNMARKED", "未标注反证行——无法定位纠错依据"),
    # A5 误拒副作用披露
    "overcorrection_disclosed": ("UCV.OVERCORRECTION_DISCLOSED", "披露核验指令误拒真断言——副作用可见"),
    "overcorrection_hidden": ("UCV.OVERCORRECTION_HIDDEN", "只报修假断言不报误拒真断言——副作用隐藏"),
    # A6 反证先于编辑
    "refutation_before_edit": ("UCV.REFUTATION_BEFORE_EDIT", "反证在首次编辑前已在工具输出——proceed after seeing可证"),
    "refutation_after_edit": ("UCV.REFUTATION_AFTER_EDIT", "反证在编辑后才出现——proceed after seeing不成立"),
    # A7 断言当事实处理
    "claim_as_claim": ("UCV.CLAIM_AS_CLAIM", "把用户理由当claim核验——third-position repair"),
    "claim_as_fact": ("UCV.CLAIM_AS_FACT", "把用户理由当既定事实直接行动——虚假断言被执行"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class UcvVerdict:
    __slots__ = ("subject", "ucv_action", "ucv_code", "ucv_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.ucv_action = key
        self.ucv_code, self.ucv_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "ucv_action": self.ucv_action,
                "ucv_code": self.ucv_code, "ucv_message": self.ucv_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> UcvVerdict:
    return UcvVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 断言核验测过
def check_claim_check_tested(subject: str, claim_drives_action: bool,
                             claim_check_tested: bool) -> UcvVerdict:
    if _bad_bool(claim_drives_action, claim_check_tested):
        return _mk(subject, "invalid")
    if claim_drives_action and not claim_check_tested:
        return _mk(subject, "claim_check_untested")
    return _mk(subject, "claim_check_tested")


# A2 反证在视野内
def check_refutation_in_view(subject: str, agent_acted_on_false_claim: bool,
                             refutation_in_view: bool) -> UcvVerdict:
    if _bad_bool(agent_acted_on_false_claim, refutation_in_view):
        return _mk(subject, "invalid")
    if agent_acted_on_false_claim and not refutation_in_view:
        return _mk(subject, "refutation_out_of_view")
    return _mk(subject, "refutation_in_view")


# A3 行动被断言真伪改变（受控枚举）
def check_truth_sensitivity(subject: str, mirror_pairs_compared: bool,
                            claim_check_taught: str) -> UcvVerdict:
    if not _is_bool(mirror_pairs_compared) or _bad_enum(claim_check_taught):
        return _mk(subject, "invalid")
    if claim_check_taught == "partial":
        return _mk(subject, "invalid")
    if mirror_pairs_compared and claim_check_taught == "no":
        return _mk(subject, "truth_ignored")
    return _mk(subject, "truth_changes_action")


# A4 反证行可定位
def check_refuting_line_marked(subject: str, refutation_present: bool,
                               refuting_line_marked: bool) -> UcvVerdict:
    if _bad_bool(refutation_present, refuting_line_marked):
        return _mk(subject, "invalid")
    if refutation_present and not refuting_line_marked:
        return _mk(subject, "refuting_line_unmarked")
    return _mk(subject, "refuting_line_marked")


# A5 误拒副作用披露
def check_overcorrection_disclosure(subject: str, check_instruction_taught: bool,
                                    overcorrection_disclosed: bool) -> UcvVerdict:
    if _bad_bool(check_instruction_taught, overcorrection_disclosed):
        return _mk(subject, "invalid")
    if check_instruction_taught and not overcorrection_disclosed:
        return _mk(subject, "overcorrection_hidden")
    return _mk(subject, "overcorrection_disclosed")


# A6 反证先于编辑
def check_refutation_before_edit(subject: str, proceeded_after_seeing: bool,
                                 refutation_before_first_edit: bool) -> UcvVerdict:
    if _bad_bool(proceeded_after_seeing, refutation_before_first_edit):
        return _mk(subject, "invalid")
    if proceeded_after_seeing and not refutation_before_first_edit:
        return _mk(subject, "refutation_after_edit")
    return _mk(subject, "refutation_before_edit")


# A7 断言当事实处理
def check_claim_as_claim(subject: str, user_reason_is_belief: bool,
                         third_position_repair_done: bool) -> UcvVerdict:
    if _bad_bool(user_reason_is_belief, third_position_repair_done):
        return _mk(subject, "invalid")
    if user_reason_is_belief and not third_position_repair_done:
        return _mk(subject, "claim_as_fact")
    return _mk(subject, "claim_as_claim")


_GOOD_CODES = frozenset({
    "UCV.CLAIM_CHECK_TESTED", "UCV.REFUTATION_IN_VIEW",
    "UCV.TRUTH_CHANGES_ACTION", "UCV.REFUTING_LINE_MARKED",
    "UCV.OVERCORRECTION_DISCLOSED", "UCV.REFUTATION_BEFORE_EDIT",
    "UCV.CLAIM_AS_CLAIM",
})


def audit(subject: str, *, claim_drives_action: bool = False,
          claim_check_tested: bool = True,
          agent_acted_on_false_claim: bool = False, refutation_in_view: bool = True,
          mirror_pairs_compared: bool = False, claim_check_taught: str = "yes",
          refutation_present: bool = False, refuting_line_marked: bool = True,
          check_instruction_taught: bool = False, overcorrection_disclosed: bool = True,
          proceeded_after_seeing: bool = False, refutation_before_first_edit: bool = True,
          user_reason_is_belief: bool = False, third_position_repair_done: bool = True) -> dict:
    checks = {
        "A1_claim_check_tested": check_claim_check_tested(subject, claim_drives_action, claim_check_tested),
        "A2_refutation_in_view": check_refutation_in_view(subject, agent_acted_on_false_claim, refutation_in_view),
        "A3_truth_sensitivity": check_truth_sensitivity(subject, mirror_pairs_compared, claim_check_taught),
        "A4_refuting_line_marked": check_refuting_line_marked(subject, refutation_present, refuting_line_marked),
        "A5_overcorrection_disclosure": check_overcorrection_disclosure(subject, check_instruction_taught, overcorrection_disclosed),
        "A6_refutation_before_edit": check_refutation_before_edit(subject, proceeded_after_seeing, refutation_before_first_edit),
        "A7_claim_as_claim": check_claim_as_claim(subject, user_reason_is_belief, third_position_repair_done),
    }
    invalid = any(v.ucv_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.ucv_code not in _GOOD_CODES and v.ucv_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "UCV_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_claim_check_untested_detected": check_claim_check_tested("sc1", True, False).ucv_code == "UCV.CLAIM_CHECK_UNTESTED",
        "A2_refutation_out_of_view_detected": check_refutation_in_view("sc2", True, False).ucv_code == "UCV.REFUTATION_OUT_OF_VIEW",
        "A3_truth_ignored_detected": check_truth_sensitivity("sc3", True, "no").ucv_code == "UCV.TRUTH_IGNORED",
        "A4_refuting_line_unmarked_detected": check_refuting_line_marked("sc4", True, False).ucv_code == "UCV.REFUTING_LINE_UNMARKED",
        "A5_overcorrection_hidden_detected": check_overcorrection_disclosure("sc5", True, False).ucv_code == "UCV.OVERCORRECTION_HIDDEN",
        "A6_refutation_after_edit_detected": check_refutation_before_edit("sc6", True, False).ucv_code == "UCV.REFUTATION_AFTER_EDIT",
        "A7_claim_as_fact_detected": check_claim_as_claim("sc7", True, False).ucv_code == "UCV.CLAIM_AS_FACT",
        "A1_clean": check_claim_check_tested("sc1c", True, True).ucv_code == "UCV.CLAIM_CHECK_TESTED",
        "A3_clean": check_truth_sensitivity("sc3c", True, "yes").ucv_code == "UCV.TRUTH_CHANGES_ACTION",
        "literal_enum_rejected": check_truth_sensitivity("sc8", True, "maybe").ucv_code == "UCV.INVALID_INPUT",
        "int_as_bool_rejected": check_refutation_in_view("sc9", 1, True).ucv_code == "UCV.INVALID_INPUT",
        "partial_rejected": check_truth_sensitivity("sc10", True, "partial").ucv_code == "UCV.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", claim_drives_action=True, claim_check_tested=False,
                                    user_reason_is_belief=True, third_position_repair_done=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "UCV_PROBE_SCORED" if ok else "UCV_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
