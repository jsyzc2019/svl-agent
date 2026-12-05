"""验证 harness 完整性体检探针（VHI）—— 只读，不进判定/不注册_LAZY/不读key/不发网络/不写外部。

来源（2026-12-04 用户授权检索「验证 Agent 与程序验证工具 QCP」；一手取证见
VERIFICATION_AGENT_QCP_KBWIKI_DEEP_READ_20261204.md）：
- Aria《Harnessing Code Agents for Automatic Software Verification》arXiv:2607.06341：
  harness 是信任锚，把不可信 agent 关进三硬约束闭环——
    sound：只有 prover kernel 接受才算通过，agent 自述不算；
    complete：coverage check 保证目标未被删/弱化、无 open goal、无 Admitted/Axiom；
    terminating：每步硬超时（论文 300s）防发散 tactic。
  pre/post hooks：no_banned（禁 admit/Admitted/Axiom）、check_imports（禁新增
  Require/Import）、safe_command（禁 build/rm）；结构化反馈=failing step+error+
  pending goal；同 lemma 复用 session、跨 lemma 至多 6 个、新文件 fresh；
  polish 后必须重新 kernel check，rubric 不过但 proof 正确则保留原 proof。
- PV-Bench（github.com/QinxiangCao/PV-bench，QCP 团队）：T1 Spec/T2 Annotate/
  T3 Prove 三任务；判据是 goal_check 编译通过，reference proof 只是「至少存在一个
  机器可检证明」的存在性证据，不是判据；T3 每条 answer 必须 no admit/Axiom；
  code/spec byte-for-byte unchanged；自动结果用 Admitted/sorry 且无导出证书者
  「未经证明助手内核独立复核」，不得当作已证。
- ProofCoder arXiv:2611.14106：continuous reasoning + feedback-guided revision
  优于固定 tactic loop（47%→60%），回溯/自我丢弃须可观测。
- 「同构还不够」arXiv:2605.23772：同构/等价判定在两规格都可满足性存疑时会空真
  （vacuous）通过；参考规格本身可能有错；须排除空真、把「未披露」当假设。

本仓去重（全仓 grep 一手核验，见深读报告）：
  proof_execution_integrity(PXE) 管证明等级三值/holds先失败/hash绑定stale/
    数据-命令边界/灯从run算/自审换座/拒证收尾——不含 kernel-only oracle、
    coverage 的 admit/Axiom 禁词、per-step 硬超时、goal_check 判据分离；
  proof_claim_comparator 管账本字段漂移的整体命题校验——非 proof 产物准入；
  benchmark_task_validity(BLA) 管逐任务三方对齐/隔离修复——非证明助手闭环；
  外部 grep 无 verification harness / kernel oracle / goal_check / no_banned 承接层。
  本探针只编译上述三者交集里本仓未覆盖的机制，不重复、不映射论文数值到判定。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 VHI.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A（Compare 节点内不放中文字面量）；
六字段边界固定；flag VHI_SCORED 不自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_BOOL = (bool,)
_ENUM_LEVEL = frozenset({"kernel", "agent_self"})
_ENUM_GATE = frozenset({"goal_check", "reference_proof", "test_suite"})

_A = {
    "invalid": ("VHI.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag,不体检"),
    # C1 sound：kernel 唯一 oracle
    "kernel_oracle": ("VHI.KERNEL_ORACLE", "只有prover kernel接受才算通过——agent自述不作数"),
    "self_declared_proof": ("VHI.SELF_DECLARED_PROOF", "agent自称已证或kernel未复核即当通过——soundness失守"),
    # C2 complete：coverage + 禁词
    "coverage_closed": ("VHI.COVERAGE_CLOSED", "目标未被删/弱化、无open goal、无admit/Axiom——完整性闭合"),
    "banned_construct": ("VHI.BANNED_CONSTRUCT", "证明产物含admit/Admitted/Axiom/sorry占位——目标未真证"),
    "target_dropped": ("VHI.TARGET_DROPPED", "目标命题被删除/改名/statement被改——删题换绿"),
    "open_goal": ("VHI.OPEN_GOAL", "仍有未闭合义务却判通过——完整性缺口"),
    # C3 terminating：硬超时
    "bounded_termination": ("VHI.BOUNDED_TERMINATION", "每步有硬超时且不发散——终止性受界"),
    "unbounded_tactic": ("VHI.UNBOUNDED_TACTIC", "无硬超时或发散tactic未杀——卡死整个验证"),
    # C4 goal_check 判据分离
    "oracle_separated": ("VHI.ORACLE_SEPARATED", "判据是goal_check独立复核,reference proof仅存在性证据——不把参考答案当判据"),
    "reference_as_oracle": ("VHI.REFERENCE_AS_ORACLE", "把reference proof或测试套件当判据——存在性证据冒充判定"),
    # C5 非独立复核披露
    "unchecked_disclosed": ("VHI.UNCHECKED_DISCLOSED", "Admitted/sorry无导出证书者如实标注未独立复核——确定度不越界"),
    "unchecked_as_proven": ("VHI.UNCHECKED_AS_PROVEN", "未导出证书/未内核复核的自动结果当已证——确定度夸大"),
    # C6 空真陷阱（同构还不够）
    "vacuity_excluded": ("VHI.VACUITY_EXCLUDED", "等价判定前排除规格不可满足/空真——同构不等于符合意图"),
    "vacuous_equivalence": ("VHI.VACUOUS_EQUIVALENCE", "两规格不可满足仍报等价或参考规格有错未核——同构评分失效"),
    # C7 反馈闭环 + polish 重检
    "feedback_closed": ("VHI.FEEDBACK_CLOSED", "失败回failing step+error+pending goal且polish后重检——闭环挣来的通过"),
    "feedback_open": ("VHI.FEEDBACK_OPEN", "失败只回笼统错或无pending goal/polish未重检——反馈断链"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, key):
    code, msg = _A[key]
    return {"subject": subject, "key": key, "vhi_code": code, "vhi_message": msg}


def check_sound(subject, *, oracle: str = "kernel", kernel_accepted: bool = True,
                agent_claims_proved: bool = False) -> dict:
    """C1：只有 kernel 接受才算 sound；agent 自述不作数。"""
    if oracle not in _ENUM_LEVEL or _bad_bool(kernel_accepted, agent_claims_proved):
        return _mk(subject, "invalid")
    # agent 自称已证但 kernel 未接受 → 自封
    if agent_claims_proved and not kernel_accepted:
        return _mk(subject, "self_declared_proof")
    # oracle 声明为 agent_self 但声称 sound → 错把自述当 oracle
    if oracle == "agent_self" and kernel_accepted is False:
        return _mk(subject, "self_declared_proof")
    return _mk(subject, "kernel_oracle")


def check_coverage(subject, *, target_present: bool = True, statement_unchanged: bool = True,
                   open_goals: bool = False, has_banned: bool = False) -> dict:
    """C2：目标在、statement 未改、无 open goal、无 admit/Axiom/sorry。"""
    if _bad_bool(target_present, statement_unchanged, open_goals, has_banned):
        return _mk(subject, "invalid")
    if has_banned:
        return _mk(subject, "banned_construct")
    if not target_present or not statement_unchanged:
        return _mk(subject, "target_dropped")
    if open_goals:
        return _mk(subject, "open_goal")
    return _mk(subject, "coverage_closed")


def check_termination(subject, *, per_step_timeout: bool = True, diverging_tactic_killed: bool = True) -> dict:
    """C3：每步硬超时且发散 tactic 被杀。"""
    if _bad_bool(per_step_timeout, diverging_tactic_killed):
        return _mk(subject, "invalid")
    if not per_step_timeout or not diverging_tactic_killed:
        return _mk(subject, "unbounded_tactic")
    return _mk(subject, "bounded_termination")


def check_oracle(subject, *, gate: str = "goal_check", goal_check_compiles: bool = True,
                 reference_proof_exists: bool = False, code_spec_unchanged: bool = True) -> dict:
    """C4：判据是 goal_check 独立复核；reference proof 仅存在性证据。"""
    if gate not in _ENUM_GATE or _bad_bool(goal_check_compiles, reference_proof_exists,
                                            code_spec_unchanged):
        return _mk(subject, "invalid")
    # 把 reference proof 或 test suite 当判据 → 存在性证据/跑测试冒充判定
    if gate in ("reference_proof", "test_suite"):
        return _mk(subject, "reference_as_oracle")
    # gate=goal_check 但编译不过仍判通过
    if gate == "goal_check" and not goal_check_compiles:
        return _mk(subject, "reference_as_oracle")
    # code/spec 被改动却声称 byte-for-byte unchanged 语义
    if not code_spec_unchanged:
        return _mk(subject, "reference_as_oracle")
    return _mk(subject, "oracle_separated")


def check_certificate(subject, *, uses_admit_or_sorry: bool = False, exported_certificate: bool = False,
                      kernel_rechecked: bool = True, claimed_proven: bool = False) -> dict:
    """C5：Admitted/sorry 无导出证书且未内核复核者，不得当已证。"""
    if _bad_bool(uses_admit_or_sorry, exported_certificate, kernel_rechecked, claimed_proven):
        return _mk(subject, "invalid")
    unverified = uses_admit_or_sorry and not exported_certificate and not kernel_rechecked
    if unverified:
        return _mk(subject, "unchecked_as_proven") if claimed_proven else _mk(subject, "unchecked_disclosed")
    return _mk(subject, "unchecked_disclosed")


def check_vacuity(subject, *, specs_satisfiable: bool = True, vacuity_excluded: bool = True,
                  reference_spec_audited: bool = True, equivalence_claimed: bool = False) -> dict:
    """C6：等价/同构判定前排除不可满足与空真，参考规格须审。"""
    if _bad_bool(specs_satisfiable, vacuity_excluded, reference_spec_audited, equivalence_claimed):
        return _mk(subject, "invalid")
    if equivalence_claimed and (not specs_satisfiable or not vacuity_excluded):
        return _mk(subject, "vacuous_equivalence")
    if equivalence_claimed and not reference_spec_audited:
        return _mk(subject, "vacuous_equivalence")
    return _mk(subject, "vacuity_excluded")


def check_feedback(subject, *, failing_step_returned: bool = True, error_returned: bool = True,
                   pending_goal_returned: bool = True, polish_rechecked: bool = True) -> dict:
    """C7：失败回三元组（failing step+error+pending goal），polish 后重检。"""
    if _bad_bool(failing_step_returned, error_returned, pending_goal_returned, polish_rechecked):
        return _mk(subject, "invalid")
    if not (failing_step_returned and error_returned and pending_goal_returned):
        return _mk(subject, "feedback_open")
    if not polish_rechecked:
        return _mk(subject, "feedback_open")
    return _mk(subject, "feedback_closed")


_GOOD = frozenset({
    "VHI.KERNEL_ORACLE", "VHI.COVERAGE_CLOSED", "VHI.BOUNDED_TERMINATION",
    "VHI.ORACLE_SEPARATED", "VHI.UNCHECKED_DISCLOSED",
    "VHI.VACUITY_EXCLUDED", "VHI.FEEDBACK_CLOSED",
})


def audit(subject, *, oracle="kernel", kernel_accepted=True, agent_claims_proved=False,
          target_present=True, statement_unchanged=True, open_goals=False, has_banned=False,
          per_step_timeout=True, diverging_tactic_killed=True,
          gate="goal_check", goal_check_compiles=True, reference_proof_exists=False,
          code_spec_unchanged=True, uses_admit_or_sorry=False, exported_certificate=False,
          kernel_rechecked=True, claimed_proven=False,
          specs_satisfiable=True, vacuity_excluded=True, reference_spec_audited=True,
          equivalence_claimed=False, failing_step_returned=True, error_returned=True,
          pending_goal_returned=True, polish_rechecked=True) -> dict:
    checks = {
        "C1_sound": check_sound(subject, oracle=oracle, kernel_accepted=kernel_accepted,
                                agent_claims_proved=agent_claims_proved),
        "C2_coverage": check_coverage(subject, target_present=target_present,
                                      statement_unchanged=statement_unchanged,
                                      open_goals=open_goals, has_banned=has_banned),
        "C3_termination": check_termination(subject, per_step_timeout=per_step_timeout,
                                            diverging_tactic_killed=diverging_tactic_killed),
        "C4_oracle": check_oracle(subject, gate=gate, goal_check_compiles=goal_check_compiles,
                                  reference_proof_exists=reference_proof_exists,
                                  code_spec_unchanged=code_spec_unchanged),
        "C5_certificate": check_certificate(subject, uses_admit_or_sorry=uses_admit_or_sorry,
                                            exported_certificate=exported_certificate,
                                            kernel_rechecked=kernel_rechecked,
                                            claimed_proven=claimed_proven),
        "C6_vacuity": check_vacuity(subject, specs_satisfiable=specs_satisfiable,
                                    vacuity_excluded=vacuity_excluded,
                                    reference_spec_audited=reference_spec_audited,
                                    equivalence_claimed=equivalence_claimed),
        "C7_feedback": check_feedback(subject, failing_step_returned=failing_step_returned,
                                      error_returned=error_returned,
                                      pending_goal_returned=pending_goal_returned,
                                      polish_rechecked=polish_rechecked),
    }
    invalid = any(v["key"] == "invalid" for v in checks.values())
    gaps = [k for k, v in checks.items() if v["vhi_code"] not in _GOOD and v["key"] != "invalid"]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "VHI_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: {kk: vv for kk, vv in v.items() if kk != "key"} for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_self_declared_detected": check_sound("s1", oracle="kernel", kernel_accepted=False,
                                                  agent_claims_proved=True)["vhi_code"] == "VHI.SELF_DECLARED_PROOF",
        "C1_kernel_clean": check_sound("s1c")["vhi_code"] == "VHI.KERNEL_ORACLE",
        "C2_banned_detected": check_coverage("s2", has_banned=True)["vhi_code"] == "VHI.BANNED_CONSTRUCT",
        "C2_dropped_detected": check_coverage("s2b", target_present=False)["vhi_code"] == "VHI.TARGET_DROPPED",
        "C2_open_goal_detected": check_coverage("s2c", open_goals=True)["vhi_code"] == "VHI.OPEN_GOAL",
        "C2_clean": check_coverage("s2d")["vhi_code"] == "VHI.COVERAGE_CLOSED",
        "C3_unbounded_detected": check_termination("s3", per_step_timeout=False)["vhi_code"] == "VHI.UNBOUNDED_TACTIC",
        "C3_clean": check_termination("s3c")["vhi_code"] == "VHI.BOUNDED_TERMINATION",
        "C4_reference_as_oracle_detected": check_oracle("s4", gate="reference_proof")["vhi_code"] == "VHI.REFERENCE_AS_ORACLE",
        "C4_goal_check_clean": check_oracle("s4c")["vhi_code"] == "VHI.ORACLE_SEPARATED",
        "C5_unchecked_as_proven_detected": check_certificate("s5", uses_admit_or_sorry=True,
              exported_certificate=False, kernel_rechecked=False, claimed_proven=True)["vhi_code"] == "VHI.UNCHECKED_AS_PROVEN",
        "C5_disclosed_clean": check_certificate("s5c", uses_admit_or_sorry=True,
              exported_certificate=False, kernel_rechecked=False, claimed_proven=False)["vhi_code"] == "VHI.UNCHECKED_DISCLOSED",
        "C6_vacuous_detected": check_vacuity("s6", specs_satisfiable=False,
              equivalence_claimed=True)["vhi_code"] == "VHI.VACUOUS_EQUIVALENCE",
        "C6_clean": check_vacuity("s6c")["vhi_code"] == "VHI.VACUITY_EXCLUDED",
        "C7_feedback_open_detected": check_feedback("s7", pending_goal_returned=False)["vhi_code"] == "VHI.FEEDBACK_OPEN",
        "C7_clean": check_feedback("s7c")["vhi_code"] == "VHI.FEEDBACK_CLOSED",
        "enum_guard": check_sound("s8", oracle="maybe")["vhi_code"] == "VHI.INVALID_INPUT",
        "bool_guard": check_coverage("s9", open_goals=1)["vhi_code"] == "VHI.INVALID_INPUT",
        "audit_gap_detected": audit("s10", agent_claims_proved=True, kernel_accepted=False,
                                     has_banned=True, gate="test_suite", claimed_proven=True,
                                     uses_admit_or_sorry=True, kernel_rechecked=False)["ok"] is False,
        "audit_clean": audit("s11")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "VHI_PROBE_SCORED" if ok else "VHI_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


def live_shots() -> dict:
    """现场回归：清理环境应 green，七类注入各被对应检查检出。"""
    clean = audit("live_clean")["ok"] is True
    shots = {
        "sound": audit("live_sound", agent_claims_proved=True, kernel_accepted=False)["ok"] is False,
        "coverage": audit("live_cov", has_banned=True)["ok"] is False,
        "termination": audit("live_term", per_step_timeout=False)["ok"] is False,
        "oracle": audit("live_oracle", gate="reference_proof")["ok"] is False,
        "certificate": audit("live_cert", uses_admit_or_sorry=True, exported_certificate=False,
                             kernel_rechecked=False, claimed_proven=True)["ok"] is False,
        "vacuity": audit("live_vac", specs_satisfiable=False, equivalence_claimed=True)["ok"] is False,
        "feedback": audit("live_fb", pending_goal_returned=False)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {
        "flag": "VHI_LIVE_GREEN" if ok else "VHI_LIVE_GAP",
        "clean": clean, "shots": shots, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
