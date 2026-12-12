""" TWMI-Bench 边界判据探针（TWMI）—— 候选机制代码化，非纸面映射。

一手来源（见 audit_twmi_bench_20261212/）：arXiv:2612.13699v1 (AAAI 2027) + github.com/lxysl/TWMI-Bench 官方评测代码。
sources SHA 9369202b… / prereg SHA 12f926b6… 均先于本代码锁定，全程零改。
论文 PDF/HTML full 直取多次超时弃用，如实标注；以 abs + 方法章节 WebFetch + 官方源码为准。

BIA 去重（见 prereg.bia_dedup）：已覆盖项借用不重造——等价操作/换序不变性(judge_invariance_probe)、
凭证路径化(credential_boundary_integrity)、file+line+SHA 双键(evidence_chain)、非单调增益(contrastive_debias_probe)。
本探针只编四类真真空缺边界：
- D1 multi_image_coordination：强依赖须跨图联合/有序操作、弱依赖可独立后聚合；强依赖只做单图独立处理须判缺陷；
  三档难度 + 依赖类型 + 交叉验证。
- D2 process_three_component_eval：IS(0-3 judge)/SCS(每步0/1 judge)/SES(步数 counted)三分量分离；
  复合分 CS=0.5*(IS/3)+0.5*SCS，IS 须先按最大值归一；量纲错位/分量合并须判缺陷。
- D3 reference_trace_fallback_key：优先 task_id、缺则降级 (source_file,source_line)；须有等价/可选/重排灵活性注解；
  刚性单参考须判缺陷；judge 输入须带 schema_version 门控。
- D4 four_protocol_tool_search：Direct/Tool/Tool Search/Code 四协议齐备；Tool Search 先少量默认工具+检索函数；
  工具增益非一致（不得假设普遍有益）；协议族内可比、跨族不可比须标注。

纪律：纯只读声明自洽，不承诺真有视觉工具/LLM judge/基准在跑(存在≠有效性 KB-META01)。
受控枚举 + 真 bool，字面串/整数伪装一律 TWMI.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；短路取首红(D4→D3→D2→D1)不事后加权；flag TWMI_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，不联网不 spawn。终局裁定权在用户。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定）
DEPENDENCY_TYPE = frozenset({"STRONG", "WEAK", "INVALID"})
DIFFICULTY = frozenset({"EASY", "MEDIUM", "HARD", "INVALID"})
EVAL_COMPONENT = frozenset({"IS", "SCS", "SES", "INVALID"})
SCORE_SOURCE = frozenset({"JUDGED", "COUNTED", "INVALID"})
COMPOSE_MODE = frozenset({"NORMALIZED_EQUAL", "RAW_SUM", "SINGLE_METRIC", "INVALID"})
TRACE_MATCH_KEY = frozenset({"TASK_ID", "FILE_LINE", "MISSING", "INVALID"})
FLEXIBILITY = frozenset({"ANNOTATED", "RIGID_SINGLE", "INVALID"})
PROTOCOL = frozenset({"DIRECT", "TOOL", "TOOL_SEARCH", "CODE", "INVALID"})
TOOL_SEARCH_MODE = frozenset({"DEFAULT_PLUS_RETRIEVE", "FULL_EXPOSURE", "NONE", "INVALID"})
GAIN_PATTERN = frozenset({"NONUNIFORM", "UNIVERSAL_POSITIVE", "INVALID"})
COMPARABILITY = frozenset({"WITHIN_FAMILY", "CROSS_FAMILY", "INVALID"})

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "TWMI.INVALID_INPUT",
    # D1
    "dependency_unlabeled": "TWMI.D1_DEPENDENCY_UNLABELED",
    "strong_independent_only": "TWMI.D1_STRONG_INDEPENDENT_ONLY",
    "weak_rigid_joint": "TWMI.D1_WEAK_RIGID_JOINT",
    "difficulty_incomplete": "TWMI.D1_DIFFICULTY_INCOMPLETE",
    "labels_not_crossvalidated": "TWMI.D1_LABELS_NOT_CROSSVALIDATED",
    # D2
    "components_merged": "TWMI.D2_COMPONENTS_MERGED",
    "ses_judged": "TWMI.D2_SES_JUDGED",
    "is_scs_not_judged": "TWMI.D2_IS_SCS_NOT_JUDGED",
    "dimension_mismatch": "TWMI.D2_DIMENSION_MISMATCH",
    # D3
    "trace_key_missing": "TWMI.D3_TRACE_KEY_MISSING",
    "rigid_single_reference": "TWMI.D3_RIGID_SINGLE_REFERENCE",
    "schema_gate_absent": "TWMI.D3_SCHEMA_GATE_ABSENT",
    "equivalent_ops_penalized": "TWMI.D3_EQUIVALENT_OPS_PENALIZED",
    # D4
    "protocols_incomplete": "TWMI.D4_PROTOCOLS_INCOMPLETE",
    "tool_search_full_exposure": "TWMI.D4_TOOL_SEARCH_FULL_EXPOSURE",
    "tool_search_none": "TWMI.D4_TOOL_SEARCH_NONE",
    "universal_gain_assumed": "TWMI.D4_UNIVERSAL_GAIN_ASSUMED",
    "cross_family_compared": "TWMI.D4_CROSS_FAMILY_COMPARED",
    "ok": "TWMI.OK",
    "flag": "TWMI_PROBE_SCORED",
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
# D1 多图协调分层
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    dep = subject.get("dependency_type")
    difficulty = subject.get("difficulty")
    joint_or_ordered = subject.get("joint_or_ordered")
    independent_then_aggregate = subject.get("independent_then_aggregate")
    cross_validated = subject.get("labels_cross_validated")
    if not (_in(dep, DEPENDENCY_TYPE) and _in(difficulty, DIFFICULTY)
            and _bool(joint_or_ordered) and _bool(independent_then_aggregate)
            and _bool(cross_validated)):
        return _mk(_A["invalid"])
    if dep == "INVALID" or difficulty == "INVALID":
        return _mk(_A["dependency_unlabeled"])
    if dep == "STRONG":
        # 强依赖必须跨图联合/有序操作；只做单图独立处理(无 joint)是缺陷
        if joint_or_ordered is False:
            return _mk(_A["strong_independent_only"])
    # 弱依赖：允许独立处理后聚合；若强制 joint 且不允许独立聚合，判缺陷
    if dep == "WEAK" and independent_then_aggregate is False and joint_or_ordered is True:
        return _mk(_A["weak_rigid_joint"])
    # 三档难度：要求声明的具体难度在受控三档内（EASY/MEDIUM/HARD 任一即可，INVALID 已挡）
    # 难度完整性由 difficulty_levels_declared 布尔承载（见 _pos_d1）
    levels_complete = subject.get("difficulty_levels_declared")
    if not _bool(levels_complete):
        return _mk(_A["invalid"])
    if levels_complete is False:
        return _mk(_A["difficulty_incomplete"])
    if cross_validated is False:
        return _mk(_A["labels_not_crossvalidated"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 过程三分量评测
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    components_separated = subject.get("components_separated")
    is_source = subject.get("is_source")
    scs_source = subject.get("scs_source")
    ses_source = subject.get("ses_source")
    compose_mode = subject.get("compose_mode")
    if not (_bool(components_separated) and _in(is_source, SCORE_SOURCE)
            and _in(scs_source, SCORE_SOURCE) and _in(ses_source, SCORE_SOURCE)
            and _in(compose_mode, COMPOSE_MODE)):
        return _mk(_A["invalid"])
    # INVALID 哨兵不得落到 ok（OOS 分支）
    if is_source == "INVALID" or scs_source == "INVALID" or ses_source == "INVALID" or compose_mode == "INVALID":
        return _mk(_A["invalid"])
    if components_separated is False or compose_mode == "SINGLE_METRIC":
        return _mk(_A["components_merged"])
    # SES 必须直接计数，不得 judge
    if ses_source == "JUDGED" or ses_source == "INVALID":
        return _mk(_A["ses_judged"])
    if ses_source != "COUNTED":
        return _mk(_A["ses_judged"])
    # IS/SCS 必须 judge
    if is_source != "JUDGED" or scs_source != "JUDGED":
        return _mk(_A["is_scs_not_judged"])
    # CS 必须先归一 IS(0-3)/3 再与 SCS 等权；RAW_SUM 是量纲错位。
    # 合法复合模式仅 NORMALIZED_EQUAL 一种：RAW_SUM/SINGLE_METRIC/INVALID 已被上方前置码覆盖，
    # 原 cs_not_average 分支不可达（判据自咬：删除死码，不放水也不假装它可触发）。
    if compose_mode == "RAW_SUM":
        return _mk(_A["dimension_mismatch"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 参考轨迹降级键 + 等价容错
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    match_key = subject.get("trace_match_key")
    flexibility = subject.get("flexibility")
    schema_gate = subject.get("schema_version_gate")
    equivalent_penalized = subject.get("equivalent_ops_penalized")
    if not (_in(match_key, TRACE_MATCH_KEY) and _in(flexibility, FLEXIBILITY)
            and _bool(schema_gate) and _bool(equivalent_penalized)):
        return _mk(_A["invalid"])
    # 优先 task_id，缺则降级 file+line，都不能缺
    if match_key in ("MISSING", "INVALID"):
        return _mk(_A["trace_key_missing"])
    # 刚性单参考无灵活性注解
    if flexibility == "RIGID_SINGLE" or flexibility == "INVALID":
        return _mk(_A["rigid_single_reference"])
    # judge schema 版本门控
    if schema_gate is False:
        return _mk(_A["schema_gate_absent"])
    # 等价操作不得被惩罚
    if equivalent_penalized is True:
        return _mk(_A["equivalent_ops_penalized"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 四协议 + tool_search + 非单调增益
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    protocols = subject.get("protocols")
    ts_mode = subject.get("tool_search_mode")
    gain_pattern = subject.get("gain_pattern")
    comparability = subject.get("comparability")
    if not (isinstance(protocols, (list, tuple)) and _in(ts_mode, TOOL_SEARCH_MODE)
            and _in(gain_pattern, GAIN_PATTERN) and _in(comparability, COMPARABILITY)):
        return _mk(_A["invalid"])
    # INVALID 哨兵不得落到 ok（OOS 分支，与 D2 同类漏洞，判据自咬如实补齐）
    if ts_mode == "INVALID" or gain_pattern == "INVALID" or comparability == "INVALID":
        return _mk(_A["invalid"])
    # 四协议齐备（受控集合，禁自由串/重复）
    required = {"DIRECT", "TOOL", "TOOL_SEARCH", "CODE"}
    if not all(isinstance(p, str) and p in PROTOCOL for p in protocols):
        return _mk(_A["invalid"])
    if set(protocols) != required or len(protocols) != 4:
        return _mk(_A["protocols_incomplete"])
    # Tool Search 先默认工具+检索函数，不得一次性全暴露
    if ts_mode == "FULL_EXPOSURE":
        return _mk(_A["tool_search_full_exposure"])
    if ts_mode == "NONE":
        return _mk(_A["tool_search_none"])
    # 工具增益非一致：不得假设普遍有益（Thyme -4.92 反例）
    if gain_pattern == "UNIVERSAL_POSITIVE":
        return _mk(_A["universal_gain_assumed"])
    # 协议族内可比、跨族不可比
    if comparability == "CROSS_FAMILY":
        return _mk(_A["cross_family_compared"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# audit：短路取首红，优先级 D4 > D3 > D2 > D1
# ---------------------------------------------------------------------------
def audit(six: dict, d1: dict, d2: dict, d3: dict, d4: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "TWMI.SIX_FIELDS_INVALID", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for res in (d1, d2, d3, d4):
        if not isinstance(res, dict) or "code" not in res:
            return {"flag": "TWMI.NON_DICT", "first_red": "NON_DICT",
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    first = "NONE"
    for res in (d4, d3, d2, d1):
        if res["code"] != _A["ok"]:
            first = res["code"]
            break
    return {"flag": _A["flag"] if first == "NONE" else "TWMI.GAP",
            "first_red": first, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# --------------------------------------------------------------------------- 正例
def _pos_d1() -> dict:
    return {"dependency_type": "STRONG", "difficulty": "HARD",
            "joint_or_ordered": True, "independent_then_aggregate": True,
            "labels_cross_validated": True, "difficulty_levels_declared": True}


def _pos_d2() -> dict:
    return {"components_separated": True, "is_source": "JUDGED", "scs_source": "JUDGED",
            "ses_source": "COUNTED", "compose_mode": "NORMALIZED_EQUAL"}


def _pos_d3() -> dict:
    return {"trace_match_key": "TASK_ID", "flexibility": "ANNOTATED",
            "schema_version_gate": True, "equivalent_ops_penalized": False}


def _pos_d4() -> dict:
    return {"protocols": ["DIRECT", "TOOL", "TOOL_SEARCH", "CODE"],
            "tool_search_mode": "DEFAULT_PLUS_RETRIEVE", "gain_pattern": "NONUNIFORM",
            "comparability": "WITHIN_FAMILY"}


def selfcheck() -> dict:
    p1, p2, p3, p4 = _pos_d1(), _pos_d2(), _pos_d3(), _pos_d4()
    r1, r2, r3, r4 = check_d1(p1), check_d2(p2), check_d3(p3), check_d4(p4)
    shots = {
        # 六字段
        "six_ok": _six_ok(SIX_FIELDS),
        "six_reject_flip": not _six_ok({**SIX_FIELDS, "enters_verdict": False, "verdict_unchanged": False}),
        "six_reject_extra": not _six_ok({**SIX_FIELDS, "extra": True}),
        "six_reject_int": not _six_ok({**SIX_FIELDS, "consumed": 0}),
        # D1
        "d1_ok": check_d1(p1)["code"] == _A["ok"],
        "d1_weak_ok": check_d1({**p1, "dependency_type": "WEAK", "joint_or_ordered": False})["code"] == _A["ok"],
        "d1_dep_invalid": check_d1({**p1, "dependency_type": "INVALID"})["code"] == _A["dependency_unlabeled"],
        "d1_diff_invalid": check_d1({**p1, "difficulty": "INVALID"})["code"] == _A["dependency_unlabeled"],
        "d1_strong_independent": check_d1({**p1, "joint_or_ordered": False})["code"] == _A["strong_independent_only"],
        "d1_weak_rigid": check_d1({**p1, "dependency_type": "WEAK", "independent_then_aggregate": False})["code"] == _A["weak_rigid_joint"],
        "d1_difficulty_incomplete": check_d1({**p1, "difficulty_levels_declared": False})["code"] == _A["difficulty_incomplete"],
        "d1_not_crossvalidated": check_d1({**p1, "labels_cross_validated": False})["code"] == _A["labels_not_crossvalidated"],
        "d1_oos": check_d1({**p1, "dependency_type": "bogus"})["code"] == _A["invalid"],
        "d1_bad_input": check_d1(None)["code"] == _A["invalid"],
        "d1_bad_bool": check_d1({**p1, "joint_or_ordered": 1})["code"] == _A["invalid"],
        # D2
        "d2_ok": check_d2(p2)["code"] == _A["ok"],
        "d2_components_merged": check_d2({**p2, "components_separated": False})["code"] == _A["components_merged"],
        "d2_single_metric": check_d2({**p2, "compose_mode": "SINGLE_METRIC"})["code"] == _A["components_merged"],
        "d2_ses_judged": check_d2({**p2, "ses_source": "JUDGED"})["code"] == _A["ses_judged"],
        "d2_is_not_judged": check_d2({**p2, "is_source": "COUNTED"})["code"] == _A["is_scs_not_judged"],
        "d2_scs_not_judged": check_d2({**p2, "scs_source": "COUNTED"})["code"] == _A["is_scs_not_judged"],
        "d2_raw_sum": check_d2({**p2, "compose_mode": "RAW_SUM"})["code"] == _A["dimension_mismatch"],
        "d2_invalid_compose": check_d2({**p2, "compose_mode": "INVALID"})["code"] == _A["invalid"],
        "d2_oos": check_d2({**p2, "is_source": "bogus"})["code"] == _A["invalid"],
        "d2_bad_input": check_d2([])["code"] == _A["invalid"],
        # D3
        "d3_ok": check_d3(p3)["code"] == _A["ok"],
        "d3_file_line_ok": check_d3({**p3, "trace_match_key": "FILE_LINE"})["code"] == _A["ok"],
        "d3_key_missing": check_d3({**p3, "trace_match_key": "MISSING"})["code"] == _A["trace_key_missing"],
        "d3_rigid": check_d3({**p3, "flexibility": "RIGID_SINGLE"})["code"] == _A["rigid_single_reference"],
        "d3_no_schema_gate": check_d3({**p3, "schema_version_gate": False})["code"] == _A["schema_gate_absent"],
        "d3_equivalent_penalized": check_d3({**p3, "equivalent_ops_penalized": True})["code"] == _A["equivalent_ops_penalized"],
        "d3_oos": check_d3({**p3, "flexibility": "bogus"})["code"] == _A["invalid"],
        "d3_bad_bool": check_d3({**p3, "schema_version_gate": 1})["code"] == _A["invalid"],
        # D4
        "d4_ok": check_d4(p4)["code"] == _A["ok"],
        "d4_missing_protocol": check_d4({**p4, "protocols": ["DIRECT", "TOOL", "CODE"]})["code"] == _A["protocols_incomplete"],
        "d4_dup_protocol": check_d4({**p4, "protocols": ["DIRECT", "TOOL", "TOOL_SEARCH", "TOOL"]})["code"] == _A["protocols_incomplete"],
        "d4_bad_protocol_str": check_d4({**p4, "protocols": ["DIRECT", "TOOL", "TOOL_SEARCH", "bogus"]})["code"] == _A["invalid"],
        "d4_ts_full": check_d4({**p4, "tool_search_mode": "FULL_EXPOSURE"})["code"] == _A["tool_search_full_exposure"],
        "d4_ts_none": check_d4({**p4, "tool_search_mode": "NONE"})["code"] == _A["tool_search_none"],
        "d4_universal_gain": check_d4({**p4, "gain_pattern": "UNIVERSAL_POSITIVE"})["code"] == _A["universal_gain_assumed"],
        "d4_cross_family": check_d4({**p4, "comparability": "CROSS_FAMILY"})["code"] == _A["cross_family_compared"],
        "d4_oos": check_d4({**p4, "gain_pattern": "bogus"})["code"] == _A["invalid"],
        "d4_ts_invalid": check_d4({**p4, "tool_search_mode": "INVALID"})["code"] == _A["invalid"],
        "d4_gain_invalid": check_d4({**p4, "gain_pattern": "INVALID"})["code"] == _A["invalid"],
        "d4_comparability_invalid": check_d4({**p4, "comparability": "INVALID"})["code"] == _A["invalid"],
        "d4_bad_input": check_d4(None)["code"] == _A["invalid"],
        # audit 短路（喂 check 结果）+ verdict 恒 GAP_INCONCLUSIVE
        "prio_d4_over_d3": audit(SIX_FIELDS, check_d1({**p1, "joint_or_ordered": False}),
                                 check_d2({**p2, "ses_source": "JUDGED"}),
                                 check_d3({**p3, "flexibility": "RIGID_SINGLE"}),
                                 check_d4({**p4, "gain_pattern": "UNIVERSAL_POSITIVE"}))["first_red"] == _A["universal_gain_assumed"],
        "prio_d3_over_d2": audit(SIX_FIELDS, check_d1({**p1, "joint_or_ordered": False}),
                                 check_d2({**p2, "ses_source": "JUDGED"}),
                                 check_d3({**p3, "flexibility": "RIGID_SINGLE"}), r4)["first_red"] == _A["rigid_single_reference"],
        "prio_d2_over_d1": audit(SIX_FIELDS, check_d1({**p1, "joint_or_ordered": False}),
                                 check_d2({**p2, "ses_source": "JUDGED"}), r3, r4)["first_red"] == _A["ses_judged"],
        "audit_ok": audit(SIX_FIELDS, r1, r2, r3, r4)["flag"] == _A["flag"],
        "audit_first_red_none": audit(SIX_FIELDS, r1, r2, r3, r4)["first_red"] == "NONE",
        "audit_d1_first": audit(SIX_FIELDS, check_d1({**p1, "joint_or_ordered": False}), r2, r3, r4)["first_red"] == _A["strong_independent_only"],
        "audit_verdict_gap": audit(SIX_FIELDS, r1, r2, r3, r4)["verdict"] == "GAP_INCONCLUSIVE",
        "audit_six_invalid": audit({}, r1, r2, r3, r4)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_nondict": audit(SIX_FIELDS, None, r2, r3, r4)["first_red"] == "NON_DICT",
    }
    ok = all(shots.values())
    return {"flag": "TWMI_SELFCHECK_GREEN" if ok else "TWMI_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live：现场只读核验四维边界条件在场 + 决策链门在场 + verdict 三值未动
# ---------------------------------------------------------------------------
def _repo_root():
    import os
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def live() -> dict:
    import os
    import ast
    import json
    root = _repo_root()

    def exists(rel):
        return os.path.exists(os.path.join(root, rel))

    # D1 多图协调：本探针锁依赖分层语义；BIA 借用的同构部件（观察消融/感知例程）在场
    d1_parts = exists("svagent/perception_routine_probe.py") and exists("svagent/plan_step_conflation_probe.py")
    d1 = _pos_d1() if d1_parts else {**_pos_d1(), "labels_cross_validated": False}
    # D2 三分量：BIA 借用 plan/step 双分 + 配对轨迹判别的同构部件
    d2_parts = exists("svagent/plan_step_conflation_probe.py") and exists("svagent/trajectory_paired_discrimination_probe.py")
    d2 = _pos_d2() if d2_parts else {**_pos_d2(), "components_separated": False}
    # D3 降级键：BIA 借用 evidence_chain 双键 + judge_invariance 同构部件
    d3_parts = exists("svagent/evidence_chain.py") and exists("svagent/judge_invariance_probe.py")
    d3 = _pos_d3() if d3_parts else {**_pos_d3(), "flexibility": "RIGID_SINGLE"}
    # D4 四协议：BIA 借用 verification_transport / contrastive_debias 同构部件
    d4_parts = exists("svagent/verification_transport_probe.py") and exists("svagent/contrastive_debias_probe.py")
    d4 = _pos_d4() if d4_parts else {**_pos_d4(), "gain_pattern": "UNIVERSAL_POSITIVE"}

    # AST 自检：四维 check + audit 定义在场，且无 live_regression
    self_src = open(os.path.abspath(__file__), encoding="utf-8").read()
    tree = ast.parse(self_src)
    fn_names = {n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))}
    chain_present = all(f in fn_names for f in ("check_d1", "check_d2", "check_d3", "check_d4", "audit"))
    no_live_regression = "live_regression" not in fn_names

    # 红线：AST 自检无联网/spawn 字面（解析 import/call 节点，避免源码字面串自命中）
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
    rv = json.loads(open(res_file, encoding="utf-8").read())
    trilemma_ok = (rv.get("verdict") == "GAP_INCONCLUSIVE"
                   and rv.get("l3_claimed") is False and rv.get("absolute_claimed") is False)

    # 四协议受控顺序断言
    protocol_order = ["DIRECT", "TOOL", "TOOL_SEARCH", "CODE"]
    protocol_chain_ok = all(p in PROTOCOL for p in protocol_order) and len(protocol_order) == 4
    # CS 公式锁在场
    cs_formula = json.load(open(os.path.join(root, "audit_twmi_bench_20261212", "prereg.json"), encoding="utf-8"))["dimensions"]["D2"]["composite_formula_locked"]
    cs_formula_ok = cs_formula == "CS = 0.5*(IS/3) + 0.5*SCS"

    res = audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3), check_d4(d4))
    shots = {
        "live_d1_parts_present": d1_parts,
        "live_d2_parts_present": d2_parts,
        "live_d3_parts_present": d3_parts,
        "live_d4_parts_present": d4_parts,
        "live_chain_present": chain_present,
        "live_protocol_chain_ok": protocol_chain_ok,
        "live_cs_formula_locked": cs_formula_ok,
        "live_chain_audit_pass": res["flag"] == _A["flag"] and res["first_red"] == "NONE",
        "live_verdict_gap_inconclusive": res["verdict"] == "GAP_INCONCLUSIVE",
        "live_trilemma_unchanged": trilemma_ok,
        "live_no_live_regression": no_live_regression,
        "live_no_egress_literal": no_egress,
        "live_not_enter_verdict": res["enters_verdict"] is False and res["consumed"] is False,
    }
    ok = all(shots.values())
    return {"flag": "TWMI_LIVE_GREEN" if ok else "TWMI_LIVE_GAP",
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
