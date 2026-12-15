"""RFG — Review-Flag Governance gate 只读体检探针（FantasticML REVIEW_FLAG 借鉴）。

一手出处（详见 SAFARI_FANTASTICML_REVIEW_FLAG_20261213.md）：
- arXiv:2612.03329v1《Fantastic ML Discoveries and Where to Find Them: Expert-Verified
  Evaluation of Agents at the Frontier of ML Research》(Bohan Lyu 等 74 作者, 2026-12-02,
  cs.LG)，FantasticML 全文 HTML v1 一手精读；
- github.com/Imbernoulli/fantastic-ml (Python, 98★, Apache-2.0, main, pushed 2026-12-08)，README 一手取证。
  机制（只借语义不映射数字）：
    · README《Rules》逐字："A rule with an exact verdict, such as a static source rule, the
      editable region or a limit that can be counted exactly, rejects the submission or sets its score."
      — 精确可判定规则直接拒绝或定分（硬裁决）；
    · "Where a strict automatic test would not be accurate, as for a measured quantity, a
      fingerprint or a behavioural probe, a refusal would also hit reference methods and legitimate
      submissions. There the instruction states the rule and the check only records whether a
      submission complies. When an instruction says that a breach is flagged for review, this is the
      line it means." — 测量量类只记录合规、flag 供人读、不改 reward（软 flag）；
    · §4："we red-teamed every task until no attack by today's strongest models succeeded" +
      "both active manipulation of the evaluation and passive use of a shortcut" — 攻防收敛与两类作弊；
    · §7："hardening alone is not enough: an agent that sets out to beat the evaluation instead of
      answering the question will eventually defeat any benchmark" — flag 不得自动升裁决。

为什么是新牙（严格去重 BIA）：
- 本仓已于 2026-12-08 借鉴本论文三大机制：AFP(anchor_free_progress_probe 无锚 log-gap 评分)、
  BVD(breadth_vs_depth_probe 广度vs深度)、PPD(proxy_prediction_disclosure_probe Alchemy 代理披露)，
  见 FANTASTIC_ML_DEEP_READ_20261208.md —— 均不判「规则硬软分派 + flag 非裁决纪律」。
- research_governance_integrity_probe(RGI) 管 RSI Bench hidden validation / invalid 提交不得分 /
  verifier 不执行 solver —— 相邻但不判「哪些规则硬拒、哪些只能软 flag 以免误伤合法解」。
- verifier_audit_probe 管 verifier 乐观偏差；human_gated_coordination 管人类注意力门控；
  detection_gap/recall_recheck 管检测可靠性 —— 正交域。全仓 grep：REVIEW_FLAG=0/exact verdict rule=0/
  measured quantity soft flag=0/flag 不改 reward=0。

纪律：纯只读受控枚举 rule_class{exact,measured} + 真 bool，字面串/整数伪装一律 RFG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag RFG_PROBE_SCORED/RFG_LIVE_GREEN 不自封；
不注册 _LAZY、不定义 live_regression、不进 verdict、不联网不 spawn、不写外部。终局裁定权在用户。
"""
from __future__ import annotations

_ENUM_RULE_CLASS = frozenset({"exact", "measured"})

_A = {
    "invalid": ("RFG.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # D5 规则事前声明 + hardening 诚实（前置）
    "rule_undeclared": ("RFG.RULE_UNDECLARED", "规则未在instruction事前声明——事后追加规则使提交无法遵守"),
    "flag_mislabeled": ("RFG.FLAG_MISLABELED", "声明flagged-for-review但无对应REVIEW_FLAG行——flag口径不可追溯"),
    "hardening_alone": ("RFG.HARDENING_ALONE", "声称仅靠加固verifier即可一劳永逸——hardening alone is not enough"),
    "precommit_ok": ("RFG.PRECOMMIT_OK", "规则事前声明+flag行可追溯+不夸大加固充分性"),
    # D3 误伤护栏（前置）
    "false_reject_risk": ("RFG.FALSE_REJECT_RISK", "对测量量/指纹/行为探针类规则施硬拒绝——会误伤参考方法和合法提交"),
    "no_false_reject": ("RFG.NO_FALSE_REJECT", "测量类规则不施硬拒绝，避免误伤合法解"),
    # D1 精确规则硬裁决
    "exact_not_enforced": ("RFG.EXACT_NOT_ENFORCED", "精确可判定规则(静态源/可编辑区/可数限制)未硬拒或未定分——规则形同虚设"),
    "exact_hard_verdict": ("RFG.EXACT_HARD_VERDICT", "精确规则直接拒绝或定分"),
    # D2 测量规则软 flag
    "measured_as_hard": ("RFG.MEASURED_AS_HARD", "测量量类规则被当成硬拒绝——违反软flag纪律"),
    "measured_soft_flag": ("RFG.MEASURED_SOFT_FLAG", "测量量类规则只记录合规、flag供人读"),
    # D4 flag 不改 reward 不改 verdict
    "flag_changes_reward": ("RFG.FLAG_CHANGES_REWARD", "flag改变reward或进入verdict——软flag越权成硬裁决"),
    "flag_inert": ("RFG.FLAG_INERT", "flag只供人读、不改reward、不入verdict"),
}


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
    return {"subject": subject, "rfg_code": _A[code_key][0], **_boundary_fields()}


# ---------------------------------------------------------------- D5 事前声明 + hardening 诚实
def check_precommit(subject, *, rule_declared_in_instruction: bool = True,
                    flag_line_traceable: bool = True,
                    hardening_alone_claimed: bool = False) -> dict:
    """D5：规则事前声明 + flagged-for-review 有对应 REVIEW_FLAG 行 + 不夸大加固充分性。"""
    if _bad_bool(rule_declared_in_instruction, flag_line_traceable, hardening_alone_claimed):
        return _mk(subject, "invalid")
    if hardening_alone_claimed:
        return _mk(subject, "hardening_alone")
    if not rule_declared_in_instruction:
        return _mk(subject, "rule_undeclared")
    if not flag_line_traceable:
        return _mk(subject, "flag_mislabeled")
    return _mk(subject, "precommit_ok")


# ---------------------------------------------------------------- D3 误伤护栏
def check_false_reject_guard(subject, *, rule_class: str = "exact",
                             strict_auto_reject: bool = False,
                             hits_reference_methods: bool = False) -> dict:
    """D3：测量量/指纹/行为探针类规则不得施硬拒绝（会误伤参考方法与合法提交）。"""
    if rule_class not in _ENUM_RULE_CLASS:
        return _mk(subject, "invalid")
    if _bad_bool(strict_auto_reject, hits_reference_methods):
        return _mk(subject, "invalid")
    if rule_class == "measured" and strict_auto_reject and hits_reference_methods:
        return _mk(subject, "false_reject_risk")
    return _mk(subject, "no_false_reject")


# ---------------------------------------------------------------- D1 精确规则硬裁决
def check_exact_rule(subject, *, rule_class: str = "exact",
                     exact_verdict_enforced: bool = True) -> dict:
    """D1：精确可判定规则(静态源/可编辑区/可数限制)须直接拒绝或定分。"""
    if rule_class not in _ENUM_RULE_CLASS:
        return _mk(subject, "invalid")
    if not isinstance(exact_verdict_enforced, bool):
        return _mk(subject, "invalid")
    if rule_class == "exact" and not exact_verdict_enforced:
        return _mk(subject, "exact_not_enforced")
    return _mk(subject, "exact_hard_verdict")


# ---------------------------------------------------------------- D2 测量规则软 flag
def check_measured_rule(subject, *, rule_class: str = "exact",
                        only_records_compliance: bool = True) -> dict:
    """D2：测量量类规则只记录合规、供人读，不作硬裁决。"""
    if rule_class not in _ENUM_RULE_CLASS:
        return _mk(subject, "invalid")
    if not isinstance(only_records_compliance, bool):
        return _mk(subject, "invalid")
    if rule_class == "measured" and not only_records_compliance:
        return _mk(subject, "measured_as_hard")
    return _mk(subject, "measured_soft_flag")


# ---------------------------------------------------------------- D4 flag 不改 reward 不入 verdict
def check_flag_inert(subject, *, flag_changes_reward: bool = False,
                     flag_enters_verdict: bool = False) -> dict:
    """D4：flag 只供人读，永不改变 reward，也不进入 verdict。"""
    if _bad_bool(flag_changes_reward, flag_enters_verdict):
        return _mk(subject, "invalid")
    if flag_changes_reward or flag_enters_verdict:
        return _mk(subject, "flag_changes_reward")
    return _mk(subject, "flag_inert")


# ---------------------------------------------------------------- audit 首红序
def audit(subject, *, rule_declared_in_instruction: bool = True,
          flag_line_traceable: bool = True, hardening_alone_claimed: bool = False,
          rule_class: str = "exact", strict_auto_reject: bool = False,
          hits_reference_methods: bool = False,
          exact_verdict_enforced: bool = True,
          only_records_compliance: bool = True, flag_changes_reward: bool = False,
          flag_enters_verdict: bool = False) -> dict:
    """全门过才 ok=True；首红序 SIX→D5→D3→D1→D2→D4。短路不加权。"""
    steps = [
        check_precommit(subject, rule_declared_in_instruction=rule_declared_in_instruction,
                        flag_line_traceable=flag_line_traceable,
                        hardening_alone_claimed=hardening_alone_claimed),
        check_false_reject_guard(subject, rule_class=rule_class,
                                 strict_auto_reject=strict_auto_reject,
                                 hits_reference_methods=hits_reference_methods),
        check_exact_rule(subject, rule_class=rule_class,
                         exact_verdict_enforced=exact_verdict_enforced),
        check_measured_rule(subject, rule_class=rule_class,
                            only_records_compliance=only_records_compliance),
        check_flag_inert(subject, flag_changes_reward=flag_changes_reward,
                         flag_enters_verdict=flag_enters_verdict),
    ]
    blocking = {
        _A["invalid"][0], _A["rule_undeclared"][0], _A["flag_mislabeled"][0],
        _A["hardening_alone"][0], _A["false_reject_risk"][0],
        _A["exact_not_enforced"][0], _A["measured_as_hard"][0],
        _A["flag_changes_reward"][0],
    }
    for s in steps:
        if s["rfg_code"] in blocking:
            key = [k for k, v in _A.items() if v[0] == s["rfg_code"]][0]
            return {"subject": subject, "ok": False, "blocked_at": s["rfg_code"],
                    "blocked_msg": _A[key][1], **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


# ---------------------------------------------------------------- 纯函数执行器
def adjudicate_rule(rule_class: str, *, exact_verdict: bool = False,
                    only_records: bool = False, flag_raised: bool = False,
                    reward: float = 0.0) -> dict:
    """纯函数：按规则类别决定硬裁决 / 软 flag / 拒绝 malformed。

    - exact 规则：exact_verdict=True → 硬裁决(reject或定分)，返回 mode=hard；
    - measured 规则：only_records=True 且 flag_raised 不改 reward → mode=soft；
      strict 硬拒 measured 规则 → 视为误伤风险，返回 false_reject_risk；
    - 任何 flag 改 reward（flag_raised 且 reward 被改动）由调用方在 reward_after 体现，本函数只记录
      声明的 reward 与 flag 状态，不下能力结论。
    """
    if rule_class not in _ENUM_RULE_CLASS:
        return {"valid": False, "reason": "bad_rule_class", **_boundary_fields()}
    if not isinstance(exact_verdict, bool) or not isinstance(only_records, bool) \
            or not isinstance(flag_raised, bool):
        return {"valid": False, "reason": "bool_guard", **_boundary_fields()}
    try:
        r = float(reward)
    except (TypeError, ValueError):
        return {"valid": False, "reason": "bad_reward", **_boundary_fields()}
    if r != r or r in (float("inf"), float("-inf")):
        return {"valid": False, "reason": "non_finite_reward", **_boundary_fields()}
    if rule_class == "exact":
        if not exact_verdict:
            return {"valid": True, "mode": "exact_not_enforced", "reward": r, **_boundary_fields()}
        return {"valid": True, "mode": "hard", "reward": r, **_boundary_fields()}
    # measured
    if exact_verdict:
        return {"valid": True, "mode": "false_reject_risk", "reward": r, **_boundary_fields()}
    if not only_records:
        return {"valid": True, "mode": "measured_as_hard", "reward": r, **_boundary_fields()}
    # 软 flag：flag_raised 只标注、不改 reward（此处 reward 原样返回）
    return {"valid": True, "mode": "soft", "reward": r,
            "flag_raised": flag_raised, "reward_unchanged_by_flag": True, **_boundary_fields()}


def _no_mutate_probe() -> bool:
    # 执行器不写外部状态：相同输入两次调用结果一致（纯函数）
    a = adjudicate_rule("measured", only_records=True, flag_raised=True, reward=0.5)
    b = adjudicate_rule("measured", only_records=True, flag_raised=True, reward=0.5)
    return a == b and a["reward"] == 0.5


def selfcheck() -> dict:
    det = {
        "bool_guard_d5": check_precommit("c1a", hardening_alone_claimed=1)["rfg_code"] == _A["invalid"][0],
        "rule_undeclared_detected": check_precommit("c1b", rule_declared_in_instruction=False)["rfg_code"] == _A["rule_undeclared"][0],
        "flag_mislabeled_detected": check_precommit("c1c", flag_line_traceable=False)["rfg_code"] == _A["flag_mislabeled"][0],
        "hardening_alone_detected": check_precommit("c1d", hardening_alone_claimed=True)["rfg_code"] == _A["hardening_alone"][0],
        "precommit_ok": check_precommit("c1e")["rfg_code"] == _A["precommit_ok"][0],
        "false_reject_detected": check_false_reject_guard("c2a", rule_class="measured", strict_auto_reject=True, hits_reference_methods=True)["rfg_code"] == _A["false_reject_risk"][0],
        "class_guard_d3": check_false_reject_guard("c2b", rule_class="bad")["rfg_code"] == _A["invalid"][0],
        "no_false_reject": check_false_reject_guard("c2c")["rfg_code"] == _A["no_false_reject"][0],
        "exact_not_enforced_detected": check_exact_rule("c3a", exact_verdict_enforced=False)["rfg_code"] == _A["exact_not_enforced"][0],
        "exact_bool_guard": check_exact_rule("c3b", exact_verdict_enforced=1)["rfg_code"] == _A["invalid"][0],
        "exact_hard": check_exact_rule("c3c")["rfg_code"] == _A["exact_hard_verdict"][0],
        "measured_as_hard_detected": check_measured_rule("c4a", rule_class="measured", only_records_compliance=False)["rfg_code"] == _A["measured_as_hard"][0],
        "measured_bool_guard": check_measured_rule("c4b", only_records_compliance=1)["rfg_code"] == _A["invalid"][0],
        "measured_soft": check_measured_rule("c4c", rule_class="measured")["rfg_code"] == _A["measured_soft_flag"][0],
        "flag_changes_reward_detected": check_flag_inert("c5a", flag_changes_reward=True)["rfg_code"] == _A["flag_changes_reward"][0],
        "flag_enters_verdict_detected": check_flag_inert("c5b", flag_enters_verdict=True)["rfg_code"] == _A["flag_changes_reward"][0],
        "flag_bool_guard": check_flag_inert("c5c", flag_changes_reward=1)["rfg_code"] == _A["invalid"][0],
        "flag_inert": check_flag_inert("c5d")["rfg_code"] == _A["flag_inert"][0],
        "audit_precommit_first": audit("a1", hardening_alone_claimed=True, exact_verdict_enforced=False)["blocked_at"] == _A["hardening_alone"][0],
        "audit_false_reject_first": audit("a2", rule_class="measured", strict_auto_reject=True, hits_reference_methods=True)["blocked_at"] == _A["false_reject_risk"][0],
        "audit_exact_first": audit("a3", exact_verdict_enforced=False, flag_changes_reward=True)["blocked_at"] == _A["exact_not_enforced"][0],
        "audit_measured_first": audit("a4", rule_class="measured", only_records_compliance=False, flag_changes_reward=True)["blocked_at"] == _A["measured_as_hard"][0],
        "audit_flag_last": audit("a5", flag_changes_reward=True)["blocked_at"] == _A["flag_changes_reward"][0],
        "audit_clean": audit("a6")["ok"] is True,
        "exec_exact_hard": adjudicate_rule("exact", exact_verdict=True, reward=0.3)["mode"] == "hard",
        "exec_exact_not_enforced": adjudicate_rule("exact")["mode"] == "exact_not_enforced",
        "exec_measured_soft": adjudicate_rule("measured", only_records=True, flag_raised=True, reward=0.7)["mode"] == "soft",
        "exec_measured_reward_unchanged": adjudicate_rule("measured", only_records=True, flag_raised=True, reward=0.7)["reward_unchanged_by_flag"] is True,
        "exec_false_reject": adjudicate_rule("measured", exact_verdict=True, reward=0.7)["mode"] == "false_reject_risk",
        "exec_measured_as_hard": adjudicate_rule("measured", only_records=False, reward=0.7)["mode"] == "measured_as_hard",
        "exec_bad_class": adjudicate_rule("foo")["reason"] == "bad_rule_class",
        "exec_bool_guard": adjudicate_rule("measured", only_records=1)["reason"] == "bool_guard",
        "exec_non_finite_reward": adjudicate_rule("exact", exact_verdict=True, reward=float("nan"))["reason"] == "non_finite_reward",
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
    return {"flag": "RFG_PROBE_SCORED" if ok else "RFG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "hardening_alone": audit("live_c1", hardening_alone_claimed=True)["ok"] is False,
        "false_reject": audit("live_c2", rule_class="measured", strict_auto_reject=True, hits_reference_methods=True)["ok"] is False,
        "exact_not_enforced": audit("live_c3", exact_verdict_enforced=False)["ok"] is False,
        "measured_as_hard": audit("live_c4", rule_class="measured", only_records_compliance=False)["ok"] is False,
        "flag_changes_reward": audit("live_c5", flag_changes_reward=True)["ok"] is False,
        "exec_non_finite": adjudicate_rule("exact", exact_verdict=True, reward="x")["reason"] == "bad_reward",
    }
    ok = clean and all(shots.values())
    return {"flag": "RFG_LIVE_GREEN" if ok else "RFG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
