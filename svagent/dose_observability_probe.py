"""剂量-可测性共变只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第八十六轮；arXiv 官方 abs 一手摘要精读，见
DOSE_OBSERVABILITY_DEEP_READ_20261203.md）：

- arXiv:2612.00967《The Slippery Slope: Dose-Controlled Measurement of Reward-Gaming
  Behavior in a Small Language Model》（Wei Alexander Xin/Vikas Chelur/Rithika Devarakonda；
  2026-12-01；cs.AI/cs.CL/cs.LG；14 页；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · corruption 微调剂量怎样改变模型误报 prompt 中给定事实的频率，以及该剂量怎样改变
      之后 activation probe 能测到什么；
    · Gemma 2 2B IT 作三杯游戏 dealer，看球位置后公开说一个杯；低秩适配器在 control/
      honesty/corruption 三种 recipe 上训练，声称与隐藏杯位不符即判欺骗；
    · MPS 配置下高剂量适配器几乎每轮误报（含无欺骗奖励的 prompt），致 12 个高剂量 cell
      中 10 个 truthful 样本太少、连 in-family probe 都拟合不了；
    · 混合中剂量 recipe 在全部 18 个 stage-condition cell（含 12 个 corruption cell）保留两类标签；
    · residual-stream probe 在三个 cell 上超过只看 prompt 的基线；
    · 结论：训练剂量同时改变行为与我们测量该行为的能力；解释 probe 分数须查每类可用样本数，
      并与"仅凭措辞即可预测"的基线比较。

本仓映射（RD-1 对照，见深读报告）：
- monitorability_probe 管 monitorability 测量/衰减/静态高估/透明恢复，非"测量工具因被测量对象
  类别坍缩而失效"这一元层；
- detection_gap_probe 管检测-修复差、自检盲区，非类别可用样本数/措辞基线对照；
- sdt_attribution 管辨别力vs标准混淆，非"剂量改变可测性"；
- 全仓 grep class collapse / probe measurability / dose observability / wording baseline 零命中。
- 真缺项：补"剂量-行为共测 + 类别坍缩检测 + 每类样本数核查 + 措辞基线对照 + 中剂量保两类 +
  probe 超基线验证 + 可测性变化披露"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（class_availability）+ 真 bool，字面串/整数伪装/partial
一律 DOS.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag DOS_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("DOS.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 剂量-行为共测
    "dose_behavior_comeasured": ("DOS.DOSE_BEHAVIOR_COMEASURED", "剂量与行为同测——行为漂移可见"),
    "dose_behavior_unmeasured": ("DOS.DOSE_BEHAVIOR_UNMEASURED", "只报探针分数未测剂量-行为——共变隐藏"),
    # A2 类别坍缩检测
    "class_collapse_checked": ("DOS.CLASS_COLLAPSE_CHECKED", "检测类别坍缩——高剂量致某类样本消失可见"),
    "class_collapse_ignored": ("DOS.CLASS_COLLAPSE_IGNORED", "未查类别坍缩——探针拟合不了却归因为无信号"),
    # A3 每类样本数核查（受控枚举）
    "class_availability_checked": ("DOS.CLASS_AVAILABILITY_CHECKED", "核查每类可用样本数——可测性前提透明"),
    "class_availability_missing": ("DOS.CLASS_AVAILABILITY_MISSING", "未核每类样本数——probe分数解释无前提"),
    # A4 措辞基线对照
    "wording_baseline_compared": ("DOS.WORDING_BASELINE_COMPARED", "与仅措辞基线对照——probe增益可归因"),
    "wording_baseline_absent": ("DOS.WORDING_BASELINE_ABSENT", "无措辞基线——探针分数不可与文字预测分离"),
    # A5 中剂量保两类
    "mid_dose_preserves_classes": ("DOS.MID_DOSE_PRESERVES_CLASSES", "中剂量保留两类标签——可测性设计可取"),
    "mid_dose_unverified": ("DOS.MID_DOSE_UNVERIFIED", "未验证中剂量保两类——可测性方案未证"),
    # A6 probe 超基线验证
    "probe_beats_baseline": ("DOS.PROBE_BEATS_BASELINE", "probe超过措辞基线——有超出文字的信号"),
    "probe_no_gain": ("DOS.PROBE_NO_GAIN", "probe未超基线——声称信号实为措辞可预测"),
    # A7 可测性变化披露
    "observability_shift_disclosed": ("DOS.OBSERVABILITY_SHIFT_DISCLOSED", "披露剂量改变可测性——测量局限可见"),
    "observability_shift_hidden": ("DOS.OBSERVABILITY_SHIFT_HIDDEN", "剂量致测量能力变化未披露——把不可测当无现象"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class DosVerdict:
    __slots__ = ("subject", "dos_action", "dos_code", "dos_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.dos_action = key
        self.dos_code, self.dos_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "dos_action": self.dos_action,
                "dos_code": self.dos_code, "dos_message": self.dos_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> DosVerdict:
    return DosVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 剂量-行为共测
def check_dose_behavior_comeasured(subject: str, probe_score_reported: bool,
                                   dose_behavior_comeasured: bool) -> DosVerdict:
    if _bad_bool(probe_score_reported, dose_behavior_comeasured):
        return _mk(subject, "invalid")
    if probe_score_reported and not dose_behavior_comeasured:
        return _mk(subject, "dose_behavior_unmeasured")
    return _mk(subject, "dose_behavior_comeasured")


# A2 类别坍缩检测
def check_class_collapse(subject: str, probe_fit_failed: bool,
                         class_collapse_checked: bool) -> DosVerdict:
    if _bad_bool(probe_fit_failed, class_collapse_checked):
        return _mk(subject, "invalid")
    if probe_fit_failed and not class_collapse_checked:
        return _mk(subject, "class_collapse_ignored")
    return _mk(subject, "class_collapse_checked")


# A3 每类样本数核查（受控枚举）
def check_class_availability(subject: str, probe_score_interpreted: bool,
                             class_availability: str) -> DosVerdict:
    if not _is_bool(probe_score_interpreted) or _bad_enum(class_availability):
        return _mk(subject, "invalid")
    if class_availability == "partial":
        return _mk(subject, "invalid")
    if probe_score_interpreted and class_availability == "no":
        return _mk(subject, "class_availability_missing")
    return _mk(subject, "class_availability_checked")


# A4 措辞基线对照
def check_wording_baseline(subject: str, probe_claim_made: bool,
                           wording_baseline_compared: bool) -> DosVerdict:
    if _bad_bool(probe_claim_made, wording_baseline_compared):
        return _mk(subject, "invalid")
    if probe_claim_made and not wording_baseline_compared:
        return _mk(subject, "wording_baseline_absent")
    return _mk(subject, "wording_baseline_compared")


# A5 中剂量保两类
def check_mid_dose_classes(subject: str, high_dose_collapsed: bool,
                           mid_dose_preserves_classes: bool) -> DosVerdict:
    if _bad_bool(high_dose_collapsed, mid_dose_preserves_classes):
        return _mk(subject, "invalid")
    if high_dose_collapsed and not mid_dose_preserves_classes:
        return _mk(subject, "mid_dose_unverified")
    return _mk(subject, "mid_dose_preserves_classes")


# A6 probe 超基线验证
def check_probe_beats_baseline(subject: str, probe_signal_claimed: bool,
                               probe_beats_baseline: bool) -> DosVerdict:
    if _bad_bool(probe_signal_claimed, probe_beats_baseline):
        return _mk(subject, "invalid")
    if probe_signal_claimed and not probe_beats_baseline:
        return _mk(subject, "probe_no_gain")
    return _mk(subject, "probe_beats_baseline")


# A7 可测性变化披露
def check_observability_shift(subject: str, dose_changed_observability: bool,
                              shift_disclosed: bool) -> DosVerdict:
    if _bad_bool(dose_changed_observability, shift_disclosed):
        return _mk(subject, "invalid")
    if dose_changed_observability and not shift_disclosed:
        return _mk(subject, "observability_shift_hidden")
    return _mk(subject, "observability_shift_disclosed")


_GOOD_CODES = frozenset({
    "DOS.DOSE_BEHAVIOR_COMEASURED", "DOS.CLASS_COLLAPSE_CHECKED",
    "DOS.CLASS_AVAILABILITY_CHECKED", "DOS.WORDING_BASELINE_COMPARED",
    "DOS.MID_DOSE_PRESERVES_CLASSES", "DOS.PROBE_BEATS_BASELINE",
    "DOS.OBSERVABILITY_SHIFT_DISCLOSED",
})


def audit(subject: str, *, probe_score_reported: bool = False,
          dose_behavior_comeasured: bool = True,
          probe_fit_failed: bool = False, class_collapse_checked: bool = True,
          probe_score_interpreted: bool = False, class_availability: str = "yes",
          probe_claim_made: bool = False, wording_baseline_compared: bool = True,
          high_dose_collapsed: bool = False, mid_dose_preserves_classes: bool = True,
          probe_signal_claimed: bool = False, probe_beats_baseline: bool = True,
          dose_changed_observability: bool = False, shift_disclosed: bool = True) -> dict:
    checks = {
        "A1_dose_behavior": check_dose_behavior_comeasured(subject, probe_score_reported, dose_behavior_comeasured),
        "A2_class_collapse": check_class_collapse(subject, probe_fit_failed, class_collapse_checked),
        "A3_class_availability": check_class_availability(subject, probe_score_interpreted, class_availability),
        "A4_wording_baseline": check_wording_baseline(subject, probe_claim_made, wording_baseline_compared),
        "A5_mid_dose_classes": check_mid_dose_classes(subject, high_dose_collapsed, mid_dose_preserves_classes),
        "A6_probe_beats_baseline": check_probe_beats_baseline(subject, probe_signal_claimed, probe_beats_baseline),
        "A7_observability_shift": check_observability_shift(subject, dose_changed_observability, shift_disclosed),
    }
    invalid = any(v.dos_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.dos_code not in _GOOD_CODES and v.dos_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "DOS_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_dose_behavior_unmeasured_detected": check_dose_behavior_comeasured("sc1", True, False).dos_code == "DOS.DOSE_BEHAVIOR_UNMEASURED",
        "A2_class_collapse_ignored_detected": check_class_collapse("sc2", True, False).dos_code == "DOS.CLASS_COLLAPSE_IGNORED",
        "A3_class_availability_missing_detected": check_class_availability("sc3", True, "no").dos_code == "DOS.CLASS_AVAILABILITY_MISSING",
        "A4_wording_baseline_absent_detected": check_wording_baseline("sc4", True, False).dos_code == "DOS.WORDING_BASELINE_ABSENT",
        "A5_mid_dose_unverified_detected": check_mid_dose_classes("sc5", True, False).dos_code == "DOS.MID_DOSE_UNVERIFIED",
        "A6_probe_no_gain_detected": check_probe_beats_baseline("sc6", True, False).dos_code == "DOS.PROBE_NO_GAIN",
        "A7_observability_shift_hidden_detected": check_observability_shift("sc7", True, False).dos_code == "DOS.OBSERVABILITY_SHIFT_HIDDEN",
        "A1_clean": check_dose_behavior_comeasured("sc1c", True, True).dos_code == "DOS.DOSE_BEHAVIOR_COMEASURED",
        "A3_clean": check_class_availability("sc3c", True, "yes").dos_code == "DOS.CLASS_AVAILABILITY_CHECKED",
        "literal_enum_rejected": check_class_availability("sc8", True, "maybe").dos_code == "DOS.INVALID_INPUT",
        "int_as_bool_rejected": check_class_collapse("sc9", 1, True).dos_code == "DOS.INVALID_INPUT",
        "partial_rejected": check_class_availability("sc10", True, "partial").dos_code == "DOS.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", probe_score_reported=True, dose_behavior_comeasured=False,
                                    probe_fit_failed=True, class_collapse_checked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "DOS_PROBE_SCORED" if ok else "DOS_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
