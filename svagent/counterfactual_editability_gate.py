"""CEI — Counterfactual Editability Integrity 只读体检探针（3D Coding Survey 借鉴）。

一手出处（research_3d_coding_20261215/，prereg SHA 1e35d785，34 锚点逐字连续命中）：
- arXiv:2612.17181 §7.3 Counterfactual Editability Protocol（完整 HTML SHA e5b64062）：
  "They cannot tell whether P-hat encodes the intended design or only reproduces the
  observed coordinates." —— resting metric 无法区分「编码设计意图」与「只复现观察坐标」；
  "Detecting such cases requires changing the inferred program and executing it again."
  四阶段：①Log budget and target access；②Score the resting output；③Declare the intent
  （input x 配一份 design-intent contract I，并指定改动接口，hold out 一个 generation 时
  不披露的干预 ΔI）；④Intervene and check（经声明接口施加 ΔI 重执行成品，
  "scoring whether the requested change took effect and whether anything that should stay
  fixed drifted; the program text need not match the reference."；
  "A candidate that lacks the declared interface or breaks under ΔI fails."）。
  §7.2 四混淆因子：execution survivorship（q_all=r·q_valid+(1-r)·q0，须同报共同成功子集
  S_A∩S_B 配对分）、access to target information（target 查询次数/额外线索须披露并分组）、
  correlated test items（须按 lineage unit 分组）、geometric normalization（领域特定）。

核心纪律（本仓迁移，三组）：
  1. 反事实可编辑性：resting 达标不足以证明意图被编码；须声明改动接口 + 持有生成时未见的
     干预 ΔI + 经接口施加 ΔI 重执行 + 双向检查（请求的改变生效 AND 应固定项不漂移）；
     缺接口或 ΔI 下破坏即 fail-closed；程序文本不必匹配参考答案；
  2. 预算/目标访问披露：干预增益不得隐藏执行率差或 target 查询不对称——须同报执行率 r、
     共同成功子集配对口径、target 查询次数，否则反事实增益不可信；
  3. oracle 自检：对照用的 contract oracle 须自身过 known-answer 测试（故意破坏的参考程序
     必须被判失败），否则干预检查形同虚设。

为什么是新牙（严格去重，§9h）：
- counterfactual_utility_consistency(CUC) 判「反事实技能效用的方向一致性项 + 严格正提交门槛」，
  非「声明接口 + held-out 干预的意图保持双向检查」；
- build_evidence_integrity_gate(BEI) 判「同一最终构建重跑 + 禁跨构建拼接 + 复验范围」，
  非「对成品施加未披露干预后的行为保持」；
- implementation_authority_probe(IAP) 判「多表示冲突时谁权威」，非干预后意图保持；
- time_travel_rerun(TTR) 判「同一 Run ID 回退早期点开新 attempt + 丢弃迟到结果」，非编辑成品；
- mechanism_increment_isolation(MII)/equal_budget_band(EBB) 判「单机制净效应隔离/三维预算带」，
  非「反事实增益不得藏执行率/target 访问差」这组披露纪律；
- failure_fidelity_evaluation_gate(FFE) 判「失败场景对照 + 失败保真独立计分」，非干预重执行；
- 全仓 grep design intent / declared interface / held-out intervention / execution survivorship
  / common success 于 svagent/*.py 零直接命中（负面断言覆盖律：本轮扫描覆盖该目录）。
本探针只判声明与结构自洽，不承诺真有 3D 程序执行/编辑引擎在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 CEI.INVALID_INPUT；
短路取首红不事后加权；中文锚点集中 _A；六字段边界固定；flag CEI_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终裁权在用户。
"""
from __future__ import annotations

# 受控枚举
_EDIT_MODE = frozenset({"declared_interface", "freeform", "no_interface"})
_ORACLE = frozenset({"known_answer_pass", "not_tested", "broken_passes"})

_A = {
    "invalid": "CEI.INVALID_INPUT",
    "no_interface": "CEI.NO_DECLARED_INTERFACE",
    "no_intervention": "CEI.NO_HELD_OUT_INTERVENTION",
    "edit_not_effective": "CEI.EDIT_NOT_EFFECTIVE",
    "fixed_drifted": "CEI.FIXED_ATTR_DRIFTED",
    "program_text_match": "CEI.PROGRAM_TEXT_MATCH_REQUIRED",
    "survivorship_hidden": "CEI.SURVIVORSHIP_HIDDEN",
    "target_access_hidden": "CEI.TARGET_ACCESS_HIDDEN",
    "oracle_unverified": "CEI.ORACLE_UNVERIFIED",
    "editability_ok": "CEI.EDITABILITY_OK",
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
    return {"subject": subject, "cei_code": code, **_boundary_fields()}


def check_declared_interface(subject, *, edit_mode: str = "declared_interface",
                             interface_named: bool = True) -> dict:
    """改动须经声明接口（命名参数/材质手柄/关节坐标系/场景事件），自由改写或无接口即失败。"""
    if type(edit_mode) is not str or edit_mode not in _EDIT_MODE:
        return _mk(subject, _A["invalid"])
    if _bad_bool(interface_named):
        return _mk(subject, _A["invalid"])
    if edit_mode != "declared_interface" or not interface_named:
        return _mk(subject, _A["no_interface"])
    return _mk(subject, _A["editability_ok"])


def check_held_out_intervention(subject, *, intervention_defined: bool = True,
                                revealed_at_generation: bool = False) -> dict:
    """须持有生成时未披露的干预 ΔI（改尺寸/换光照/移父链/场景动作）。"""
    if _bad_bool(intervention_defined, revealed_at_generation):
        return _mk(subject, _A["invalid"])
    if not intervention_defined:
        return _mk(subject, _A["no_intervention"])
    if revealed_at_generation:
        return _mk(subject, _A["no_intervention"])
    return _mk(subject, _A["editability_ok"])


def check_bidirectional_effect(subject, *, requested_change_effective: bool = True,
                               fixed_attrs_stable: bool = True,
                               program_text_must_match: bool = False) -> dict:
    """双向检查：请求改变生效 AND 应固定项不漂移；程序文本不必匹配参考。"""
    if _bad_bool(requested_change_effective, fixed_attrs_stable, program_text_must_match):
        return _mk(subject, _A["invalid"])
    if program_text_must_match:
        return _mk(subject, _A["program_text_match"])
    if not requested_change_effective:
        return _mk(subject, _A["edit_not_effective"])
    if not fixed_attrs_stable:
        return _mk(subject, _A["fixed_drifted"])
    return _mk(subject, _A["editability_ok"])


def check_confound_disclosure(subject, *, execution_rate_reported: bool = True,
                              common_success_subset_scored: bool = True,
                              target_queries_reported: bool = True) -> dict:
    """反事实增益不得藏执行率差或 target 访问不对称：r/共同成功子集/target 查询须同报。"""
    if _bad_bool(execution_rate_reported, common_success_subset_scored, target_queries_reported):
        return _mk(subject, _A["invalid"])
    if not (execution_rate_reported and common_success_subset_scored):
        return _mk(subject, _A["survivorship_hidden"])
    if not target_queries_reported:
        return _mk(subject, _A["target_access_hidden"])
    return _mk(subject, _A["editability_ok"])


def check_oracle_known_answer(subject, *, oracle_status: str = "known_answer_pass") -> dict:
    """对照 oracle 须过 known-answer 测试：故意破坏的参考程序必须被判失败。"""
    if type(oracle_status) is not str or oracle_status not in _ORACLE:
        return _mk(subject, _A["invalid"])
    if oracle_status != "known_answer_pass":
        return _mk(subject, _A["oracle_unverified"])
    return _mk(subject, _A["editability_ok"])


def audit(subject, *, edit_mode: str = "declared_interface", interface_named: bool = True,
          intervention_defined: bool = True, revealed_at_generation: bool = False,
          requested_change_effective: bool = True, fixed_attrs_stable: bool = True,
          program_text_must_match: bool = False, execution_rate_reported: bool = True,
          common_success_subset_scored: bool = True, target_queries_reported: bool = True,
          oracle_status: str = "known_answer_pass") -> dict:
    """五判据全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_declared_interface(subject, edit_mode=edit_mode, interface_named=interface_named),
        check_held_out_intervention(subject, intervention_defined=intervention_defined,
                                     revealed_at_generation=revealed_at_generation),
        check_bidirectional_effect(subject,
                                    requested_change_effective=requested_change_effective,
                                    fixed_attrs_stable=fixed_attrs_stable,
                                    program_text_must_match=program_text_must_match),
        check_confound_disclosure(subject,
                                   execution_rate_reported=execution_rate_reported,
                                   common_success_subset_scored=common_success_subset_scored,
                                   target_queries_reported=target_queries_reported),
        check_oracle_known_answer(subject, oracle_status=oracle_status),
    ]
    for s in steps:
        if s["cei_code"] != _A["editability_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["cei_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_interface": check_declared_interface("c1", edit_mode="no_interface")["cei_code"] == _A["no_interface"],
        "C1_freeform": check_declared_interface("c1b", edit_mode="freeform")["cei_code"] == _A["no_interface"],
        "C1_unnamed": check_declared_interface("c1c", interface_named=False)["cei_code"] == _A["no_interface"],
        "C1_clean": check_declared_interface("c1d")["cei_code"] == _A["editability_ok"],
        "C2_no_intervention": check_held_out_intervention("c2", intervention_defined=False)["cei_code"] == _A["no_intervention"],
        "C2_revealed": check_held_out_intervention("c2b", revealed_at_generation=True)["cei_code"] == _A["no_intervention"],
        "C2_clean": check_held_out_intervention("c2c")["cei_code"] == _A["editability_ok"],
        "C3_edit_ineffective": check_bidirectional_effect("c3", requested_change_effective=False)["cei_code"] == _A["edit_not_effective"],
        "C3_fixed_drifted": check_bidirectional_effect("c3b", fixed_attrs_stable=False)["cei_code"] == _A["fixed_drifted"],
        "C3_text_match": check_bidirectional_effect("c3c", program_text_must_match=True)["cei_code"] == _A["program_text_match"],
        "C3_clean": check_bidirectional_effect("c3d")["cei_code"] == _A["editability_ok"],
        "C4_rate_hidden": check_confound_disclosure("c4", execution_rate_reported=False)["cei_code"] == _A["survivorship_hidden"],
        "C4_subset_hidden": check_confound_disclosure("c4b", common_success_subset_scored=False)["cei_code"] == _A["survivorship_hidden"],
        "C4_target_hidden": check_confound_disclosure("c4c", target_queries_reported=False)["cei_code"] == _A["target_access_hidden"],
        "C4_clean": check_confound_disclosure("c4d")["cei_code"] == _A["editability_ok"],
        "C5_oracle_not_tested": check_oracle_known_answer("c5", oracle_status="not_tested")["cei_code"] == _A["oracle_unverified"],
        "C5_broken_passes": check_oracle_known_answer("c5b", oracle_status="broken_passes")["cei_code"] == _A["oracle_unverified"],
        "C5_clean": check_oracle_known_answer("c5c")["cei_code"] == _A["editability_ok"],
        "enum_guard": check_declared_interface("c6", edit_mode="whatever")["cei_code"] == _A["invalid"],
        "enum_guard2": check_oracle_known_answer("c6b", oracle_status="pass")["cei_code"] == _A["invalid"],
        "bool_guard": check_held_out_intervention("c7", revealed_at_generation="no")["cei_code"] == _A["invalid"],
        "int_guard": check_bidirectional_effect("c8", fixed_attrs_stable=1)["cei_code"] == _A["invalid"],
        "audit_c1_blocked": audit("c9", edit_mode="no_interface")["ok"] is False,
        "audit_c2_blocked": audit("c10", revealed_at_generation=True)["ok"] is False,
        "audit_c3_blocked": audit("c11", fixed_attrs_stable=False)["ok"] is False,
        "audit_c4_blocked": audit("c12", target_queries_reported=False)["ok"] is False,
        "audit_c5_blocked": audit("c13", oracle_status="broken_passes")["ok"] is False,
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
    return {"flag": "CEI_PROBE_SCORED" if ok else "CEI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_interface": audit("live_c1", edit_mode="no_interface")["ok"] is False,
        "revealed": audit("live_c2", revealed_at_generation=True)["ok"] is False,
        "ineffective": audit("live_c3", requested_change_effective=False)["ok"] is False,
        "drifted": audit("live_c4", fixed_attrs_stable=False)["ok"] is False,
        "oracle_broken": audit("live_c5", oracle_status="broken_passes")["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "CEI_LIVE_GREEN" if ok else "CEI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
