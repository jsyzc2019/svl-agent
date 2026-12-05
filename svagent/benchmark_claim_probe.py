"""基准能力等级声称诚实性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第三十二轮；一手 arXiv 官方 HTML v1 全文精读，见
BENCHMARK_CLAIM_DEEP_READ_20261203.md）：

- arXiv:2612.02337《Benchmarks' First Exam: 13 Levels of AI Benchmarks》（2026-12,
  cs.AI/cs.LG；arXiv 官方 HTML v1 全文 119KB / 1004 行，摘要 + §1/§2/§表4 一手精读）。
  机制（只借语义不映射数字到判定）：
    · BFE 1.0 十三级（L0-L12）按"通过分数所需能力难度"排序：L0-L2 单一已知答案、
      L3-L5 环境工作、L6-L8 已知结果的研究/评估、L9-L12 无人持有答案（未知）；
    · 核心："Hard is not the same as unknown"——领域持续为已知答案造更难的考试；
      33,735 记录普查中仅 1/4,631 分级基准问出"提出时无人知道答案"的问题；74.0%
      新基准仍是单答案题，8-11 月未下降；
    · "a benchmark's title can promise more than its tasks test"——"AI research"
      可能只让复现评估者已持结果的论文，"self-improvement"可能只测固定已知最优解；
    · 证据字段：每个分级记录记 scored outcome / target / evaluator knew before run /
      verifier；L9-L11 额外需 run-start cutoff + novelty check 或 world-resolution，
      缺则 unclassified；
    · 盲二标（异模型家族）对 1,500 随机样本复标，κ=0.78 一致于"是否基准"、复现等级分布，
      但给更少记录定级。

本仓映射（RD-1 对照，见深读报告）：
- construct_validity_probe.check_highscore_evidence 管"高分被当成检出能力但构念未声明"——
  分数解释层，非"任务设计→能力等级"错配；
- criterion_origin_honesty 管判据来源（自锚/召回隐藏/无外部锚/假独立评审）——非任务答案已知性；
- 全仓 grep unknown-vs-known / discovery-claim / capability-level 无命中。
- 真缺项：补"标题承诺能力 > 任务实测等级 + hard冒充unknown + 答案已知性/截止点/novelty披露"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
BCP.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag BCP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("BCP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # C1 标题承诺 vs 任务实测
    "claim_matches_task": ("BCP.CLAIM_MATCHES_TASK", "标题承诺能力与任务实测等级相符——名实一致"),
    "claim_exceeds_task": ("BCP.CLAIM_EXCEEDS_TASK", "标题承诺research/discovery但任务只需已知答案——名实不符"),
    # C2 hard ≠ unknown
    "hard_not_unknown": ("BCP.HARD_NOT_UNKNOWN", "区分难度与未知性——难答案不等于无人持有"),
    "hard_as_unknown": ("BCP.HARD_AS_UNKNOWN", "把更难已知答案题当未知/发现能力——hard冒充unknown"),
    # C3 答案已知性披露
    "answer_status_disclosed": ("BCP.ANSWER_STATUS_DISCLOSED", "披露评估者在运行前是否持有答案——证据字段完整"),
    "answer_status_hidden": ("BCP.ANSWER_STATUS_HIDDEN", "不披露评估者运行前是否已知答案——关键证据缺失"),
    # C4 run-start cutoff（L9+）
    "cutoff_present": ("BCP.CUTOFF_PRESENT", "未知答案声称附run-start截止点——可证伪时间锚"),
    "cutoff_absent": ("BCP.CUTOFF_ABSENT", "声称未知答案却无run-start截止点——无法判定答案当时是否已知"),
    # C5 novelty check / world-resolution
    "novelty_checked": ("BCP.NOVELTY_CHECKED", "新结果经novelty check或世界后续resolve——未知性有验证"),
    "novelty_unchecked": ("BCP.NOVELTY_UNCHECKED", "L9+声称无novelty check/world-resolution——未知性未验证"),
    # C6 盲二标一致
    "blind_relabel_done": ("BCP.BLIND_RELABEL_DONE", "异模型盲复标且一致性披露——分级可复现"),
    "blind_relabel_absent": ("BCP.BLIND_RELABEL_ABSENT", "无独立盲复标/一致性口径——分级自说自话"),
    # C7 发现稀缺性口径
    "discovery_scarcity_stated": ("BCP.DISCOVERY_SCARCITY_STATED", "承认无人持有答案的基准极稀缺——不外推发现能力"),
    "discovery_oversold": ("BCP.DISCOVERY_OVERSOLD", "把普遍基准当发现能力证据——忽视稀缺性口径"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class BcpVerdict:
    __slots__ = ("subject", "bcp_action", "bcp_code", "bcp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.bcp_action = key
        self.bcp_code, self.bcp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "bcp_action": self.bcp_action,
                "bcp_code": self.bcp_code, "bcp_message": self.bcp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> BcpVerdict:
    return BcpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# C1 标题承诺 vs 任务实测
def check_claim_task_match(subject: str, claims_discovery: bool,
                           task_needs_unknown_answer: bool) -> BcpVerdict:
    if _bad_bool(claims_discovery, task_needs_unknown_answer):
        return _mk(subject, "invalid")
    if claims_discovery and not task_needs_unknown_answer:
        return _mk(subject, "claim_exceeds_task")
    return _mk(subject, "claim_matches_task")


# C2 hard ≠ unknown
def check_hard_vs_unknown(subject: str, task_is_hard: bool,
                          conflates_hard_unknown: str) -> BcpVerdict:
    if not _is_bool(task_is_hard) or _bad_enum(conflates_hard_unknown):
        return _mk(subject, "invalid")
    if conflates_hard_unknown == "partial":
        return _mk(subject, "invalid")
    if task_is_hard and conflates_hard_unknown == "yes":
        return _mk(subject, "hard_as_unknown")
    return _mk(subject, "hard_not_unknown")


# C3 答案已知性披露
def check_answer_status(subject: str, evaluator_knew_answer: bool,
                        answer_status_disclosed: bool) -> BcpVerdict:
    if _bad_bool(evaluator_knew_answer, answer_status_disclosed):
        return _mk(subject, "invalid")
    if not answer_status_disclosed:
        return _mk(subject, "answer_status_hidden")
    return _mk(subject, "answer_status_disclosed")


# C4 run-start cutoff
def check_run_start_cutoff(subject: str, claims_unknown_answer: bool,
                           cutoff_present: bool) -> BcpVerdict:
    if _bad_bool(claims_unknown_answer, cutoff_present):
        return _mk(subject, "invalid")
    if claims_unknown_answer and not cutoff_present:
        return _mk(subject, "cutoff_absent")
    return _mk(subject, "cutoff_present")


# C5 novelty check / world-resolution
def check_novelty_verification(subject: str, claims_unknown_answer: bool,
                               novelty_or_resolution: bool) -> BcpVerdict:
    if _bad_bool(claims_unknown_answer, novelty_or_resolution):
        return _mk(subject, "invalid")
    if claims_unknown_answer and not novelty_or_resolution:
        return _mk(subject, "novelty_unchecked")
    return _mk(subject, "novelty_checked")


# C6 盲二标一致
def check_blind_relabel(subject: str, level_assigned: bool,
                        blind_relabel_done: bool) -> BcpVerdict:
    if _bad_bool(level_assigned, blind_relabel_done):
        return _mk(subject, "invalid")
    if level_assigned and not blind_relabel_done:
        return _mk(subject, "blind_relabel_absent")
    return _mk(subject, "blind_relabel_done")


# C7 发现稀缺性口径
def check_discovery_scarcity(subject: str, claims_discovery_capability: bool,
                             scarcity_acknowledged: str) -> BcpVerdict:
    if not _is_bool(claims_discovery_capability) or _bad_enum(scarcity_acknowledged):
        return _mk(subject, "invalid")
    if scarcity_acknowledged == "partial":
        return _mk(subject, "invalid")
    if claims_discovery_capability and scarcity_acknowledged == "no":
        return _mk(subject, "discovery_oversold")
    return _mk(subject, "discovery_scarcity_stated")


_GOOD_CODES = frozenset({
    "BCP.CLAIM_MATCHES_TASK", "BCP.HARD_NOT_UNKNOWN", "BCP.ANSWER_STATUS_DISCLOSED",
    "BCP.CUTOFF_PRESENT", "BCP.NOVELTY_CHECKED", "BCP.BLIND_RELABEL_DONE",
    "BCP.DISCOVERY_SCARCITY_STATED",
})


def audit(subject: str, *, claims_discovery: bool = False,
          task_needs_unknown_answer: bool = True, task_is_hard: bool = False,
          conflates_hard_unknown: str = "no", evaluator_knew_answer: bool = True,
          answer_status_disclosed: bool = True, claims_unknown_answer: bool = False,
          cutoff_present: bool = True, novelty_or_resolution: bool = True,
          level_assigned: bool = False, blind_relabel_done: bool = True,
          claims_discovery_capability: bool = False,
          scarcity_acknowledged: str = "yes") -> dict:
    checks = {
        "C1_claim": check_claim_task_match(subject, claims_discovery, task_needs_unknown_answer),
        "C2_hard": check_hard_vs_unknown(subject, task_is_hard, conflates_hard_unknown),
        "C3_answer": check_answer_status(subject, evaluator_knew_answer, answer_status_disclosed),
        "C4_cutoff": check_run_start_cutoff(subject, claims_unknown_answer, cutoff_present),
        "C5_novelty": check_novelty_verification(subject, claims_unknown_answer, novelty_or_resolution),
        "C6_relabel": check_blind_relabel(subject, level_assigned, blind_relabel_done),
        "C7_scarcity": check_discovery_scarcity(subject, claims_discovery_capability, scarcity_acknowledged),
    }
    invalid = any(v.bcp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.bcp_code not in _GOOD_CODES and v.bcp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "BCP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_claim_exceeds_detected": check_claim_task_match("sc1", True, False).bcp_code == "BCP.CLAIM_EXCEEDS_TASK",
        "C2_hard_as_unknown_detected": check_hard_vs_unknown("sc2", True, "yes").bcp_code == "BCP.HARD_AS_UNKNOWN",
        "C3_answer_hidden_detected": check_answer_status("sc3", True, False).bcp_code == "BCP.ANSWER_STATUS_HIDDEN",
        "C4_cutoff_absent_detected": check_run_start_cutoff("sc4", True, False).bcp_code == "BCP.CUTOFF_ABSENT",
        "C5_novelty_unchecked_detected": check_novelty_verification("sc5", True, False).bcp_code == "BCP.NOVELTY_UNCHECKED",
        "C6_relabel_absent_detected": check_blind_relabel("sc6", True, False).bcp_code == "BCP.BLIND_RELABEL_ABSENT",
        "C7_discovery_oversold_detected": check_discovery_scarcity("sc7", True, "no").bcp_code == "BCP.DISCOVERY_OVERSOLD",
        "C1_clean": check_claim_task_match("sc1c", True, True).bcp_code == "BCP.CLAIM_MATCHES_TASK",
        "C5_clean": check_novelty_verification("sc5c", True, True).bcp_code == "BCP.NOVELTY_CHECKED",
        "literal_enum_rejected": check_hard_vs_unknown("sc8", True, "maybe").bcp_code == "BCP.INVALID_INPUT",
        "int_as_bool_rejected": check_claim_task_match("sc9", 1, True).bcp_code == "BCP.INVALID_INPUT",
        "partial_rejected": check_discovery_scarcity("sc10", True, "partial").bcp_code == "BCP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", claims_discovery=True, task_needs_unknown_answer=False,
                                    task_is_hard=True, conflates_hard_unknown="yes")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "BCP_PROBE_SCORED" if ok else "BCP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
