"""递归增益判定只读体检探针（不进判定、不注册 _LAZY、不读 key、不发网络、不写外部）。

来源（2026-12-02 研究借鉴，只固化"能代码化且不越界"的声明层/结构层机制）：
- arXiv:2610.18842《Who Improves the Robot? Toward Physical Recursive Self-Improvement》
  (Zhou 等 30 作者, 2026-10-13, v1) + 配套仓库 SAIL-Research-Lab/Physical-RSI：
  · 任务同一性 κ：仓库 "a new scene alone does not establish a new task"，任务身份
    由技能序列定义，不是新场景；→ check_task_identity_by_skill_sequence。
  · 反馈源三分类 real/simulated/imagined：仓库要求 "report which source drives each
    inherited change"；π 更新驱动的反馈源必须留痕；→ check_feedback_source_grounding。
  · L5 递归增益"同一代、同一预算下 Φ_k 得分高于 Φ_(k−1)"：本仓 rsi_claim_audit_honesty
    的 improver_gain_isolated（同起点+匹配预算）+ selection_unused_eval（未选择任务评估）
    已精确覆盖，本模块不重复造轮子，只在 audit 里给出入口说明。

- arXiv:2610.02996《Evolutionary Computation for Trustworthy AI》(Dong 等 11 作者,
  2026-10-02, v1, cs.NE) §VII：可信自演化三机制中的"可采纳更新空间约束"
  (search-space-constrained exploration：结构/语义/形式行为要求限定候选更新空间，
  形式验证可行集才准入后续学习，SEVerA/MermaidFlow)→ check_admissible_update_space；
  "可信度引导留存选择"(selection-guided refinement)本仓 skill_admission_calibration
  已覆盖（tried_before_promotion/paired_counterfactual/sequential_budget/retire），
  本模块不重复。

本仓映射（RD-1 对照，见 PHYSICAL_RSI_EC_DEEP_READ_20261202.md）：
- L5 判据四维 ↔ rsi_claim_audit_honesty 已覆盖（外部框架印证本仓纪律，非新机制）。
- EC 留存选择 ↔ skill_admission_calibration 已覆盖（RD-3 沉淀）。
- EC 约束更新空间 / Physical-RSI 任务同一性 / 反馈源三分类 ↔ 本仓缺项 → 本模块代码化。

纪律：
- 纯确定性：不 import 神经网络、不发网络、不读 key、不写外部文件。
- 只体检并如实报 GAP，不改被检对象、不下判定结论、不解锁 GATED、不自封 L5。
  GAP 是测量事实不是 gate verdict；consumed=False/is_gate_verdict=False。
- flag 用 SCORED 语义不自封 GREEN；边界四值固定；字面串 rgp_.INVALID_INPUT。
- 可证伪：selfcheck 校验"探针能否检出注入的反例"，不是"声明是否干净"。
- 入参必须是真 bool / 受控枚举，字符串 "yes"/"no" 不算真值。
"""
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_A = {
    "invalid": "rgp_.INVALID_INPUT",
    "clean": "RECURSIVE_GAIN_CLEAN",
    "gap": "RECURSIVE_GAIN_GAP_DETECTED",
    "flag": "RECURSIVE_GAIN_FLAG",
    "selfcheck_ok": "RECURSIVE_GAIN_PROBE_SCORED",
    "selfcheck_gap": "RECURSIVE_GAIN_PROBE_GAP",
}

# 受控枚举——字面串不在集合内，天然拒绝伪装真值。
_FEEDBACK_SOURCE = {"real", "simulated", "imagined"}
_TASK_CHANGE = {"same_skills_new_scene", "different_skills", "same_skills_same_scene"}
_ADMISSIBILITY = {"structural_valid", "semantic_compatible", "formally_verified", "unconstrained"}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _invalid(subject: str, why: str = "") -> dict:
    one = "rgp_.INVALID_INPUT:入参不符(需真bool/受控枚举,字面串不算真值),不体检。"
    if why:
        one += " " + why
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": one, **_boundary_fields()}


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def check_task_identity_by_skill_sequence(subject: str, task_change: str,
                                          inherited_change_reused: bool) -> dict:
    """Physical-RSI 仓库："a new scene alone does not establish a new task" ——
    任务身份由技能序列定义。仅换场景(same_skills_new_scene) 却声称为跨任务增益
    (声称 transfer) = 任务同一性误判 → GAP。
    inherited_change_reused 表示沿用旧任务继承来的改动（across-task claim 的必要条件）。
    """
    if not isinstance(subject, str) or task_change not in _TASK_CHANGE or not _is_bool(inherited_change_reused):
        return _invalid(subject)
    # 只有 different_skills 才构成新任务；same_skills_new_scene 不算新任务
    is_new_task = (task_change == "different_skills")
    gap = (not is_new_task) and inherited_change_reused
    code = _A["gap"] if gap else _A["clean"]
    detail = "SCENE_AS_TASK" if gap else "TASK_IDENTITY_BOUNDED"
    return {
        "subject": subject, "code": code, "ok": True,
        "rgp_dimension": "task_identity", "rgp_task_change": task_change,
        "rgp_is_new_task": is_new_task, "rgp_inherited_reused": inherited_change_reused,
        "rgp_detail": detail, "rgp_gap": gap,
        "one_page": "任务变更=%s(新任务=%s,继承改动=%s): %s%s"
                    % (task_change, is_new_task, inherited_change_reused, detail,
                       "——仅换场景不构成新任务,跨任务声称不成立" if gap else ""),
        **_boundary_fields(),
    }


def check_feedback_source_grounding(subject: str, feedback_source: str,
                                    source_disclosed: bool) -> dict:
    """Physical-RSI 仓库："Grounding may come from real interaction or physics
    simulation; report which source drives each inherited change." 反馈源三分类
    real/simulated/imagined 必须披露。未披露 = GAP（imagined 尤其需标注）。
    """
    if not isinstance(subject, str) or feedback_source not in _FEEDBACK_SOURCE or not _is_bool(source_disclosed):
        return _invalid(subject)
    gap = not source_disclosed
    code = _A["gap"] if gap else _A["clean"]
    detail = "FEEDBACK_SOURCE_UNDISCLOSED" if gap else "FEEDBACK_SOURCE_DISCLOSED"
    return {
        "subject": subject, "code": code, "ok": True,
        "rgp_dimension": "feedback_source", "rgp_feedback_source": feedback_source,
        "rgp_source_disclosed": source_disclosed,
        "rgp_detail": detail, "rgp_gap": gap,
        "one_page": "反馈源=%s(披露=%s): %s%s"
                    % (feedback_source, source_disclosed, detail,
                       "——继承改动的驱动源未留痕" if gap else ""),
        **_boundary_fields(),
    }


def check_admissible_update_space(subject: str, admissibility: str,
                                  candidates_restricted: bool) -> dict:
    """EC 综述 §VII-A search-space-constrained exploration：候选更新必须落在
    可采纳空间（结构合法/语义兼容/形式验证），未约束(unconstrained)却声称
    "可信自演化且候选受限" = GAP。形式验证可行集才准入后续学习（SEVerA）。
    """
    if not isinstance(subject, str) or admissibility not in _ADMISSIBILITY or not _is_bool(candidates_restricted):
        return _invalid(subject)
    constrained = admissibility in ("structural_valid", "semantic_compatible", "formally_verified")
    gap = (not constrained) and candidates_restricted
    code = _A["gap"] if gap else _A["clean"]
    detail = "UNCONSTRAINED_ADMISSION_CLAIM" if gap else "ADMISSIBLE_SPACE_BOUNDED"
    return {
        "subject": subject, "code": code, "ok": True,
        "rgp_dimension": "admissible_space", "rgp_admissibility": admissibility,
        "rgp_candidates_restricted": candidates_restricted,
        "rgp_detail": detail, "rgp_gap": gap,
        "one_page": "候选准入=%s(声称受限=%s): %s%s"
                    % (admissibility, candidates_restricted, detail,
                       "——无约束却声称候选受限" if gap else ""),
        **_boundary_fields(),
    }


def audit(claim: dict) -> dict:
    """对一条递归自演化声明做三项体检。claim 为结构化 dict：
      subject, task_change, inherited_change_reused, feedback_source,
      source_disclosed, admissibility, candidates_restricted
    任一字段非法 -> INVALID_INPUT；否则逐体检并汇总 GAP。
    不进判定、不下结论、不改被检声明、不自封 L5。
    """
    if not isinstance(claim, dict):
        return _invalid("<claim>")
    s = claim.get("subject")
    checks = [
        check_task_identity_by_skill_sequence(s, claim.get("task_change"), claim.get("inherited_change_reused")),
        check_feedback_source_grounding(s, claim.get("feedback_source"), claim.get("source_disclosed")),
        check_admissible_update_space(s, claim.get("admissibility"), claim.get("candidates_restricted")),
    ]
    invalid = [c for c in checks if c["code"] == _A["invalid"]]
    if invalid:
        return _invalid(s if isinstance(s, str) else "<claim>", "字段非法:%d项" % len(invalid))
    gaps = [c["rgp_detail"] for c in checks if c.get("rgp_gap")]
    overall = _A["gap"] if gaps else _A["clean"]
    return {
        "subject": s, "code": overall, "ok": True,
        "rgp_dimensions": checks, "rgp_gaps": gaps,
        "one_page": "递归增益声明体检=%s(GAP %d 项:%s)"
                    % (overall, len(gaps), ",".join(gaps) or "无"),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """可证伪自检：验证探针能否检出三类注入反例 + 字面串伪装 + 干净声明放行。
    不是验证"声明是否干净"——那是 audit 的事。flag=SCORED 不自封 GREEN。
    """
    base = dict(subject="sc", task_change="different_skills", inherited_change_reused=True,
                feedback_source="real", source_disclosed=True,
                admissibility="formally_verified", candidates_restricted=True)
    clean = audit(base)
    cases = {
        "clean_pass": clean["code"] == _A["clean"],
        "scene_as_task_gap": audit(dict(base, task_change="same_skills_new_scene", inherited_change_reused=True))["rgp_gaps"] == ["SCENE_AS_TASK"],
        "same_scene_clean": audit(dict(base, task_change="same_skills_same_scene", inherited_change_reused=False))["code"] == _A["clean"],
        "feedback_undisclosed_gap": audit(dict(base, source_disclosed=False))["rgp_gaps"] == ["FEEDBACK_SOURCE_UNDISCLOSED"],
        "imagined_source_disclosed_clean": audit(dict(base, feedback_source="imagined", source_disclosed=True))["code"] == _A["clean"],
        "unconstrained_admission_gap": audit(dict(base, admissibility="unconstrained", candidates_restricted=True))["rgp_gaps"] == ["UNCONSTRAINED_ADMISSION_CLAIM"],
        "unconstrained_no_claim_clean": audit(dict(base, admissibility="unconstrained", candidates_restricted=False))["code"] == _A["clean"],
        "literal_string_rejected": audit(dict(base, source_disclosed="yes"))["code"] == _A["invalid"],
        "bad_enum_rejected": audit(dict(base, feedback_source="imaginary"))["code"] == _A["invalid"],
        "boundary_fixed": all(clean[k] == v for k, v in _boundary_fields().items()),
        "no_selfseal_l5": clean["consumed"] is False and clean["is_gate_verdict"] is False,
        "multi_gap": len(audit(dict(base, task_change="same_skills_new_scene", source_disclosed=False))["rgp_gaps"]) == 2,
    }
    passed = sum(1 for v in cases.values() if v)
    total = len(cases)
    ok = passed == total
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "passed": passed, "total": total, "cases": cases,
        "one_page": "递归增益探针自检 %d/%d%s" % (passed, total, "全过" if ok else "有失败"),
        **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
