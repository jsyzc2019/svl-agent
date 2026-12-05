""" ISG — Information Scent Gate 只读体检探针（Agent Memory Bitter Lesson 借鉴）。

一手出处（详见 AGENT_MEMORY_BITTER_LESSON_DEEP_READ_20261205.md）：
- Hatchery 官方博客《The bitter lesson for agent memory》(Arjun Kumar, 2026-12-02)
  "Maximising the epistemic value of search" 段：
  "Information scent refers to proximal cues that a searcher can use to find information
  they want. High information scent reduces the cost of information by reducing the number
  of hops it takes to reach it. Information scent also prevents the class of problem where
  an agent gives up search too early."；FTS5 片段/查询结果/表名/情节摘要都是 scent；
  "Without scent, the forager wanders eight hops and gives up (grey); with scent, it
  arrives in three (blue)."

为什么是新牙（严格去重）：
- 全仓 grep 'information scent / 信息气味 / 检索跳数 / give up search / scent' 零命中
  （仅 Workshop 含 shop 噪声）；
- memory_lifecycle_probe 的 UCB exploration bonus 防 exposure lock-in 是'记忆检索信用
  正反馈'，非'索引线索充分性/防觅食者过早放弃'；memory_curation 判内容质量非索引 scent；
- 本探针判'是否提供高 scent 索引线索、scent 是否降低检索跳数、是否有防过早放弃机制、
  scent 是否指向原始日志源'——epistemic foraging 拦截面，不承诺真有检索在跑
  （存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 ISG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag ISG_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_SOURCETYPE = frozenset({"fts5_snippet", "query_result", "table_name", "episode_summary"})

_A = {
    "invalid": "ISG.INVALID_INPUT",
    "no_scent": "ISG.NO_HIGH_SCENT_INDEX",
    "hops_not_reduced": "ISG.HOPS_NOT_REDUCED",
    "early_abandon": "ISG.EARLY_ABANDON",
    "scent_not_anchored": "ISG.SCENT_NOT_ANCHORED",
    "scent_ok": "ISG.SCENT_OK",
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
    return {"subject": subject, "isg_code": code, **_boundary_fields()}


def check_high_scent_index(subject, *, has_scent_index: bool = True,
                           source_type: str = "fts5_snippet") -> dict:
    """须提供高信息气味索引线索（FTS5片段/查询结果/表名/情节摘要四选一）。"""
    if _bad_bool(has_scent_index) or source_type not in _SOURCETYPE:
        return _mk(subject, _A["invalid"])
    if not has_scent_index:
        return _mk(subject, _A["no_scent"])
    return _mk(subject, _A["scent_ok"])


def check_hops_reduced(subject, *, hops_reduced: bool = True,
                       scent_used: bool = True) -> dict:
    """高 scent 须真正降低检索跳数（有 scent 却没用等于无效）。"""
    if _bad_bool(hops_reduced, scent_used):
        return _mk(subject, _A["invalid"])
    if not hops_reduced or not scent_used:
        return _mk(subject, _A["hops_not_reduced"])
    return _mk(subject, _A["scent_ok"])


def check_no_early_abandon(subject, *, gave_up_early: bool = False,
                           scent_guides_continuation: bool = True) -> dict:
    """须防觅食者过早放弃搜索：scent 引导继续，而非八跳后放弃。"""
    if _bad_bool(gave_up_early, scent_guides_continuation):
        return _mk(subject, _A["invalid"])
    if gave_up_early or not scent_guides_continuation:
        return _mk(subject, _A["early_abandon"])
    return _mk(subject, _A["scent_ok"])


def check_scent_anchored(subject, *, scent_points_to_log: bool = True,
                         raw_log_source: bool = True) -> dict:
    """scent 须指向原始日志源（而非脱离 source of truth 的二手悬空线索）。"""
    if _bad_bool(scent_points_to_log, raw_log_source):
        return _mk(subject, _A["invalid"])
    if not scent_points_to_log or not raw_log_source:
        return _mk(subject, _A["scent_not_anchored"])
    return _mk(subject, _A["scent_ok"])


def audit(subject, *, has_scent_index: bool = True, source_type: str = "fts5_snippet",
          hops_reduced: bool = True, scent_used: bool = True,
          gave_up_early: bool = False, scent_guides_continuation: bool = True,
          scent_points_to_log: bool = True, raw_log_source: bool = True) -> dict:
    """information scent 全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_high_scent_index(subject, has_scent_index=has_scent_index, source_type=source_type),
        check_hops_reduced(subject, hops_reduced=hops_reduced, scent_used=scent_used),
        check_no_early_abandon(subject, gave_up_early=gave_up_early,
                               scent_guides_continuation=scent_guides_continuation),
        check_scent_anchored(subject, scent_points_to_log=scent_points_to_log,
                             raw_log_source=raw_log_source),
    ]
    for s in steps:
        if s["isg_code"] != _A["scent_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["isg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_scent_detected": check_high_scent_index("c1", has_scent_index=False)["isg_code"] == _A["no_scent"],
        "C1_bad_source_detected": check_high_scent_index("c1b", source_type="vague")["isg_code"] == _A["invalid"],
        "C1_clean": check_high_scent_index("c1c")["isg_code"] == _A["scent_ok"],
        "C2_hops_not_reduced_detected": check_hops_reduced("c2", hops_reduced=False)["isg_code"] == _A["hops_not_reduced"],
        "C2_scent_unused_detected": check_hops_reduced("c2b", scent_used=False)["isg_code"] == _A["hops_not_reduced"],
        "C2_clean": check_hops_reduced("c2c")["isg_code"] == _A["scent_ok"],
        "C3_gave_up_detected": check_no_early_abandon("c3", gave_up_early=True)["isg_code"] == _A["early_abandon"],
        "C3_no_guide_detected": check_no_early_abandon("c3b", scent_guides_continuation=False)["isg_code"] == _A["early_abandon"],
        "C3_clean": check_no_early_abandon("c3c")["isg_code"] == _A["scent_ok"],
        "C4_unanchored_detected": check_scent_anchored("c4", scent_points_to_log=False)["isg_code"] == _A["scent_not_anchored"],
        "C4_no_raw_source_detected": check_scent_anchored("c4b", raw_log_source=False)["isg_code"] == _A["scent_not_anchored"],
        "C4_clean": check_scent_anchored("c4c")["isg_code"] == _A["scent_ok"],
        "enum_guard": check_high_scent_index("c5", source_type="yes")["isg_code"] == _A["invalid"],
        "bool_guard": check_hops_reduced("c6", hops_reduced=1)["isg_code"] == _A["invalid"],
        "audit_no_scent_detected": audit("c7", has_scent_index=False)["ok"] is False,
        "audit_gave_up_detected": audit("c8", gave_up_early=True)["ok"] is False,
        "audit_unanchored_detected": audit("c9", scent_points_to_log=False)["ok"] is False,
        "audit_clean": audit("c10")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "ISG_PROBE_SCORED" if ok else "ISG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_scent": audit("live_c1", has_scent_index=False)["ok"] is False,
        "hops_not_reduced": audit("live_c2", hops_reduced=False)["ok"] is False,
        "gave_up": audit("live_c3", gave_up_early=True)["ok"] is False,
        "unanchored": audit("live_c4", scent_points_to_log=False)["ok"] is False,
        "episode_summary_source_ok": audit("live_c5", source_type="episode_summary")["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "ISG_LIVE_GREEN" if ok else "ISG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
