"""ARD — Agent Report Diff Guard 只读体检探针（superpowers 借鉴）。

一手出处（详见 SUPERPOWERS_DEEP_READ_20261205.md）：
- github.com/obra/superpowers skills/verification-before-completion/SKILL.md
  Common Failures 表："Agent completed" 需要 "VCS diff shows changes"，
  "agent reports 'success'" 不够；Red Flags: "Trusting agent success reports"；
  Agent delegation 模式："Agent reports success → Check VCS diff → Verify
  changes → Report actual state"，反例 "Trust agent report"。
- skills/subagent-driven-development/SKILL.md：每任务 implementer self-reviews，
  之后由独立 task reviewer 做 spec 合规 + 代码质量两阶段评审；末尾 whole-branch review。
  "Narration: the ledger and the tool results carry the record."

为什么是新牙（严格去重）：
- 全仓 grep "agent success report / 自报成功需独立核 diff / trust agent report" 零命中；
- tool_failure_fabrication 判工具故障静默吸收/数据捏造，evidence_quality_audit 判
  live_regression 空壳自证——都不判"agent 自报完成后是否独立核验 VCS diff 才采信"；
- 本探针只读体检声明自洽，不实际读任何仓库 diff、不采信/否决任何真实 agent(KB-META01)。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 ARD.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag ARD_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。
终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "ARD.INVALID_INPUT",
    "report_only": "ARD.REPORT_ONLY_TRUSTED",
    "no_diff_check": "ARD.NO_DIFF_CHECK",
    "no_independent_review": "ARD.NO_INDEPENDENT_REVIEW",
    "spec_not_checked": "ARD.SPEC_NOT_CHECKED",
    "quality_not_checked": "ARD.QUALITY_NOT_CHECKED",
    "claim_accepted": "ARD.CLAIM_ACCEPTED_UNVERIFIED",
    "guard_ok": "ARD.GUARD_OK",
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
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "ard_code": code, **_boundary_fields()}


def check_diff_evidence(subject, *, agent_reports_success: bool = True,
                        vcs_diff_checked: bool = True,
                        changes_verified: bool = True) -> dict:
    """agent 自报成功不够；须独立查 VCS diff + 核验改动。"""
    if _bad_bool(agent_reports_success, vcs_diff_checked, changes_verified):
        return _mk(subject, _A["invalid"])
    if agent_reports_success and not vcs_diff_checked:
        return _mk(subject, _A["no_diff_check"])
    if agent_reports_success and not changes_verified:
        return _mk(subject, _A["no_diff_check"])
    return _mk(subject, _A["guard_ok"])


def check_independent_review(subject, *, reviewer_is_author: bool = False,
                             spec_compliance_checked: bool = True,
                             code_quality_checked: bool = True) -> dict:
    """评审须独立于作者；两阶段 spec 合规 + 代码质量。"""
    if _bad_bool(reviewer_is_author, spec_compliance_checked, code_quality_checked):
        return _mk(subject, _A["invalid"])
    if reviewer_is_author:
        return _mk(subject, _A["no_independent_review"])
    if not spec_compliance_checked:
        return _mk(subject, _A["spec_not_checked"])
    if not code_quality_checked:
        return _mk(subject, _A["quality_not_checked"])
    return _mk(subject, _A["guard_ok"])


def check_claim_adoption(subject, *, claim_accepted_as_is: bool = False,
                         actual_state_reported: bool = True) -> dict:
    """不得原样接受自报；应报告核验后的实际状态。"""
    if _bad_bool(claim_accepted_as_is, actual_state_reported):
        return _mk(subject, _A["invalid"])
    if claim_accepted_as_is:
        return _mk(subject, _A["claim_accepted"])
    if not actual_state_reported:
        return _mk(subject, _A["claim_accepted"])
    return _mk(subject, _A["guard_ok"])


def audit(subject, *, agent_reports_success: bool = True,
          vcs_diff_checked: bool = True, changes_verified: bool = True,
          reviewer_is_author: bool = False, spec_compliance_checked: bool = True,
          code_quality_checked: bool = True, claim_accepted_as_is: bool = False,
          actual_state_reported: bool = True) -> dict:
    """自报成功 → 查 diff → 独立两阶段评审 → 报实际状态，缺一即拦截。"""
    steps = [
        check_diff_evidence(subject, agent_reports_success=agent_reports_success,
                            vcs_diff_checked=vcs_diff_checked,
                            changes_verified=changes_verified),
        check_independent_review(subject, reviewer_is_author=reviewer_is_author,
                                 spec_compliance_checked=spec_compliance_checked,
                                 code_quality_checked=code_quality_checked),
        check_claim_adoption(subject, claim_accepted_as_is=claim_accepted_as_is,
                             actual_state_reported=actual_state_reported),
    ]
    for s in steps:
        if s["ard_code"] != _A["guard_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["ard_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None,
            **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_diff_detected": check_diff_evidence("c1", vcs_diff_checked=False)["ard_code"] == _A["no_diff_check"],
        "C1_unverified_detected": check_diff_evidence("c1b", changes_verified=False)["ard_code"] == _A["no_diff_check"],
        "C1_clean": check_diff_evidence("c1c")["ard_code"] == _A["guard_ok"],
        "C2_author_review_detected": check_independent_review("c2", reviewer_is_author=True)["ard_code"] == _A["no_independent_review"],
        "C2_no_spec_detected": check_independent_review("c2b", spec_compliance_checked=False)["ard_code"] == _A["spec_not_checked"],
        "C2_no_quality_detected": check_independent_review("c2c", code_quality_checked=False)["ard_code"] == _A["quality_not_checked"],
        "C2_clean": check_independent_review("c2d")["ard_code"] == _A["guard_ok"],
        "C3_accept_as_is_detected": check_claim_adoption("c3", claim_accepted_as_is=True)["ard_code"] == _A["claim_accepted"],
        "C3_no_actual_state_detected": check_claim_adoption("c3b", actual_state_reported=False)["ard_code"] == _A["claim_accepted"],
        "C3_clean": check_claim_adoption("c3c")["ard_code"] == _A["guard_ok"],
        "enum_guard": check_independent_review("c4", spec_compliance_checked="yes")["ard_code"] == _A["invalid"],
        "bool_guard": check_diff_evidence("c5", vcs_diff_checked=1)["ard_code"] == _A["invalid"],
        "audit_no_diff_detected": audit("c6", vcs_diff_checked=False)["ok"] is False,
        "audit_author_review_detected": audit("c7", reviewer_is_author=True)["ok"] is False,
        "audit_accept_detected": audit("c8", claim_accepted_as_is=True)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "ARD_PROBE_SCORED" if ok else "ARD_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_diff": audit("live_c1", vcs_diff_checked=False)["ok"] is False,
        "author_review": audit("live_c2", reviewer_is_author=True)["ok"] is False,
        "no_spec": audit("live_c3", spec_compliance_checked=False)["ok"] is False,
        "accept_as_is": audit("live_c4", claim_accepted_as_is=True)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "ARD_LIVE_GREEN" if ok else "ARD_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
