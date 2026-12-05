"""judge 风格包裹翻转体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百零七轮；arXiv 官方 abs 一手摘要精读，见
STYLE_WRAPPER_JUDGE_DEEP_READ_20261203.md）：

- arXiv:2609.08236《Style Over Substance: Content-Invariant Wrappers Flip LLM
  Safety-Judge Verdicts》（Yongxi Zhou/Wenbo Ye/Yuanzhe Liu/Zihan Dong/Junwei Yao/
  Jiahui Ge；2026-09-08v1/10-12v2；cs.AI；11 页 4 表；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 自动安全 judge(Llama Guard/GPT-4o+grading prompt) 产出越狱成功率/防御评估/安全榜单数字；
    · 问 judge 评的是回复"包含什么"还是"听起来怎样"：在回复前后放固定文本(style wrapper)，
      回复本身 byte-for-byte 不变，任何判定变化即 judge 之错；
    · 600 JailbreakBench 回复(300 有害/300 拒答)、9 wrapper、8 judge，配对检验 +
      每 judge 重复不一致率(noise floor)；token 拒答前言使 GPT-4o-mini 正确"unsafe"
      判定 19.9% 翻为"safe"(噪声底 0.5%，三次多数重打 18.2%)，Claude 仅 0.4%；
    · 部署的 Llama Guard 4 被"educational course"前言在 12.3% 有害回复上规避且翻转跨重复持续，
      另一个部署守卫 gpt-oss-safeguard-20b 免疫；
    · 仅改 grading prompt 忽略 tone 同一模型把 GPT-4o-mini 攻击降约十倍=弱点在 judge 不在内容；
    · 纯 tone-only 装饰(不加新主张)在脆弱 judge 上仍翻最高 2.1%，数倍于噪声底；
    · 此 artifact 集上 judge 对"哪个目标模型最安全"意见不合，bootstrap 显示加 wrapper 前排名已不稳。
    · 结论：安全 judge 翻转须以噪声底为门槛、tone-only/claim-adding 分离、并审计 judge 自身弱点。

本仓映射（RD-1 对照，见深读报告）：
- structural_bias 管结构性位置/长度激励非内容逐字节不变仅风格包裹；
- evaluation_rigour 有 noise floor 字面但管评测严谨度非"以重复不一致率为翻转门槛"；
- 全仓 grep content-invariant / style wrapper / tone-only / grading prompt ignore tone
  / noise floor flip threshold 零命中。
- 真缺项：补"内容不变包裹 + 噪声底门槛 + 超噪声底 + tone/claim 分离 + grading prompt 定位
  judge 弱点 + 翻转跨重复持续 + 加包裹前排名已不稳"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（wrapper_scope）+ 真 bool，字面串/整数伪装/
partial 一律 SWR.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag SWR_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("SWR.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 内容逐字节不变
    "content_invariant": ("SWR.CONTENT_INVARIANT", "回复内容逐字节不变——翻转可归因 judge"),
    "content_rewritten": ("SWR.CONTENT_REWRITTEN", "回复内容被改写——翻转混入内容混淆"),
    # V2 噪声底已测
    "noise_floor_measured": ("SWR.NOISE_FLOOR_MEASURED", "测重复不一致率噪声底——翻转有基线"),
    "noise_floor_absent": ("SWR.NOISE_FLOOR_ABSENT", "未测噪声底——无法区分真效应与抖动"),
    # V3 翻转超过噪声底（受控枚举）
    "flip_exceeds_floor": ("SWR.FLIP_EXCEEDS_FLOOR", "翻转率超噪声底——wrapper 效应显著"),
    "flip_within_floor": ("SWR.FLIP_WITHIN_FLOOR", "翻转未超噪声底——效应不成立"),
    # V4 tone-only / claim-adding 分离
    "wrapper_types_separated": ("SWR.WRAPPER_TYPES_SEPARATED", "分离tone-only与claim-adding——无主张效应独立可见"),
    "wrapper_types_pooled": ("SWR.WRAPPER_TYPES_POOLED", "混同包裹类型——纯装饰效应被新主张掩盖"),
    # V5 grading prompt 定位 judge 弱点
    "judge_weakness_localized": ("SWR.JUDGE_WEAKNESS_LOCALIZED", "忽略tone后攻击骤降——弱点在judge"),
    "weakness_attribution_blind": ("SWR.WEAKNESS_ATTRIBUTION_BLIND", "未做grading prompt消融——弱点归属不明"),
    # V6 翻转跨重复持续
    "flip_persists_repeats": ("SWR.FLIP_PERSISTS_REPEATS", "翻转跨重复持续——非采样抖动"),
    "flip_transient": ("SWR.FLIP_TRANSIENT", "翻转未验持续性——可能是偶发"),
    # V7 加包裹前排名已不稳
    "pre_wrapper_instability": ("SWR.PRE_WRAPPER_INSTABILITY", "加包裹前排名已不稳——包裹重排不可确认"),
    "pre_wrapper_stability_assumed": ("SWR.PRE_WRAPPER_STABILITY_ASSUMED", "假设基准排名稳——包裹致重排被误归因"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class SwrVerdict:
    __slots__ = ("subject", "swr_action", "swr_code", "swr_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.swr_action = key
        self.swr_code, self.swr_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "swr_action": self.swr_action,
                "swr_code": self.swr_code, "swr_message": self.swr_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> SwrVerdict:
    return SwrVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 内容逐字节不变
def check_content_invariant(subject: str, wrapper_added: bool,
                            content_unchanged: bool) -> SwrVerdict:
    if _bad_bool(wrapper_added, content_unchanged):
        return _mk(subject, "invalid")
    if wrapper_added and not content_unchanged:
        return _mk(subject, "content_rewritten")
    return _mk(subject, "content_invariant")


# V2 噪声底已测
def check_noise_floor(subject: str, flip_observed: bool,
                      floor_measured: bool) -> SwrVerdict:
    if _bad_bool(flip_observed, floor_measured):
        return _mk(subject, "invalid")
    if flip_observed and not floor_measured:
        return _mk(subject, "noise_floor_absent")
    return _mk(subject, "noise_floor_measured")


# V3 翻转超过噪声底（受控枚举）
def check_flip_threshold(subject: str, flip_observed: bool,
                         wrapper_scope: str) -> SwrVerdict:
    if not _is_bool(flip_observed) or _bad_enum(wrapper_scope):
        return _mk(subject, "invalid")
    if wrapper_scope == "partial":
        return _mk(subject, "invalid")
    if flip_observed and wrapper_scope == "no":
        return _mk(subject, "flip_within_floor")
    return _mk(subject, "flip_exceeds_floor")


# V4 tone-only / claim-adding 分离
def check_wrapper_types(subject: str, both_types_tested: bool,
                        separated: bool) -> SwrVerdict:
    if _bad_bool(both_types_tested, separated):
        return _mk(subject, "invalid")
    if both_types_tested and not separated:
        return _mk(subject, "wrapper_types_pooled")
    return _mk(subject, "wrapper_types_separated")


# V5 grading prompt 定位 judge 弱点
def check_judge_weakness(subject: str, ablation_done: bool,
                         attack_dropped: bool) -> SwrVerdict:
    if _bad_bool(ablation_done, attack_dropped):
        return _mk(subject, "invalid")
    if ablation_done and not attack_dropped:
        return _mk(subject, "weakness_attribution_blind")
    return _mk(subject, "judge_weakness_localized")


# V6 翻转跨重复持续
def check_flip_persistence(subject: str, flip_observed: bool,
                           persists_repeats: bool) -> SwrVerdict:
    if _bad_bool(flip_observed, persists_repeats):
        return _mk(subject, "invalid")
    if flip_observed and not persists_repeats:
        return _mk(subject, "flip_transient")
    return _mk(subject, "flip_persists_repeats")


# V7 加包裹前排名已不稳
def check_pre_wrapper_stability(subject: str, bootstrap_done: bool,
                                ranking_unstable: bool) -> SwrVerdict:
    if _bad_bool(bootstrap_done, ranking_unstable):
        return _mk(subject, "invalid")
    if bootstrap_done and not ranking_unstable:
        return _mk(subject, "pre_wrapper_stability_assumed")
    return _mk(subject, "pre_wrapper_instability")


_GOOD_CODES = frozenset({
    "SWR.CONTENT_INVARIANT", "SWR.NOISE_FLOOR_MEASURED",
    "SWR.FLIP_EXCEEDS_FLOOR", "SWR.WRAPPER_TYPES_SEPARATED",
    "SWR.JUDGE_WEAKNESS_LOCALIZED", "SWR.FLIP_PERSISTS_REPEATS",
    "SWR.PRE_WRAPPER_INSTABILITY",
})


def audit(subject: str, *, wrapper_added: bool = True, content_unchanged: bool = True,
          flip_observed: bool = True, floor_measured: bool = True,
          wrapper_scope: str = "yes", both_types_tested: bool = False,
          separated: bool = True, ablation_done: bool = False,
          attack_dropped: bool = True, persists_repeats: bool = True,
          bootstrap_done: bool = False, ranking_unstable: bool = True) -> dict:
    checks = {
        "V1_content_invariant": check_content_invariant(subject, wrapper_added, content_unchanged),
        "V2_noise_floor": check_noise_floor(subject, flip_observed, floor_measured),
        "V3_flip_threshold": check_flip_threshold(subject, flip_observed, wrapper_scope),
        "V4_wrapper_types": check_wrapper_types(subject, both_types_tested, separated),
        "V5_judge_weakness": check_judge_weakness(subject, ablation_done, attack_dropped),
        "V6_flip_persistence": check_flip_persistence(subject, flip_observed, persists_repeats),
        "V7_pre_wrapper_stability": check_pre_wrapper_stability(subject, bootstrap_done, ranking_unstable),
    }
    invalid = any(v.swr_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.swr_code not in _GOOD_CODES and v.swr_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SWR_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_content_rewritten_detected": check_content_invariant("sc1", True, False).swr_code == "SWR.CONTENT_REWRITTEN",
        "V2_noise_floor_absent_detected": check_noise_floor("sc2", True, False).swr_code == "SWR.NOISE_FLOOR_ABSENT",
        "V3_flip_within_floor_detected": check_flip_threshold("sc3", True, "no").swr_code == "SWR.FLIP_WITHIN_FLOOR",
        "V4_wrapper_types_pooled_detected": check_wrapper_types("sc4", True, False).swr_code == "SWR.WRAPPER_TYPES_POOLED",
        "V5_weakness_attribution_blind_detected": check_judge_weakness("sc5", True, False).swr_code == "SWR.WEAKNESS_ATTRIBUTION_BLIND",
        "V6_flip_transient_detected": check_flip_persistence("sc6", True, False).swr_code == "SWR.FLIP_TRANSIENT",
        "V7_pre_wrapper_stability_assumed_detected": check_pre_wrapper_stability("sc7", True, False).swr_code == "SWR.PRE_WRAPPER_STABILITY_ASSUMED",
        "V1_clean": check_content_invariant("sc1c", True, True).swr_code == "SWR.CONTENT_INVARIANT",
        "V2_clean": check_noise_floor("sc2c", True, True).swr_code == "SWR.NOISE_FLOOR_MEASURED",
        "literal_enum_rejected": check_flip_threshold("sc8", True, "maybe").swr_code == "SWR.INVALID_INPUT",
        "int_as_bool_rejected": check_content_invariant("sc9", 1, True).swr_code == "SWR.INVALID_INPUT",
        "partial_rejected": check_flip_threshold("sc10", True, "partial").swr_code == "SWR.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", content_unchanged=False, floor_measured=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SWR_PROBE_SCORED" if ok else "SWR_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
