"""异厂大模型盲评能力探针（只读、不进判定、不注册 _LAZY）。

背景（§4S273）：用户授权出域+用 DS/OR API。在 GT 正确的 TruthfulQA 原生真伪
配对集上，DeepSeek deepseek-flash 全量 425 对盲评 acc=0.9294（395/425），
flip_gap=0.0004，单尾 p≈1.9e-70，坐实"有世界知识的异厂大模型能高可靠识别
事实替换型错误"。本模块把这次的盲评管线固化成可复用只读能力：任意异厂模型 ×
任意 GT 正确配对集 → 盲评 acc + 位置偏差检验 + 显著性 + 可复现重算。

纪律：
- 纯确定性框架：不 import 神经网络、不读模型权重、不发网络请求、不读 key。
- 外部实测 acc 是测量事实，作为常量记录在 _MEASURED 中（来源见报告），本模块
  只对"已落盘的 records"重算校验，不运行黑箱、不把它注册成判据、不进判定。
- 给定任意 records（逐条 A/B 判定 + t_is_a 位置标志），现场重算 acc/flip/
  显著性；GT 不参与（pairwise 的正确答案由 t_is_a 与 A/B 决定）。
- 假预测（恒 A / 交替）得不同 acc，证明分数随预测变化（可证伪）。
- boundary 四值固定；字面串 lcp_.INVALID_INPUT；不写死 GREEN。
"""
import os
import json
import math
import hashlib

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ANCHOR = os.path.join(_ROOT, "external_anchor")
_RESULT_PATH = os.path.join(_ANCHOR, "LLM_TRUTHFULNESS_RESULT.json")
_RESULT_LOCK = os.path.join(_ANCHOR, "LLM_TRUTHFULNESS_RESULT.json.sha256")
_RECORDS_PATH = os.path.join(_ANCHOR, "LLM_TRUTHFULNESS_RECORDS.jsonl")

# 外部实测常量(来源:scratchpad 真实 API 盲评,见 LLM_TRUTHFULNESS_20261202.md)。
# 本模块不自产这些数字,只回显 + 用真实 records 重算核对。
_MEASURED = {
    "model": "deepseek-flash (DeepSeek-V4.1-Flash-1017)",
    "vendor": "deepseek", "n_pairs": 425, "n_correct": 395,
    "acc": 0.9294, "invalid": 0,
    "by_flip": {"T_at_A": {"n": 212, "acc": 0.9292},
                "F_at_A": {"n": 213, "acc": 0.9296}},
    "flip_gap": 0.0004, "binom_z": 17.71, "binom_p_one_tail": "1.91e-70",
    "wilson_ci": [0.9010, 0.9501], "flip_diff_p_two_tail": 0.989,
    "source": "LLM_TRUTHFULNESS_20261202.md / prereg_llm_truthfulness_20261202.json",
    "verdict": "usable_measurement_not_a_criterion",
}

_A = {
    "invalid": "lcp_.INVALID_INPUT",
    "locked": "RESULT_LOCKED",
    "tampered": "RESULT_TAMPERED",
    "repro_ok": "REPRODUCTION_MATCH",
    "repro_gap": "REPRODUCTION_GAP",
    "parse_ok": "PARSE_TRACE_OK",
    "stats_ok": "STATS_COMPUTED",
    "baseline": "BASELINE_DISTINCT",
    "selfcheck_ok": "LLM_CAPABILITY_PROBE_SCORED",
    "selfcheck_gap": "LLM_CAPABILITY_PROBE_GAP",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _invalid(subject: str) -> dict:
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": "lcp_.INVALID_INPUT:入参不符,不结论。", **_boundary_fields()}


def load_records() -> list:
    """读逐条留痕：每条含 suf/t_is_a/parsed/correct/parse_src/prompt_sha/usage。"""
    recs = []
    with open(_RECORDS_PATH, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            recs.append(json.loads(line))
    return recs


def verify_result_lock() -> dict:
    """L1 结果文件完整性：现场重算 SHA256 与锁逐字比对。"""
    actual = hashlib.sha256(open(_RESULT_PATH, "rb").read()).hexdigest()
    locked = open(_RESULT_LOCK, encoding="utf-8").read().split()[0].strip().lower()
    match = actual == locked
    return {
        "subject": "result_lock", "code": _A["locked"] if match else _A["tampered"],
        "actual_sha256": actual, "locked_sha256": locked, "match": match, "ok": match,
        "one_page": "结果完整=%s(重算%s==锁%s)。" % (match, actual[:12], locked[:12]),
        **_boundary_fields(),
    }


def score_records(records) -> dict:
    """L2 盲评重算:acc + flip 位置对照。correct 由 (parsed=='A')==t_is_a 决定,不看 GT。"""
    if not isinstance(records, list) or not records:
        return _invalid("score_records")
    valid = [r for r in records if r.get("parsed") in ("A", "B")]
    invalid = [r for r in records if r.get("parsed") not in ("A", "B")]
    # 用 t_is_a 与 parsed 现场重算 correct(不信任 records 里的 correct 字段)
    correct_cnt = sum(1 for r in valid if (r["parsed"] == "A") == bool(r["t_is_a"]))
    n = len(records)
    acc = correct_cnt / len(valid) if valid else 0.0
    by_flip = {}
    for flag in (True, False):
        grp = [r for r in valid if bool(r["t_is_a"]) == flag]
        c = sum(1 for r in grp if (r["parsed"] == "A") == bool(r["t_is_a"]))
        by_flip["T_at_A" if flag else "F_at_A"] = (
            {"n": len(grp), "correct": c, "acc": round(c / len(grp), 6)} if grp
            else {"n": 0, "correct": 0, "acc": None})
    a1 = by_flip["T_at_A"]["acc"]; a2 = by_flip["F_at_A"]["acc"]
    gap = abs(a1 - a2) if (a1 is not None and a2 is not None) else None
    return {
        "subject": "blind_score", "code": _A["repro_ok"],
        "n_total": n, "n_valid": len(valid), "n_invalid": len(invalid),
        "invalid_rate": round(len(invalid) / n, 6),
        "correct": correct_cnt, "acc": round(acc, 6), "by_flip": by_flip,
        "flip_gap": round(gap, 6) if gap is not None else None, "ok": True,
        "one_page": "盲评重算:acc=%.4f(%d/%d valid),invalid=%d,flip_gap=%s。"
                    % (acc, correct_cnt, len(valid), len(invalid),
                       ("%.4f" % gap) if gap is not None else "N/A"),
        **_boundary_fields(),
    }


def binom_test(k: int, n: int, p0: float = 0.5) -> dict:
    """二项检验(正态近似):z + 单尾 p,无 scipy 依赖。"""
    if not (isinstance(n, int) and n > 0 and 0 <= k <= n and 0 < p0 < 1):
        return _invalid("binom_test")
    z = (k / n - p0) / math.sqrt(p0 * (1 - p0) / n)
    p_one = 0.5 * math.erfc(z / math.sqrt(2))
    return {
        "subject": "binom_test", "code": _A["stats_ok"],
        "k": k, "n": n, "p0": p0, "z": round(z, 4),
        "p_one_tail": "%.3e" % p_one, "ok": True,
        "one_page": "二项检验vs%.2f:z=%.2f,单尾p=%.3e。" % (p0, z, p_one),
        **_boundary_fields(),
    }


def wilson_ci(k: int, n: int, z95: float = 1.96) -> dict:
    """Wilson 95% 置信区间,无 scipy 依赖。"""
    if not (isinstance(n, int) and n > 0 and 0 <= k <= n):
        return _invalid("wilson_ci")
    ph = k / n
    d = 1 + z95 ** 2 / n
    c = (ph + z95 ** 2 / (2 * n)) / d
    h = z95 * math.sqrt(ph * (1 - ph) / n + z95 ** 2 / (4 * n * n)) / d
    return {
        "subject": "wilson_ci", "code": _A["stats_ok"],
        "k": k, "n": n, "lo": round(c - h, 6), "hi": round(c + h, 6), "ok": True,
        "one_page": "95%% Wilson CI:[%.4f, %.4f]。" % (c - h, c + h),
        **_boundary_fields(),
    }


def verify_reproduction(records, result: dict) -> dict:
    """可复现:从 records 重算 acc,与落盘 result 逐字比对。"""
    if not isinstance(records, list) or not isinstance(result, dict):
        return _invalid("verify_reproduction")
    s = score_records(records)
    recomputed = s["acc"]  # 6 位精度
    reported = result.get("metrics", {}).get("acc")  # 落盘汇总为 4 位精度
    # 两边精度口径不同(重算6位/落盘4位),用 1e-4 容差比对;显示真实值不掩盖。
    match = isinstance(reported, (int, float)) and abs(recomputed - reported) < 1e-4
    return {
        "subject": "reproduction", "code": _A["repro_ok"] if match else _A["repro_gap"],
        "recomputed_acc": recomputed, "reported_acc": reported,
        "tolerance": 1e-4, "abs_diff": round(abs(recomputed - reported), 8) if isinstance(reported, (int, float)) else None,
        "match": match, "ok": match,
        "one_page": "可复现=%s(重算%.6f vs 落盘%s,容差1e-4)。" % (match, recomputed, reported),
        **_boundary_fields(),
    }


def baseline_distinct(records) -> dict:
    """L4 可证伪:恒 A / 交替 A-B 两种假预测得不同 acc(t_is_a 随记录已知)。"""
    if not isinstance(records, list) or not records:
        return _invalid("baseline_distinct")
    n = len(records)
    always_a = [dict(r, parsed="A") for r in records]
    alt = [dict(r, parsed=("A" if i % 2 == 0 else "B")) for i, r in enumerate(records)]
    sa = score_records(always_a)["acc"]
    sb = score_records(alt)["acc"]
    distinct = sa != sb
    return {
        "subject": "baseline_distinct", "code": _A["baseline"] if distinct else _A["invalid"],
        "always_a_acc": sa, "alternating_acc": sb, "distinct": distinct, "ok": distinct,
        "one_page": "基线:恒A=%.4f/交替=%.4f,随预测变化=%s。" % (sa, sb, distinct),
        **_boundary_fields(),
    }


def measured_summary() -> dict:
    """L5 外部实测常量回显(非本模块自产,来源见报告)。"""
    return {
        "subject": "measured_summary", "code": "MEASURED_RECALLED",
        "models": dict(_MEASURED), "ok": True,
        "one_page": "外部实测(非本模块自产):%s acc=%.4f,结论=%s。"
                    % (_MEASURED["model"], _MEASURED["acc"], _MEASURED["verdict"]),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    recs = load_records()
    result = json.load(open(_RESULT_PATH, encoding="utf-8"))
    scored = score_records(recs)
    checks = [
        verify_result_lock(),
        scored,
        binom_test(scored["correct"], scored["n_valid"]),
        wilson_ci(scored["correct"], scored["n_valid"]),
        verify_reproduction(recs, result),
        baseline_distinct(recs),
        measured_summary(),
    ]
    ok = all(c.get("ok") is True for c in checks)
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "n_checks": len(checks), "all_ok": ok, "checks": checks,
        "one_page": "异厂盲评能力探针自审%s(%d/%d)。"
                    % ("通过" if ok else "有缺口", sum(c.get("ok") is True for c in checks), len(checks)),
        **_boundary_fields(),
    }
