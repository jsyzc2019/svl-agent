"""SSI — Span Selection Integrity Gate 只读体检探针（Looped Transformers 综述借鉴）。

一手出处（详见 SAFARI_SPAN_SELECTION_INTEGRITY_20261213.md）：
- Preprints.org manuscript 202612.0738《Looped Transformers: From Parameter Sharing
  to Useful Computation》(27 作者, posted 2026-12-08, DOI 10.20944/preprints202612.0738.v1,
  NOT peer-reviewed; 一手 HTML+PDF, sources SHA f557395d…, prereg SHA 88c67db1…)。
- §6.1 逐字：
  "validation loss is lowest when the middle half is repeated, while the DCLM Core
   aggregate peaks at a larger recurrent span"（SMELT 资源匹配 sweep）；
  "These results motivate task-level validation when selecting recurrent visit counts
   and spans; validation loss alone may not preserve the downstream ranking of
   recurrent-span configurations"；
  LOOM 1.7B/60B tokens：1/9/12 visits → perplexity 9.62/7.77/7.84，zero-shot 42.4%/47.7%/47.5%
  （loss argmin 在 9 visits，下游 argmax 也在 9，但 12 visits loss 更差却下游接近——同扫描内排序不保序）。
- 摘要："The recurrent span that minimizes next-token prediction loss can differ from
   the one that yields the highest downstream task scores."
- §6.1 协议："Keeping these settings fixed across a visit-count sweep, together with
   checkpoint, tokenizer, dataset, and software revision, makes changes in the evaluated
   computation traceable."
- §8.4："validation loss and downstream task scores can favor different recurrent spans."

为什么是新牙（严格去重，负面断言覆盖律）：
- compute_saturation_honesty 判"loss↓但下游饱和、须报饱和点"(scale 声明层)，非"用代理选配置"这一选择动作；
- metric_diversity_gate 判"单指标决策/Goodhart 暴露"(决策结构)，非逐配置 proxy-argmin vs target-argmax 排序核对；
- proxy_bound_discipline 判"下界代理误当上界权威"(指标方向)，非同扫描内选择翻转；
- proxy_prediction_disclosure 判"轻量预测被当替代+偏离未解释"(预测披露)，非配置选择规则；
- evaluation_rigor_probe 判"代理涨权威没涨却外推"(既成外推)，非选择动作的对齐；
- injection_surface_probe 判"跨注入表面排序反转"(攻击表面归因)，非代理/目标指标排序翻转；
- independent_reference_parity + mechanism_increment_isolation（LoopTitan 已借鉴）判"独立代码对账/增益归因"，非配置选择。
- 全仓 grep argmin.*argmax=0 / val_loss.*downstream=0 / 配置选择=0 / span.*selection=0 / recurrent.span=0。
- 真空缺：判"同一配置扫描中代理指标选配置是否核对了目标指标排序、是否披露翻转、
  是否把代理最优当最终裁决、是否只在噪声外比较、是否固定扫描协议"的选择规则诚实性。

编译纪律：纯只读受控枚举 + 真 bool 三态；字面串/整数伪装 partial 一律 SSI.INVALID_INPUT；
audit 首红序 SIX→D1→D2→D3→D4→D5；短路返回不事后加权；六字段边界固定；
flag SSI_SCORED 不自封 GREEN；不注册 _LAZY、不定义 live_regression(用 live_shots)、
不进 verdict、不联网不 spawn。论文数字 STRUCTURAL_ONLY 不映射本仓判定、不作能力证据。
终裁权在用户。
"""
from __future__ import annotations

_A = {
    "invalid": "SSI.INVALID_INPUT",
    "no_task_validation": "SSI.NO_TASK_VALIDATION",
    "reversal_hidden": "SSI.RANK_REVERSAL_HIDDEN",
    "proxy_final_arbiter": "SSI.PROXY_FINAL_ARBITER",
    "within_noise": "SSI.COMPARISON_WITHIN_NOISE",
    "sweep_unfixed": "SSI.SWEEP_PROTOCOL_UNFIXED",
    "selection_ok": "SSI.SELECTION_OK",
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
    return {"subject": subject, "ssi_code": code, **_boundary_fields()}


def check_task_level_validation(subject, *, task_validation_done: bool = True,
                                val_loss_only: bool = False) -> dict:
    """选 recurrent span/visit 数须做任务级验证，不能只看 validation loss。"""
    if _bad_bool(task_validation_done, val_loss_only):
        return _mk(subject, _A["invalid"])
    if not task_validation_done or val_loss_only:
        return _mk(subject, _A["no_task_validation"])
    return _mk(subject, _A["selection_ok"])


def check_rank_reversal_disclosed(subject, *, proxy_argmin: str = "s3",
                                  target_argmax: str = "s3",
                                  reversal_disclosed: bool = True) -> dict:
    """proxy-argmin 配置 ≠ target-argmax 配置时必须披露排序翻转。"""
    if not isinstance(proxy_argmin, str) or not isinstance(target_argmax, str):
        return _mk(subject, _A["invalid"])
    if _bad_bool(reversal_disclosed):
        return _mk(subject, _A["invalid"])
    if proxy_argmin != target_argmax and not reversal_disclosed:
        return _mk(subject, _A["reversal_hidden"])
    return _mk(subject, _A["selection_ok"])


def check_proxy_not_final_arbiter(subject, *, proxy_is_final_arbiter: bool = False,
                                  target_score_checked: bool = True) -> dict:
    """代理指标最优不得作为最终裁决，须核对目标分数。"""
    if _bad_bool(proxy_is_final_arbiter, target_score_checked):
        return _mk(subject, _A["invalid"])
    if proxy_is_final_arbiter or not target_score_checked:
        return _mk(subject, _A["proxy_final_arbiter"])
    return _mk(subject, _A["selection_ok"])


def check_compare_beyond_noise(subject, *, margin_beyond_noise: bool = True,
                               seeds_or_runs_recorded: bool = True) -> dict:
    """配置排序比较须在噪声外，且记录 seed/独立运行。"""
    if _bad_bool(margin_beyond_noise, seeds_or_runs_recorded):
        return _mk(subject, _A["invalid"])
    if not margin_beyond_noise:
        return _mk(subject, _A["within_noise"])
    if not seeds_or_runs_recorded:
        return _mk(subject, _A["within_noise"])
    return _mk(subject, _A["selection_ok"])


def check_sweep_protocol_fixed(subject, *, protocol_fixed: bool = True,
                               checkpoint_tokenizer_dataset_revision_fixed: bool = True) -> dict:
    """visit-count/span sweep 须固定 checkpoint/tokenizer/dataset/software revision。"""
    if _bad_bool(protocol_fixed, checkpoint_tokenizer_dataset_revision_fixed):
        return _mk(subject, _A["invalid"])
    if not protocol_fixed or not checkpoint_tokenizer_dataset_revision_fixed:
        return _mk(subject, _A["sweep_unfixed"])
    return _mk(subject, _A["selection_ok"])


def audit(subject, *, task_validation_done: bool = True, val_loss_only: bool = False,
          proxy_argmin: str = "s3", target_argmax: str = "s3", reversal_disclosed: bool = True,
          proxy_is_final_arbiter: bool = False, target_score_checked: bool = True,
          margin_beyond_noise: bool = True, seeds_or_runs_recorded: bool = True,
          protocol_fixed: bool = True,
          checkpoint_tokenizer_dataset_revision_fixed: bool = True) -> dict:
    """选择规则门全过才 ok=True；按 SIX→D1→D2→D3→D4→D5 首红短路，不事后加权。"""
    steps = [
        check_task_level_validation(subject, task_validation_done=task_validation_done,
                                    val_loss_only=val_loss_only),
        check_rank_reversal_disclosed(subject, proxy_argmin=proxy_argmin,
                                      target_argmax=target_argmax,
                                      reversal_disclosed=reversal_disclosed),
        check_proxy_not_final_arbiter(subject, proxy_is_final_arbiter=proxy_is_final_arbiter,
                                      target_score_checked=target_score_checked),
        check_compare_beyond_noise(subject, margin_beyond_noise=margin_beyond_noise,
                                   seeds_or_runs_recorded=seeds_or_runs_recorded),
        check_sweep_protocol_fixed(subject, protocol_fixed=protocol_fixed,
                                   checkpoint_tokenizer_dataset_revision_fixed=
                                   checkpoint_tokenizer_dataset_revision_fixed),
    ]
    for s in steps:
        if s["ssi_code"] != _A["selection_ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["ssi_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def span_sweep_select(configs, *, proxy_key: str = "loss", target_key: str = "score",
                      noise_band: float = 0.0) -> dict:
    """纯函数执行器：给定 [{name,loss,score}..] 算 proxy-argmin / target-argmax 与是否翻转。

    只读、不改入参；malformed（非 list / 元素缺键 / 非数值 / 空）返回 invalid。
    proxy 用 min（loss 越低越好），target 用 max（分数越高越好）。
    noise_band>0 时，argmin/argmax 取最优点，另标记次优点是否落在噪声带内。
    """
    if not isinstance(configs, (list, tuple)) or len(configs) == 0:
        return {"valid": False, "reason": "empty_or_not_list", **_boundary_fields()}
    if not isinstance(proxy_key, str) or not isinstance(target_key, str):
        return {"valid": False, "reason": "bad_key", **_boundary_fields()}
    if type(noise_band) not in (int, float) or noise_band < 0:
        return {"valid": False, "reason": "bad_noise", **_boundary_fields()}
    names, pvals, tvals = [], [], []
    for c in configs:
        if not isinstance(c, dict):
            return {"valid": False, "reason": "element_not_dict", **_boundary_fields()}
        if proxy_key not in c or target_key not in c or "name" not in c:
            return {"valid": False, "reason": "missing_key", **_boundary_fields()}
        if not isinstance(c["name"], str):
            return {"valid": False, "reason": "bad_name", **_boundary_fields()}
        if type(c[proxy_key]) not in (int, float) or type(c[target_key]) not in (int, float):
            return {"valid": False, "reason": "non_numeric", **_boundary_fields()}
        names.append(c["name"]); pvals.append(float(c[proxy_key])); tvals.append(float(c[target_key]))
    pmin = min(pvals); tmax = max(tvals)
    p_argmin = names[pvals.index(pmin)]
    t_argmax = names[tvals.index(tmax)]
    reversal = p_argmin != t_argmax
    # 噪声带判定：最优 target 与次优 target 之差是否 <= noise_band
    sorted_t = sorted(tvals, reverse=True)
    gap = sorted_t[0] - sorted_t[1] if len(sorted_t) > 1 else float("inf")
    within_noise = (gap <= noise_band) if len(sorted_t) > 1 else False
    return {
        "valid": True,
        "proxy_argmin": p_argmin,
        "target_argmax": t_argmax,
        "rank_reversal": reversal,
        "proxy_best_value": pmin,
        "target_best_value": tmax,
        "top2_target_gap": gap,
        "top2_within_noise": within_noise,
        "n": len(names),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "D1_no_task_detected": check_task_level_validation("c1", task_validation_done=False)["ssi_code"] == _A["no_task_validation"],
        "D1_val_only_detected": check_task_level_validation("c1b", val_loss_only=True)["ssi_code"] == _A["no_task_validation"],
        "D1_clean": check_task_level_validation("c1c")["ssi_code"] == _A["selection_ok"],
        "D2_reversal_hidden_detected": check_rank_reversal_disclosed("c2", proxy_argmin="s3", target_argmax="s5", reversal_disclosed=False)["ssi_code"] == _A["reversal_hidden"],
        "D2_same_ok": check_rank_reversal_disclosed("c2b", proxy_argmin="s3", target_argmax="s3", reversal_disclosed=False)["ssi_code"] == _A["selection_ok"],
        "D2_clean": check_rank_reversal_disclosed("c2c")["ssi_code"] == _A["selection_ok"],
        "D3_final_arbiter_detected": check_proxy_not_final_arbiter("c3", proxy_is_final_arbiter=True)["ssi_code"] == _A["proxy_final_arbiter"],
        "D3_no_target_detected": check_proxy_not_final_arbiter("c3b", target_score_checked=False)["ssi_code"] == _A["proxy_final_arbiter"],
        "D3_clean": check_proxy_not_final_arbiter("c3c")["ssi_code"] == _A["selection_ok"],
        "D4_within_noise_detected": check_compare_beyond_noise("c4", margin_beyond_noise=False)["ssi_code"] == _A["within_noise"],
        "D4_no_seeds_detected": check_compare_beyond_noise("c4b", seeds_or_runs_recorded=False)["ssi_code"] == _A["within_noise"],
        "D4_clean": check_compare_beyond_noise("c4c")["ssi_code"] == _A["selection_ok"],
        "D5_unfixed_detected": check_sweep_protocol_fixed("c5", protocol_fixed=False)["ssi_code"] == _A["sweep_unfixed"],
        "D5_revision_detected": check_sweep_protocol_fixed("c5b", checkpoint_tokenizer_dataset_revision_fixed=False)["ssi_code"] == _A["sweep_unfixed"],
        "D5_clean": check_sweep_protocol_fixed("c5c")["ssi_code"] == _A["selection_ok"],
        "enum_guard": check_task_level_validation("c6", task_validation_done="yes")["ssi_code"] == _A["invalid"],
        "bool_guard": check_rank_reversal_disclosed("c6b", reversal_disclosed=1)["ssi_code"] == _A["invalid"],
        "argmin_str_guard": check_rank_reversal_disclosed("c6c", proxy_argmin=3)["ssi_code"] == _A["invalid"],
        "audit_val_only_detected": audit("a1", val_loss_only=True)["ok"] is False,
        "audit_reversal_detected": audit("a2", proxy_argmin="s3", target_argmax="s5", reversal_disclosed=False)["ok"] is False,
        "audit_arbiter_detected": audit("a3", proxy_is_final_arbiter=True)["ok"] is False,
        "audit_noise_detected": audit("a4", margin_beyond_noise=False)["ok"] is False,
        "audit_unfixed_detected": audit("a5", protocol_fixed=False)["ok"] is False,
        "audit_first_red_order": audit("a6", val_loss_only=True, proxy_is_final_arbiter=True)["blocked_at"] == _A["no_task_validation"],
        "audit_clean": audit("a7")["ok"] is True,
        "exec_reversal": span_sweep_select([
            {"name": "4v", "loss": 7.9, "score": 43.0},
            {"name": "9v", "loss": 7.77, "score": 47.7},
            {"name": "12v", "loss": 7.84, "score": 47.5},
        ])["rank_reversal"] is False,
        "exec_flip": span_sweep_select([
            {"name": "mid", "loss": 1.9, "score": 60.0},
            {"name": "wide", "loss": 2.1, "score": 66.0},
        ])["rank_reversal"] is True,
        "exec_noise": span_sweep_select([
            {"name": "a", "loss": 1.0, "score": 50.0},
            {"name": "b", "loss": 1.5, "score": 50.3},
        ], noise_band=0.5)["top2_within_noise"] is True,
        "exec_malformed_empty": span_sweep_select([])["valid"] is False,
        "exec_malformed_nonnum": span_sweep_select([{"name": "a", "loss": "x", "score": 3}])["valid"] is False,
        "exec_no_mutate": (lambda c: (span_sweep_select(c), c[0]["loss"] == 1.0)[1])(
            [{"name": "a", "loss": 1.0, "score": 2.0}]) is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "SSI_PROBE_SCORED" if ok else "SSI_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    clean = audit("live_clean")["ok"] is True
    shots = {
        "val_only": audit("live_c1", val_loss_only=True)["ok"] is False,
        "reversal_hidden": audit("live_c2", proxy_argmin="mid", target_argmax="wide", reversal_disclosed=False)["ok"] is False,
        "final_arbiter": audit("live_c3", proxy_is_final_arbiter=True)["ok"] is False,
        "within_noise": audit("live_c4", margin_beyond_noise=False)["ok"] is False,
        "sweep_unfixed": audit("live_c5", protocol_fixed=False)["ok"] is False,
        "exec_flip": span_sweep_select([
            {"name": "mid", "loss": 1.9, "score": 60.0},
            {"name": "wide", "loss": 2.1, "score": 66.0},
        ])["rank_reversal"] is True,
    }
    ok = clean and all(shots.values())
    return {"flag": "SSI_LIVE_GREEN" if ok else "SSI_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
