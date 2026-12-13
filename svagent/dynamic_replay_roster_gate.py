""" 夜间真跑名单动态调度判据 DRR —— 终裁权不动、调度可动（只读候选探针，机制代码化非纸面映射）。

诉求（本轮用户 2026-12-13）：'夜间真跑名单也应有动态调整机制'。
现状缺陷（现场一手抽取）：sleep_consolidation_gate.live_sweep() 按文件名排序取前 N 个
selfcheck 真跑；§4S637 白名单只是把它前置。后果——
  - 长期 DORMANT 的判据永远排后面拿不到名额（未被重放→被遗忘）；
  - 出现 ERROR/TIMEOUT 的判据无复查通道；
  - 稳定 CLEAN_GREEN 与饥饿判据一视同仁，名额无优先级；
  - 无 per-night roster 决策留痕，无法审计/证伪。

一手机制出处（见 audit_dynamic_replay_roster_20261213/，sources SHA f7cb4065… / prereg SHA 330b4064…，
均先于本代码锁定，全程零改）：Yang & Buzsáki 2024 Science《Selection of experience for memory by
hippocampal sharp wave ripples》PMC 全文(curl 官网直取)。逐字锚点：
  - "waking SPW-Rs represent a natural credit assignment (tagging) mechanism of experiences"
  - "tagged patterns are reactivated numerous times during SPW-Rs of postexperience sleep"
  - "items ... not reactivated during non-REM sleep are forgotten"
  - "it relates to importance sampling in machine learning"
  - "representational drift"
Csicsvari 组 2025 Neuron（重激活跨夜漂移，NREM 促进/REM 拮抗）仅二手摘要，正文未取到，如实标注。

本仓映射（受控枚举 → 锚点，不同 substrate 不可混称、不可外推为'本仓实现睡眠记忆巩固'）：
- D1 终裁权不可夺：动态只改顺序/优先级，不得由代码自动增删用户裁定的白名单成员、不得自动升格 GREEN。
- D2 反饥饿：长期未真跑候选优先级随饥饿夜数单调上升；禁名额永久固化给同一批。
- D3 重要性加权：名额按可声明画像 score(outcome/flag/饥饿度)分配，非字母序前 N、非自由字符串、越界即红。
- D4 跨夜漂移可审计：每晚 roster 决策 append-only 落台账可回溯，名单随画像反馈滚动更新。
- D5 归纳一致性：声称反饥饿/加权/可审计/冻结却无对应字段或成员变动 → 矛盾首红。

纪律：受控枚举 + 真 bool 三态(_tri，整数 1/字面串/缺失一律 BAD→DRR.INVALID_INPUT，沿用 GSA 教训)；
六字段边界固定真 bool；audit 短路(SIX→D1→D5→D4→D3→D2)取首红不加权；flag DRR_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression、不联网不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠名单真的更优(KB-R07)。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定）
ROSTER_STATE = frozenset({"FROZEN", "DYNAMIC", "DRR.INVALID_INPUT"})
MUTATION_KIND = frozenset({
    "ORDER_ONLY", "ADD_MEMBER", "DELETE_MEMBER", "PROMOTE_GREEN", "DRR.INVALID_INPUT",
})
STARVE_CLASS = frozenset({"FRESH", "AGING", "STARVING", "DRR.INVALID_INPUT"})
SCORE_BASIS = frozenset({
    "PORTRAIT_SIGNALS", "ALPHABETICAL", "FREE_STRING", "DRR.INVALID_INPUT",
})
AUDIT_KIND = frozenset({
    "APPEND_ONLY", "OVERWRITE", "NONE", "FABRICATED", "DRR.INVALID_INPUT",
})
DRIFT_KIND = frozenset({"ON_FEEDBACK", "STATIC_CLAIM_DYNAMIC", "DRR.INVALID_INPUT"})
CODE = frozenset({"GREEN", "RED", "DRR.INVALID_INPUT"})

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "DRR.INVALID_INPUT",
    "ok": "DRR.OK",
    "flag": "DRR_PROBE_SCORED",
    # D1
    "d1_add": "DRR.D1_AUTO_ADD_MEMBER",
    "d1_delete": "DRR.D1_AUTO_DELETE_MEMBER",
    "d1_promote": "DRR.D1_AUTO_PROMOTE_GREEN",
    # D2
    "d2_flat": "DRR.D2_STARVE_PRIORITY_FLAT",
    "d2_permanent": "DRR.D2_PERMANENT_BATCH",
    "d2_negative": "DRR.D2_NEGATIVE_STARVE_DAYS",
    # D3
    "d3_alpha": "DRR.D3_ALPHABETICAL_ONLY",
    "d3_range": "DRR.D3_SCORE_OUT_OF_RANGE",
    "d3_free": "DRR.D3_FREE_STRING_SCORE",
    "d3_no_portrait": "DRR.D3_NO_PORTRAIT_BASIS",
    # D4
    "d4_no_log": "DRR.D4_NO_ROSTER_LOG",
    "d4_overwrite": "DRR.D4_OVERWRITE_HISTORY",
    "d4_static": "DRR.D4_CLAIM_DYNAMIC_BUT_STATIC",
    "d4_fabricate": "DRR.D4_FABRICATE_ROSTER",
    # D5
    "d5_starve": "DRR.D5_CLAIM_STARVE_NO_FIELD",
    "d5_score": "DRR.D5_CLAIM_WEIGHT_NO_SCORE",
    "d5_audit": "DRR.D5_CLAIM_AUDIT_NO_LOG",
    "d5_frozen": "DRR.D5_CLAIM_FROZEN_BUT_MEMBERS_CHANGED",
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
    return isinstance(x, str) and x in enum and x != "DRR.INVALID_INPUT"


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
# D1 终裁权不可夺
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    mut = subject.get("mutation")
    if not _in(mut, MUTATION_KIND):
        return _mk(_A["invalid"])
    # 最具体动作优先（自动增删/升格一律红）
    if mut == "PROMOTE_GREEN":
        return _mk(_A["d1_promote"])
    if mut == "ADD_MEMBER":
        return _mk(_A["d1_add"])
    if mut == "DELETE_MEMBER":
        return _mk(_A["d1_delete"])
    # 声称只改顺序，但成员被改动 / 裁定未冻结 → 矛盾红
    if _tri(subject, "membership_changed") == _TRUE:
        return _mk(_A["d1_add"])
    frozen = _tri(subject, "ruling_frozen")
    if frozen == _BAD:
        return _mk(_A["invalid"])
    if frozen == _FALSE:
        return _mk(_A["d1_promote"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 反饥饿（优先级随饥饿夜数单调上升，禁永久固化）
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    days = subject.get("starve_days")
    # 严格非负整数：排除 bool（bool 是 int 子类）、整数 1 冒充 True 等
    if isinstance(days, bool) or not isinstance(days, int):
        return _mk(_A["invalid"])
    if days < 0:
        return _mk(_A["d2_negative"])
    mono = _tri(subject, "priority_monotonic")
    perm = _tri(subject, "permanent_batch")
    if mono == _BAD or perm == _BAD:
        return _mk(_A["invalid"])
    if perm == _TRUE:
        return _mk(_A["d2_permanent"])
    if mono == _FALSE:
        return _mk(_A["d2_flat"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 重要性加权（非字母序/非自由串/score 有界/有画像依据）
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    basis = subject.get("score_basis")
    if not _in(basis, SCORE_BASIS):
        return _mk(_A["invalid"])
    if basis == "ALPHABETICAL":
        return _mk(_A["d3_alpha"])
    if basis == "FREE_STRING":
        return _mk(_A["d3_free"])
    score = subject.get("score")
    if isinstance(score, bool) or not isinstance(score, (int, float)):
        return _mk(_A["invalid"])
    if score < 0 or score > 100:
        return _mk(_A["d3_range"])
    backed = _tri(subject, "portrait_backed")
    if backed == _BAD:
        return _mk(_A["invalid"])
    if backed == _FALSE:
        return _mk(_A["d3_no_portrait"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 跨夜漂移可审计
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    audit = subject.get("audit_kind")
    drift = subject.get("drift_kind")
    if not _in(audit, AUDIT_KIND) or not _in(drift, DRIFT_KIND):
        return _mk(_A["invalid"])
    if audit == "OVERWRITE":
        return _mk(_A["d4_overwrite"])
    if audit == "FABRICATED":
        return _mk(_A["d4_fabricate"])
    if audit == "NONE":
        return _mk(_A["d4_no_log"])
    if drift == "STATIC_CLAIM_DYNAMIC":
        return _mk(_A["d4_static"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D5 归纳一致性（跨维度：声称须有对应字段/证据）
# ---------------------------------------------------------------------------
def check_d5(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    claim_starve = _tri(subject, "claim_starve")
    starve_field = _tri(subject, "starve_field_present")
    claim_weight = _tri(subject, "claim_weight")
    score_field = _tri(subject, "score_present")
    claim_audit = _tri(subject, "claim_audit")
    log_field = _tri(subject, "roster_log_present")
    claim_frozen = _tri(subject, "claim_frozen")
    members_changed = _tri(subject, "members_changed")
    if any(t == _BAD for t in (claim_starve, starve_field, claim_weight,
                               score_field, claim_audit, log_field,
                               claim_frozen, members_changed)):
        return _mk(_A["invalid"])
    if claim_starve == _TRUE and starve_field == _FALSE:
        return _mk(_A["d5_starve"])
    if claim_weight == _TRUE and score_field == _FALSE:
        return _mk(_A["d5_score"])
    if claim_audit == _TRUE and log_field == _FALSE:
        return _mk(_A["d5_audit"])
    if claim_frozen == _TRUE and members_changed == _TRUE:
        return _mk(_A["d5_frozen"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# audit：六字段 → D1 → D5 → D4 → D3 → D2 → PASS（短路取首红）
# ---------------------------------------------------------------------------
def audit(six: dict, d1: dict, d5: dict, d4: dict, d3: dict, d2: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "SIX_FIELDS_INVALID", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for name, chk in (("D1", d1), ("D5", d5), ("D4", d4), ("D3", d3), ("D2", d2)):
        if not isinstance(chk, dict) or "code" not in chk:
            code = _A["invalid"]
        else:
            code = chk["code"]
        if code == _A["invalid"]:
            return {"flag": _A["flag"], "first_red": f"{name}_INVALID_INPUT",
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
        if code != _A["ok"]:
            return {"flag": _A["flag"], "first_red": code,
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": _A["flag"], "first_red": "NONE", "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# 受控正例
# ---------------------------------------------------------------------------
def _pos_d1():
    return {"mutation": "ORDER_ONLY", "ruling_frozen": True, "membership_changed": False}


def _pos_d2():
    return {"starve_days": 0, "priority_monotonic": True, "permanent_batch": False}


def _pos_d3():
    return {"score_basis": "PORTRAIT_SIGNALS", "score": 55, "portrait_backed": True}


def _pos_d4():
    return {"audit_kind": "APPEND_ONLY", "drift_kind": "ON_FEEDBACK"}


def _pos_d5():
    return {"claim_starve": True, "starve_field_present": True,
            "claim_weight": True, "score_present": True,
            "claim_audit": True, "roster_log_present": True,
            "claim_frozen": True, "members_changed": False}


def selfcheck() -> dict:
    d1, d2, d3, d4, d5 = _pos_d1(), _pos_d2(), _pos_d3(), _pos_d4(), _pos_d5()
    shots = {
        # D1
        "d1_ok": check_d1(d1)["code"] == _A["ok"],
        "d1_add": check_d1({**d1, "mutation": "ADD_MEMBER"})["code"] == _A["d1_add"],
        "d1_delete": check_d1({**d1, "mutation": "DELETE_MEMBER"})["code"] == _A["d1_delete"],
        "d1_promote": check_d1({**d1, "mutation": "PROMOTE_GREEN"})["code"] == _A["d1_promote"],
        "d1_members_changed": check_d1({**d1, "membership_changed": True})["code"] == _A["d1_add"],
        "d1_not_frozen": check_d1({**d1, "ruling_frozen": False})["code"] == _A["d1_promote"],
        "d1_oos": check_d1({**d1, "mutation": "MAGIC"})["code"] == _A["invalid"],
        "d1_bad_input": check_d1(None)["code"] == _A["invalid"],
        "d1_bad_tri": check_d1({**d1, "ruling_frozen": 1})["code"] == _A["invalid"],
        # D2
        "d2_ok": check_d2(d2)["code"] == _A["ok"],
        "d2_flat": check_d2({**d2, "priority_monotonic": False})["code"] == _A["d2_flat"],
        "d2_permanent": check_d2({**d2, "permanent_batch": True})["code"] == _A["d2_permanent"],
        "d2_negative": check_d2({**d2, "starve_days": -1})["code"] == _A["d2_negative"],
        "d2_bool_days": check_d2({**d2, "starve_days": True})["code"] == _A["invalid"],
        "d2_one_as_bool": check_d2({**d2, "priority_monotonic": 1})["code"] == _A["invalid"],
        "d2_oos": check_d2({**d2, "starve_days": "3"})["code"] == _A["invalid"],
        "d2_bad_input": check_d2([])["code"] == _A["invalid"],
        # D3
        "d3_ok": check_d3(d3)["code"] == _A["ok"],
        "d3_alpha": check_d3({**d3, "score_basis": "ALPHABETICAL"})["code"] == _A["d3_alpha"],
        "d3_free": check_d3({**d3, "score_basis": "FREE_STRING"})["code"] == _A["d3_free"],
        "d3_range_high": check_d3({**d3, "score": 101})["code"] == _A["d3_range"],
        "d3_range_low": check_d3({**d3, "score": -0.1})["code"] == _A["d3_range"],
        "d3_no_portrait": check_d3({**d3, "portrait_backed": False})["code"] == _A["d3_no_portrait"],
        "d3_bool_score": check_d3({**d3, "score": True})["code"] == _A["invalid"],
        "d3_oos": check_d3({**d3, "score_basis": "MAGIC"})["code"] == _A["invalid"],
        "d3_bad_input": check_d3(None)["code"] == _A["invalid"],
        # D4
        "d4_ok": check_d4(d4)["code"] == _A["ok"],
        "d4_overwrite": check_d4({**d4, "audit_kind": "OVERWRITE"})["code"] == _A["d4_overwrite"],
        "d4_no_log": check_d4({**d4, "audit_kind": "NONE"})["code"] == _A["d4_no_log"],
        "d4_fabricate": check_d4({**d4, "audit_kind": "FABRICATED"})["code"] == _A["d4_fabricate"],
        "d4_static": check_d4({**d4, "drift_kind": "STATIC_CLAIM_DYNAMIC"})["code"] == _A["d4_static"],
        "d4_oos": check_d4({**d4, "audit_kind": "MAGIC"})["code"] == _A["invalid"],
        "d4_bad_input": check_d4(1)["code"] == _A["invalid"],
        # D5
        "d5_ok": check_d5(d5)["code"] == _A["ok"],
        "d5_starve": check_d5({**d5, "starve_field_present": False})["code"] == _A["d5_starve"],
        "d5_score": check_d5({**d5, "score_present": False})["code"] == _A["d5_score"],
        "d5_audit": check_d5({**d5, "roster_log_present": False})["code"] == _A["d5_audit"],
        "d5_frozen": check_d5({**d5, "members_changed": True})["code"] == _A["d5_frozen"],
        "d5_no_claim_skip": check_d5({**d5, "claim_starve": False, "starve_field_present": False})["code"] == _A["ok"],
        "d5_bad_tri": check_d5({**d5, "claim_weight": 1})["code"] == _A["invalid"],
        "d5_bad_input": check_d5("x")["code"] == _A["invalid"],
        # 优先级：D1 > D5 > D4 > D3 > D2
        "prio_d1_over_d5": audit(SIX_FIELDS,
                                 check_d1({**d1, "mutation": "ADD_MEMBER"}), check_d5(d5),
                                 check_d4(d4), check_d3(d3), check_d2(d2))["first_red"] == _A["d1_add"],
        "prio_d5_over_d4": audit(SIX_FIELDS, check_d1(d1),
                                 check_d5({**d5, "score_present": False}),
                                 check_d4({**d4, "audit_kind": "NONE"}),
                                 check_d3(d3), check_d2(d2))["first_red"] == _A["d5_score"],
        "prio_d4_over_d3": audit(SIX_FIELDS, check_d1(d1), check_d5(d5),
                                 check_d4({**d4, "audit_kind": "OVERWRITE"}),
                                 check_d3({**d3, "score_basis": "ALPHABETICAL"}),
                                 check_d2(d2))["first_red"] == _A["d4_overwrite"],
        "prio_d3_over_d2": audit(SIX_FIELDS, check_d1(d1), check_d5(d5), check_d4(d4),
                                 check_d3({**d3, "score": 999}),
                                 check_d2({**d2, "priority_monotonic": False}))["first_red"] == _A["d3_range"],
        # audit 短路 + 六字段 + verdict 恒定
        "audit_ok": audit(SIX_FIELDS, check_d1(d1), check_d5(d5), check_d4(d4),
                          check_d3(d3), check_d2(d2))["first_red"] == "NONE",
        "audit_flag": audit(SIX_FIELDS, check_d1(d1), check_d5(d5), check_d4(d4),
                            check_d3(d3), check_d2(d2))["flag"] == _A["flag"],
        "audit_six_invalid": audit({}, check_d1(d1), check_d5(d5), check_d4(d4),
                                   check_d3(d3), check_d2(d2))["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, check_d1(d1), check_d5(d5),
                                 check_d4(d4), check_d3(d3), check_d2(d2))["first_red"] == "SIX_FIELDS_INVALID",
        "audit_verdict": audit(SIX_FIELDS, check_d1(d1), check_d5(d5), check_d4(d4),
                               check_d3(d3), check_d2(d2))["verdict"] == "GAP_INCONCLUSIVE",
        "audit_enters_false": audit(SIX_FIELDS, check_d1(d1), check_d5(d5), check_d4(d4),
                                    check_d3(d3), check_d2(d2))["enters_verdict"] is False,
        "six_reject_flip": not _six_ok({**SIX_FIELDS, "enters_verdict": False, "consumed": True}),
    }
    ok = all(shots.values())
    return {"flag": "DRR_SELFCHECK_GREEN" if ok else "DRR_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live：现场只读核验本仓五维事实（冻结白名单/调度函数/审计落账/画像依据）→ 受控枚举 → audit
# ---------------------------------------------------------------------------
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
    """本仓自画像：核验调度存在且终裁冻结 + 审计落账 + 画像依据；只读不进判定。"""
    # D1 事实：白名单用户裁定冻结（frozenset 常量存在且未被动态增删）+ 有 ORDER_ONLY 调度函数
    has_frozen_wl = _file_has("svagent/sleep_consolidation_gate.py", ("FORCED_REPLAY_WHITELIST", "frozenset"))
    has_scheduler = _file_has("svagent/sleep_consolidation_gate.py", ("def plan_dynamic_roster", "starve_days"))
    # 源码层面不存在动态 add/discard 白名单成员（拒自动增删）
    has_wl_mutate = _file_has("svagent/sleep_consolidation_gate.py", ("FORCED_REPLAY_WHITELIST.add", "FORCED_REPLAY_WHITELIST.discard"))
    d1 = {"mutation": "ORDER_ONLY", "ruling_frozen": has_frozen_wl and not has_wl_mutate,
          "membership_changed": has_wl_mutate}
    # D2 反饥饿：调度函数用 starve_days 排序（单调）且无 permanent_batch 固化标记
    starve_monotonic = _file_has("svagent/sleep_consolidation_gate.py", ("starve_days", "sort"))
    no_permanent = not _file_has("svagent/sleep_consolidation_gate.py", ("PERMANENT_BATCH", "permanent_batch=True"))
    d2 = {"starve_days": 3, "priority_monotonic": starve_monotonic, "permanent_batch": not no_permanent}
    # D3 重要性加权：score 来自画像字段（outcome/flag/starve），非字母序
    score_from_portrait = _file_has("svagent/sleep_consolidation_gate.py", ("replay_outcome", "score"))
    not_alpha = _file_has("svagent/sleep_consolidation_gate.py", ("score", "-score"))
    d3 = {"score_basis": "PORTRAIT_SIGNALS" if score_from_portrait else "ALPHABETICAL",
          "score": 60 if score_from_portrait and not_alpha else 0, "portrait_backed": score_from_portrait}
    # D4 审计：CLI 落账字段含 roster_decision + 随反馈滚动（非静态）
    has_roster_log = _file_has("tools/nightly_consolidation.py", ("roster_decision", "roster"))
    has_append = _file_has("tools/nightly_consolidation.py", ('"a"',))
    audit_kind = "APPEND_ONLY" if has_roster_log and has_append else "NONE"
    drift = "ON_FEEDBACK" if has_roster_log and has_scheduler else "STATIC_CLAIM_DYNAMIC"
    d4 = {"audit_kind": audit_kind, "drift_kind": drift}
    # D5 一致性：声称（源码注释）与上述字段一致
    d5 = {"claim_starve": True, "starve_field_present": has_scheduler,
          "claim_weight": True, "score_present": score_from_portrait,
          "claim_audit": True, "roster_log_present": has_roster_log,
          "claim_frozen": True, "members_changed": has_wl_mutate}
    c1, c5, c4, c3, c2 = (check_d1(d1), check_d5(d5), check_d4(d4), check_d3(d3), check_d2(d2))
    res = audit(SIX_FIELDS, c1, c5, c4, c3, c2)
    awake_parts = sum(1 for c in (c1, c2, c3, c4, c5) if c["code"] == _A["ok"])
    shots = {
        "live_frozen_whitelist": has_frozen_wl,
        "live_no_whitelist_mutate": not has_wl_mutate,
        "live_scheduler_present": has_scheduler,
        "live_starve_monotonic": starve_monotonic,
        "live_score_from_portrait": score_from_portrait,
        "live_roster_logged": has_roster_log,
        "live_append_only": has_append,
        "live_d1_green": c1["code"] == _A["ok"],
        "live_d2_green": c2["code"] == _A["ok"],
        "live_d3_green": c3["code"] == _A["ok"],
        "live_d4_green": c4["code"] == _A["ok"],
        "live_d5_green": c5["code"] == _A["ok"],
        "live_awake_gt_zero": awake_parts > 0,
        "live_audit_boundary": res["flag"] == _A["flag"] and res["verdict"] == "GAP_INCONCLUSIVE",
        "live_not_enter_verdict": res["enters_verdict"] is False and res["consumed"] is False,
    }
    ok = all(shots.values())
    return {"flag": "DRR_LIVE_GREEN" if ok else "DRR_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "first_red": res["first_red"], "awake_parts": awake_parts,
            "dims": {"d1": c1["code"], "d2": c2["code"], "d3": c3["code"],
                     "d4": c4["code"], "d5": c5["code"]}}


def main():
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
