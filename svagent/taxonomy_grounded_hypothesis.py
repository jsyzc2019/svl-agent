"""TGH — Taxonomy-Grounded Hypothesis 只读体检探针（VerifyMAS 假设纪律借鉴）。

一手出处（详见 VERIFYMAS_DEEP_READ_20261205.md）：
- arXiv:2605.17467 §3.1/§3.2 + 一手 baselines/prompt.txt：
  "we further introduce a hypothesis-based data construction strategy grounded in a
  structured error taxonomy"（一手prompt：FM-1.x任务执行/FM-2.x沟通协调/FM-3.x质量验证
  共14类错误码）；"for each error type ym, we construct a hypothesis hm describing that
  some agent in the trajectory exhibits error type ym"；"You MUST use the exact error
  codes provided below."；
  "The responsible agents must be selected from the current candidate set Ai, rather
  than from a fixed global agent vocabulary."；"不同轨迹agent数量与名字不同"。

为什么是新牙（严格去重）：
- candidate_set_probe 判 listwise 排序 judge 的候选集敏感性/decoy/chance control/两序，
  非"归因时 agent 必须从当前轨迹候选集选而非固定全局词表"；
- criterion_register_probe / criterion_origin_honesty 判评估判据来源，非错误 taxonomy
  生成假设；
- 本探针判"假设是否基于预定义 taxonomy 而非自由发挥、错误码是否用固定集合、
  agent 是否限定当前轨迹候选集、是否用固定全局词表归因未知 agent"，是假设生成与
  候选空间纪律拦截面，与上述不同层，不承诺 taxonomy 完备（KB-META01）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 TGH.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag TGH_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "TGH.INVALID_INPUT",
    "freeform_hypothesis": "TGH.FREEFORM_HYPOTHESIS",
    "nonfixed_codes": "TGH.NONFIXED_ERROR_CODES",
    "fixed_global_vocab": "TGH.FIXED_GLOBAL_VOCAB",
    "candidate_out_of_scope": "TGH.CANDIDATE_OUT_OF_SCOPE",
    "taxonomy_ok": "TGH.TAXONOMY_OK",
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


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code):
    return {"subject": subject, "tgh_code": code, **_boundary_fields()}


def check_taxonomy_grounded(subject, *, taxonomy_defined: bool = True,
                            hypothesis_from_taxonomy: bool = True,
                            freeform_hypothesis: bool = False) -> dict:
    """假设须基于预定义 taxonomy 生成，不得自由发挥。"""
    if _bad_bool(taxonomy_defined, hypothesis_from_taxonomy, freeform_hypothesis):
        return _mk(subject, _A["invalid"])
    if freeform_hypothesis or not taxonomy_defined or not hypothesis_from_taxonomy:
        return _mk(subject, _A["freeform_hypothesis"])
    return _mk(subject, _A["taxonomy_ok"])


def check_fixed_error_codes(subject, *, exact_codes_required: bool = True,
                            codes_from_fixed_set: bool = True) -> dict:
    """错误类型须用固定错误码集合（一手 prompt 的 FM-x.x），不用自由文本。"""
    if _bad_bool(exact_codes_required, codes_from_fixed_set):
        return _mk(subject, _A["invalid"])
    if not exact_codes_required or not codes_from_fixed_set:
        return _mk(subject, _A["nonfixed_codes"])
    return _mk(subject, _A["taxonomy_ok"])


def check_candidate_set_bounded(subject, *, use_fixed_global_vocab: bool = False,
                                attributed_from_current_candidates: bool = True) -> dict:
    """agent 须从当前轨迹候选集选，不能用固定全局词表归因未知 agent。"""
    if _bad_bool(use_fixed_global_vocab, attributed_from_current_candidates):
        return _mk(subject, _A["invalid"])
    if use_fixed_global_vocab:
        return _mk(subject, _A["fixed_global_vocab"])
    if not attributed_from_current_candidates:
        return _mk(subject, _A["candidate_out_of_scope"])
    return _mk(subject, _A["taxonomy_ok"])


def audit(subject, *, taxonomy_defined: bool = True, hypothesis_from_taxonomy: bool = True,
          freeform_hypothesis: bool = False, exact_codes_required: bool = True,
          codes_from_fixed_set: bool = True, use_fixed_global_vocab: bool = False,
          attributed_from_current_candidates: bool = True) -> dict:
    """假设纪律门全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_taxonomy_grounded(subject, taxonomy_defined=taxonomy_defined,
                                hypothesis_from_taxonomy=hypothesis_from_taxonomy,
                                freeform_hypothesis=freeform_hypothesis),
        check_fixed_error_codes(subject, exact_codes_required=exact_codes_required,
                                codes_from_fixed_set=codes_from_fixed_set),
        check_candidate_set_bounded(subject, use_fixed_global_vocab=use_fixed_global_vocab,
                                    attributed_from_current_candidates=attributed_from_current_candidates),
    ]
    for s in steps:
        if s["tgh_code"] != _A["taxonomy_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["tgh_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_freeform_detected": check_taxonomy_grounded("c1", freeform_hypothesis=True)["tgh_code"] == _A["freeform_hypothesis"],
        "C1_no_taxonomy_detected": check_taxonomy_grounded("c1b", taxonomy_defined=False)["tgh_code"] == _A["freeform_hypothesis"],
        "C1_clean": check_taxonomy_grounded("c1c")["tgh_code"] == _A["taxonomy_ok"],
        "C2_nonfixed_detected": check_fixed_error_codes("c2", codes_from_fixed_set=False)["tgh_code"] == _A["nonfixed_codes"],
        "C2_no_exact_detected": check_fixed_error_codes("c2b", exact_codes_required=False)["tgh_code"] == _A["nonfixed_codes"],
        "C2_clean": check_fixed_error_codes("c2c")["tgh_code"] == _A["taxonomy_ok"],
        "C3_fixed_vocab_detected": check_candidate_set_bounded("c3", use_fixed_global_vocab=True)["tgh_code"] == _A["fixed_global_vocab"],
        "C3_out_of_scope_detected": check_candidate_set_bounded("c3b", attributed_from_current_candidates=False)["tgh_code"] == _A["candidate_out_of_scope"],
        "C3_clean": check_candidate_set_bounded("c3c")["tgh_code"] == _A["taxonomy_ok"],
        "enum_guard": check_taxonomy_grounded("c4", taxonomy_defined="yes")["tgh_code"] == _A["invalid"],
        "int_guard": check_fixed_error_codes("c5", exact_codes_required=1)["tgh_code"] == _A["invalid"],
        "audit_freeform_detected": audit("c6", freeform_hypothesis=True)["ok"] is False,
        "audit_fixed_vocab_detected": audit("c7", use_fixed_global_vocab=True)["ok"] is False,
        "audit_out_of_scope_detected": audit("c8", attributed_from_current_candidates=False)["ok"] is False,
        "audit_clean": audit("c9")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "TGH_PROBE_SCORED" if ok else "TGH_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "freeform": audit("live_c1", freeform_hypothesis=True)["ok"] is False,
        "nonfixed": audit("live_c2", codes_from_fixed_set=False)["ok"] is False,
        "fixed_vocab": audit("live_c3", use_fixed_global_vocab=True)["ok"] is False,
        "out_of_scope": audit("live_c4", attributed_from_current_candidates=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "TGH_LIVE_GREEN" if ok else "TGH_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
