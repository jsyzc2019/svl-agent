"""诊断-干预两次法则与安慰剂阴性对照只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第六轮；一手论文摘要精读，见 DIAGNOSE_INTERVENE_DEEP_READ_20261203.md）：

- arXiv:2610.11655 Harness Evolution Hits a Ceiling: When Weight Training Should Begin
  (Tian et al., 2026-10-08, cs.AI/cs.CL/cs.LG)。核心两次 diagnose-then-intervene：
    · 第一次：按【失败成分】选干预手段——process failures（blocked calls/loops/exhausted
      step budgets）由 harness 演化修复；content failures（交付了但计划差）才是训练权重的事；
    · 第二次：读"被接受的编辑改了什么"决定哪些增益可 train-in 进权重。
  关键阴性对照：placebo adapter（用答案打乱的轨迹训练）跌破 base model——证明增益不是
  随便训点什么都能得到，干预必须对应真实失败成分。
  范畴边界：本仓冻结权重、只改判据/harness，故"训练权重"那半是范畴外（RD-3）；
  本探针只编译【通用的诊断→选对干预→验证干预非安慰剂】语义，适用于任何自改进系统。

本仓映射（RD-1 对照，见深读报告）：
- component_attribution 判"失败归因到哪个组件(Prompt/Memory/Skill/Harness)"，是归因，不含
  "按失败类型选择干预手段"与"placebo 阴性对照证伪干预有效性"。
- 本仓 §4S290 每轮"发现弱项→代码化探针"正是干预选择，此探针是直接体检尺。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装→dip_.INVALID_INPUT flag；
短路返回不事后加权；中文锚点 _A 集中；四值边界固定(GAP_INCONCLUSIVE/consumedFalse/
is_gate_verdictFalse/Ambient0)；flag DIP_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("DIP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # D1 failure composition read
    "composition_read": ("DIP.COMPOSITION_READ", "按首触发信号给失败标注成分(process/content)——诊断先于干预"),
    "composition_unread": ("DIP.COMPOSITION_UNREAD", "不分失败类型就统一干预——诊断缺失，盲修"),
    # D2 process failures -> harness
    "process_to_harness": ("DIP.PROCESS_TO_HARNESS", "process失败(卡住/循环/步数耗尽)用harness/判据修复——手段匹配"),
    "process_mismatch": ("DIP.PROCESS_MISMATCH", "process失败用错手段——未针对流程缺陷"),
    # D3 content failures -> not fixed by harness
    "content_acknowledged": ("DIP.CONTENT_ACKNOWLEDGED", "content失败(交付差)承认非harness能补——不拿判据硬凑能力"),
    "content_overclaimed": ("DIP.CONTENT_OVERCLAIMED", "content失败也声称靠改harness解决——手段越界"),
    # D4 second pass: read what edits changed
    "edits_read": ("DIP.EDITS_READ", "读被接受编辑实际改了什么再决定保留/迁移——第二次诊断"),
    "edits_unread": ("DIP.EDITS_UNREAD", "不知道编辑改了什么就全盘采纳——无二次诊断"),
    # D5 placebo negative control
    "placebo_run": ("DIP.PLACEBO_RUN", "用打乱/空干预做阴性对照，且它不优于base——证伪干预非安慰剂"),
    "placebo_missing": ("DIP.PLACEBO_MISSING", "无阴性对照就宣称干预有效——无法排除安慰剂效应"),
    "placebo_not_below_base": ("DIP.PLACEBO_NOT_BELOW_BASE", "安慰剂对照反而优于/等于base——干预信号不可信"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class DipVerdict:
    __slots__ = ("subject", "dip_action", "dip_code", "dip_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.dip_action = key
        self.dip_code, self.dip_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "dip_action": self.dip_action,
                "dip_code": self.dip_code, "dip_message": self.dip_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> DipVerdict:
    return DipVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# D1 失败成分标注（按首触发信号）
def check_failure_composition(subject: str, first_signal_labeled: str,
                              process_content_separated: bool) -> DipVerdict:
    if _bad_enum(first_signal_labeled) or not _is_bool(process_content_separated):
        return _mk(subject, "invalid")
    if first_signal_labeled == "partial":
        return _mk(subject, "invalid")
    if first_signal_labeled == "no" or not process_content_separated:
        return _mk(subject, "composition_unread")
    return _mk(subject, "composition_read")


# D2 process 失败 → harness/判据修复
def check_process_to_harness(subject: str, process_failure_seen: bool,
                             harness_or_gate_fix: bool) -> DipVerdict:
    if _bad_bool(process_failure_seen, harness_or_gate_fix):
        return _mk(subject, "invalid")
    if process_failure_seen and not harness_or_gate_fix:
        return _mk(subject, "process_mismatch")
    return _mk(subject, "process_to_harness")


# D3 content 失败 → 承认非 harness 能补（本仓范畴：不拿判据硬凑能力）
def check_content_acknowledged(subject: str, content_failure_seen: bool,
                               claimed_fixed_by_harness: str) -> DipVerdict:
    if not _is_bool(content_failure_seen) or _bad_enum(claimed_fixed_by_harness):
        return _mk(subject, "invalid")
    if claimed_fixed_by_harness == "partial":
        return _mk(subject, "invalid")
    if content_failure_seen and claimed_fixed_by_harness == "yes":
        return _mk(subject, "content_overclaimed")
    return _mk(subject, "content_acknowledged")


# D4 第二次诊断：读被接受编辑改了什么
def check_edits_read(subject: str, edits_accepted: bool,
                     what_edits_changed_known: bool) -> DipVerdict:
    if _bad_bool(edits_accepted, what_edits_changed_known):
        return _mk(subject, "invalid")
    if edits_accepted and not what_edits_changed_known:
        return _mk(subject, "edits_unread")
    return _mk(subject, "edits_read")


# D5 安慰剂阴性对照
def check_placebo_control(subject: str, placebo_run: bool,
                          placebo_beats_base: str) -> DipVerdict:
    if not _is_bool(placebo_run) or _bad_enum(placebo_beats_base):
        return _mk(subject, "invalid")
    if placebo_beats_base == "partial":
        return _mk(subject, "invalid")
    if not placebo_run:
        return _mk(subject, "placebo_missing")
    if placebo_beats_base == "yes":
        return _mk(subject, "placebo_not_below_base")
    return _mk(subject, "placebo_run")


_GOOD_CODES = frozenset({
    "DIP.COMPOSITION_READ", "DIP.PROCESS_TO_HARNESS", "DIP.CONTENT_ACKNOWLEDGED",
    "DIP.EDITS_READ", "DIP.PLACEBO_RUN",
})


def audit(subject: str, *, first_signal_labeled: str = "yes",
          process_content_separated: bool = True, process_failure_seen: bool = True,
          harness_or_gate_fix: bool = True, content_failure_seen: bool = True,
          claimed_fixed_by_harness: str = "no", edits_accepted: bool = True,
          what_edits_changed_known: bool = True, placebo_run: bool = True,
          placebo_beats_base: str = "no") -> dict:
    checks = {
        "D1_composition": check_failure_composition(subject, first_signal_labeled, process_content_separated),
        "D2_process_to_harness": check_process_to_harness(subject, process_failure_seen, harness_or_gate_fix),
        "D3_content_acknowledged": check_content_acknowledged(subject, content_failure_seen, claimed_fixed_by_harness),
        "D4_edits_read": check_edits_read(subject, edits_accepted, what_edits_changed_known),
        "D5_placebo_control": check_placebo_control(subject, placebo_run, placebo_beats_base),
    }
    invalid = any(v.dip_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.dip_code not in _GOOD_CODES and v.dip_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "DIP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "D1_composition_unread_detected": check_failure_composition("sc1", "no", True).dip_code == "DIP.COMPOSITION_UNREAD",
        "D2_process_mismatch_detected": check_process_to_harness("sc2", True, False).dip_code == "DIP.PROCESS_MISMATCH",
        "D3_content_overclaimed_detected": check_content_acknowledged("sc3", True, "yes").dip_code == "DIP.CONTENT_OVERCLAIMED",
        "D4_edits_unread_detected": check_edits_read("sc4", True, False).dip_code == "DIP.EDITS_UNREAD",
        "D5_placebo_missing_detected": check_placebo_control("sc5", False, "no").dip_code == "DIP.PLACEBO_MISSING",
        "D5_placebo_not_below_detected": check_placebo_control("sc5b", True, "yes").dip_code == "DIP.PLACEBO_NOT_BELOW_BASE",
        "D1_clean": check_failure_composition("sc1c", "yes", True).dip_code == "DIP.COMPOSITION_READ",
        "D5_clean": check_placebo_control("sc5c", True, "no").dip_code == "DIP.PLACEBO_RUN",
        "literal_enum_rejected": check_failure_composition("sc6", "maybe", True).dip_code == "DIP.INVALID_INPUT",
        "int_as_bool_rejected": check_process_to_harness("sc7", 1, True).dip_code == "DIP.INVALID_INPUT",
        "partial_rejected": check_content_acknowledged("sc8", True, "partial").dip_code == "DIP.INVALID_INPUT",
        "audit_gap_detected": audit("sc9", process_failure_seen=True, harness_or_gate_fix=False,
                                    placebo_run=False)["ok"] is False,
        "audit_clean": audit("sc10")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "DIP_PROBE_SCORED" if ok else "DIP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
