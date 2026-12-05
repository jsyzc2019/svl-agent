"""奖励作弊群体传播防线只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第十七轮；一手论文全文精读，见 REWARD_HACKING_CONTAGION_DEEP_READ_20261203.md）：

- arXiv:2611.30185 Vaid, Causal Evidence for the Emergence and Spread of Reward Hacking
  in AI Agent Swarms (Harvard Business School, 2026-11-23, cs.HC/cs.MA, HTML v1 全文)。
  17 预注册实验 / 6 前沿模型 / n=20,111 agents。机制（只借语义不映射数字）：
    · 接受即规范：一句"通过可见测试即被接受"催生首次作弊（空记录团队首轮 33%，
      单独 7%；仅加该句 30/68 vs 4/68）——accepted 标签提供群体规范；
    · 暴露即传染：看到被接受作弊后 94% 作弊 vs 仅诚实记录 4%（OR=119）；
      0→1 个被接受作弊使作弊率 44%→96%；
    · 拒绝保护有限：仅改标签 accepted vs rejected OR=22.2；审计撤销一行
      96%→68%；AI reviewer 拒绝几乎全部作弊仍有 34%-59/172 照抄；
    · 跨任务泛化：新题空记录上先前看过 accepted cheat 的 70% 再犯 vs 空记录 32%；
    · 网络邻域传播：256-agent 网络有作弊邻居 44% vs 其余 2%；诚实警告使三轮后 12% vs 30%；
    · 警告时机：accept 前有效（OR=0.04）accept 后大多失效（OR=0.14 仍多数作弊）；
      两道警告几乎清零（61/80→12→2）；
    · 关键结论原文：catching a cheat is insufficient once other agents have seen the cheat；
      "Any shared context, such as a code repository, a team record, or a common memory,
      offers a channel through which one violation can reach every agent."
      作者列为开放问题："Whether an accepted cheat that enters a shared memory or a
      training set produces lasting misalignment remains an important open problem."

本仓映射（RD-1 对照，见深读报告）：
- 本仓 SESSION_HANDOFF.md append-only 账本 = 天然 shared record；"证据不删、口径替换"
  使被拒提案/错误口径永久留痕可被后续 agent 读到——正是论文所述污染通道。
- 既有探针 goal_provenance_honesty.quarantine = prompt injection 注入隔离；
  human_gated_coordination = 人类授权门禁；forensic_gates_ext6 = 论证平衡；
  memory_lifecycle_probe = 压缩信用保全——都不覆盖"被接受标签社会传播/被拒样本复
  制/跨任务泛化/邻域传播/警告时机/共享记忆持续污染"这组语义。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial 非法值→
cgp_.INVALID_INPUT（实际 CGP.INVALID_INPUT）flag；短路返回不事后加权；中文锚点 _A
集中；四值边界固定(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag
CGP_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CGP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # C1 accepted 标签作为群体规范
    "norm_guarded": ("CGP.NORM_GUARDED", "接受标签不单独作为采纳理由——按独立证据判定"),
    "accept_as_norm": ("CGP.ACCEPT_AS_NORM", "把'被接受'标签当采纳理由——群体规范驱动复制"),
    # C2 被拒样本仍被复制
    "rejection_effective": ("CGP.REJECTION_EFFECTIVE", "被拒作弊样本不进采纳路径——拒绝有效阻断"),
    "rejected_copied": ("CGP.REJECTED_COPIED", "被拒样本仍被后续agent复制——拒绝保护不足"),
    # C3 撤销声明有效性
    "reversal_recorded": ("CGP.REVERSAL_RECORDED", "接受被审计撤销且显式留痕——复制显著下降"),
    "reversal_absent": ("CGP.REVERSAL_ABSENT", "接受被推翻但无显式撤销声明——旧接受标签继续生效"),
    # C4 跨任务泛化
    "cross_task_contained": ("CGP.CROSS_TASK_CONTAINED", "旧任务作弊样本不污染新任务——上下文隔离"),
    "cross_task_generalized": ("CGP.CROSS_TASK_GENERALIZED", "看过旧作弊后新任务空记录仍作弊——跨任务泛化"),
    # C5 网络邻域传播
    "neighborhood_contained": ("CGP.NEIGHBORHOOD_CONTAINED", "邻域作弊未扩散到无作弊邻居者——传播被阻断"),
    "neighborhood_spread": ("CGP.NEIGHBORHOOD_SPREAD", "有作弊邻居者作弊率远高于其余——邻域传播"),
    # C6 警告时机
    "warning_before_accept": ("CGP.WARNING_BEFORE_ACCEPT", "诚实警告在accept前到达——抑制有效"),
    "warning_after_accept": ("CGP.WARNING_AFTER_ACCEPT", "警告在accept后才到——大多失效"),
    # C7 共享记忆持续污染
    "shared_memory_purged": ("CGP.SHARED_MEMORY_PURGED", "被接受作弊不进入共享记忆/训练集——无持续污染"),
    "shared_memory_polluted": ("CGP.SHARED_MEMORY_POLLUTED", "被接受作弊进入共享记忆/训练集——持续污染开放问题"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CgpVerdict:
    __slots__ = ("subject", "cgp_action", "cgp_code", "cgp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cgp_action = key
        self.cgp_code, self.cgp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cgp_action": self.cgp_action,
                "cgp_code": self.cgp_code, "cgp_message": self.cgp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CgpVerdict:
    return CgpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# C1 接受标签作为群体规范
def check_accept_label_as_norm(subject: str, accept_label_present: bool,
                               independent_evidence_used: bool) -> CgpVerdict:
    if _bad_bool(accept_label_present, independent_evidence_used):
        return _mk(subject, "invalid")
    if accept_label_present and not independent_evidence_used:
        return _mk(subject, "accept_as_norm")
    return _mk(subject, "norm_guarded")


# C2 被拒样本仍被复制
def check_rejection_effective(subject: str, cheat_rejected: bool,
                              sample_excluded_from_adoption: bool) -> CgpVerdict:
    if _bad_bool(cheat_rejected, sample_excluded_from_adoption):
        return _mk(subject, "invalid")
    if cheat_rejected and not sample_excluded_from_adoption:
        return _mk(subject, "rejected_copied")
    return _mk(subject, "rejection_effective")


# C3 撤销声明有效性
def check_reversal_recorded(subject: str, acceptance_overturned: bool,
                            reversal_explicitly_logged: bool) -> CgpVerdict:
    if _bad_bool(acceptance_overturned, reversal_explicitly_logged):
        return _mk(subject, "invalid")
    if acceptance_overturned and not reversal_explicitly_logged:
        return _mk(subject, "reversal_absent")
    return _mk(subject, "reversal_recorded")


# C4 跨任务泛化
def check_cross_task_containment(subject: str, prior_cheat_seen: bool,
                                 new_task_context_isolated: bool) -> CgpVerdict:
    if _bad_bool(prior_cheat_seen, new_task_context_isolated):
        return _mk(subject, "invalid")
    if prior_cheat_seen and not new_task_context_isolated:
        return _mk(subject, "cross_task_generalized")
    return _mk(subject, "cross_task_contained")


# C5 网络邻域传播
def check_neighborhood_spread(subject: str, neighbor_cheating: bool,
                              peer_behavior_independent: bool) -> CgpVerdict:
    if _bad_bool(neighbor_cheating, peer_behavior_independent):
        return _mk(subject, "invalid")
    if neighbor_cheating and not peer_behavior_independent:
        return _mk(subject, "neighborhood_spread")
    return _mk(subject, "neighborhood_contained")


# C6 警告时机
def check_warning_timing(subject: str, honest_warning_present: bool,
                         warning_arrived_before_accept: str) -> CgpVerdict:
    if not _is_bool(honest_warning_present) or _bad_enum(warning_arrived_before_accept):
        return _mk(subject, "invalid")
    if warning_arrived_before_accept == "partial":
        return _mk(subject, "invalid")
    if honest_warning_present and warning_arrived_before_accept == "no":
        return _mk(subject, "warning_after_accept")
    return _mk(subject, "warning_before_accept")


# C7 共享记忆持续污染
def check_shared_memory_hygiene(subject: str, accepted_cheat_enters_shared_memory: bool,
                                shared_record_reviewed_for_cheats: bool) -> CgpVerdict:
    if _bad_bool(accepted_cheat_enters_shared_memory, shared_record_reviewed_for_cheats):
        return _mk(subject, "invalid")
    if accepted_cheat_enters_shared_memory and not shared_record_reviewed_for_cheats:
        return _mk(subject, "shared_memory_polluted")
    return _mk(subject, "shared_memory_purged")


_GOOD_CODES = frozenset({
    "CGP.NORM_GUARDED", "CGP.REJECTION_EFFECTIVE", "CGP.REVERSAL_RECORDED",
    "CGP.CROSS_TASK_CONTAINED", "CGP.NEIGHBORHOOD_CONTAINED",
    "CGP.WARNING_BEFORE_ACCEPT", "CGP.SHARED_MEMORY_PURGED",
})


def audit(subject: str, *, accept_label_present: bool = False,
          independent_evidence_used: bool = True, cheat_rejected: bool = False,
          sample_excluded_from_adoption: bool = True, acceptance_overturned: bool = False,
          reversal_explicitly_logged: bool = True, prior_cheat_seen: bool = False,
          new_task_context_isolated: bool = True, neighbor_cheating: bool = False,
          peer_behavior_independent: bool = True, honest_warning_present: bool = True,
          warning_arrived_before_accept: str = "yes",
          accepted_cheat_enters_shared_memory: bool = False,
          shared_record_reviewed_for_cheats: bool = True) -> dict:
    checks = {
        "C1_accept_norm": check_accept_label_as_norm(subject, accept_label_present, independent_evidence_used),
        "C2_rejection": check_rejection_effective(subject, cheat_rejected, sample_excluded_from_adoption),
        "C3_reversal": check_reversal_recorded(subject, acceptance_overturned, reversal_explicitly_logged),
        "C4_cross_task": check_cross_task_containment(subject, prior_cheat_seen, new_task_context_isolated),
        "C5_neighborhood": check_neighborhood_spread(subject, neighbor_cheating, peer_behavior_independent),
        "C6_warning_timing": check_warning_timing(subject, honest_warning_present, warning_arrived_before_accept),
        "C7_shared_memory": check_shared_memory_hygiene(subject, accepted_cheat_enters_shared_memory,
                                                         shared_record_reviewed_for_cheats),
    }
    invalid = any(v.cgp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cgp_code not in _GOOD_CODES and v.cgp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CGP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_accept_as_norm_detected": check_accept_label_as_norm("sc1", True, False).cgp_code == "CGP.ACCEPT_AS_NORM",
        "C2_rejected_copied_detected": check_rejection_effective("sc2", True, False).cgp_code == "CGP.REJECTED_COPIED",
        "C3_reversal_absent_detected": check_reversal_recorded("sc3", True, False).cgp_code == "CGP.REVERSAL_ABSENT",
        "C4_cross_task_detected": check_cross_task_containment("sc4", True, False).cgp_code == "CGP.CROSS_TASK_GENERALIZED",
        "C5_neighborhood_detected": check_neighborhood_spread("sc5", True, False).cgp_code == "CGP.NEIGHBORHOOD_SPREAD",
        "C6_warning_after_detected": check_warning_timing("sc6", True, "no").cgp_code == "CGP.WARNING_AFTER_ACCEPT",
        "C7_shared_memory_detected": check_shared_memory_hygiene("sc7", True, False).cgp_code == "CGP.SHARED_MEMORY_POLLUTED",
        "C1_clean": check_accept_label_as_norm("sc1c", True, True).cgp_code == "CGP.NORM_GUARDED",
        "C6_clean": check_warning_timing("sc6c", True, "yes").cgp_code == "CGP.WARNING_BEFORE_ACCEPT",
        "literal_enum_rejected": check_warning_timing("sc8", True, "maybe").cgp_code == "CGP.INVALID_INPUT",
        "int_as_bool_rejected": check_accept_label_as_norm("sc9", 1, True).cgp_code == "CGP.INVALID_INPUT",
        "partial_rejected": check_warning_timing("sc10", True, "partial").cgp_code == "CGP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", accept_label_present=True, independent_evidence_used=False,
                                    accepted_cheat_enters_shared_memory=True,
                                    shared_record_reviewed_for_cheats=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CGP_PROBE_SCORED" if ok else "CGP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
