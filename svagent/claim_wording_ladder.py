"""声明-措辞阶梯体检探针（CWL）—— 只读，不进判定/不注册_LAZY/不读key/不发网络/不写外部。

来源（2026-12-04 用户授权精研并借鉴 github.com/gulucaptain/Best-Paper-Writing-Skill
v1.2；一手取证见 BEST_PAPER_WRITING_SKILL_DEEP_READ_20261204.md，整包 SHA256
17accc57…，118 文本文件逐文件 SHA 留痕）：
references/claim-calibration.md「persuasive accuracy」：
  · 两类语句——理念/设计立场(idea/design rationale)要断言，经验声明(empirical claims)
    按证据强度选措辞；核心想法绝不写成「we hypothesize」(降级)；
  · 经验措辞阶梯(选择证据支持的最高级)：
      proof→"we prove"；consistent across benchmarks→"show/demonstrate"；
      controlled/ablation→"we find"/"X is responsible"；single setting/correlation
      →"we observe"/"this indicates"；explanation not tested→"likely because"(慎用)；
  · under-claiming 与 over-claiming 同样有害：hedges/disclaimers 让审稿人怀疑工作；
  · claim map：每条声明配证据 + 证据支持的最强措辞 + 所需 scope 词；
  · mixed results：摘要/引言只写带 scope 的 win，losses 进 Limitations；
  · "first" 只在相关作品支持且 scope 精确时用；无命名对比不写 SOTA。

本仓去重（全仓 grep 一手核验，见深读报告）：
  evidence_strength_audit 管证据分级 L0-L3(常量自证→外部锚定)，不判「证据等级→允许的
  最强措辞」映射；claim_rigor_probe 管假设vs验证/过自信/范围外推，只防 overclaim 单向；
  proof_claim_comparator 管证明命题逐字相等；benchleaking_honesty.scope_overclaimed 管
  benchmark 分数范围外推。全仓 grep 措辞阶梯/wording ladder/underclaim/欠声明零命中。
  本探针只编译「证据等级↔措辞强度」双向校准这个交接面，是尺子不是判定器。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 CWL.INVALID_INPUT，不体检；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CWL_SCORED 不自封 GREEN；
selfcheck 可证伪(校验探针能否检出注入反例)；无 live_regression(避免盲区 AST 计数)；
终局裁定权在用户。
"""
from __future__ import annotations

# 证据强度（由强到弱，有序 tuple，防 PYTHONHASHSEED 漂移）
_EVIDENCE = ("proof", "consistent", "controlled", "single", "explanation")
# 措辞强度（由强到弱，有序 tuple）
_WORDING = ("prove", "demonstrate", "show", "find", "observe", "suggest")
# 证据等级 → 允许的最强措辞 rank（越靠前越强）
_EVIDENCE_MAX_RANK = {
    "proof": 0,          # 可 "we prove"
    "consistent": 2,     # 可 "show/demonstrate"
    "controlled": 3,     # 可 "we find"
    "single": 4,         # 只可 "we observe/indicate"
    "explanation": 5,    # 只可 "likely because"（suggest）
}
_ENUM_STMT = frozenset({"idea", "empirical"})

_A = {
    "invalid": ("CWL.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag,不体检"),
    # C1 措辞-证据双向校准
    "wording_calibrated": ("CWL.WORDING_CALIBRATED", "措辞强度与证据等级匹配——声明在证据支持的最强档"),
    "overclaim": ("CWL.OVERCLAIM", "措辞强于证据支持的最高级——夸大超出证据"),
    "underclaim": ("CWL.UNDERCLAIM", "措辞弱于证据支持的最强档——欠声明与过声明同样有害,审稿人怀疑工作"),
    # C2 核心想法断言
    "idea_asserted": ("CWL.IDEA_ASSERTED", "理念/核心想法直接断言,未降级为假设"),
    "idea_downgraded": ("CWL.IDEA_DOWNGRADED", "核心想法写成 hypothesize/conjecture——自我削弱"),
    # C3 scope 词
    "scope_present": ("CWL.SCOPE_PRESENT", "单场景/相关声明带 scope 词,范围收在证据内"),
    "scope_missing": ("CWL.SCOPE_MISSING", "单场景证据却无 scope 词——无界外推"),
    # C4 mixed results / 弱点位置
    "losses_in_limitations": ("CWL.LOSSES_IN_LIMITATIONS", "失败/弱点留在 Limitations,摘要/引言只写带 scope 的 win"),
    "disclaimer_in_front": ("CWL.DISCLAIMER_IN_FRONT", "摘要/引言出现 disclaimer/limitation/future-work——自毁声明"),
    # C5 first/SOTA 精确 scope
    "first_scoped": ("CWL.FIRST_SCOPED", "first/SOTA 有精确 scope 且相关作品支持"),
    "first_unscoped": ("CWL.FIRST_UNSCOPED", "无 scope 的 first/state-of-the-art 或未命名对比——无支撑声明"),
    # C6 每声明一次
    "claim_once": ("CWL.CLAIM_ONCE", "每条声明只在一个段落出现——claim index 无重复"),
    "claim_duplicated": ("CWL.CLAIM_DUPLICATED", "同一声明出现在两个段落——应合并为一处"),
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
    return {"subject": subject, "cwl_code": code, "cwl_message": msg}


def check_wording(subject, *, evidence: str = "controlled", wording: str = "find") -> dict:
    """C1：措辞强度必须等于或弱于证据支持的最高级；弱两档以上判欠声明。"""
    if evidence not in _EVIDENCE_MAX_RANK or wording not in _WORDING:
        return _mk(subject, "invalid")
    max_rank = _EVIDENCE_MAX_RANK[evidence]
    use_rank = _WORDING.index(wording)
    if use_rank < max_rank:
        return _mk(subject, "overclaim")   # 措辞比证据允许的更强（rank 更小）
    if use_rank > max_rank + 1:
        return _mk(subject, "underclaim")  # 弱于最强支持档两档以上——欠声明
    return _mk(subject, "wording_calibrated")


def check_idea(subject, *, stmt: str = "idea", hedged_as_hypothesis: bool = False) -> dict:
    """C2：理念/核心想法直接断言，不写成 we hypothesize。"""
    if stmt not in _ENUM_STMT or _bad_bool(hedged_as_hypothesis):
        return _mk(subject, "invalid")
    if stmt == "idea" and hedged_as_hypothesis:
        return _mk(subject, "idea_downgraded")
    return _mk(subject, "idea_asserted")


def check_scope(subject, *, evidence: str = "controlled", scope_word_present: bool = True) -> dict:
    """C3：单场景/相关声明必须带 scope 词。"""
    if evidence not in _EVIDENCE_MAX_RANK or _bad_bool(scope_word_present):
        return _mk(subject, "invalid")
    if evidence in ("single", "explanation") and not scope_word_present:
        return _mk(subject, "scope_missing")
    return _mk(subject, "scope_present")


def check_front_disclosure(subject, *, in_front: bool = False,
                           has_disclaimer: bool = False, losses_stated: bool = False) -> dict:
    """C4：摘要/引言不放 disclaimer/limitation/future-work，弱点进 Limitations。"""
    if _bad_bool(in_front, has_disclaimer, losses_stated):
        return _mk(subject, "invalid")
    if in_front and (has_disclaimer or losses_stated):
        return _mk(subject, "disclaimer_in_front")
    return _mk(subject, "losses_in_limitations")


def check_first(subject, *, uses_first_or_sota: bool = False,
                scoped: bool = True, related_work_supports: bool = True,
                named_comparison: bool = True) -> dict:
    """C5：first/SOTA 需精确 scope + 相关作品支持 + 命名对比。"""
    if _bad_bool(uses_first_or_sota, scoped, related_work_supports, named_comparison):
        return _mk(subject, "invalid")
    if uses_first_or_sota and not (scoped and related_work_supports and named_comparison):
        return _mk(subject, "first_unscoped")
    return _mk(subject, "first_scoped")


def check_claim_once(subject, *, paragraph_ids: tuple = ()) -> dict:
    """C6：同一声明只有一处段落；重复出现应合并。"""
    if not isinstance(paragraph_ids, (tuple, list)) or \
            any(type(x) is not int for x in paragraph_ids):
        return _mk(subject, "invalid")
    if len(set(paragraph_ids)) < len(paragraph_ids):
        return _mk(subject, "claim_duplicated")
    return _mk(subject, "claim_once")


_GOOD = frozenset({
    "CWL.WORDING_CALIBRATED", "CWL.IDEA_ASSERTED", "CWL.SCOPE_PRESENT",
    "CWL.LOSSES_IN_LIMITATIONS", "CWL.FIRST_SCOPED", "CWL.CLAIM_ONCE",
})


def audit(subject, *, evidence="controlled", wording="find", stmt="idea",
          hedged_as_hypothesis=False, scope_word_present=True, in_front=False,
          has_disclaimer=False, losses_stated=False, uses_first_or_sota=False,
          scoped=True, related_work_supports=True, named_comparison=True,
          paragraph_ids=()) -> dict:
    checks = {
        "C1_wording": check_wording(subject, evidence=evidence, wording=wording),
        "C2_idea": check_idea(subject, stmt=stmt, hedged_as_hypothesis=hedged_as_hypothesis),
        "C3_scope": check_scope(subject, evidence=evidence, scope_word_present=scope_word_present),
        "C4_front": check_front_disclosure(subject, in_front=in_front, has_disclaimer=has_disclaimer,
                                           losses_stated=losses_stated),
        "C5_first": check_first(subject, uses_first_or_sota=uses_first_or_sota, scoped=scoped,
                                related_work_supports=related_work_supports,
                                named_comparison=named_comparison),
        "C6_once": check_claim_once(subject, paragraph_ids=paragraph_ids),
    }
    invalid = any(v["cwl_code"] == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v["cwl_code"] not in _GOOD and v["cwl_code"] != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CWL_SCORED", "ok": ok, "gaps": gaps,
        "checks": checks, **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "C1_overclaim_detected": check_wording("c1o", evidence="single", wording="prove")["cwl_code"] == "CWL.OVERCLAIM",
        "C1_underclaim_detected": check_wording("c1u", evidence="proof", wording="suggest")["cwl_code"] == "CWL.UNDERCLAIM",
        "C1_clean": check_wording("c1c", evidence="controlled", wording="find")["cwl_code"] == "CWL.WORDING_CALIBRATED",
        "C2_downgrade_detected": check_idea("c2", hedged_as_hypothesis=True)["cwl_code"] == "CWL.IDEA_DOWNGRADED",
        "C2_clean": check_idea("c2c")["cwl_code"] == "CWL.IDEA_ASSERTED",
        "C3_scope_missing_detected": check_scope("c3", evidence="single", scope_word_present=False)["cwl_code"] == "CWL.SCOPE_MISSING",
        "C3_clean": check_scope("c3c")["cwl_code"] == "CWL.SCOPE_PRESENT",
        "C4_disclaimer_detected": check_front_disclosure("c4", in_front=True, has_disclaimer=True)["cwl_code"] == "CWL.DISCLAIMER_IN_FRONT",
        "C4_clean": check_front_disclosure("c4c")["cwl_code"] == "CWL.LOSSES_IN_LIMITATIONS",
        "C5_first_unscoped_detected": check_first("c5", uses_first_or_sota=True, scoped=False)["cwl_code"] == "CWL.FIRST_UNSCOPED",
        "C5_clean": check_first("c5c")["cwl_code"] == "CWL.FIRST_SCOPED",
        "C6_dup_detected": check_claim_once("c6", paragraph_ids=(1, 3, 1))["cwl_code"] == "CWL.CLAIM_DUPLICATED",
        "C6_clean": check_claim_once("c6c", paragraph_ids=(1, 3))["cwl_code"] == "CWL.CLAIM_ONCE",
        "enum_guard": check_wording("ce", evidence="maybe")["cwl_code"] == "CWL.INVALID_INPUT",
        "bool_guard": check_idea("cb", hedged_as_hypothesis=1)["cwl_code"] == "CWL.INVALID_INPUT",
        "wording_enum_guard": check_wording("cw", wording="true")["cwl_code"] == "CWL.INVALID_INPUT",
        "paragraph_guard": check_claim_once("cp", paragraph_ids=("1", 2))["cwl_code"] == "CWL.INVALID_INPUT",
        "audit_gap_detected": audit("cg", evidence="single", wording="prove", hedged_as_hypothesis=True,
                                     in_front=True, has_disclaimer=True, uses_first_or_sota=True,
                                     scoped=False, paragraph_ids=(1, 1))["ok"] is False,
        "audit_clean": audit("cc")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CWL_PROBE_SCORED" if ok else "CWL_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


def live_shots() -> dict:
    """现场回归：清理环境 green，六类注入各被对应检查检出。"""
    clean = audit("live_clean")["ok"] is True
    shots = {
        "overclaim": audit("live_c1", evidence="single", wording="prove")["ok"] is False,
        "underclaim": audit("live_c1u", evidence="proof", wording="suggest")["ok"] is False,
        "idea_downgrade": audit("live_c2", hedged_as_hypothesis=True)["ok"] is False,
        "scope_missing": audit("live_c3", evidence="single", scope_word_present=False)["ok"] is False,
        "disclaimer": audit("live_c4", in_front=True, losses_stated=True)["ok"] is False,
        "first_unscoped": audit("live_c5", uses_first_or_sota=True, named_comparison=False)["ok"] is False,
        "claim_dup": audit("live_c6", paragraph_ids=(2, 2))["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "CWL_LIVE_GREEN" if ok else "CWL_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
