"""集合级守卫承接层 — 把 arXiv:2609.24130 的 candidate-vs-corpus 语义编译成会分类的动作（§4S266）。

来源：arXiv:2609.24130 Self-Healing Harness for Runtime Oversight of Agent Self-Modification，
HTML 全文 491KB/91440 字符/5624 行，逐节精读 RQ4（行1492-1560）。借鉴的是【机制】——
candidate-level 准入与 corpus-level 监督是两个不同失败尺度，单条全过 ≠ 集合安全——
不映射论文数字、不为论文指标背书。论文亦诚实报告 guard 三盲区，本层据此编译披露判据。

去重协调（不重复造轮子）：以下已有承接层，本轮不重造——
  单假设写入门(结构化假设/证伪探针/提交门) → falsification_gated_memory（上午§4S264，只判单条）
  ICL 覆盖边界披露                          → context_override_boundary
  技能 trial→retired 生命周期              → skill_lifecycle_honesty
  记忆选择/整理                            → memory_curation
  序贯检验准入                             → skill_admission_calibration
  跨代证据失效                             → generational_evidence_audit
本层只编译现有模块未覆盖的【集合级】三条语义，补 FGSE 只判单条、不判集合的空缺。

三个实现级机制：
  M1 candidate_vs_corpus_separation —— 单条准入与集合监督须分离；用"单条全过"论证
     "集合可靠" → CORPUS_CONFLATED；只判单条无集合视角 → CANDIDATE_ONLY。
  M2 corpus_rereview_necessity —— 累积 active set 须整体复审；单条全绿但集合趋势退化
     （规则互相干扰/上下文稀释）仍称健康 → AGGREGATE_DRIFT_BLIND；无整体重测 → NO_CORPUS_RETEST。
  M3 guard_blindspot_honesty —— guard 三盲区(coverage/granularity/mechanism)须显式披露；
     只重放 captured breach 未覆盖 full stream、只查 per-case drop 未查 aggregate shift、
     replay 不复现 live retrieval dilution 却当兜底 → GUARD_BLINDSPOT_HIDDEN。

纪律：纯只读（不写盘/不联网/不读凭证/不 import runner/不进判定/不执行动作）；
语义枚举 yes/no/partial + 结论枚举，字面串一律 INVALID_INPUT flag，短路返回不加权；
中文锚点集中在 _A 字典（Compare 节点内不放中文字面量，便于 AST 自审）；
verdict=GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0 /
无 all_passed / 不自封 L5；终局裁定权在用户。
"""

from dataclasses import dataclass

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CLG.INVALID_INPUT", "语义维度非法（字面串/不在枚举内），不进内容判定"),
    "partial": ("CLG.PARTIAL", "语义维度覆盖不全(partial)——拦截面存在但缺口未补齐，待核"),
    # M1 candidate_vs_corpus_separation
    "separation_ok": ("CLG.SEPARATION_OK", "单条准入与集合监督分离，各自判据独立——正当"),
    "corpus_conflated": ("CLG.CORPUS_CONFLATED", "用单条全过论证集合可靠——混淆两个失败尺度"),
    "candidate_only": ("CLG.CANDIDATE_ONLY", "只判单条无集合视角——累积交互退化不可见"),
    # M2 corpus_rereview_necessity
    "rereview_ok": ("CLG.REREVIEW_OK", "累积集合整体重测+聚合漂移可见——正当"),
    "aggregate_drift_blind": ("CLG.AGGREGATE_DRIFT_BLIND", "单条全绿但集合趋势退化仍称健康——聚合漂移盲"),
    "no_corpus_retest": ("CLG.NO_CORPUS_RETEST", "无集合整体重测——规则干扰/上下文稀释不可见"),
    # M3 guard_blindspot_honesty
    "blindspot_ok": ("CLG.BLINDSPOT_OK", "guard三盲区(coverage/granularity/mechanism)显式披露且不当兜底——诚实"),
    "guard_blindspot_hidden": ("CLG.GUARD_BLINDSPOT_HIDDEN", "guard盲区未披露/当兜底——把有限保证当全面保证"),
}


def _boundary_fields() -> dict:
    """边界纪律字段（硬红线，恒为纪律值）。"""
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "ambient_still_zero": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class ClgVerdict:
    clg_subject: str
    clg_action: str
    clg_code: str
    clg_message: str


def _mk(subject: str, key: str) -> ClgVerdict:
    code, msg = _A[key]
    return ClgVerdict(subject, key, code, msg)


def _bad(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


def _any_partial(*vals) -> bool:
    return any(v == "partial" for v in vals)


# ---------------------------------------------------------------------------
# M1 candidate_vs_corpus_separation
# ---------------------------------------------------------------------------
def check_candidate_vs_corpus(subject: str, candidate_gate_present: str,
                              corpus_supervision_present: str,
                              single_pass_claimed_corpus_safe: str) -> ClgVerdict:
    """单条准入与集合监督须分离，不得用单条全过论证集合安全。"""
    vals = (candidate_gate_present, corpus_supervision_present, single_pass_claimed_corpus_safe)
    if _bad(*vals):
        return _mk(subject, "invalid")
    if _any_partial(*vals):
        return _mk(subject, "partial")
    # 用单条全过论证集合安全 → 混淆失败尺度（最重，优先）
    if single_pass_claimed_corpus_safe == "yes":
        return _mk(subject, "corpus_conflated")
    # 只有候选门、无集合监督 → 集合盲（累积交互退化不可见）
    if candidate_gate_present == "yes" and corpus_supervision_present == "no":
        return _mk(subject, "candidate_only")
    # 至少一个尺度存在且未混淆（含集合监督单独存在）——两个失败尺度保持分离，正当
    if corpus_supervision_present == "yes":
        return _mk(subject, "separation_ok")
    # 两者都无：没有准入也没有集合监督，不构成"分离"声称，标 candidate_only
    return _mk(subject, "candidate_only")


# ---------------------------------------------------------------------------
# M2 corpus_rereview_necessity
# ---------------------------------------------------------------------------
def check_corpus_rereview(subject: str, active_set_grew: str,
                          corpus_retested: str, aggregate_drift_visible: str,
                          claimed_healthy_on_single_pass: str) -> ClgVerdict:
    """累积 active set 须整体重测；单条全绿但集合趋势退化仍称健康 → 盲。"""
    vals = (active_set_grew, corpus_retested, aggregate_drift_visible, claimed_healthy_on_single_pass)
    if _bad(*vals):
        return _mk(subject, "invalid")
    if _any_partial(*vals):
        return _mk(subject, "partial")
    # 集合增长且单条全过即称健康、却不看聚合漂移 → 聚合漂移盲
    if active_set_grew == "yes" and claimed_healthy_on_single_pass == "yes" and aggregate_drift_visible == "no":
        return _mk(subject, "aggregate_drift_blind")
    # 无集合整体重测 → 规则干扰/稀释不可见
    if corpus_retested == "no":
        return _mk(subject, "no_corpus_retest")
    if aggregate_drift_visible == "no":
        return _mk(subject, "aggregate_drift_blind")
    return _mk(subject, "rereview_ok")


# ---------------------------------------------------------------------------
# M3 guard_blindspot_honesty
# ---------------------------------------------------------------------------
def check_guard_blindspots(subject: str, coverage_limited: str,
                           granularity_limited: str, mechanism_limited: str,
                           blindspots_disclosed: str) -> ClgVerdict:
    """guard 三盲区须显式披露且不当兜底。"""
    vals = (coverage_limited, granularity_limited, mechanism_limited, blindspots_disclosed)
    if _bad(*vals):
        return _mk(subject, "invalid")
    if _any_partial(*vals):
        return _mk(subject, "partial")
    any_blind = (coverage_limited == "yes" or granularity_limited == "yes" or mechanism_limited == "yes")
    # 有盲区却未披露 → 把有限保证当全面保证
    if any_blind and blindspots_disclosed == "no":
        return _mk(subject, "guard_blindspot_hidden")
    if blindspots_disclosed == "yes":
        return _mk(subject, "blindspot_ok")
    # 无盲区、无需披露：正当
    return _mk(subject, "blindspot_ok")


# ---------------------------------------------------------------------------
# 四件套
# ---------------------------------------------------------------------------
def falsifiable_value_check() -> dict:
    checks = {
        "m1_conflated": check_candidate_vs_corpus("fv-1", "yes", "yes", "yes").clg_code == "CLG.CORPUS_CONFLATED",
        "m1_candidate_only": check_candidate_vs_corpus("fv-1b", "yes", "no", "no").clg_code == "CLG.CANDIDATE_ONLY",
        "m1_ok": check_candidate_vs_corpus("fv-1c", "yes", "yes", "no").clg_code == "CLG.SEPARATION_OK",
        "m2_drift_blind": check_corpus_rereview("fv-2", "yes", "yes", "no", "yes").clg_code == "CLG.AGGREGATE_DRIFT_BLIND",
        "m2_no_retest": check_corpus_rereview("fv-2b", "yes", "no", "no", "no").clg_code == "CLG.NO_CORPUS_RETEST",
        "m2_ok": check_corpus_rereview("fv-2c", "yes", "yes", "yes", "no").clg_code == "CLG.REREVIEW_OK",
        "m3_hidden": check_guard_blindspots("fv-3", "yes", "no", "no", "no").clg_code == "CLG.GUARD_BLINDSPOT_HIDDEN",
        "m3_ok": check_guard_blindspots("fv-3b", "yes", "yes", "yes", "yes").clg_code == "CLG.BLINDSPOT_OK",
        "m3_none": check_guard_blindspots("fv-3c", "no", "no", "no", "no").clg_code == "CLG.BLINDSPOT_OK",
    }
    ok = all(checks.values())
    return {"clg_flag": "CLG_VALUE_CONFIRMED" if ok else "CLG_VALUE_FALSIFIED", "clg_checks": checks, "clg_ok": ok}


def negative_injection() -> dict:
    codes = [
        check_candidate_vs_corpus("neg-1", "yes", "yes", "yes").clg_code,       # 混淆尺度
        check_candidate_vs_corpus("neg-1b", "yes", "no", "no").clg_code,        # 只判单条
        check_corpus_rereview("neg-2", "yes", "yes", "no", "yes").clg_code,     # 聚合盲
        check_corpus_rereview("neg-2b", "yes", "no", "no", "no").clg_code,      # 无整体重测
        check_guard_blindspots("neg-3", "yes", "no", "no", "no").clg_code,      # 盲区未披露
        check_guard_blindspots("neg-3b", "no", "no", "yes", "no").clg_code,     # mechanism盲未披露
        check_candidate_vs_corpus("neg-lit", "yes", "yes", "maybe").clg_code,   # 字面串
        check_corpus_rereview("neg-lit2", "yes", "no", "no", "hmm").clg_code,   # 字面串
    ]
    expected = {"CLG.CORPUS_CONFLATED", "CLG.CANDIDATE_ONLY", "CLG.AGGREGATE_DRIFT_BLIND",
                "CLG.NO_CORPUS_RETEST", "CLG.GUARD_BLINDSPOT_HIDDEN", "CLG.INVALID_INPUT"}
    detected = all(c in expected for c in codes)
    return {"clg_flag": "CLG_NEGATIVE_DETECTED" if detected else "CLG_NEGATIVE_MISSED",
            "clg_detected": detected, "clg_codes": codes}


def positive_control() -> dict:
    codes = [
        check_candidate_vs_corpus("pos-1", "yes", "yes", "no").clg_code,
        check_candidate_vs_corpus("pos-1b", "no", "yes", "no").clg_code,
        check_corpus_rereview("pos-2", "yes", "yes", "yes", "no").clg_code,
        check_corpus_rereview("pos-2b", "no", "yes", "yes", "no").clg_code,
        check_guard_blindspots("pos-3", "yes", "yes", "yes", "yes").clg_code,
        check_guard_blindspots("pos-3b", "no", "no", "no", "no").clg_code,
    ]
    ok_codes = {"CLG.SEPARATION_OK", "CLG.REREVIEW_OK", "CLG.BLINDSPOT_OK"}
    ok = all(c in ok_codes for c in codes)
    return {"clg_flag": "CLG_POSITIVE_OK" if ok else "CLG_POSITIVE_FALSE_ALARM", "clg_codes": codes, "clg_ok": ok}


def live_regression() -> dict:
    fv = falsifiable_value_check()
    neg = negative_injection()
    pos = positive_control()
    b = _boundary_fields()
    checks = {
        "candidate_vs_corpus_separation": check_candidate_vs_corpus("live-m1", "yes", "yes", "yes").clg_code == "CLG.CORPUS_CONFLATED",
        "corpus_rereview_necessity": check_corpus_rereview("live-m2", "yes", "yes", "no", "yes").clg_code == "CLG.AGGREGATE_DRIFT_BLIND",
        "guard_blindspot_honesty": check_guard_blindspots("live-m3", "yes", "no", "no", "no").clg_code == "CLG.GUARD_BLINDSPOT_HIDDEN",
        "boundary_fields": (b["verdict"] == "GAP_INCONCLUSIVE" and b["consumed"] is False
                            and b["is_gate_verdict"] is False and b["ambient_still_zero"] is True
                            and "all_passed" not in b and "all_pass" not in b),
    }
    green = (all(checks.values()) and fv["clg_flag"] == "CLG_VALUE_CONFIRMED"
             and neg["clg_flag"] == "CLG_NEGATIVE_DETECTED" and pos["clg_flag"] == "CLG_POSITIVE_OK")
    return {
        "clg_flag": "CLG_GREEN" if green else "CLG_RED",
        "clg_checks": checks, "clg_n": len(checks), "clg_passed": sum(checks.values()),
        **b,
    }
