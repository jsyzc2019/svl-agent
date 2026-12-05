""" parallel refinement gate — 空间并行精炼纪律只读体检探针（ConvRSI 借鉴）。

一手出处（详见 CONVRSI_PARALLEL_RSI_DEEP_READ_20261205.md）：
- arXiv:2611.20891 华为 openJiuwen《From Recursion to Convolution》(ConvRSI, 2026-11-16)：
  'space–time scaling perspective: improvement can be pursued not only by increasing
  temporal iteration depth, but also by expanding spatial computation within each
  iteration'；用卷积更新替代部分顺序递归，intra-agent 对特征栈(task/role/system/
  experience/message)做 1D 卷积联合精炼，inter-agent 按拓扑聚合，每轮内并行。
- 'The features are initialized once and subsequently refined through convolution'；
  'Both stages operate on latent representations, enabling efficient convolutional
  updates without repeatedly decoding messages into text and re-encoding them'。

为什么是新牙（严格去重）：
- adaptive_compute_routing_probe 判按 prompt 难度分配推理算力，非'空间并行特征精炼'；
- equal_budget_band / mechanism_increment_isolation 判等预算配对对照/机制增量隔离，
  是归因纪律非并行结构；全仓 grep space-time/空间并行/intra-agent 零命中。
- 只判声明自洽，不承诺真有卷积/并行递归在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 style + 真 bool，字面串/整数伪装一律 PRG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag PRG_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_STYLE = frozenset({"sequential", "convolutional", "hybrid"})

_A = {
    "invalid": "PRG.INVALID_INPUT",
    "no_spatial_expansion": "PRG.NO_SPATIAL_EXPANSION",
    "features_reinitialized": "PRG.FEATURES_REINITIALIZED",
    "repeated_decode_encode": "PRG.REPEATED_DECODE_ENCODE",
    "parallel_not_declared": "PRG.PARALLEL_NOT_DECLARED",
    "refinement_ok": "PRG.REFINEMENT_OK",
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
    return {"subject": subject, "prg_code": code, **_boundary_fields()}


def check_spatial_expansion(subject, *, style: str = "convolutional",
                            spatial_expansion_declared: bool = True) -> dict:
    """卷积式改进须声明'每轮内空间扩展'，而非只靠加深时间迭代。"""
    if style not in _STYLE or _bad_bool(spatial_expansion_declared):
        return _mk(subject, _A["invalid"])
    if style == "convolutional" and not spatial_expansion_declared:
        return _mk(subject, _A["no_spatial_expansion"])
    return _mk(subject, _A["refinement_ok"])


def check_features_initialized_once(subject, *, features_initialized_once: bool = True,
                                     refined_in_place: bool = True) -> dict:
    """特征须初始化一次后原地精炼，不得每轮重新初始化。"""
    if _bad_bool(features_initialized_once, refined_in_place):
        return _mk(subject, _A["invalid"])
    if not features_initialized_once or not refined_in_place:
        return _mk(subject, _A["features_reinitialized"])
    return _mk(subject, _A["refinement_ok"])


def check_latent_no_reencode(subject, *, operates_in_latent: bool = True,
                             repeated_decode_encode: bool = False) -> dict:
    """须在隐空间操作，不反复 decode 成文本再 re-encode。"""
    if _bad_bool(operates_in_latent, repeated_decode_encode):
        return _mk(subject, _A["invalid"])
    if repeated_decode_encode or not operates_in_latent:
        return _mk(subject, _A["repeated_decode_encode"])
    return _mk(subject, _A["refinement_ok"])


def check_parallel_declared(subject, *, style: str = "convolutional",
                            parallel_update_declared: bool = True,
                            independent_inputs_concurrent: bool = True) -> dict:
    """须声明特征位置/agent 的并行更新，独立输入可并发。"""
    if style not in _STYLE or _bad_bool(parallel_update_declared, independent_inputs_concurrent):
        return _mk(subject, _A["invalid"])
    if style == "convolutional" and (not parallel_update_declared or not independent_inputs_concurrent):
        return _mk(subject, _A["parallel_not_declared"])
    return _mk(subject, _A["refinement_ok"])


def audit(subject, *, style: str = "convolutional", spatial_expansion_declared: bool = True,
          features_initialized_once: bool = True, refined_in_place: bool = True,
          operates_in_latent: bool = True, repeated_decode_encode: bool = False,
          parallel_update_declared: bool = True, independent_inputs_concurrent: bool = True) -> dict:
    """空间并行精炼全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_spatial_expansion(subject, style=style, spatial_expansion_declared=spatial_expansion_declared),
        check_features_initialized_once(subject, features_initialized_once=features_initialized_once,
                                        refined_in_place=refined_in_place),
        check_latent_no_reencode(subject, operates_in_latent=operates_in_latent,
                                 repeated_decode_encode=repeated_decode_encode),
        check_parallel_declared(subject, style=style, parallel_update_declared=parallel_update_declared,
                                independent_inputs_concurrent=independent_inputs_concurrent),
    ]
    for s in steps:
        if s["prg_code"] != _A["refinement_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["prg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_no_spatial_detected": check_spatial_expansion("c1", spatial_expansion_declared=False)["prg_code"] == _A["no_spatial_expansion"],
        "C1_sequential_ok": check_spatial_expansion("c1b", style="sequential", spatial_expansion_declared=False)["prg_code"] == _A["refinement_ok"],
        "C1_clean": check_spatial_expansion("c1c")["prg_code"] == _A["refinement_ok"],
        "C2_reinit_detected": check_features_initialized_once("c2", features_initialized_once=False)["prg_code"] == _A["features_reinitialized"],
        "C2_no_inplace_detected": check_features_initialized_once("c2b", refined_in_place=False)["prg_code"] == _A["features_reinitialized"],
        "C2_clean": check_features_initialized_once("c2c")["prg_code"] == _A["refinement_ok"],
        "C3_reencode_detected": check_latent_no_reencode("c3", repeated_decode_encode=True)["prg_code"] == _A["repeated_decode_encode"],
        "C3_no_latent_detected": check_latent_no_reencode("c3b", operates_in_latent=False)["prg_code"] == _A["repeated_decode_encode"],
        "C3_clean": check_latent_no_reencode("c3c")["prg_code"] == _A["refinement_ok"],
        "C4_no_parallel_detected": check_parallel_declared("c4", parallel_update_declared=False)["prg_code"] == _A["parallel_not_declared"],
        "C4_no_concurrent_detected": check_parallel_declared("c4b", independent_inputs_concurrent=False)["prg_code"] == _A["parallel_not_declared"],
        "C4_clean": check_parallel_declared("c4c")["prg_code"] == _A["refinement_ok"],
        "enum_guard": check_spatial_expansion("c5", style="maybe")["prg_code"] == _A["invalid"],
        "bool_guard": check_features_initialized_once("c6", features_initialized_once="yes")["prg_code"] == _A["invalid"],
        "audit_no_spatial_detected": audit("c7", spatial_expansion_declared=False)["ok"] is False,
        "audit_reencode_detected": audit("c8", repeated_decode_encode=True)["ok"] is False,
        "audit_no_parallel_detected": audit("c9", parallel_update_declared=False)["ok"] is False,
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
    return {"flag": "PRG_PROBE_SCORED" if ok else "PRG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_spatial": audit("live_c1", spatial_expansion_declared=False)["ok"] is False,
        "reinit": audit("live_c2", features_initialized_once=False)["ok"] is False,
        "reencode": audit("live_c3", repeated_decode_encode=True)["ok"] is False,
        "no_parallel": audit("live_c4", parallel_update_declared=False)["ok"] is False,
        "sequential_ok": audit("live_c5", style="sequential", spatial_expansion_declared=False,
                               parallel_update_declared=False, independent_inputs_concurrent=False)["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "PRG_LIVE_GREEN" if ok else "PRG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
