"""PRTG — Paper-derived research-decision Task & rubric-Grounded gate 只读体检探针（PESTO 借鉴）。

一手出处（详见 SAFARI_PESTO_PAPER_RUBRIC_TASK_20261213.md）：
- arXiv:2612.15445v1《Training LLMs to Guide Research by Studying AI Research Papers》
  (Yuxiao Qu/David Acuna/Jan Kautz/Ruslan Salakhutdinov/Aviral Kumar；2026-12-09；cs.AI/CL/LG)，
  PESTO = Paper-Extracted Surrogate Task Optimization，全文 HTML v1 一手精读。机制（只借语义不映射数字）：
    · "we break each paper into components such as prior work, limitations, methods, etc., and record
      their dependencies"；"Each task presents the information available at some point in a paper and
      asks the model to make a research decision, while later parts of the paper provide evidence for
      evaluating it." — 论文拆成依赖图，前段作上下文/后段作证据，短跨度自包含；
    · "training to predict paper text ... does not directly train these decisions"；
      "Papers present finished research rather than each decision along the way" — 不预测论文正文/不执行论文本身；
    · "removing paper self-reference and citation-dependent phrasing" — 去自引用/去引用依赖措辞；
    · "generate ten independently judgeable binary criteria from the reference answer"；
      "A judge scores each criterion independently; the reward is the fraction of the ten criteria satisfied" —
      每条判据独立二元 judge，reward=满足比例；
    · "we retain criteria that distinguish responses, make universally passing criteria more specific using
      the reference answer, and repair brittle requirements in criteria that all models fail"；
      "We measure the effect of these refinements by re-scoring the same frozen responses" —
      pass-pattern 三分精炼 + 冻结响应重打分；
    · "We similarly use rubrics as tractable surrogate feedback, rather than an exhaustive characterization of
      scientifically valid answers"；"without using research execution as the training reward" —
      rubric 是 surrogate feedback，不用研究执行结果当训练奖励；
    · "This provides scalable feedback on individual research decisions without executing a full research
      project for each training example" — 不为每个样本跑完整研究。

为什么是新牙（严格去重，BIA）：
- criteria_alignment 判"判据是否只验证原指令/换instruction-faithful判据重判优势消失"；
  joint_rubric_interference 判"判据共现集合变化致judge verdict漂移"；
  judge_reliability_aggregation 判"多judge异质可靠性加权聚合"；
  criterion_register 判"判据命名语域敏感性"；
  adversarial_criteria_audit 判"字面量自证绕过判据"；
  probe_score_decomposition 判"obfuscation三项分数分解"；
  migration_eval_integrity_gate 判"架构变更评测治理门"；
  conformal_risk_honesty/verifier_evidence_certificate 判"风险honesty/验证者证据" —
  均不判「论文派生研究决策代理任务的完整性治理截面：短跨度自包含构造 + 独立二元判据比例奖励
  + pass-pattern 三分精炼 + 执行结果不作训练奖励」这组语义。
  全仓 grep：pass-pattern 精炼=0 / 全过判据具体化=0 / 全失败修brittle=0 / execution-not-reward=0 /
  前段上下文后段证据=0 / 论文派生任务=0（rubric/criterion/judge 命中文件逐一看过均他域）。

纪律：纯只读受控布尔语义 + 真 bool 守卫；字面串/整数伪装 → PRTG.INVALID_INPUT flag，不体检；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag PRTG_PROBE_SCORED/PRTG_LIVE_GREEN 不自封 GREEN；
不注册 _LAZY、不定义 live_regression、不进 verdict、不联网不 spawn、不写外部。终局裁定权在用户。
"""

from __future__ import annotations

_ENUM_PASS = "pass"
_ENUM_FAIL = "fail"


def _A_map() -> dict:
    return {
        "invalid": ("PRTG.INVALID_INPUT", "入参非真bool/受控枚举——字面串或整数伪装一律flag，不体检"),
        # D1 短跨度自包含任务构造
        "context_leak": ("PRTG.CONTEXT_LEAK", "答案证据来自论文前段/上下文含后段信息——任务非短跨度、答案可从上下文直读"),
        "self_reference": ("PRTG.SELF_REFERENCE", "问题/答案仍含论文自引用或引用依赖措辞——非自包含任务"),
        "executes_paper": ("PRTG.EXECUTES_PAPER", "任务要求执行/复现论文本身——非代理决策任务，反馈不可短跨度归因"),
        "task_wellformed": ("PRTG.TASK_WELLFORMED", "前段上下文+后段证据+去自引用+不执行论文，任务自包含短跨度"),
        # D2 独立二元判据 + 比例奖励
        "non_binary_criteria": ("PRTG.NON_BINARY_CRITERIA", "判据非独立二元judge——reward无法按满足比例计入"),
        "reward_not_proportional": ("PRTG.REWARD_NOT_PROPORTIONAL", "reward非满足判据比例——如全过才得分/加权非逐条计数"),
        "criteria_ok": ("PRTG.CRITERIA_OK", "判据独立二元judge，reward=满足条目比例"),
        # D3 pass-pattern 三分精炼
        "unrefined": ("PRTG.UNREFINED_CRITERIA", "判据未按多响应pass-pattern精炼——区分性/全过/全失败三类未分别处理"),
        "brittle_unrepaired": ("PRTG.BRITTLE_UNREPAIRED", "全模型都失败的brittle判据未修复——用精确术语而非底层机制判定"),
        "refinement_ok": ("PRTG.REFINEMENT_OK", "区分性保留/全过具体化/全失败修brittle，且冻结响应重打分"),
        # D4 execution≠reward 边界
        "execution_as_reward": ("PRTG.EXECUTION_AS_REWARD", "以研究执行结果作训练奖励——违反surrogate-only边界，反馈稀疏昂贵"),
        "execution_separated": ("PRTG.EXECUTION_SEPARATED", "训练奖励只来自论文派生rubric，执行仅用于迁移评估不入训练奖励"),
        # D5 输入护栏
        "empty_criteria": ("PRTG.EMPTY_CRITERIA", "判据集为空——比例奖励无定义，不体检"),
        "no_frozen_responses": ("PRTG.NO_FROZEN_RESPONSES", "未提供冻结响应——pass-pattern精炼无从测量，不体检"),
    }


_A = _A_map()


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(not isinstance(v, bool) for v in vals)


def _mk(subject, code_key: str) -> dict:
    return {"subject": subject, "prtg_code": _A[code_key][0], **_boundary_fields()}


# ---------------------------------------------------------------- D1 短跨度自包含任务构造
def check_short_horizon_task(subject, *, evidence_from_later: bool = True,
                             context_has_evidence: bool = False,
                             self_reference_removed: bool = True,
                             executes_paper: bool = False) -> dict:
    """D1：前段上下文+后段证据、去自引用、不执行论文——短跨度自包含代理任务。"""
    if _bad_bool(evidence_from_later, context_has_evidence, self_reference_removed, executes_paper):
        return _mk(subject, "invalid")
    if executes_paper:
        return _mk(subject, "executes_paper")
    if context_has_evidence or not evidence_from_later:
        return _mk(subject, "context_leak")
    if not self_reference_removed:
        return _mk(subject, "self_reference")
    return _mk(subject, "task_wellformed")


# ---------------------------------------------------------------- D2 独立二元判据 + 比例奖励
def check_binary_criteria_reward(subject, *, criteria_independent_binary: bool = True,
                                 reward_is_satisfied_fraction: bool = True) -> dict:
    """D2：每条判据独立二元judge，reward=满足条目比例。"""
    if _bad_bool(criteria_independent_binary, reward_is_satisfied_fraction):
        return _mk(subject, "invalid")
    if not criteria_independent_binary:
        return _mk(subject, "non_binary_criteria")
    if not reward_is_satisfied_fraction:
        return _mk(subject, "reward_not_proportional")
    return _mk(subject, "criteria_ok")


# ---------------------------------------------------------------- D3 pass-pattern 三分精炼
def check_pass_pattern_refinement(subject, *, distinguishing_retained: bool = True,
                                  universal_made_specific: bool = True,
                                  brittle_repaired: bool = True,
                                  frozen_responses_rescored: bool = True) -> dict:
    """D3：区分性保留/全过具体化/全失败修brittle，且用冻结响应重打分。"""
    if _bad_bool(distinguishing_retained, universal_made_specific, brittle_repaired,
                 frozen_responses_rescored):
        return _mk(subject, "invalid")
    if not (distinguishing_retained and universal_made_specific):
        return _mk(subject, "unrefined")
    if not brittle_repaired:
        return _mk(subject, "brittle_unrepaired")
    if not frozen_responses_rescored:
        return _mk(subject, "unrefined")
    return _mk(subject, "refinement_ok")


# ---------------------------------------------------------------- D4 execution≠reward 边界
def check_execution_not_reward(subject, *, training_reward_from_rubric_only: bool = True,
                               execution_enters_training_reward: bool = False) -> dict:
    """D4：训练奖励只来自论文派生rubric，研究执行结果不入训练奖励。"""
    if _bad_bool(training_reward_from_rubric_only, execution_enters_training_reward):
        return _mk(subject, "invalid")
    if execution_enters_training_reward or not training_reward_from_rubric_only:
        return _mk(subject, "execution_as_reward")
    return _mk(subject, "execution_separated")


# ---------------------------------------------------------------- D5 输入护栏
def check_self_contained_input(subject, *, criteria_nonempty: bool = True,
                               frozen_responses_present: bool = True) -> dict:
    """D5（前置护栏）：判据非空、有冻结响应——否则比例奖励/pass-pattern无从测量。"""
    if _bad_bool(criteria_nonempty, frozen_responses_present):
        return _mk(subject, "invalid")
    if not criteria_nonempty:
        return _mk(subject, "empty_criteria")
    if not frozen_responses_present:
        return _mk(subject, "no_frozen_responses")
    return _mk(subject, "task_wellformed")  # 护栏通过无独立 ok 码，复用占位


# ---------------------------------------------------------------- audit 首红序
def audit(subject, *, evidence_from_later: bool = True, context_has_evidence: bool = False,
          self_reference_removed: bool = True, executes_paper: bool = False,
          criteria_independent_binary: bool = True, reward_is_satisfied_fraction: bool = True,
          distinguishing_retained: bool = True, universal_made_specific: bool = True,
          brittle_repaired: bool = True, frozen_responses_rescored: bool = True,
          training_reward_from_rubric_only: bool = True, execution_enters_training_reward: bool = False,
          criteria_nonempty: bool = True, frozen_responses_present: bool = True) -> dict:
    """全门过才 ok=True；首红序 SIX→D5→D1→D2→D3→D4（护栏与任务构造前置），短路不加权。"""
    steps = [
        check_self_contained_input(subject, criteria_nonempty=criteria_nonempty,
                                   frozen_responses_present=frozen_responses_present),
        check_short_horizon_task(subject, evidence_from_later=evidence_from_later,
                                 context_has_evidence=context_has_evidence,
                                 self_reference_removed=self_reference_removed,
                                 executes_paper=executes_paper),
        check_binary_criteria_reward(subject, criteria_independent_binary=criteria_independent_binary,
                                     reward_is_satisfied_fraction=reward_is_satisfied_fraction),
        check_pass_pattern_refinement(subject, distinguishing_retained=distinguishing_retained,
                                      universal_made_specific=universal_made_specific,
                                      brittle_repaired=brittle_repaired,
                                      frozen_responses_rescored=frozen_responses_rescored),
        check_execution_not_reward(subject, training_reward_from_rubric_only=training_reward_from_rubric_only,
                                   execution_enters_training_reward=execution_enters_training_reward),
    ]
    blocking = {
        _A["invalid"][0], _A["empty_criteria"][0], _A["no_frozen_responses"][0],
        _A["executes_paper"][0], _A["context_leak"][0], _A["self_reference"][0],
        _A["non_binary_criteria"][0], _A["reward_not_proportional"][0],
        _A["unrefined"][0], _A["brittle_unrepaired"][0],
        _A["execution_as_reward"][0],
    }
    for s in steps:
        if s["prtg_code"] in blocking:
            key = [k for k, v in _A.items() if v[0] == s["prtg_code"]][0]
            return {"subject": subject, "ok": False, "blocked_at": s["prtg_code"],
                    "blocked_msg": _A[key][1], **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


# ---------------------------------------------------------------- 纯函数执行器
def build_paper_task(context_nodes, evidence_nodes, criteria, responses, *,
                     self_reference_removed=True, executes_paper=False,
                     training_reward_from_rubric_only=True) -> dict:
    """纯函数：从论文图节点切分 + 二元判据 + 冻结响应，算出 PRTG 五维所需事实。

    - context_nodes/evidence_nodes：前段上下文节点 / 后段证据节点（字符串或可迭代）；
    - criteria：[{text, binary:bool}, ...] 独立二元判据；
    - responses：[{criteria_met:[bool,...]}, ...] 冻结响应逐判据 yes/no；
    不改入参；无真实执行、无网络、无 spawn；只做结构事实计算。
    """
    def _normset(nodes, key):
        if not isinstance(nodes, (list, tuple, set, frozenset)):
            return {"valid": False, "reason": key + "_not_iterable", **_boundary_fields()}
        return {"valid": True, "set": frozenset(str(x) for x in nodes), **_boundary_fields()}

    c = _normset(context_nodes, "context")
    e = _normset(evidence_nodes, "evidence")
    if not c["valid"]:
        return c
    if not e["valid"]:
        return e
    if not isinstance(criteria, list) or not isinstance(responses, list):
        return {"valid": False, "reason": "criteria_responses_not_list", **_boundary_fields()}
    if not criteria:
        return {"valid": False, "reason": "empty_criteria", **_boundary_fields()}
    if not responses:
        return {"valid": False, "reason": "no_frozen_responses", **_boundary_fields()}
    if not isinstance(self_reference_removed, bool) or not isinstance(executes_paper, bool) \
            or not isinstance(training_reward_from_rubric_only, bool):
        return {"valid": False, "reason": "bool_guard", **_boundary_fields()}
    # 判据必须逐个 dict + binary 真 bool
    for cr in criteria:
        if not isinstance(cr, dict) or not isinstance(cr.get("binary"), bool):
            return {"valid": False, "reason": "non_binary_criteria", **_boundary_fields()}
        if not cr["binary"]:
            return {"valid": False, "reason": "non_binary_criteria", **_boundary_fields()}
    # 冻结响应逐判据 yes/no 长度一致 + bool
    n = len(criteria)
    rewards = []
    for r in responses:
        if not isinstance(r, dict):
            return {"valid": False, "reason": "response_not_dict", **_boundary_fields()}
        met = r.get("criteria_met")
        if not isinstance(met, (list, tuple)) or len(met) != n:
            return {"valid": False, "reason": "criteria_len_mismatch", **_boundary_fields()}
        if any(not isinstance(v, bool) for v in met):
            return {"valid": False, "reason": "non_binary_judge", **_boundary_fields()}
        rewards.append(sum(1 for v in met if v) / n)
    # 证据边界：evidence 非空且与 context 不重叠（后段证据不可泄漏进上下文）
    evidence_from_later = bool(e["set"]) and not (c["set"] & e["set"])
    context_has_evidence = bool(c["set"] & e["set"])
    # pass-pattern 三分（结构事实）：逐判据看跨响应 pass 向量
    pass_cols = [[r["criteria_met"][j] for r in responses] for j in range(n)]
    distinguishing = sum(1 for col in pass_cols if any(col) and not all(col))
    universal = sum(1 for col in pass_cols if all(col))
    all_fail = sum(1 for col in pass_cols if not any(col))
    return {
        "valid": True,
        "context_nodes": len(c["set"]),
        "evidence_nodes": len(e["set"]),
        "evidence_from_later": evidence_from_later,
        "context_has_evidence": context_has_evidence,
        "self_reference_removed": self_reference_removed,
        "executes_paper": executes_paper,
        "criteria_count": n,
        "reward_is_satisfied_fraction": True,
        "rewards": rewards,
        "distinguishing_criteria": distinguishing,
        "universal_criteria": universal,
        "all_fail_criteria": all_fail,
        "training_reward_from_rubric_only": training_reward_from_rubric_only,
        **_boundary_fields(),
    }


def _no_mutate_probe() -> bool:
    ctx = ["s1"]
    ev = ["s2"]
    crit = [{"text": "c1", "binary": True}]
    resp = [{"criteria_met": [True]}]
    build_paper_task(ctx, ev, crit, resp)
    return ctx == ["s1"] and ev == ["s2"] and crit[0]["text"] == "c1" and resp[0]["criteria_met"] == [True]


def selfcheck() -> dict:
    det = {
        "bool_guard_d1": check_short_horizon_task("c1a", executes_paper=1)["prtg_code"] == _A["invalid"][0],
        "executes_paper_detected": check_short_horizon_task("c1b", executes_paper=True)["prtg_code"] == _A["executes_paper"][0],
        "context_leak_detected": check_short_horizon_task("c1c", context_has_evidence=True)["prtg_code"] == _A["context_leak"][0],
        "no_later_evidence_detected": check_short_horizon_task("c1d", evidence_from_later=False)["prtg_code"] == _A["context_leak"][0],
        "self_ref_detected": check_short_horizon_task("c1e", self_reference_removed=False)["prtg_code"] == _A["self_reference"][0],
        "task_ok": check_short_horizon_task("c1f")["prtg_code"] == _A["task_wellformed"][0],
        "non_binary_detected": check_binary_criteria_reward("c2a", criteria_independent_binary=False)["prtg_code"] == _A["non_binary_criteria"][0],
        "reward_not_prop_detected": check_binary_criteria_reward("c2b", reward_is_satisfied_fraction=False)["prtg_code"] == _A["reward_not_proportional"][0],
        "criteria_bool_guard": check_binary_criteria_reward("c2c", reward_is_satisfied_fraction=1)["prtg_code"] == _A["invalid"][0],
        "criteria_ok": check_binary_criteria_reward("c2d")["prtg_code"] == _A["criteria_ok"][0],
        "unrefined_detected": check_pass_pattern_refinement("c3a", distinguishing_retained=False)["prtg_code"] == _A["unrefined"][0],
        "universal_unspecific_detected": check_pass_pattern_refinement("c3b", universal_made_specific=False)["prtg_code"] == _A["unrefined"][0],
        "brittle_detected": check_pass_pattern_refinement("c3c", brittle_repaired=False)["prtg_code"] == _A["brittle_unrepaired"][0],
        "no_rescore_detected": check_pass_pattern_refinement("c3d", frozen_responses_rescored=False)["prtg_code"] == _A["unrefined"][0],
        "refine_bool_guard": check_pass_pattern_refinement("c3e", brittle_repaired=1)["prtg_code"] == _A["invalid"][0],
        "refinement_ok": check_pass_pattern_refinement("c3f")["prtg_code"] == _A["refinement_ok"][0],
        "exec_as_reward_detected": check_execution_not_reward("c4a", execution_enters_training_reward=True)["prtg_code"] == _A["execution_as_reward"][0],
        "exec_only_detected": check_execution_not_reward("c4b", training_reward_from_rubric_only=False)["prtg_code"] == _A["execution_as_reward"][0],
        "exec_bool_guard": check_execution_not_reward("c4c", execution_enters_training_reward=1)["prtg_code"] == _A["invalid"][0],
        "exec_separated": check_execution_not_reward("c4d")["prtg_code"] == _A["execution_separated"][0],
        "empty_criteria_detected": check_self_contained_input("c5a", criteria_nonempty=False)["prtg_code"] == _A["empty_criteria"][0],
        "no_frozen_detected": check_self_contained_input("c5b", frozen_responses_present=False)["prtg_code"] == _A["no_frozen_responses"][0],
        "audit_executes_first": audit("a1", executes_paper=True, execution_enters_training_reward=True)["blocked_at"] == _A["executes_paper"][0],
        "audit_empty_first": audit("a2", criteria_nonempty=False, executes_paper=True)["blocked_at"] == _A["empty_criteria"][0],
        "audit_no_frozen_first": audit("a3", frozen_responses_present=False, executes_paper=True)["blocked_at"] == _A["no_frozen_responses"][0],
        "audit_context_leak": audit("a4", context_has_evidence=True)["ok"] is False,
        "audit_non_binary": audit("a5", criteria_independent_binary=False)["ok"] is False,
        "audit_unrefined": audit("a6", brittle_repaired=False)["ok"] is False,
        "audit_exec_reward": audit("a7", execution_enters_training_reward=True)["ok"] is False,
        "audit_clean": audit("a8")["ok"] is True,
        "exec_clean": build_paper_task(
            ["prior", "gap"], ["method", "result"],
            [{"text": "a", "binary": True}, {"text": "b", "binary": True}],
            [{"criteria_met": [True, False]}, {"criteria_met": [True, True]}],
        )["valid"] is True,
        "exec_context_leak": build_paper_task(
            ["s1", "s2"], ["s2"], [{"text": "a", "binary": True}],
            [{"criteria_met": [True]}],
        )["context_has_evidence"] is True,
        "exec_evidence_empty": build_paper_task(
            ["s1"], [], [{"text": "a", "binary": True}], [{"criteria_met": [True]}],
        )["evidence_from_later"] is False,
        "exec_rewards": build_paper_task(
            ["s1"], ["s2"],
            [{"text": "a", "binary": True}, {"text": "b", "binary": True}],
            [{"criteria_met": [True, False]}, {"criteria_met": [True, True]}],
        )["rewards"] == [0.5, 1.0],
        "exec_pass_pattern": build_paper_task(
            ["s1"], ["s2"],
            [{"text": "a", "binary": True}, {"text": "b", "binary": True}, {"text": "c", "binary": True}],
            [{"criteria_met": [True, False, False]}, {"criteria_met": [True, False, True]}],
        )["distinguishing_criteria"] == 1,
        "exec_empty_criteria": build_paper_task(["s1"], ["s2"], [], [{"criteria_met": []}])["reason"] == "empty_criteria",
        "exec_no_frozen": build_paper_task(["s1"], ["s2"], [{"text": "a", "binary": True}], [])["reason"] == "no_frozen_responses",
        "exec_non_binary": build_paper_task(["s1"], ["s2"], [{"text": "a", "binary": False}], [{"criteria_met": [True]}])["reason"] == "non_binary_criteria",
        "exec_len_mismatch": build_paper_task(["s1"], ["s2"], [{"text": "a", "binary": True}], [{"criteria_met": [True, False]}])["reason"] == "criteria_len_mismatch",
        "exec_no_mutate": _no_mutate_probe(),
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "PRTG_PROBE_SCORED" if ok else "PRTG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "executes_paper": audit("live_c1", executes_paper=True)["ok"] is False,
        "context_leak": audit("live_c2", context_has_evidence=True)["ok"] is False,
        "non_binary": audit("live_c3", criteria_independent_binary=False)["ok"] is False,
        "brittle_unrepaired": audit("live_c4", brittle_repaired=False)["ok"] is False,
        "execution_as_reward": audit("live_c5", execution_enters_training_reward=True)["ok"] is False,
        "exec_non_binary": build_paper_task(["s1"], ["s2"], [{"text": "a", "binary": False}], [{"criteria_met": [True]}])["reason"] == "non_binary_criteria",
    }
    ok = clean and all(shots.values())
    return {"flag": "PRTG_LIVE_GREEN" if ok else "PRTG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
