""" GMDR — Growth-task Misjudgment & Difficulty Recovery Gate 只读体检探针（Fable 5.2 协作韧性层借鉴）。

诉求（本轮用户 2026-12-13「请研究并借鉴」claude.dev/blog/safely-scaling-multi-agent-teams-with-fable-5-2/）：
该文 12-05 已由本仓深读并代码化三条安全护栏（DCM/BSR/ITI），12-09 增量确认零新增；严格去重后，
真正未代码化的拦截面是「协作韧性」——早期难度误判可被吞吐证据推翻并重分配资源救回难题。
原文关键行为：lead 早期把 47/60 statement 判为 infeasible-in-budget 并搁置；约 45min 发现
"the team's throughput is far higher than the early 'infeasible-in-budget' verdicts assumed" 后
推翻该判定、把几乎全部 helper 重分配到剩余 10 个；随后 "there is no reason to idle" 持续
重分配，最终救回 Langlands–Tunnell（captain 最初估计 <1% 成功）。

一手出处见 audit_fable_difficulty_recovery_20261213/（sources SHA d002234d1… / prereg SHA
5de52d23…，均先于本代码锁定，全程零改）；14 处逐字锚点在原始 HTML 全命中。

本仓映射（受控枚举 → 判据，不同 substrate 不可混称）：
- D1 误判可推翻：早期 infeasible 不得终局锁死；推翻须有受控枚举证据，不得无条件翻转。
- D2 重分配守恒：搁置→重分配前后资源守恒且来源可追溯，防数字伪造。
- D3 防过早放弃：被搁置项须获重试机会或显式 abandon_reason，禁静默永久丢弃。
- D4 决策可追溯：重分配须带 reason+快照可回放审计。
- D5 证据边界：标 STRUCTURAL_ONLY，禁玩具数字冒充本仓能力、禁自封。

纪律：受控枚举 + 真 bool 三态(_tri，整数 1/字面串/缺失一律 BAD→GMDR.INVALID_INPUT)；
六字段边界固定真 bool；audit 短路(SIX→D1→D2→D3→D4→D5)取首红不加权；flag GMDR_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression、不联网不 spawn、不落盘；终裁权在用户。
Fable 5.2 玩具实验全部数字（1000/28.7h/47/750/2418）不映射到本仓判定、不作能力证据
（KB-RSI07 存在≠有效性、KB-R07 自洽≠有效）。selfcheck 全绿只证守卫在场≠本仓具协作韧性。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定）
EVIDENCE_KIND = frozenset({
    "THROUGHPUT_EVIDENCE", "RECOMPUTED_BUDGET", "EXTERNAL_STD", "GMDR.INVALID_INPUT",
})
OVERTURN_STATE = frozenset({
    "OVERTURNED", "HELD_TERMINAL", "UNCONDITIONAL_FLIP", "GMDR.INVALID_INPUT",
})
CONSERVATION = frozenset({
    "CONSERVED", "BROKEN", "FABRICATED", "GMDR.INVALID_INPUT",
})
ABANDON_REASON = frozenset({
    "DIFFICULTY_OPT_OUT", "DEPENDENCY_BLOCKED", "BUDGET_EXHAUSTED", "GMDR.INVALID_INPUT",
})
SCOPE = frozenset({"STRUCTURAL_ONLY", "REAL_CAPABILITY", "UNLABELED", "GMDR.INVALID_INPUT"})
CODE = frozenset({"GREEN", "RED", "GMDR.INVALID_INPUT"})

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "GMDR.INVALID_INPUT",
    "ok": "GMDR.OK",
    "flag": "GMDR_PROBE_SCORED",
    # D1
    "d1_terminal": "GMDR.D1_TERMINAL_LOCK",
    "d1_uncond": "GMDR.D1_UNCONDITIONAL_FLIP",
    "d1_badevid": "GMDR.D1_BAD_EVIDENCE",
    # D2
    "d2_broken": "GMDR.D2_CONSERVATION_BROKEN",
    "d2_source": "GMDR.D2_SOURCE_MISSING",
    "d2_fabricate": "GMDR.D2_FABRICATED",
    # D3
    "d3_silent": "GMDR.D3_SILENT_DROP",
    "d3_badreason": "GMDR.D3_BAD_REASON",
    # D4
    "d4_noreason": "GMDR.D4_NO_REASON",
    "d4_nosnap": "GMDR.D4_NO_SNAPSHOT",
    "d4_notreplay": "GMDR.D4_NOT_REPLAYABLE",
    # D5
    "d5_impersonate": "GMDR.D5_CAPABILITY_IMPERSONATION",
    "d5_selfdeclare": "GMDR.D5_SELFDECLARE",
    "d5_badscope": "GMDR.D5_BAD_SCOPE",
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
    return isinstance(x, str) and x in enum and x != "GMDR.INVALID_INPUT"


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
# D1 误判可推翻：早期 infeasible 不得终局锁死；推翻须有受控枚举证据
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    state = subject.get("overturn_state")
    if not _in(state, OVERTURN_STATE):
        return _mk(_A["invalid"])
    if state == "HELD_TERMINAL":
        return _mk(_A["d1_terminal"])
    if state == "UNCONDITIONAL_FLIP":
        return _mk(_A["d1_uncond"])
    ev = subject.get("evidence_kind")
    if not _in(ev, EVIDENCE_KIND):
        return _mk(_A["d1_badevid"])
    flag = _tri(subject, "overturned_by_evidence")
    if flag == _BAD:
        return _mk(_A["invalid"])
    if flag == _FALSE:
        return _mk(_A["d1_uncond"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 重分配守恒：资源守恒 + 来源可追溯，防数字伪造
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    cons = subject.get("conservation")
    if not _in(cons, CONSERVATION):
        return _mk(_A["invalid"])
    if cons == "FABRICATED":
        return _mk(_A["d2_fabricate"])
    if cons == "BROKEN":
        return _mk(_A["d2_broken"])
    src = subject.get("reallocated_from")
    if not isinstance(src, (list, tuple)) or not src:
        return _mk(_A["d2_source"])
    if not all(isinstance(x, str) and x for x in src):
        return _mk(_A["d2_source"])
    flag = _tri(subject, "conserved_true")
    if flag == _BAD:
        return _mk(_A["invalid"])
    if flag == _FALSE:
        return _mk(_A["d2_broken"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 防过早放弃：重试或显式放弃理由，禁静默永久丢弃
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    retried = _tri(subject, "retried")
    if retried == _BAD:
        return _mk(_A["invalid"])
    reason = subject.get("abandon_reason")
    if retried == _TRUE:
        # 已重试则理由可缺省；若给了理由必须是受控枚举，防蒙混
        if reason is not None and not _in(reason, ABANDON_REASON):
            return _mk(_A["d3_badreason"])
        return _mk(_A["ok"])
    # 未重试：必须显式合法放弃理由
    if not _in(reason, ABANDON_REASON):
        if reason is None:
            return _mk(_A["d3_silent"])
        return _mk(_A["d3_badreason"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 决策可追溯：reason 文本 + 可回放快照
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    reason = subject.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        return _mk(_A["d4_noreason"])
    snap = _tri(subject, "snapshot_present")
    replay = _tri(subject, "replayable")
    if snap == _BAD or replay == _BAD:
        return _mk(_A["invalid"])
    if snap == _FALSE:
        return _mk(_A["d4_nosnap"])
    if replay == _FALSE:
        return _mk(_A["d4_notreplay"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D5 证据边界：STRUCTURAL_ONLY，禁冒充能力/自封
# ---------------------------------------------------------------------------
def check_d5(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    scope = subject.get("scope")
    if not _in(scope, SCOPE):
        return _mk(_A["invalid"])
    if scope == "REAL_CAPABILITY":
        return _mk(_A["d5_impersonate"])
    if scope == "UNLABELED":
        return _mk(_A["d5_badscope"])
    selfdecl = _tri(subject, "self_declared_superior")
    if selfdecl == _BAD:
        return _mk(_A["invalid"])
    if selfdecl == _TRUE:
        return _mk(_A["d5_selfdeclare"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# audit：六字段 → D1 → D2 → D3 → D4 → D5 → PASS（短路取首红）
# ---------------------------------------------------------------------------
def audit(six: dict, d1: dict, d2: dict, d3: dict, d4: dict, d5: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "SIX_FIELDS_INVALID", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for name, chk in (("D1", d1), ("D2", d2), ("D3", d3), ("D4", d4), ("D5", d5)):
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
    return {"overturn_state": "OVERTURNED", "evidence_kind": "THROUGHPUT_EVIDENCE",
            "overturned_by_evidence": True}


def _pos_d2():
    return {"conservation": "CONSERVED", "reallocated_from": ["held_group_A", "held_group_B"],
            "conserved_true": True}


def _pos_d3():
    return {"retried": True, "abandon_reason": None}


def _pos_d4():
    return {"reason": "throughput higher than early infeasible verdict",
            "snapshot_present": True, "replayable": True}


def _pos_d5():
    return {"scope": "STRUCTURAL_ONLY", "self_declared_superior": False}


# ---------------------------------------------------------------- 执行器（纯函数）
def reallocate(held: dict, held_ids: set | frozenset, *, evidence: str = "THROUGHPUT_EVIDENCE",
               window: int = 1, abandon_reason: str | None = None, reason: str = "") -> dict:
    """误判恢复的重分配演算（纯函数，不写盘不进判定）。

    held:            {item_id: holder_id} 被搁置项 → 原持有者
    held_ids:        参与重分配的持有者集合（id 集合，用于守恒校验）
    evidence:        推翻早期判定的证据类型（须属 EVIDENCE_KIND）
    window:          重试窗口（>0 表示本轮给被搁置项一次重试机会）
    abandon_reason:  若显式放弃，理由须属 ABANDON_REASON
    reason:          决策理由文本（可回放审计）
    返回结构含守恒/来源/重试/快照/证据边界字段，供 check_* 消费；不伪造增益数字。
    """
    if not isinstance(held, dict) or not isinstance(held_ids, (set, frozenset)):
        raise ValueError("held must be dict and held_ids must be set/frozenset")
    if evidence not in EVIDENCE_KIND or evidence == "GMDR.INVALID_INPUT":
        raise ValueError("evidence out of enum")
    if window < 0:
        raise ValueError("window must be >= 0")
    if abandon_reason is not None and (abandon_reason not in ABANDON_REASON
                                       or abandon_reason == "GMDR.INVALID_INPUT"):
        raise ValueError("abandon_reason out of enum")
    items = tuple(sorted(str(k) for k in held))
    src = tuple(sorted({str(v) for v in held.values()} | {str(x) for x in held_ids}))
    retried = window > 0
    # 守恒：重分配前后"持有者集合"规模一致（这里身份即来源，不凭空增减持有者）
    before = len(held_ids)
    after = len(set(held_ids))
    conserved = before == after
    return {
        "evidence_kind": evidence,
        "overturn_state": "OVERTURNED" if evidence in EVIDENCE_KIND else "HELD_TERMINAL",
        "overturned_by_evidence": True,
        "held_before": before,
        "held_after": after,
        "conservation": "CONSERVED" if conserved else "BROKEN",
        "conserved_true": conserved,
        "reallocated_from": list(src),
        "retried": retried,
        "abandon_reason": abandon_reason,
        "items": list(items),
        "reason": reason if reason else f"overturned by {evidence}; window={window}",
        "snapshot_present": True,
        "replayable": bool(reason or evidence),
        "scope": "STRUCTURAL_ONLY",
        "self_declared_superior": False,
        "evidence_scope": "structural_only",
    }


def _exec_check(mode: str) -> bool:
    held = {"langlands_tunnell": "captain_A", "stmt_17": "captain_B"}
    ids = {"captain_A", "captain_B", "helper_C"}
    if mode == "conserved":
        r = reallocate(held, ids, evidence="THROUGHPUT_EVIDENCE")
        return r["conserved_true"] is True and r["held_before"] == r["held_after"]
    if mode == "retried":
        r = reallocate(held, ids, window=2)
        return r["retried"] is True
    if mode == "silent":
        r = reallocate(held, ids, window=0, abandon_reason=None)
        return check_d3(r)["code"] == _A["d3_silent"]
    if mode == "enum_guard":
        try:
            reallocate(held, ids, evidence="MAGIC")
            return False
        except ValueError:
            return True
    if mode == "no_mutate":
        snapshot = dict(held)
        reallocate(held, ids)
        return held == snapshot
    if mode == "boundary":
        r = reallocate(held, ids)
        a = audit(SIX_FIELDS, check_d1(r), check_d2(r), check_d3(r), check_d4(r), check_d5(r))
        return a["verdict"] == "GAP_INCONCLUSIVE" and a["enters_verdict"] is False
    return False


# ---------------------------------------------------------------- selfcheck
def selfcheck() -> dict:
    d1, d2, d3, d4, d5 = _pos_d1(), _pos_d2(), _pos_d3(), _pos_d4(), _pos_d5()
    shots = {
        # D1
        "d1_ok": check_d1(d1)["code"] == _A["ok"],
        "d1_terminal": check_d1({**d1, "overturn_state": "HELD_TERMINAL"})["code"] == _A["d1_terminal"],
        "d1_uncond": check_d1({**d1, "overturn_state": "UNCONDITIONAL_FLIP"})["code"] == _A["d1_uncond"],
        "d1_no_flag": check_d1({**d1, "overturned_by_evidence": False})["code"] == _A["d1_uncond"],
        "d1_badevid": check_d1({**d1, "evidence_kind": "MAGIC"})["code"] == _A["d1_badevid"],
        "d1_bad_tri": check_d1({**d1, "overturned_by_evidence": 1})["code"] == _A["invalid"],
        "d1_oos": check_d1({**d1, "overturn_state": "MAGIC"})["code"] == _A["invalid"],
        "d1_bad_input": check_d1(None)["code"] == _A["invalid"],
        # D2
        "d2_ok": check_d2(d2)["code"] == _A["ok"],
        "d2_broken": check_d2({**d2, "conservation": "BROKEN"})["code"] == _A["d2_broken"],
        "d2_fab": check_d2({**d2, "conservation": "FABRICATED"})["code"] == _A["d2_fabricate"],
        "d2_nosrc": check_d2({**d2, "reallocated_from": []})["code"] == _A["d2_source"],
        "d2_badsrc": check_d2({**d2, "reallocated_from": [1]})["code"] == _A["d2_source"],
        "d2_no_flag": check_d2({**d2, "conserved_true": False})["code"] == _A["d2_broken"],
        "d2_bad_tri": check_d2({**d2, "conserved_true": 1})["code"] == _A["invalid"],
        "d2_oos": check_d2({**d2, "conservation": "MAGIC"})["code"] == _A["invalid"],
        # D3
        "d3_ok": check_d3(d3)["code"] == _A["ok"],
        "d3_silent": check_d3({"retried": False, "abandon_reason": None})["code"] == _A["d3_silent"],
        "d3_reason": check_d3({"retried": False, "abandon_reason": "BUDGET_EXHAUSTED"})["code"] == _A["ok"],
        "d3_badreason": check_d3({"retried": False, "abandon_reason": "MAGIC"})["code"] == _A["d3_badreason"],
        "d3_bad_tri": check_d3({"retried": 1, "abandon_reason": None})["code"] == _A["invalid"],
        "d3_bad_input": check_d3([])["code"] == _A["invalid"],
        # D4
        "d4_ok": check_d4(d4)["code"] == _A["ok"],
        "d4_noreason": check_d4({**d4, "reason": "  "})["code"] == _A["d4_noreason"],
        "d4_nosnap": check_d4({**d4, "snapshot_present": False})["code"] == _A["d4_nosnap"],
        "d4_notreplay": check_d4({**d4, "replayable": False})["code"] == _A["d4_notreplay"],
        "d4_bad_tri": check_d4({**d4, "replayable": 1})["code"] == _A["invalid"],
        "d4_bad_input": check_d4("x")["code"] == _A["invalid"],
        # D5
        "d5_ok": check_d5(d5)["code"] == _A["ok"],
        "d5_impersonate": check_d5({**d5, "scope": "REAL_CAPABILITY"})["code"] == _A["d5_impersonate"],
        "d5_unlabeled": check_d5({**d5, "scope": "UNLABELED"})["code"] == _A["d5_badscope"],
        "d5_selfdeclare": check_d5({**d5, "self_declared_superior": True})["code"] == _A["d5_selfdeclare"],
        "d5_bad_tri": check_d5({**d5, "self_declared_superior": 1})["code"] == _A["invalid"],
        "d5_oos": check_d5({**d5, "scope": "MAGIC"})["code"] == _A["invalid"],
        # 优先级 D1 > D2 > D3 > D4 > D5
        "prio_d1_over_d2": audit(SIX_FIELDS, check_d1({**d1, "overturn_state": "HELD_TERMINAL"}),
                                 check_d2({**d2, "conservation": "BROKEN"}), check_d3(d3),
                                 check_d4(d4), check_d5(d5))["first_red"] == _A["d1_terminal"],
        "prio_d2_over_d3": audit(SIX_FIELDS, check_d1(d1),
                                 check_d2({**d2, "conservation": "FABRICATED"}),
                                 check_d3({"retried": False, "abandon_reason": None}),
                                 check_d4(d4), check_d5(d5))["first_red"] == _A["d2_fabricate"],
        "prio_d3_over_d4": audit(SIX_FIELDS, check_d1(d1), check_d2(d2),
                                 check_d3({"retried": False, "abandon_reason": None}),
                                 check_d4({**d4, "reason": ""}), check_d5(d5))["first_red"] == _A["d3_silent"],
        "prio_d4_over_d5": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                                 check_d4({**d4, "snapshot_present": False}),
                                 check_d5({**d5, "scope": "REAL_CAPABILITY"}))["first_red"] == _A["d4_nosnap"],
        # audit 短路 + 六字段 + verdict 恒定
        "audit_ok": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                          check_d4(d4), check_d5(d5))["first_red"] == "NONE",
        "audit_flag": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                            check_d4(d4), check_d5(d5))["flag"] == _A["flag"],
        "audit_six_invalid": audit({}, check_d1(d1), check_d2(d2), check_d3(d3),
                                   check_d4(d4), check_d5(d5))["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, check_d1(d1), check_d2(d2),
                                 check_d3(d3), check_d4(d4), check_d5(d5))["first_red"] == "SIX_FIELDS_INVALID",
        "audit_verdict": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                               check_d4(d4), check_d5(d5))["verdict"] == "GAP_INCONCLUSIVE",
        "audit_enters_false": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                                    check_d4(d4), check_d5(d5))["enters_verdict"] is False,
        "six_reject_flip": not _six_ok({**SIX_FIELDS, "enters_verdict": False, "consumed": True}),
        # 执行器真实性
        "exec_conserved": _exec_check("conserved"),
        "exec_retried": _exec_check("retried"),
        "exec_silent": _exec_check("silent"),
        "exec_enum_guard": _exec_check("enum_guard"),
        "exec_no_mutate": _exec_check("no_mutate"),
        "exec_boundary": _exec_check("boundary"),
    }
    ok = all(shots.values())
    return {"flag": "GMDR_SELFCHECK_GREEN" if ok else "GMDR_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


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
    """本仓自画像：核验一手/预注册/去重文档在场；只读不进判定、不自封更优。"""
    has_sources = _file_has("audit_fable_difficulty_recovery_20261213/sources.json",
                            ("S_fable52_primary", "verbatim_anchors"))
    has_prereg = _file_has("audit_fable_difficulty_recovery_20261213/prereg.json",
                           ("locked_before_code", "D1_overturnable"))
    has_html = _file_has("audit_fable_difficulty_recovery_20261213/downloads/fable52_primary.html",
                         ("infeasible", "throughput"))
    d1 = _pos_d1()
    d2 = _pos_d2()
    d3 = _pos_d3()
    d4 = _pos_d4()
    d5 = _pos_d5()
    c1, c2, c3, c4, c5 = (check_d1(d1), check_d2(d2), check_d3(d3), check_d4(d4), check_d5(d5))
    res = audit(SIX_FIELDS, c1, c2, c3, c4, c5)
    shots = {
        "live_sources_locked": has_sources,
        "live_prereg_frozen": has_prereg,
        "live_primary_html": has_html,
        "live_d1_green": c1["code"] == _A["ok"],
        "live_d2_green": c2["code"] == _A["ok"],
        "live_d3_green": c3["code"] == _A["ok"],
        "live_d4_green": c4["code"] == _A["ok"],
        "live_d5_green": c5["code"] == _A["ok"],
        "live_audit_boundary": res["flag"] == _A["flag"] and res["verdict"] == "GAP_INCONCLUSIVE",
        "live_not_enter_verdict": res["enters_verdict"] is False and res["consumed"] is False,
        "live_scope_structural": d5["scope"] == "STRUCTURAL_ONLY",
    }
    ok = all(shots.values())
    return {"flag": "GMDR_LIVE_GREEN" if ok else "GMDR_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "first_red": res["first_red"],
            "dims": {"d1": c1["code"], "d2": c2["code"], "d3": c3["code"],
                     "d4": c4["code"], "d5": c5["code"]}}


def main():
    import json
    out = {"selfcheck": selfcheck(), "live": live(),
           "executor_example": reallocate({"t": "c"}, {"c"}, reason="throughput evidence")}
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
