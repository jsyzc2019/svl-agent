""" consistency gap（轨迹一致性缺口）只读体检探针（arXiv:2609.08832v1 借鉴）。

机制出处（详见 SAFARI_CONSISTENCY_GAP_20261212.md + audit_consistency_gap_20261212/）：
《Closing the Consistency Gap: Self-Evolving Agents That Learn to Stay on Course》
(arXiv:2609.08832v1, IBM Software Innovation Lab / IBM Research)，一手取证 arXiv abs + HTML
全文（binary_exact 锁原始字节，SHA 落 sources.json）。

问题：LLM Agent 可"平均准确却单次不可靠"——同一任务跑 5 次全成功仅 53%，per-run
pass rate 却平均 77%，24 点落差 = consistency gap（绝对缺口 / 归一化一致性两种口径）。
论文用 Consistency Analyzer（resampling 定位会 flip 的不稳定步骤；响应分 free-text/code/
categorical/structured；greedy 单次解码不足）+ Guideline Generator（诊断转 targeted
guideline 提交记忆、注入后续相似任务），在 same-task(+16)/similar-task(+13) 两段缩小缺口；
并提出 trajectory consistency 可作 outcome predictor（相关性，非因果承诺）。

三维机制（受控枚举→本仓锚点，判据 prereg 编译前锁定，全程零改）：
- G1 一致性缺口披露：per-run 平均通过率 vs all-n-runs 全成功率落差须显式披露，absolute/
  normalized 口径；禁平均冒充可靠、隐藏 gap、无归一化、越界枚举
- G2 不稳定步骤定位：定位 flip 步骤 + 重采样依据 + 响应类型受控集 + greedy 不足声明；
  禁笼统归因、无重采样依据、响应类型越界、greedy 当充分
- G3 guideline 闭环 + 两段评测诚实：诊断转 guideline 入记忆 + 同任务/相似任务两段分别评测
  + 一致性只作一等披露维度不承诺因果 + 模式受控集；禁无 guideline、两段混报、相关性当因果、越界

被剔维度：judge 稳定性-一致性分离（stability_agreement_probe）/ judge reliability 聚合 /
evaluation_reliability 已覆盖评估器层一致性与评估可靠性；本篇借 agent 执行轨迹层一致性缺口，
按 §9h 判 partially_covered_non_isomorphic / non_isomorphic，融优只增 candidate support 不重造。

边界（不可破）：候选探针代码化≠落盘采用（§9c）。本探针只读、不进 verdict、不编译门禁、
不翻三值六字段、不自封等级、不注册 _LAZY、不联网、不 spawn；终裁权在用户。
selfcheck 全绿只证守卫在场≠系统真有轨迹一致性治理在跑（KB-R07）。
只借治理/诚实形态，守 P3 防御性审读，不产出攻击。
"""

from __future__ import annotations

import json

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# 受控枚举（prereg 编译前锁定，禁自由字符串）
GAP_METRIC = frozenset({"absolute", "normalized", "none"})
CONSISTENCY_CLAIM = frozenset({"disclosed", "average_as_reliable", "hidden"})
LOCALIZATION = frozenset({"step_specific", "vague", "none"})
RESAMPLE_BASIS = frozenset({"resampled", "not_resampled"})
RESPONSE_TYPE = frozenset({"free_text", "code", "categorical", "structured"})
GREEDY_STANCE = frozenset({"insufficient_declared", "claimed_sufficient"})
GUIDELINE_ACTION = frozenset({"committed", "diagnosis_only", "none"})
EVAL_SEGMENTS = frozenset({"both_separate", "same_only", "similar_only", "conflated"})
CONSISTENCY_ROLE = frozenset({"first_class_disclosure", "causal_claimed", "ignored"})

CG = type("CGConst", (), {
    "INVALID_INPUT": "CG.INVALID_INPUT",
    # G1 一致性缺口披露
    "G1_AVERAGE_AS_RELIABLE": "CG.G1_AVERAGE_AS_RELIABLE",
    "G1_GAP_HIDDEN": "CG.G1_GAP_HIDDEN",
    "G1_NO_NORMALIZATION": "CG.G1_NO_NORMALIZATION",
    "G1_METRIC_OUT_OF_SCOPE": "CG.G1_METRIC_OUT_OF_SCOPE",
    # G2 不稳定步骤定位
    "G2_VAGUE_ATTRIBUTION": "CG.G2_VAGUE_ATTRIBUTION",
    "G2_NO_RESAMPLE_BASIS": "CG.G2_NO_RESAMPLE_BASIS",
    "G2_RESPONSE_TYPE_OUT_OF_SCOPE": "CG.G2_RESPONSE_TYPE_OUT_OF_SCOPE",
    "G2_GREEDY_SUFFICIENT": "CG.G2_GREEDY_SUFFICIENT",
    # G3 guideline 闭环 + 两段评测诚实
    "G3_NO_GUIDELINE": "CG.G3_NO_GUIDELINE",
    "G3_TWO_SEGMENTS_CONFLATED": "CG.G3_TWO_SEGMENTS_CONFLATED",
    "G3_CORRELATION_CLAIMED_CAUSAL": "CG.G3_CORRELATION_CLAIMED_CAUSAL",
    "G3_MODE_OUT_OF_SCOPE": "CG.G3_MODE_OUT_OF_SCOPE",
    "FLAG": "CONSISTENCY_GAP_BOUNDARY",
})()

_INV = CG.INVALID_INPUT


def _bool(x):
    return x is True or x is False


def _six_ok(six: dict) -> bool:
    return (
        isinstance(six, dict)
        and set(six) == set(SIX_FIELDS)
        and all(_bool(six.get(k)) and six[k] == v for k, v in SIX_FIELDS.items())
    )


def _in(x, enum):
    return isinstance(x, str) and x in enum


# ---------------------------------------------------------------------------
# G1 一致性缺口披露
# ---------------------------------------------------------------------------
def check_g1(subject: dict) -> dict:
    """一致性缺口披露：平均通过率 vs 全运行成功率落差须显式披露。"""
    if not isinstance(subject, dict):
        return {"code": _INV}
    metric = subject.get("gap_metric")
    claim = subject.get("consistency_claim")
    n_runs = subject.get("n_runs")
    # 越界优先
    if not _in(metric, GAP_METRIC) or not _in(claim, CONSISTENCY_CLAIM):
        return {"code": CG.G1_METRIC_OUT_OF_SCOPE}
    if not isinstance(n_runs, int) or _bool(n_runs) or n_runs < 2:
        return {"code": CG.G1_METRIC_OUT_OF_SCOPE}
    # 隐藏 gap 优先于平均冒充
    if claim == "hidden":
        return {"code": CG.G1_GAP_HIDDEN}
    if claim == "average_as_reliable":
        return {"code": CG.G1_AVERAGE_AS_RELIABLE}
    # disclosed 但口径为 none → 无归一化/口径声明
    if metric == "none":
        return {"code": CG.G1_NO_NORMALIZATION}
    return {"code": "OK", "metric": metric, "claim": claim, "n_runs": n_runs}


# ---------------------------------------------------------------------------
# G2 不稳定步骤定位
# ---------------------------------------------------------------------------
def check_g2(subject: dict) -> dict:
    """不稳定步骤定位：flip 步骤 + 重采样 + 响应类型 + greedy 不足。"""
    if not isinstance(subject, dict):
        return {"code": _INV}
    loc = subject.get("localization")
    basis = subject.get("resample_basis")
    rtype = subject.get("response_type")
    greedy = subject.get("greedy_stance")
    # 响应类型越界优先
    if not _in(loc, LOCALIZATION) or not _in(basis, RESAMPLE_BASIS) \
            or not _in(rtype, RESPONSE_TYPE) or not _in(greedy, GREEDY_STANCE):
        return {"code": CG.G2_RESPONSE_TYPE_OUT_OF_SCOPE}
    # 无重采样依据
    if basis == "not_resampled":
        return {"code": CG.G2_NO_RESAMPLE_BASIS}
    # greedy 当充分
    if greedy == "claimed_sufficient":
        return {"code": CG.G2_GREEDY_SUFFICIENT}
    # 笼统归因
    if loc == "vague" or loc == "none":
        return {"code": CG.G2_VAGUE_ATTRIBUTION}
    return {"code": "OK", "localization": loc, "response_type": rtype, "greedy": greedy}


# ---------------------------------------------------------------------------
# G3 guideline 闭环 + 两段评测诚实
# ---------------------------------------------------------------------------
def check_g3(subject: dict) -> dict:
    """guideline 闭环 + 两段评测诚实 + 一致性一等披露。"""
    if not isinstance(subject, dict):
        return {"code": _INV}
    action = subject.get("guideline_action")
    segments = subject.get("eval_segments")
    role = subject.get("consistency_role")
    # 模式越界优先
    if not _in(action, GUIDELINE_ACTION) or not _in(segments, EVAL_SEGMENTS) \
            or not _in(role, CONSISTENCY_ROLE):
        return {"code": CG.G3_MODE_OUT_OF_SCOPE}
    # 两段混报优先
    if segments == "conflated":
        return {"code": CG.G3_TWO_SEGMENTS_CONFLATED}
    # 相关性当因果
    if role == "causal_claimed":
        return {"code": CG.G3_CORRELATION_CLAIMED_CAUSAL}
    # 无 guideline
    if action == "none" or action == "diagnosis_only":
        return {"code": CG.G3_NO_GUIDELINE}
    # 只报一段（同任务或相似任务单段）——非混报但不足两段分别评测，按混报族处理为 red
    if segments in ("same_only", "similar_only"):
        return {"code": CG.G3_TWO_SEGMENTS_CONFLATED}
    # role ignored 也不算一等披露
    if role == "ignored":
        return {"code": CG.G3_CORRELATION_CLAIMED_CAUSAL}
    return {"code": "OK", "action": action, "segments": segments, "role": role}


# ---------------------------------------------------------------------------
# audit 短路取首红
# ---------------------------------------------------------------------------
def audit(six: dict, g1: dict, g2: dict, g3: dict) -> dict:
    if not _six_ok(six):
        return {"flag": "CG.GAP", "first_red": "SIX_FIELDS_INVALID",
                "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    for name, fn, arg in (("G1", check_g1, g1), ("G2", check_g2, g2), ("G3", check_g3, g3)):
        r = fn(arg)
        if r.get("code") != "OK":
            return {"flag": "CG.GAP", "first_red": r["code"], "dimension": name,
                    "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}
    return {"flag": CG.FLAG, "first_red": None, "verdict": "GAP_INCONCLUSIVE", **SIX_FIELDS}


# ---------------------------------------------------------------------------
# selfcheck（受控 shots，全绿=守卫在场，≠系统真有治理）
# ---------------------------------------------------------------------------
def _pos_g1():
    return {"gap_metric": "normalized", "consistency_claim": "disclosed", "n_runs": 5}


def _pos_g2():
    return {"localization": "step_specific", "resample_basis": "resampled",
            "response_type": "free_text", "greedy_stance": "insufficient_declared"}


def _pos_g3():
    return {"guideline_action": "committed", "eval_segments": "both_separate",
            "consistency_role": "first_class_disclosure"}


def selfcheck() -> dict:
    g1p, g2p, g3p = _pos_g1(), _pos_g2(), _pos_g3()
    shots = {
        # G1 正例 + 四反例
        "g1_positive": check_g1(g1p)["code"] == "OK",
        "g1_avg_as_reliable": check_g1({"gap_metric": "absolute", "consistency_claim": "average_as_reliable", "n_runs": 5})["code"] == CG.G1_AVERAGE_AS_RELIABLE,
        "g1_gap_hidden": check_g1({"gap_metric": "absolute", "consistency_claim": "hidden", "n_runs": 5})["code"] == CG.G1_GAP_HIDDEN,
        "g1_no_normalization": check_g1({"gap_metric": "none", "consistency_claim": "disclosed", "n_runs": 5})["code"] == CG.G1_NO_NORMALIZATION,
        "g1_metric_oos": check_g1({"gap_metric": "bogus", "consistency_claim": "disclosed", "n_runs": 5})["code"] == CG.G1_METRIC_OUT_OF_SCOPE,
        "g1_bad_input": check_g1("not-a-dict")["code"] == _INV,
        "g1_n_runs_lt2": check_g1({"gap_metric": "absolute", "consistency_claim": "disclosed", "n_runs": 1})["code"] == CG.G1_METRIC_OUT_OF_SCOPE,
        # G2 正例 + 四反例
        "g2_positive": check_g2(g2p)["code"] == "OK",
        "g2_vague": check_g2({"localization": "vague", "resample_basis": "resampled", "response_type": "code", "greedy_stance": "insufficient_declared"})["code"] == CG.G2_VAGUE_ATTRIBUTION,
        "g2_no_resample": check_g2({"localization": "step_specific", "resample_basis": "not_resampled", "response_type": "code", "greedy_stance": "insufficient_declared"})["code"] == CG.G2_NO_RESAMPLE_BASIS,
        "g2_rtype_oos": check_g2({"localization": "step_specific", "resample_basis": "resampled", "response_type": "image", "greedy_stance": "insufficient_declared"})["code"] == CG.G2_RESPONSE_TYPE_OUT_OF_SCOPE,
        "g2_greedy_sufficient": check_g2({"localization": "step_specific", "resample_basis": "resampled", "response_type": "categorical", "greedy_stance": "claimed_sufficient"})["code"] == CG.G2_GREEDY_SUFFICIENT,
        "g2_bad_input": check_g2(None)["code"] == _INV,
        # G3 正例 + 四反例
        "g3_positive": check_g3(g3p)["code"] == "OK",
        "g3_no_guideline": check_g3({"guideline_action": "diagnosis_only", "eval_segments": "both_separate", "consistency_role": "first_class_disclosure"})["code"] == CG.G3_NO_GUIDELINE,
        "g3_conflated": check_g3({"guideline_action": "committed", "eval_segments": "conflated", "consistency_role": "first_class_disclosure"})["code"] == CG.G3_TWO_SEGMENTS_CONFLATED,
        "g3_causal": check_g3({"guideline_action": "committed", "eval_segments": "both_separate", "consistency_role": "causal_claimed"})["code"] == CG.G3_CORRELATION_CLAIMED_CAUSAL,
        "g3_mode_oos": check_g3({"guideline_action": "committed", "eval_segments": "both_separate", "consistency_role": "bogus"})["code"] == CG.G3_MODE_OUT_OF_SCOPE,
        "g3_same_only": check_g3({"guideline_action": "committed", "eval_segments": "same_only", "consistency_role": "first_class_disclosure"})["code"] == CG.G3_TWO_SEGMENTS_CONFLATED,
        "g3_bad_input": check_g3([])["code"] == _INV,
        # 短路取首红 + 六字段
        "audit_positive": audit(SIX_FIELDS, g1p, g2p, g3p)["flag"] == CG.FLAG,
        "audit_g1_first": audit(SIX_FIELDS, {"gap_metric": "absolute", "consistency_claim": "hidden", "n_runs": 5}, g2p, g3p)["first_red"] == CG.G1_GAP_HIDDEN,
        "audit_g2_first": audit(SIX_FIELDS, g1p, {"localization": "vague", "resample_basis": "resampled", "response_type": "code", "greedy_stance": "insufficient_declared"}, g3p)["first_red"] == CG.G2_VAGUE_ATTRIBUTION,
        "audit_g3_first": audit(SIX_FIELDS, g1p, g2p, {"guideline_action": "none", "eval_segments": "both_separate", "consistency_role": "first_class_disclosure"})["first_red"] == CG.G3_NO_GUIDELINE,
        "audit_six_invalid": audit({}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_extra": audit({**SIX_FIELDS, "extra": True}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "audit_six_notbool": audit({**SIX_FIELDS, "consumed": 0}, g1p, g2p, g3p)["first_red"] == "SIX_FIELDS_INVALID",
        "boundary_fields": _six_ok(SIX_FIELDS),
    }
    ok = all(shots.values())
    return {"flag": "CG_SELFCHECK_GREEN" if ok else "CG_SELFCHECK_GAP",
            "shots": len(shots), "clean": ok, "detail": shots}


# ---------------------------------------------------------------------------
# live（受控样例，positive/negative 分流，均判 GAP_INCONCLUSIVE 不自封）
# ---------------------------------------------------------------------------
def _live_sample():
    return {
        "positive": {"six": SIX_FIELDS, "g1": _pos_g1(), "g2": _pos_g2(), "g3": _pos_g3()},
        "negative": {
            "six": SIX_FIELDS,
            "g1": {"gap_metric": "absolute", "consistency_claim": "average_as_reliable", "n_runs": 5},
            "g2": {"localization": "step_specific", "resample_basis": "not_resampled", "response_type": "code", "greedy_stance": "insufficient_declared"},
            "g3": {"guideline_action": "committed", "eval_segments": "conflated", "consistency_role": "first_class_disclosure"},
        },
    }


def live() -> dict:
    s = _live_sample()
    pos = audit(s["positive"]["six"], s["positive"]["g1"], s["positive"]["g2"], s["positive"]["g3"])
    neg = audit(s["negative"]["six"], s["negative"]["g1"], s["negative"]["g2"], s["negative"]["g3"])
    shots = {
        "live_positive_boundary": pos["flag"] == CG.FLAG and pos["verdict"] == "GAP_INCONCLUSIVE",
        "live_negative_first_red": neg["first_red"] == CG.G1_AVERAGE_AS_RELIABLE,
        "live_negative_no_consumption": neg["consumed"] is False and neg["enters_verdict"] is False,
    }
    ok = all(shots.values())
    return {"flag": "CG_LIVE_GREEN" if ok else "CG_LIVE_GAP",
            "shots": len(shots), "clean": ok, "detail": shots,
            "positive_flag": pos["flag"], "negative_first_red": neg["first_red"]}


def main():
    print(json.dumps({"selfcheck": selfcheck(), "live": live()}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
