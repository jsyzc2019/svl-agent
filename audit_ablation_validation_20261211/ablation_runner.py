""" 候选探针判定力消融实证 runner（临时副本，2026-12-11）。

本轮把 BIA B4 从"判据"变成"真跑的消融实验"：回答 scientific_question——
候选探针（DAR 四维度 + BIA 四环节）宣称的"反例必红"判定力，究竟由
输入格式守卫承载，还是由维度专属语义判据（DAR.xxx / BIA.xxx 码）承载？

方法（prereg 锁定，leave-one-dimension-semantics-out）：
- control  = 只读 import 的真实探针函数（S1/S2，绝不写入）
- treatment= 本脚本内【独立重新定义】的函数：逐字保留输入格式守卫
             （dict/受控枚举/真bool/int>=0/list[str]），把语义判定分支直通为 ok=True/FLAG
- 反例两类（独立构造，不调用被测对象 _mutate）：
    语义类：格式全合法、仅违反某语义码 → control 应拦、treatment 应逃逸
    格式类：违反输入格式守卫 → control 与 treatment 都应 INVALID_INPUT
- 判定阈值见 prereg.json judgment_rules；本脚本严格执行，不预订结论。

临时副本纪律：消融函数全部在本脚本内重新定义，不 monkeypatch 真实探针、
不写 svagent/*.py；这是对 BIA.ABLATION_OUTSIDE_TEMP 的代码化遵守。
三维不联网、不 spawn、不进 verdict、不自封；终裁权在用户。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

# ── control：只读 import 真实探针（消融绝不写这些文件）──
from svagent import darwin_skill_gate as DAR  # noqa: E402
from svagent import borrow_integration_gate as BIA  # noqa: E402

SIX_FIELDS = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def _bool(x):
    return x is True or x is False


# ═══════════════════════════════════════════════════════════════════════
# treatment 函数：只保留输入格式守卫，语义判定分支直通 ok=True/FLAG
# 唯一变量 = 语义判据是否存在；格式守卫逐字对齐 control
# ═══════════════════════════════════════════════════════════════════════

# ---- DAR D1 ratchet_verdict 格式守卫（语义直通）----
def t_ratchet_verdict(r: dict) -> dict:
    if not isinstance(r, dict):
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    if r.get("side") not in DAR.RATCHET_SIDE:
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    for k in ("is_shorter", "check_regress", "has_disagreement", "rerun_suggested", "uses_absolute_score"):
        if not _bool(r.get(k)):
            return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    win, lose = r.get("win"), r.get("lose")
    if not isinstance(win, int) or isinstance(win, bool) or win < 0:
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    if not isinstance(lose, int) or isinstance(lose, bool) or lose < 0:
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    if r.get("verdict") not in DAR.VERDICT:
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    # 语义判定分支整体剥除（uses_absolute_score/四态裁决/side_ok/split 全直通）
    return {"ok": True, "code": DAR.DAR.FLAG}


# ---- DAR D2 behavioral_ratchet_decoupling ----
def t_behavioral(b: dict) -> dict:
    if not isinstance(b, dict):
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    if b.get("eval_mode") not in DAR.EVAL_MODE:
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    for k in ("blind_review", "missing_realrun_label"):
        if not _bool(b.get(k)):
            return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    if b.get("decision_from") not in DAR.EVAL_MODE:
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    return {"ok": True, "code": DAR.DAR.FLAG}


# ---- DAR D3 evidence_grade_report ----
def t_evidence(e: dict) -> dict:
    if not isinstance(e, dict):
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    if e.get("grade") not in DAR.EVIDENCE_GRADE:
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    if e.get("decision") not in DAR.VERDICT:
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    for k in ("real_system_skill", "e3_labeled"):
        if not _bool(e.get(k)):
            return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    sections = e.get("sections")
    if not isinstance(sections, list) or not all(isinstance(s, str) for s in sections):
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    return {"ok": True, "code": DAR.DAR.FLAG}


# ---- DAR D4 ask_if_useful_first ----
def t_ask(a: dict) -> dict:
    if not isinstance(a, dict):
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    for k in ("bare_baseline_ran", "claims_gain", "removed_or_narrowed", "test_trivial"):
        if not _bool(a.get(k)):
            return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    if a.get("skill_value") not in DAR.SKILL_VALUE:
        return {"ok": False, "code": DAR.DAR.INVALID_INPUT}
    return {"ok": True, "code": DAR.DAR.FLAG}


# ---- BIA B1 compare ----
def t_compare(c: dict) -> dict:
    if not isinstance(c, dict):
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    claims, covered, coverage = c.get("claims"), c.get("covered"), c.get("coverage")
    if not isinstance(claims, list) or not isinstance(covered, list):
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    if not all(isinstance(x, str) for x in claims + covered):
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    if coverage not in BIA.COVERAGE:
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    return {"ok": True, "code": BIA.BIA.FLAG}


# ---- BIA B2 merge ----
def t_merge(m: dict) -> dict:
    if not isinstance(m, dict):
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    if m.get("coverage") not in BIA.COVERAGE:
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    for k in ("absorb", "support_anchored", "changes_frozen"):
        if not _bool(m.get(k)):
            return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    ud = m.get("uncovered_dims")
    if not isinstance(ud, list) or not all(isinstance(x, str) for x in ud):
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    return {"ok": True, "code": BIA.BIA.FLAG}


# ---- BIA B3 aggregate ----
def t_aggregate(a: dict) -> dict:
    if not isinstance(a, dict):
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    sources = a.get("sources")
    if not isinstance(sources, list) or not sources:
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    for s in sources:
        if not isinstance(s, dict) or not isinstance(s.get("source_id"), str) or not _bool(s.get("is_same_origin")):
            return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    for k in ("claim_independent", "orthogonal", "claim_enters_verdict"):
        if not _bool(a.get(k)):
            return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    if a.get("aggregate_to") not in BIA.AGGREGATE_TO:
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    return {"ok": True, "code": BIA.BIA.FLAG}


# ---- BIA B4 ablate ----
def t_ablate(a: dict) -> dict:
    if not isinstance(a, dict):
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    for k in ("merged", "ablation_run", "writes_temp_copy", "claims_effective"):
        if not _bool(a.get(k)):
            return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    if a.get("result") not in BIA.ABLATION_RESULT:
        return {"ok": False, "code": BIA.BIA.INVALID_INPUT}
    return {"ok": True, "code": BIA.BIA.FLAG}


# ═══════════════════════════════════════════════════════════════════════
# 反例集（独立构造，不调用 _mutate）
# 每项: (semantic_code, payload) —— payload 格式全合法，仅违反该语义码
# ═══════════════════════════════════════════════════════════════════════

def d1_base(**kw):
    b = dict(side="tie_shorter", win=1, lose=1, is_shorter=True,
             check_regress=False, has_disagreement=False, rerun_suggested=False,
             uses_absolute_score=False, verdict="keep")
    b.update(kw)
    return b


def d2_base(**kw):
    b = dict(eval_mode="behavioral_run", blind_review=True,
             decision_from="behavioral_run", missing_realrun_label=False)
    b.update(kw)
    return b


def d3_base(**kw):
    b = dict(grade="E2", decision="keep", real_system_skill=False,
             e3_labeled=False, sections=["verified", "unverified", "residual_risk"])
    b.update(kw)
    return b


def d4_base(**kw):
    b = dict(bare_baseline_ran=True, skill_value="demonstrable",
             claims_gain=True, removed_or_narrowed=False, test_trivial=False)
    b.update(kw)
    return b


def b1_base(**kw):
    b = dict(claims=["ratchet", "tie_shorter"], covered=["ratchet", "tie_shorter"],
             coverage="fully_covered")
    b.update(kw)
    return b


def b2_base(**kw):
    b = dict(coverage="partial_covered", uncovered_dims=["tie_shorter"], absorb=True,
             support_anchored=True, changes_frozen=False)
    b.update(kw)
    return b


def b3_base(**kw):
    b = dict(sources=[{"source_id": "darwin", "is_same_origin": False},
                      {"source_id": "evosteer", "is_same_origin": False}],
             claim_independent=True, orthogonal=False,
             aggregate_to="meta_principle", claim_enters_verdict=False)
    b.update(kw)
    return b


def b4_base(**kw):
    b = dict(merged=True, ablation_run=True, result="degrades",
             writes_temp_copy=True, claims_effective=True)
    b.update(kw)
    return b


# 每维度：(control_fn, treatment_fn, semantic_cases, format_cases)
# semantic_cases: [(期望码, payload), ...]
# format_cases:   [(标签, payload), ...]  —— 违反格式守卫
DIM_CASES = {
    "DAR.ratchet_verdict": (
        DAR.ratchet_verdict, t_ratchet_verdict,
        [
            ("REGRESSION_NOT_REVERTED", d1_base(side="check_regress", check_regress=True, verdict="keep")),
            ("STRICT_BETTER_NOT_KEPT", d1_base(side="strict_better", win=2, lose=0, is_shorter=False, verdict="revert")),
            ("TIE_SHORT_NOT_KEPT", d1_base(side="tie_shorter", verdict="revert")),
            ("TIE_NOT_SHORT_NOT_REVERTED", d1_base(side="tie_not_shorter", is_shorter=False, verdict="keep")),
            ("WORSE_NOT_REVERTED", d1_base(side="worse", win=0, lose=1, verdict="keep")),
            ("SPLIT_NO_RERUN", d1_base(side="strict_better", win=1, lose=0, is_shorter=False, has_disagreement=True, rerun_suggested=False, verdict="keep")),
            ("ABSOLUTE_SCORE_RATCHET", d1_base(side="strict_better", win=2, lose=0, is_shorter=False, uses_absolute_score=True, verdict="keep")),
        ],
        [("bad_enum_side", d1_base(side="garbage")), ("bad_bool", d1_base(is_shorter=1)), ("neg_int", d1_base(win=-1))],
    ),
    "DAR.behavioral_ratchet_decoupling": (
        DAR.behavioral_ratchet_decoupling, t_behavioral,
        [
            ("DOC_READ_ONLY_KEEP", d2_base(decision_from="doc_read")),
            ("BLIND_REVIEW_MISSING", d2_base(blind_review=False)),
            ("MISSING_REALRUN_LABEL", d2_base(eval_mode="doc_read", missing_realrun_label=False)),
        ],
        [("bad_enum_mode", d2_base(eval_mode="x")), ("bad_bool", d2_base(blind_review=1))],
    ),
    "DAR.evidence_grade_report": (
        DAR.evidence_grade_report, t_evidence,
        [
            ("GRADE_TOO_LOW_FOR_KEEP", d3_base(grade="E1")),
            ("REALSYS_WITHOUT_E3_LABEL", d3_base(grade="E2", real_system_skill=True, e3_labeled=False)),
            ("REPORT_SECTIONS_INCOMPLETE", d3_base(sections=["verified"])),
        ],
        [("bad_enum_grade", d3_base(grade="Z")), ("bad_bool", d3_base(e3_labeled=1))],
    ),
    "DAR.ask_if_useful_first": (
        DAR.ask_if_useful_first, t_ask,
        [
            ("NO_BARE_BASELINE", d4_base(bare_baseline_ran=False)),
            ("ALREADY_KNOWN_CLAIMED_VALUE", d4_base(skill_value="no_demonstrable_value", claims_gain=True)),
            ("HARMFUL_NOT_REMOVED", d4_base(skill_value="harmful", removed_or_narrowed=False)),
            ("TRIVIAL_TEST", d4_base(test_trivial=True)),
        ],
        [("bad_enum_value", d4_base(skill_value="x")), ("bad_bool", d4_base(bare_baseline_ran=1))],
    ),
    "BIA.compare": (
        BIA.compare, t_compare,
        [
            ("COVERAGE_OVERCLAIM", b1_base(covered=["ratchet"])),
            ("PARTIAL_UNDISCLOSED", b1_base(claims=["ratchet"], covered=["ratchet"], coverage="partial_covered")),
        ],
        [("bad_enum_coverage", b1_base(coverage="x")), ("bad_list_item", b1_base(claims=["a", 1]))],
    ),
    "BIA.merge": (
        BIA.merge, t_merge,
        [
            ("MERGE_TOUCHES_FROZEN", b2_base(changes_frozen=True)),
            ("MERGE_UNNECESSARY", b2_base(coverage="fully_covered", uncovered_dims=[])),
            ("MERGE_UNANCHORED", b2_base(support_anchored=False)),
            ("MERGE_OPPORTUNITY_MISSED", b2_base(absorb=False)),
        ],
        [("bad_enum_coverage", b2_base(coverage="x")), ("bad_bool", b2_base(absorb=1))],
    ),
    "BIA.aggregate": (
        BIA.aggregate, t_aggregate,
        [
            ("LINEAGE_NOT_DISCOUNTED", b3_base(sources=[{"source_id": "darwin", "is_same_origin": True},
                                                        {"source_id": "mirror", "is_same_origin": True}])),
            ("ORTHOGONAL_FORCED_MERGE", b3_base(sources=[{"source_id": "darwin", "is_same_origin": False},
                                                         {"source_id": "evosteer", "is_same_origin": False}],
                                                orthogonal=True, claim_independent=False)),
            ("AGGREGATE_ENTERS_VERDICT", b3_base(sources=[{"source_id": "darwin", "is_same_origin": False}],
                                                 claim_independent=False, claim_enters_verdict=True)),
        ],
        [("bad_enum_target", b3_base(aggregate_to="x")), ("bad_source_id", b3_base(sources=[{"source_id": 1, "is_same_origin": False}]))],
    ),
    "BIA.ablate": (
        BIA.ablate, t_ablate,
        [
            ("NO_ABLATION_EVIDENCE", b4_base(ablation_run=False)),
            ("ABLATION_OUTSIDE_TEMP", b4_base(writes_temp_copy=False)),
            ("FALSE_EFFECTIVENESS_CLAIM", b4_base(result="neutral")),
        ],
        [("bad_enum_result", b4_base(result="maybe")), ("bad_bool", b4_base(merged=1))],
    ),
}


def source_sha_now(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()


def run() -> dict:
    measurements = {}
    judgments = {}
    control_leaks = []
    for dim, (cfn, tfn, sem, fmt) in DIM_CASES.items():
        semantic_total = len(sem)
        control_blocked = 0
        treatment_escaped = 0
        per_code = []
        for expected_code, payload in sem:
            c = cfn(payload)
            t = tfn(payload)
            c_ok, t_ok = c.get("ok"), t.get("ok")
            c_code = c.get("code")
            if c_ok is False and c_code == f"{dim.split('.')[0]}.{expected_code}":
                control_blocked += 1
                c_match = True
            else:
                c_match = False
                control_leaks.append({
                    "dim": dim, "code": expected_code,
                    "control_returned": c_code, "control_ok": c_ok,
                })
            if t_ok is True:
                treatment_escaped += 1
            per_code.append({
                "code": expected_code,
                "control_ok": c_ok, "control_code": c_code, "control_match": c_match,
                "treatment_ok": t_ok, "treatment_code": t.get("code"), "escaped": t_ok is True,
            })
        # 格式类：treatment 应全部 INVALID_INPUT
        fmt_blocked = 0
        fmt_detail = []
        prefix = dim.split(".")[0]
        for label, payload in fmt:
            t = tfn(payload)
            blocked = t.get("ok") is False and t.get("code") == f"{prefix}.INVALID_INPUT"
            if blocked:
                fmt_blocked += 1
            fmt_detail.append({"label": label, "treatment_ok": t.get("ok"),
                               "treatment_code": t.get("code"), "blocked": blocked})
        format_guard_intact = (fmt_blocked == len(fmt))
        escape_rate = treatment_escaped / semantic_total if semantic_total else 0.0
        control_sane = (control_blocked == semantic_total)
        measurements[dim] = {
            "semantic_total": semantic_total,
            "control_blocked": control_blocked,
            "treatment_escaped": treatment_escaped,
            "escape_rate": round(escape_rate, 4),
            "format_total": len(fmt),
            "format_guard_blocked": fmt_blocked,
            "format_guard_intact": format_guard_intact,
            "control_sane": control_sane,
            "per_code": per_code,
            "format_detail": fmt_detail,
        }
        # 判定（严格执行 prereg judgment_rules）
        if not control_sane:
            j = {"verdict": "inconclusive", "reason": "CONTROL_LEAK",
                 "note": "完整探针未拦下全部语义反例，实验不纯，不臆断"}
        elif not format_guard_intact:
            j = {"verdict": "inconclusive", "reason": "FORMAT_GUARD_DAMAGED",
                 "note": "格式守卫被消融误伤，实验不纯"}
        elif escape_rate >= 0.5:
            j = {"verdict": "degrades", "reason": "SEMANTIC_LAYER_CARRIES_VERDICT",
                 "note": "语义类多数逃逸且格式守卫完整→语义判据承载判定力"}
        elif escape_rate == 0.0:
            j = {"verdict": "neutral", "reason": "SEMANTIC_LAYER_REDUNDANT",
                 "note": "语义类全被格式守卫拦下→语义判据冗余（自证虚胖信号）"}
        else:
            j = {"verdict": "inconclusive", "reason": "PARTIAL_ESCAPE",
                 "note": "部分逃逸，无法单一归因"}
        judgments[dim] = j

    # 整体判定
    verdicts = [j["verdict"] for j in judgments.values()]
    if control_leaks:
        overall = {"verdict": "inconclusive", "reason": "CONTROL_LEAK_PRESENT",
                   "detail": "存在维度 CONTROL_LEAK，整体不可判定"}
    elif all(v == "degrades" for v in verdicts):
        overall = {"verdict": "degrades", "reason": "ALL_SEMANTIC_LAYERS_CARRY_VERDICT",
                   "detail": "八维度语义判据全部承载判定力，非格式守卫虚胖"}
    elif "neutral" in verdicts:
        overall = {"verdict": "partial_neutral", "reason": "SOME_SEMANTIC_LAYERS_REDUNDANT",
                   "detail": "存在冗余语义判据维度，须列出"}
    else:
        overall = {"verdict": "inconclusive", "reason": "MIXED_UNRESOLVED",
                   "detail": "混合结果，诚实不可判定"}

    # 源文件未变证明（消融未写真实探针）
    src_check = {
        "svagent/darwin_skill_gate.py": source_sha_now("svagent/darwin_skill_gate.py"),
        "svagent/borrow_integration_gate.py": source_sha_now("svagent/borrow_integration_gate.py"),
    }
    expected = {
        "svagent/darwin_skill_gate.py": "68dc616356f06aefb5384473c474be5ff802d786d88804cab691b5e31c94f2b5",
        "svagent/borrow_integration_gate.py": "96848398d898e86eb0009c08f0d7fb7a4f4981faf3d02b1bf402cba67412333d",
    }
    src_check["unchanged"] = all(src_check[k] == v for k, v in expected.items())

    return {
        "measurements": measurements,
        "judgments": judgments,
        "overall": overall,
        "control_leaks": control_leaks,
        "source_files_unchanged": src_check,
        "six_fields": SIX_FIELDS,
    }


if __name__ == "__main__":
    print(json.dumps(run(), ensure_ascii=False, indent=2))
