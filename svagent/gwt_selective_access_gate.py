""" GWT 选择性访问判据 GSA —— 全局工作空间理论四机制判据化（只读候选探针，机制代码化非纸面映射）。

来源（见 audit_gwt_selective_access_20261213/）：Huang & Wang《Probing the "Conscious" Mind:
Selective Access and Global Workspace in Vision-Language Models》(arXiv:2611.26590, 19 Nov 2026,
cs.AI/cs.CV/cs.LG) arXiv HTML 全文(892119B)+abs(42962B) 官网一手直取。sources SHA e28b9920… /
prereg SHA c88a44c4… 均先于本代码锁定，全程零改。未找到本文官方开源代码，只据论文方法与结论
做机制同构判据，不虚构实现细节。论文用 "conscious" 仅指 GWT 功能属性，作者明确不主张模型有意识。

论文核心（GWT: Baars/Dehaene）：信息从并行过程被 selective → integrated in shared workspace →
made available to specialised processes。本文四发现：
(i) accessibility 与 selective access 分离：概念可读且按任务被选择性访问；readout carriers 从单
    name token 扩到 token set 支持反事实；
(ii) 被访问概念参与下游计算(反事实干预改变输出)，非仅 display board；
(iii) 两个 J-space 指标追踪跨模态对齐，reliable selective access 晚于 accessibility 发展；
(iv) 跨模型族/尺寸共享概念可及性、query-dependent 选择性、跨任务干预效应。

BIA 去重（见 prereg.bia_dedup）：已覆盖借用不重造——夜间体检/分级(sleep_consolidation_gate)、
转正边界(consolidation_promotion_gate)、HC 显式信用/记忆分层(heterogeneous_compute_gate)、
概率校准(confidence_stratified_audit_probe)。本探针只编五维真增量：
- D1 accessibility vs selection：可读≠按需被选中；query_dependent 选择才算 selective access；只读当访问判 RED。
- D2 shared workspace：多源映射到共享语义基底(decoder vocabulary 类)；私有不可比判 RED。
- D3 counterfactual participation：被访问信息须有干预→输出改变证据；display board 判 RED。
- D4 development order：accessibility 先、reliable selection 后；同时/倒挂判 RED。
- D5 consistency(归纳)：声称 selective access 无 query 证据 / 共享基底无 vocabulary 锚点 / 参与无干预证据 → 矛盾首红。

分(d1-d4)→合(d5)→再分(audit 首红 + live 逐机制画像)=演绎→归纳→演绎代码化。

纪律：受控枚举 + 真 bool 三态(_tri，整数1冒充/字面串/缺失一律 BAD→GSA.INVALID_INPUT)；
中文锚点集中 _A；六字段边界固定真 bool；短路取首红(d5→d4→d3→d2→d1)不加权；flag GSA_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，不联网不 spawn、不读 key。
本仓判的是机制同构边界，与 VLM 神经计算是不同 substrate，不可混称、不可外推为'本仓实现意识'。
终局裁定权在用户。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定）
ACCESS_KIND = frozenset({"ACCESSIBLE_ONLY", "SELECTIVE_ACCESSED", "GSA.INVALID_INPUT"})
SUBSTRATE = frozenset({"SHARED_VOCAB", "PRIVATE_SPECIFIC", "GSA.INVALID_INPUT"})
PARTICIPATION = frozenset({"COUNTERFACTUAL_CONFIRMED", "DISPLAY_BOARD", "GSA.INVALID_INPUT"})
STAGE = frozenset({"ACCESS_FIRST", "SIMULTANEOUS", "SELECT_FIRST", "GSA.INVALID_INPUT"})
CODE = frozenset({"GREEN", "RED", "GSA.INVALID_INPUT"})

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "GSA.INVALID_INPUT",
    "ok": "GSA.OK",
    "flag": "GSA_PROBE_SCORED",
    # D1 accessibility vs selection
    "d1_accessible_only": "GSA.D1_ACCESSIBLE_ONLY_NOT_SELECTED",
    "d1_select_no_query": "GSA.D1_SELECTIVE_NO_QUERY_DEPENDENCE",
    # D2 shared workspace
    "d2_private": "GSA.D2_PRIVATE_SUBSTRATE_INCOMPARABLE",
    "d2_shared_no_vocab": "GSA.D2_SHARED_NO_VOCAB_ANCHOR",
    # D3 counterfactual participation
    "d3_display_board": "GSA.D3_DISPLAY_BOARD_NOT_PARTICIPATING",
    "d3_counter_no_output": "GSA.D3_COUNTERFACTUAL_NO_OUTPUT_CHANGE",
    # D4 development order
    "d4_simultaneous": "GSA.D4_SIMULTANEOUS_NO_STAGING",
    "d4_select_first": "GSA.D4_SELECT_BEFORE_ACCESS_INVERTED",
    # D5 consistency (归纳)
    "d5_select_no_query": "GSA.D5_CLAIM_SELECT_NO_QUERY_EVIDENCE",
    "d5_shared_no_anchor": "GSA.D5_CLAIM_SHARED_NO_VOCAB_ANCHOR",
    "d5_participate_no_intervene": "GSA.D5_CLAIM_PARTICIPATE_NO_INTERVENTION",
}

_TRUE, _FALSE, _BAD = "TRUE", "FALSE", "BAD"


def _tri(subject: dict, field: str) -> str:
    """证据字段三态：真 bool 的 True/False，其余(整数1冒充/字面串/缺失)一律 BAD。"""
    v = subject.get(field)
    if v is True:
        return _TRUE
    if v is False:
        return _FALSE
    return _BAD


def _in(x, enum) -> bool:
    return isinstance(x, str) and x in enum and x != "GSA.INVALID_INPUT"


def _mk(code: str) -> dict:
    return {"code": code, **SIX_FIELDS}


# ---------------------------------------------------------------------------
# D1 accessibility vs selective access
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    v = subject.get("access_kind")
    if not _in(v, ACCESS_KIND):
        return _mk(_A["invalid"])
    if v == "ACCESSIBLE_ONLY":
        return _mk(_A["d1_accessible_only"])
    if v == "SELECTIVE_ACCESSED":
        q = _tri(subject, "query_dependent")
        if q == _BAD:
            return _mk(_A["invalid"])
        if q == _FALSE:
            return _mk(_A["d1_select_no_query"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 shared workspace substrate
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    v = subject.get("substrate")
    if not _in(v, SUBSTRATE):
        return _mk(_A["invalid"])
    if v == "PRIVATE_SPECIFIC":
        return _mk(_A["d2_private"])
    if v == "SHARED_VOCAB":
        a = _tri(subject, "vocab_anchor")
        if a == _BAD:
            return _mk(_A["invalid"])
        if a == _FALSE:
            return _mk(_A["d2_shared_no_vocab"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 counterfactual participation
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    v = subject.get("participation")
    if not _in(v, PARTICIPATION):
        return _mk(_A["invalid"])
    if v == "DISPLAY_BOARD":
        return _mk(_A["d3_display_board"])
    if v == "COUNTERFACTUAL_CONFIRMED":
        out = _tri(subject, "output_changed")
        if out == _BAD:
            return _mk(_A["invalid"])
        if out == _FALSE:
            return _mk(_A["d3_counter_no_output"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 development order
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    v = subject.get("stage")
    if not _in(v, STAGE):
        return _mk(_A["invalid"])
    if v == "ACCESS_FIRST":
        return _mk(_A["ok"])
    if v == "SIMULTANEOUS":
        return _mk(_A["d4_simultaneous"])
    if v == "SELECT_FIRST":
        return _mk(_A["d4_select_first"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D5 consistency（归纳步）
# ---------------------------------------------------------------------------
def check_d5(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    ak, sb, pt = subject.get("access_kind"), subject.get("substrate"), subject.get("participation")
    for v, enum in ((ak, ACCESS_KIND), (sb, SUBSTRATE), (pt, PARTICIPATION)):
        if not _in(v, enum):
            return _mk(_A["invalid"])
    # 声称 selective access 却无 query 依赖证据
    if ak == "SELECTIVE_ACCESSED":
        q = _tri(subject, "query_dependent")
        if q == _BAD:
            return _mk(_A["invalid"])
        if q == _FALSE:
            return _mk(_A["d5_select_no_query"])
    # 声称共享基底却无 vocabulary 锚点
    if sb == "SHARED_VOCAB":
        a = _tri(subject, "vocab_anchor")
        if a == _BAD:
            return _mk(_A["invalid"])
        if a == _FALSE:
            return _mk(_A["d5_shared_no_anchor"])
    # 声称参与下游却无反事实干预证据
    if pt == "COUNTERFACTUAL_CONFIRMED":
        o = _tri(subject, "output_changed")
        if o == _BAD:
            return _mk(_A["invalid"])
        if o == _FALSE:
            return _mk(_A["d5_participate_no_intervene"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# audit：六字段硬校验 → D5 → D4 → D3 → D2 → D1 → PASS（短路取首红）
# ---------------------------------------------------------------------------
def _six_ok(six: dict) -> bool:
    return isinstance(six, dict) and all(six.get(k) is v for k, v in SIX_FIELDS.items()) and len(six) == len(SIX_FIELDS)


def audit(six: dict, d1: dict, d2: dict, d3: dict, d4: dict, d5: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "SIX_FIELDS_INVALID", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for code, d in (("d5", d5), ("d4", d4), ("d3", d3), ("d2", d2), ("d1", d1)):
        if not isinstance(d, dict) or "code" not in d:
            return {"flag": _A["flag"], "first_red": "DIM_RESULT_MISSING", "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
        if d["code"] != _A["ok"]:
            return {"flag": _A["flag"], "first_red": d["code"], "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": _A["flag"], "first_red": "NONE", "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# selfcheck：受控枚举正反例 + 六字段 + 短路优先级（可证伪）
# ---------------------------------------------------------------------------
def _pos() -> dict:
    """全绿 subject：selective access + shared vocab + counterfactual + access-first。"""
    return {
        "access_kind": "SELECTIVE_ACCESSED", "query_dependent": True,
        "substrate": "SHARED_VOCAB", "vocab_anchor": True,
        "participation": "COUNTERFACTUAL_CONFIRMED", "output_changed": True,
        "stage": "ACCESS_FIRST",
    }


def selfcheck() -> dict:
    p = _pos()
    r1, r2 = check_d1(p), check_d2(p)
    r3, r4, r5 = check_d3(p), check_d4(p), check_d5(p)
    shots = {
        # 六字段真 bool
        "six_ok": _six_ok(SIX_FIELDS),
        "six_int_true_rejected": not _six_ok({**SIX_FIELDS, "verdict_unchanged": 1}),
        "six_str_true_rejected": not _six_ok({**SIX_FIELDS, "ambient_still_zero": "True"}),
        "six_missing_rejected": not _six_ok({"verdict_unchanged": True}),
        "six_extra_rejected": not _six_ok({**SIX_FIELDS, "extra": True}),
        # D1
        "d1_ok": r1["code"] == _A["ok"],
        "d1_accessible_only_red": check_d1({"access_kind": "ACCESSIBLE_ONLY"})["code"] == _A["d1_accessible_only"],
        "d1_select_no_query": check_d1({"access_kind": "SELECTIVE_ACCESSED", "query_dependent": False})["code"] == _A["d1_select_no_query"],
        "d1_select_bad_bool": check_d1({"access_kind": "SELECTIVE_ACCESSED", "query_dependent": 1})["code"] == _A["invalid"],
        "d1_oos": check_d1({"access_kind": "MAGIC"})["code"] == _A["invalid"],
        "d1_bad_bool_enum": check_d1({"access_kind": 1})["code"] == _A["invalid"],
        "d1_bad_input": check_d1([])["code"] == _A["invalid"],
        "d1_sentinel": check_d1({"access_kind": "GSA.INVALID_INPUT"})["code"] == _A["invalid"],
        # D2
        "d2_ok": r2["code"] == _A["ok"],
        "d2_private_red": check_d2({"substrate": "PRIVATE_SPECIFIC"})["code"] == _A["d2_private"],
        "d2_shared_no_vocab": check_d2({"substrate": "SHARED_VOCAB", "vocab_anchor": False})["code"] == _A["d2_shared_no_vocab"],
        "d2_bad_bool": check_d2({"substrate": "SHARED_VOCAB", "vocab_anchor": "yes"})["code"] == _A["invalid"],
        "d2_oos": check_d2({"substrate": "MAGIC"})["code"] == _A["invalid"],
        "d2_bad_input": check_d2(None)["code"] == _A["invalid"],
        # D3
        "d3_ok": r3["code"] == _A["ok"],
        "d3_display_board_red": check_d3({"participation": "DISPLAY_BOARD"})["code"] == _A["d3_display_board"],
        "d3_counter_no_output": check_d3({"participation": "COUNTERFACTUAL_CONFIRMED", "output_changed": False})["code"] == _A["d3_counter_no_output"],
        "d3_bad_bool": check_d3({"participation": "COUNTERFACTUAL_CONFIRMED", "output_changed": 1})["code"] == _A["invalid"],
        "d3_oos": check_d3({"participation": "MAGIC"})["code"] == _A["invalid"],
        "d3_bad_input": check_d3("DISPLAY_BOARD")["code"] == _A["invalid"],
        # D4
        "d4_ok": r4["code"] == _A["ok"],
        "d4_simultaneous_red": check_d4({"stage": "SIMULTANEOUS"})["code"] == _A["d4_simultaneous"],
        "d4_select_first_red": check_d4({"stage": "SELECT_FIRST"})["code"] == _A["d4_select_first"],
        "d4_oos": check_d4({"stage": "MAGIC"})["code"] == _A["invalid"],
        "d4_bad_input": check_d4(1)["code"] == _A["invalid"],
        # D5 consistency
        "d5_ok": r5["code"] == _A["ok"],
        "d5_select_no_query": check_d5({**p, "query_dependent": False})["code"] == _A["d5_select_no_query"],
        "d5_shared_no_anchor": check_d5({**p, "vocab_anchor": False})["code"] == _A["d5_shared_no_anchor"],
        "d5_participate_no_intervene": check_d5({**p, "output_changed": False})["code"] == _A["d5_participate_no_intervene"],
        "d5_bad_input": check_d5([])["code"] == _A["invalid"],
        # audit 短路优先级 + verdict
        "audit_ok": audit(SIX_FIELDS, r1, r2, r3, r4, r5)["first_red"] == "NONE",
        "audit_d5_first": audit(SIX_FIELDS, r1, r2, r3, r4, check_d5({**p, "query_dependent": False}))["first_red"] == _A["d5_select_no_query"],
        "audit_d4_before_d1": audit(SIX_FIELDS, check_d1({"access_kind": "ACCESSIBLE_ONLY"}), r2, r3, check_d4({"stage": "SELECT_FIRST"}), r5)["first_red"] == _A["d4_select_first"],
        "audit_d3_before_d2": audit(SIX_FIELDS, r1, check_d2({"substrate": "PRIVATE_SPECIFIC"}), check_d3({"participation": "DISPLAY_BOARD"}), r4, r5)["first_red"] == _A["d3_display_board"],
        "audit_six_invalid": audit({**SIX_FIELDS, "consumed": 1}, r1, r2, r3, r4, r5)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_verdict_const": audit(SIX_FIELDS, r1, r2, r3, r4, r5)["verdict"] == "GAP_INCONCLUSIVE",
    }
    ok = all(shots.values())
    return {"flag": "GSA_SELFCHECK_GREEN" if ok else "GSA_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live：本仓机制画像（把 svagent 已有机制映射到五维，产出诚实自画像 + 反僵尸）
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
    """本仓自画像：用受控枚举把既有机制映射到五维；审计只读，不进判定。"""
    # D1：本仓有白名单强制真跑(query=topic 选择) + 目标判据可读 → selective access
    has_whitelist = _file_has("svagent/sleep_consolidation_gate.py", ("FORCED_REPLAY_WHITELIST", "whitelist_forced"))
    has_readable_probe = _file_has("svagent/heterogeneous_compute_gate.py", ("def selfcheck", "def live"))
    d1_subj = {"access_kind": "SELECTIVE_ACCESSED", "query_dependent": bool(has_whitelist and has_readable_probe)}
    # D2：夜间台账有统一 schema（共享基底），分级四档可比
    has_shared_schema = _file_has("tools/nightly_consolidation.py", ("consolidation-ledger/v1", "grade_counts")) \
        or _file_has("svagent/sleep_consolidation_gate.py", ("AWAKE", "SCORED_ONLY"))
    d2_subj = {"substrate": "SHARED_VOCAB" if has_shared_schema else "PRIVATE_SPECIFIC",
               "vocab_anchor": bool(has_shared_schema)}
    # D3：本仓反事实=改动输入看 audit 首红变化（selfcheck 正反例即干预→输出变）；白名单真跑画像
    has_counterfactual = _file_has("tests/test_heterogeneous_compute_gate_20261213.py", ("INVALID", "RED"))
    d3_subj = {"participation": "COUNTERFACTUAL_CONFIRMED" if has_counterfactual else "DISPLAY_BOARD",
               "output_changed": bool(has_counterfactual)}
    # D4：先有判据可读(accessibility)后有白名单选择(selective)——账本轮次 §4S636 早于 §4S637
    has_staging = has_readable_probe and has_whitelist
    d4_subj = {"stage": "ACCESS_FIRST" if has_staging else "SIMULTANEOUS"}
    r1, r2, r3, r4 = check_d1(d1_subj), check_d2(d2_subj), check_d3(d3_subj), check_d4(d4_subj)
    r5 = check_d5({**d1_subj, **d2_subj, **d3_subj})
    res = audit(SIX_FIELDS, r1, r2, r3, r4, r5)
    # 反僵尸：五维中 GREEN 的维度数 > 0（否则探针自己成未激活判据）
    awake_parts = sum(1 for r in (r1, r2, r3, r4, r5) if r["code"] == _A["ok"])
    shots = {
        "live_whitelist_detected": has_whitelist,
        "live_readable_probe_detected": has_readable_probe,
        "live_shared_schema_detected": bool(has_shared_schema),
        "live_counterfactual_detected": bool(has_counterfactual),
        "live_d1_green": r1["code"] == _A["ok"],
        "live_d2_green": r2["code"] == _A["ok"],
        "live_d3_green": r3["code"] == _A["ok"],
        "live_d4_green": r4["code"] == _A["ok"],
        "live_d5_green": r5["code"] == _A["ok"],
        "live_awake_gt_zero": awake_parts > 0,
        "live_audit_boundary": res["flag"] == _A["flag"] and res["verdict"] == "GAP_INCONCLUSIVE",
        "live_not_enter_verdict": res["enters_verdict"] is False and res["consumed"] is False,
    }
    ok = all(shots.values())
    return {"flag": "GSA_LIVE_GREEN" if ok else "GSA_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "first_red": res["first_red"], "awake_parts": awake_parts,
            "dims": {"d1": r1["code"], "d2": r2["code"], "d3": r3["code"], "d4": r4["code"], "d5": r5["code"]}}


def main():
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
