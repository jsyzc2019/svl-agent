""" recurrence contraction guard — 图消息扰动收缩纪律只读体检探针（ConvRSI 借鉴）。

一手出处（详见 CONVRSI_PARALLEL_RSI_DEEP_READ_20261205.md）：
- arXiv:2611.20891 ConvRSI §4.3 Stability：'For a fixed graph on the active agents,
  S is similar to the row-stochastic matrix D~^-1 A~, so its spectral radius is one.
  A directed graph can yield ‖S‖_2>1'；两轨迹满足
  ‖ΔM^(r)‖_F ≤ κ‖ΔM^(r-1)‖_F, κ=L_LN·L_σ·‖S‖_2·‖W_g‖_2·L_C·L_Q；
  'Graph-message perturbations contract when κ<1'；执行状态
  ‖ΔV^(r)‖≤a‖ΔM^(r)‖_F+b‖ΔV^(r-1)‖，'max(κ,b)<1 is sufficient for both state
  perturbations to vanish over successive rounds'。

为什么是新牙（严格去重）：
- memory_native_evolution_probe(MemT-1.0) 的 contraction_bound_declared 判【单 agent
  记忆状态递归】累积不发散(GDN-2 d̄<0.866)；本探针判【多 agent 图消息在协作拓扑上】
  的扰动收缩 κ<1、有向图 ‖S‖_2>1 风险标注、max(κ,b)<1 保障执行状态消失——对象与
  判据不同(图消息 vs 记忆状态)，拦截面不同；其余 kappa 命中是 Cohen kappa 评估者
  一致性(无关)。
- 只判声明自洽，不承诺真有收缩/稳定性在跑（存在≠有效性 KB-RSI07）；具体阈值/常数
  是范畴外知识不映射判定。

纪律：纯只读；受控枚举 style + 真 bool，字面串/整数伪装一律 RCG.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag RCG_SCORED 不自封
GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_STYLE = frozenset({"undirected", "directed", "unspecified"})

_A = {
    "invalid": "RCG.INVALID_INPUT",
    "contraction_undeclared": "RCG.CONTRACTION_UNDECLARED",
    "directed_spectral_risk": "RCG.DIRECTED_SPECTRAL_RISK",
    "state_perturbation_unbounded": "RCG.STATE_PERTURBATION_UNBOUNDED",
    "no_round_recurrence": "RCG.NO_ROUND_RECURRENCE",
    "contraction_ok": "RCG.CONTRACTION_OK",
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
    return {"subject": subject, "rcg_code": code, **_boundary_fields()}


def check_contraction_condition(subject, *, contraction_declared: bool = True,
                                contraction_below_one: bool = True) -> dict:
    """须声明图消息扰动收缩条件且 κ<1，否则扰动随轮次放大。"""
    if _bad_bool(contraction_declared, contraction_below_one):
        return _mk(subject, _A["invalid"])
    if not contraction_declared or not contraction_below_one:
        return _mk(subject, _A["contraction_undeclared"])
    return _mk(subject, _A["contraction_ok"])


def check_directed_spectral_risk(subject, *, style: str = "undirected",
                                 spectral_radius_acknowledged: bool = True,
                                 directed_norm_risk_flagged: bool = True) -> dict:
    """无向图谱半径1；有向图 ‖S‖_2>1 是风险点须显式标注。"""
    if style not in _STYLE or _bad_bool(spectral_radius_acknowledged, directed_norm_risk_flagged):
        return _mk(subject, _A["invalid"])
    if style == "directed" and (not spectral_radius_acknowledged or not directed_norm_risk_flagged):
        return _mk(subject, _A["directed_spectral_risk"])
    return _mk(subject, _A["contraction_ok"])


def check_state_perturbation(subject, *, state_bounded: bool = True,
                             max_kappa_b_below_one: bool = True) -> dict:
    """执行状态扰动须有界，且 max(κ,b)<1 保障随轮次消失。"""
    if _bad_bool(state_bounded, max_kappa_b_below_one):
        return _mk(subject, _A["invalid"])
    if not state_bounded or not max_kappa_b_below_one:
        return _mk(subject, _A["state_perturbation_unbounded"])
    return _mk(subject, _A["contraction_ok"])


def check_round_recurrence(subject, *, round_recurrence_explicit: bool = True,
                           previous_round_message_reused: bool = True) -> dict:
    """须显式轮次递推 M^(r)=G(C(Z_static,Q(M^(r-1))))，复用上一轮消息。"""
    if _bad_bool(round_recurrence_explicit, previous_round_message_reused):
        return _mk(subject, _A["invalid"])
    if not round_recurrence_explicit or not previous_round_message_reused:
        return _mk(subject, _A["no_round_recurrence"])
    return _mk(subject, _A["contraction_ok"])


def audit(subject, *, contraction_declared: bool = True, contraction_below_one: bool = True,
          style: str = "undirected", spectral_radius_acknowledged: bool = True,
          directed_norm_risk_flagged: bool = True, state_bounded: bool = True,
          max_kappa_b_below_one: bool = True, round_recurrence_explicit: bool = True,
          previous_round_message_reused: bool = True) -> dict:
    """图消息收缩全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_contraction_condition(subject, contraction_declared=contraction_declared,
                                    contraction_below_one=contraction_below_one),
        check_directed_spectral_risk(subject, style=style,
                                     spectral_radius_acknowledged=spectral_radius_acknowledged,
                                     directed_norm_risk_flagged=directed_norm_risk_flagged),
        check_state_perturbation(subject, state_bounded=state_bounded,
                                 max_kappa_b_below_one=max_kappa_b_below_one),
        check_round_recurrence(subject, round_recurrence_explicit=round_recurrence_explicit,
                               previous_round_message_reused=previous_round_message_reused),
    ]
    for s in steps:
        if s["rcg_code"] != _A["contraction_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["rcg_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_undeclared_detected": check_contraction_condition("c1", contraction_declared=False)["rcg_code"] == _A["contraction_undeclared"],
        "C1_above_one_detected": check_contraction_condition("c1b", contraction_below_one=False)["rcg_code"] == _A["contraction_undeclared"],
        "C1_clean": check_contraction_condition("c1c")["rcg_code"] == _A["contraction_ok"],
        "C2_directed_risk_detected": check_directed_spectral_risk("c2", style="directed", directed_norm_risk_flagged=False)["rcg_code"] == _A["directed_spectral_risk"],
        "C2_directed_no_spec_detected": check_directed_spectral_risk("c2b", style="directed", spectral_radius_acknowledged=False)["rcg_code"] == _A["directed_spectral_risk"],
        "C2_undirected_ok": check_directed_spectral_risk("c2c", style="undirected", directed_norm_risk_flagged=False)["rcg_code"] == _A["contraction_ok"],
        "C2_clean": check_directed_spectral_risk("c2d")["rcg_code"] == _A["contraction_ok"],
        "C3_unbounded_detected": check_state_perturbation("c3", state_bounded=False)["rcg_code"] == _A["state_perturbation_unbounded"],
        "C3_kappa_b_detected": check_state_perturbation("c3b", max_kappa_b_below_one=False)["rcg_code"] == _A["state_perturbation_unbounded"],
        "C3_clean": check_state_perturbation("c3c")["rcg_code"] == _A["contraction_ok"],
        "C4_no_recurrence_detected": check_round_recurrence("c4", round_recurrence_explicit=False)["rcg_code"] == _A["no_round_recurrence"],
        "C4_no_reuse_detected": check_round_recurrence("c4b", previous_round_message_reused=False)["rcg_code"] == _A["no_round_recurrence"],
        "C4_clean": check_round_recurrence("c4c")["rcg_code"] == _A["contraction_ok"],
        "enum_guard": check_directed_spectral_risk("c5", style="maybe")["rcg_code"] == _A["invalid"],
        "bool_guard": check_contraction_condition("c6", contraction_declared=1)["rcg_code"] == _A["invalid"],
        "audit_undeclared_detected": audit("c7", contraction_declared=False)["ok"] is False,
        "audit_directed_detected": audit("c8", style="directed", directed_norm_risk_flagged=False)["ok"] is False,
        "audit_unbounded_detected": audit("c9", state_bounded=False)["ok"] is False,
        "audit_no_recurrence_detected": audit("c10", round_recurrence_explicit=False)["ok"] is False,
        "audit_directed_ok": audit("c11", style="directed")["ok"] is True,
        "audit_clean": audit("c12")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "RCG_PROBE_SCORED" if ok else "RCG_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "undeclared": audit("live_c1", contraction_declared=False)["ok"] is False,
        "directed_risk": audit("live_c2", style="directed", directed_norm_risk_flagged=False)["ok"] is False,
        "unbounded": audit("live_c3", state_bounded=False)["ok"] is False,
        "no_recurrence": audit("live_c4", round_recurrence_explicit=False)["ok"] is False,
        "directed_ok": audit("live_c5", style="directed")["ok"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "RCG_LIVE_GREEN" if ok else "RCG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
