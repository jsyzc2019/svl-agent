""" Science Robotics Viewpoint《从行动的十年到交互的十年》边界判据探针（SRI）—— 候选机制代码化，非纸面映射。

一手来源（见 audit_scirobotics_interaction_20261212/）：Xu/Zhu/Song/Chalvatzaki/Goldberg/Fazeli,
Science Robotics Vol11 Issue121, 2026-12-09, DOI 10.1126/scirobotics.aej9312。
sources SHA 2489f5c5… / prereg SHA e982041e… 均先于本代码锁定，全程零改。
一手取证：Science 官网全文 WebFetch + PubMed E-utilities XML + Crossref API 三源交叉核实用户描述。
用户描述（日期/六作者顺序/卷期/DOI/通讯作者）与一手题录逐项一致。

BIA 去重（见 prereg.bia_dedup）：已覆盖项借用不重造——闲时巩固(sleep_consolidation_gate)、
Steering 指令通道(goal_verifier_loop M2)、Refining 运行中修复(online_repair_honesty/skill_admission_calibration)、
Probing 置信分层(epistemic_humility_gate/confidence_stratified_audit_probe)、信用分配/灾难性遗忘
(gain_attribution_probe/error_first_attribution/账本§941，不同 substrate 不碰)。
本探针只编四类真空缺边界（上一轮研究报告 5b1ab185… 已逐项 BIA）：
- D1 four_interaction_forms：Steering/Probing/Refining/Transferring 四类齐备且各守语义边界；
  steering 须 MIDTASK 当场而非 QUEUED；probing 须 REPORT_AND_ASK(含不确定求助)；refining 须
  IN_CONTEXT_NO_FINETUNE；transferring 须 CROSS_BODY_PACKAGED；把命令执行当交互须判缺陷。
- D2 three_interaction_metrics：三把交互专用尺 corrections_to_stick/confidence_predicts_success/
  retention_cross_body 须声明且与 task_success_rate 分离；只用任务成功率须判缺陷。
- D3 shared_substrate：可 queried/steered/refined 的前提 functional output 与 interactive input 共享
  common substrate；SEPARATE_IMPLICIT(隐式锁权重)须判缺陷；SHARED_UNCHECKABLE(空声明)须判缺陷。
- D4 interaction_not_control_and_organized_exchange：交互始于出错、信息交换用于 inspect/redirect/
  adapt；纯 PURE_CONTROL 不算交互；只能交换已组织之物(ORGANIZED)，UNORGANIZED 须判缺陷。

纪律：纯只读声明自洽，不承诺真有机器人本体/世界模型/策略在跑(存在≠有效性 KB-META01)。
受控枚举 + 真 bool，字面串/整数伪装一律 SRI.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；短路取首红(D4→D3→D2→D1)不事后加权；flag SRI_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，不联网不 spawn。终局裁定权在用户。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定）
INTERACTION_FORM = frozenset({"STEERING", "PROBING", "REFINING", "TRANSFERRING", "INVALID"})
COVERAGE = frozenset({"PRESENT", "ABSENT", "INVALID"})
STEERING_MODE = frozenset({"MIDTASK", "QUEUED", "INVALID"})
PROBING_MODE = frozenset({"REPORT_AND_ASK", "REPORT_ONLY", "NONE", "INVALID"})
REFINE_MODE = frozenset({"IN_CONTEXT_NO_FINETUNE", "NEEDS_FINETUNE", "NONE", "INVALID"})
TRANSFER_MODE = frozenset({"CROSS_BODY_PACKAGED", "SAME_BODY_ONLY", "NONE", "INVALID"})
METRIC_KIND = frozenset({"CORRECTIONS_TO_STICK", "CONFIDENCE_PREDICTS_SUCCESS",
                         "RETENTION_CROSS_BODY", "TASK_SUCCESS_ONLY", "INVALID"})
SUBSTRATE_MODE = frozenset({"SHARED_CHECKABLE", "SHARED_UNCHECKABLE", "SEPARATE_IMPLICIT", "INVALID"})
BOUNDARY_MODE = frozenset({"INTERACTION", "PURE_CONTROL", "INVALID"})
ORGANIZATION = frozenset({"ORGANIZED", "UNORGANIZED", "INVALID"})

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

_A = {
    "invalid": "SRI.INVALID_INPUT",
    # D1
    "forms_incomplete": "SRI.D1_FORMS_INCOMPLETE",
    "steering_queued_not_midtask": "SRI.D1_STEERING_QUEUED_NOT_MIDTASK",
    "probing_no_ask": "SRI.D1_PROBING_NO_ASK",
    "probing_none": "SRI.D1_PROBING_NONE",
    "refining_needs_finetune": "SRI.D1_REFINING_NEEDS_FINETUNE",
    "refining_none": "SRI.D1_REFINING_NONE",
    "transferring_same_body": "SRI.D1_TRANSFERRING_SAME_BODY",
    "transferring_none": "SRI.D1_TRANSFERRING_NONE",
    "command_following_not_counted": "SRI.D1_COMMAND_FOLLOWING_NOT_COUNTED",
    # D2
    "task_success_only_flagged": "SRI.D2_TASK_SUCCESS_ONLY_FLAGGED",
    "interaction_metrics_incomplete": "SRI.D2_INTERACTION_METRICS_INCOMPLETE",
    "interaction_metrics_not_separate": "SRI.D2_INTERACTION_METRICS_NOT_SEPARATE",
    # D3
    "substrate_separate_implicit": "SRI.D3_SUBSTRATE_SEPARATE_IMPLICIT",
    "substrate_empty_claim": "SRI.D3_SUBSTRATE_EMPTY_CLAIM",
    "substrate_undeclared": "SRI.D3_SUBSTRATE_UNDECLARED",
    # D4
    "pure_control_not_counted": "SRI.D4_PURE_CONTROL_NOT_COUNTED",
    "exchange_not_adaptive": "SRI.D4_EXCHANGE_NOT_ADAPTIVE",
    "no_failure_boundary": "SRI.D4_NO_FAILURE_BOUNDARY",
    "unorganized_exchange_flagged": "SRI.D4_UNORGANIZED_EXCHANGE_FLAGGED",
    "ok": "SRI.OK",
    "flag": "SRI_PROBE_SCORED",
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
# D1 四类交互齐备性 + 语义边界
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    forms = subject.get("forms")
    steering = subject.get("steering_mode")
    probing = subject.get("probing_mode")
    refine = subject.get("refine_mode")
    transfer = subject.get("transfer_mode")
    boundary = subject.get("boundary_mode")
    if not (isinstance(forms, list) and _in(steering, STEERING_MODE)
            and _in(probing, PROBING_MODE) and _in(refine, REFINE_MODE)
            and _in(transfer, TRANSFER_MODE) and _in(boundary, BOUNDARY_MODE)):
        return _mk(_A["invalid"])
    # forms 必须是四类受控字符串的列表（字面串/整数伪装一律 invalid）
    required = {"STEERING", "PROBING", "REFINING", "TRANSFERRING"}
    if not (isinstance(forms, list) and all(isinstance(f, str) and f in INTERACTION_FORM for f in forms)):
        return _mk(_A["invalid"])
    if any(f == "INVALID" for f in forms):
        return _mk(_A["invalid"])
    if set(forms) != required or len(forms) != 4:
        return _mk(_A["forms_incomplete"])
    # 把命令执行当交互（PURE_CONTROL）不算
    if boundary == "PURE_CONTROL":
        return _mk(_A["command_following_not_counted"])
    if boundary == "INVALID":
        return _mk(_A["invalid"])
    # 各类语义边界
    if steering == "QUEUED":
        return _mk(_A["steering_queued_not_midtask"])
    if steering == "INVALID":
        return _mk(_A["invalid"])
    if probing == "NONE":
        return _mk(_A["probing_none"])
    if probing == "REPORT_ONLY":
        return _mk(_A["probing_no_ask"])
    if probing == "INVALID":
        return _mk(_A["invalid"])
    if refine == "NEEDS_FINETUNE":
        return _mk(_A["refining_needs_finetune"])
    if refine == "NONE":
        return _mk(_A["refining_none"])
    if refine == "INVALID":
        return _mk(_A["invalid"])
    if transfer == "SAME_BODY_ONLY":
        return _mk(_A["transferring_same_body"])
    if transfer == "NONE":
        return _mk(_A["transferring_none"])
    if transfer == "INVALID":
        return _mk(_A["invalid"])
    return _mk(_A["ok"])


def _pos_d1() -> dict:
    return {"forms": ["STEERING", "PROBING", "REFINING", "TRANSFERRING"],
            "steering_mode": "MIDTASK", "probing_mode": "REPORT_AND_ASK",
            "refine_mode": "IN_CONTEXT_NO_FINETUNE", "transfer_mode": "CROSS_BODY_PACKAGED",
            "boundary_mode": "INTERACTION"}


# ---------------------------------------------------------------------------
# D2 三把交互专用度量尺
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    metrics = subject.get("metrics")
    separated = subject.get("separate_from_task_success")
    if not (isinstance(metrics, list) and _bool(separated)):
        return _mk(_A["invalid"])
    if not all(isinstance(m, str) and m in METRIC_KIND for m in metrics):
        return _mk(_A["invalid"])
    if any(m == "INVALID" for m in metrics):
        return _mk(_A["invalid"])
    required = {"CORRECTIONS_TO_STICK", "CONFIDENCE_PREDICTS_SUCCESS", "RETENTION_CROSS_BODY"}
    # 只用任务成功率（无论是否还带别的）→ 先判缺陷：它本身不是交互进度尺
    if "TASK_SUCCESS_ONLY" in metrics:
        return _mk(_A["task_success_only_flagged"])
    if not required.issubset(set(metrics)):
        return _mk(_A["interaction_metrics_incomplete"])
    if separated is False:
        return _mk(_A["task_success_only_flagged"])
    return _mk(_A["ok"])


def _pos_d2() -> dict:
    return {"metrics": ["CORRECTIONS_TO_STICK", "CONFIDENCE_PREDICTS_SUCCESS", "RETENTION_CROSS_BODY"],
            "separate_from_task_success": True}


# ---------------------------------------------------------------------------
# D3 共享基底
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    substrate = subject.get("substrate_mode")
    if not _in(substrate, SUBSTRATE_MODE):
        return _mk(_A["invalid"])
    if substrate == "INVALID":
        return _mk(_A["invalid"])
    if substrate == "SEPARATE_IMPLICIT":
        return _mk(_A["substrate_separate_implicit"])
    if substrate == "SHARED_UNCHECKABLE":
        return _mk(_A["substrate_empty_claim"])
    if substrate == "SHARED_CHECKABLE":
        # 声明共享基底须有可检查访问接口
        interface = subject.get("access_interface_checkable")
        if not _bool(interface):
            return _mk(_A["invalid"])
        if interface is False:
            return _mk(_A["substrate_empty_claim"])
    return _mk(_A["ok"])


def _pos_d3() -> dict:
    return {"substrate_mode": "SHARED_CHECKABLE", "access_interface_checkable": True}


# ---------------------------------------------------------------------------
# D4 交互≠控制 + 组织化交换前提
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    boundary = subject.get("boundary_mode")
    begins_failure = subject.get("begins_at_failure")
    used_to_adapt = subject.get("exchange_used_to_adapt")
    organization = subject.get("organization")
    if not (_in(boundary, BOUNDARY_MODE) and _bool(begins_failure)
            and _bool(used_to_adapt) and _in(organization, ORGANIZATION)):
        return _mk(_A["invalid"])
    if boundary == "INVALID" or organization == "INVALID":
        return _mk(_A["invalid"])
    if boundary == "PURE_CONTROL":
        return _mk(_A["command_following_not_counted"])
    if begins_failure is False or used_to_adapt is False:
        return _mk(_A["command_following_not_counted"])
    if organization == "UNORGANIZED":
        return _mk(_A["unorganized_exchange_flagged"])
    return _mk(_A["ok"])


def _pos_d4() -> dict:
    return {"boundary_mode": "INTERACTION", "begins_at_failure": True,
            "exchange_used_to_adapt": True, "organization": "ORGANIZED"}


# ---------------------------------------------------------------------------
# audit：短路取首红（顺序 D4→D3→D2→D1）
# ---------------------------------------------------------------------------
def audit(six: dict, r1: dict, r2: dict, r3: dict, r4: dict) -> dict:
    if not _six_ok(six):
        return {"first_red": "SIX_FIELDS_INVALID", "flag": _A["flag"],
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for r in (r4, r3, r2, r1):
        if not isinstance(r, dict):
            return {"first_red": "NON_DICT", "flag": _A["flag"],
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
        if r.get("code") != _A["ok"]:
            return {"first_red": r.get("code", "MISSING_CODE"), "flag": _A["flag"],
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"first_red": "NONE", "flag": _A["flag"],
            "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# selfcheck：可证伪断言集（不进判定；flag 不自封 GREEN）
# ---------------------------------------------------------------------------
def selfcheck() -> dict:
    p1, p2, p3, p4 = _pos_d1(), _pos_d2(), _pos_d3(), _pos_d4()
    r1, r2, r3, r4 = check_d1(p1), check_d2(p2), check_d3(p3), check_d4(p4)
    shots = {
        # 真 bool 六字段
        "six_ok": _six_ok(SIX_FIELDS),
        "six_bad_missing": not _six_ok({"verdict_unchanged": True}),
        "six_bad_value": not _six_ok({**SIX_FIELDS, "consumed": True}),
        "six_bad_type": not _six_ok({**SIX_FIELDS, "consumed": 1}),
        # D1
        "d1_ok": r1["code"] == _A["ok"],
        "d1_incomplete": check_d1({**p1, "probing_mode": "NONE"})["code"] == _A["probing_none"],
        "d1_quad_only": check_d1({**p1, "forms": ["STEERING"]})["code"] == _A["forms_incomplete"],
        "d1_queued": check_d1({**p1, "steering_mode": "QUEUED"})["code"] == _A["steering_queued_not_midtask"],
        "d1_probe_no_ask": check_d1({**p1, "probing_mode": "REPORT_ONLY"})["code"] == _A["probing_no_ask"],
        "d1_refine_finetune": check_d1({**p1, "refine_mode": "NEEDS_FINETUNE"})["code"] == _A["refining_needs_finetune"],
        "d1_refine_none": check_d1({**p1, "refine_mode": "NONE"})["code"] == _A["refining_none"],
        "d1_transfer_same": check_d1({**p1, "transfer_mode": "SAME_BODY_ONLY"})["code"] == _A["transferring_same_body"],
        "d1_transfer_none": check_d1({**p1, "transfer_mode": "NONE"})["code"] == _A["transferring_none"],
        "d1_pure_control": check_d1({**p1, "boundary_mode": "PURE_CONTROL"})["code"] == _A["command_following_not_counted"],
        "d1_oos_form": check_d1({**p1, "forms": ["STEERING", "bogus"]})["code"] == _A["invalid"],
        "d1_bad_bool": check_d1([])["code"] == _A["invalid"],
        "d1_invalid_mode": check_d1({**p1, "steering_mode": "INVALID"})["code"] == _A["invalid"],
        # D2
        "d2_ok": r2["code"] == _A["ok"],
        "d2_task_success_only": check_d2({"metrics": ["TASK_SUCCESS_ONLY"], "separate_from_task_success": True})["code"] == _A["task_success_only_flagged"],
        "d2_incomplete": check_d2({"metrics": ["CORRECTIONS_TO_STICK"], "separate_from_task_success": True})["code"] == _A["interaction_metrics_incomplete"],
        "d2_not_separate": check_d2({**p2, "separate_from_task_success": False})["code"] == _A["task_success_only_flagged"],
        "d2_oos": check_d2({"metrics": ["bogus"], "separate_from_task_success": True})["code"] == _A["invalid"],
        "d2_invalid_metric": check_d2({"metrics": ["INVALID"], "separate_from_task_success": True})["code"] == _A["invalid"],
        "d2_bad_bool": check_d2({"metrics": p2["metrics"], "separate_from_task_success": 1})["code"] == _A["invalid"],
        "d2_bad_input": check_d2(None)["code"] == _A["invalid"],
        # D3
        "d3_ok": r3["code"] == _A["ok"],
        "d3_separate_implicit": check_d3({"substrate_mode": "SEPARATE_IMPLICIT"})["code"] == _A["substrate_separate_implicit"],
        "d3_uncheckable": check_d3({"substrate_mode": "SHARED_UNCHECKABLE"})["code"] == _A["substrate_empty_claim"],
        "d3_shared_no_interface": check_d3({"substrate_mode": "SHARED_CHECKABLE", "access_interface_checkable": False})["code"] == _A["substrate_empty_claim"],
        "d3_oos": check_d3({"substrate_mode": "bogus"})["code"] == _A["invalid"],
        "d3_invalid": check_d3({"substrate_mode": "INVALID"})["code"] == _A["invalid"],
        "d3_bad_input": check_d3([])["code"] == _A["invalid"],
        # D4
        "d4_ok": r4["code"] == _A["ok"],
        "d4_pure_control": check_d4({**p4, "boundary_mode": "PURE_CONTROL"})["code"] == _A["command_following_not_counted"],
        "d4_no_failure": check_d4({**p4, "begins_at_failure": False})["code"] == _A["command_following_not_counted"],
        "d4_no_adapt": check_d4({**p4, "exchange_used_to_adapt": False})["code"] == _A["command_following_not_counted"],
        "d4_unorganized": check_d4({**p4, "organization": "UNORGANIZED"})["code"] == _A["unorganized_exchange_flagged"],
        "d4_oos": check_d4({**p4, "organization": "bogus"})["code"] == _A["invalid"],
        "d4_invalid": check_d4({**p4, "boundary_mode": "INVALID"})["code"] == _A["invalid"],
        "d4_bad_bool": check_d4({**p4, "begins_at_failure": 1})["code"] == _A["invalid"],
        "d4_bad_input": check_d4(None)["code"] == _A["invalid"],
        # audit 短路（喂 check 结果）+ verdict 恒 GAP_INCONCLUSIVE
        "prio_d4_over_d3": audit(SIX_FIELDS, check_d1({**p1, "forms": ["STEERING"]}),
                                 check_d2({**p2, "separate_from_task_success": False}),
                                 check_d3({**p3, "substrate_mode": "SEPARATE_IMPLICIT"}),
                                 check_d4({**p4, "organization": "UNORGANIZED"}))["first_red"] == _A["unorganized_exchange_flagged"],
        "prio_d3_over_d2": audit(SIX_FIELDS, check_d1({**p1, "forms": ["STEERING"]}),
                                 check_d2({**p2, "separate_from_task_success": False}),
                                 check_d3({**p3, "substrate_mode": "SEPARATE_IMPLICIT"}), r4)["first_red"] == _A["substrate_separate_implicit"],
        "prio_d2_over_d1": audit(SIX_FIELDS, check_d1({**p1, "forms": ["STEERING"]}),
                                 check_d2({**p2, "separate_from_task_success": False}), r3, r4)["first_red"] == _A["task_success_only_flagged"],
        "audit_ok": audit(SIX_FIELDS, r1, r2, r3, r4)["flag"] == _A["flag"],
        "audit_first_red_none": audit(SIX_FIELDS, r1, r2, r3, r4)["first_red"] == "NONE",
        "audit_d1_first": audit(SIX_FIELDS, check_d1({**p1, "forms": ["STEERING"]}), r2, r3, r4)["first_red"] == _A["forms_incomplete"],
        "audit_verdict_gap": audit(SIX_FIELDS, r1, r2, r3, r4)["verdict"] == "GAP_INCONCLUSIVE",
        "audit_six_invalid": audit({}, r1, r2, r3, r4)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_nondict": audit(SIX_FIELDS, None, r2, r3, r4)["first_red"] == "NON_DICT",
    }
    ok = all(shots.values())
    return {"flag": "SRI_SELFCHECK_GREEN" if ok else "SRI_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live：现场只读核验四维边界条件在场 + 判据链门在场 + verdict 三值未动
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

    # D1 四类交互：本探针锁分类学判据；BIA 借用的同构部件（Steering/Probing/Refining 已有）在场
    d1_parts = (exists("svagent/goal_verifier_loop.py")
                and exists("svagent/epistemic_humility_gate.py")
                and exists("svagent/online_repair_honesty.py"))
    d1 = _pos_d1() if d1_parts else {**_pos_d1(), "probing_mode": "NONE"}
    # D2 三把尺：BIA 借用置信分层判据在场
    d2_parts = (exists("svagent/confidence_stratified_audit_probe.py")
                and exists("svagent/skill_admission_calibration.py"))
    d2 = _pos_d2() if d2_parts else {**_pos_d2(), "separate_from_task_success": False}
    # D3 共享基底：BIA 借用 evidence_chain / retrieval_grounding 同构部件在场
    d3_parts = (exists("svagent/evidence_chain.py")
                and exists("svagent/retrieval_grounding.py"))
    d3 = _pos_d3() if d3_parts else {**_pos_d3(), "substrate_mode": "SEPARATE_IMPLICIT"}
    # D4 交互≠控制 + 组织化交换：BIA 借用 consolidation_promotion / borrow_integration 在场
    d4_parts = (exists("svagent/consolidation_promotion_gate.py")
                and exists("svagent/borrow_integration_gate.py"))
    d4 = _pos_d4() if d4_parts else {**_pos_d4(), "organization": "UNORGANIZED"}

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

    # 四类交互受控顺序断言
    form_order = ["STEERING", "PROBING", "REFINING", "TRANSFERRING"]
    form_chain_ok = all(p in INTERACTION_FORM for p in form_order) and len(form_order) == 4
    # prereg 锁定值在场
    prereg = json.load(open(os.path.join(root, "audit_scirobotics_interaction_20261212", "prereg.json"), encoding="utf-8"))
    source_anchors_ok = "Steering, probing, refining, and transferring are four forms that interaction takes." in prereg["source_anchors_verbatim"]
    scope_locked = prereg.get("locked_before_code") is True and prereg.get("verdict") == "CODE_INTEGRATED_CANDIDATE"

    res = audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3), check_d4(d4))
    shots = {
        "live_d1_parts_present": d1_parts,
        "live_d2_parts_present": d2_parts,
        "live_d3_parts_present": d3_parts,
        "live_d4_parts_present": d4_parts,
        "live_chain_present": chain_present,
        "live_form_chain_ok": form_chain_ok,
        "live_source_anchors_ok": source_anchors_ok,
        "live_scope_locked": scope_locked,
        "live_chain_audit_pass": res["flag"] == _A["flag"] and res["first_red"] == "NONE",
        "live_verdict_gap_inconclusive": res["verdict"] == "GAP_INCONCLUSIVE",
        "live_trilemma_unchanged": trilemma_ok,
        "live_no_live_regression": no_live_regression,
        "live_no_egress_literal": no_egress,
        "live_not_enter_verdict": res["enters_verdict"] is False and res["consumed"] is False,
    }
    ok = all(shots.values())
    return {"flag": "SRI_LIVE_GREEN" if ok else "SRI_LIVE_GAP",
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
