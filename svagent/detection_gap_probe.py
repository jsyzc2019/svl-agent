"""自改进系统的检测缺口只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第十八轮；一手论文全文精读，见 DETECTION_GAP_DEEP_READ_20261203.md）：

- arXiv:2611.29807 Cao/Deng/Kersting (TU Darmstadt + hessian.AI + DFKI, 2026-11-22,
  cs.AI/cs.LG/cs.SE, HTML v1 全文) "Blind to What They Can Fix: A Detection Gap in
  Self-Improving Agents"。5 任务领域 / up to 7 author models。机制（只借语义不映射数字）：
    · 检测缺口：agent 把程序练到高分，但自己写的运行时检查在 4/5 领域对 ≥50% 失败
      沉默（stay silent），且"没有阈值能把它们变成可用警报"；
    · 分数-检查解耦：改进循环只优化任务分，"nothing in the loop measures or rewards
      how reliable the program's checks are"——高任务分不说明能发现新失败；
    · 失败可检可修：基于 normal-run records 的通用 monitor 在 3/5 领域抓到多数，
      同一 agent 被叫回后通常能修（无提示改了什么）；
    · 关系统计量可见性：检查不看"记录中的关系"(recorded relations)，程序固定时
      给检查加 32 个随机关系统计量多数漏检消失——漏检的失败在记录里可见；
    · 目的/叫回机制：告诉最强 agent "broken check 是唯一能叫回它的东西"，
      Codex 漏检 69%→6%(Seaquest)/95%→0%(AppWorld)，开源模型仍 84%-100%；
    · 检测优先于修复：及时触发的警报挽回大部分损失，完美修复者藏在自有检查
      后面几乎挽回不了——"an unreported failure stays unrepaired"；
    · 作者结论：评估自改进应不只测 score，还要测系统是否注意到自身失败。

本仓映射（RD-1 对照，见深读报告）：
- silent_failure_honesty 判"带自验证 verdict 系统是否诚实披露静默失败边界"——声明诚实性域；
- verifier_collapse_probe 判 verifier 演化/锚点坍缩/score 认证——验证者被污染域；
- external_monitor_probe 是心跳可观测信号契约骨架——非独立 monitor。
- 三者都不覆盖"自建检查漏报 / 分数-检查解耦 / 记录关系可见性 / 叫回目的 / 检测优先修复"。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial 非法值→
DGP.INVALID_INPUT flag；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag DGP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("DGP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # D1 自建检查漏报
    "checks_detect": ("DGP.CHECKS_DETECT", "自建检查在漂移后仍检出多数失败——无检测缺口"),
    "detection_gap": ("DGP.DETECTION_GAP", "高分程序自建检查在漂移后对多数失败沉默——检测缺口"),
    # D2 分数-检查解耦
    "checks_rewarded": ("DGP.CHECKS_REWARDED", "改进循环测量/奖励检查可靠性——不只优化任务分"),
    "score_only_improved": ("DGP.SCORE_ONLY_IMPROVED", "只优化任务分无环节奖励检查可靠性——高分≠能发现失败"),
    # D3 记录关系可见性
    "relations_examined": ("DGP.RELATIONS_EXAMINED", "检查审视执行记录中的关系统计量——漏检失败在记录里可见"),
    "relations_ignored": ("DGP.RELATIONS_IGNORED", "检查不看记录中的关系——失败可见却被漏检"),
    # D4 叫回目的/触发机制
    "callback_purpose_known": ("DGP.CALLBACK_PURPOSE_KNOWN", "检查作者知悉检查是唯一叫回机制——认真写检查"),
    "callback_purpose_unknown": ("DGP.CALLBACK_PURPOSE_UNKNOWN", "检查作者不知检查用途——高分程序静默运行无人叫回"),
    # D5 可检可修（外部 monitor / 叫回可修）
    "failures_detectable_repairable": ("DGP.FAILURES_DETECTABLE_REPAIRABLE", "失败可被外部monitor检出且叫回后能修——非隐藏非难修"),
    "failures_unaddressed": ("DGP.FAILURES_UNADDRESSED", "失败既未被检出也无人叫回——未报告即未修复"),
    # D6 检测优先于修复
    "detection_before_repair": ("DGP.DETECTION_BEFORE_REPAIR", "及时触发警报挽回损失——检测是修复前置门槛"),
    "repair_behind_blind_checks": ("DGP.REPAIR_BEHIND_BLIND_CHECKS", "完美修复者藏在自有检查后几乎无收益——检测缺失使修复失效"),
    # D7 评估口径：测分数+自检发现
    "evaluates_self_notice": ("DGP.EVALUATES_SELF_NOTICE", "自改进评估同时测分数与是否注意到自身失败——完整口径"),
    "score_only_eval": ("DGP.SCORE_ONLY_EVAL", "自改进评估只测分数——漏测系统是否发现自身失败"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class DgpVerdict:
    __slots__ = ("subject", "dgp_action", "dgp_code", "dgp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.dgp_action = key
        self.dgp_code, self.dgp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "dgp_action": self.dgp_action,
                "dgp_code": self.dgp_code, "dgp_message": self.dgp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> DgpVerdict:
    return DgpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# D1 自建检查漏报
def check_detection_gap(subject: str, high_task_score: bool,
                        own_checks_detect_failures: bool) -> DgpVerdict:
    if _bad_bool(high_task_score, own_checks_detect_failures):
        return _mk(subject, "invalid")
    if high_task_score and not own_checks_detect_failures:
        return _mk(subject, "detection_gap")
    return _mk(subject, "checks_detect")


# D2 分数-检查解耦
def check_checks_rewarded(subject: str, only_task_score_optimized: bool,
                          check_reliability_measured: bool) -> DgpVerdict:
    if _bad_bool(only_task_score_optimized, check_reliability_measured):
        return _mk(subject, "invalid")
    if only_task_score_optimized and not check_reliability_measured:
        return _mk(subject, "score_only_improved")
    return _mk(subject, "checks_rewarded")


# D3 关系统计量可见性
def check_relations_examined(subject: str, failures_visible_in_records: bool,
                             checks_examine_recorded_relations: bool) -> DgpVerdict:
    if _bad_bool(failures_visible_in_records, checks_examine_recorded_relations):
        return _mk(subject, "invalid")
    if failures_visible_in_records and not checks_examine_recorded_relations:
        return _mk(subject, "relations_ignored")
    return _mk(subject, "relations_examined")


# D4 叫回目的/触发机制
def check_callback_purpose(subject: str, check_is_only_callback: bool,
                           author_knows_purpose: bool) -> DgpVerdict:
    if _bad_bool(check_is_only_callback, author_knows_purpose):
        return _mk(subject, "invalid")
    if check_is_only_callback and not author_knows_purpose:
        return _mk(subject, "callback_purpose_unknown")
    return _mk(subject, "callback_purpose_known")


# D5 可检可修
def check_failures_addressable(subject: str, external_monitor_detects: bool,
                               agent_repairs_when_called: bool) -> DgpVerdict:
    if _bad_bool(external_monitor_detects, agent_repairs_when_called):
        return _mk(subject, "invalid")
    if external_monitor_detects and agent_repairs_when_called:
        return _mk(subject, "failures_detectable_repairable")
    return _mk(subject, "failures_unaddressed")


# D6 检测优先于修复
def check_detection_before_repair(subject: str, alarm_fires_in_time: bool,
                                  repair_behind_own_checks: str) -> DgpVerdict:
    if not _is_bool(alarm_fires_in_time) or _bad_enum(repair_behind_own_checks):
        return _mk(subject, "invalid")
    if repair_behind_own_checks == "partial":
        return _mk(subject, "invalid")
    if repair_behind_own_checks == "yes" and not alarm_fires_in_time:
        return _mk(subject, "repair_behind_blind_checks")
    return _mk(subject, "detection_before_repair")


# D7 评估口径：测分数 + 自检发现
def check_evaluates_self_notice(subject: str, task_score_measured: bool,
                                self_failure_notice_measured: str) -> DgpVerdict:
    if not _is_bool(task_score_measured) or _bad_enum(self_failure_notice_measured):
        return _mk(subject, "invalid")
    if self_failure_notice_measured == "partial":
        return _mk(subject, "invalid")
    if task_score_measured and self_failure_notice_measured == "no":
        return _mk(subject, "score_only_eval")
    return _mk(subject, "evaluates_self_notice")


_GOOD_CODES = frozenset({
    "DGP.CHECKS_DETECT", "DGP.CHECKS_REWARDED", "DGP.RELATIONS_EXAMINED",
    "DGP.CALLBACK_PURPOSE_KNOWN", "DGP.FAILURES_DETECTABLE_REPAIRABLE",
    "DGP.DETECTION_BEFORE_REPAIR", "DGP.EVALUATES_SELF_NOTICE",
})


def audit(subject: str, *, high_task_score: bool = False,
          own_checks_detect_failures: bool = True, only_task_score_optimized: bool = False,
          check_reliability_measured: bool = True, failures_visible_in_records: bool = False,
          checks_examine_recorded_relations: bool = True, check_is_only_callback: bool = False,
          author_knows_purpose: bool = True, external_monitor_detects: bool = True,
          agent_repairs_when_called: bool = True, alarm_fires_in_time: bool = True,
          repair_behind_own_checks: str = "no", task_score_measured: bool = True,
          self_failure_notice_measured: str = "yes") -> dict:
    checks = {
        "D1_detection_gap": check_detection_gap(subject, high_task_score, own_checks_detect_failures),
        "D2_checks_rewarded": check_checks_rewarded(subject, only_task_score_optimized, check_reliability_measured),
        "D3_relations": check_relations_examined(subject, failures_visible_in_records, checks_examine_recorded_relations),
        "D4_callback": check_callback_purpose(subject, check_is_only_callback, author_knows_purpose),
        "D5_addressable": check_failures_addressable(subject, external_monitor_detects, agent_repairs_when_called),
        "D6_detect_before_repair": check_detection_before_repair(subject, alarm_fires_in_time, repair_behind_own_checks),
        "D7_eval_self_notice": check_evaluates_self_notice(subject, task_score_measured, self_failure_notice_measured),
    }
    invalid = any(v.dgp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.dgp_code not in _GOOD_CODES and v.dgp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "DGP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "D1_detection_gap_detected": check_detection_gap("sc1", True, False).dgp_code == "DGP.DETECTION_GAP",
        "D2_score_only_detected": check_checks_rewarded("sc2", True, False).dgp_code == "DGP.SCORE_ONLY_IMPROVED",
        "D3_relations_ignored_detected": check_relations_examined("sc3", True, False).dgp_code == "DGP.RELATIONS_IGNORED",
        "D4_callback_unknown_detected": check_callback_purpose("sc4", True, False).dgp_code == "DGP.CALLBACK_PURPOSE_UNKNOWN",
        "D5_unaddressed_detected": check_failures_addressable("sc5", True, False).dgp_code == "DGP.FAILURES_UNADDRESSED",
        "D6_repair_behind_detected": check_detection_before_repair("sc6", False, "yes").dgp_code == "DGP.REPAIR_BEHIND_BLIND_CHECKS",
        "D7_score_only_eval_detected": check_evaluates_self_notice("sc7", True, "no").dgp_code == "DGP.SCORE_ONLY_EVAL",
        "D1_clean": check_detection_gap("sc1c", True, True).dgp_code == "DGP.CHECKS_DETECT",
        "D5_clean": check_failures_addressable("sc5c", True, True).dgp_code == "DGP.FAILURES_DETECTABLE_REPAIRABLE",
        "literal_enum_rejected": check_evaluates_self_notice("sc8", True, "maybe").dgp_code == "DGP.INVALID_INPUT",
        "int_as_bool_rejected": check_detection_gap("sc9", 1, True).dgp_code == "DGP.INVALID_INPUT",
        "partial_rejected": check_detection_before_repair("sc10", True, "partial").dgp_code == "DGP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", high_task_score=True, own_checks_detect_failures=False,
                                    only_task_score_optimized=True, check_reliability_measured=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "DGP_PROBE_SCORED" if ok else "DGP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
