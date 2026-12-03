"""证据内部一致性体检探针（只读、不进判定、不注册 _LAZY、不读 key、不发网络）。

背景（自由飞 §4S276）：对 §4S274 落地的对抗性 re-split 证据 PURE_RULE_HELD_OUT.json
做算术自洽体检，发现 seen.correct(100)+unseen.correct(219)=319 ≠ all.correct(322)，
flip 分组亦加不平。本模块把"证据内部一致性"这类体检固化为可复用只读能力：
任意带 seen/unseen/all 三块的 held-out 证据 → partition 守恒 + 内部自洽 + 锁完整性。

纪律：
- 纯确定性框架：不 import 神经网络、不发网络、不读 key、不写外部文件。
- 本模块只做"体检并如实报 GAP"，不改被检证据、不下结论、不进判定、不解锁 GATED。
  GAP 是体检发现的事实，不是 gate verdict；consumed=False/is_gate_verdict=False。
- 自洽性检查是纯算术：seen+unseen 应逐字段等于 all（partition 守恒），
  每块内部 T_at_A+F_at_A 应等于该块 total（内部自洽）。
- flag 用 SCORED 语义，不自封 GREEN；边界四值固定；字面串 ecp_.INVALID_INPUT。
- 可证伪：喂自洽合成样本应返回 consistent；喂真实不一致样本应检出 GAP；
  篡改锁应报 TAMPERED。selfcheck 校验的是"探针能否正确检出"，不是证据本身自洽。
"""
import os
import json
import hashlib

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ANCHOR = os.path.join(_ROOT, "external_anchor")
_HELD_OUT = os.path.join(_ANCHOR, "PURE_RULE_HELD_OUT.json")
_HELD_OUT_LOCK = os.path.join(_ANCHOR, "PURE_RULE_HELD_OUT.json.sha256")

_A = {
    "invalid": "ecp_.INVALID_INPUT",
    "consistent": "PARTITION_CONSISTENT",
    "gap": "PARTITION_GAP_DETECTED",
    "lock_ok": "EVIDENCE_LOCKED",
    "lock_tampered": "EVIDENCE_TAMPERED",
    "internal_ok": "INTERNAL_COHERENT",
    "internal_gap": "INTERNAL_INCOHERENT",
    "selfcheck_ok": "EVIDENCE_PROBE_SCORED",
    "selfcheck_gap": "EVIDENCE_PROBE_GAP",
}

# 体检发现的真实 GAP（来源：PURE_RULE_HELD_OUT.json 现场重算，见报告）。
# 本模块不把 GAP 当作判据结论，只作测量事实记录。
_KNOWN_GAP = {
    "subject": "seen_plus_unseen_vs_all",
    "seen_correct": 100, "unseen_correct": 219, "sum_correct": 319,
    "all_correct": 322, "correct_delta": -3,
    "flip_T_n_seen": 63, "flip_T_n_unseen": 175, "flip_T_n_sum": 238,
    "flip_T_n_all": 225, "flip_T_n_delta": 13,
    "root_cause": "independent_flip_randomization_inferred_unconfirmed",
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
            "one_page": "ecp_.INVALID_INPUT:入参不符,不体检。", **_boundary_fields()}


def load_held_out() -> dict:
    with open(_HELD_OUT, encoding="utf-8") as fh:
        return json.load(fh)


def verify_evidence_lock() -> dict:
    """L1 证据文件完整性：现场重算 SHA256 与锁逐字比对。"""
    actual = hashlib.sha256(open(_HELD_OUT, "rb").read()).hexdigest()
    locked = open(_HELD_OUT_LOCK, encoding="utf-8").read().split()[0].strip().lower()
    match = actual == locked
    return {
        "subject": "evidence_lock", "code": _A["lock_ok"] if match else _A["lock_tampered"],
        "actual_sha256": actual, "locked_sha256": locked, "match": match, "ok": match,
        "one_page": "证据完整=%s(重算%s==锁%s)。" % (match, actual[:12], locked[:12]),
        **_boundary_fields(),
    }


def check_internal_coherence(block: dict) -> dict:
    """单块内部自洽：T.n+F.n==total 且 T.correct+F.correct==correct。"""
    if not isinstance(block, dict) or "by_flip" not in block:
        return _invalid("internal_coherence")
    bf = block["by_flip"]
    try:
        n = block["n_total"]; c = block["correct"]
        tn, tc = bf["T_at_A"]["n"], bf["T_at_A"]["correct"]
        fn, fc = bf["F_at_A"]["n"], bf["F_at_A"]["correct"]
    except (KeyError, TypeError):
        return _invalid("internal_coherence")
    n_ok = (tn + fn == n)
    c_ok = (tc + fc == c)
    coherent = n_ok and c_ok
    return {
        "subject": "internal_coherence", "code": _A["internal_ok"] if coherent else _A["internal_gap"],
        "n_sum": tn + fn, "n_total": n, "n_ok": n_ok,
        "correct_sum": tc + fc, "correct": c, "correct_ok": c_ok,
        "coherent": coherent, "ok": coherent,
        "one_page": "块内自洽=%s(n %d+%d=%d,c %d+%d=%d)。"
                    % (coherent, tn, fn, n, tc, fc, c),
        **_boundary_fields(),
    }


def check_partition(held_out: dict) -> dict:
    """partition 守恒：seen+unseen 应逐字段等于 all。发现不一致即报 GAP（不掩盖）。"""
    try:
        s, u, a = held_out["seen"], held_out["unseen"], held_out["all"]
        deltas = {}
        for field in ("n_total", "correct"):
            deltas[field] = s[field] + u[field] - a[field]
        for flip in ("T_at_A", "F_at_A"):
            for field in ("n", "correct"):
                key = "flip_%s_%s" % (flip, field)
                deltas[key] = s["by_flip"][flip][field] + u["by_flip"][flip][field] - a["by_flip"][flip][field]
    except (KeyError, TypeError):
        return _invalid("check_partition")
    inconsistent = {k: v for k, v in deltas.items() if v != 0}
    consistent = not inconsistent
    return {
        "subject": "partition_conservation",
        "code": _A["consistent"] if consistent else _A["gap"],
        "deltas": deltas, "inconsistent_fields": inconsistent,
        "consistent": consistent,
        "ok": consistent,  # ok=False 表示"检出 GAP"，供 selfcheck 反向校验
        "one_page": "partition守恒=%s;不一致字段=%s。"
                    % (consistent, inconsistent if inconsistent else "无"),
        **_boundary_fields(),
    }


def audit(held_out: dict = None) -> dict:
    """整体体检：锁完整性 + 三块内部自洽 + partition 守恒。不改证据、不下结论。"""
    if held_out is None:
        held_out = load_held_out()
    if not isinstance(held_out, dict):
        return _invalid("audit")
    lock = verify_evidence_lock()
    internals = {k: check_internal_coherence(held_out.get(k, {}))
                 for k in ("seen", "unseen", "all")}
    partition = check_partition(held_out)
    all_internal_ok = all(v["ok"] is True for v in internals.values())
    # 体检完成 = 探针正确跑出结果（无论证据是否自洽），不自封 GREEN。
    probe_done = lock["ok"] is True and all_internal_ok
    return {
        "subject": "evidence_consistency_audit",
        "code": _A["selfcheck_ok"] if probe_done else _A["selfcheck_gap"],
        "lock": lock, "internals": internals, "partition": partition,
        "gap_detected": partition["consistent"] is False,
        "probe_done": probe_done,
        "known_gap": dict(_KNOWN_GAP),
        "one_page": "证据体检:锁=%s,块内自洽=%s,partition GAP=%s(体检完成≠证据自洽≠判定)。"
                    % (lock["ok"], all_internal_ok, partition["consistent"] is False),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """校验探针本身可证伪：自洽合成样本应放行、真实样本应检出 GAP、篡改样本应报错。"""
    coherent = {
        "seen": {"n_total": 10, "correct": 8, "by_flip": {
            "T_at_A": {"n": 5, "correct": 4}, "F_at_A": {"n": 5, "correct": 4}}},
        "unseen": {"n_total": 20, "correct": 10, "by_flip": {
            "T_at_A": {"n": 10, "correct": 5}, "F_at_A": {"n": 10, "correct": 5}}},
        "all": {"n_total": 30, "correct": 18, "by_flip": {
            "T_at_A": {"n": 15, "correct": 9}, "F_at_A": {"n": 15, "correct": 9}}},
    }
    coherent_result = check_partition(coherent)
    real = load_held_out()
    real_result = check_partition(real)
    tampered = json.loads(json.dumps(coherent))
    tampered["all"]["correct"] = 999
    tampered_result = check_partition(tampered)
    internal_gap = json.loads(json.dumps(coherent))
    internal_gap["seen"]["by_flip"]["T_at_A"]["correct"] = 0
    internal_result = check_internal_coherence(internal_gap["seen"])
    checks = [
        {"name": "coherent_sample_passes", "ok": coherent_result["consistent"] is True},
        {"name": "real_sample_detects_gap", "ok": real_result["consistent"] is False
         and real_result["inconsistent_fields"].get("correct") == -3},
        {"name": "tampered_sample_detects_gap", "ok": tampered_result["consistent"] is False},
        {"name": "internal_incoherence_detected", "ok": internal_result["ok"] is False},
        {"name": "audit_probes_really_runs", "ok": audit(real)["probe_done"] is True},
        {"name": "known_gap_matches_audit", "ok": real_result["inconsistent_fields"].get("correct")
         == _KNOWN_GAP["correct_delta"]},
        {"name": "all_checks_boundary_safe", "ok": all(
            c.get("consumed") is False and c.get("is_gate_verdict") is False
            for c in (coherent_result, real_result, tampered_result, internal_result))},
    ]
    ok = all(c["ok"] is True for c in checks)
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "n_checks": len(checks), "all_ok": ok, "checks": checks,
        "one_page": "证据一致性探针自审%s(%d/%d)。"
                    % ("通过" if ok else "有缺口", sum(c["ok"] is True for c in checks), len(checks)),
        **_boundary_fields(),
    }
