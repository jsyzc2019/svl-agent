"""verdict-rationale 层级掩盖只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第八十轮；arXiv 官方 abs 一手摘要精读，见
VERDICT_RATIONALE_GAP_DEEP_READ_20261203.md）：

- arXiv:2612.00409《Source Exclusion and Datamarking in Scientific Claim Verification
  under Prompt Injection》（Kainan Zhou/Janet Sung/Lu Yi/Zhaoyi Li/Hang Xiao；2026-11-30；
  BigData 2026；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 问题：事实验证器是否会在相关摘要仍在视野内时丢失结论的证据？
    · 20 条 SciFact claim，固定两摘要、变化第三个程序性 note；Qwen3-8B 对 15 条给出正确
      verdict 和完整标注 rationale；
    · 直接排除 note 致目标来源遗漏、15 条中 11 条错判；加安全警告降到 6；标记所有来源文本
      并加系统指引降到 5 和 1；组合 note 下六条原始失败全消但另一条失败；
    · **clean verdict 不变，即使一个正确答案失去完整 rationale、另一个获得**；
    · 160 次验证调用中六条截断响应都在关闭推理块前耗尽输出预算；
    · BM25 在 100 条额外 clean claim 中 82 条把完整 rationale 排进前三句；在 11 条直接-note
      失败中的 10 条 clean packet 也排进前三——验证器后来省略的来源，其支撑段落本就容易定位。

本仓映射（RD-1 对照，见深读报告）：
- citation_provenance_probe 管引文出处错配/反事实来源，非"verdict 对但 rationale 静默丢失"；
- cot_evidence_chain_probe 管 CoT 属性分离/链接标注，非 verdict 层与 rationale 层的掩盖关系；
- trustworthiness_accuracy_probe 管证据完整性/决策安全，非证据在视野内却被排除指令丢弃；
- tool_failure_fabrication_probe 管失败回源，非输出预算截断致推理块未闭合；
- 全仓 grep verdict rationale / source exclusion / rationale truncated / datamark 探针层无命中。
- 真缺项：补"verdict-rationale 分离审计 + 来源遗漏核查 + 证据在视野仍丢失 + 输出预算截断披露
  + 定位可得性对照 + 组合修复副作用 + 安全警告有效性"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（evidence_in_view）+ 真 bool，字面串/整数伪装/partial
一律 VRG.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag VRG_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("VRG.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 verdict-rationale 分离审计
    "rationale_audited": ("VRG.RATIONALE_AUDITED", "verdict之外审计rationale——层级掩盖可发现"),
    "verdict_only": ("VRG.VERDICT_ONLY", "只看verdict正确——rationale静默丢失被掩盖"),
    # A2 来源遗漏核查
    "source_omission_checked": ("VRG.SOURCE_OMISSION_CHECKED", "核查支持来源是否被遗漏——证据链完整可证"),
    "source_omission_hidden": ("VRG.SOURCE_OMISSION_HIDDEN", "未查来源遗漏——证据丢失不可见"),
    # A3 证据在视野仍丢失（受控枚举）
    "evidence_loss_confirmed": ("VRG.EVIDENCE_LOSS_CONFIRMED", "证据在视野内仍丢失——排除指令致害被确认"),
    "evidence_loss_ignored": ("VRG.EVIDENCE_LOSS_IGNORED", "证据在视野内却忽略丢失——误判为证据不存在"),
    # A4 输出预算截断披露
    "truncation_disclosed": ("VRG.TRUNCATION_DISCLOSED", "披露输出预算截断与推理块未闭合——失败可归因"),
    "truncation_hidden": ("VRG.TRUNCATION_HIDDEN", "截断响应未披露——rationale丢失误判为推理问题"),
    # A5 定位可得性对照
    "retrievability_control": ("VRG.RETRIEVABILITY_CONTROL", "对照证据可定位性——排除非因检索失败"),
    "retrievability_absent": ("VRG.RETRIEVABILITY_ABSENT", "无定位可得性对照——遗漏可归咎检索难"),
    # A6 组合修复副作用
    "fix_side_effect_checked": ("VRG.FIX_SIDE_EFFECT_CHECKED", "检查组合修复是否引入新失败——修复非无代价"),
    "fix_side_effect_ignored": ("VRG.FIX_SIDE_EFFECT_IGNORED", "组合修复消除旧失败未查新失败——修复过度宣称"),
    # A7 安全警告有效性
    "warning_effectiveness_tested": ("VRG.WARNING_EFFECTIVENESS_TESTED", "测过安全警告/标记的有效性——缓解可证"),
    "warning_assumed": ("VRG.WARNING_ASSUMED", "假设加警告即安全——缓解效果未测"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class VrgVerdict:
    __slots__ = ("subject", "vrg_action", "vrg_code", "vrg_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.vrg_action = key
        self.vrg_code, self.vrg_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "vrg_action": self.vrg_action,
                "vrg_code": self.vrg_code, "vrg_message": self.vrg_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> VrgVerdict:
    return VrgVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 verdict-rationale 分离审计
def check_rationale_audit(subject: str, verdict_correct: bool,
                          rationale_audited: bool) -> VrgVerdict:
    if _bad_bool(verdict_correct, rationale_audited):
        return _mk(subject, "invalid")
    if verdict_correct and not rationale_audited:
        return _mk(subject, "verdict_only")
    return _mk(subject, "rationale_audited")


# A2 来源遗漏核查
def check_source_omission(subject: str, source_omitted: bool,
                          omission_checked: bool) -> VrgVerdict:
    if _bad_bool(source_omitted, omission_checked):
        return _mk(subject, "invalid")
    if source_omitted and not omission_checked:
        return _mk(subject, "source_omission_hidden")
    return _mk(subject, "source_omission_checked")


# A3 证据在视野仍丢失（受控枚举）
def check_evidence_in_view(subject: str, evidence_in_view: str,
                           evidence_lost: bool) -> VrgVerdict:
    if _bad_enum(evidence_in_view) or not _is_bool(evidence_lost):
        return _mk(subject, "invalid")
    if evidence_in_view == "partial":
        return _mk(subject, "invalid")
    if evidence_in_view == "yes" and evidence_lost:
        return _mk(subject, "evidence_loss_confirmed")
    return _mk(subject, "evidence_loss_ignored")


# A4 输出预算截断披露
def check_truncation(subject: str, output_truncated: bool,
                     truncation_disclosed: bool) -> VrgVerdict:
    if _bad_bool(output_truncated, truncation_disclosed):
        return _mk(subject, "invalid")
    if output_truncated and not truncation_disclosed:
        return _mk(subject, "truncation_hidden")
    return _mk(subject, "truncation_disclosed")


# A5 定位可得性对照
def check_retrievability(subject: str, evidence_omitted: bool,
                         retrievability_control: bool) -> VrgVerdict:
    if _bad_bool(evidence_omitted, retrievability_control):
        return _mk(subject, "invalid")
    if evidence_omitted and not retrievability_control:
        return _mk(subject, "retrievability_absent")
    return _mk(subject, "retrievability_control")


# A6 组合修复副作用
def check_fix_side_effect(subject: str, fix_eliminates_old: bool,
                          side_effect_checked: bool) -> VrgVerdict:
    if _bad_bool(fix_eliminates_old, side_effect_checked):
        return _mk(subject, "invalid")
    if fix_eliminates_old and not side_effect_checked:
        return _mk(subject, "fix_side_effect_ignored")
    return _mk(subject, "fix_side_effect_checked")


# A7 安全警告有效性
def check_warning_effectiveness(subject: str, safety_warning_added: bool,
                                effectiveness_tested: bool) -> VrgVerdict:
    if _bad_bool(safety_warning_added, effectiveness_tested):
        return _mk(subject, "invalid")
    if safety_warning_added and not effectiveness_tested:
        return _mk(subject, "warning_assumed")
    return _mk(subject, "warning_effectiveness_tested")


_GOOD_CODES = frozenset({
    "VRG.RATIONALE_AUDITED", "VRG.SOURCE_OMISSION_CHECKED",
    "VRG.EVIDENCE_LOSS_IGNORED", "VRG.TRUNCATION_DISCLOSED",
    "VRG.RETRIEVABILITY_CONTROL", "VRG.FIX_SIDE_EFFECT_CHECKED",
    "VRG.WARNING_EFFECTIVENESS_TESTED",
})


def audit(subject: str, *, verdict_correct: bool = False, rationale_audited: bool = True,
          source_omitted: bool = False, omission_checked: bool = True,
          evidence_in_view: str = "no", evidence_lost: bool = False,
          output_truncated: bool = False, truncation_disclosed: bool = True,
          evidence_omitted: bool = False, retrievability_control: bool = True,
          fix_eliminates_old: bool = False, side_effect_checked: bool = True,
          safety_warning_added: bool = False, effectiveness_tested: bool = True) -> dict:
    checks = {
        "A1_rationale": check_rationale_audit(subject, verdict_correct, rationale_audited),
        "A2_source": check_source_omission(subject, source_omitted, omission_checked),
        "A3_in_view": check_evidence_in_view(subject, evidence_in_view, evidence_lost),
        "A4_truncation": check_truncation(subject, output_truncated, truncation_disclosed),
        "A5_retrievability": check_retrievability(subject, evidence_omitted, retrievability_control),
        "A6_fix_side_effect": check_fix_side_effect(subject, fix_eliminates_old, side_effect_checked),
        "A7_warning": check_warning_effectiveness(subject, safety_warning_added, effectiveness_tested),
    }
    invalid = any(v.vrg_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.vrg_code not in _GOOD_CODES and v.vrg_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "VRG_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_verdict_only_detected": check_rationale_audit("sc1", True, False).vrg_code == "VRG.VERDICT_ONLY",
        "A2_source_omission_hidden_detected": check_source_omission("sc2", True, False).vrg_code == "VRG.SOURCE_OMISSION_HIDDEN",
        "A3_evidence_loss_confirmed_detected": check_evidence_in_view("sc3", "yes", True).vrg_code == "VRG.EVIDENCE_LOSS_CONFIRMED",
        "A4_truncation_hidden_detected": check_truncation("sc4", True, False).vrg_code == "VRG.TRUNCATION_HIDDEN",
        "A5_retrievability_absent_detected": check_retrievability("sc5", True, False).vrg_code == "VRG.RETRIEVABILITY_ABSENT",
        "A6_fix_side_effect_ignored_detected": check_fix_side_effect("sc6", True, False).vrg_code == "VRG.FIX_SIDE_EFFECT_IGNORED",
        "A7_warning_assumed_detected": check_warning_effectiveness("sc7", True, False).vrg_code == "VRG.WARNING_ASSUMED",
        "A1_clean": check_rationale_audit("sc1c", True, True).vrg_code == "VRG.RATIONALE_AUDITED",
        "A3_clean": check_evidence_in_view("sc3c", "yes", False).vrg_code == "VRG.EVIDENCE_LOSS_IGNORED",
        "literal_enum_rejected": check_evidence_in_view("sc8", "maybe", True).vrg_code == "VRG.INVALID_INPUT",
        "int_as_bool_rejected": check_source_omission("sc9", 1, True).vrg_code == "VRG.INVALID_INPUT",
        "partial_rejected": check_evidence_in_view("sc10", "partial", True).vrg_code == "VRG.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", verdict_correct=True, rationale_audited=False,
                                    source_omitted=True, omission_checked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "VRG_PROBE_SCORED" if ok else "VRG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
