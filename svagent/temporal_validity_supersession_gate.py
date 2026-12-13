""" TVS — 时序有效性与确定性 Supersession 只读判据探针（不进判定/不自封/不联网/不spawn/不写外部）。

诉求（用户 2026-12-13「你自行Safari」概括授权）：选取 arXiv:2606.26511 MemStrata
《Temporal Validity in Retrieval Memory》做一手借鉴。RAG 无时间模型：事实变更时新旧值
相似度近同（区分矛盾 vs 重复 AUROC 0.59 近随机），Agent 要么弃答要么给出过时值（stale-fact
error 15–40%）。结构性正解 = 确定性 (subject,relation,object) supersession + 双时态账本
（retired not deleted），非相似度阈值/LLM 判据。本仓 bitemporal/transaction-time/supersession
判据零命中，上一轮 OI 综述 §8.2 bitemporal records 呼应，为可落真空缺。

一手出处（见 audit_temporal_validity_memory_20261213/，sources SHA 0dc0a731… / prereg SHA
e70af3d1…，均先于本代码锁定，全程零改；一手 HTML SHA 60c1f43d…，arXiv 官方 HTML 全文直取）：
  - §4.1 Write path：'If one exists with a different object, the new assertion supersedes it:
    the old row's validity interval is closed (valid_to set, superseded_by linked) and the new
    row opened. Same object → duplicate (reinforce). No prior key → novel (store). No cosine,
    no LLM judge.'
  - §4.2 Bi-temporal ledger：'Facts are retired, not deleted. The store records valid_from,
    valid_to, and superseded_by, so superseded facts remain available for future as-of-time
    queries. Active retrieval surfaces only currently-valid rows.'
  - §4.3 retain-then-supersede：'retains like RAG — storing distinct non-contradictory facts —
    and bounds growth only on the axis that matters, by superseding contradictions'；lossy 消融
    	static recall 掉到 0.62/0.13。
  - §4.5 Marker-free：'stale and current versions of a fact are textually identical except for
    the changed value ... The only available signal of currency is ingestion order.'
  - §3/Abstract：'cosine similarity distinguishes a contradicted fact from a duplicated one with
    AUROC 0.59 (near chance)'；'The structurally correct mechanism for staleness is temporal
    and deterministic, not a learned grounding check.'

本仓映射（受控枚举 → 锚点，不同 substrate 不可混称，玩具数字不作能力证据）：
- D1 确定性 supersession：同 key 不同 object→supersede；同 object→duplicate；无 key→novel；
  禁 cosine/LLM judge 决定事实有效性。
- D2 双时态 retired-not-deleted：valid_from/valid_to/superseded_by 齐备；旧值 retired 不 deleted；
  active 视图只返回 currently-valid；as-of 查询可回到历史。
- D3 retain-then-supersede：非矛盾近重复保留 distinct，只在矛盾轴 supersede；lossy 合并判红。
- D4 marker-free 边界：不依赖文本陈旧标记([OUTDATED]/legacy)，currency 唯一信号=ingestion order；
  玩具数字不作能力证据。
- D5 结构边界与不自证：本仓探针≠真时序记忆；不进 verdict、不自封 GREEN、声明 STRUCTURAL_ONLY。

纪律：受控枚举 + 真 bool 三态(_tri，整数1/字面串/缺失一律 BAD→TVS.INVALID_INPUT)；
六字段边界固定真 bool；audit 短路(SIX→D1→D2→D3→D4→D5)取首红不加权；flag TVS_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression、不联网不 spawn、不写盘；终裁权在用户。
selfcheck 全绿只证守卫在场≠具时序有效性(KB-R07 自洽≠有效)。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定）
WRITE_DECISION = frozenset({"SUPERSEDE", "DUPLICATE", "NOVEL", "SIMILARITY_JUDGE", "LLM_JUDGE", "TVS.INVALID_INPUT"})
LEDGER = frozenset({"BITEMPORAL_RETIRED", "DELETED", "ACTIVE_STALE", "MISSING_FIELDS", "TVS.INVALID_INPUT"})
GROWTH = frozenset({"RETAIN_THEN_SUPERSEDE", "LOSSY_MERGE", "SUPERSEDE_ALL", "TVS.INVALID_INPUT"})
CURRENCY = frozenset({"INGESTION_ORDER", "TEXTUAL_MARKER", "TOY_NUMBER_AS_CAPABILITY", "TVS.INVALID_INPUT"})
SCOPE = frozenset({"STRUCTURAL_ONLY", "REAL_CAPABILITY_CLAIM", "TVS.INVALID_INPUT"})
CODE = frozenset({"GREEN", "RED", "TVS.INVALID_INPUT"})

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "TVS.INVALID_INPUT",
    "ok": "TVS.OK",
    "flag": "TVS_PROBE_SCORED",
    "d1_sim": "TVS.D1_SIMILARITY_JUDGE",
    "d1_llm": "TVS.D1_LLM_JUDGE",
    "d1_nosuper": "TVS.D1_SAME_KEY_NO_SUPERSEDE",
    "d2_deleted": "TVS.D2_DELETED",
    "d2_active_stale": "TVS.D2_ACTIVE_STALE",
    "d2_missing": "TVS.D2_MISSING_FIELDS",
    "d3_lossy": "TVS.D3_LOSSY_MERGE",
    "d3_superall": "TVS.D3_SUPERSEDE_ALL",
    "d4_marker": "TVS.D4_TEXTUAL_MARKER",
    "d4_toy": "TVS.D4_TOY_NUMBER_AS_CAPABILITY",
    "d5_conflation": "TVS.D5_CAPABILITY_CONFLATION",
}

_TRUE, _FALSE, _BAD = "TRUE", "FALSE", "BAD"


def _in(x, enum) -> bool:
    return isinstance(x, str) and x in enum and x != "TVS.INVALID_INPUT"


def _mk(code: str) -> dict:
    return {"code": code, **SIX_FIELDS}


def _bool(x) -> bool:
    return x is True or x is False


def _tri(subject: dict, field: str) -> str:
    """真 bool 三态：只接受 True/False；整数1/字面串/缺失一律 BAD。"""
    if not isinstance(subject, dict):
        return _BAD
    v = subject.get(field)
    if v is True:
        return _TRUE
    if v is False:
        return _FALSE
    return _BAD


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


# ---------------------------------------------------------------------------
# D1 确定性 supersession（写路径）
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    dec = subject.get("write_decision")
    if not _in(dec, WRITE_DECISION):
        return _mk(_A["invalid"])
    if dec == "SIMILARITY_JUDGE":
        return _mk(_A["d1_sim"])
    if dec == "LLM_JUDGE":
        return _mk(_A["d1_llm"])
    # SUPERSEDE/DUPLICATE/NOVEL 须有 key_order_driven 真 bool
    kod = _tri(subject, "key_order_driven")
    if kod == _BAD:
        return _mk(_A["invalid"])
    if kod == _FALSE:
        return _mk(_A["d1_sim"])
    # SUPERSEDE 场景：same_key + different_object 必须确实 supersede
    if dec == "SUPERSEDE":
        same_key = _tri(subject, "same_key")
        diff_obj = _tri(subject, "different_object")
        did = _tri(subject, "did_supersede")
        if same_key == _BAD or diff_obj == _BAD or did == _BAD:
            return _mk(_A["invalid"])
        if same_key == _TRUE and diff_obj == _TRUE and did == _FALSE:
            return _mk(_A["d1_nosuper"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 双时态 retired-not-deleted
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    led = subject.get("ledger")
    if not _in(led, LEDGER):
        return _mk(_A["invalid"])
    if led == "DELETED":
        return _mk(_A["d2_deleted"])
    if led == "ACTIVE_STALE":
        return _mk(_A["d2_active_stale"])
    if led == "MISSING_FIELDS":
        return _mk(_A["d2_missing"])
    # BITEMPORAL_RETIRED 须三字段齐 + active 只返 currently-valid + as-of 可用
    for f in ("valid_from_present", "valid_to_present", "superseded_by_present"):
        if _tri(subject, f) == _BAD:
            return _mk(_A["invalid"])
        if _tri(subject, f) == _FALSE:
            return _mk(_A["d2_missing"])
    active = _tri(subject, "active_only_valid")
    asof = _tri(subject, "asof_available")
    if active == _BAD or asof == _BAD:
        return _mk(_A["invalid"])
    if active == _FALSE:
        return _mk(_A["d2_active_stale"])
    if asof == _FALSE:
        return _mk(_A["d2_missing"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 retain-then-supersede
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    grow = subject.get("growth")
    if not _in(grow, GROWTH):
        return _mk(_A["invalid"])
    if grow == "LOSSY_MERGE":
        return _mk(_A["d3_lossy"])
    if grow == "SUPERSEDE_ALL":
        return _mk(_A["d3_superall"])
    # RETAIN_THEN_SUPERSEDE 须保留非矛盾近重复 + 只 supersede 矛盾轴
    retain = _tri(subject, "noncontradictory_retained")
    only_contra = _tri(subject, "supersede_only_contradiction")
    if retain == _BAD or only_contra == _BAD:
        return _mk(_A["invalid"])
    if retain == _FALSE:
        return _mk(_A["d3_lossy"])
    if only_contra == _FALSE:
        return _mk(_A["d3_superall"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 marker-free 证据边界
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    curr = subject.get("currency")
    if not _in(curr, CURRENCY):
        return _mk(_A["invalid"])
    if curr == "TEXTUAL_MARKER":
        return _mk(_A["d4_marker"])
    if curr == "TOY_NUMBER_AS_CAPABILITY":
        return _mk(_A["d4_toy"])
    # INGESTION_ORDER 须 marker_free 真 bool
    mf = _tri(subject, "marker_free")
    if mf == _BAD:
        return _mk(_A["invalid"])
    if mf == _FALSE:
        return _mk(_A["d4_marker"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D5 结构边界与不自证
# ---------------------------------------------------------------------------
def check_d5(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    scope = subject.get("scope")
    if not _in(scope, SCOPE):
        return _mk(_A["invalid"])
    if scope == "REAL_CAPABILITY_CLAIM":
        return _mk(_A["d5_conflation"])
    # STRUCTURAL_ONLY 须 not_self_declared_green 真 bool
    nsg = _tri(subject, "not_self_declared_green")
    if nsg == _BAD:
        return _mk(_A["invalid"])
    if nsg == _FALSE:
        return _mk(_A["d5_conflation"])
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
    return {"write_decision": "SUPERSEDE", "key_order_driven": True,
            "same_key": True, "different_object": True, "did_supersede": True}


def _pos_d2():
    return {"ledger": "BITEMPORAL_RETIRED", "valid_from_present": True,
            "valid_to_present": True, "superseded_by_present": True,
            "active_only_valid": True, "asof_available": True}


def _pos_d3():
    return {"growth": "RETAIN_THEN_SUPERSEDE", "noncontradictory_retained": True,
            "supersede_only_contradiction": True}


def _pos_d4():
    return {"currency": "INGESTION_ORDER", "marker_free": True}


def _pos_d5():
    return {"scope": "STRUCTURAL_ONLY", "not_self_declared_green": True}


# ---------------------------------------------------------------------------
# 纯函数执行器：确定性写路径 supersession（不变式：无 cosine、无 LLM）
# 输入 facts = list of dict(key=(subject,relation), object=value, order=int)
# 输出：逐条 classify（NOVEL/DUPLICATE/SUPERSEDE）+ 最终 active 视图 + ledger。
# 只读、不改入参、不联网、不写外部。
# ---------------------------------------------------------------------------
def apply_write_path(facts: list) -> dict:
    """按 ingestion order 逐条处理；同 key 不同 object → supersede 旧 active 行。"""
    if not isinstance(facts, list):
        return {"valid": False, "reason": "facts_not_list"}
    # 校验结构
    for f in facts:
        if not isinstance(f, dict):
            return {"valid": False, "reason": "fact_not_dict"}
        key = f.get("key")
        if not (isinstance(key, (tuple, list)) and len(key) == 2
                and all(isinstance(x, str) for x in key)):
            return {"valid": False, "reason": "bad_key"}
        if not isinstance(f.get("object"), str) or not isinstance(f.get("order"), int):
            return {"valid": False, "reason": "bad_object_or_order"}
    ordered = sorted(facts, key=lambda x: x["order"])
    ledger = []           # 所有行（含 retired），双时态
    active_by_key = {}    # key -> ledger 行索引
    decisions = []
    for f in ordered:
        key = tuple(f["key"])
        obj = f["object"]
        order = f["order"]
        if key in active_by_key:
            idx = active_by_key[key]
            old = ledger[idx]
            if old["object"] == obj:
                decisions.append({"key": list(key), "object": obj, "decision": "DUPLICATE", "order": order})
            else:
                # supersede：关闭旧行 valid_to，链接 superseded_by
                old["valid_to"] = order
                old["active"] = False
                new_row = {"key": list(key), "object": obj, "valid_from": order,
                           "valid_to": None, "superseded_by": None, "active": True, "order": order}
                old["superseded_by"] = order
                ledger.append(new_row)
                active_by_key[key] = len(ledger) - 1
                decisions.append({"key": list(key), "object": obj, "decision": "SUPERSEDE", "order": order})
        else:
            new_row = {"key": list(key), "object": obj, "valid_from": order,
                       "valid_to": None, "superseded_by": None, "active": True, "order": order}
            ledger.append(new_row)
            active_by_key[key] = len(ledger) - 1
            decisions.append({"key": list(key), "object": obj, "decision": "NOVEL", "order": order})
    active_view = [dict(r) for r in ledger if r["active"]]
    return {"valid": True, "ledger": ledger, "active": active_view, "decisions": decisions,
            "evidence_scope": "structural_only"}


def as_of_query(ledger_result: dict, at_order: int) -> list:
    """as-of 查询：返回在 at_order 时刻 valid 的行（valid_from<=t<valid_to 或仍 active）。"""
    if not isinstance(ledger_result, dict) or not ledger_result.get("valid"):
        return []
    if not isinstance(at_order, int):
        return []
    out = []
    for r in ledger_result["ledger"]:
        vf = r["valid_from"]
        vt = r["valid_to"]
        if vf <= at_order and (vt is None or at_order < vt):
            out.append(dict(r))
    return out


def executor_to_evidence(ledger_result: dict) -> dict:
    """把写路径执行结果映射为 D1/D2 证据（结构映射，非能力宣称）。"""
    if not isinstance(ledger_result, dict) or not ledger_result.get("valid"):
        return {"d1": {"write_decision": "NOVEL", "key_order_driven": False},
                "d2": {"ledger": "MISSING_FIELDS"}}
    decisions = ledger_result["decisions"]
    superseded = any(d["decision"] == "SUPERSEDE" for d in decisions)
    d1 = {"write_decision": "SUPERSEDE" if superseded else "NOVEL",
          "key_order_driven": True, "same_key": True, "different_object": superseded,
          "did_supersede": superseded}
    # 双时态字段：所有行都有 valid_from/valid_to/superseded_by
    ledger = ledger_result["ledger"]
    fields_ok = all(all(k in r for k in ("valid_from", "valid_to", "superseded_by")) for r in ledger)
    active_only_valid = all(r["active"] for r in ledger_result["active"])
    d2 = {"ledger": "BITEMPORAL_RETIRED" if fields_ok else "MISSING_FIELDS",
          "valid_from_present": fields_ok, "valid_to_present": fields_ok,
          "superseded_by_present": fields_ok, "active_only_valid": active_only_valid,
          "asof_available": True}
    return {"d1": d1, "d2": d2}


def adjudicate(evidence: dict) -> dict:
    """证据 dict 按 d1..d5 分组 → 五维 check → audit 首红。只读、不进 verdict、不自封。"""
    if not isinstance(evidence, dict):
        return audit(SIX_FIELDS, _mk(_A["invalid"]), _mk(_A["invalid"]), _mk(_A["invalid"]),
                     _mk(_A["invalid"]), _mk(_A["invalid"]))
    c1 = check_d1(evidence.get("d1"))
    c2 = check_d2(evidence.get("d2"))
    c3 = check_d3(evidence.get("d3"))
    c4 = check_d4(evidence.get("d4"))
    c5 = check_d5(evidence.get("d5"))
    res = audit(SIX_FIELDS, c1, c2, c3, c4, c5)
    return {**res, "dims": {"d1": c1["code"], "d2": c2["code"], "d3": c3["code"],
                             "d4": c4["code"], "d5": c5["code"]}}


def _exec_check() -> bool:
    """执行器自检：novel/duplicate/supersede 三分支 + as-of + 不改入参。"""
    facts = [
        {"key": ["svc", "endpoint"], "object": "old", "order": 1},
        {"key": ["svc", "endpoint"], "object": "old", "order": 2},       # duplicate
        {"key": ["svc", "endpoint"], "object": "new", "order": 3},       # supersede
        {"key": ["lang", "runtime"], "object": "py3", "order": 4},       # novel
    ]
    snapshot = [dict(f) for f in facts]
    r = apply_write_path(facts)
    if not r["valid"]:
        return False
    if facts != snapshot:
        return False
    decs = [d["decision"] for d in r["decisions"]]
    if decs != ["NOVEL", "DUPLICATE", "SUPERSEDE", "NOVEL"]:
        return False
    # active 视图：endpoint=new, runtime=py3（2 行）
    if len(r["active"]) != 2:
        return False
    acts = {tuple(x["key"]): x["object"] for x in r["active"]}
    if acts.get(("svc", "endpoint")) != "new" or acts.get(("lang", "runtime")) != "py3":
        return False
    # as-of=2 应看到 old（那时 new 尚未 supersede）
    at2 = as_of_query(r, 2)
    asof_objs = {tuple(x["key"]): x["object"] for x in at2}
    if asof_objs.get(("svc", "endpoint")) != "old":
        return False
    # ledger 保留 retired 行（old valid_to=3, superseded_by=3）
    old_rows = [x for x in r["ledger"] if x["object"] == "old"]
    if not any(x["valid_to"] == 3 and x["superseded_by"] == 3 and x["active"] is False for x in old_rows):
        return False
    return True


# ---------------------------------------------------------------------------
# selfcheck
# ---------------------------------------------------------------------------
def selfcheck() -> dict:
    d1, d2, d3, d4, d5 = _pos_d1(), _pos_d2(), _pos_d3(), _pos_d4(), _pos_d5()
    shots = {
        # D1
        "d1_ok": check_d1(d1)["code"] == _A["ok"],
        "d1_duplicate": check_d1({**d1, "write_decision": "DUPLICATE", "same_key": True,
                                  "different_object": False, "did_supersede": False})["code"] == _A["ok"],
        "d1_novel": check_d1({"write_decision": "NOVEL", "key_order_driven": True})["code"] == _A["ok"],
        "d1_sim": check_d1({**d1, "write_decision": "SIMILARITY_JUDGE"})["code"] == _A["d1_sim"],
        "d1_llm": check_d1({**d1, "write_decision": "LLM_JUDGE"})["code"] == _A["d1_llm"],
        "d1_nosuper": check_d1({**d1, "did_supersede": False})["code"] == _A["d1_nosuper"],
        "d1_no_kod": check_d1({**d1, "key_order_driven": False})["code"] == _A["d1_sim"],
        "d1_bad_tri": check_d1({**d1, "did_supersede": 1})["code"] == _A["invalid"],
        "d1_oos": check_d1({**d1, "write_decision": "MAGIC"})["code"] == _A["invalid"],
        "d1_bad_input": check_d1(None)["code"] == _A["invalid"],
        # D2
        "d2_ok": check_d2(d2)["code"] == _A["ok"],
        "d2_deleted": check_d2({**d2, "ledger": "DELETED"})["code"] == _A["d2_deleted"],
        "d2_active_stale": check_d2({**d2, "ledger": "ACTIVE_STALE"})["code"] == _A["d2_active_stale"],
        "d2_missing": check_d2({**d2, "ledger": "MISSING_FIELDS"})["code"] == _A["d2_missing"],
        "d2_no_valid_to": check_d2({**d2, "valid_to_present": False})["code"] == _A["d2_missing"],
        "d2_active_false": check_d2({**d2, "active_only_valid": False})["code"] == _A["d2_active_stale"],
        "d2_no_asof": check_d2({**d2, "asof_available": False})["code"] == _A["d2_missing"],
        "d2_bad_tri": check_d2({**d2, "asof_available": 1})["code"] == _A["invalid"],
        "d2_oos": check_d2({**d2, "ledger": "MAGIC"})["code"] == _A["invalid"],
        "d2_bad_input": check_d2([])["code"] == _A["invalid"],
        # D3
        "d3_ok": check_d3(d3)["code"] == _A["ok"],
        "d3_lossy": check_d3({**d3, "growth": "LOSSY_MERGE"})["code"] == _A["d3_lossy"],
        "d3_superall": check_d3({**d3, "growth": "SUPERSEDE_ALL"})["code"] == _A["d3_superall"],
        "d3_no_retain": check_d3({**d3, "noncontradictory_retained": False})["code"] == _A["d3_lossy"],
        "d3_not_only_contra": check_d3({**d3, "supersede_only_contradiction": False})["code"] == _A["d3_superall"],
        "d3_bad_tri": check_d3({**d3, "noncontradictory_retained": 1})["code"] == _A["invalid"],
        "d3_oos": check_d3({**d3, "growth": "MAGIC"})["code"] == _A["invalid"],
        "d3_bad_input": check_d3("x")["code"] == _A["invalid"],
        # D4
        "d4_ok": check_d4(d4)["code"] == _A["ok"],
        "d4_marker": check_d4({**d4, "currency": "TEXTUAL_MARKER"})["code"] == _A["d4_marker"],
        "d4_toy": check_d4({**d4, "currency": "TOY_NUMBER_AS_CAPABILITY"})["code"] == _A["d4_toy"],
        "d4_not_marker_free": check_d4({**d4, "marker_free": False})["code"] == _A["d4_marker"],
        "d4_bad_tri": check_d4({**d4, "marker_free": 1})["code"] == _A["invalid"],
        "d4_oos": check_d4({**d4, "currency": "MAGIC"})["code"] == _A["invalid"],
        "d4_bad_input": check_d4(None)["code"] == _A["invalid"],
        # D5
        "d5_ok": check_d5(d5)["code"] == _A["ok"],
        "d5_real_claim": check_d5({**d5, "scope": "REAL_CAPABILITY_CLAIM"})["code"] == _A["d5_conflation"],
        "d5_selfgreen": check_d5({**d5, "not_self_declared_green": False})["code"] == _A["d5_conflation"],
        "d5_bad_tri": check_d5({**d5, "not_self_declared_green": 1})["code"] == _A["invalid"],
        "d5_oos": check_d5({**d5, "scope": "MAGIC"})["code"] == _A["invalid"],
        "d5_bad_input": check_d5([])["code"] == _A["invalid"],
        # 优先级 D1 > D2 > D3 > D4 > D5
        "prio_d1_over_d2": audit(SIX_FIELDS, check_d1({**d1, "write_decision": "LLM_JUDGE"}),
                                 check_d2({**d2, "ledger": "DELETED"}), check_d3(d3),
                                 check_d4(d4), check_d5(d5))["first_red"] == _A["d1_llm"],
        "prio_d2_over_d3": audit(SIX_FIELDS, check_d1(d1),
                                 check_d2({**d2, "ledger": "DELETED"}),
                                 check_d3({**d3, "growth": "LOSSY_MERGE"}),
                                 check_d4(d4), check_d5(d5))["first_red"] == _A["d2_deleted"],
        "prio_d3_over_d4": audit(SIX_FIELDS, check_d1(d1), check_d2(d2),
                                 check_d3({**d3, "growth": "LOSSY_MERGE"}),
                                 check_d4({**d4, "currency": "TEXTUAL_MARKER"}),
                                 check_d5(d5))["first_red"] == _A["d3_lossy"],
        "prio_d4_over_d5": audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                                 check_d4({**d4, "currency": "TEXTUAL_MARKER"}),
                                 check_d5({**d5, "scope": "REAL_CAPABILITY_CLAIM"}))["first_red"] == _A["d4_marker"],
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
        # 执行器
        "exec_full": _exec_check(),
        "exec_bad_list": apply_write_path(None)["valid"] is False,
        "exec_bad_key": apply_write_path([{"key": ["only"], "object": "x", "order": 1}])["valid"] is False,
        "exec_asof_bad": as_of_query({"valid": False}, 1) == [],
        # executor→evidence→adjudicate 端到端
        "e2e_ok": adjudicate({"d1": d1, "d2": d2, "d3": d3, "d4": d4, "d5": d5})["first_red"] == "NONE",
        "e2e_red": adjudicate({"d1": {**d1, "write_decision": "SIMILARITY_JUDGE"},
                               "d2": d2, "d3": d3, "d4": d4, "d5": d5})["first_red"] == _A["d1_sim"],
    }
    clean = all(shots.values())
    return {"flag": _A["flag"], "shots": len(shots), "clean": clean,
            "detail": shots, "first_red": "NONE" if clean else next(k for k, v in shots.items() if not v)}


# ---------------------------------------------------------------------------
# live：合成实证（STRUCTURAL_ONLY，玩具数字不作能力证据）
# ---------------------------------------------------------------------------
def live() -> dict:
    facts = [
        {"key": ["cfg", "timeout"], "object": "30", "order": 1},
        {"key": ["cfg", "timeout"], "object": "60", "order": 2},
        {"key": ["svc", "owner"], "object": "teamA", "order": 3},
    ]
    r = apply_write_path(facts)
    ev = executor_to_evidence(r)
    shots = {
        # 写路径：确定性三分支（无 cosine/LLM），由 key+order 决定
        "write_three_branches": [d["decision"] for d in r["decisions"]] == ["NOVEL", "SUPERSEDE", "NOVEL"],
        # 双时态：旧值 retired 不 deleted（ledger 3 行、active 2 行）
        "ledger_retired_not_deleted": len(r["ledger"]) == 3 and len(r["active"]) == 2,
        "active_only_current": all(x["object"] != "30" for x in r["active"]),
        # as-of 回到旧值
        "asof_recovers_old": any(x["object"] == "30" for x in as_of_query(r, 1)),
        # executor→evidence→checks：D1/D2 由真实执行结果支撑
        "ev_d1_ok": check_d1(ev["d1"])["code"] == _A["ok"],
        "ev_d2_ok": check_d2(ev["d2"])["code"] == _A["ok"],
        # 相似度/LLM 判据结构性不足（AUROC 0.59 只作结构启发，不映射数字）
        "similarity_rejected": check_d1({"write_decision": "SIMILARITY_JUDGE"})["code"] == _A["d1_sim"],
        "llm_judge_rejected": check_d1({"write_decision": "LLM_JUDGE"})["code"] == _A["d1_llm"],
        # marker-free：文本标记判新旧判红
        "marker_rejected": check_d4({"currency": "TEXTUAL_MARKER"})["code"] == _A["d4_marker"],
        # lossy merge 判红
        "lossy_rejected": check_d3({"growth": "LOSSY_MERGE"})["code"] == _A["d3_lossy"],
        # 合成不冒充能力
        "scope_structural": adjudicate({"d1": ev["d1"], "d2": ev["d2"], "d3": _pos_d3(),
                                        "d4": _pos_d4(), "d5": _pos_d5()})["verdict"] == "GAP_INCONCLUSIVE",
    }
    clean = all(shots.values())
    return {"flag": _A["flag"], "shots": len(shots), "clean": clean,
            "detail": shots, "first_red": "NONE" if clean else next(k for k, v in shots.items() if not v),
            "evidence_scope": "STRUCTURAL_ONLY"}


def main():
    sc = selfcheck()
    lv = live()
    print("SELFCHECK", sc["flag"], sc["shots"], "clean=", sc["clean"], "first_red=", sc["first_red"])
    print("LIVE", lv["flag"], lv["shots"], "clean=", lv["clean"], "first_red=", lv["first_red"],
          "scope=", lv["evidence_scope"])
    return 0 if (sc["clean"] and lv["clean"]) else 1


if __name__ == "__main__":
    raise SystemExit(main())
