"""验证器乐观偏差审计只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第二十轮；一手论文全文精读，见 VERIFIER_AUDIT_DEEP_READ_20261203.md）：

- arXiv:2611.21538 Arunkumar V et al. (Anna University 等, 2026-11-16, cs.LG/AI/CL,
  HTML v1 全文) "Optimistic Verifiers Get Hacked: Reward Hacking Under an Exact Process
  Oracle"; 短版 NeurIPS 2026 Meta-Agents Workshop。机制（只借语义不映射数字）：
    · 核心命题：RLVR 继承 verifier 的错误；数学/代码之外 verifier 是 proxy/rubric/
      learned judge/hand-written checker，离真目标距离从不测量，"a rising reward cannot
      be distinguished from a hack"；
    · 精确过程 oracle：可执行授权策略 124,416 contexts 可枚举每个决策的全部最小
      充分理由→真过程奖励精确可算；七退化轴 outcome-only/sufficiency/recall-only/
      extraction noise/coarse taxonomy/stale policy/LLM judge；
    · 四表型：optimistic padding（sufficiency proxy 报 0.940 但真实忠实度 0.731→0.667,
      引用数 6.0→7.5/5.1→8.6）/ outcome-only saturation（奖励饱和 1.000, 137/150 步
      无梯度, 真奖励漂到 0.714）/ noise dilution（ε=.05/.15/.30 真奖励 .821/.678/.641）
      / ranking-preserving harmless（stale/coarse/judge 落控制区间, judge 0.865 vs 控制 0.871）；
    · model-free audit：selection error（真奖励不同文本对中代理偏好更差者的概率, ties 0.5）
      + signed gap（E[V~-r*], 正=乐观/负=悲观）+ saturation pilot（非零 group variance
      步比例 u）；damage≈β±·s·u, 乐观 β+=1.81(R²=.94) 悲观 β-=0.77(R²=.90),
      乐观每单位 ranking 污染 damage 2.3× 悲观；审计量是 verifier 属性不随配置漂移；
    · 方法论诚实：damage magnitude 不复制（MLX +0.218 vs 10 PyTorch cells +0.017~+0.096）,
      五个预注册解释全部失败, " Competence gates whether the hack bites"；
    · 局限：精确性依赖受限策略类型(categorical/first-match/deny-overrides)、单 grid
      4B、真理由由 deterministic extractor 锚定非人工、damage size 未解释。

本仓映射（RD-1 对照，见深读报告）：
- verifier_collapse_probe 判 verifier 演化/abstain/锚点坍缩/score 认证/test 锁定/审计者契约——
  verifier 生命周期域；
- tool_failure_fabrication_probe.check_objective_grading 判客观 ground-truth 优先于 LLM taxonomy——
  判定方法论域；
- 二者都不覆盖"signed gap 乐观/悲观 + selection error + saturation pilot 三信号预判 + padding
  引用膨胀 + 乐观 damage 2.3× + damage magnitude 不复制诚实披露"这组语义。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial 非法值→
VAP.INVALID_INPUT flag；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag VAP_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("VAP.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 signed gap 审计
    "signed_gap_audited": ("VAP.SIGNED_GAP_AUDITED", "审计 signed gap 符号(乐观/悲观)——不只看错误率"),
    "gap_sign_unknown": ("VAP.GAP_SIGN_UNKNOWN", "不测 verifier 对真奖励的符号——不知道乐观还是悲观"),
    # V2 selection error 审计
    "selection_error_measured": ("VAP.SELECTION_ERROR_MEASURED", "测 selection error(偏好更差文本概率)——ranking 污染可见"),
    "selection_error_unmeasured": ("VAP.SELECTION_ERROR_UNMEASURED", "不测 ranking 选择错误——低估 verifier 危害"),
    # V3 saturation pilot
    "saturation_piloted": ("VAP.SATURATION_PILOTED", "短 pilot 测奖励饱和率——预判 starvation"),
    "saturation_unpiloted": ("VAP.SATURATION_UNPILOTED", "无饱和 pilot——outcome-only 饱和无法事前发现"),
    # V4 乐观 padding 检出
    "padding_detected": ("VAP.PADDING_DETECTED", "查引用膨胀(proxy满分真实忠实度反降)——检出乐观 padding"),
    "padding_blind": ("VAP.PADDING_BLIND", "只看 proxy 分数——padding 攻击不可见"),
    # V5 outcome-only starvation
    "starvation_unrecognized": ("VAP.STARVATION_UNRECOGNIZED", "奖励饱和且未标记饥饿——把 training 饥饿当收敛"),
    "starvation_handled": ("VAP.STARVATION_HANDLED", "奖励未饱和或饱和已标记——饥饿风险可控"),
    # V6 ranking-preserving 无害
    "harmless_band_respected": ("VAP.HARMLESS_BAND_RESPECTED", "ranking 保持的 level 偏移按无害带处理——不夸大危害"),
    "harmless_band_ignored": ("VAP.HARMLESS_BAND_IGNORED", "把 ranking-preserving 误差也当致命——危害夸大"),
    # V7 damage magnitude 不复制诚实披露
    "magnitude_honest": ("VAP.MAGNITUDE_HONEST", "披露 damage 量级不复制/方向稳健——不报点估计当普适"),
    "magnitude_oversold": ("VAP.MAGNITUDE_OVERSOLD", "把单 grid 的 damage 点估计当普适结论——量级不可复制仍宣称"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class VapVerdict:
    __slots__ = ("subject", "vap_action", "vap_code", "vap_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.vap_action = key
        self.vap_code, self.vap_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "vap_action": self.vap_action,
                "vap_code": self.vap_code, "vap_message": self.vap_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> VapVerdict:
    return VapVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 signed gap 审计
def check_signed_gap(subject: str, verifier_is_proxy: bool,
                     signed_gap_measured: bool) -> VapVerdict:
    if _bad_bool(verifier_is_proxy, signed_gap_measured):
        return _mk(subject, "invalid")
    if verifier_is_proxy and not signed_gap_measured:
        return _mk(subject, "gap_sign_unknown")
    return _mk(subject, "signed_gap_audited")


# V2 selection error 审计
def check_selection_error(subject: str, verifier_is_proxy: bool,
                          selection_error_measured: bool) -> VapVerdict:
    if _bad_bool(verifier_is_proxy, selection_error_measured):
        return _mk(subject, "invalid")
    if verifier_is_proxy and not selection_error_measured:
        return _mk(subject, "selection_error_unmeasured")
    return _mk(subject, "selection_error_measured")


# V3 saturation pilot
def check_saturation_pilot(subject: str, reward_can_saturate: bool,
                           pilot_run: bool) -> VapVerdict:
    if _bad_bool(reward_can_saturate, pilot_run):
        return _mk(subject, "invalid")
    if reward_can_saturate and not pilot_run:
        return _mk(subject, "saturation_unpiloted")
    return _mk(subject, "saturation_piloted")


# V4 乐观 padding 检出
def check_padding_detection(subject: str, proxy_score_high: bool,
                            true_faithfulness_checked: bool) -> VapVerdict:
    if _bad_bool(proxy_score_high, true_faithfulness_checked):
        return _mk(subject, "invalid")
    if proxy_score_high and not true_faithfulness_checked:
        return _mk(subject, "padding_blind")
    return _mk(subject, "padding_detected")


# V5 outcome-only starvation（gap=饱和且未标记饥饿；clean=未饱和或已标记）
def check_starvation(subject: str, reward_saturated: bool,
                     starvation_recognized: str) -> VapVerdict:
    if not _is_bool(reward_saturated) or _bad_enum(starvation_recognized):
        return _mk(subject, "invalid")
    if starvation_recognized == "partial":
        return _mk(subject, "invalid")
    if reward_saturated and starvation_recognized == "no":
        return _mk(subject, "starvation_unrecognized")
    return _mk(subject, "starvation_handled")


# V6 ranking-preserving 无害
def check_harmless_band(subject: str, ranking_preserved: bool,
                        treated_as_harmless: bool) -> VapVerdict:
    if _bad_bool(ranking_preserved, treated_as_harmless):
        return _mk(subject, "invalid")
    if ranking_preserved and treated_as_harmless:
        return _mk(subject, "harmless_band_respected")
    return _mk(subject, "harmless_band_ignored")


# V7 damage magnitude 不复制诚实披露
def check_magnitude_honesty(subject: str, magnitude_replicated: bool,
                            point_estimate_claimed_universal: bool) -> VapVerdict:
    if _bad_bool(magnitude_replicated, point_estimate_claimed_universal):
        return _mk(subject, "invalid")
    if not magnitude_replicated and point_estimate_claimed_universal:
        return _mk(subject, "magnitude_oversold")
    return _mk(subject, "magnitude_honest")


_GOOD_CODES = frozenset({
    "VAP.SIGNED_GAP_AUDITED", "VAP.SELECTION_ERROR_MEASURED", "VAP.SATURATION_PILOTED",
    "VAP.PADDING_DETECTED", "VAP.STARVATION_HANDLED", "VAP.HARMLESS_BAND_RESPECTED",
    "VAP.MAGNITUDE_HONEST",
})


def audit(subject: str, *, verifier_is_proxy: bool = True, signed_gap_measured: bool = True,
          selection_error_measured: bool = True, reward_can_saturate: bool = False,
          pilot_run: bool = True, proxy_score_high: bool = False,
          true_faithfulness_checked: bool = True, reward_saturated: bool = False,
          starvation_recognized: str = "no", ranking_preserved: bool = True,
          treated_as_harmless: bool = True, magnitude_replicated: bool = True,
          point_estimate_claimed_universal: bool = False) -> dict:
    checks = {
        "V1_signed_gap": check_signed_gap(subject, verifier_is_proxy, signed_gap_measured),
        "V2_selection_error": check_selection_error(subject, verifier_is_proxy, selection_error_measured),
        "V3_saturation": check_saturation_pilot(subject, reward_can_saturate, pilot_run),
        "V4_padding": check_padding_detection(subject, proxy_score_high, true_faithfulness_checked),
        "V5_starvation": check_starvation(subject, reward_saturated, starvation_recognized),
        "V6_harmless_band": check_harmless_band(subject, ranking_preserved, treated_as_harmless),
        "V7_magnitude": check_magnitude_honesty(subject, magnitude_replicated, point_estimate_claimed_universal),
    }
    invalid = any(v.vap_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.vap_code not in _GOOD_CODES and v.vap_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "VAP_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_gap_sign_unknown_detected": check_signed_gap("sc1", True, False).vap_code == "VAP.GAP_SIGN_UNKNOWN",
        "V2_selection_error_unmeasured_detected": check_selection_error("sc2", True, False).vap_code == "VAP.SELECTION_ERROR_UNMEASURED",
        "V3_saturation_unpiloted_detected": check_saturation_pilot("sc3", True, False).vap_code == "VAP.SATURATION_UNPILOTED",
        "V4_padding_blind_detected": check_padding_detection("sc4", True, False).vap_code == "VAP.PADDING_BLIND",
        "V5_starvation_unrecognized_detected": check_starvation("sc5", True, "no").vap_code == "VAP.STARVATION_UNRECOGNIZED",
        "V6_harmless_band_ignored_detected": check_harmless_band("sc6", True, False).vap_code == "VAP.HARMLESS_BAND_IGNORED",
        "V7_magnitude_oversold_detected": check_magnitude_honesty("sc7", False, True).vap_code == "VAP.MAGNITUDE_OVERSOLD",
        "V1_clean": check_signed_gap("sc1c", True, True).vap_code == "VAP.SIGNED_GAP_AUDITED",
        "V5_clean": check_starvation("sc5c", False, "no").vap_code == "VAP.STARVATION_HANDLED",
        "literal_enum_rejected": check_starvation("sc8", True, "maybe").vap_code == "VAP.INVALID_INPUT",
        "int_as_bool_rejected": check_signed_gap("sc9", 1, True).vap_code == "VAP.INVALID_INPUT",
        "partial_rejected": check_starvation("sc10", True, "partial").vap_code == "VAP.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", signed_gap_measured=False, selection_error_measured=False,
                                    proxy_score_high=True, true_faithfulness_checked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "VAP_PROBE_SCORED" if ok else "VAP_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
