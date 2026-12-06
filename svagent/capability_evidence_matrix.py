""" CEM — Capability Evidence Matrix 只读体检探针（RDQA 论文借鉴）。

一手出处（详见 RDQA_DEEP_READ_20261206.md）：
Gao et al. EMNLP 2026, 2026.emnlp-main.1855, §3.1/§3.2/§4.3 + Table 2/Figure 4：
- Table 2 九能力家族 = 3×3 矩阵：源模态 {D文档,V视频,A音频} × 认知复杂度
  {L1 Θ(1) 抽取 TE/IE, L2 Θ(k) 多点操作 MO, L3 Θ(n)+ 推理验证 RV}。
  'capability family organized in three levels'；L3 答案 'must not be verbatim'。
- §3.2 'craft a natural-language query ... such that answering requires
  accessing the raw file'；'no publicly accessible web page contains the exact
  answer in plain text'（答案须源访问而非参数记忆）。
- §4.3 RDQA-Skill 证据定位循环（Figure 4）：scope narrowing（假设证据在哪）
  → targeted tool invocation → extract candidate(s) grounded from retrieved span
  → reflection（confident enough?）→ 低置信 revise location 重试 / 高置信
  answer+evidence；'loop forces the agent to inspect the raw media before
  committing'。

为什么是新牙（严格去重）：adaptive_compute_routing_probe.check_mechanism_coverage
只数机制数量、benchmark_task_validity_probe.check_architecture_stratification 是
架构分层、maturity_evidence_honesty 是 L0-L3 自演化等级，均非 {D,V,A}×{L1,L2,L3}
九能力矩阵；evidence_acquisition_probe.check_required_views 判所需视图/接地保持，
无 scope-narrowing→targeted→reflection→revise 循环与提交前 inspect raw media。
全仓无能力矩阵与证据定位循环判据。

纪律：纯只读声明自洽，不承诺真有多模态 agent/评测在跑（存在≠有效性
KB-META01/KB-RSI07）。受控枚举 mode+真 bool，字面串/整数伪装→CEM.INVALID_INPUT；
中文锚点集中 _A；blocked_at 短路；六字段固定；flag CEM_PROBE_SCORED 不自封
GREEN；不注册 _LAZY、用 live_shots，盲区不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"matrix", "narrow", "targeted", "reflect", "revise",
                   "emit", "memorized", "flat_matrix"})

_MODALITIES = frozenset({"D", "V", "A"})
_LEVELS = frozenset({"L1", "L2", "L3"})

_A = {
    "invalid": "CEM.INVALID_INPUT",
    "matrix_incomplete": "CEM.MATRIX_INCOMPLETE",
    "source_not_required": "CEM.SOURCE_NOT_REQUIRED",
    "loop_skip": "CEM.LOOP_SKIP",
    "reflection_missing": "CEM.REFLECTION_MISSING",
    "evidence_missing": "CEM.EVIDENCE_MISSING",
    "ok": "CEM.OK",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "cem_code": code, **_boundary_fields()}


def check_matrix_3x3(subject, *, mode: str = "matrix",
                     modalities: tuple = ("D", "V", "A"),
                     levels: tuple = ("L1", "L2", "L3")) -> dict:
    """{D,V,A}×{L1,L2,L3} 九家族完整；模态或层级缺项/越界拦截。"""
    if mode not in _MODE:
        return _mk(subject, _A["invalid"])
    if not isinstance(modalities, (tuple, list)) or not isinstance(levels, (tuple, list)):
        return _mk(subject, _A["invalid"])
    if set(modalities) != _MODALITIES or set(levels) != _LEVELS:
        return _mk(subject, _A["matrix_incomplete"])
    if len(modalities) != 3 or len(levels) != 3:
        return _mk(subject, _A["matrix_incomplete"])
    if mode == "flat_matrix" and len(modalities) * len(levels) != 9:
        return _mk(subject, _A["matrix_incomplete"])
    return _mk(subject, _A["ok"])


def check_source_necessity(subject, *, mode: str = "matrix",
                           requires_raw_file: bool = True,
                           answer_from_param_memory: bool = False) -> dict:
    """答案须访问原始文件而非模型记忆可得；可从参数记忆得即违反题设。"""
    if mode not in _MODE or _bad_bool(requires_raw_file, answer_from_param_memory):
        return _mk(subject, _A["invalid"])
    if answer_from_param_memory or not requires_raw_file:
        return _mk(subject, _A["source_not_required"])
    if mode == "memorized":
        return _mk(subject, _A["source_not_required"])
    return _mk(subject, _A["ok"])


def check_skill_loop(subject, *, mode: str = "matrix",
                     scope_narrowing_done: bool = True,
                     targeted_invocation_done: bool = True,
                     candidate_extracted: bool = True,
                     inspected_before_commit: bool = True) -> dict:
    """scope-narrowing→targeted→extract→inspect-before-commit 循环不可跳步。"""
    if mode not in _MODE or _bad_bool(scope_narrowing_done, targeted_invocation_done,
                                      candidate_extracted, inspected_before_commit):
        return _mk(subject, _A["invalid"])
    if not (scope_narrowing_done and targeted_invocation_done and candidate_extracted):
        return _mk(subject, _A["loop_skip"])
    if not inspected_before_commit:
        return _mk(subject, _A["loop_skip"])
    if mode in ("narrow", "targeted") :
        return _mk(subject, _A["loop_skip"])
    return _mk(subject, _A["ok"])


def check_reflection_revision(subject, *, mode: str = "matrix",
                              confidence_sufficient: bool = True,
                              revised_location_on_low_conf: bool = True) -> dict:
    """低置信须修正位置假设重查；低置信仍直接 commit 拦截。"""
    if mode not in _MODE or _bad_bool(confidence_sufficient, revised_location_on_low_conf):
        return _mk(subject, _A["invalid"])
    if not confidence_sufficient and not revised_location_on_low_conf:
        return _mk(subject, _A["reflection_missing"])
    if mode == "reflect" and confidence_sufficient:
        return _mk(subject, _A["invalid"])
    if mode == "revise" and revised_location_on_low_conf:
        return _mk(subject, _A["invalid"])
    return _mk(subject, _A["ok"])


def check_evidence_emit(subject, *, mode: str = "matrix",
                        evidence_attached: bool = True,
                        evidence_has_coordinate: bool = True) -> dict:
    """最终答案须附 grounding evidence（页码/时间戳/snippet）。"""
    if mode not in _MODE or _bad_bool(evidence_attached, evidence_has_coordinate):
        return _mk(subject, _A["invalid"])
    if not evidence_attached or not evidence_has_coordinate:
        return _mk(subject, _A["evidence_missing"])
    if mode == "emit" and not evidence_attached:
        return _mk(subject, _A["invalid"])
    return _mk(subject, _A["ok"])


def audit(subject, *, mode: str = "matrix",
          modalities: tuple = ("D", "V", "A"), levels: tuple = ("L1", "L2", "L3"),
          requires_raw_file: bool = True, answer_from_param_memory: bool = False,
          scope_narrowing_done: bool = True, targeted_invocation_done: bool = True,
          candidate_extracted: bool = True, inspected_before_commit: bool = True,
          confidence_sufficient: bool = True, revised_location_on_low_conf: bool = True,
          evidence_attached: bool = True, evidence_has_coordinate: bool = True) -> dict:
    """五判据全过才 ok=True；blocked_at 短路。"""
    steps = [
        check_matrix_3x3(subject, mode=mode, modalities=modalities, levels=levels),
        check_source_necessity(subject, mode=mode, requires_raw_file=requires_raw_file,
                               answer_from_param_memory=answer_from_param_memory),
        check_skill_loop(subject, mode=mode,
            scope_narrowing_done=scope_narrowing_done,
            targeted_invocation_done=targeted_invocation_done,
            candidate_extracted=candidate_extracted,
            inspected_before_commit=inspected_before_commit),
        check_reflection_revision(subject, mode=mode,
            confidence_sufficient=confidence_sufficient,
            revised_location_on_low_conf=revised_location_on_low_conf),
        check_evidence_emit(subject, mode=mode, evidence_attached=evidence_attached,
                            evidence_has_coordinate=evidence_has_coordinate),
    ]
    for s in steps:
        if s["cem_code"] != _A["ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["cem_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_matrix_missing": check_matrix_3x3("c1", modalities=("D", "V"))["cem_code"] == _A["matrix_incomplete"],
        "C1_level_bad": check_matrix_3x3("c1b", levels=("L1", "L4"))["cem_code"] == _A["matrix_incomplete"],
        "C1_clean": check_matrix_3x3("c1c")["cem_code"] == _A["ok"],
        "C2_memorized": check_source_necessity("c2", answer_from_param_memory=True)["cem_code"] == _A["source_not_required"],
        "C2_no_required": check_source_necessity("c2b", requires_raw_file=False)["cem_code"] == _A["source_not_required"],
        "C2_clean": check_source_necessity("c2c")["cem_code"] == _A["ok"],
        "C3_loop_skip": check_skill_loop("c3", scope_narrowing_done=False)["cem_code"] == _A["loop_skip"],
        "C3_no_inspect": check_skill_loop("c3b", inspected_before_commit=False)["cem_code"] == _A["loop_skip"],
        "C3_mode_narrow": check_skill_loop("c3c", mode="narrow")["cem_code"] == _A["loop_skip"],
        "C3_clean": check_skill_loop("c3d")["cem_code"] == _A["ok"],
        "C4_low_no_revise": check_reflection_revision("c4", confidence_sufficient=False, revised_location_on_low_conf=False)["cem_code"] == _A["reflection_missing"],
        "C4_clean": check_reflection_revision("c4b")["cem_code"] == _A["ok"],
        "C5_no_evidence": check_evidence_emit("c5", evidence_attached=False)["cem_code"] == _A["evidence_missing"],
        "C5_no_coord": check_evidence_emit("c5b", evidence_has_coordinate=False)["cem_code"] == _A["evidence_missing"],
        "C5_clean": check_evidence_emit("c5c")["cem_code"] == _A["ok"],
        "enum_guard": check_matrix_3x3("c6", mode="maybe")["cem_code"] == _A["invalid"],
        "bool_guard": check_source_necessity("c7", requires_raw_file="yes")["cem_code"] == _A["invalid"],
        "audit_memorized": audit("c8", answer_from_param_memory=True)["ok"] is False,
        "audit_loop": audit("c9", inspected_before_commit=False)["ok"] is False,
        "audit_reflect": audit("c10", confidence_sufficient=False, revised_location_on_low_conf=False)["ok"] is False,
        "audit_evidence": audit("c11", evidence_attached=False)["ok"] is False,
        "audit_clean": audit("c12")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "CEM_PROBE_SCORED" if ok else "CEM_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "matrix_missing": audit("live_c1", modalities=("D", "V"))["ok"] is False,
        "memorized": audit("live_c2", answer_from_param_memory=True)["ok"] is False,
        "loop_skip": audit("live_c3", inspected_before_commit=False)["ok"] is False,
        "reflection": audit("live_c4", confidence_sufficient=False, revised_location_on_low_conf=False)["ok"] is False,
        "evidence": audit("live_c5", evidence_attached=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "CEM_LIVE_GREEN" if ok else "CEM_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
