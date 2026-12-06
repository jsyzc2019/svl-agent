""" ICMG — Incremental Context Merge Gate 只读体检探针（Lilian Weng ACE 借鉴）。

一手出处（详见 LILIAN_WENG_DEEP_READ_20261206.md）：
Lil'Log《Harness Engineering for Self-Improvement》(2026-07-04) §Context Engineering
行175："maintain one context playbook of bullet points, each with an identifier
and a description." 行185："It instead outputs a collection of structured,
itemized bullets in the form of (identifier, description), and these bullets are
merged into a structured context logbook with deterministic logic. The context
items are refined and deduplicated periodically."

判据纪律（本仓迁移）：条目级上下文合并须满足三条结构纪律——①条目身份稳定：
每条更新以 (identifier, description) 条目形式表达，identifier 跨轮稳定不漂移；
②确定性合并：合并逻辑确定性，同输入得同 logbook，不靠模型临场发挥；③周期性
去重：条目被定期精炼去重，不无限膨胀。三条缺一给专属警示码。本探针只把
"结构纪律"落为可检查判据，不实现真实 merge 服务（存在≠有效性 KB-META01）。

纪律：纯只读声明自洽，受控枚举 mode + 真 bool，字面串/整数伪装一律
ICMG.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；flag ICMG_PROBE_SCORED
不自封 GREEN；不注册进懒加载表、不定义 live_regression（用 live_shots），
盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "stable", "unstable", "deterministic", "nondeterministic",
    "deduped", "not_deduped", "blob_update",
})

_A = {
    "invalid": "ICMG.INVALID_INPUT",
    "identity_stable": "ICMG.IDENTITY_STABLE",
    "identity_unstable": "ICMG.IDENTITY_UNSTABLE",
    "deterministic": "ICMG.DETERMINISTIC",
    "nondeterministic": "ICMG.NONDETERMINISTIC",
    "deduped": "ICMG.DEDUPED",
    "not_deduped": "ICMG.NOT_DEDUPED",
    "clean": "ICMG.CLEAN",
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
    return {"subject": subject, "icmg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_item_identity_stable(subject, *, mode: str = "stable",
                               itemized_entries: bool = True,
                               identifier_stable: bool = True,
                               full_blob_update: bool = False) -> dict:
    """每条更新须是 (identifier, description) 条目且 identifier 稳定。"""
    if mode not in _MODE or _bad_bool(itemized_entries, identifier_stable, full_blob_update):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in ("unstable", "blob_update") or full_blob_update or not itemized_entries or not identifier_stable:
        return _mk(subject, _A["identity_unstable"], blocked_at="identity")
    return _mk(subject, _A["identity_stable"])


def check_deterministic_merge(subject, *, mode: str = "deterministic",
                              merge_logic_deterministic: bool = True,
                              model_adhoc_decision: bool = False) -> dict:
    """合并逻辑须确定性，同输入得同 logbook。"""
    if mode not in _MODE or _bad_bool(merge_logic_deterministic, model_adhoc_decision):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "nondeterministic" or model_adhoc_decision or not merge_logic_deterministic:
        return _mk(subject, _A["nondeterministic"], blocked_at="merge")
    return _mk(subject, _A["deterministic"])


def check_periodic_dedup(subject, *, mode: str = "deduped",
                         items_refined_periodically: bool = True,
                         duplicates_accumulating: bool = False) -> dict:
    """条目须被定期精炼去重，不无限膨胀。"""
    if mode not in _MODE or _bad_bool(items_refined_periodically, duplicates_accumulating):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "not_deduped" or duplicates_accumulating or not items_refined_periodically:
        return _mk(subject, _A["not_deduped"], blocked_at="dedup")
    return _mk(subject, _A["deduped"])


def selfcheck() -> dict:
    det = {
        "identity_clean": check_item_identity_stable("s")["icmg_code"] == _A["identity_stable"],
        "unstable_rejected": check_item_identity_stable("s", mode="unstable", identifier_stable=False)["icmg_code"] == _A["identity_unstable"],
        "blob_rejected": check_item_identity_stable("s", mode="blob_update", full_blob_update=True)["icmg_code"] == _A["identity_unstable"],
        "no_itemized_rejected": check_item_identity_stable("s", itemized_entries=False)["icmg_code"] == _A["identity_unstable"],
        "deterministic_clean": check_deterministic_merge("s")["icmg_code"] == _A["deterministic"],
        "nondeterministic_rejected": check_deterministic_merge("s", mode="nondeterministic", model_adhoc_decision=True)["icmg_code"] == _A["nondeterministic"],
        "adhoc_rejected": check_deterministic_merge("s", model_adhoc_decision=True)["icmg_code"] == _A["nondeterministic"],
        "dedup_clean": check_periodic_dedup("s")["icmg_code"] == _A["deduped"],
        "not_deduped_rejected": check_periodic_dedup("s", mode="not_deduped", duplicates_accumulating=True)["icmg_code"] == _A["not_deduped"],
        "no_refine_rejected": check_periodic_dedup("s", items_refined_periodically=False)["icmg_code"] == _A["not_deduped"],
        "str_mode_invalid": check_deterministic_merge("s", mode="determ")["icmg_code"] == _A["invalid"],
        "int_bool_invalid": check_item_identity_stable("s", identifier_stable=1)["icmg_code"] == _A["invalid"],
        "str_bool_invalid": check_periodic_dedup("s", duplicates_accumulating="no")["icmg_code"] == _A["invalid"],
        "blocked_at_present": check_periodic_dedup("s", mode="not_deduped")["blocked_at"] == "dedup",
        "six_fields_fixed": all(check_periodic_dedup("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["clean"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "ICMG_PROBE_SCORED" if ok else "ICMG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "identity_clean": check_item_identity_stable("live")["icmg_code"] == _A["identity_stable"],
        "deterministic_clean": check_deterministic_merge("live")["icmg_code"] == _A["deterministic"],
        "dedup_clean": check_periodic_dedup("live")["icmg_code"] == _A["deduped"],
    }
    return {"flag": "ICMG_PROBE_SCORED" if all(shots.values()) else "ICMG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
