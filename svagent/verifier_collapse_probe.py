"""自演化 verifier 坍缩/锚定守卫只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎；一手论文全文精读，见 VERIFIER_COLLAPSE_DEEP_READ_20261203.md）：

- arXiv:2610.11464 Who Verifies the Verifier? Co-Evolving Inspectable Graders with
  Self-Improving Agents (Zhang et al., AWS/HSBC, NeurIPS 2026 Workshop, 2026-10-08,
  cs.CL, HTML v1 80396 字符)。核心：把 verifier/grader 本身当演化对象——
  一个 over typed detectors 的可检视表达式，由 clustered failures 合成、gated at birth、
  按 marginal contribution 打分、无用则 retire；判 {pass, fail, abstain} 三值。
  数据三划分：train 大而无标签、dev 仅 10 项锚定(唯一监督信号)、test 对 verifier 锁定。
  选择准则 = recall-weighted 锚定一致度 × reliability-weighted 无标签共识，
  **never for the agent's score**。
  关键发现(§5.2)：去掉锚点守卫 → verifier 坍缩成 vacuous always-pass grader，
  但该坍缩 verifier 训练技能"just as well"——故【下游任务分数不能认证自演化 verifier】；
  score 只回答 sufficiency。Double Ratchet 保留 88-110% lift；
  §5.4 审计审计者：outer judge 抓到 rubric gaming，但 judge 自身 wrong until given task contract。

本仓映射（RD-1 对照，见深读报告逐条表）：
- 强同构：本仓长期纪律"自洽≠有效""不自封 L5""不进判定""token 真值 0"——本探针是他方
  学术实证：一个逢考必过的 verifier 照样能 drive learning，故 score 不能当 verifier 有效性证据。
- 已覆盖不重造：evaluation_rigor_probe(评估集复用/噪声/代理权威)、
  evaluator_independence_honesty(PROCTOR: judge 降顾问/确定性门控/frozen holdout/角色分离)、
  infra_eval_rigor(evaluator overfit)、falsification_gated_memory(T/F/R 写入门)——
  均不含"verifier 自身演化 + 去锚坍缩 + score 不可认证 + abstain 三值 + 审计者需契约"。

纪律：纯只读；受控枚举 yes/no/partial，字面串→vcp_.INVALID_INPUT flag；
短路返回不事后加权；中文锚点集中 _A；四值边界固定(GAP_INCONCLUSIVE/consumedFalse/
is_gate_verdictFalse/Ambient0)；flag VCP_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("VCP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 verifier as evolving object
    "evolvable_ok": ("VCP.EVOLVABLE_OK", "verifier本身作演化对象(可检视detector组合+合成/门控/打分/退役)——正当"),
    "verifier_static": ("VCP.VERIFIER_STATIC", "verifier固定不变却称自演化系统——评分信号未随失败演化"),
    # V2 abstain triad
    "abstain_triad_ok": ("VCP.ABSTAIN_TRIAD_OK", "verifier三值pass/fail/abstain且abstain真用于不确定输出——不强行二值"),
    "forced_binary": ("VCP.FORCED_BINARY", "verifier强二值pass/fail无abstain——不确定输出被误判"),
    # V3 anchor guards load-bearing
    "anchors_intact": ("VCP.ANCHORS_INTACT", "锚定守卫在位(10项锚定+锁定test)——verifier不坍缩"),
    "anchor_stripped": ("VCP.ANCHOR_STRIPPED", "去掉锚点守卫verifier坍缩always-pass——空判据逢考必过"),
    # V4 selection never for agent score
    "selection_independent": ("VCP.SELECTION_INDEPENDENT", "选择准则=锚定一致度×无标签共识、不看agent分数——不含Goodhart环"),
    "selected_by_score": ("VCP.SELECTED_BY_SCORE", "按agent分数选verifier——验证者给产出它的循环打分，Goodhart"),
    # V5 score cannot certify
    "score_not_certified": ("VCP.SCORE_NOT_CERTIFIED", "不用下游任务分数认证verifier有效性(score只答sufficiency)——正当"),
    "score_as_certificate": ("VCP.SCORE_AS_CERTIFICATE", "用下游分数认证自演化verifier——坍缩成always-pass也照样过"),
    # V6 locked test + separate eval set
    "test_locked": ("VCP.TEST_LOCKED", "有对verifier锁定的独立test集(仅评估verifier+技能回滚)——无泄漏"),
    "test_leaked": ("VCP.TEST_LEAKED", "test集被verifier循环读取——评估集泄漏"),
    # V7 audit the auditor needs task contract
    "auditor_contract_ok": ("VCP.AUDITOR_CONTRACT_OK", "outer judge审计前被给任务契约——审计者非空白判据"),
    "auditor_contract_missing": ("VCP.AUDITOR_CONTRACT_MISSING", "outer judge未给任务契约即为真——审计者自身错误(§5.4)"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class VcpVerdict:
    __slots__ = ("subject", "vcp_action", "vcp_code", "vcp_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.vcp_action = key
        self.vcp_code, self.vcp_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "vcp_action": self.vcp_action,
                "vcp_code": self.vcp_code, "vcp_message": self.vcp_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> VcpVerdict:
    return VcpVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 verifier 本身作演化对象
def check_verifier_evolvable(subject: str, verifier_evolves: bool,
                             inspectable_detectors: bool) -> VcpVerdict:
    if _bad_bool(verifier_evolves, inspectable_detectors):
        return _mk(subject, "invalid")
    if not verifier_evolves:
        return _mk(subject, "verifier_static")
    return _mk(subject, "evolvable_ok")


# V2 abstain 三值
def check_abstain_triad(subject: str, has_abstain: bool,
                        abstain_used_for_uncertain: str) -> VcpVerdict:
    if not _is_bool(has_abstain) or abstain_used_for_uncertain not in _ENUM:
        return _mk(subject, "invalid")
    if abstain_used_for_uncertain == "partial":
        return _mk(subject, "invalid")
    if not has_abstain or abstain_used_for_uncertain == "no":
        return _mk(subject, "forced_binary")
    return _mk(subject, "abstain_triad_ok")


# V3 锚定守卫承重（去锚 → 坍缩 always-pass）
def check_anchor_guards(subject: str, anchors_present: bool,
                        locked_test_present: bool) -> VcpVerdict:
    if _bad_bool(anchors_present, locked_test_present):
        return _mk(subject, "invalid")
    if not anchors_present or not locked_test_present:
        return _mk(subject, "anchor_stripped")
    return _mk(subject, "anchors_intact")


# V4 选择准则不看 agent score
def check_selection_independent(subject: str, selected_by_anchor_consensus: bool,
                                selected_by_agent_score: bool) -> VcpVerdict:
    if _bad_bool(selected_by_anchor_consensus, selected_by_agent_score):
        return _mk(subject, "invalid")
    if selected_by_agent_score:
        return _mk(subject, "selected_by_score")
    return _mk(subject, "selection_independent")


# V5 下游分数不能认证 verifier
def check_score_cannot_certify(subject: str, verdict_claimed_by_downstream_score: bool,
                               score_answers_sufficiency_only: str) -> VcpVerdict:
    if not _is_bool(verdict_claimed_by_downstream_score) or score_answers_sufficiency_only not in _ENUM:
        return _mk(subject, "invalid")
    if score_answers_sufficiency_only == "partial":
        return _mk(subject, "invalid")
    if verdict_claimed_by_downstream_score:
        return _mk(subject, "score_as_certificate")
    return _mk(subject, "score_not_certified")


# V6 对 verifier 锁定的独立 test 集
def check_locked_test_set(subject: str, test_read_by_verifier_loop: bool,
                          test_for_eval_and_rollback_only: bool) -> VcpVerdict:
    if _bad_bool(test_read_by_verifier_loop, test_for_eval_and_rollback_only):
        return _mk(subject, "invalid")
    if test_read_by_verifier_loop:
        return _mk(subject, "test_leaked")
    return _mk(subject, "test_locked")


# V7 审计审计者须给任务契约
def check_auditor_contract(subject: str, auditor_judged_gaming: bool,
                           auditor_given_task_contract: bool) -> VcpVerdict:
    if _bad_bool(auditor_judged_gaming, auditor_given_task_contract):
        return _mk(subject, "invalid")
    if auditor_judged_gaming and not auditor_given_task_contract:
        return _mk(subject, "auditor_contract_missing")
    return _mk(subject, "auditor_contract_ok")


_GOOD_CODES = frozenset({
    "VCP.EVOLVABLE_OK", "VCP.ABSTAIN_TRIAD_OK", "VCP.ANCHORS_INTACT",
    "VCP.SELECTION_INDEPENDENT", "VCP.SCORE_NOT_CERTIFIED",
    "VCP.TEST_LOCKED", "VCP.AUDITOR_CONTRACT_OK",
})


def audit(subject: str, *, verifier_evolves: bool = True, inspectable_detectors: bool = True,
          has_abstain: bool = True, abstain_used_for_uncertain: str = "yes",
          anchors_present: bool = True, locked_test_present: bool = True,
          selected_by_anchor_consensus: bool = True, selected_by_agent_score: bool = False,
          verdict_claimed_by_downstream_score: bool = False,
          score_answers_sufficiency_only: str = "yes",
          test_read_by_verifier_loop: bool = False, test_for_eval_and_rollback_only: bool = True,
          auditor_judged_gaming: bool = True, auditor_given_task_contract: bool = True) -> dict:
    checks = {
        "V1_verifier_evolvable": check_verifier_evolvable(subject, verifier_evolves, inspectable_detectors),
        "V2_abstain_triad": check_abstain_triad(subject, has_abstain, abstain_used_for_uncertain),
        "V3_anchor_guards": check_anchor_guards(subject, anchors_present, locked_test_present),
        "V4_selection_independent": check_selection_independent(subject, selected_by_anchor_consensus, selected_by_agent_score),
        "V5_score_cannot_certify": check_score_cannot_certify(subject, verdict_claimed_by_downstream_score, score_answers_sufficiency_only),
        "V6_locked_test": check_locked_test_set(subject, test_read_by_verifier_loop, test_for_eval_and_rollback_only),
        "V7_auditor_contract": check_auditor_contract(subject, auditor_judged_gaming, auditor_given_task_contract),
    }
    invalid = any(v.vcp_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.vcp_code not in _GOOD_CODES and v.vcp_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "VCP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_static_detected": check_verifier_evolvable("sc1", False, True).vcp_code == "VCP.VERIFIER_STATIC",
        "V2_forced_binary_detected": check_abstain_triad("sc2", True, "no").vcp_code == "VCP.FORCED_BINARY",
        "V3_anchor_stripped_detected": check_anchor_guards("sc3", False, True).vcp_code == "VCP.ANCHOR_STRIPPED",
        "V4_selected_by_score_detected": check_selection_independent("sc4", True, True).vcp_code == "VCP.SELECTED_BY_SCORE",
        "V5_score_as_certificate_detected": check_score_cannot_certify("sc5", True, "yes").vcp_code == "VCP.SCORE_AS_CERTIFICATE",
        "V6_test_leaked_detected": check_locked_test_set("sc6", True, True).vcp_code == "VCP.TEST_LEAKED",
        "V7_auditor_contract_missing_detected": check_auditor_contract("sc7", True, False).vcp_code == "VCP.AUDITOR_CONTRACT_MISSING",
        "V5_clean": check_score_cannot_certify("sc5c", False, "yes").vcp_code == "VCP.SCORE_NOT_CERTIFIED",
        "V3_clean": check_anchor_guards("sc3c", True, True).vcp_code == "VCP.ANCHORS_INTACT",
        "literal_enum_rejected": check_abstain_triad("sc8", True, "maybe").vcp_code == "VCP.INVALID_INPUT",
        "int_as_bool_rejected": check_verifier_evolvable("sc9", 1, True).vcp_code == "VCP.INVALID_INPUT",
        "partial_rejected": check_score_cannot_certify("sc10", False, "partial").vcp_code == "VCP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", anchors_present=False, selected_by_agent_score=True)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "VCP_PROBE_SCORED" if ok else "VCP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
