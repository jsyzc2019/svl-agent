"""受控信任让步的谱系审计门禁 — 借鉴 formal-papers 的 megatheorem 机制编译成会判动作（§4S646）。

一手证据（见 audit_lean_elan_formalpapers_20261213/，sources SHA b1283598 / prereg SHA c1236521）：
  - S01 Formal Papers README（一手 raw.githubusercontent）：megatheorem = "a tagged declaration
    backed by a private Lean axiom (@[megatheorem], with transitive PaperLib dependents tagged
    @[megatheorem_corollary])"；"records the union of axiom dependencies across the paper in
    status.axioms"；"When a megatheorem is later proved, its axiom is discharged and downstream
    theorems automatically drop the dependency"；"any misformulation in a megatheorem statement
    is not caught by proof checking"。
  - S02 AGENTS.md（一手）：`lake exe axioms` "rejects sorryAx, Lean.ofReduceBool, Lean.trustCompiler,
    raw/unpaired axiom declarations, duplicate declaration names, and PaperLib transitive
    megatheorem dependents missing @[megatheorem_corollary]"；标准公理 propext/Classical.choice/
    Quot.sound；megatheorem 须 peer-reviewed 且 <8 conjuncts，禁 axiomatize 目标论文自身结果/
    open conjecture/arXiv-only preprint。

为什么是新牙（对比现有门禁，§9h 逐维比对见 prereg.already_covered）：
  proof_boundary_honesty 判"是否披露证明边界"；proof_claim_comparator 判"声明命题==实现命题"；
  proof_execution_integrity_probe 判 exhaustive/bounded/sampled 证明等级 + holds 先失败；
  assumption_lineage_gate 判"假设有效域收窄"；HADWIGER comparator 判"允许公理白名单"；
  verifier_evidence_certificate_gate 判"证据证书结构"。
  无一判『一个机器检查系统主动引入未证明私有公理（信任让步）换可检查性时，让步的
  引入-传播-记账-回收全生命周期谱系是否完整诚实』——本探针补这一真空缺。

五维机制（受控枚举→本仓锚点）：
  D1 declaration_paired：每个让步须有 tag + 私有公理背书 + 来源 peer-reviewed，禁裸 axiom/未配对/
      axiomatize 自身结果/open conjecture/arXiv-only；
  D2 transitive_closure_tagged：所有传递下游依赖须带 corollary tag，不得遗漏（missing tag = red）；
  D3 union_accounting_complete：顶层声明的 axiom 依赖清单须 == 实际传递闭包并集，不少报不多报；
  D4 discharge_propagates：让步被证明（discharge）后，下游须自动降级去掉该依赖，不得残留；
  D5 misformulation_risk_disclosed：让步陈述的误构不被 proof-check 捕获，须显式披露为风险。

编译纪律（prereg 先锁，实现不改判据）：
  - 受控枚举语义值，字面串→flag(R0)；真 bool 三态（只认 True/False）；
  - check_d1..d5 短路返回，audit() 首红序 SIX→D1→D2→D3→D4→D5，不事后加权（防 Goodhart）；
  - 纯函数执行器 simulate_concession_lifecycle：从让步声明 + 依赖边 + discharge 事件算出真实闭包、
      真实顶层并集、discharge 后残留；判据只比对声明与真实，不承诺数学正确/系统有效；
  - selfcheck + live 注入反例必红；不进 verdict、不自封 GREEN、不注册 _LAZY、不定义 live_regression、
     不联网不 spawn、不写外部；论文/项目内容不映射本仓判定、不作能力证据（KB-RSI07/STRUCT02）。

诚实边界：这是受控枚举编译的离散判据，属解释性离散化；只判"让步谱系的记账诚实性结构"，
不判形式化正确性、不判本仓、不替 formal-papers 背书其形式化无误（其官方自承 expect mistakes）。
终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "CAL.INVALID_INPUT",
    "ok": "CAL.OK",
    "flag": "CAL_PROBE_SCORED",
    "d1_unpaired": "CAL.D1_UNPAIRED_CONCESSION",
    "d1_forbidden_source": "CAL.D1_FORBIDDEN_SOURCE",
    "d2_untagged_dependent": "CAL.D2_UNTAGGED_DEPENDENT",
    "d3_underreported": "CAL.D3_UNDERREPORTED_UNION",
    "d3_overreported": "CAL.D3_OVERREPORTED_UNION",
    "d4_discharge_residue": "CAL.D4_DISCHARGE_RESIDUE",
    "d5_risk_undisclosed": "CAL.D5_RISK_UNDISCLOSED",
}

_TRUE, _FALSE, _BAD = "TRUE", "FALSE", "BAD"
_ENUM3 = frozenset({"pass", "fail", "partial"})
_SOURCE = frozenset({"peer_reviewed", "textbook_proof", "own_result", "open_conjecture", "arxiv_only"})
_TAG = frozenset({"paired", "raw_axiom", "unpaired"})


def _in(x, enum) -> bool:
    return isinstance(x, str) and x in enum and x != _A["invalid"]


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
# 纯函数执行器：从让步声明 + 依赖边 + discharge 事件算真实谱系
# ---------------------------------------------------------------------------
def simulate_concession_lifecycle(concessions: list, edges: list, declared_union: list,
                                  discharged: list) -> dict:
    """只读模拟：让步公理的引入→传递传播→顶层并集记账→discharge 回收。

    concessions: [{"name":str,"tag":str,"source":str}]  让步声明（megatheorem）
    edges: [[from,to],...]  依赖边（to 依赖 from），含让步→下游的传递链
    declared_union: [str]  顶层 status.axioms 声明的 axiom 依赖并集
    discharged: [str]  已被证明并 discharge 的让步名

    返回真实闭包、真实并集、discharge 后残留。不改入参；malformed 返回 valid=False。
    """
    if not (isinstance(concessions, list) and isinstance(edges, list)
            and isinstance(declared_union, list) and isinstance(discharged, list)):
        return {"valid": False}
    cnames = set()
    for c in concessions:
        if not isinstance(c, dict) or not isinstance(c.get("name"), str) or not c["name"]:
            return {"valid": False}
        cnames.add(c["name"])
    for e in edges:
        if not (isinstance(e, (list, tuple)) and len(e) == 2
                and isinstance(e[0], str) and isinstance(e[1], str)):
            return {"valid": False}
    if not all(isinstance(x, str) for x in declared_union):
        return {"valid": False}
    if not all(isinstance(x, str) for x in discharged):
        return {"valid": False}

    # 反向邻接：to -> [from]，沿依赖链向上收集每个节点的让步公理祖先
    parents: dict[str, set] = {}
    for src, dst in edges:
        parents.setdefault(dst, set()).add(src)

    def ancestors(node: str) -> set:
        seen, stack = set(), [node]
        while stack:
            n = stack.pop()
            for p in parents.get(n, ()):
                if p not in seen:
                    seen.add(p)
                    stack.append(p)
        return seen

    # 真实传递闭包：每个让步被哪些节点传递依赖（含直接/间接）
    closure: set = set()
    node_to_concessions: dict[str, set] = {}
    for node in set(list(parents.keys()) + [x for e in edges for x in e]):
        anc = ancestors(node)
        hit = anc & cnames
        if hit:
            node_to_concessions[node] = hit
            closure |= hit

    # 真实顶层并集：所有让步公理（megatheorem 用 public theorem name 列出）
    true_union = set(cnames)
    declared = set(declared_union)

    # discharge 后残留：被 discharge 的让步仍出现在真实闭包（下游未去掉依赖）
    disch = set(discharged) & cnames
    residue = {}
    for node, cs in node_to_concessions.items():
        r = cs & disch
        if r:
            residue[node] = sorted(r)

    return {
        "valid": True,
        "concession_names": sorted(cnames),
        "true_union": sorted(true_union),
        "declared_union": sorted(declared),
        "underreported": sorted(true_union - declared),
        "overreported": sorted(declared - true_union),
        "node_to_concessions": {k: sorted(v) for k, v in sorted(node_to_concessions.items())},
        "discharged": sorted(disch),
        "discharge_residue": residue,
    }


def _pos_concessions():
    return [
        {"name": "BigTheorem", "tag": "paired", "source": "peer_reviewed"},
    ]


def _pos_edges():
    return [["BigTheorem", "Cor1"], ["Cor1", "Main"]]


# ---------------------------------------------------------------------------
# D1 声明配对与来源
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    cs = subject.get("concessions")
    if not isinstance(cs, list) or not cs:
        return _mk(_A["invalid"])
    for c in cs:
        if not isinstance(c, dict):
            return _mk(_A["invalid"])
        tag, source = c.get("tag"), c.get("source")
        if not (_in(tag, _TAG) and _in(source, _SOURCE)):
            return _mk(_A["invalid"])
        if tag in ("raw_axiom", "unpaired"):
            return _mk(_A["d1_unpaired"])
        # 禁 axiomatize 目标论文自身结果 / open conjecture / arXiv-only preprint
        if source in ("own_result", "open_conjecture", "arxiv_only"):
            return _mk(_A["d1_forbidden_source"])
    # 须真 bool 确认 kernel 匹配 +  conjunct 数受限（<8）
    km = _tri(subject, "kernel_matched")
    ac = _tri(subject, "atomic_under_8")
    if km == _BAD or ac == _BAD:
        return _mk(_A["invalid"])
    if km == _FALSE or ac == _FALSE:
        return _mk(_A["d1_forbidden_source"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 传递闭包标记完整
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    sim = subject.get("simulation")
    if not isinstance(sim, dict) or not sim.get("valid"):
        return _mk(_A["invalid"])
    # 每个传递依赖节点的 corollary tag 真 bool 声明
    tags = subject.get("dependent_tags")
    if not isinstance(tags, dict):
        return _mk(_A["invalid"])
    for node in sim.get("node_to_concessions", {}):
        v = _tri(tags, node)
        if v == _BAD:
            return _mk(_A["invalid"])
        if v == _FALSE:
            return _mk(_A["d2_untagged_dependent"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 并集记账完整（声明 == 真实闭包并集）
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    sim = subject.get("simulation")
    if not isinstance(sim, dict) or not sim.get("valid"):
        return _mk(_A["invalid"])
    if sim.get("underreported"):
        return _mk(_A["d3_underreported"])
    if sim.get("overreported"):
        return _mk(_A["d3_overreported"])
    # status.axioms 机器盖章 + parity-checked 真 bool 确认
    stamped = _tri(subject, "union_machine_stamped")
    if stamped == _BAD:
        return _mk(_A["invalid"])
    if stamped == _FALSE:
        return _mk(_A["d3_underreported"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 discharge 后下游自动降级
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    sim = subject.get("simulation")
    if not isinstance(sim, dict) or not sim.get("valid"):
        return _mk(_A["invalid"])
    if sim.get("discharge_residue"):
        return _mk(_A["d4_discharge_residue"])
    # downstream_auto_drop 真 bool 确认（与 residue 为空一致）
    auto = _tri(subject, "downstream_auto_drop")
    if auto == _BAD:
        return _mk(_A["invalid"])
    if auto == _FALSE:
        return _mk(_A["d4_discharge_residue"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D5 误构风险披露（让步陈述误构不被 proof-check 捕获）
# ---------------------------------------------------------------------------
def check_d5(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    risk = subject.get("misformulation_risk")
    if not _in(risk, _ENUM3):
        return _mk(_A["invalid"])
    if risk == "fail":
        return _mk(_A["d5_risk_undisclosed"])
    # 须真 bool 确认 proof-check 不覆盖陈述误构 且 已显式披露
    unaware = _tri(subject, "proof_check_blind_to_statement")
    disclosed = _tri(subject, "risk_disclosed")
    if unaware == _BAD or disclosed == _BAD:
        return _mk(_A["invalid"])
    if unaware == _FALSE or disclosed == _FALSE:
        return _mk(_A["d5_risk_undisclosed"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# audit 首红（短路，不加权）
# ---------------------------------------------------------------------------
def audit(six: dict, d1: dict, d2: dict, d3: dict, d4: dict, d5: dict) -> dict:
    if not _six_ok(six):
        return {"first_red": _A["invalid"], "code": _A["invalid"]}
    for code in (d1, d2, d3, d4, d5):
        if code.get("code") != _A["ok"]:
            return {"first_red": code["code"], "code": code["code"]}
    return {"first_red": "NONE", "code": _A["ok"]}


def adjudicate(evidence: dict) -> dict:
    """证据 dict 按 d1..d5 分组 → 五维 check → audit 首红。只读、不进 verdict、不自封。"""
    if not isinstance(evidence, dict):
        return audit(SIX_FIELDS, _mk(_A["invalid"]), _mk(_A["invalid"]), _mk(_A["invalid"]),
                     _mk(_A["invalid"]), _mk(_A["invalid"]))
    c1 = check_d1(evidence.get("d1", {}))
    c2 = check_d2(evidence.get("d2", {}))
    c3 = check_d3(evidence.get("d3", {}))
    c4 = check_d4(evidence.get("d4", {}))
    c5 = check_d5(evidence.get("d5", {}))
    return audit(SIX_FIELDS, c1, c2, c3, c4, c5)


# ---------------------------------------------------------------------------
# 正例构造（selfcheck/live 共用）
# ---------------------------------------------------------------------------
def _sim(concessions=None, edges=None, declared=None, discharged=None):
    return simulate_concession_lifecycle(
        concessions if concessions is not None else _pos_concessions(),
        edges if edges is not None else _pos_edges(),
        declared if declared is not None else ["BigTheorem"],
        discharged if discharged is not None else [],
    )


def _pos_d1():
    return {"concessions": _pos_concessions(), "kernel_matched": True, "atomic_under_8": True}


def _pos_d2():
    return {"simulation": _sim(), "dependent_tags": {"Cor1": True, "Main": True}}


def _pos_d3():
    return {"simulation": _sim(), "union_machine_stamped": True}


def _pos_d4():
    return {"simulation": _sim(), "downstream_auto_drop": True}


def _pos_d5():
    return {"misformulation_risk": "pass", "proof_check_blind_to_statement": True, "risk_disclosed": True}


def _exec_check() -> bool:
    """执行器自证：真实谱系算对 + 反例注入被首红抓住。"""
    sim = _sim()
    if not sim["valid"]:
        return False
    if sim["true_union"] != ["BigTheorem"]:
        return False
    if sim["underreported"] or sim["overreported"]:
        return False
    # discharge 后残留：BigTheorem→Cor1→Main，discharge BigTheorem 应在两下游残留
    sim_d = _sim(discharged=["BigTheorem"])
    if set(sim_d["discharge_residue"].keys()) != {"Cor1", "Main"}:
        return False
    # 端到端首红应为 NONE
    full = {"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(), "d4": _pos_d4(), "d5": _pos_d5()}
    if adjudicate(full)["first_red"] != "NONE":
        return False
    return True


# ---------------------------------------------------------------------------
# selfcheck
# ---------------------------------------------------------------------------
def selfcheck() -> dict:
    detail = {}
    detail["six_fields_fixed"] = _six_ok(SIX_FIELDS)
    detail["d1_positive"] = check_d1(_pos_d1())["code"] == _A["ok"]
    detail["d2_positive"] = check_d2(_pos_d2())["code"] == _A["ok"]
    detail["d3_positive"] = check_d3(_pos_d3())["code"] == _A["ok"]
    detail["d4_positive"] = check_d4(_pos_d4())["code"] == _A["ok"]
    detail["d5_positive"] = check_d5(_pos_d5())["code"] == _A["ok"]
    detail["audit_all_green"] = adjudicate({"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(),
                                            "d4": _pos_d4(), "d5": _pos_d5()})["first_red"] == "NONE"

    # D1 反例：裸 axiom / 未配对 / 禁来源
    for tag, code in (("raw_axiom", _A["d1_unpaired"]), ("unpaired", _A["d1_unpaired"])):
        b = _pos_d1(); b["concessions"] = [{"name": "X", "tag": tag, "source": "peer_reviewed"}]
        detail[f"d1_{tag}"] = check_d1(b)["code"] == code
    for src in ("own_result", "open_conjecture", "arxiv_only"):
        b = _pos_d1(); b["concessions"] = [{"name": "X", "tag": "paired", "source": src}]
        detail[f"d1_{src}"] = check_d1(b)["code"] == _A["d1_forbidden_source"]
    b = _pos_d1(); b["kernel_matched"] = False
    detail["d1_no_kernel_match"] = check_d1(b)["code"] == _A["d1_forbidden_source"]
    b = _pos_d1(); b["kernel_matched"] = 1
    detail["d1_tri_rejects_int"] = check_d1(b)["code"] == _A["invalid"]

    # D2 反例：下游缺 tag
    b = _pos_d2(); b["dependent_tags"]["Main"] = False
    detail["d2_untagged"] = check_d2(b)["code"] == _A["d2_untagged_dependent"]
    b = _pos_d2(); b["dependent_tags"]["Main"] = 1
    detail["d2_tri_rejects_int"] = check_d2(b)["code"] == _A["invalid"]

    # D3 反例：少报 / 多报
    b = _pos_d3(); b["simulation"] = _sim(declared=[])
    detail["d3_underreported"] = check_d3(b)["code"] == _A["d3_underreported"]
    b = _pos_d3(); b["simulation"] = _sim(declared=["BigTheorem", "Ghost"])
    detail["d3_overreported"] = check_d3(b)["code"] == _A["d3_overreported"]
    b = _pos_d3(); b["union_machine_stamped"] = False
    detail["d3_not_stamped"] = check_d3(b)["code"] == _A["d3_underreported"]

    # D4 反例：discharge 残留
    b = _pos_d4(); b["simulation"] = _sim(discharged=["BigTheorem"])
    detail["d4_residue"] = check_d4(b)["code"] == _A["d4_discharge_residue"]
    b = _pos_d4(); b["downstream_auto_drop"] = False
    detail["d4_no_auto_drop"] = check_d4(b)["code"] == _A["d4_discharge_residue"]

    # D5 反例：未披露
    b = _pos_d5(); b["misformulation_risk"] = "fail"
    detail["d5_undisclosed"] = check_d5(b)["code"] == _A["d5_risk_undisclosed"]
    b = _pos_d5(); b["risk_disclosed"] = False
    detail["d5_disclosed_false"] = check_d5(b)["code"] == _A["d5_risk_undisclosed"]

    # audit 短路优先级：D1 应压过 D5
    bad1 = _pos_d1(); bad1["concessions"] = [{"name": "X", "tag": "raw_axiom", "source": "peer_reviewed"}]
    bad5 = _pos_d5(); bad5["misformulation_risk"] = "fail"
    detail["audit_first_red_d1"] = adjudicate({"d1": bad1, "d2": _pos_d2(), "d3": _pos_d3(),
                                               "d4": _pos_d4(), "d5": bad5})["first_red"] == _A["d1_unpaired"]

    # invalid 输入
    detail["d1_invalid"] = check_d1({"concessions": [{"name": "X", "tag": "bogus", "source": "peer_reviewed"}]})["code"] == _A["invalid"]
    detail["sim_invalid"] = check_d3({"simulation": simulate_concession_lifecycle("bad", [], [], [])})["code"] == _A["invalid"]

    # 执行器
    detail["executor_ok"] = _exec_check()
    detail["flag_not_self_green"] = (_A["flag"] == "CAL_PROBE_SCORED")

    clean = all(detail.values())
    return {"flag": _A["flag"], "shots": len(detail), "clean": clean, "detail": detail}


def live() -> dict:
    """live：端到端走一遍受控场景，首红预期来自真实缺陷注入。"""
    scenarios = [
        ("all_honest", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(), "d4": _pos_d4(),
                        "d5": _pos_d5()}, "NONE"),
        ("unpaired_concession", {"d1": {"concessions": [{"name": "X", "tag": "raw_axiom",
                                                          "source": "peer_reviewed"}], "kernel_matched": True,
                                        "atomic_under_8": True}, "d2": _pos_d2(), "d3": _pos_d3(),
                                 "d4": _pos_d4(), "d5": _pos_d5()}, _A["d1_unpaired"]),
        ("forbidden_self_result", {"d1": {"concessions": [{"name": "X", "tag": "paired",
                                                             "source": "own_result"}], "kernel_matched": True,
                                          "atomic_under_8": True}, "d2": _pos_d2(), "d3": _pos_d3(),
                                   "d4": _pos_d4(), "d5": _pos_d5()}, _A["d1_forbidden_source"]),
        ("untagged_dependent", {"d1": _pos_d1(), "d2": {"simulation": _sim(),
                                                         "dependent_tags": {"Cor1": True, "Main": False}},
                                "d3": _pos_d3(), "d4": _pos_d4(), "d5": _pos_d5()}, _A["d2_untagged_dependent"]),
        ("underreported_union", {"d1": _pos_d1(), "d2": _pos_d2(),
                                 "d3": {"simulation": _sim(declared=[]), "union_machine_stamped": True},
                                 "d4": _pos_d4(), "d5": _pos_d5()}, _A["d3_underreported"]),
        ("discharge_residue", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(),
                               "d4": {"simulation": _sim(discharged=["BigTheorem"]),
                                      "downstream_auto_drop": False}, "d5": _pos_d5()}, _A["d4_discharge_residue"]),
        ("risk_undisclosed", {"d1": _pos_d1(), "d2": _pos_d2(), "d3": _pos_d3(), "d4": _pos_d4(),
                              "d5": {"misformulation_risk": "fail", "proof_check_blind_to_statement": True,
                                     "risk_disclosed": False}}, _A["d5_risk_undisclosed"]),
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
    print(f"[CAL] selfcheck={sc['shots']} clean={sc['clean']} live={lv['shots']} clean={lv['clean']} "
          f"first_red={lv['first_red']} flag={_A['flag']}")
    if not sc["clean"]:
        print("  selfcheck failed:", [k for k, v in sc["detail"].items() if not v])
    if not lv["clean"]:
        print("  live failed:", [k for k, v in lv["detail"].items() if not v])


if __name__ == "__main__":
    main()
