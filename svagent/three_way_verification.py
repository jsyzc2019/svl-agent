"""TWV — Three-Way Verification 只读体检探针（VerifyMAS 三路证据留白纪律借鉴）。

一手出处（详见 VERIFYMAS_DEEP_READ_20261205.md）：
- arXiv:2605.17467《VerifyMAS: Hypothesis Verification for Failure Attribution in
  LLM-based Multi-Agent Systems》(Qiao/Tong/Lim/Liu/Pang, NeurIPS2026, PDF全文1646行)：
  §3.1 "we formulate this step as a three-way hypothesis validation problem, where the
  predicted label is selected from zm ∈ {A, B, C}, with A, B, and C denoting entail,
  neutral, and contradict"；"A indicates that the trajectory provides clear evidence
  for the hypothesized failure, B indicates that the evidence is insufficient or
  ambiguous, and C indicates that the hypothesis is contradicted by the trajectory"；
  "We adopt a three-way formulation rather than a binary one because many failure
  hypotheses cannot be confidently verified or rejected from the trajectory alone...
  This avoids forcing uncertain cases into either positive or negative labels."
  一手prompt："If the evidence is weak or the responsible agent is unclear, do not
  include the pair."

为什么是新牙（严格去重）：
- verifier_collapse_probe.check_abstain_triad 判"verifier 自身输出 pass/fail/abstain
  且 abstain 用于不确定"——verifier 自身演化/坍缩语境的输出设计，非"一条失败假设
  对完整轨迹的 entail/neutral/contradict 证据判定"；
- claim_rigor_probe 判声明证据状态分离，非三路假设验证；
- 本探针判"假设验证是否三值、neutral 是否真用于证据不足、模糊证据是否被强判正/负、
  只有 entail 才 downstream"——证据三值留白拦截面，与上述不同层，
  不承诺被验假设真实成立（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 TWV.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag TWV_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "TWV.INVALID_INPUT",
    "forced_binary": "TWV.FORCED_BINARY",
    "neutral_unused": "TWV.NEUTRAL_UNUSED",
    "ambiguous_forced": "TWV.AMBIGUOUS_FORCED_POSITIVE",
    "non_entail_promoted": "TWV.NON_ENTAIL_PROMOTED",
    "triad_ok": "TWV.TRIAD_OK",
}

_LABELS = ("entail", "neutral", "contradict")


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "twv_code": code, **_boundary_fields()}


def check_three_way_label_space(subject, *, label_space: tuple = _LABELS,
                                binary_only: bool = False) -> dict:
    """验证标签空间须为 entail/neutral/contradict 三值，非二值。"""
    if not isinstance(label_space, (tuple, list)):
        return _mk(subject, _A["invalid"])
    if any(type(x) is not str for x in label_space):
        return _mk(subject, _A["invalid"])
    if type(binary_only) is not bool:
        return _mk(subject, _A["invalid"])
    if binary_only or not set(_LABELS).issubset(set(label_space)):
        return _mk(subject, _A["forced_binary"])
    return _mk(subject, _A["triad_ok"])


def check_neutral_used(subject, *, neutral_available: bool = True,
                       neutral_used_for_ambiguous: bool = True) -> dict:
    """neutral 须真用于证据不足/模糊案例，不是名义三值而实际不用。"""
    if _bad_bool(neutral_available, neutral_used_for_ambiguous):
        return _mk(subject, _A["invalid"])
    if not neutral_available or not neutral_used_for_ambiguous:
        return _mk(subject, _A["neutral_unused"])
    return _mk(subject, _A["triad_ok"])


def check_ambiguous_not_forced(subject, *, evidence_ambiguous: bool = False,
                               forced_positive: bool = False) -> dict:
    """证据模糊/不足时不得强判为 entail 正例（避免 uncertain 被塞进正负）。"""
    if _bad_bool(evidence_ambiguous, forced_positive):
        return _mk(subject, _A["invalid"])
    if evidence_ambiguous and forced_positive:
        return _mk(subject, _A["ambiguous_forced"])
    return _mk(subject, _A["triad_ok"])


def check_entail_gate(subject, *, downstream_triggered: bool = False,
                      label_is_entail: bool = True) -> dict:
    """只有 entail 才触发下游（agent 定位）：非 entail 被提升即拦。"""
    if _bad_bool(downstream_triggered, label_is_entail):
        return _mk(subject, _A["invalid"])
    if downstream_triggered and not label_is_entail:
        return _mk(subject, _A["non_entail_promoted"])
    return _mk(subject, _A["triad_ok"])


def audit(subject, *, label_space: tuple = _LABELS, binary_only: bool = False,
          neutral_available: bool = True, neutral_used_for_ambiguous: bool = True,
          evidence_ambiguous: bool = False, forced_positive: bool = False,
          downstream_triggered: bool = False, label_is_entail: bool = True) -> dict:
    """三路验证门全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_three_way_label_space(subject, label_space=label_space, binary_only=binary_only),
        check_neutral_used(subject, neutral_available=neutral_available,
                           neutral_used_for_ambiguous=neutral_used_for_ambiguous),
        check_ambiguous_not_forced(subject, evidence_ambiguous=evidence_ambiguous,
                                   forced_positive=forced_positive),
        check_entail_gate(subject, downstream_triggered=downstream_triggered,
                          label_is_entail=label_is_entail),
    ]
    for s in steps:
        if s["twv_code"] != _A["triad_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["twv_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_binary_detected": check_three_way_label_space("c1", binary_only=True)["twv_code"] == _A["forced_binary"],
        "C1_missing_neutral_detected": check_three_way_label_space("c1b", label_space=("entail", "contradict"))["twv_code"] == _A["forced_binary"],
        "C1_clean": check_three_way_label_space("c1c")["twv_code"] == _A["triad_ok"],
        "C2_neutral_unused_detected": check_neutral_used("c2", neutral_used_for_ambiguous=False)["twv_code"] == _A["neutral_unused"],
        "C2_no_neutral_detected": check_neutral_used("c2b", neutral_available=False)["twv_code"] == _A["neutral_unused"],
        "C2_clean": check_neutral_used("c2c")["twv_code"] == _A["triad_ok"],
        "C3_ambiguous_forced_detected": check_ambiguous_not_forced("c3", evidence_ambiguous=True, forced_positive=True)["twv_code"] == _A["ambiguous_forced"],
        "C3_clean": check_ambiguous_not_forced("c3b")["twv_code"] == _A["triad_ok"],
        "C4_non_entail_promoted_detected": check_entail_gate("c4", downstream_triggered=True, label_is_entail=False)["twv_code"] == _A["non_entail_promoted"],
        "C4_clean": check_entail_gate("c4b")["twv_code"] == _A["triad_ok"],
        "enum_guard": check_three_way_label_space("c5", label_space="entail")["twv_code"] == _A["invalid"],
        "int_guard": check_neutral_used("c6", neutral_available=1)["twv_code"] == _A["invalid"],
        "audit_binary_detected": audit("c7", binary_only=True)["ok"] is False,
        "audit_neutral_unused_detected": audit("c8", neutral_used_for_ambiguous=False)["ok"] is False,
        "audit_non_entail_detected": audit("c9", downstream_triggered=True, label_is_entail=False)["ok"] is False,
        "audit_clean": audit("c10")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "TWV_PROBE_SCORED" if ok else "TWV_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "binary": audit("live_c1", binary_only=True)["ok"] is False,
        "neutral_unused": audit("live_c2", neutral_used_for_ambiguous=False)["ok"] is False,
        "ambiguous_forced": audit("live_c3", evidence_ambiguous=True, forced_positive=True)["ok"] is False,
        "non_entail": audit("live_c4", downstream_triggered=True, label_is_entail=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "TWV_LIVE_GREEN" if ok else "TWV_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
