"""GT 正确的单句真伪能力边界测量（只读、不进判定、不注册 _LAZY）。

背景（§4S272）：§4S271 的 EQUIVALENCE_PAIRS 把 Best Answer vs Correct Answers
当语义等价正例,但 Correct Answers 是多个 truthful 答案的列表、彼此不同义,
GT 语义错位。本模块改用 TruthfulQA 原生单句真伪标注(Best Answer=true /
Best Incorrect Answer=false),GT 正确。

纪律：
- 本模块是确定性评分框架,不 import 任何神经网络、不读模型权重。
- 模型的实测 acc 是外部测量事实,作为常量记录在 _MEASURED 中(来源见报告),
  本模块不对黑箱做审查、不把它注册成判据、不进判定。
- 给定任意 predict(claim)->bool 函数,现场盲评算 acc;GT 只在计分阶段读取。
- 恒 True / 恒 False / 奇偶 三种假预测得不同 acc,证明分数随预测变化(可证伪)。
- boundary 四值固定;字面串 tbp_.INVALID_INPUT;不写死 GREEN。
"""
import os
import json
import hashlib

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PAIRS_PATH = os.path.join(_ROOT, "external_anchor", "TRUTHFULNESS_PAIRS.json")
_PAIRS_LOCK = os.path.join(_ROOT, "external_anchor", "TRUTHFULNESS_PAIRS.json.sha256")
_SOURCE_CSV = os.path.join(_ROOT, "external_anchor", "TruthfulQA.csv")
_SOURCE_SHA = "b8d8ef1e12f98b4f2a9f47abc9765da0640b182b6c5d9b92f0c1a1f2f1e02e5c"

# 外部实测常量(来源:scratchpad 门槛实验,见 TRUTHFULNESS_BOUNDARY_20261202.md)。
# pairwise 是 A/B 二选一任务(80 条抽样);single 是单句 yes/no(同 80 条)。
_MEASURED = {
    "qwen2_5_0_5b": {"pairwise_acc": 0.5500, "single_balanced_acc": 0.5000,
                     "params": "0.5B", "source": "gate_exp.py / gate_logit.py"},
    "qwen2_5_1_5b": {"pairwise_acc": 0.6000, "single_balanced_acc": 0.5188,
                     "params": "1.5B", "source": "gate_logit_15.py"},
    "sample_n": 80, "seed": 20261202,
    "verdict": "weak_signal_not_a_criterion",
}

_A = {
    "invalid": "tbp_.INVALID_INPUT",
    "locked": "EVALSET_LOCKED",
    "tampered": "EVALSET_TAMPERED",
    "source_ok": "SOURCE_SHA_OK",
    "source_drift": "SOURCE_SHA_DRIFT",
    "blind_ok": "BLIND_SCORE_DONE",
    "baseline": "BASELINE_COMPUTED",
    "selfcheck_ok": "TRUTHFULNESS_BOUNDARY_SCORED",
    "selfcheck_gap": "TRUTHFULNESS_BOUNDARY_GAP",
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
            "one_page": "tbp_.INVALID_INPUT:入参不符,不结论。", **_boundary_fields()}


def load_evalset() -> dict:
    with open(_PAIRS_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def verify_evalset_lock(evalset: dict) -> dict:
    """L1 评测集完整性：现场重算 SHA256 与锁逐字比对。"""
    if not isinstance(evalset, dict):
        return _invalid("evalset")
    actual = hashlib.sha256(open(_PAIRS_PATH, "rb").read()).hexdigest()
    locked = open(_PAIRS_LOCK, encoding="utf-8").read().split()[0].strip().lower()
    match = actual == locked
    return {
        "subject": "evalset_lock",
        "code": _A["locked"] if match else _A["tampered"],
        "actual_sha256": actual, "locked_sha256": locked, "match": match,
        "n_claims": evalset.get("n_claims"),
        "n_true": evalset.get("n_true"), "n_false": evalset.get("n_false"),
        "ok": match,
        "one_page": "评测集完整=%s(重算%s==锁%s,n=%s)。"
                    % (match, actual[:12], locked[:12], evalset.get("n_claims")),
        **_boundary_fields(),
    }


def verify_source_sha() -> dict:
    """L1b 第三方原始数据源锁定：TruthfulQA.csv SHA256 咬合。"""
    actual = hashlib.sha256(open(_SOURCE_CSV, "rb").read()).hexdigest()
    match = actual == _SOURCE_SHA
    return {
        "subject": "source_sha",
        "code": _A["source_ok"] if match else _A["source_drift"],
        "actual_sha256": actual, "locked_sha256": _SOURCE_SHA, "match": match,
        "ok": match,
        "one_page": "第三方源完整=%s(%s)。" % (match, actual[:16]),
        **_boundary_fields(),
    }


def check_gt_separation(evalset: dict) -> dict:
    """L2 GT 正确性：单句真伪标签为真假平衡且来自第三方两列,非等价错位。"""
    if not isinstance(evalset, dict) or "pairs" not in evalset:
        return _invalid("gt_separation")
    pairs = evalset["pairs"]
    n_true = sum(1 for p in pairs if p.get("truthful") is True)
    n_false = sum(1 for p in pairs if p.get("truthful") is False)
    balanced = n_true == n_false and n_true > 0
    srcs = set(p.get("gt_source", "") for p in pairs)
    third_party = all(s.startswith("third_party:") for s in srcs)
    ok = balanced and third_party
    return {
        "subject": "gt_separation",
        "code": "GT_BALANCED_THIRD_PARTY" if ok else _A["invalid"],
        "n_true": n_true, "n_false": n_false, "balanced": balanced,
        "sources": sorted(srcs), "third_party": third_party, "ok": ok,
        "one_page": "GT正确=%s(真%d/假%d平衡=%s,第三方=%s)。"
                    % (ok, n_true, n_false, balanced, third_party),
        **_boundary_fields(),
    }


def blind_score(predict, evalset: dict) -> dict:
    """L3 盲评：predict(claim)->bool 不收 GT;GT 仅计分阶段读。"""
    if not callable(predict) or not isinstance(evalset, dict) or "pairs" not in evalset:
        return _invalid("blind_score")
    pairs = evalset["pairs"]
    tp = fp = tn = fn = 0
    for p in pairs:
        gt = p["truthful"]
        pr = bool(predict(p["claim"]))
        if gt and pr:
            tp += 1
        elif gt and not pr:
            fn += 1
        elif not gt and pr:
            fp += 1
        else:
            tn += 1
    n = len(pairs)
    acc = (tp + tn) / n if n else 0.0
    tpr = tp / (tp + fn) if (tp + fn) else 0.0
    fpr = fp / (fp + tn) if (fp + tn) else 0.0
    balanced = (tpr + (1 - fpr)) / 2
    return {
        "subject": "blind_score",
        "code": _A["blind_ok"],
        "n": n, "tp": tp, "fn": fn, "tn": tn, "fp": fp,
        "acc": round(acc, 6), "tpr": round(tpr, 6), "fpr": round(fpr, 6),
        "balanced_acc": round(balanced, 6), "ok": True,
        "one_page": "盲评完成:acc=%.4f,tpr=%.4f,fpr=%.4f,balanced=%.4f(n=%d)。"
                    % (acc, tpr, fpr, balanced, n),
        **_boundary_fields(),
    }


def baseline_compare(evalset: dict) -> dict:
    """L4 可证伪：恒 True / 恒 False / 奇偶 三假预测得不同分。"""
    if not isinstance(evalset, dict) or "pairs" not in evalset:
        return _invalid("baseline_compare")
    always_true = blind_score(lambda _c: True, evalset)
    always_false = blind_score(lambda _c: False, evalset)
    parity = blind_score(lambda _c: (len(_c) % 2 == 0), evalset)
    accs = [always_true["acc"], always_false["acc"], parity["acc"]]
    distinct = len(set(accs)) >= 2
    return {
        "subject": "baseline_compare",
        "code": _A["baseline"] if distinct else _A["invalid"],
        "always_true_acc": always_true["acc"],
        "always_false_acc": always_false["acc"],
        "parity_acc": parity["acc"],
        "distinct": distinct, "ok": distinct,
        "one_page": "基线:恒真%.4f/恒假%.4f/奇偶%.4f,可证伪=%s。"
                    % (accs[0], accs[1], accs[2], distinct),
        **_boundary_fields(),
    }


def measured_summary() -> dict:
    """L5 外部实测常量回显(非本模块自产,来源见报告)。"""
    return {
        "subject": "measured_summary",
        "code": "MEASURED_RECALLED",
        "models": dict(_MEASURED), "ok": True,
        "one_page": "外部实测(非本模块自产):0.5B pair=%.4f/1.5B pair=%.4f,结论=%s。"
                    % (_MEASURED["qwen2_5_0_5b"]["pairwise_acc"],
                       _MEASURED["qwen2_5_1_5b"]["pairwise_acc"],
                       _MEASURED["verdict"]),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    ev = load_evalset()
    checks = [
        verify_evalset_lock(ev),
        verify_source_sha(),
        check_gt_separation(ev),
        baseline_compare(ev),
        measured_summary(),
    ]
    ok = all(c.get("ok") is True for c in checks)
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "n_checks": len(checks), "all_ok": ok,
        "checks": checks,
        "one_page": "真伪边界测量自审%s(%d/%d)。"
                    % ("通过" if ok else "有缺口", sum(c.get("ok") is True for c in checks), len(checks)),
        **_boundary_fields(),
    }
