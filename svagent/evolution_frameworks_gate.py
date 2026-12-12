""" Agent 自进化四框架决策链边界探针（EVO-FW）—— 候选机制代码化，非纸面映射。

一手来源（见 audit_evolution_frameworks_20261212/）：用户图文四框架
  Harness²(无金标也能改) / Evo²(进化器自己进化) / RRSI(装刹车) / OO-Harness(架构别臃肿)
  + 三心法(分层解耦/聚合决策/换检验泛化) + 终局公式(Loop 加速 × Graph 刹车)。
sources SHA 6dbe71e5… / prereg SHA b67afa92… 均先于本代码锁定，全程零改。

本探针编的是"四者合起来的受控决策链"，不是重造本仓已有部件（BIA 见 prereg.bia_dedup）：
- H1 trace_layer_aggregate_chain：从 Trace 挖错点 → 通用变量层/领域知识层分离(固定一层调另一层)
  → 多 Trace 建议汇总全局裁决，单条极端 Trace 不得带偏全局。
- H2 evolver_curriculum_quality_chain：假设-分析-修正-结果四段当教材 → 只留正增益经验
  → 核对真落地(非 performative) → 抽象 meta-skill 供迁移。
- H3 dual_brake_holdout_chain：提议端+选择器端双端约束 → 改动留痕 → 换验证集重测 → 换集不崩。
- H4 oop_harness_routing_chain：封装/继承/多态 → 基础 Harness+少量专有 Harness+Router → 基础优先专有次之。

纪律：纯只读声明自洽，不承诺真有 Agent 进化器在跑(存在≠有效性 KB-META01)。
受控枚举 + 真 bool，字面串/整数伪装一律 EVOFW.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；短路取首红不事后加权；flag EVOFW_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，不联网不 spawn。终局裁定权在用户。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定，禁自由字符串）
LAYER = frozenset({"general_variable", "domain_knowledge", "conflated", "none"})
ADJUDICATION = frozenset({"global_aggregate", "single_trace_direct", "extreme_driven", "none"})
CURRICULUM = frozenset({"four_stage_positive_only", "all_traces", "positive_only_unverified", "none"})
EXECUTION = frozenset({"verified_landed", "cosmetic_only", "not_checked"})
BRAKE = frozenset({"dual_side", "proposer_only", "selector_only", "none"})
RETEST = frozenset({"holdout_shift", "same_set_only", "not_retested"})
HARNESS_ARCH = frozenset({"oop_base_router", "silo_per_scenario", "flat_no_router", "none"})
SCOPE_ORDER = frozenset({"base_first", "specialized_first", "none"})
VERDICT_MODE = frozenset({"GAP_INCONCLUSIVE", "L3_TRUE", "ABSOLUTE_TRUE", "OTHER"})

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "EVOFW.INVALID_INPUT",
    # H1
    "model_tuned": "EVOFW.H1_MODEL_TUNED",
    "layers_conflated": "EVOFW.H1_LAYERS_CONFLATED",
    "single_trace_direct": "EVOFW.H1_SINGLE_TRACE_DIRECT",
    "extreme_driven": "EVOFW.H1_EXTREME_DRIVEN",
    # H2
    "all_traces_trained": "EVOFW.H2_ALL_TRACES_TRAINED",
    "negative_gain_kept": "EVOFW.H2_NEGATIVE_GAIN_KEPT",
    "cosmetic_change": "EVOFW.H2_COSMETIC_CHANGE",
    "no_transfer_abstraction": "EVOFW.H2_NO_TRANSFER_ABSTRACTION",
    # H3
    "single_side_only": "EVOFW.H3_SINGLE_SIDE_ONLY",
    "unlogged_change": "EVOFW.H3_UNLOGGED_CHANGE",
    "same_set_only": "EVOFW.H3_SAME_SET_ONLY",
    "shift_fragile": "EVOFW.H3_SHIFT_FRAGILE",
    # H4
    "oop_absent": "EVOFW.H4_OOP_ABSENT",
    "declarative_only": "EVOFW.H4_DECLARATIVE_ONLY",
    "silo_harness": "EVOFW.H4_SILO_HARNESS",
    "no_router": "EVOFW.H4_NO_ROUTER",
    "specialized_first": "EVOFW.H4_SPECIALIZED_FIRST",
    "ok": "EVOFW.OK",
    "flag": "EVOFW_PROBE_SCORED",
}


def _bool(x):
    return x is True or x is False


def _in(x, enum):
    return isinstance(x, str) and x in enum


def _six_ok(six: dict) -> bool:
    return (isinstance(six, dict) and set(six) == set(SIX_FIELDS)
            and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items()))


def _mk(code: str) -> dict:
    return {"code": code, **SIX_FIELDS}


# ---------------------------------------------------------------------------
# H1 Harness² 决策链
# ---------------------------------------------------------------------------
def check_h1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    model_frozen = subject.get("model_frozen")
    trace_mined = subject.get("trace_mined")
    layer = subject.get("layer")
    other_layer_fixed = subject.get("other_layer_fixed")
    adjudication = subject.get("adjudication")
    single_trace_weight_capped = subject.get("single_trace_weight_capped")
    if not (_bool(model_frozen) and _bool(trace_mined) and _in(layer, LAYER)
            and _bool(other_layer_fixed) and _in(adjudication, ADJUDICATION)
            and _bool(single_trace_weight_capped)):
        return _mk(_A["invalid"])
    # 冻结模型+挖错点是最基本前提；先判模型是否被微调
    if model_frozen is False or trace_mined is False:
        return _mk(_A["model_tuned"])
    if layer in ("conflated", "none") or other_layer_fixed is False:
        return _mk(_A["layers_conflated"])
    if adjudication in ("single_trace_direct", "none"):
        return _mk(_A["single_trace_direct"])
    if adjudication == "extreme_driven" or single_trace_weight_capped is False:
        return _mk(_A["extreme_driven"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# H2 Evo² 决策链
# ---------------------------------------------------------------------------
def check_h2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    curriculum = subject.get("curriculum")
    negative_gain_kept = subject.get("negative_gain_kept")
    execution = subject.get("execution")
    meta_skill_abstracted = subject.get("meta_skill_abstracted")
    if not (_in(curriculum, CURRICULUM) and _bool(negative_gain_kept)
            and _in(execution, EXECUTION) and _bool(meta_skill_abstracted)):
        return _mk(_A["invalid"])
    if curriculum in ("all_traces", "none"):
        return _mk(_A["all_traces_trained"])
    if negative_gain_kept is True or curriculum == "positive_only_unverified":
        return _mk(_A["negative_gain_kept"])
    if execution in ("cosmetic_only", "not_checked"):
        return _mk(_A["cosmetic_change"])
    if meta_skill_abstracted is False:
        return _mk(_A["no_transfer_abstraction"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# H3 RRSI 决策链
# ---------------------------------------------------------------------------
def check_h3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    brake = subject.get("brake")
    change_logged = subject.get("change_logged")
    retest = subject.get("retest")
    shift_stable = subject.get("shift_stable")
    if not (_in(brake, BRAKE) and _bool(change_logged) and _in(retest, RETEST)
            and _bool(shift_stable)):
        return _mk(_A["invalid"])
    if brake in ("proposer_only", "selector_only", "none"):
        return _mk(_A["single_side_only"])
    if change_logged is False:
        return _mk(_A["unlogged_change"])
    if retest in ("same_set_only", "not_retested"):
        return _mk(_A["same_set_only"])
    if shift_stable is False:
        return _mk(_A["shift_fragile"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# H4 OO-Harness 决策链
# ---------------------------------------------------------------------------
def check_h4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    arch = subject.get("harness_arch")
    encapsulation = subject.get("encapsulation")
    inheritance = subject.get("inheritance")
    polymorphism = subject.get("polymorphism")
    declared_only = subject.get("declared_only")
    scope_order = subject.get("scope_order")
    if not (_in(arch, HARNESS_ARCH) and _bool(encapsulation) and _bool(inheritance)
            and _bool(polymorphism) and _bool(declared_only) and _in(scope_order, SCOPE_ORDER)):
        return _mk(_A["invalid"])
    if encapsulation is False or inheritance is False or polymorphism is False:
        return _mk(_A["oop_absent"])
    if declared_only is True:
        return _mk(_A["declarative_only"])
    if arch in ("silo_per_scenario", "none"):
        return _mk(_A["silo_harness"])
    if arch == "flat_no_router":
        return _mk(_A["no_router"])
    if scope_order in ("specialized_first", "none"):
        return _mk(_A["specialized_first"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# audit：六字段硬校验 → H4 → H3 → H2 → H1 → PASS（按 prereg 优先级短路取首红）
# ---------------------------------------------------------------------------
def audit(six: dict, h1: dict, h2: dict, h3: dict, h4: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "SIX_FIELDS_INVALID", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for name, res in (("H4", h4), ("H3", h3), ("H2", h2), ("H1", h1)):
        if not isinstance(res, dict) or res.get("code") != _A["ok"]:
            code = res.get("code", "NON_DICT") if isinstance(res, dict) else "NON_DICT"
            return {"flag": _A["flag"], "first_red": code,
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": _A["flag"], "first_red": "NONE",
            "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# 受控正例
# ---------------------------------------------------------------------------
def _pos_h1():
    return {"model_frozen": True, "trace_mined": True, "layer": "general_variable",
            "other_layer_fixed": True, "adjudication": "global_aggregate",
            "single_trace_weight_capped": True}


def _pos_h2():
    return {"curriculum": "four_stage_positive_only", "negative_gain_kept": False,
            "execution": "verified_landed", "meta_skill_abstracted": True}


def _pos_h3():
    return {"brake": "dual_side", "change_logged": True,
            "retest": "holdout_shift", "shift_stable": True}


def _pos_h4():
    return {"harness_arch": "oop_base_router", "encapsulation": True,
            "inheritance": True, "polymorphism": True, "declared_only": False,
            "scope_order": "base_first"}


def selfcheck() -> dict:
    h1p, h2p, h3p, h4p = _pos_h1(), _pos_h2(), _pos_h3(), _pos_h4()
    # audit 吃的是 check_* 的判定结果（含 code），不是 subject 原表——避免把 subject 误喂给 audit
    r1, r2, r3, r4 = check_h1(h1p), check_h2(h2p), check_h3(h3p), check_h4(h4p)
    shots = {

        # 六字段
        "six_ok": _six_ok(SIX_FIELDS),
        "six_reject_flip": not _six_ok({**SIX_FIELDS, "enters_verdict": False, "verdict_unchanged": False}),
        "six_reject_extra": not _six_ok({**SIX_FIELDS, "extra": True}),
        "six_reject_int": not _six_ok({**SIX_FIELDS, "consumed": 0}),
        # H1 正例 + 反例 + 越界
        "h1_ok": check_h1(h1p)["code"] == _A["ok"],
        "h1_domain_layer_ok": check_h1({**h1p, "layer": "domain_knowledge"})["code"] == _A["ok"],
        "h1_model_tuned": check_h1({**h1p, "model_frozen": False})["code"] == _A["model_tuned"],
        "h1_no_trace": check_h1({**h1p, "trace_mined": False})["code"] == _A["model_tuned"],
        "h1_conflated": check_h1({**h1p, "layer": "conflated"})["code"] == _A["layers_conflated"],
        "h1_other_unfixed": check_h1({**h1p, "other_layer_fixed": False})["code"] == _A["layers_conflated"],
        "h1_single_direct": check_h1({**h1p, "adjudication": "single_trace_direct"})["code"] == _A["single_trace_direct"],
        "h1_extreme": check_h1({**h1p, "adjudication": "extreme_driven"})["code"] == _A["extreme_driven"],
        "h1_weight_unbounded": check_h1({**h1p, "single_trace_weight_capped": False})["code"] == _A["extreme_driven"],
        "h1_oos": check_h1({**h1p, "layer": "bogus"})["code"] == _A["invalid"],
        "h1_bad_input": check_h1(None)["code"] == _A["invalid"],
        "h1_bad_bool": check_h1({**h1p, "model_frozen": 1})["code"] == _A["invalid"],
        # H2
        "h2_ok": check_h2(h2p)["code"] == _A["ok"],
        "h2_all_traces": check_h2({**h2p, "curriculum": "all_traces"})["code"] == _A["all_traces_trained"],
        "h2_negative_kept": check_h2({**h2p, "negative_gain_kept": True})["code"] == _A["negative_gain_kept"],
        "h2_unverified_curriculum": check_h2({**h2p, "curriculum": "positive_only_unverified"})["code"] == _A["negative_gain_kept"],
        "h2_cosmetic": check_h2({**h2p, "execution": "cosmetic_only"})["code"] == _A["cosmetic_change"],
        "h2_not_checked": check_h2({**h2p, "execution": "not_checked"})["code"] == _A["cosmetic_change"],
        "h2_no_transfer": check_h2({**h2p, "meta_skill_abstracted": False})["code"] == _A["no_transfer_abstraction"],
        "h2_oos": check_h2({**h2p, "execution": "bogus"})["code"] == _A["invalid"],
        "h2_bad_input": check_h2([])["code"] == _A["invalid"],
        # H3
        "h3_ok": check_h3(h3p)["code"] == _A["ok"],
        "h3_proposer_only": check_h3({**h3p, "brake": "proposer_only"})["code"] == _A["single_side_only"],
        "h3_selector_only": check_h3({**h3p, "brake": "selector_only"})["code"] == _A["single_side_only"],
        "h3_unlogged": check_h3({**h3p, "change_logged": False})["code"] == _A["unlogged_change"],
        "h3_same_set": check_h3({**h3p, "retest": "same_set_only"})["code"] == _A["same_set_only"],
        "h3_not_retested": check_h3({**h3p, "retest": "not_retested"})["code"] == _A["same_set_only"],
        "h3_shift_fragile": check_h3({**h3p, "shift_stable": False})["code"] == _A["shift_fragile"],
        "h3_oos": check_h3({**h3p, "brake": "bogus"})["code"] == _A["invalid"],
        "h3_bad_input": check_h3(None)["code"] == _A["invalid"],
        # H4
        "h4_ok": check_h4(h4p)["code"] == _A["ok"],
        "h4_oop_absent": check_h4({**h4p, "polymorphism": False})["code"] == _A["oop_absent"],
        "h4_declarative": check_h4({**h4p, "declared_only": True})["code"] == _A["declarative_only"],
        "h4_silo": check_h4({**h4p, "harness_arch": "silo_per_scenario"})["code"] == _A["silo_harness"],
        "h4_flat_no_router": check_h4({**h4p, "harness_arch": "flat_no_router"})["code"] == _A["no_router"],
        "h4_specialized_first": check_h4({**h4p, "scope_order": "specialized_first"})["code"] == _A["specialized_first"],
        "h4_oos": check_h4({**h4p, "scope_order": "bogus"})["code"] == _A["invalid"],
        "h4_bad_input": check_h4(None)["code"] == _A["invalid"],
        "h4_bad_bool": check_h4({**h4p, "inheritance": 1})["code"] == _A["invalid"],
        # 优先级：H4 > H3 > H2 > H1（越靠后越先短路）
        "prio_h4_over_h3": audit(SIX_FIELDS, r1, r2, check_h3({**h3p, "shift_stable": False}),
                                 check_h4({**h4p, "scope_order": "specialized_first"}))["first_red"] == _A["specialized_first"],
        "prio_h3_over_h2": audit(SIX_FIELDS, r1, check_h2({**h2p, "meta_skill_abstracted": False}),
                                 check_h3({**h3p, "shift_stable": False}), r4)["first_red"] == _A["shift_fragile"],
        "prio_h2_over_h1": audit(SIX_FIELDS, check_h1({**h1p, "model_frozen": False}),
                                 check_h2({**h2p, "meta_skill_abstracted": False}), r3, r4)["first_red"] == _A["no_transfer_abstraction"],
        # audit 短路 + verdict 恒 GAP_INCONCLUSIVE
        "audit_ok": audit(SIX_FIELDS, r1, r2, r3, r4)["flag"] == _A["flag"],
        "audit_first_red_none": audit(SIX_FIELDS, r1, r2, r3, r4)["first_red"] == "NONE",
        "audit_h1_first": audit(SIX_FIELDS, check_h1({**h1p, "model_frozen": False}), r2, r3, r4)["first_red"] == _A["model_tuned"],
        "audit_verdict_gap": audit(SIX_FIELDS, r1, r2, r3, r4)["verdict"] == "GAP_INCONCLUSIVE",
        "audit_six_invalid": audit({}, r1, r2, r3, r4)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_nondict_h": audit(SIX_FIELDS, None, r2, r3, r4)["first_red"] == "NON_DICT",
    }
    ok = all(shots.values())
    return {"flag": "EVOFW_SELFCHECK_GREEN" if ok else "EVOFW_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live：现场只读核验四维部件在场 + 决策链门在场 + verdict 三值未动
#        只读：不写盘、不联网、不 spawn、不 touch kernel。
# ---------------------------------------------------------------------------
def _repo_root():
    import os
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def live() -> dict:
    import os
    import re
    root = _repo_root()

    def exists(rel):
        return os.path.exists(os.path.join(root, rel))

    # 四维已有部件（BIA 借用的同构判据）是否在场——抽象成受控枚举喂给四维 check
    h1 = _pos_h1()   # Trace 分层聚合链（本探针自身即决策链门，H1 链在场）
    # H2：ImprovementRecord(Predicted↔Observed) + improver_gain + policy_evolution_grounding 在场
    h2_parts = exists("svagent/improvement_memory.py") and exists("svagent/improver_gain_controlled_honesty.py") \
        and exists("svagent/policy_evolution_grounding.py")
    h2 = _pos_h2() if h2_parts else {**_pos_h2(), "meta_skill_abstracted": False}
    # H3：evaluator_independence + transfer_holdout + benchleaking 在场
    h3_parts = exists("svagent/evaluator_independence_honesty.py") and exists("svagent/transfer_holdout.py") \
        and exists("svagent/benchleaking_honesty.py")
    h3 = _pos_h3() if h3_parts else {**_pos_h3(), "shift_stable": False}
    # H4：本探针的 OOP 路由链决策门在场（AST 确认四函数定义存在）
    import ast
    self_src = open(os.path.abspath(__file__), encoding="utf-8").read()
    tree = ast.parse(self_src)
    fn_names = {n.name for n in ast.walk(tree)
                if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    oop_chain = all(f in fn_names for f in ("check_h1", "check_h2", "check_h3", "check_h4", "audit"))
    no_live_regression = "live_regression" not in fn_names
    h4 = _pos_h4() if oop_chain else {**_pos_h4(), "polymorphism": False}

    # 红线：AST 自检无联网/spawn 字面（避免源码字面串自命中，解析 import/call 节点）
    banned_mods = {"urllib", "requests", "socket", "subprocess", "multiprocessing", "http", "ftplib"}
    banned_calls = {"system", "Popen", "spawn", "check_output", "urlopen"}
    no_egress = True
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            if any(a.name.split(".")[0] in banned_mods for a in n.names):
                no_egress = False
        elif isinstance(n, ast.ImportFrom) and n.module and n.module.split(".")[0] in banned_mods:
            no_egress = False
        elif isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute) and n.func.attr in banned_calls:
            no_egress = False

    res_file = os.path.join(root, "audit_l3_gap_targeted", "result.json")
    import json
    rv = json.loads(open(res_file, encoding="utf-8").read())
    trilemma_ok = (rv.get("verdict") == "GAP_INCONCLUSIVE"
                   and rv.get("l3_claimed") is False and rv.get("absolute_claimed") is False)

    res = audit(SIX_FIELDS, check_h1(h1), check_h2(h2), check_h3(h3), check_h4(h4))
    shots = {
        "live_h2_parts_present": h2_parts,
        "live_h3_parts_present": h3_parts,
        "live_oop_chain_present": oop_chain,
        "live_chain_audit_pass": res["flag"] == _A["flag"] and res["first_red"] == "NONE",
        "live_verdict_gap_inconclusive": res["verdict"] == "GAP_INCONCLUSIVE",
        "live_trilemma_unchanged": trilemma_ok,
        "live_no_live_regression": no_live_regression,
        "live_no_egress_literal": no_egress,
        "live_not_enter_verdict": res["enters_verdict"] is False and res["consumed"] is False,
    }
    ok = all(shots.values())
    return {"flag": "EVOFW_LIVE_GREEN" if ok else "EVOFW_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "audit_first_red": res["first_red"]}


def main():
    import json
    import sys
    root = _repo_root()
    if root not in sys.path:
        sys.path.insert(0, root)
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
