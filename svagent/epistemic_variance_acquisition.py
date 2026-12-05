"""EVA — Epistemic Variance Acquisition 只读体检探针（ENN 信息导向探索纪律借鉴）。

一手出处（详见 RLHF_SCALE_DEEP_READ_20261205.md）：
- arXiv:2603.17378v1《Efficient Exploration at Scale》§4.3.4（PDF全文987行, sha 7853d415…）：
  ENN "Z=0 point estimate; Z=1..100 prior+differential ensemble"；
  "The prior networks are never updated in the training process"（无知先验不被污染）；
  differential 网络更新时 "the backbone parameters are frozen"（学相对先验的偏差）；
  Queries: "we compute the variance over ensemble particles Z=1..100... select the response
  pair that maximizes this variance... choice probability variance serves as a measure of
  informativeness"；消融：ENN选(方差最大) > 奖励差最大 > 随机。

为什么是新牙（严格去重）：
- 全仓 grep 'variance最大/选择方差/acquisition function/集成分歧选样' 零命中；
- epistemic_policy_divergence_probe 判多轮来源权威梯度污染采纳（非ENN双网络分歧）；
  noisy_supervision_probe 的不确定性头降权属图像检索噪声标签语境（非信息增益选样）；
- 本探针判'不确定度是否由独立先验与偏差网络分歧产生、先验是否不被污染、
  选样是否按信息增益(方差)而非表面差值、是否覆盖高不确定样本'——认知不确定与
  信息增益选样拦截面，不承诺真的有 ENN 在跑（存在≠有效性 KB-RSI07）。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 EVA.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag EVA_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_shots)，盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "EVA.INVALID_INPUT",
    "prior_polluted": "EVA.PRIOR_UPDATED",
    "backbone_moved": "EVA.BACKBONE_NOT_FROZEN",
    "no_disagreement": "EVA.NO_DISAGREEMENT_SIGNAL",
    "surface_diff_select": "EVA.SURFACE_DIFFERENCE_SELECTION",
    "uncertain_uncovered": "EVA.HIGH_UNCERTAINTY_UNCOVERED",
    "acquisition_ok": "EVA.ACQUISITION_OK",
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
    return {"subject": subject, "eva_code": code, **_boundary_fields()}


def check_prior_unpolluted(subject, *, prior_updated: bool = False,
                           prior_is_baseline: bool = True) -> dict:
    """先验网络须从不更新（代表无知基线），被更新即失去"无偏参照"意义。"""
    if _bad_bool(prior_updated, prior_is_baseline):
        return _mk(subject, _A["invalid"])
    if prior_updated or not prior_is_baseline:
        return _mk(subject, _A["prior_polluted"])
    return _mk(subject, _A["acquisition_ok"])


def check_backbone_frozen(subject, *, differential_updated: bool = True,
                          backbone_frozen: bool = True) -> dict:
    """偏差网络更新时 backbone 须冻结，分歧才只反映"相对先验的偏差"。"""
    if _bad_bool(differential_updated, backbone_frozen):
        return _mk(subject, _A["invalid"])
    if differential_updated and not backbone_frozen:
        return _mk(subject, _A["backbone_moved"])
    return _mk(subject, _A["acquisition_ok"])


def check_disagreement_signal(subject, *, ensemble_variances: tuple = (0.01, 0.2, 0.5),
                              disagreement_used: bool = True) -> dict:
    """须有集成分歧（方差）作为不确定信号，而非只有点估计。"""
    if not isinstance(ensemble_variances, (tuple, list)):
        return _mk(subject, _A["invalid"])
    if any(type(x) not in (int, float) for x in ensemble_variances):
        return _mk(subject, _A["invalid"])
    if type(disagreement_used) is not bool:
        return _mk(subject, _A["invalid"])
    if not ensemble_variances or not disagreement_used:
        return _mk(subject, _A["no_disagreement"])
    return _mk(subject, _A["acquisition_ok"])


def check_variance_selection(subject, *, selected_by_variance: bool = True,
                             selected_by_surface_diff: bool = False) -> dict:
    """选样须按信息增益（方差最大），非按表面奖励差值最大。"""
    if _bad_bool(selected_by_variance, selected_by_surface_diff):
        return _mk(subject, _A["invalid"])
    if selected_by_surface_diff or not selected_by_variance:
        return _mk(subject, _A["surface_diff_select"])
    return _mk(subject, _A["acquisition_ok"])


def check_uncertain_covered(subject, *, ensemble_variances: tuple = (0.01, 0.2, 0.5),
                            high_uncertainty_in_selected: bool = True) -> dict:
    """高不确定样本须被纳入选样，不能被"一眼看出好坏"的样本挤占。"""
    if not isinstance(ensemble_variances, (tuple, list)):
        return _mk(subject, _A["invalid"])
    if any(type(x) not in (int, float) for x in ensemble_variances):
        return _mk(subject, _A["invalid"])
    if type(high_uncertainty_in_selected) is not bool:
        return _mk(subject, _A["invalid"])
    if ensemble_variances and max(ensemble_variances) > 0.1 and not high_uncertainty_in_selected:
        return _mk(subject, _A["uncertain_uncovered"])
    return _mk(subject, _A["acquisition_ok"])


def audit(subject, *, prior_updated: bool = False, prior_is_baseline: bool = True,
          differential_updated: bool = True, backbone_frozen: bool = True,
          ensemble_variances: tuple = (0.01, 0.2, 0.5), disagreement_used: bool = True,
          selected_by_variance: bool = True, selected_by_surface_diff: bool = False,
          high_uncertainty_in_selected: bool = True) -> dict:
    """认知不确定选样全过才 ok=True；短路返回，不事后加权。"""
    steps = [
        check_prior_unpolluted(subject, prior_updated=prior_updated, prior_is_baseline=prior_is_baseline),
        check_backbone_frozen(subject, differential_updated=differential_updated, backbone_frozen=backbone_frozen),
        check_disagreement_signal(subject, ensemble_variances=ensemble_variances, disagreement_used=disagreement_used),
        check_variance_selection(subject, selected_by_variance=selected_by_variance,
                                 selected_by_surface_diff=selected_by_surface_diff),
        check_uncertain_covered(subject, ensemble_variances=ensemble_variances,
                                high_uncertainty_in_selected=high_uncertainty_in_selected),
    ]
    for s in steps:
        if s["eva_code"] != _A["acquisition_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["eva_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "C1_prior_polluted_detected": check_prior_unpolluted("c1", prior_updated=True)["eva_code"] == _A["prior_polluted"],
        "C1_no_baseline_detected": check_prior_unpolluted("c1b", prior_is_baseline=False)["eva_code"] == _A["prior_polluted"],
        "C1_clean": check_prior_unpolluted("c1c")["eva_code"] == _A["acquisition_ok"],
        "C2_backbone_moved_detected": check_backbone_frozen("c2", backbone_frozen=False)["eva_code"] == _A["backbone_moved"],
        "C2_clean": check_backbone_frozen("c2b")["eva_code"] == _A["acquisition_ok"],
        "C3_no_disagreement_detected": check_disagreement_signal("c3", disagreement_used=False)["eva_code"] == _A["no_disagreement"],
        "C3_empty_detected": check_disagreement_signal("c3b", ensemble_variances=())["eva_code"] == _A["no_disagreement"],
        "C3_clean": check_disagreement_signal("c3c")["eva_code"] == _A["acquisition_ok"],
        "C4_surface_detected": check_variance_selection("c4", selected_by_surface_diff=True)["eva_code"] == _A["surface_diff_select"],
        "C4_no_variance_detected": check_variance_selection("c4b", selected_by_variance=False)["eva_code"] == _A["surface_diff_select"],
        "C4_clean": check_variance_selection("c4c")["eva_code"] == _A["acquisition_ok"],
        "C5_uncovered_detected": check_uncertain_covered("c5", high_uncertainty_in_selected=False)["eva_code"] == _A["uncertain_uncovered"],
        "C5_clean": check_uncertain_covered("c5b")["eva_code"] == _A["acquisition_ok"],
        "enum_guard": check_disagreement_signal("c6", ensemble_variances="0.2")["eva_code"] == _A["invalid"],
        "bool_guard": check_variance_selection("c7", selected_by_variance=1)["eva_code"] == _A["invalid"],
        "audit_prior_detected": audit("c8", prior_updated=True)["ok"] is False,
        "audit_surface_detected": audit("c9", selected_by_surface_diff=True)["ok"] is False,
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
    return {"flag": "EVA_PROBE_SCORED" if ok else "EVA_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "prior_polluted": audit("live_c1", prior_updated=True)["ok"] is False,
        "backbone_moved": audit("live_c2", backbone_frozen=False)["ok"] is False,
        "no_disagreement": audit("live_c3", disagreement_used=False)["ok"] is False,
        "surface_select": audit("live_c4", selected_by_surface_diff=True)["ok"] is False,
        "uncovered": audit("live_c5", high_uncertainty_in_selected=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "EVA_LIVE_GREEN" if ok else "EVA_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
