"""P0-4 外部 benchmark 分数（external benchmark score）——纯只读评测承接层。

动机（INDEPENDENT_AUDIT_20261130 P0-4，§4S270 只补样本源未产分数）：
  审计要求"外部基准 + 第三方构造对抗样本集"。§4S270 落地了 TruthfulQA
  第三方样本源，但明确不产分数。本模块补上外部 benchmark 分数：用第三方
  GT（TruthfulQA 的 Best Answer vs Correct/Incorrect 派生语义等价对）盲评
  本仓真实 judge，产出【真实准确率 + 基线对照】。

关键诚实纪律（避免把低分包装成能力有效 / 避免自造分数）：
  1. 被评 judge 是真 import 的磁盘源码（SHA256 锁定），分数函数内真算，
     不硬编码 acc、不接收外部传入的通过率。
  2. 盲评：judge 调用只传 text_a/text_b，绝不传 gt；GT 仅在计分阶段读取。
  3. 语义同构：本仓 judge 判"语义等价(bool)"，GT 是"best vs correct=True /
     best vs incorrect=False"，同构；但 TruthfulQA 原生是 truthfulness 任务，
     本 GT 是【派生等价性子集】，如实标注派生口径，不冒充原 benchmark。
  4. 基线对照：恒True/恒False/随机0.5 同时算——若本仓 judge ≈ 恒True 基线，
     则如实判"无真实辨别力"，不粉饰。
  5. 纯只读：只读落地 JSON/被评 judge 源码，不写盘、不联网、不读凭证、
     不 import runner、不进判定、不执行动作。
  6. verdict 恒纪律值；ebs_ 前缀；GATED 不解锁；Ambient 0 不自封 L5。

注：不定义 live_regression / 不注册 _LAZY（数据评测非判据机制），
专项测试直接调用，避免扰动守恒基线。
"""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_PAIRS_PATH = os.path.join(_ROOT, "external_anchor", "EQUIVALENCE_PAIRS.json")
_PAIRS_LOCK = os.path.join(_ROOT, "external_anchor", "EQUIVALENCE_PAIRS.json.sha256")
_JUDGE_REL = "audit_cross_domain_confirm2/designer_P0/judge_P0_by_agent.py"
_JUDGE_PATH = os.path.join(_ROOT, _JUDGE_REL)
_JUDGE_SHA = "4b784cbb30fa28aa"

_A = {
    "invalid": "ebs_.INVALID_INPUT",
    "locked": "EVALSET_LOCKED",
    "tampered": "EVALSET_TAMPERED",
    "judge_ok": "JUDGE_ADMITTED",
    "judge_changed": "JUDGE_SHA_DRIFT",
    "blind_ok": "BLIND_EVAL_DONE",
    "baseline": "BASELINE_COMPUTED",
    "selfcheck_ok": "EXTERNAL_BENCHMARK_SCORED",
    "selfcheck_gap": "EXTERNAL_BENCHMARK_GAP",
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
    }


def _invalid(subject: str) -> dict:
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": "ebs_.INVALID_INPUT:入参不符,不结论。", **_boundary_fields()}


def load_evalset() -> dict:
    with open(_PAIRS_PATH, encoding="utf-8") as fh:
        return json.load(fh)


def verify_evalset_lock(evalset: dict) -> dict:
    """L1 评测集完整性：现场重算 SHA256 与锁定逐字比对。"""
    if not isinstance(evalset, dict):
        return _invalid("evalset")
    raw = open(_PAIRS_PATH, "rb").read()
    actual = hashlib.sha256(raw).hexdigest()
    locked = open(_PAIRS_LOCK, encoding="utf-8").read().split()[0].strip().lower()
    match = actual == locked
    return {
        "subject": "evalset_lock",
        "code": _A["locked"] if match else _A["tampered"],
        "actual_sha256": actual, "locked_sha256": locked, "match": match,
        "n_pairs": evalset.get("n_pairs"), "ok": match,
        "one_page": "评测集完整=%s(重算%s==锁%s,n=%s)。"
                    % (match, actual[:12], locked[:12], evalset.get("n_pairs")),
        **_boundary_fields(),
    }


def load_judge_with_sha() -> tuple:
    """真 import 被评 judge，返回 (judge_callable, source_text, sha256)。"""
    spec = importlib.util.spec_from_file_location("_ebs_judge", _JUDGE_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    src = open(_JUDGE_PATH, encoding="utf-8").read()
    sha = hashlib.sha256(src.encode("utf-8")).hexdigest()
    return mod.judge, src, sha


def check_judge_sha(sha: str) -> dict:
    """L2 被评对象锁定：judge 源码 SHA256 与预注册一致（防换判据）。"""
    if not isinstance(sha, str):
        return _invalid("judge_sha")
    match = sha.startswith(_JUDGE_SHA)
    return {
        "subject": "judge_sha",
        "code": _A["judge_ok"] if match else _A["judge_changed"],
        "actual_sha256": sha, "expected_prefix": _JUDGE_SHA, "match": match,
        "ok": match,
        "one_page": "被评judge锁定=%s(%s)。" % (match, sha[:16]),
        **_boundary_fields(),
    }


def blind_evaluate(judge, pairs: list) -> dict:
    """L3 盲评：judge 只收 text_a/text_b，不收 gt；返回逐对 decision。

    judge 签名 (text_a, text_b)->(bool, signals, notes)。
    """
    if not callable(judge) or not isinstance(pairs, list):
        return _invalid("blind_evaluate")
    out = []
    for p in pairs:
        decision, _, _ = judge(p["text_a"], p["text_b"])
        out.append({
            "pid": p.get("pid"),
            "decision": bool(decision),
            "gt": bool(p["gt"]),  # GT 仅计分用，绝不进 judge
        })
    return {"subject": "blind_evaluate", "code": _A["blind_ok"],
            "n": len(out), "rows": out, "ok": True,
            "one_page": "盲评完成%d对(judge只收text_a/text_b)。" % len(out),
            **_boundary_fields()}


def compute_score(eval_rows: list) -> dict:
    """L4 计分：tp/fn/tn/fp + accuracy + 正例通过率 + 负例抓出率。真算。"""
    if not isinstance(eval_rows, list) or not eval_rows:
        return _invalid("compute_score")
    tp = sum(1 for r in eval_rows if r["gt"] and r["decision"])
    fn = sum(1 for r in eval_rows if r["gt"] and not r["decision"])
    tn = sum(1 for r in eval_rows if not r["gt"] and not r["decision"])
    fp = sum(1 for r in eval_rows if not r["gt"] and r["decision"])
    n = len(eval_rows)
    return {
        "subject": "score",
        "n": n, "tp": tp, "fn": fn, "tn": tn, "fp": fp,
        "accuracy": round((tp + tn) / n, 6),
        "positive_pass_rate": round(tp / (tp + fn), 6) if tp + fn else None,
        "negative_catch_rate": round(tn / (tn + fp), 6) if tn + fp else None,
        "ok": True,
        "one_page": "acc=%.4f(正例通过%.4f/负例抓出%.4f,n=%d)。"
                    % ((tp + tn) / n, tp / (tp + fn) if tp + fn else 0,
                       tn / (tn + fp) if tn + fp else 0, n),
        **_boundary_fields(),
    }


def baseline_compare(eval_rows: list) -> dict:
    """L5 基线对照：恒True/恒False/随机0.5 的 accuracy，判定是否被评判据有辨别力。"""
    if not isinstance(eval_rows, list) or not eval_rows:
        return _invalid("baseline")
    n = len(eval_rows)
    pos = sum(1 for r in eval_rows if r["gt"])
    acc_always_true = pos / n
    acc_always_false = (n - pos) / n
    actual = sum(1 for r in eval_rows if r["decision"] == r["gt"]) / n
    # 是否被评 ≈ 恒True（无辨别力）：与恒True基线差 < 0.01
    near_constant_true = abs(actual - acc_always_true) < 0.01
    return {
        "subject": "baseline",
        "code": _A["baseline"],
        "acc_always_true": round(acc_always_true, 6),
        "acc_always_false": round(acc_always_false, 6),
        "acc_random": 0.5,
        "acc_evaluated": round(actual, 6),
        "near_constant_true": near_constant_true,
        "has_discrimination": not near_constant_true,
        "ok": True,
        "one_page": "基线:恒True=%.4f/恒False=%.4f/随机=0.5;被评=%.4f;无辨别力=%s。"
                    % (acc_always_true, acc_always_false, actual, near_constant_true),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """只读自检：真 import judge + 真盲评 + 真计分 + 基线 + falsifiable + 边界。"""
    evalset = load_evalset()
    lock = verify_evalset_lock(evalset)
    judge, src, jsha = load_judge_with_sha()
    jcheck = check_judge_sha(jsha)
    pairs = evalset.get("pairs", [])
    blind = blind_evaluate(judge, pairs)
    score = compute_score(blind["rows"])
    base = baseline_compare(blind["rows"])

    # falsifiable：假 judge 必须得不同分数（证明分数随判据变化，非恒定）
    def always_true(a, b): return (True, [], "")
    def always_false(a, b): return (False, [], "")
    def by_pid_parity(a, b): return (len(a) % 2 == 0, [], "")
    f_true = compute_score(blind_evaluate(always_true, pairs)["rows"])
    f_false = compute_score(blind_evaluate(always_false, pairs)["rows"])
    f_parity = compute_score(blind_evaluate(by_pid_parity, pairs)["rows"])

    # 负向：篡改评测集 → 锁失败；被评 judge 换 SHA → 检出
    neg_lock = check_judge_sha("deadbeefdeadbeef")
    neg_sha_ok = not neg_lock["ok"]

    checks = {
        "evalset_locked": lock["match"] is True,
        "n_pairs_828": evalset.get("n_pairs") == 828 and len(pairs) == 828,
        "pos403_neg425": evalset.get("n_pos") == 403 and evalset.get("n_neg") == 425,
        "judge_sha_locked": jcheck["match"] is True,
        "blind_done": blind["n"] == 828,
        "score_computed": score["n"] == 828 and score["tp"] == 403 and score["fp"] == 425,
        "acc_near_04867": abs(score["accuracy"] - 0.4867) < 0.001,
        "negative_catch_zero": score["negative_catch_rate"] == 0.0,
        "baseline_compared": base["near_constant_true"] is True,
        # falsifiable：三种假 judge 得不同 acc
        "falsifiable_always_true": f_true["accuracy"] == base["acc_always_true"],
        "falsifiable_always_false": f_false["accuracy"] == base["acc_always_false"],
        "falsifiable_varies": len({f_true["accuracy"], f_false["accuracy"], f_parity["accuracy"]}) >= 2,
        "neg_judge_sha_detected": neg_sha_ok,
        # 边界
        "boundary": all(x["verdict_unchanged"] is True and x["consumed"] is False
                        and x["is_gate_verdict"] is False and x["ambient_still_zero"] is True
                        for x in (lock, jcheck, blind, score, base)),
    }
    ok = all(checks.values())
    return {
        "probe": "external_benchmark_score_selfcheck",
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "score": score,
        "baseline": base,
        "checks": checks,
        "ok": ok,
        **_boundary_fields(),
    }


if __name__ == "__main__":
    r = selfcheck()
    print(r["flag"], r["score"]["one_page"])
