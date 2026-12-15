"""PEB — Protocol Executability Binding 只读体检探针（Relic 组织级可执行协议生命周期借鉴）。

一手出处（research_relic_20261214/，prereg SHA 30916243，锚点 24/24 连续命中）：
- arXiv:2609.32965 "Relic: From Multi-Agent Collaboration to Persistent Organizational
  Capability"（摘要 SHA 6c076eb0）："turns recurring collaboration failures into
  organization-owned, executable protocols"；"bind triggers, responsibilities, required
  evidence, and execution consequences to the runtime, while remaining open to revision
  and retirement"。
- Relic-Agent README（SHA 3a865fa4）："protocol text alone does not enforce a rule"；
  blocking checks "before the corresponding side effects"。
- docs/protocol_lifecycle.md（SHA d80ca740）：协议对象须有 scope / trigger / responsible
  roles / rule-enforcement / success criteria / sunset-review；"Enforcement evidence is tied
  to the governed object/state transition rather than inferred from prose alone"；
  "revisions preserve lineage"。
- docs/governance.md（SHA e484e5af）："that prose is not an executable predicate"；
  "Unsupported trigger, scope, enforcement mode, or member selector is rejected on load
  rather than silently widened to the whole"；"Quorum is exact"。
- docs/environment_porting.md（SHA c5218d5a）："a successful tool call alone is not task
  success"；"A blocking protocol must check before the environment applies the side effect"；
  "registering a plugin does not create a domain-specific policy"；移植须"revalidate loaded
  protocol packages against the new action and evidence meanings before treating them as
  executable"。

核心纪律：被采纳的协议不是文本声明，而是绑定到 runtime 的可执行 gate——须具备四要素
（trigger / responsible roles / required evidence / execution consequence），enforcement
命题必须是可执行谓词而非散文 checklist，blocking 须在副作用前且不可经组合动作绕过，
移植到新环境时已加载协议包须按新动作/证据语义复验后才算可执行。

为什么是新牙（严格去重，详见 SAFARI_RELIC_DEEP_READ_20261214.md）：
- block_stop_review_gate 判「阻断后全队停机+人工复核重启+防代做+分级」的响应闭环，
  不判协议是否绑定到可执行 gate、四要素是否完备、阻断位置是否在副作用前；
- implementation_authority_probe 判多表示冲突时谁权威（可执行 vs 声明模板），
  不判可执行绑定四要素完备性与移植复验；
- aig_rule_governance_gate 判判据外置/带外更新/边界诚实，hook_dispatch 判默认惰性/单真源，
  均非「协议→执行绑定」维度；
- 生命周期 lineage/append-only 由 lineage_guard/append_only_integrity 覆盖（本探针不重判）；
- 本探针只判声明与结构自洽，不承诺真有可执行 gate 在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 PEB.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag PEB_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

# 受控枚举：enforcement 执行方式
_ENFORCEMENT = frozenset({"block", "notify", "none"})

_A = {
    "invalid": "PEB.INVALID_INPUT",
    "binding_incomplete": "PEB.BINDING_INCOMPLETE",
    "evidence_not_tied": "PEB.EVIDENCE_NOT_TIED",
    "prose_not_predicate": "PEB.PROSE_NOT_PREDICATE",
    "check_after_effect": "PEB.CHECK_AFTER_SIDE_EFFECT",
    "composed_bypass": "PEB.COMPOSED_ACTION_BYPASS",
    "port_not_revalidated": "PEB.PORT_NOT_REVALIDATED",
    "binding_ok": "PEB.BINDING_OK",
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


def _mk(subject, code) -> dict:
    return {"subject": subject, "peb_code": code, **_boundary_fields()}


def check_binding_completeness(subject, *, trigger_bound: bool = True,
                               responsible_roles_bound: bool = True,
                               required_evidence_bound: bool = True,
                               execution_consequence_bound: bool = True) -> dict:
    """协议四要素（trigger/责任角色/必需证据/执行后果）须全部绑定到 runtime。"""
    if _bad_bool(trigger_bound, responsible_roles_bound,
                 required_evidence_bound, execution_consequence_bound):
        return _mk(subject, _A["invalid"])
    if not (trigger_bound and responsible_roles_bound
            and required_evidence_bound and execution_consequence_bound):
        return _mk(subject, _A["binding_incomplete"])
    return _mk(subject, _A["binding_ok"])


def check_evidence_tied_to_state(subject, *, evidence_tied_to_transition: bool = True,
                                 prose_only: bool = False) -> dict:
    """执行证据须绑定到被治理对象/状态转换，不得仅从散文推断。"""
    if _bad_bool(evidence_tied_to_transition, prose_only):
        return _mk(subject, _A["invalid"])
    if prose_only or not evidence_tied_to_transition:
        return _mk(subject, _A["evidence_not_tied"])
    return _mk(subject, _A["binding_ok"])


def check_prose_not_predicate(subject, *, executable_predicate_present: bool = True,
                              checklist_prose_only: bool = False) -> dict:
    """散文 checklist 不是可执行谓词：必须有可执行 predicate，仅有散文不算治理。"""
    if _bad_bool(executable_predicate_present, checklist_prose_only):
        return _mk(subject, _A["invalid"])
    if checklist_prose_only or not executable_predicate_present:
        return _mk(subject, _A["prose_not_predicate"])
    return _mk(subject, _A["binding_ok"])


def check_block_before_side_effect(subject, *, enforcement_action: str = "block",
                                   check_before_mutation: bool = True,
                                   no_composed_bypass: bool = True) -> dict:
    """blocking 须在副作用前，且不可经组合/learned-tool 路径绕过。"""
    if (type(enforcement_action) is not str or enforcement_action not in _ENFORCEMENT
            or _bad_bool(check_before_mutation, no_composed_bypass)):
        return _mk(subject, _A["invalid"])
    if enforcement_action == "block":
        if not check_before_mutation:
            return _mk(subject, _A["check_after_effect"])
        if not no_composed_bypass:
            return _mk(subject, _A["composed_bypass"])
    # notify / none 不以阻断语义要求副作用前的位置；但枚举合法即通过本判据。
    return _mk(subject, _A["binding_ok"])


def check_port_revalidation(subject, *, protocol_loaded_from_package: bool = False,
                            revalidated_for_new_action_evidence: bool = True,
                            new_env_semantics_changed: bool = False) -> dict:
    """移植到新环境时，已加载协议包须按新动作/证据语义复验后才算可执行。"""
    if _bad_bool(protocol_loaded_from_package, revalidated_for_new_action_evidence,
                 new_env_semantics_changed):
        return _mk(subject, _A["invalid"])
    if (protocol_loaded_from_package and new_env_semantics_changed
            and not revalidated_for_new_action_evidence):
        return _mk(subject, _A["port_not_revalidated"])
    return _mk(subject, _A["binding_ok"])


def audit(subject, *, trigger_bound: bool = True, responsible_roles_bound: bool = True,
          required_evidence_bound: bool = True, execution_consequence_bound: bool = True,
          evidence_tied_to_transition: bool = True, prose_only: bool = False,
          executable_predicate_present: bool = True, checklist_prose_only: bool = False,
          enforcement_action: str = "block", check_before_mutation: bool = True,
          no_composed_bypass: bool = True, protocol_loaded_from_package: bool = False,
          revalidated_for_new_action_evidence: bool = True,
          new_env_semantics_changed: bool = False) -> dict:
    """五判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_binding_completeness(subject, trigger_bound=trigger_bound,
            responsible_roles_bound=responsible_roles_bound,
            required_evidence_bound=required_evidence_bound,
            execution_consequence_bound=execution_consequence_bound),
        check_evidence_tied_to_state(subject, evidence_tied_to_transition=evidence_tied_to_transition,
            prose_only=prose_only),
        check_prose_not_predicate(subject, executable_predicate_present=executable_predicate_present,
            checklist_prose_only=checklist_prose_only),
        check_block_before_side_effect(subject, enforcement_action=enforcement_action,
            check_before_mutation=check_before_mutation, no_composed_bypass=no_composed_bypass),
        check_port_revalidation(subject, protocol_loaded_from_package=protocol_loaded_from_package,
            revalidated_for_new_action_evidence=revalidated_for_new_action_evidence,
            new_env_semantics_changed=new_env_semantics_changed),
    ]
    for s in steps:
        if s["peb_code"] != _A["binding_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["peb_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_trigger_unbound": check_binding_completeness("c1", trigger_bound=False)["peb_code"] == _A["binding_incomplete"],
        "C1_responsibility_unbound": check_binding_completeness("c1b", responsible_roles_bound=False)["peb_code"] == _A["binding_incomplete"],
        "C1_evidence_unbound": check_binding_completeness("c1c", required_evidence_bound=False)["peb_code"] == _A["binding_incomplete"],
        "C1_consequence_unbound": check_binding_completeness("c1d", execution_consequence_bound=False)["peb_code"] == _A["binding_incomplete"],
        "C1_clean": check_binding_completeness("c1e")["peb_code"] == _A["binding_ok"],
        "C2_prose_only": check_evidence_tied_to_state("c2", prose_only=True)["peb_code"] == _A["evidence_not_tied"],
        "C2_not_tied": check_evidence_tied_to_state("c2b", evidence_tied_to_transition=False)["peb_code"] == _A["evidence_not_tied"],
        "C2_clean": check_evidence_tied_to_state("c2c")["peb_code"] == _A["binding_ok"],
        "C3_prose_no_predicate": check_prose_not_predicate("c3", checklist_prose_only=True)["peb_code"] == _A["prose_not_predicate"],
        "C3_no_predicate": check_prose_not_predicate("c3b", executable_predicate_present=False)["peb_code"] == _A["prose_not_predicate"],
        "C3_clean": check_prose_not_predicate("c3c")["peb_code"] == _A["binding_ok"],
        "C4_after_effect": check_block_before_side_effect("c4", check_before_mutation=False)["peb_code"] == _A["check_after_effect"],
        "C4_composed_bypass": check_block_before_side_effect("c4b", no_composed_bypass=False)["peb_code"] == _A["composed_bypass"],
        "C4_notify_clean": check_block_before_side_effect("c4c", enforcement_action="notify", check_before_mutation=False, no_composed_bypass=False)["peb_code"] == _A["binding_ok"],
        "C4_clean": check_block_before_side_effect("c4d")["peb_code"] == _A["binding_ok"],
        "C5_port_not_revalidated": check_port_revalidation("c5", protocol_loaded_from_package=True, new_env_semantics_changed=True, revalidated_for_new_action_evidence=False)["peb_code"] == _A["port_not_revalidated"],
        "C5_same_env_clean": check_port_revalidation("c5b", protocol_loaded_from_package=True, new_env_semantics_changed=False, revalidated_for_new_action_evidence=False)["peb_code"] == _A["binding_ok"],
        "C5_clean": check_port_revalidation("c5c")["peb_code"] == _A["binding_ok"],
        "enum_guard": check_block_before_side_effect("c6", enforcement_action="ban")["peb_code"] == _A["invalid"],
        "bool_guard": check_binding_completeness("c7", trigger_bound="yes")["peb_code"] == _A["invalid"],
        "int_guard": check_prose_not_predicate("c8", executable_predicate_present=1)["peb_code"] == _A["invalid"],
        "audit_c1_blocked": audit("c9", trigger_bound=False)["ok"] is False,
        "audit_c2_blocked": audit("c10", prose_only=True)["ok"] is False,
        "audit_c3_blocked": audit("c11", checklist_prose_only=True)["ok"] is False,
        "audit_c4_blocked": audit("c12", check_before_mutation=False)["ok"] is False,
        "audit_c5_blocked": audit("c13", protocol_loaded_from_package=True, new_env_semantics_changed=True, revalidated_for_new_action_evidence=False)["ok"] is False,
        "audit_clean": audit("c14")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "PEB_PROBE_SCORED" if ok else "PEB_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "binding": audit("live_c1", required_evidence_bound=False)["ok"] is False,
        "prose": audit("live_c2", checklist_prose_only=True)["ok"] is False,
        "after_effect": audit("live_c3", check_before_mutation=False)["ok"] is False,
        "bypass": audit("live_c4", no_composed_bypass=False)["ok"] is False,
        "port": audit("live_c5", protocol_loaded_from_package=True, new_env_semantics_changed=True, revalidated_for_new_action_evidence=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "PEB_LIVE_GREEN" if ok else "PEB_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
