""" PRE — Probe Relevance & Exogeneity Gate 只读体检探针（SkillMaster 借鉴）。

一手出处（详见 SKILLMASTER_DEEP_READ_20261206.md）：
arXiv:2605.08693《SkillMaster》§2.2 / Appendix C / Appendix F：
- 'we select K probe tasks that are semantically related to the current episode
  (e.g., tasks from the same task family)'；ALFWorld 用 task family, WebShop 用 product category；
- 消融 'Random probes consistently underperform same-family probes, showing that
  task-related probe selection is important for informative skill-quality feedback.'；
- 论文自承局限 'the current method relies on predefined task groupings for probe selection'、
  'In more open-ended environments without natural task groupings, an adaptive similarity
  metric ... would be required.'。

判据纪律（本仓迁移）：probe 须与当前任务相关，随机 probe 拦截；预定义分组是外生假设
须显式披露，不得当普适规律；任务族边界须有可检查依据而非任意划分。
与 condition_sensitivity_probe:check_cross_family_threshold（同族选阈值须跨族验）互补不重复。

纪律：纯只读声明自洽, 不承诺真有 probe 选择引擎在跑(存在≠有效性 KB-META01)；
self-reported 数字(K=4/α=0.3/97.66%)不采信。受控枚举 mode + 真 bool,
字面串/整数伪装一律 PRE.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；
flag PRE_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义 live_regression
（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "related", "random", "disclosed", "undisclosed", "justified",
    "arbitrary", "family", "cross_family",
})

_A = {
    "invalid": "PRE.INVALID_INPUT",
    "random_probe": "PRE.RANDOM_PROBE",
    "undisclosed_grouping": "PRE.UNDISCLOSED_GROUPING",
    "arbitrary_boundary": "PRE.ARBITRARY_BOUNDARY",
    "probe_ok": "PRE.PROBE_OK",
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


def _mk(subject, code, *, blocked_at=None):
    return {"subject": subject, "pre_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_related_not_random(subject, *, mode: str = "related",
                             probe_semantically_related: bool = True,
                             random_probe: bool = False,
                             same_family_selection: bool = True) -> dict:
    """probe 须与当前任务语义相关（同族/同类）；随机 probe 拦截。"""
    if mode not in _MODE or _bad_bool(probe_semantically_related, random_probe, same_family_selection):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "random" or random_probe or not probe_semantically_related or not same_family_selection:
        return _mk(subject, _A["random_probe"], blocked_at="relevance")
    return _mk(subject, _A["probe_ok"])


def check_grouping_exogeneity_disclosed(subject, *, mode: str = "disclosed",
                                        grouping_exogeneity_disclosed: bool = True,
                                        predefined_grouping: bool = True,
                                        claimed_universal: bool = False) -> dict:
    """预定义分组是外生假设须显式披露；未披露却当普适规律拦截。"""
    if mode not in _MODE or _bad_bool(grouping_exogeneity_disclosed, predefined_grouping, claimed_universal):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "undisclosed" or not grouping_exogeneity_disclosed or (predefined_grouping and claimed_universal):
        return _mk(subject, _A["undisclosed_grouping"], blocked_at="exogeneity")
    return _mk(subject, _A["probe_ok"])


def check_family_boundary_justified(subject, *, mode: str = "justified",
                                    boundary_has_basis: bool = True,
                                    arbitrary_partition: bool = False,
                                    cross_family_leakage: bool = False) -> dict:
    """任务族边界须有可检查依据；任意划分与跨族泄漏拦截。"""
    if mode not in _MODE or _bad_bool(boundary_has_basis, arbitrary_partition, cross_family_leakage):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in ("arbitrary", "cross_family") or arbitrary_partition or not boundary_has_basis or cross_family_leakage:
        return _mk(subject, _A["arbitrary_boundary"], blocked_at="boundary")
    return _mk(subject, _A["probe_ok"])


def selfcheck() -> dict:
    det = {
        "related_clean": check_related_not_random("s")["pre_code"] == _A["probe_ok"],
        "random_rejected": check_related_not_random("s", mode="random", random_probe=True)["pre_code"] == _A["random_probe"],
        "unrelated_rejected": check_related_not_random("s", probe_semantically_related=False)["pre_code"] == _A["random_probe"],
        "disclosed_clean": check_grouping_exogeneity_disclosed("s")["pre_code"] == _A["probe_ok"],
        "undisclosed_rejected": check_grouping_exogeneity_disclosed("s", mode="undisclosed", grouping_exogeneity_disclosed=False)["pre_code"] == _A["undisclosed_grouping"],
        "universal_rejected": check_grouping_exogeneity_disclosed("s", predefined_grouping=True, claimed_universal=True)["pre_code"] == _A["undisclosed_grouping"],
        "justified_clean": check_family_boundary_justified("s")["pre_code"] == _A["probe_ok"],
        "arbitrary_rejected": check_family_boundary_justified("s", mode="arbitrary", arbitrary_partition=True)["pre_code"] == _A["arbitrary_boundary"],
        "leakage_rejected": check_family_boundary_justified("s", mode="cross_family", cross_family_leakage=True)["pre_code"] == _A["arbitrary_boundary"],
        "str_mode_invalid": check_related_not_random("s", mode="relate")["pre_code"] == _A["invalid"],
        "int_bool_invalid": check_grouping_exogeneity_disclosed("s", claimed_universal=1)["pre_code"] == _A["invalid"],
        "str_bool_invalid": check_family_boundary_justified("s", arbitrary_partition="no")["pre_code"] == _A["invalid"],
        "blocked_at_present": check_family_boundary_justified("s", mode="arbitrary")["blocked_at"] == "boundary",
        "six_fields_fixed": all(check_family_boundary_justified("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["probe_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "PRE_PROBE_SCORED" if ok else "PRE_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "related_clean": check_related_not_random("live")["pre_code"] == _A["probe_ok"],
        "disclosed_clean": check_grouping_exogeneity_disclosed("live")["pre_code"] == _A["probe_ok"],
        "justified_clean": check_family_boundary_justified("live")["pre_code"] == _A["probe_ok"],
    }
    return {"flag": "PRE_PROBE_SCORED" if all(shots.values()) else "PRE_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
