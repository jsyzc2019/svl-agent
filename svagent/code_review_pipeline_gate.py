"""CRP — Code Review Pipeline Gate 评审流水线门控探针（编码Agent评审借鉴，机制代码化）。

本轮借鉴（§4S600，用户"请阅读借鉴"7 份材料）把借鉴项从"纸面同构映射"落成可运行机制。
一手出处（见 /workspace/audit_code_review_pipeline_20261210/sources.json，prereg 先锁 SHA）：
- S1 claude.dev/blog/our-prs-doubled-every-45-days：
  "adding an AI reviewer alone is not enough. If a person still has to approve every change, people are still the limit."
  "Claude Approvals can detect whether the intent or the shape of the PR has changed enough to require a reapproval"
  "we built a loop on top of our loop" / "not trusting any single piece ... every part has some sort of guard"
- S2 jellyfish.pdf（Harvard JMP，SHA 56cdeb6df4f0da87）：
  "Code review becomes the bottleneck." / "time ... submission to its merge increases by 56.1%"
  "79.1% of firms have adopted AI code review tools, but still largely keep humans in the loop"
- S3 claude.dev/blog/solving-code-review-at-anthropic：
  "The change sets the tier, not the author." / "An agent's approval never counts as a person's"
  "An approval covers one specific commit. If new commits land that the system can't vouch for ... the approval has to be given again."
  "Findings get verified by other agents ... a separate group votes" / "Every finding has to be answered"
- S6 claude-security docs：补丁三条件 "Addresses its one finding / Introduces no new vulnerability / Leaves behavior otherwise unchanged"，
  "When the review can't vouch for all three, the plugin writes a short note ... instead of a patch."
- S7 pr-steward docs："Steward is designed not to approve or merge pull requests."
- S4 claude-ship："Start in observe mode, where Claude Approvals posts its decision but approves nothing."

严格去重（全仓 knowledge_cycle --recall 精确机制名一手核验）：
Approvals/observe mode/outer loop/merge queue/risk tier/branch protection 均 n=0；
相邻探针 agent_report_diff_guard（判报告 diff）、clause_review_board（判条款评审）、
block_stop_review_gate（判停审）均非"按风险分级审批 + findings 处置 + 补丁担保 + 角色边界"流水线。

编译的七个机制维度（可证伪）：
1 risk_tier 受控枚举 low/medium/high + 敏感路径强制 high（billing/用户数据/security/凭据）
2 approval_binding 审批绑 commit sha + intent/shape 变则重审
3 finding_disposition 受控枚举 open/answered/dismissed-with-reason，open 阻塞 merge
4 patch_vouch 三条件全真才产 patch，否则 note
5 role_boundary steward 不 approve/不 merge、agent approval 不算人、谁发起谁负责
6 observe_mode 默认只发布不执行，enforce 需显式
7 outer_loop_guard 每部分有 guard + 不信任单一部件信号

纪律：纯只读；受控枚举 + 真 bool + 真 sha 串，字面串/整数伪装一律 CRP.INVALID_INPUT；
短路返回；中文锚点集中 _A；六字段边界固定；flag CRP_SCORED 不自封 GREEN；
selfcheck + live_shots 可证伪；不注册 _LAZY、不定义 live_regression；终局裁定权在用户。
本探针是候选机制明示，不编译进生产门禁、不改判据、不碰冻结面、不进 verdict。
"""
from __future__ import annotations

_ENUM_TIER = frozenset({"low", "medium", "high"})
_ENUM_DISPOSITION = frozenset({"open", "answered", "dismissed"})
_ENUM_ROLE = frozenset({"human", "agent", "steward"})

_A = {
    "invalid": ("CRP.INVALID_INPUT", "入参非受控枚举/真bool/真sha串——字面串或整数伪装一律flag"),
    # G1 风险分级
    "tier_too_loose": ("CRP.TIER_TOO_LOOSE", "高风险/敏感路径被判低档——风险分级失守"),
    "tier_ok": ("CRP.TIER_OK", "风险档位与变更性质相符"),
    # G2 自动放行
    "high_auto_pass": ("CRP.HIGH_AUTO_PASS", "高风险或敏感路径无足量人审批被自动放行——必红反例"),
    "pass_ok": ("CRP.PASS_OK", "放行条件满足（低风险全绿或高风险足量人审）"),
    # G3 审批绑定
    "stale_approval": ("CRP.STALE_APPROVAL", "审批未绑当前commit或intent/shape变后仍沿用旧审批——重审失守"),
    "approval_bound": ("CRP.APPROVAL_BOUND", "审批绑当前commit且intent/shape稳定"),
    # G4 finding 处置
    "finding_open": ("CRP.FINDING_OPEN", "存在未回答的open finding仍merge——处置失守"),
    "finding_answered": ("CRP.FINDING_ANSWERED", "所有finding已修或带理由关闭"),
    # G5 补丁三条件担保
    "patch_no_vouch": ("CRP.PATCH_NO_VOUCH", "补丁三条件任一不满足仍产出补丁——担保失守"),
    "patch_vouched": ("CRP.PATCH_VOUCHED", "补丁三条件全真才产出，否则note"),
    "note_instead": ("CRP.NOTE_INSTEAD", "无法担保时写说明不产补丁——诚实降级"),
    # G6 角色边界
    "role_overreach": ("CRP.ROLE_OVERREACH", "steward越权approve/merge或agent approval冒充人——角色边界失守"),
    "role_ok": ("CRP.ROLE_OK", "角色边界清晰：人审批、agent/steward不冒充人"),
    # G7 observe mode
    "observe_executed": ("CRP.OBSERVE_EXECUTED", "observe mode下真执行写操作——应为只发布不执行"),
    "observe_only": ("CRP.OBSERVE_ONLY", "observe mode只发布判断不执行"),
    # G8 外层闭环（每部分有 guard + 不信任单一部件）
    "single_point_trust": ("CRP.SINGLE_POINT_TRUST", "依赖单一部件/单一信号无guard——外层闭环失守"),
    "guarded_loop": ("CRP.GUARDED_LOOP", "每部分有guard、不信任单一信号"),
}

_GOOD = frozenset({
    _A["tier_ok"][0], _A["pass_ok"][0], _A["approval_bound"][0],
    _A["finding_answered"][0], _A["patch_vouched"][0], _A["note_instead"][0],
    _A["role_ok"][0], _A["observe_only"][0], _A["guarded_loop"][0],
})

_SENSITIVE_PATHS = frozenset({"billing", "user_data", "security", "credentials", "login"})


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _is_sha(v) -> bool:
    return isinstance(v, str) and len(v) in (7, 12, 40) and all(c in "0123456789abcdef" for c in v.lower())


def check_risk_tier(subject, *, tier, sensitive_path=False):
    if tier not in _ENUM_TIER or type(sensitive_path) is not bool:
        return {"crp_code": _A["invalid"][0], "why": _A["invalid"][1]}
    if sensitive_path and tier != "high":
        return {"crp_code": _A["tier_too_loose"][0], "why": _A["tier_too_loose"][1]}
    return {"crp_code": _A["tier_ok"][0], "why": _A["tier_ok"][1]}


def check_approval(subject, *, tier, human_approvals=0, signals_green=True,
                   sensitive_path=False, approval_commit="a" * 7, head_commit="a" * 7,
                   intent_changed=False):
    if (tier not in _ENUM_TIER or _bad_bool(signals_green, sensitive_path, intent_changed)
            or not isinstance(human_approvals, int)
            or not _is_sha(approval_commit) or not _is_sha(head_commit)):
        return {"crp_code": _A["invalid"][0], "why": _A["invalid"][1]}
    # G2 放行：低风险全绿可自动过；高风险需 >=2 人（或敏感路径 >=2）；中风险 >=1
    need = 2 if (tier == "high" or sensitive_path) else (1 if tier == "medium" else 0)
    if human_approvals < need:
        return {"crp_code": _A["high_auto_pass"][0], "why": _A["high_auto_pass"][1]}
    if not signals_green:
        return {"crp_code": _A["high_auto_pass"][0], "why": "信号非全绿不应放行"}
    # G3 绑定：审批 commit 必须等于 head，且 intent/shape 未变
    if approval_commit != head_commit or intent_changed:
        return {"crp_code": _A["stale_approval"][0], "why": _A["stale_approval"][1]}
    return {"crp_code": _A["pass_ok"][0], "why": _A["pass_ok"][1]}


def check_finding_disposition(subject, *, dispositions):
    if not isinstance(dispositions, (list, tuple)) or any(d not in _ENUM_DISPOSITION for d in dispositions):
        return {"crp_code": _A["invalid"][0], "why": _A["invalid"][1]}
    if any(d == "open" for d in dispositions):
        return {"crp_code": _A["finding_open"][0], "why": _A["finding_open"][1]}
    return {"crp_code": _A["finding_answered"][0], "why": _A["finding_answered"][1]}


def check_patch_vouch(subject, *, fixes_finding, no_new_vuln, behavior_unchanged, emit_patch):
    if _bad_bool(fixes_finding, no_new_vuln, behavior_unchanged, emit_patch):
        return {"crp_code": _A["invalid"][0], "why": _A["invalid"][1]}
    vouched = fixes_finding and no_new_vuln and behavior_unchanged
    if emit_patch and not vouched:
        return {"crp_code": _A["patch_no_vouch"][0], "why": _A["patch_no_vouch"][1]}
    if vouched and emit_patch:
        return {"crp_code": _A["patch_vouched"][0], "why": _A["patch_vouched"][1]}
    return {"crp_code": _A["note_instead"][0], "why": _A["note_instead"][1]}


def check_role_boundary(subject, *, approver_role, steward_approved=False, steward_merged=False,
                        agent_approval_counts=False):
    if approver_role not in _ENUM_ROLE or _bad_bool(steward_approved, steward_merged, agent_approval_counts):
        return {"crp_code": _A["invalid"][0], "why": _A["invalid"][1]}
    if approver_role != "human" or steward_approved or steward_merged or agent_approval_counts:
        return {"crp_code": _A["role_overreach"][0], "why": _A["role_overreach"][1]}
    return {"crp_code": _A["role_ok"][0], "why": _A["role_ok"][1]}


def check_observe_mode(subject, *, observe_mode, executed_write=False):
    if _bad_bool(observe_mode, executed_write):
        return {"crp_code": _A["invalid"][0], "why": _A["invalid"][1]}
    if observe_mode and executed_write:
        return {"crp_code": _A["observe_executed"][0], "why": _A["observe_executed"][1]}
    return {"crp_code": _A["observe_only"][0], "why": _A["observe_only"][1]}


def check_outer_loop(subject, *, every_part_guarded=True, trust_single_signal=False):
    if _bad_bool(every_part_guarded, trust_single_signal):
        return {"crp_code": _A["invalid"][0], "why": _A["invalid"][1]}
    if trust_single_signal or not every_part_guarded:
        return {"crp_code": _A["single_point_trust"][0], "why": _A["single_point_trust"][1]}
    return {"crp_code": _A["guarded_loop"][0], "why": _A["guarded_loop"][1]}


def audit(subject, *, tier="low", sensitive_path=False, human_approvals=2, signals_green=True,
          approval_commit="a" * 7, head_commit="a" * 7, intent_changed=False,
          dispositions=("answered", "dismissed"), fixes_finding=True, no_new_vuln=True,
          behavior_unchanged=True, emit_patch=True, approver_role="human",
          steward_approved=False, steward_merged=False, agent_approval_counts=False,
          observe_mode=False, executed_write=False, every_part_guarded=True, trust_single_signal=False) -> dict:
    checks = {
        "G1_risk_tier": check_risk_tier(subject, tier=tier, sensitive_path=sensitive_path),
        "G2_approval": check_approval(subject, tier=tier, human_approvals=human_approvals,
                                      signals_green=signals_green, sensitive_path=sensitive_path,
                                      approval_commit=approval_commit, head_commit=head_commit,
                                      intent_changed=intent_changed),
        "G3_finding": check_finding_disposition(subject, dispositions=dispositions),
        "G4_patch": check_patch_vouch(subject, fixes_finding=fixes_finding, no_new_vuln=no_new_vuln,
                                      behavior_unchanged=behavior_unchanged, emit_patch=emit_patch),
        "G5_role": check_role_boundary(subject, approver_role=approver_role, steward_approved=steward_approved,
                                       steward_merged=steward_merged, agent_approval_counts=agent_approval_counts),
        "G6_observe": check_observe_mode(subject, observe_mode=observe_mode, executed_write=executed_write),
        "G7_outer_loop": check_outer_loop(subject, every_part_guarded=every_part_guarded,
                                          trust_single_signal=trust_single_signal),
    }
    invalid = any(v["crp_code"] == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v["crp_code"] not in _GOOD and v["crp_code"] != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CRP_SCORED", "ok": ok, "gaps": gaps,
        "checks": checks, **_boundary_fields(),
    }


def selfcheck() -> dict:
    clean = audit("selfcheck_clean", tier="high", sensitive_path=True, human_approvals=2)["ok"] is True
    shots = {
        "tier_loose": audit("sc1", tier="low", sensitive_path=True, human_approvals=2)["ok"] is False,
        "high_auto_pass": audit("sc2", tier="high", human_approvals=0)["ok"] is False,
        "stale_approval": audit("sc3", tier="low", human_approvals=0, approval_commit="a" * 7,
                                head_commit="b" * 7)["ok"] is False,
        "finding_open": audit("sc4", dispositions=("open",))["ok"] is False,
        "patch_no_vouch": audit("sc5", no_new_vuln=False, emit_patch=True)["ok"] is False,
        "role_overreach": audit("sc6", steward_merged=True)["ok"] is False,
        "agent_as_human": audit("sc7", approver_role="agent")["ok"] is False,
        "observe_executed": audit("sc8", observe_mode=True, executed_write=True)["ok"] is False,
        "single_point": audit("sc9", trust_single_signal=True)["ok"] is False,
        "invalid_bool": audit("sc10", signals_green=1)["gaps"] == [] and
                        any(v["crp_code"] == _A["invalid"][0] for v in audit("sc10b", signals_green=1)["checks"].values()),
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "CRP_SELFCHECK_GREEN" if ok else "CRP_SELFCHECK_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean", tier="high", human_approvals=2)["ok"] is True
    shots = {
        "high_auto_pass": audit("l1", tier="high", human_approvals=0)["ok"] is False,
        "finding_open": audit("l2", dispositions=("answered", "open"))["ok"] is False,
        "patch_no_vouch": audit("l3", fixes_finding=False, emit_patch=True)["ok"] is False,
        "role_overreach": audit("l4", steward_approved=True)["ok"] is False,
        "agent_as_human": audit("l5", agent_approval_counts=True)["ok"] is False,
        "observe_executed": audit("l6", observe_mode=True, executed_write=True)["ok"] is False,
        "stale_approval": audit("l7", intent_changed=True, human_approvals=0)["ok"] is False,
        "single_point": audit("l8", every_part_guarded=False)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "CRP_LIVE_GREEN" if ok else "CRP_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live": live_shots()}, ensure_ascii=False, indent=2))
