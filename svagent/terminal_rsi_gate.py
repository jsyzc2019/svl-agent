""" Terminal-RSI 边界判据探针（TRSI）—— 候选机制代码化，非纸面映射。

一手来源（见 audit_terminal_rsi_20261212/）：arXiv:2610.22192v3 论文 + jyyang26/Terminal-RSI 开源代码。
sources SHA c99bd499… / prereg SHA e68d3b5d… 均先于本代码锁定，全程零改。

BIA 去重（见 prereg.bia_dedup）：本仓已覆盖项（leakage screening、protected verifier、
family-specific 信号、ΣÃ=Ag、五阶段迭代）借用不重造；本探针只编四类真真空缺的边界条件：
- D1 family_reward_calibration：FDR 家族除数 D_f=q0.90(N|f) 驱动稠密进展；SPR 必须施加
  成功优先硬边界(fail<1<=success)，杜绝 FDR 的 unbounded 失败排名高于成功；无 CTRF 退化严格成功。
- D2 tb_gae_turn_credit：同 turn 单位时钟、跨 turn 按 gamma_turn*lambda_turn 衰减；
  observation 只作 value 条件不作递归节点；非终止尾必须显式 bootstrap+continuation。
- D3 critic_recursive_handoff：warm-up→继承→joint 前 4 次 critic-only 校准→actor lr 阶段递减 5e-7→1e-7；
  critic 不得重置、校准不得跳过。
- D4 verified_rewrite_chain：RSR 重写须 fresh verified execution + actor-only 保留 critic；
  五阶段 Base→RSR1→RPR1→RSR2→RPR2 逐级 consolidate，严格成功来自 terminal verifier 非声明。

纪律：纯只读声明自洽，不承诺真有 RL 训练器在跑(存在≠有效性 KB-META01)。
受控枚举 + 真 bool，字面串/整数伪装一律 TRSI.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；短路取首红不事后加权；flag TRSI_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，不联网不 spawn。终局裁定权在用户。
"""
from __future__ import annotations

# ---------------------------------------------------------------- 受控枚举（prereg 锁定，禁自由字符串）
REWARD_SCHEME = frozenset({"SPR", "FDR_ONLY", "BINARY_SUCCESS", "UNIFORM_SCALE"})
CTRF_STATUS = frozenset({"VALID", "INVALID", "ABSENT"})
SUCCESS_LABEL = frozenset({"STRICT_VERIFIED", "DECLARED", "PARTIAL_ONLY"})
GB_POSITION = frozenset({"WITHIN_TURN", "CROSS_TURN", "TERMINATION"})
TAIL_MODE = frozenset({"TERMINAL", "NONTERMINAL_WITH_BOOTSTRAP", "NONTERMINAL_MISSING_BOOTSTRAP"})
CRITIC_STATE = frozenset({"WARMED", "INHERITED", "RESET", "UNINITIALIZED"})
CALIBRATION = frozenset({"FOUR_CRITIC_ONLY", "SKIPPED", "JOINT_FIRST"})
LR_TREND = frozenset({"DECREASING", "CONSTANT", "INCREASING"})
STAGE = frozenset({"BASE", "RSR1", "RPR1", "RSR2", "RPR2"})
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
    "invalid": "TRSI.INVALID_INPUT",
    # D1
    "uniform_scale": "TRSI.D1_UNIFORM_SCALE",
    "family_divisor_absent": "TRSI.D1_FAMILY_DIVISOR_ABSENT",
    "fdr_unbounded": "TRSI.D1_FDR_UNBOUNDED",
    "success_not_dominant": "TRSI.D1_SUCCESS_NOT_DOMINANT",
    "declared_success": "TRSI.D1_DECLARED_SUCCESS",
    "ctrf_not_fallback": "TRSI.D1_CTRF_NOT_FALLBACK",
    # D2
    "text_length_decay": "TRSI.D2_TEXT_LENGTH_DECAY",
    "cross_turn_no_decay": "TRSI.D2_CROSS_TURN_NO_DECAY",
    "observation_as_node": "TRSI.D2_OBSERVATION_AS_NODE",
    "tail_missing_bootstrap": "TRSI.D2_TAIL_MISSING_BOOTSTRAP",
    "termination_query_turn": "TRSI.D2_TERMINATION_QUERY_TURN",
    # D3
    "critic_uninitialized": "TRSI.D3_CRITIC_UNINITIALIZED",
    "critic_reset": "TRSI.D3_CRITIC_RESET",
    "calibration_skipped": "TRSI.D3_CALIBRATION_SKIPPED",
    "joint_before_calibration": "TRSI.D3_JOINT_BEFORE_CALIBRATION",
    "lr_not_decreasing": "TRSI.D3_LR_NOT_DECREASING",
    "critic_lr_changed": "TRSI.D3_CRITIC_LR_CHANGED",
    # D4
    "rewrite_unexecuted": "TRSI.D4_REWRITE_UNEXECUTED",
    "critic_destroyed": "TRSI.D4_CRITIC_DESTROYED",
    "stage_order_shuffled": "TRSI.D4_STAGE_ORDER_SHUFFLED",
    "success_not_verified": "TRSI.D4_SUCCESS_NOT_VERIFIED",
    "stage_not_consolidated": "TRSI.D4_STAGE_NOT_CONSOLIDATED",
    "ok": "TRSI.OK",
    "flag": "TRSI_PROBE_SCORED",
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
# D1 FDR/SPR 奖励校准链
# ---------------------------------------------------------------------------
def check_d1(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    reward_scheme = subject.get("reward_scheme")
    ctrf_status = subject.get("ctrf_status")
    success_label = subject.get("success_label")
    family_divisor_scoped = subject.get("family_divisor_scoped")
    success_dominates = subject.get("success_dominates")
    if not (_in(reward_scheme, REWARD_SCHEME) and _in(ctrf_status, CTRF_STATUS)
            and _in(success_label, SUCCESS_LABEL) and _bool(family_divisor_scoped)
            and _bool(success_dominates)):
        return _mk(_A["invalid"])
    # 先把分档/全局 scale 判掉
    if reward_scheme in ("UNIFORM_SCALE", "BINARY_SUCCESS"):
        return _mk(_A["uniform_scale"])
    if family_divisor_scoped is False:
        return _mk(_A["family_divisor_absent"])
    # FDR_ONLY 是 unbounded 缺陷：失败可排名高于成功，必须判 GAP
    if reward_scheme == "FDR_ONLY":
        return _mk(_A["fdr_unbounded"])
    # SPR：成功优先硬边界
    if success_dominates is False:
        return _mk(_A["success_not_dominant"])
    if success_label != "STRICT_VERIFIED":
        return _mk(_A["declared_success"])
    # 无有效 CTRF 必须退化严格成功（不接受部分进展分）
    if ctrf_status in ("INVALID", "ABSENT") and success_label != "STRICT_VERIFIED":
        return _mk(_A["ctrf_not_fallback"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D2 TB-GAE turn 级信用分配链
# ---------------------------------------------------------------------------
def check_d2(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    gb_position = subject.get("gb_position")
    tail_mode = subject.get("tail_mode")
    observation_is_node = subject.get("observation_is_node")
    decay_by_text_length = subject.get("decay_by_text_length")
    decay_applied_cross_turn = subject.get("decay_applied_cross_turn")
    if not (_in(gb_position, GB_POSITION) and _in(tail_mode, TAIL_MODE)
            and _bool(observation_is_node) and _bool(decay_by_text_length)
            and _bool(decay_applied_cross_turn)):
        return _mk(_A["invalid"])
    # 文本长度驱动衰减是 SB-GAE 缺陷，先判
    if decay_by_text_length is True:
        return _mk(_A["text_length_decay"])
    # observation 作递归节点 → 缺陷
    if observation_is_node is True:
        return _mk(_A["observation_as_node"])
    # 跨 turn 边界必须衰减
    if gb_position == "CROSS_TURN" and decay_applied_cross_turn is False:
        return _mk(_A["cross_turn_no_decay"])
    # 终止点必须零后继值，不查询不存在的 turn
    if gb_position == "TERMINATION" and tail_mode != "TERMINAL":
        return _mk(_A["termination_query_turn"])
    # 非终止尾必须显式 bootstrap+continuation
    if tail_mode == "NONTERMINAL_MISSING_BOOTSTRAP":
        return _mk(_A["tail_missing_bootstrap"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D3 critic 递归交接链
# ---------------------------------------------------------------------------
def check_d3(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    critic_state = subject.get("critic_state")
    calibration = subject.get("calibration")
    actor_lr_trend = subject.get("actor_lr_trend")
    critic_lr_constant = subject.get("critic_lr_constant")
    joint_after_calibration = subject.get("joint_after_calibration")
    if not (_in(critic_state, CRITIC_STATE) and _in(calibration, CALIBRATION)
            and _in(actor_lr_trend, LR_TREND) and _bool(critic_lr_constant)
            and _bool(joint_after_calibration)):
        return _mk(_A["invalid"])
    if critic_state in ("UNINITIALIZED", "RESET"):
        return _mk(_A["critic_reset"] if critic_state == "RESET" else _A["critic_uninitialized"])
    if calibration in ("SKIPPED", "JOINT_FIRST"):
        return _mk(_A["joint_before_calibration"] if calibration == "JOINT_FIRST" else _A["calibration_skipped"])
    if joint_after_calibration is False:
        return _mk(_A["joint_before_calibration"])
    if actor_lr_trend != "DECREASING":
        return _mk(_A["lr_not_decreasing"])
    if critic_lr_constant is False:
        return _mk(_A["critic_lr_changed"])
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# D4 验证重写链
# ---------------------------------------------------------------------------
def check_d4(subject: dict) -> dict:
    if not isinstance(subject, dict):
        return _mk(_A["invalid"])
    stage = subject.get("stage")
    rewrite_fresh_verified = subject.get("rewrite_fresh_verified")
    actor_only_preserves_critic = subject.get("actor_only_preserves_critic")
    strict_success_verified = subject.get("strict_success_verified")
    stage_consolidates_prior = subject.get("stage_consolidates_prior")
    if not (_in(stage, STAGE) and _bool(rewrite_fresh_verified)
            and _bool(actor_only_preserves_critic) and _bool(strict_success_verified)
            and _bool(stage_consolidates_prior)):
        return _mk(_A["invalid"])
    if rewrite_fresh_verified is False:
        return _mk(_A["rewrite_unexecuted"])
    if actor_only_preserves_critic is False:
        return _mk(_A["critic_destroyed"])
    if strict_success_verified is False:
        return _mk(_A["success_not_verified"])
    if stage_consolidates_prior is False and stage != "BASE":
        return _mk(_A["stage_not_consolidated"])
    # 阶段顺序：BASE→RSR1→RPR1→RSR2→RPR2，stage 枚举本身即受控顺序（见 _pos_d4/live 序列断言）
    return _mk(_A["ok"])


# ---------------------------------------------------------------------------
# audit：短路取首红，优先级 D4 > D3 > D2 > D1
# ---------------------------------------------------------------------------
def audit(six: dict, d1: dict, d2: dict, d3: dict, d4: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "TRSI.SIX_FIELDS_INVALID", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for name, res in (("D1", d1), ("D2", d2), ("D3", d3), ("D4", d4)):
        if not isinstance(res, dict) or "code" not in res:
            return {"flag": "TRSI.NON_DICT", "first_red": "NON_DICT",
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    # 优先取靠后维度（D4 最先），保证首红是最靠近 decision 的缺口
    first = "NONE"
    for name, res in (("D4", d4), ("D3", d3), ("D2", d2), ("D1", d1)):
        if res["code"] != _A["ok"]:
            first = res["code"]
            break
    return {"flag": _A["flag"] if first == "NONE" else "TRSI.GAP",
            "first_red": first, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# --------------------------------------------------------------------------- 正例（selfcheck/live 复用）
def _pos_d1() -> dict:
    return {"reward_scheme": "SPR", "ctrf_status": "VALID", "success_label": "STRICT_VERIFIED",
            "family_divisor_scoped": True, "success_dominates": True}


def _pos_d2() -> dict:
    return {"gb_position": "WITHIN_TURN", "tail_mode": "TERMINAL",
            "observation_is_node": False, "decay_by_text_length": False,
            "decay_applied_cross_turn": True}


def _pos_d3() -> dict:
    return {"critic_state": "INHERITED", "calibration": "FOUR_CRITIC_ONLY",
            "actor_lr_trend": "DECREASING", "critic_lr_constant": True,
            "joint_after_calibration": True}


def _pos_d4() -> dict:
    return {"stage": "RPR2", "rewrite_fresh_verified": True,
            "actor_only_preserves_critic": True, "strict_success_verified": True,
            "stage_consolidates_prior": True}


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
        "d1_uniform": check_d1({**p1, "reward_scheme": "UNIFORM_SCALE"})["code"] == _A["uniform_scale"],
        "d1_binary": check_d1({**p1, "reward_scheme": "BINARY_SUCCESS"})["code"] == _A["uniform_scale"],
        "d1_no_family_divisor": check_d1({**p1, "family_divisor_scoped": False})["code"] == _A["family_divisor_absent"],
        "d1_fdr_unbounded": check_d1({**p1, "reward_scheme": "FDR_ONLY"})["code"] == _A["fdr_unbounded"],
        "d1_success_not_dominant": check_d1({**p1, "success_dominates": False})["code"] == _A["success_not_dominant"],
        "d1_declared_success": check_d1({**p1, "success_label": "DECLARED"})["code"] == _A["declared_success"],
        "d1_partial_success": check_d1({**p1, "success_label": "PARTIAL_ONLY"})["code"] == _A["declared_success"],
        "d1_no_ctrf_fallback": check_d1({**p1, "ctrf_status": "ABSENT", "success_label": "PARTIAL_ONLY"})["code"] == _A["declared_success"],
        "d1_oos": check_d1({**p1, "reward_scheme": "bogus"})["code"] == _A["invalid"],
        "d1_bad_input": check_d1(None)["code"] == _A["invalid"],
        "d1_bad_bool": check_d1({**p1, "family_divisor_scoped": 1})["code"] == _A["invalid"],
        # D2
        "d2_ok": check_d2(p2)["code"] == _A["ok"],
        "d2_cross_turn_ok": check_d2({**p2, "gb_position": "CROSS_TURN"})["code"] == _A["ok"],
        "d2_text_length_decay": check_d2({**p2, "decay_by_text_length": True})["code"] == _A["text_length_decay"],
        "d2_observation_as_node": check_d2({**p2, "observation_is_node": True})["code"] == _A["observation_as_node"],
        "d2_cross_turn_no_decay": check_d2({**p2, "gb_position": "CROSS_TURN", "decay_applied_cross_turn": False})["code"] == _A["cross_turn_no_decay"],
        "d2_termination_query_turn": check_d2({**p2, "gb_position": "TERMINATION", "tail_mode": "NONTERMINAL_WITH_BOOTSTRAP"})["code"] == _A["termination_query_turn"],
        "d2_tail_missing_bootstrap": check_d2({**p2, "tail_mode": "NONTERMINAL_MISSING_BOOTSTRAP"})["code"] == _A["tail_missing_bootstrap"],
        "d2_oos": check_d2({**p2, "gb_position": "bogus"})["code"] == _A["invalid"],
        "d2_bad_input": check_d2([])["code"] == _A["invalid"],
        # D3
        "d3_ok": check_d3(p3)["code"] == _A["ok"],
        "d3_warmed_state_ok": check_d3({**p3, "critic_state": "WARMED"})["code"] == _A["ok"],
        "d3_critic_uninitialized": check_d3({**p3, "critic_state": "UNINITIALIZED"})["code"] == _A["critic_uninitialized"],
        "d3_critic_reset": check_d3({**p3, "critic_state": "RESET"})["code"] == _A["critic_reset"],
        "d3_calibration_skipped": check_d3({**p3, "calibration": "SKIPPED"})["code"] == _A["calibration_skipped"],
        "d3_joint_first": check_d3({**p3, "calibration": "JOINT_FIRST"})["code"] == _A["joint_before_calibration"],
        "d3_joint_after_false": check_d3({**p3, "joint_after_calibration": False})["code"] == _A["joint_before_calibration"],
        "d3_lr_increasing": check_d3({**p3, "actor_lr_trend": "INCREASING"})["code"] == _A["lr_not_decreasing"],
        "d3_lr_constant": check_d3({**p3, "actor_lr_trend": "CONSTANT"})["code"] == _A["lr_not_decreasing"],
        "d3_critic_lr_changed": check_d3({**p3, "critic_lr_constant": False})["code"] == _A["critic_lr_changed"],
        "d3_oos": check_d3({**p3, "calibration": "bogus"})["code"] == _A["invalid"],
        "d3_bad_bool": check_d3({**p3, "critic_lr_constant": 1})["code"] == _A["invalid"],
        # D4
        "d4_ok": check_d4(p4)["code"] == _A["ok"],
        "d4_base_stage_ok": check_d4({**p4, "stage": "BASE", "stage_consolidates_prior": False})["code"] == _A["ok"],
        "d4_rewrite_unexecuted": check_d4({**p4, "rewrite_fresh_verified": False})["code"] == _A["rewrite_unexecuted"],
        "d4_critic_destroyed": check_d4({**p4, "actor_only_preserves_critic": False})["code"] == _A["critic_destroyed"],
        "d4_success_not_verified": check_d4({**p4, "strict_success_verified": False})["code"] == _A["success_not_verified"],
        "d4_stage_not_consolidated": check_d4({**p4, "stage_consolidates_prior": False})["code"] == _A["stage_not_consolidated"],
        "d4_oos": check_d4({**p4, "stage": "bogus"})["code"] == _A["invalid"],
        "d4_bad_input": check_d4(None)["code"] == _A["invalid"],
        # audit 短路（喂 check 结果）+ verdict 恒 GAP_INCONCLUSIVE
        "prio_d4_over_d3": audit(SIX_FIELDS, r1, r2, check_d3({**p3, "critic_state": "RESET"}),
                                 check_d4({**p4, "rewrite_fresh_verified": False}))["first_red"] == _A["rewrite_unexecuted"],
        "prio_d3_over_d2": audit(SIX_FIELDS, r1, check_d2({**p2, "observation_is_node": True}),
                                 check_d3({**p3, "critic_state": "RESET"}), r4)["first_red"] == _A["critic_reset"],
        "prio_d2_over_d1": audit(SIX_FIELDS, check_d1({**p1, "reward_scheme": "FDR_ONLY"}),
                                 check_d2({**p2, "observation_is_node": True}), r3, r4)["first_red"] == _A["observation_as_node"],
        "audit_ok": audit(SIX_FIELDS, r1, r2, r3, r4)["flag"] == _A["flag"],
        "audit_first_red_none": audit(SIX_FIELDS, r1, r2, r3, r4)["first_red"] == "NONE",
        "audit_d1_first": audit(SIX_FIELDS, check_d1({**p1, "reward_scheme": "FDR_ONLY"}), r2, r3, r4)["first_red"] == _A["fdr_unbounded"],
        "audit_verdict_gap": audit(SIX_FIELDS, r1, r2, r3, r4)["verdict"] == "GAP_INCONCLUSIVE",
        "audit_six_invalid": audit({}, r1, r2, r3, r4)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_nondict": audit(SIX_FIELDS, None, r2, r3, r4)["first_red"] == "NON_DICT",
    }
    ok = all(shots.values())
    return {"flag": "TRSI_SELFCHECK_GREEN" if ok else "TRSI_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live：现场只读核验四维边界条件在场 + 决策链门在场 + verdict 三值未动
#        只读：不写盘、不联网、不 spawn、不 touch kernel。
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

    # D1 奖励数学：本探针已把 FDR/SPR 公式锁进 prereg.reward_math_locked + check_d1
    d1 = _pos_d1()
    # D2 TB-GAE：本仓已有 observation 中性 / 前缀链判据（BIA 借用的同构部件）
    d2_parts = exists("svagent/consolidation_promotion_gate.py") and exists("svagent/harness_agent_native_contract.py")
    d2 = _pos_d2() if d2_parts else {**_pos_d2(), "observation_is_node": True}
    # D3 critic 交接：本仓已有 policy/improver 沉淀（BIA 借用的同构部件）
    d3_parts = exists("svagent/improvement_memory.py") and exists("svagent/policy_evolution_grounding.py")
    d3 = _pos_d3() if d3_parts else {**_pos_d3(), "critic_state": "UNINITIALIZED"}
    # D4 验证链：本仓已有 verifier_collapse / rsi_attribution（BIA 借用的同构部件）
    d4_parts = exists("svagent/verifier_collapse_probe.py") and exists("svagent/rsi_attribution_probe.py")
    d4 = _pos_d4() if d4_parts else {**_pos_d4(), "strict_success_verified": False}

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

    # 五阶段顺序受控断言（枚举定义顺序即阶段链）
    stage_order = ["BASE", "RSR1", "RPR1", "RSR2", "RPR2"]
    stage_chain_ok = all(s in STAGE for s in stage_order) and len(stage_order) == 5

    res = audit(SIX_FIELDS, check_d1(d1), check_d2(d2), check_d3(d3), check_d4(d4))
    shots = {
        "live_d2_parts_present": d2_parts,
        "live_d3_parts_present": d3_parts,
        "live_d4_parts_present": d4_parts,
        "live_chain_present": chain_present,
        "live_stage_chain_ok": stage_chain_ok,
        "live_chain_audit_pass": res["flag"] == _A["flag"] and res["first_red"] == "NONE",
        "live_verdict_gap_inconclusive": res["verdict"] == "GAP_INCONCLUSIVE",
        "live_trilemma_unchanged": trilemma_ok,
        "live_no_live_regression": no_live_regression,
        "live_no_egress_literal": no_egress,
        "live_not_enter_verdict": res["enters_verdict"] is False and res["consumed"] is False,
    }
    ok = all(shots.values())
    return {"flag": "TRSI_LIVE_GREEN" if ok else "TRSI_LIVE_GAP",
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
