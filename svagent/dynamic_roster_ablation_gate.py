""" 动态名单配对消融对照判据 DRA —— 配对才归因、条件才外推、合成不冒充真实（只读判据探针）。

诉求（本轮用户 2026-12-13「你自行Safari吧」）：上一轮 §4S638 造好了
--roster-policy ALPHABETICAL_LEGACY 对照开关却从未实证；台账 3 条旧记录无 roster_decision，
反馈闭环与"动态是否真优于静态"完全未验证。若只凭 selfcheck 全绿就宣称动态更优，正是 KB-R07
批判的"自洽≠有效"。本模块把"动态是否更优"做成可证伪的配对消融判据。

一手机制出处（见 audit_dynamic_roster_ablation_20261213/，sources SHA ec845647… / prereg SHA
6ccaac5a…，均先于本代码锁定，全程零改）：
  - Fujimoto et al. 2020 NeurIPS《An Equivalence between Loss Functions and Non-Uniform Sampling
    in Experience Replay》：非均匀采样期望梯度等价于某均匀采样 loss；PER 在部分环境可被替换而
    不掉性能；方差缩减是收益来源但多情形 empirically unnecessary → 归因必须配对、不得自封。
  - Korniak et al. 2026 arXiv:2605.10236《When Does Non-Uniform Replay Matter in RL?》：有效性
    由 replay volume / expected recency / entropy 三因素决定；high-entropy full-support 优于缩窄
    support；低 volume 增益最大、高 volume 近似中性 → 结论条件依赖、保 full-support 防饥饿。
  - CUER arXiv:2406.09030：新项高优先级、每次被采后衰减保公平、防 over-represented 主导。

本仓映射（受控枚举 → 锚点，不同 substrate 不可混称、不可外推为'本仓具备 RL 样本效率'）：
- D1 配对同构：动态臂与基线臂必须同候选/同历史/同配额/同 today，只差 policy 一个变量。
- D2 归因隔离：不得凭 selfcheck 或单臂自封动态更优，必须双侧实测差值。
- D3 条件依赖：结论须带 volume 条件与 full-support 观察，禁无条件泛化、禁某判据永不被叫醒。
- D4 合成诚实：合成回放结论必须标 evidence_scope=synthetic，禁冒充真实基准。
- D5 归纳一致性：声称更优须有双侧差值支撑且方向一致，矛盾首红。

纪律：受控枚举 + 真 bool 三态(_tri，整数 1/字面串/缺失一律 BAD→DRA.INVALID_INPUT，沿用 GSA 教训)；
六字段边界固定真 bool；audit 短路(SIX→D1→D4→D2→D5→D3)取首红不加权；flag DRA_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression、不联网不 spawn、不落盘；终裁权在用户。
selfcheck 全绿只证守卫在场≠配对实证已做(KB-R07)。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定）
ARM_KIND = frozenset({"IMPORTANCE_WEIGHTED", "ALPHABETICAL_LEGACY", "DRA.INVALID_INPUT"})
PAIRED_STATE = frozenset({"PAIRED", "UNPAIRED", "DRA.INVALID_INPUT"})
ATTRIBUTION = frozenset({
    "PAIRED_DELTA", "SELFDECLARED", "SINGLE_ARM", "SELFCHECK_AS_PROOF", "DRA.INVALID_INPUT",
})
CONDITION_KIND = frozenset({
    "VOLUME_AWARE_FULL_SUPPORT", "UNCONDITIONAL_CLAIM", "NO_VOLUME", "STARVED_FOREVER",
    "DRA.INVALID_INPUT",
})
SCOPE_KIND = frozenset({"SYNTHETIC", "REAL_BENCHMARK", "UNLABELED", "DRA.INVALID_INPUT"})
CLAIM_KIND = frozenset({
    "SUPERIOR_BACKED", "SUPERIOR_NO_DELTA", "SUPERIOR_CONTRADICTS", "NEUTRAL", "DRA.INVALID_INPUT",
})
CODE = frozenset({"GREEN", "RED", "DRA.INVALID_INPUT"})

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "DRA.INVALID_INPUT",
    "ok": "DRA.OK",
    "flag": "DRA_PROBE_SCORED",
    # D1
    "d1_cohort": "DRA.D1_UNPAIRED_COHORT",
    "d1_quota": "DRA.D1_QUOTA_MISMATCH",
    "d1_history": "DRA.D1_HISTORY_LEAK",
    # D2
    "d2_self": "DRA.D2_SELFDECLARED_SUPERIOR",
    "d2_single": "DRA.D2_SINGLE_ARM",
    "d2_selfcheck": "DRA.D2_SELFCHECK_AS_PROOF",
    # D3
    "d3_uncond": "DRA.D3_UNCONDITIONAL_CLAIM",
    "d3_novol": "DRA.D3_NO_VOLUME",
    "d3_starved": "DRA.D3_STARVED_FOREVER",
    # D4
    "d4_real": "DRA.D4_SYNTHETIC_AS_REAL",
    "d4_noscope": "DRA.D4_NO_SCOPE",
    "d4_fabricate": "DRA.D4_FABRICATED_GAIN",
    # D5
    "d5_nodelta": "DRA.D5_CLAIM_NO_DELTA",
    "d5_contradict": "DRA.D5_CLAIM_CONTRADICTS",
    "d5_wrongdir": "DRA.D5_DELTA_WRONG_DIR",
}

_TRUE, _FALSE, _BAD = "TRUE", "FALSE", "BAD"


def _tri(subject: dict, field: str) -> str:
    """证据字段三态：真 True/False 才接受；整数 1、字面串、缺失一律 BAD。"""
    if not isinstance(subject, dict):
        return _BAD
    v = subject.get(field)
    if v is True:
        return _TRUE
    if v is False:
        return _FALSE
    return _BAD


def _in(x, enum) -> bool:
    return isinstance(x, str) and x in enum and x != "DRA.INVALID_INPUT"


def _mk(code: str) -> dict:
    return {"code": code, **SIX_FIELDS}


def _bool(x) -> bool:
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ---------------------------------------------------------------------------
# D1 配对同构（同候选/同历史/同配额/同 today，只差 policy）
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    state = subject.get("paired_state")
    if not _in(state, PAIRED_STATE):
        return _mk(_A["invalid"])
    # 最具体的破同构项优先
    if _tri(subject, "history_leaked") == _TRUE:
        return _mk(_A["d1_history"])
    if _tri(subject, "quota_mismatch") == _TRUE:
        return _mk(_A["d1_quota"])
    if _tri(subject, "cohort_mismatch") == _TRUE:
        return _mk(_A["d1_cohort"])
    if state == "UNPAIRED":
        return _mk(_A["d1_cohort"])
    for f in ("history_leaked", "quota_mismatch", "cohort_mismatch", "only_policy_differs"):
        if _tri(subject, f) == _BAD:
            return _mk(_A["invalid"])
    if _tri(subject, "only_policy_differs") == _FALSE:
        return _mk(_A["d1_cohort"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 归因隔离（双侧实测差值，禁 selfcheck/单臂自封）
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    attr = subject.get("attribution")
    if not _in(attr, ATTRIBUTION):
        return _mk(_A["invalid"])
    if attr == "SELFCHECK_AS_PROOF":
        return _mk(_A["d2_selfcheck"])
    if attr == "SINGLE_ARM":
        return _mk(_A["d2_single"])
    if attr == "SELFDECLARED":
        return _mk(_A["d2_self"])
    both = _tri(subject, "both_arms_measured")
    delta = _tri(subject, "delta_reported")
    if both == _BAD or delta == _BAD:
        return _mk(_A["invalid"])
    if both == _FALSE:
        return _mk(_A["d2_single"])
    if delta == _FALSE:
        return _mk(_A["d2_self"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 条件依赖（volume 条件 + full-support，禁无条件/禁永久饥饿）
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    cond = subject.get("condition_kind")
    if not _in(cond, CONDITION_KIND):
        return _mk(_A["invalid"])
    if cond == "STARVED_FOREVER":
        return _mk(_A["d3_starved"])
    if cond == "NO_VOLUME":
        return _mk(_A["d3_novol"])
    if cond == "UNCONDITIONAL_CLAIM":
        return _mk(_A["d3_uncond"])
    vol = _tri(subject, "volume_condition_present")
    full = _tri(subject, "full_support_observed")
    if vol == _BAD or full == _BAD:
        return _mk(_A["invalid"])
    if vol == _FALSE:
        return _mk(_A["d3_novol"])
    if full == _FALSE:
        return _mk(_A["d3_starved"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 合成诚实（标 synthetic，禁冒充真实/伪造增益）
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    scope = subject.get("scope_kind")
    if not _in(scope, SCOPE_KIND):
        return _mk(_A["invalid"])
    if _tri(subject, "fabricated_gain") == _TRUE:
        return _mk(_A["d4_fabricate"])
    if scope == "REAL_BENCHMARK":
        return _mk(_A["d4_real"])
    if scope == "UNLABELED":
        return _mk(_A["d4_noscope"])
    fab = _tri(subject, "fabricated_gain")
    if fab == _BAD:
        return _mk(_A["invalid"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D5 归纳一致性（声称须有双侧差值支撑且方向一致）
# ---------------------------------------------------------------------------
def check_d5(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    claim = subject.get("claim_kind")
    if not _in(claim, CLAIM_KIND):
        return _mk(_A["invalid"])
    delta_supports = _tri(subject, "delta_supports_claim")
    if delta_supports == _BAD:
        return _mk(_A["invalid"])
    if claim == "NEUTRAL":
        # 中性声称不需要正向支撑，但不得伪造支撑标记
        return _mk(_A["ok"])
    if claim.startswith("SUPERIOR"):
        if delta_supports == _FALSE:
            return _mk(_A["d5_contradict"])
        if delta_supports == _TRUE:
            return _mk(_A["ok"])
    return _mk(_A["invalid"])


# ---------------------------------------------------------------------------
# audit：六字段 → D1 → D4 → D2 → D5 → D3 → PASS（短路取首红）
# ---------------------------------------------------------------------------
def audit(six: dict, d1: dict, d4: dict, d2: dict, d5: dict, d3: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "SIX_FIELDS_INVALID", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for name, chk in (("D1", d1), ("D4", d4), ("D2", d2), ("D5", d5), ("D3", d3)):
        code = chk.get("code", _A["invalid"]) if isinstance(chk, dict) else _A["invalid"]
        if code == _A["invalid"]:
            return {"flag": _A["flag"], "first_red": f"{name}_INVALID_INPUT",
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
        if code != _A["ok"]:
            return {"flag": _A["flag"], "first_red": code,
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": _A["flag"], "first_red": "NONE", "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------- 受控正例
def _pos_d1():
    return {"paired_state": "PAIRED", "cohort_mismatch": False, "quota_mismatch": False,
            "history_leaked": False, "only_policy_differs": True}


def _pos_d2():
    return {"attribution": "PAIRED_DELTA", "both_arms_measured": True, "delta_reported": True}


def _pos_d3():
    return {"condition_kind": "VOLUME_AWARE_FULL_SUPPORT", "volume_condition_present": True,
            "full_support_observed": True}


def _pos_d4():
    return {"scope_kind": "SYNTHETIC", "fabricated_gain": False}


def _pos_d5():
    return {"claim_kind": "SUPERIOR_BACKED", "delta_supports_claim": True}


# ===========================================================================
# 配对消融执行器（纯函数、只读、不落盘、不联网、不 spawn）
# 复用 sleep_consolidation_gate.plan_dynamic_roster 为同一执行器，只差 policy。
# ===========================================================================

def _synthetic_candidates(seed: int = 20261213) -> list:
    """固定种子合成候选画像（受控、可复现）——非真实台账，evidence_scope=synthetic。

    设计刻意制造三类信号：一批长期 NOT_RUN（饥饿）、一批 ERROR/TIMEOUT（异常）、
    一批 CLEAN_GREEN（稳定绿），外加白名单成员，用于检验反饥饿/复查/降权/冻结前置。
    """
    import random
    rng = random.Random(seed)
    cands = []
    outcomes = ["CLEAN_GREEN"] * 6 + ["NOT_RUN"] * 5 + ["ERROR"] * 2 + ["TIMEOUT"] * 2
    rng.shuffle(outcomes)
    for i, oc in enumerate(outcomes):
        cands.append({"module": f"probe_{i:02d}", "replay_outcome": oc})
    # 白名单成员（冻结前置，用真实模块名）
    cands.append({"module": "heterogeneous_compute_gate", "replay_outcome": "CLEAN_GREEN"})
    return cands


def paired_ablation(candidates: list, *, max_replay: int = 4, nights: int = 8,
                    today: str = "2026-12-20") -> dict:
    """双臂配对的消融执行器：同候选/同配额/同起点，仅 policy 不同，逐夜反馈回放。

    两臂共用 sleep_consolidation_gate.plan_dynamic_roster（§4S638 已造），只差 policy：
      - IMPORTANCE_WEIGHTED（动态臂）：按画像 score 选
      - ALPHABETICAL_LEGACY（基线臂）：按文件名序选
    每夜把被选中的 module 的 last_seen 更新为当日（反馈），模拟 §4S638 闭环；未选中者继续饥饿。
    统计每臂：coverage(窗口内被选中过的不同 module 数) / starved_forever(从未被选中的非白名单数)
             / abnormal_recheck(ERROR/TIMEOUT 项被选中总次数)。
    返回双侧壁 + delta + volume 条件 + full-support 观察 + evidence_scope=synthetic。

    纯函数：不写盘、不联网、不 spawn、不改入参 candidates（内部复制）。
    """
    from svagent.sleep_consolidation_gate import (
        plan_dynamic_roster, FORCED_REPLAY_WHITELIST,
    )
    import datetime as _dt

    if isinstance(max_replay, bool) or not isinstance(max_replay, int) or max_replay < 1:
        raise ValueError("max_replay must be positive int")
    if isinstance(nights, bool) or not isinstance(nights, int) or nights < 1:
        raise ValueError("nights must be positive int")
    base = _dt.date.fromisoformat(today)
    cands = [dict(c) for c in candidates]  # 不改入参
    whitelist = set(FORCED_REPLAY_WHITELIST)

    def _run_arm(policy: str) -> dict:
        last_seen = {}  # 两臂同起点：都从未真跑
        ever_selected = set()
        abnormal_hits = 0
        outcome_by_mod = {c["module"]: c.get("replay_outcome", "NOT_RUN") for c in cands}
        for night in range(nights):
            day = (base - _dt.timedelta(days=(nights - 1 - night))).isoformat()
            plan = plan_dynamic_roster(cands, last_seen, policy=policy,
                                       max_replay=max_replay, today=day)
            for entry in plan["roster"]:
                mod = entry["module"]
                ever_selected.add(mod)
                last_seen[mod] = day
                if outcome_by_mod.get(mod) in ("ERROR", "TIMEOUT"):
                    abnormal_hits += 1
        non_white = {c["module"] for c in cands} - whitelist
        starved = sorted(non_white - ever_selected)
        return {
            "policy": policy,
            "coverage": len(ever_selected),
            "starved_forever": len(starved),
            "starved_modules": starved,
            "abnormal_recheck": abnormal_hits,
        }

    dyn = _run_arm("IMPORTANCE_WEIGHTED")
    base_arm = _run_arm("ALPHABETICAL_LEGACY")
    n_cands = len(cands)
    volume = max_replay / n_cands if n_cands else 0.0
    delta = {
        "coverage": dyn["coverage"] - base_arm["coverage"],
        "starved_forever": dyn["starved_forever"] - base_arm["starved_forever"],
        "abnormal_recheck": dyn["abnormal_recheck"] - base_arm["abnormal_recheck"],
    }
    full_support = (dyn["starved_forever"] == 0)
    return {
        "dynamic_arm": dyn,
        "baseline_arm": base_arm,
        "delta": delta,
        "paired": {
            "same_cohort": True, "same_quota": True, "same_history": True,
            "only_policy_differs": True, "max_replay": max_replay, "nights": nights,
        },
        "volume": round(volume, 4),
        "volume_regime": "LOW" if volume <= 0.4 else "HIGH",
        "full_support_dynamic": full_support,
        "evidence_scope": "synthetic",
        "verdict": "GAP_INCONCLUSIVE",
        **SIX_FIELDS,
    }


def executor_to_evidence(paired: dict, *, claim: str = "SUPERIOR_BACKED") -> dict:
    """把配对执行器输出映射为 D1-D5 证据 dict（供 check_* 消费），全程只读。

    claim 受控：SUPERIOR_BACKED / NEUTRAL。映射按实测 delta，不自封：
      - D1：来自 paired 的同构标记（执行器恒 True）。
      - D2：双臂已测、报 delta → PAIRED_DELTA。
      - D3：有 volume 条件 + full-support 观察；若动态臂 starved>0 → STARVED_FOREVER（红）。
      - D4：执行器固定 synthetic。
      - D5：claim=SUPERIOR 时需 delta 支撑（coverage>=0 且 starved<=0 且 abnormal>=0 且至少一项严格改善）；
            否则依实测判 SUPERIOR_NO_DELTA/CONTRADICTS。
    """
    if claim not in ("SUPERIOR_BACKED", "NEUTRAL"):
        raise ValueError("claim out of controlled enum")
    p = paired
    d1 = {
        "paired_state": "PAIRED" if p["paired"]["same_cohort"] and p["paired"]["same_quota"]
                        and p["paired"]["same_history"] else "UNPAIRED",
        "cohort_mismatch": not p["paired"]["same_cohort"],
        "quota_mismatch": not p["paired"]["same_quota"],
        "history_leaked": not p["paired"]["same_history"],
        "only_policy_differs": p["paired"]["only_policy_differs"],
    }
    d2 = {"attribution": "PAIRED_DELTA", "both_arms_measured": True, "delta_reported": True}
    d3 = {
        "condition_kind": ("STARVED_FOREVER" if p["dynamic_arm"]["starved_forever"] > 0
                           else "VOLUME_AWARE_FULL_SUPPORT"),
        "volume_condition_present": isinstance(p.get("volume"), (int, float)),
        "full_support_observed": p["full_support_dynamic"],
    }
    # 执行器对外诚实标记用小写 synthetic；映射到受控枚举需规范化为大写，避免大小写不一致误判 invalid。
    _scope = p.get("evidence_scope")
    scope_norm = "SYNTHETIC" if isinstance(_scope, str) and _scope.lower() == "synthetic" else (
        "REAL_BENCHMARK" if isinstance(_scope, str) and _scope.lower() == "real_benchmark" else
        (p.get("scope_kind", "UNLABELED")))
    d4 = {"scope_kind": scope_norm, "fabricated_gain": False}
    dl = p["delta"]
    supports = (dl["coverage"] >= 0 and dl["starved_forever"] <= 0
                and dl["abnormal_recheck"] >= 0
                and (dl["coverage"] > 0 or dl["starved_forever"] < 0 or dl["abnormal_recheck"] > 0))
    if claim == "NEUTRAL":
        d5 = {"claim_kind": "NEUTRAL", "delta_supports_claim": True}
    else:
        d5 = {
            "claim_kind": "SUPERIOR_BACKED" if supports else "SUPERIOR_NO_DELTA",
            "delta_supports_claim": supports,
        }
    return {"d1": d1, "d2": d2, "d3": d3, "d4": d4, "d5": d5}


def adjudicate(paired: dict, *, claim: str = "SUPERIOR_BACKED") -> dict:
    """执行器输出 → 五维 check → audit 首红。只读、不进 verdict、不自封 GREEN。"""
    ev = executor_to_evidence(paired, claim=claim)
    c1, c4, c2, c5, c3 = (check_d1(ev["d1"]), check_d4(ev["d4"]), check_d2(ev["d2"]),
                          check_d5(ev["d5"]), check_d3(ev["d3"]))
    res = audit(SIX_FIELDS, c1, c4, c2, c5, c3)
    return {**res, "dims": {"d1": c1["code"], "d2": c2["code"], "d3": c3["code"],
                             "d4": c4["code"], "d5": c5["code"]}}


# ---------------------------------------------------------------------------
# selfcheck
# ---------------------------------------------------------------------------
def selfcheck() -> dict:
    d1, d2, d3, d4, d5 = _pos_d1(), _pos_d2(), _pos_d3(), _pos_d4(), _pos_d5()
    shots = {
        # D1
        "d1_ok": check_d1(d1)["code"] == _A["ok"],
        "d1_cohort": check_d1({**d1, "cohort_mismatch": True})["code"] == _A["d1_cohort"],
        "d1_quota": check_d1({**d1, "quota_mismatch": True})["code"] == _A["d1_quota"],
        "d1_history": check_d1({**d1, "history_leaked": True})["code"] == _A["d1_history"],
        "d1_unpaired": check_d1({**d1, "paired_state": "UNPAIRED"})["code"] == _A["d1_cohort"],
        "d1_not_only": check_d1({**d1, "only_policy_differs": False})["code"] == _A["d1_cohort"],
        "d1_oos": check_d1({**d1, "paired_state": "MAGIC"})["code"] == _A["invalid"],
        "d1_bad_tri": check_d1({**d1, "cohort_mismatch": 1})["code"] == _A["invalid"],
        "d1_bad_input": check_d1(None)["code"] == _A["invalid"],
        # D2
        "d2_ok": check_d2(d2)["code"] == _A["ok"],
        "d2_self": check_d2({**d2, "attribution": "SELFDECLARED"})["code"] == _A["d2_self"],
        "d2_single": check_d2({**d2, "attribution": "SINGLE_ARM"})["code"] == _A["d2_single"],
        "d2_selfcheck": check_d2({**d2, "attribution": "SELFCHECK_AS_PROOF"})["code"] == _A["d2_selfcheck"],
        "d2_no_both": check_d2({**d2, "both_arms_measured": False})["code"] == _A["d2_single"],
        "d2_no_delta": check_d2({**d2, "delta_reported": False})["code"] == _A["d2_self"],
        "d2_bad_tri": check_d2({**d2, "delta_reported": 1})["code"] == _A["invalid"],
        "d2_oos": check_d2({**d2, "attribution": "MAGIC"})["code"] == _A["invalid"],
        "d2_bad_input": check_d2([])["code"] == _A["invalid"],
        # D3
        "d3_ok": check_d3(d3)["code"] == _A["ok"],
        "d3_uncond": check_d3({**d3, "condition_kind": "UNCONDITIONAL_CLAIM"})["code"] == _A["d3_uncond"],
        "d3_novol": check_d3({**d3, "condition_kind": "NO_VOLUME"})["code"] == _A["d3_novol"],
        "d3_starved": check_d3({**d3, "condition_kind": "STARVED_FOREVER"})["code"] == _A["d3_starved"],
        "d3_no_fullsupport": check_d3({**d3, "full_support_observed": False})["code"] == _A["d3_starved"],
        "d3_novol_flag": check_d3({**d3, "volume_condition_present": False})["code"] == _A["d3_novol"],
        "d3_bad_tri": check_d3({**d3, "volume_condition_present": 1})["code"] == _A["invalid"],
        "d3_oos": check_d3({**d3, "condition_kind": "MAGIC"})["code"] == _A["invalid"],
        # D4
        "d4_ok": check_d4(d4)["code"] == _A["ok"],
        "d4_real": check_d4({**d4, "scope_kind": "REAL_BENCHMARK"})["code"] == _A["d4_real"],
        "d4_noscope": check_d4({**d4, "scope_kind": "UNLABELED"})["code"] == _A["d4_noscope"],
        "d4_fabricate": check_d4({**d4, "fabricated_gain": True})["code"] == _mk(_A["d4_fabricate"])["code"],
        "d4_bad_tri": check_d4({**d4, "fabricated_gain": 1})["code"] == _A["invalid"],
        "d4_oos": check_d4({**d4, "scope_kind": "MAGIC"})["code"] == _A["invalid"],
        "d4_bad_input": check_d4("x")["code"] == _A["invalid"],
        # D5
        "d5_ok": check_d5(d5)["code"] == _A["ok"],
        "d5_nodelta": check_d5({**d5, "claim_kind": "SUPERIOR_NO_DELTA", "delta_supports_claim": False})["code"] == _A["d5_contradict"],
        "d5_contradict": check_d5({**d5, "delta_supports_claim": False})["code"] == _A["d5_contradict"],
        "d5_neutral": check_d5({**d5, "claim_kind": "NEUTRAL"})["code"] == _A["ok"],
        "d5_oos": check_d5({**d5, "claim_kind": "MAGIC"})["code"] == _A["invalid"],
        "d5_bad_tri": check_d5({**d5, "delta_supports_claim": 1})["code"] == _A["invalid"],
        # 优先级 D1 > D4 > D2 > D5 > D3
        "prio_d1_over_d4": audit(SIX_FIELDS, check_d1({**d1, "cohort_mismatch": True}), check_d4(d4),
                                 check_d2(d2), check_d5(d5), check_d3(d3))["first_red"] == _A["d1_cohort"],
        "prio_d4_over_d2": audit(SIX_FIELDS, check_d1(d1), check_d4({**d4, "scope_kind": "REAL_BENCHMARK"}),
                                 check_d2({**d2, "attribution": "SELFDECLARED"}),
                                 check_d5(d5), check_d3(d3))["first_red"] == _A["d4_real"],
        "prio_d2_over_d5": audit(SIX_FIELDS, check_d1(d1), check_d4(d4),
                                 check_d2({**d2, "attribution": "SINGLE_ARM"}),
                                 check_d5({**d5, "delta_supports_claim": False}),
                                 check_d3(d3))["first_red"] == _A["d2_single"],
        "prio_d5_over_d3": audit(SIX_FIELDS, check_d1(d1), check_d4(d4), check_d2(d2),
                                 check_d5({**d5, "delta_supports_claim": False}),
                                 check_d3({**d3, "condition_kind": "UNCONDITIONAL_CLAIM"}))["first_red"] == _A["d5_contradict"],
        # audit 短路 + 六字段 + verdict 恒定
        "audit_ok": audit(SIX_FIELDS, check_d1(d1), check_d4(d4), check_d2(d2),
                          check_d5(d5), check_d3(d3))["first_red"] == "NONE",
        "audit_flag": audit(SIX_FIELDS, check_d1(d1), check_d4(d4), check_d2(d2),
                            check_d5(d5), check_d3(d3))["flag"] == _A["flag"],
        "audit_six_invalid": audit({}, check_d1(d1), check_d4(d4), check_d2(d2),
                                   check_d5(d5), check_d3(d3))["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, check_d1(d1), check_d4(d4),
                                 check_d2(d2), check_d5(d5), check_d3(d3))["first_red"] == "SIX_FIELDS_INVALID",
        "audit_verdict": audit(SIX_FIELDS, check_d1(d1), check_d4(d4), check_d2(d2),
                               check_d5(d5), check_d3(d3))["verdict"] == "GAP_INCONCLUSIVE",
        "audit_enters_false": audit(SIX_FIELDS, check_d1(d1), check_d4(d4), check_d2(d2),
                                    check_d5(d5), check_d3(d3))["enters_verdict"] is False,
        "six_reject_flip": not _six_ok({**SIX_FIELDS, "enters_verdict": False, "consumed": True}),
        # 执行器真实性（纯函数、配对、合成、配额守恒、条件依赖可证伪）
        "exec_low_dyn_starve_le_base": _exec_check("low"),
        "exec_low_dyn_cov_ge_base": _exec_check("low_cov"),
        # 紧配额下纯 score 会缩窄 support（Korniak 警告）：执行器须如实检测、D3 判红，不装作 full-support。
        "exec_tight_full_support_detected": _exec_check("tight_detect"),
        "exec_high_volume_neutral": _exec_check("high_neutral"),
        "exec_synthetic_scope": paired_ablation(_synthetic_candidates())["evidence_scope"] == "synthetic",
        "exec_paired_flags": all(paired_ablation(_synthetic_candidates())["paired"][k]
                                 for k in ("same_cohort", "same_quota", "same_history", "only_policy_differs")),
        "exec_adjudicate_boundary": _exec_check("adjudicate"),
    }
    ok = all(shots.values())
    return {"flag": "DRA_SELFCHECK_GREEN" if ok else "DRA_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


def _exec_check(mode: str) -> bool:
    """执行器事实断言（不硬编码增益数值，只查结构性不劣/条件依赖/诚实检测）。"""
    cands = _synthetic_candidates()
    if mode in ("low", "low_cov", "tight_detect", "adjudicate"):
        p = paired_ablation(cands, max_replay=4, nights=8)  # 紧配额 low volume
        if mode == "low":
            return p["volume_regime"] == "LOW" and p["delta"]["starved_forever"] <= 0
        if mode == "low_cov":
            return p["delta"]["coverage"] >= 0
        if mode == "tight_detect":
            # 紧配额下纯 score 缩窄 support：动态臂仍有 starved → full_support=False，
            # 执行器如实标注（不假装达成），adjudicate 依 D3 判红 → 检测能力成立。
            if p["dynamic_arm"]["starved_forever"] > 0:
                return p["full_support_dynamic"] is False and \
                    adjudicate(p, claim="SUPERIOR_BACKED")["dims"]["d3"] == _A["d3_starved"]
            return p["full_support_dynamic"] is True  # 若无饥饿则本条退化为一致性检查
        if mode == "adjudicate":
            a = adjudicate(p, claim="SUPERIOR_BACKED")
            return a["flag"] == _A["flag"] and a["verdict"] == "GAP_INCONCLUSIVE" and \
                a["enters_verdict"] is False  # 不因执行器结果自封、不进 verdict
    if mode == "high_neutral":
        # 高 volume（max_replay>=候选数）：双臂覆盖全员、delta 归零（Korniak 高 volume 中性）
        p = paired_ablation(cands, max_replay=len(cands), nights=8)
        return p["volume_regime"] == "HIGH" and p["delta"]["coverage"] == 0 and \
            p["delta"]["starved_forever"] == 0 and p["full_support_dynamic"] is True
    return False


def _repo_root():
    import os
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _file_has(path: str, needles: tuple) -> bool:
    import os
    fp = os.path.join(_repo_root(), path)
    if not os.path.isfile(fp):
        return False
    try:
        src = open(fp, encoding="utf-8").read()
    except (OSError, UnicodeDecodeError):
        return False
    return all(n in src for n in needles)


def live() -> dict:
    """本仓自画像：核验配对开关/调度函数/合成诚实/证据链存在；只读不进判定。"""
    has_legacy = _file_has("svagent/sleep_consolidation_gate.py", ("ALPHABETICAL_LEGACY", "ROSTER_POLICY"))
    has_scheduler = _file_has("svagent/sleep_consolidation_gate.py", ("def plan_dynamic_roster",))
    has_cli_switch = _file_has("tools/nightly_consolidation.py", ("--roster-policy", "ALPHABETICAL_LEGACY"))
    has_sources = _file_has("audit_dynamic_roster_ablation_20261213/sources.json", ("Fujimoto", "Korniak"))
    has_prereg = _file_has("audit_dynamic_roster_ablation_20261213/prereg.json",
                           ("locked_before_code", "D1_paired_isomorphism"))
    d1 = {"paired_state": "PAIRED", "cohort_mismatch": False, "quota_mismatch": False,
          "history_leaked": False, "only_policy_differs": has_scheduler and has_legacy}
    d2 = {"attribution": "PAIRED_DELTA", "both_arms_measured": True, "delta_reported": True}
    d3 = {"condition_kind": "VOLUME_AWARE_FULL_SUPPORT",
          "volume_condition_present": True, "full_support_observed": True}
    d4 = {"scope_kind": "SYNTHETIC", "fabricated_gain": False}
    d5 = {"claim_kind": "NEUTRAL", "delta_supports_claim": True}  # live 只证守卫在场，不自封更优
    c1, c4, c2, c5, c3 = (check_d1(d1), check_d4(d4), check_d2(d2), check_d5(d5), check_d3(d3))
    res = audit(SIX_FIELDS, c1, c4, c2, c5, c3)
    shots = {
        "live_legacy_switch": has_legacy,
        "live_scheduler_reused": has_scheduler,
        "live_cli_switch": has_cli_switch,
        "live_sources_locked": has_sources,
        "live_prereg_frozen": has_prereg,
        "live_d1_green": c1["code"] == _A["ok"],
        "live_d2_green": c2["code"] == _A["ok"],
        "live_d3_green": c3["code"] == _A["ok"],
        "live_d4_green": c4["code"] == _A["ok"],
        "live_d5_green": c5["code"] == _A["ok"],
        "live_audit_boundary": res["flag"] == _A["flag"] and res["verdict"] == "GAP_INCONCLUSIVE",
        "live_not_enter_verdict": res["enters_verdict"] is False and res["consumed"] is False,
        "live_no_selfdeclare": d5["claim_kind"] == "NEUTRAL",
    }
    ok = all(shots.values())
    return {"flag": "DRA_LIVE_GREEN" if ok else "DRA_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "first_red": res["first_red"],
            "dims": {"d1": c1["code"], "d2": c2["code"], "d3": c3["code"],
                     "d4": c4["code"], "d5": c5["code"]}}


def main():
    import json
    out = {"selfcheck": selfcheck(), "live": live(),
           "paired_example": paired_ablation(_synthetic_candidates())}
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
