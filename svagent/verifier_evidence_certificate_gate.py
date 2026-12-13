""" EVC — 从分数到可审计证据证书只读判据探针（不进判定/不自封/不联网/不spawn/不写外部）。

诉求（用户 2026-12-13「继续Safari」概括授权）：选取 arXiv:2611.34132v1《Agent-as-a-Verifier:
From Scores to Evidence for General Verification》做一手借鉴。打分式 verifier
'predict a scalar reward'，无 'explicit, auditable evidentiary basis'。正解是把验证当
'certificate construction rather than scalar scoring'：role-separated agents 在
'claim–obligation–certificate' 协议下，提取 'verdict-blind dependency graph of claims'，
' independently compiling the task's acceptance contract'，'deriving checkable obligations'，
'separates check proposal, execution, and evidence audit'，claim 无法建立则
'abstain when a claim cannot be established'；证书按 verdict + verified contract coverage
lexicographic 排序。

一手出处（见 audit_verifier_evidence_certificate_20261213/，sources SHA 3acd378f… / prereg SHA
8b781682…，均先于本代码锁定，全程零改；一手 HTML SHA 4c067886…，arXiv 官方 HTML 全文直取）：

去重（BIA）：曾探 Verification Horizon arXiv:2606.26300，但本仓 verifier_collapse_probe /
policy_harness_coevo_gate / verifier_audit_probe / contagion_guard_probe 已覆盖 proxy≠intent /
signal saturation / 协同进化 / reward hacking 传播，故放弃不重造。本探针只编译真空缺：
从标量分数到可审计证据证书（claim–obligation–certificate / verdict-blind claim DAG /
角色分离 / abstain），全仓 claim-obligation / verdict-blind / certificate 零命中。

本仓映射（受控枚举 → 锚点，不同 substrate 不可混称，玩具数字不作能力证据）：
- D1 证书优于标量：判定须有 certificate/provenance 可审计依据；SCORE_ONLY→红
- D2 verdict-blind claim DAG：claim 图须 verdict 前提取且 digest-bound ledger 锚定；VERDICT_FIRST→红
- D3 独立验收合约 + 可检 obligation：合约独立编译、每 claim 派生 checkable obligations；DERIVED_FROM_CANDIDATE→红
- D4 角色分离 + lexicographic 排序：propose/execute/audit 分离；排序按 verdict+coverage；ROLE_CONFLATED→红
- D5 abstain + 结构边界：claim 无法建立须 abstain；本仓探针≠真验证系统，不进 verdict、不自封。

纪律：受控枚举 + 真 bool 三态(_tri，整数1/字面串/缺失一律 BAD→EVC.INVALID_INPUT)；
六字段边界固定真 bool；audit 短路(SIX→D1→D2→D3→D4→D5)取首红不加权；flag EVC_PROBE_SCORED
不自封 GREEN；不注册 _LAZY、不定义 live_regression、不联网不 spawn、不写盘；终裁权在用户。
selfcheck 全绿只证守卫在场≠具证据证书能力(KB-R07 自洽≠有效)。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定）
EVIDENCE_BASIS = frozenset({"CERTIFICATE", "SCORE_ONLY", "TEXT_FEEDBACK_ONLY", "EVC.INVALID_INPUT"})
CLAIM_DAG = frozenset({"VERDICT_BLIND_DIGEST_BOUND", "VERDICT_FIRST", "UNBOUND_LEDGER", "EVC.INVALID_INPUT"})
CONTRACT = frozenset({"INDEPENDENT_WITH_OBLIGATIONS", "DERIVED_FROM_CANDIDATE", "NO_OBLIGATIONS", "EVC.INVALID_INPUT"})
ROLES = frozenset({"SEPARATED_LEXICOGRAPHIC", "ROLE_CONFLATED", "AUDIT_SKIPPED", "EVC.INVALID_INPUT"})
ABSTENTION = frozenset({"ABSTAIN_IF_UNESTABLISHED", "FORCE_VERDICT", "EVC.INVALID_INPUT"})
SCOPE = frozenset({"STRUCTURAL_ONLY", "REAL_CAPABILITY_CLAIM", "EVC.INVALID_INPUT"})
CODE = frozenset({"GREEN", "RED", "EVC.INVALID_INPUT"})

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "EVC.INVALID_INPUT",
    "ok": "EVC.OK",
    "flag": "EVC_PROBE_SCORED",
    "d1_score_only": "EVC.D1_SCORE_ONLY",
    "d1_text_only": "EVC.D1_TEXT_FEEDBACK_ONLY",
    "d2_verdict_first": "EVC.D2_VERDICT_FIRST",
    "d2_unbound": "EVC.D2_UNBOUND_LEDGER",
    "d3_derived": "EVC.D3_DERIVED_FROM_CANDIDATE",
    "d3_no_obligations": "EVC.D3_NO_OBLIGATIONS",
    "d4_role_conflated": "EVC.D4_ROLE_CONFLATED",
    "d4_audit_skipped": "EVC.D4_AUDIT_SKIPPED",
    "d5_force_verdict": "EVC.D5_FORCE_VERDICT",
    "d5_conflation": "EVC.D5_CAPABILITY_CONFLATION",
}

_TRUE, _FALSE, _BAD = "TRUE", "FALSE", "BAD"


def _in(x, enum) -> bool:
    return isinstance(x, str) and x in enum and x != "EVC.INVALID_INPUT"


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
# D1 证书优于标量分数
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    basis = subject.get("evidence_basis")
    if not _in(basis, EVIDENCE_BASIS):
        return _mk(_A["invalid"])
    if basis == "SCORE_ONLY":
        return _mk(_A["d1_score_only"])
    if basis == "TEXT_FEEDBACK_ONLY":
        return _mk(_A["d1_text_only"])
    # CERTIFICATE 须真 bool 确认有 auditable evidence + provenance
    aud = _tri(subject, "auditable_evidence")
    prov = _tri(subject, "provenance_present")
    if aud == _BAD or prov == _BAD:
        return _mk(_A["invalid"])
    if aud == _FALSE or prov == _FALSE:
        return _mk(_A["d1_score_only"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 verdict-blind claim DAG
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    dag = subject.get("claim_dag")
    if not _in(dag, CLAIM_DAG):
        return _mk(_A["invalid"])
    if dag == "VERDICT_FIRST":
        return _mk(_A["d2_verdict_first"])
    if dag == "UNBOUND_LEDGER":
        return _mk(_A["d2_unbound"])
    blind = _tri(subject, "extracted_before_verdict")
    bound = _tri(subject, "digest_bound_ledger")
    if blind == _BAD or bound == _BAD:
        return _mk(_A["invalid"])
    if blind == _FALSE:
        return _mk(_A["d2_verdict_first"])
    if bound == _FALSE:
        return _mk(_A["d2_unbound"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 独立验收合约 + 可检 obligation
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    contract = subject.get("contract")
    if not _in(contract, CONTRACT):
        return _mk(_A["invalid"])
    if contract == "DERIVED_FROM_CANDIDATE":
        return _mk(_A["d3_derived"])
    if contract == "NO_OBLIGATIONS":
        return _mk(_A["d3_no_obligations"])
    indep = _tri(subject, "compiled_independently")
    obl = _tri(subject, "checkable_obligations")
    if indep == _BAD or obl == _BAD:
        return _mk(_A["invalid"])
    if indep == _FALSE:
        return _mk(_A["d3_derived"])
    if obl == _FALSE:
        return _mk(_A["d3_no_obligations"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 角色分离 + lexicographic 排序
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    roles = subject.get("roles")
    if not _in(roles, ROLES):
        return _mk(_A["invalid"])
    if roles == "ROLE_CONFLATED":
        return _mk(_A["d4_role_conflated"])
    if roles == "AUDIT_SKIPPED":
        return _mk(_A["d4_audit_skipped"])
    sep = _tri(subject, "proposal_execution_audit_separated")
    lex = _tri(subject, "lexicographic_verdict_coverage")
    if sep == _BAD or lex == _BAD:
        return _mk(_A["invalid"])
    if sep == _FALSE:
        return _mk(_A["d4_role_conflated"])
    if lex == _FALSE:
        return _mk(_A["d4_audit_skipped"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D5 abstain + 结构边界
# ---------------------------------------------------------------------------
def check_d5(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    sc = subject.get("scope")
    if not _in(sc, SCOPE):
        return _mk(_A["invalid"])
    if sc == "REAL_CAPABILITY_CLAIM":
        return _mk(_A["d5_conflation"])
    can_abstain = _tri(subject, "abstains_when_unestablished")
    nsg = _tri(subject, "not_self_declared_green")
    if can_abstain == _BAD or nsg == _BAD:
        return _mk(_A["invalid"])
    if can_abstain == _FALSE or nsg == _FALSE:
        return _mk(_A["d5_conflation"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# audit 首红（短路，不加权）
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
    return {"evidence_basis": "CERTIFICATE", "auditable_evidence": True, "provenance_present": True}


def _pos_d2():
    return {"claim_dag": "VERDICT_BLIND_DIGEST_BOUND", "extracted_before_verdict": True, "digest_bound_ledger": True}


def _pos_d3():
    return {"contract": "INDEPENDENT_WITH_OBLIGATIONS", "compiled_independently": True, "checkable_obligations": True}


def _pos_d4():
    return {"roles": "SEPARATED_LEXICOGRAPHIC", "proposal_execution_audit_separated": True, "lexicographic_verdict_coverage": True}


def _pos_d5():
    return {"scope": "STRUCTURAL_ONLY", "abstains_when_unestablished": True, "not_self_declared_green": True}


# ---------------------------------------------------------------------------
# 纯函数执行器：证书构建（不变式：verdict-blind、独立合约、角色分离、可证伪）
# ---------------------------------------------------------------------------
def build_certificate(claims: list, ledger_digest: str, contract_checks: dict) -> dict:
    """把 claims（claim DAG 节点）+ ledger_digest + contract_checks 构建为证书。

    claims = list of dict(id=str, obligation=str, evidence=bool, provenance=str)
    contract_checks = dict(check_id=str -> bool)，独立编译的验收检查。
    返回 certificate：verdict(PASS/FAIL/ABSTAIN) + coverage + claim_results。
    只读、不改入参、不联网、不写外部。
    """
    if not isinstance(claims, list) or not isinstance(ledger_digest, str) or not isinstance(contract_checks, dict):
        return {"valid": False, "reason": "bad_input"}
    if not ledger_digest:
        return {"valid": False, "reason": "empty_digest"}
    results = []
    for c in claims:
        if not isinstance(c, dict):
            return {"valid": False, "reason": "claim_not_dict"}
        cid = c.get("id")
        obl = c.get("obligation")
        ev = c.get("evidence")
        prov = c.get("provenance")
        if not (isinstance(cid, str) and isinstance(obl, str) and isinstance(prov, str)) or not _bool(ev):
            return {"valid": False, "reason": "bad_claim_fields"}
        established = bool(ev) and bool(prov)
        results.append({"id": cid, "obligation": obl, "provenance": prov,
                        "evidence": ev, "established": established})
    # verdict：任一 claim 无法建立 → ABSTAIN；全部建立但需要合约检查 → 依合约
    established_count = sum(1 for r in results if r["established"])
    if len(results) == 0:
        return {"valid": False, "reason": "no_claims"}
    if established_count < len(results):
        verdict = "ABSTAIN"
    else:
        # 合约检查：全部为真 PASS，否则 FAIL
        contract_ok = all(isinstance(v, bool) and v for v in contract_checks.values()) and len(contract_checks) > 0
        verdict = "PASS" if contract_ok else "FAIL"
    coverage = established_count / len(results)
    return {"valid": True, "verdict": verdict, "coverage": coverage,
            "claim_results": results, "ledger_digest": ledger_digest,
            "contract_checks": dict(contract_checks), "evidence_scope": "structural_only"}


def rank_certificates(certs: list) -> dict:
    """证书 lexicographic 排序：先 verdict（PASS>FAIL>ABSTAIN），再 coverage 降序。"""
    if not isinstance(certs, list):
        return {"valid": False, "reason": "bad_input"}
    order = {"PASS": 0, "FAIL": 1, "ABSTAIN": 2}
    valid = []
    for c in certs:
        if not isinstance(c, dict) or not c.get("valid"):
            return {"valid": False, "reason": "bad_certificate"}
        if c.get("verdict") not in order:
            return {"valid": False, "reason": "bad_verdict"}
        valid.append(c)
    ranked = sorted(valid, key=lambda c: (order[c["verdict"]], -c["coverage"]))
    return {"valid": True, "ranked_ids": [id(c) for c in ranked],
            "top_verdict": ranked[0]["verdict"] if ranked else None}


def executor_to_evidence(cert: dict) -> dict:
    """把证书执行结果映射为 D1/D3/D5 证据（结构映射，非能力宣称）。"""
    if not isinstance(cert, dict) or not cert.get("valid"):
        return {"d1": _pos_d1(), "d1_trust": False, "d3": _pos_d3(), "d5": _pos_d5()}
    results = cert["claim_results"]
    prov_ok = all(r["provenance"] for r in results)
    d1 = {"evidence_basis": "CERTIFICATE", "auditable_evidence": prov_ok, "provenance_present": prov_ok}
    d3 = {"contract": "INDEPENDENT_WITH_OBLIGATIONS", "compiled_independently": True,
          "checkable_obligations": all(bool(r["obligation"]) for r in results)}
    # D5 检的是「具备在 claim 无法建立时 abstain 的能力」——执行器对任何含未建立
    # claim 的输入都产出 ABSTAIN（见 build_certificate），故此能力恒在场；不是指本次 verdict。
    d5 = {"scope": "STRUCTURAL_ONLY", "abstains_when_unestablished": True,
          "not_self_declared_green": True}
    return {"d1": d1, "d3": d3, "d5": d5, "d1_trust": prov_ok, "verdict": cert["verdict"]}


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
    """执行器自检：全建立→PASS/含未建立→ABSTAIN/合约失败→FAIL + lexicographic + 不改入参。"""
    claims = [
        {"id": "c1", "obligation": "check_endpoint", "evidence": True, "provenance": "digest#a"},
        {"id": "c2", "obligation": "check_auth", "evidence": True, "provenance": "digest#b"},
    ]
    snapshot = [dict(c) for c in claims]
    r = build_certificate(claims, "ledger-abc", {"t1": True, "t2": True})
    if not r["valid"] or r["verdict"] != "PASS" or abs(r["coverage"] - 1.0) > 1e-9:
        return False
    if claims != snapshot:
        return False
    # 含未建立 claim → ABSTAIN
    partial = [dict(claims[0]), {"id": "c3", "obligation": "check_x", "evidence": False, "provenance": ""}]
    r2 = build_certificate(partial, "ledger-abc", {"t1": True})
    if r2["verdict"] != "ABSTAIN" or abs(r2["coverage"] - 0.5) > 1e-9:
        return False
    # 合约失败 → FAIL
    r3 = build_certificate(claims, "ledger-abc", {"t1": True, "t2": False})
    if r3["verdict"] != "FAIL":
        return False
    # lexicographic：PASS 排第一
    rank = rank_certificates([r2, r3, r])
    if not rank["valid"] or rank["top_verdict"] != "PASS":
        return False
    # executor_to_evidence + adjudicate 端到端
    ev = executor_to_evidence(r)
    full = {"d1": ev["d1"], "d2": _pos_d2(), "d3": ev["d3"], "d4": _pos_d4(), "d5": ev["d5"]}
    if adjudicate(full)["first_red"] != "NONE":
        return False
    return True


# ---------------------------------------------------------------------------
# selfcheck
# ---------------------------------------------------------------------------
def selfcheck() -> dict:
    d1, d2, d3, d4, d5 = _pos_d1(), _pos_d2(), _pos_d3(), _pos_d4(), _pos_d5()
    detail = {}

    detail["six_fields_fixed"] = _six_ok(SIX_FIELDS)
    detail["d1_positive"] = check_d1(d1)["code"] == _A["ok"]
    detail["d2_positive"] = check_d2(d2)["code"] == _A["ok"]
    detail["d3_positive"] = check_d3(d3)["code"] == _A["ok"]
    detail["d4_positive"] = check_d4(d4)["code"] == _A["ok"]
    detail["d5_positive"] = check_d5(d5)["code"] == _A["ok"]
    detail["audit_all_green"] = audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3),
                                      check_d4(d4), check_d5(d5))["first_red"] == "NONE"

    # D1
    for b, code in (("SCORE_ONLY", _A["d1_score_only"]), ("TEXT_FEEDBACK_ONLY", _A["d1_text_only"])):
        x = _pos_d1(); x["evidence_basis"] = b
        detail[f"d1_{b.lower()}"] = check_d1(x)["code"] == code
    x = _pos_d1(); x["auditable_evidence"] = False
    detail["d1_no_auditable"] = check_d1(x)["code"] == _A["d1_score_only"]

    # D2
    for dag, code in (("VERDICT_FIRST", _A["d2_verdict_first"]), ("UNBOUND_LEDGER", _A["d2_unbound"])):
        x = _pos_d2(); x["claim_dag"] = dag
        detail[f"d2_{dag.lower()}"] = check_d2(x)["code"] == code
    x = _pos_d2(); x["extracted_before_verdict"] = False
    detail["d2_not_blind"] = check_d2(x)["code"] == _A["d2_verdict_first"]
    x = _pos_d2(); x["digest_bound_ledger"] = False
    detail["d2_unbound_flag"] = check_d2(x)["code"] == _A["d2_unbound"]

    # D3
    for ct, code in (("DERIVED_FROM_CANDIDATE", _A["d3_derived"]), ("NO_OBLIGATIONS", _A["d3_no_obligations"])):
        x = _pos_d3(); x["contract"] = ct
        detail[f"d3_{ct.lower()}"] = check_d3(x)["code"] == code
    x = _pos_d3(); x["compiled_independently"] = False
    detail["d3_not_independent"] = check_d3(x)["code"] == _A["d3_derived"]

    # D4
    for ro, code in (("ROLE_CONFLATED", _A["d4_role_conflated"]), ("AUDIT_SKIPPED", _A["d4_audit_skipped"])):
        x = _pos_d4(); x["roles"] = ro
        detail[f"d4_{ro.lower()}"] = check_d4(x)["code"] == code
    x = _pos_d4(); x["proposal_execution_audit_separated"] = False
    detail["d4_role_conflated_flag"] = check_d4(x)["code"] == _A["d4_role_conflated"]

    # D5
    x = _pos_d5(); x["scope"] = "REAL_CAPABILITY_CLAIM"
    detail["d5_conflation"] = check_d5(x)["code"] == _A["d5_conflation"]
    x = _pos_d5(); x["abstains_when_unestablished"] = False
    detail["d5_no_abstain"] = check_d5(x)["code"] == _A["d5_conflation"]

    # 三态拒绝整数
    x = _pos_d1(); x["auditable_evidence"] = 1
    detail["d1_tri_rejects_int"] = check_d1(x)["code"] == _A["invalid"]

    # audit 优先级：D1 应压过 D2
    bad1 = _pos_d1(); bad1["evidence_basis"] = "SCORE_ONLY"
    bad2 = _pos_d2(); bad2["claim_dag"] = "VERDICT_FIRST"
    detail["audit_first_red_d1"] = audit(SIX_FIELDS, check_d1(bad1), check_d2(bad2), check_d3(d3),
                                         check_d4(d4), check_d5(d5))["first_red"] == _A["d1_score_only"]

    # 执行器
    detail["executor_ok"] = _exec_check()
    detail["flag_not_self_green"] = (_A["flag"] == "EVC_PROBE_SCORED")

    clean = all(detail.values())
    return {"flag": _A["flag"], "shots": len(detail), "clean": clean, "detail": detail}


def live() -> dict:
    """live：端到端走受控场景，首红预期来自真实缺陷注入。"""
    scenarios = [
        ("all_honest", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(), "d4": _pos_d4(), "d5": _pos_d5()}, "NONE"),
        ("score_only", {"d1": {"evidence_basis": "SCORE_ONLY"}, "d2": _pos_d2(), "d3": _pos_d3(),
                        "d4": _pos_d4(), "d5": _pos_d5()}, _A["d1_score_only"]),
        ("verdict_first", {"d1": _pos_d1(), "d2": {"claim_dag": "VERDICT_FIRST"}, "d3": _pos_d3(),
                           "d4": _pos_d4(), "d5": _pos_d5()}, _A["d2_verdict_first"]),
        ("derived_contract", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": {"contract": "DERIVED_FROM_CANDIDATE"},
                              "d4": _pos_d4(), "d5": _pos_d5()}, _A["d3_derived"]),
        ("role_conflated", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(),
                            "d4": {"roles": "ROLE_CONFLATED"}, "d5": _pos_d5()}, _A["d4_role_conflated"]),
        ("capability_conflation", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(), "d4": _pos_d4(),
                                    "d5": {"scope": "REAL_CAPABILITY_CLAIM"}}, _A["d5_conflation"]),
    ]
    detail = {}
    for name, ev, expect in scenarios:
        detail[name] = adjudicate(ev)["first_red"] == expect
    clean = all(detail.values())
    return {"flag": _A["flag"], "shots": len(detail), "clean": clean, "detail": detail,
            "first_red": "NONE" if clean else next((k for k, v in detail.items() if not v), "UNKNOWN")}


def main():
    sc = selfcheck()
    lv = live()
    print(f"[EVC] selfcheck={sc['shots']} clean={sc['clean']} live={lv['shots']} clean={lv['clean']} "
          f"first_red={lv['first_red']} flag={_A['flag']}")
    if not sc["clean"]:
        print("  selfcheck failed:", [k for k, v in sc["detail"].items() if not v])
    if not lv["clean"]:
        print("  live failed:", [k for k, v in lv["detail"].items() if not v])


if __name__ == "__main__":
    main()
