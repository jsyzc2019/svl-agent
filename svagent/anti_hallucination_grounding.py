""" AHG — Anti-Hallucination Grounding 只读体检探针（RDQA 论文借鉴）。

一手出处（详见 RDQA_DEEP_READ_20261206.md）：
Gao et al. EMNLP 2026, 2026.emnlp-main.1855, §3.3/§3.4 + eval/judge.py 源码：
- §3.3 两阶段评分：Normalized Exact Match 对 curated answer variants，失败
  才走 LLM-as-Judge（Claude Sonnet 4.5）二值语义等价；'judge may itself
  introduce errors, we conduct a human audit ... human label takes precedence'。
- judge.py:84 exact_match 实为双向包含 'nv in p or p in nv'，非严格相等
  ——论文称 'Exact Match' 与源码双向包含口径不一致，如实标注不粉饰。
- §3.4 Anti-hallucination Design：'prefer obscure entities, target first-hand,
  fine-grained values ... embed multiple similar-looking candidate values
  within the same source file as distractors, and reference structural
  coordinates such as specific pages, table cells, or timestamps that cannot
  be approximated from model training memory'。
- §3.2 Verification：'no publicly accessible web page contains the exact answer
  in plain text'。

为什么是新牙（严格去重）：grader_rule_audit_probe.check_fallback/check_rule_disclosed
是规则披露+兜底，truthfulness_boundary_probe 是语义等价盲评，无 nEM 双向包含→
LLM judge→分歧人工优先整链；construct_validity_probe.check_label_confound 判
标签混淆、benchmark_task_validity_probe.check_tripartite_alignment 判三方对齐、
secondary_source_probe 判一手锚，均不判冷门实体+相似干扰值+结构坐标题设先验。
全仓无此两链判据。

纪律：纯只读声明自洽，不承诺真有 LLM judge/评测在跑（存在≠有效性
KB-META01/KB-RSI07）。受控枚举 mode+真 bool，字面串/整数伪装→AHG.INVALID_INPUT；
中文锚点集中 _A；blocked_at 短路；六字段固定；flag AHG_PROBE_SCORED 不自封
GREEN；不注册 _LAZY、用 live_shots，盲区不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"two_stage", "exact", "judge", "distractor",
                   "coordinate", "obscure", "strict_only", "self_final"})

_A = {
    "invalid": "AHG.INVALID_INPUT",
    "stage_skip": "AHG.STAGE_SKIP",
    "match_narrow": "AHG.MATCH_NARROW",
    "judge_self_final": "AHG.JUDGE_SELF_FINAL",
    "distractor_missing": "AHG.DISTRACTOR_MISSING",
    "coordinate_missing": "AHG.COORDINATE_MISSING",
    "obscure_missing": "AHG.OBSCURE_MISSING",
    "ok": "AHG.OK",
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
    return {"subject": subject, "ahg_code": code, **_boundary_fields()}


def check_two_stage(subject, *, mode: str = "two_stage",
                    exact_match_done: bool = True,
                    judge_called: bool = False) -> dict:
    """先 nEM 失败才 judge；跳过 exact 直接 judge 拦截。"""
    if mode not in _MODE or _bad_bool(exact_match_done, judge_called):
        return _mk(subject, _A["invalid"])
    if judge_called and not exact_match_done:
        return _mk(subject, _A["stage_skip"])
    if mode == "judge":
        return _mk(subject, _A["stage_skip"])
    return _mk(subject, _A["ok"])


def check_bidirectional_match(subject, *, mode: str = "two_stage",
                              bidirectional_containment: bool = True,
                              strict_equality_only: bool = False) -> dict:
    """exact_match 为 nv in p or p in nv 双向包含；仅严格相等口径收窄拦截。"""
    if mode not in _MODE or _bad_bool(bidirectional_containment, strict_equality_only):
        return _mk(subject, _A["invalid"])
    if strict_equality_only or not bidirectional_containment:
        return _mk(subject, _A["match_narrow"])
    if mode == "strict_only":
        return _mk(subject, _A["match_narrow"])
    return _mk(subject, _A["ok"])


def check_judge_human_precedence(subject, *, mode: str = "two_stage",
                                 human_audit_done: bool = True,
                                 judge_self_final_claimed: bool = False) -> dict:
    """judge 须人工审计+分歧人工优先；judge 二值自封终局拦截。"""
    if mode not in _MODE or _bad_bool(human_audit_done, judge_self_final_claimed):
        return _mk(subject, _A["invalid"])
    if judge_self_final_claimed or not human_audit_done:
        return _mk(subject, _A["judge_self_final"])
    if mode == "self_final":
        return _mk(subject, _A["judge_self_final"])
    return _mk(subject, _A["ok"])


def check_distractor_design(subject, *, mode: str = "two_stage",
                            similar_distractors_embedded: bool = True) -> dict:
    """同源文件内嵌多个相似候选值作 distractor；无干扰值拦截。"""
    if mode not in _MODE or _bad_bool(similar_distractors_embedded):
        return _mk(subject, _A["invalid"])
    if not similar_distractors_embedded:
        return _mk(subject, _A["distractor_missing"])
    if mode == "distractor":
        return _mk(subject, _A["distractor_missing"])
    return _mk(subject, _A["ok"])


def check_structural_coordinates(subject, *, mode: str = "two_stage",
                                 structural_coordinate_anchored: bool = True) -> dict:
    """用页码/表格cell/timestamp 结构坐标锚定；仅自然语言描述拦截。"""
    if mode not in _MODE or _bad_bool(structural_coordinate_anchored):
        return _mk(subject, _A["invalid"])
    if not structural_coordinate_anchored:
        return _mk(subject, _A["coordinate_missing"])
    if mode == "coordinate":
        return _mk(subject, _A["coordinate_missing"])
    return _mk(subject, _A["ok"])


def check_obscure_entity(subject, *, mode: str = "two_stage",
                         obscure_firsthand_target: bool = True) -> dict:
    """优先冷门实体/一手细粒度值；选知名可记忆目标拦截。"""
    if mode not in _MODE or _bad_bool(obscure_firsthand_target):
        return _mk(subject, _A["invalid"])
    if not obscure_firsthand_target:
        return _mk(subject, _A["obscure_missing"])
    if mode == "obscure":
        return _mk(subject, _A["obscure_missing"])
    return _mk(subject, _A["ok"])


def audit(subject, *, mode: str = "two_stage",
          exact_match_done: bool = True, judge_called: bool = False,
          bidirectional_containment: bool = True, strict_equality_only: bool = False,
          human_audit_done: bool = True, judge_self_final_claimed: bool = False,
          similar_distractors_embedded: bool = True,
          structural_coordinate_anchored: bool = True,
          obscure_firsthand_target: bool = True) -> dict:
    """六判据全过才 ok=True；blocked_at 短路。"""
    steps = [
        check_two_stage(subject, mode=mode, exact_match_done=exact_match_done,
                        judge_called=judge_called),
        check_bidirectional_match(subject, mode=mode,
            bidirectional_containment=bidirectional_containment,
            strict_equality_only=strict_equality_only),
        check_judge_human_precedence(subject, mode=mode,
            human_audit_done=human_audit_done,
            judge_self_final_claimed=judge_self_final_claimed),
        check_distractor_design(subject, mode=mode,
            similar_distractors_embedded=similar_distractors_embedded),
        check_structural_coordinates(subject, mode=mode,
            structural_coordinate_anchored=structural_coordinate_anchored),
        check_obscure_entity(subject, mode=mode,
            obscure_firsthand_target=obscure_firsthand_target),
    ]
    for s in steps:
        if s["ahg_code"] != _A["ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["ahg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_skip": check_two_stage("c1", exact_match_done=False, judge_called=True)["ahg_code"] == _A["stage_skip"],
        "C1_mode_judge": check_two_stage("c1b", mode="judge")["ahg_code"] == _A["stage_skip"],
        "C1_clean": check_two_stage("c1c")["ahg_code"] == _A["ok"],
        "C2_strict": check_bidirectional_match("c2", strict_equality_only=True)["ahg_code"] == _A["match_narrow"],
        "C2_no_bidir": check_bidirectional_match("c2b", bidirectional_containment=False)["ahg_code"] == _A["match_narrow"],
        "C2_clean": check_bidirectional_match("c2c")["ahg_code"] == _A["ok"],
        "C3_self_final": check_judge_human_precedence("c3", judge_self_final_claimed=True)["ahg_code"] == _A["judge_self_final"],
        "C3_no_audit": check_judge_human_precedence("c3b", human_audit_done=False)["ahg_code"] == _A["judge_self_final"],
        "C3_clean": check_judge_human_precedence("c3c")["ahg_code"] == _A["ok"],
        "C4_no_distractor": check_distractor_design("c4", similar_distractors_embedded=False)["ahg_code"] == _A["distractor_missing"],
        "C4_clean": check_distractor_design("c4b")["ahg_code"] == _A["ok"],
        "C5_no_coord": check_structural_coordinates("c5", structural_coordinate_anchored=False)["ahg_code"] == _A["coordinate_missing"],
        "C5_clean": check_structural_coordinates("c5b")["ahg_code"] == _A["ok"],
        "C6_no_obscure": check_obscure_entity("c6", obscure_firsthand_target=False)["ahg_code"] == _A["obscure_missing"],
        "C6_clean": check_obscure_entity("c6b")["ahg_code"] == _A["ok"],
        "enum_guard": check_two_stage("c7", mode="maybe")["ahg_code"] == _A["invalid"],
        "bool_guard": check_distractor_design("c8", similar_distractors_embedded="yes")["ahg_code"] == _A["invalid"],
        "audit_skip": audit("c9", exact_match_done=False, judge_called=True)["ok"] is False,
        "audit_strict": audit("c10", strict_equality_only=True)["ok"] is False,
        "audit_self": audit("c11", judge_self_final_claimed=True)["ok"] is False,
        "audit_distractor": audit("c12", similar_distractors_embedded=False)["ok"] is False,
        "audit_clean": audit("c13")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "AHG_PROBE_SCORED" if ok else "AHG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "stage_skip": audit("live_c1", exact_match_done=False, judge_called=True)["ok"] is False,
        "match_narrow": audit("live_c2", strict_equality_only=True)["ok"] is False,
        "judge_self": audit("live_c3", judge_self_final_claimed=True)["ok"] is False,
        "distractor": audit("live_c4", similar_distractors_embedded=False)["ok"] is False,
        "coordinate": audit("live_c5", structural_coordinate_anchored=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "AHG_LIVE_GREEN" if ok else "AHG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
