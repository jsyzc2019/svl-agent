"""双向统计护栏体检探针（BCG）—— 只读，不进判定/不注册_LAZY/不读key/不发网络/不写外部。

来源（2026-12-04 精研并借鉴 github.com/gulucaptain/Best-Paper-Writing-Skill v1.2；
整包 SHA256 17accc57…，一手见 BEST_PAPER_WRITING_SKILL_DEEP_READ_20261204.md）：
scripts/check_draft.py::corpus_checks + references/corpus/corpus_stats.json：
  · 语料是 55 篇获奖论文的描述性分布，not causes of awards——「use them as ranges,
    not targets」；每个指标有 floor(p10) 与 ceiling(p90) 两侧；
  · ceiling 侧：numbers/connectors/colon/antithesis/short-sent/participle-tail/hedge/
    booster 超 p90 → WARN（AI 腔调，超出 90% 获奖论文）；
  · floor 侧：mean sentence length < p10 → WARN（merge bare-fact sentences，短句坍缩）；
    connectors < p10 → NOTE（aim near median，not zero）；self_praise_count 低于 p10 →
    NOTE（promote 不足，欠声明）；short_run ≥ 3 → WARN（连续短句）；
  · 三级 ERROR(必改)/WARN(超 90% 区间或 AI 习惯,改或论证)/NOTE(信息)；
  · 「A memorable draft that is slightly off the corpus statistics beats a statistically
    average one」——护栏是双向带，不是单点目标，纠偏不得抹掉记忆点。

本仓去重（全仓 grep 一手核验，见深读报告）：
  instrument_calibration_probe 管测量工具自身校准（已知构造对照+共享原因分离）；
  monitor_calibration_probe 管判决≠解释、确定性检查；两者都是「工具准不准」，不判
  「一个值是否同时越过 p90 上限与 p10 下限」的区间双侧护栏。全仓 grep floor+ceiling/
  overshoot/双向护栏/短句坍缩零命中。本探针只编译「统计护栏必须双向 + 纠偏不过冲」。

纪律：纯只读；受控枚举 + 真 bool + 真数值，字面串/整数伪装一律 BCG.INVALID_INPUT；
短路返回；中文锚点集中 _A；六字段边界固定；flag BCG_SCORED 不自封 GREEN；
selfcheck 可证伪；无 live_regression；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM_TIER = frozenset({"error", "warn", "note"})

_A = {
    "invalid": ("BCG.INVALID_INPUT", "入参非受控枚举/真bool/真数值——字面串或整数伪装一律flag,不体检"),
    # B1 ceiling 侧
    "under_ceiling": ("BCG.UNDER_CEILING", "指标未超 p90 上限——无 AI 腔调越界"),
    "above_ceiling": ("BCG.ABOVE_CEILING", "指标超 p90 上限——90%获奖论文之内的越界,AI 腔调"),
    # B2 floor 侧（本仓缺项：只防上限不够）
    "above_floor": ("BCG.ABOVE_FLOOR", "指标未低于 p10 下限——无短句坍缩/欠声明"),
    "below_floor": ("BCG.BELOW_FLOOR", "指标低于 p10 下限——短句坍缩/连接词趋零/promote 不足,对称有害"),
    # B3 双侧护栏完整性
    "both_bounds": ("BCG.BOTH_BOUNDS", "护栏同时设了 floor 与 ceiling——双向带完整"),
    "one_sided": ("BCG.ONE_SIDED", "护栏只设一侧——单向护栏漏掉另一侧的对称失败"),
    # B4 百分位单调
    "percentiles_valid": ("BCG.PERCENTILES_VALID", "p10<=p50<=p90 单调——护栏区间合法"),
    "percentiles_inverted": ("BCG.PERCENTILES_INVERTED", "p10/p50/p90 非单调——护栏区间自相矛盾"),
    # B5 分级
    "tier_assigned": ("BCG.TIER_ASSIGNED", "越界按 error/warn/note 分级——必改/改或论证/信息"),
    "tier_missing": ("BCG.TIER_MISSING", "越界无分级——不可区分必改与信息"),
    # B6 纠偏不过冲
    "no_over_correction": ("BCG.NO_OVER_CORRECTION", "纠 WARN 时保留记忆点/短句支点——统计平均不优于记忆稿"),
    "over_correction": ("BCG.OVER_CORRECTION", "为消 WARN 抹掉短句支点/记忆点——纠偏过冲,统计平均化"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _is_num(v) -> bool:
    return type(v) in (int, float) and not isinstance(v, bool)


def _mk(subject, key):
    code, msg = _A[key]
    return {"subject": subject, "bcg_code": code, "bcg_message": msg}


def check_ceiling(subject, *, value=0.0, p90=1.0) -> dict:
    """B1：指标不得超过 p90 上限。"""
    if not _is_num(value) or not _is_num(p90):
        return _mk(subject, "invalid")
    return _mk(subject, "above_ceiling" if value > p90 else "under_ceiling")


def check_floor(subject, *, value=0.0, p10=0.0) -> dict:
    """B2：指标不得低于 p10 下限（对称失败：短句坍缩/连接词趋零/promote 不足）。"""
    if not _is_num(value) or not _is_num(p10):
        return _mk(subject, "invalid")
    return _mk(subject, "below_floor" if value < p10 else "above_floor")


def check_both_bounds(subject, *, has_floor=True, has_ceiling=True) -> dict:
    """B3：护栏必须同时设 floor 与 ceiling。"""
    if _bad_bool(has_floor, has_ceiling):
        return _mk(subject, "invalid")
    return _mk(subject, "both_bounds" if (has_floor and has_ceiling) else "one_sided")


def check_percentiles(subject, *, p10=0.0, p50=0.5, p90=1.0) -> dict:
    """B4：p10<=p50<=p90 单调。"""
    if not (_is_num(p10) and _is_num(p50) and _is_num(p90)):
        return _mk(subject, "invalid")
    return _mk(subject, "percentiles_valid" if p10 <= p50 <= p90 else "percentiles_inverted")


def check_tier(subject, *, tier="warn") -> dict:
    """B5：越界必须分级。"""
    if tier not in _ENUM_TIER:
        return _mk(subject, "invalid")
    return _mk(subject, "tier_assigned")


def check_no_over_correction(subject, *, fixed_warn=True,
                             kept_pivot_sentence=True, kept_memorable_handle=True) -> dict:
    """B6：纠 WARN 时保留短句支点/记忆点，不得统计平均化。"""
    if _bad_bool(fixed_warn, kept_pivot_sentence, kept_memorable_handle):
        return _mk(subject, "invalid")
    if fixed_warn and not (kept_pivot_sentence and kept_memorable_handle):
        return _mk(subject, "over_correction")
    return _mk(subject, "no_over_correction")


_GOOD = frozenset({
    "BCG.UNDER_CEILING", "BCG.ABOVE_FLOOR", "BCG.BOTH_BOUNDS",
    "BCG.PERCENTILES_VALID", "BCG.TIER_ASSIGNED", "BCG.NO_OVER_CORRECTION",
})


def audit(subject, *, value=0.5, p10=0.0, p50=0.5, p90=1.0,
          has_floor=True, has_ceiling=True, tier="warn", fixed_warn=True,
          kept_pivot_sentence=True, kept_memorable_handle=True) -> dict:
    checks = {
        "B1_ceiling": check_ceiling(subject, value=value, p90=p90),
        "B2_floor": check_floor(subject, value=value, p10=p10),
        "B3_both": check_both_bounds(subject, has_floor=has_floor, has_ceiling=has_ceiling),
        "B4_pcts": check_percentiles(subject, p10=p10, p50=p50, p90=p90),
        "B5_tier": check_tier(subject, tier=tier),
        "B6_nocorr": check_no_over_correction(subject, fixed_warn=fixed_warn,
                                              kept_pivot_sentence=kept_pivot_sentence,
                                              kept_memorable_handle=kept_memorable_handle),
    }
    invalid = any(v["bcg_code"] == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v["bcg_code"] not in _GOOD and v["bcg_code"] != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "BCG_SCORED", "ok": ok, "gaps": gaps,
        "checks": checks, **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "B1_ceiling_detected": check_ceiling("b1", value=2.0, p90=1.0)["bcg_code"] == "BCG.ABOVE_CEILING",
        "B1_clean": check_ceiling("b1c")["bcg_code"] == "BCG.UNDER_CEILING",
        "B2_floor_detected": check_floor("b2", value=-1.0, p10=0.0)["bcg_code"] == "BCG.BELOW_FLOOR",
        "B2_clean": check_floor("b2c")["bcg_code"] == "BCG.ABOVE_FLOOR",
        "B3_one_sided_detected": check_both_bounds("b3", has_ceiling=False)["bcg_code"] == "BCG.ONE_SIDED",
        "B3_clean": check_both_bounds("b3c")["bcg_code"] == "BCG.BOTH_BOUNDS",
        "B4_inverted_detected": check_percentiles("b4", p10=0.9, p50=0.5, p90=0.1)["bcg_code"] == "BCG.PERCENTILES_INVERTED",
        "B4_clean": check_percentiles("b4c")["bcg_code"] == "BCG.PERCENTILES_VALID",
        "B5_tier_missing_detected": check_tier("b5", tier="critical")["bcg_code"] == "BCG.INVALID_INPUT",
        "B5_clean": check_tier("b5c", tier="error")["bcg_code"] == "BCG.TIER_ASSIGNED",
        "B6_overcorr_detected": check_no_over_correction("b6", kept_pivot_sentence=False)["bcg_code"] == "BCG.OVER_CORRECTION",
        "B6_clean": check_no_over_correction("b6c")["bcg_code"] == "BCG.NO_OVER_CORRECTION",
        "num_guard": check_ceiling("bn", value="2.0")["bcg_code"] == "BCG.INVALID_INPUT",
        "bool_guard": check_both_bounds("bb", has_floor=1)["bcg_code"] == "BCG.INVALID_INPUT",
        "bool_value_guard": check_ceiling("bv", value=True)["bcg_code"] == "BCG.INVALID_INPUT",
        "audit_gap_detected": audit("bg", value=2.0, p10=0.0, p90=1.0, has_floor=False,
                                     tier="critical", kept_pivot_sentence=False)["ok"] is False,
        "audit_clean": audit("bc")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "BCG_PROBE_SCORED" if ok else "BCG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


def live_shots() -> dict:
    """现场回归：清理 green，六类注入各被对应检查检出。"""
    clean = audit("live_clean")["ok"] is True
    shots = {
        "above_ceiling": audit("live_b1", value=5.0)["ok"] is False,
        "below_floor": audit("live_b2", value=-5.0)["ok"] is False,
        "one_sided": audit("live_b3", has_floor=False)["ok"] is False,
        "inverted": audit("live_b4", p10=0.9, p50=0.5, p90=0.1)["ok"] is False,
        "tier_invalid": audit("live_b5", tier="blocker")["ok"] is False,
        "over_correction": audit("live_b6", kept_memorable_handle=False)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "BCG_LIVE_GREEN" if ok else "BCG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
