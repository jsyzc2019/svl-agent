"""证据顺序保全纪律探针（ROEP，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-17 用户指定精研借鉴）一手文献：
arXiv:2611.33102v1《Reinforcement Learning Can Be Recovered From Its Own Rollouts》
(Sheng/Gu/Zeng et al., Tufa Labs+CMU+Harvard, 2026-11-24, cs.LG)；
abs 42597B/SHA 70df3a23… + HTML 全文 452870B/SHA f3d75b95…(含</html>无截断)
+ 项目主页 61024B/SHA 7bba74c6… + 正文 82719 chars/SHA 36410f8a…。
实验数字(self-reported)按 KB-RSI07 折价，只借结构诚实语义、不背书产品断言、不声称复现。

核心可借鉴机制（只借结构诚实语义，五个维度）：
- O order_as_information：证据/数据的顺序本身携带信息，不可洗牌/倒序——
  "in the order in which they were generated"、"the order of the SFT data also matters"、
  "Only chronological replay ends near the final policy"；chronological→π_{T-1}、
  reverse→π_0、shuffled→π_{σ(T-1)}，三终点不同。映射到证据链：取证→prereg→分析→落账
  的顺序不是可任意重排的容器，打乱顺序改变结论落点。
- E endpoint_consistent：保持顺序的终点须落到目标（final policy），reverse/shuffled 落到
  初始/随机批属终点错配；"the final model is close to the last policy presented"。
- U unlabeled_mle_recovery：无外部标签的最大似然即可恢复——
  "maximum likelihood on the archived rollouts"、"without any distinction between correct and
  incorrect responses"、"this loss uses no rewards"；不必给每条证据贴对/错标签才可用。
- D drift_self_correct_vs_amplify：同样漂移，SFT 拉回、离线 RL 放大致崩塌——
  "the next update still pulls it back toward the online run"、"catastrophic collapse"、
  "IS only delays the collapse and does not prevent it"。漂移应被自校正而非放大。
- T tail_m_sufficiency：末段 m 步证据即可恢复目标，需显式声明充分性——
  "maximum likelihood on the rollouts of the last few RL steps often suffices to recover the
  final model's performance"。

prereg.json SHA 619e649f… 锁于 2026-12-17 22:13:32 CST（编译前）；
深读/bia 见 research_rlrollouts_20261217/。

BIA 去重：全仓 453 探针 Grep 7 类正则 + Explore 逐字核验（负面断言覆盖律）。
chronological/replay order/maximum likelihood/no rewards/last-step/offline replay 全仓 0 命中；
shuffle 仅标签打乱对照、self-correct 仅推理自纠错、permutation 仅统计 p 值；
近亲 terminal_rsi_gate/intrinsic_self_correction_probe/reward_signal_integrity_gate/
drift_attribution_gate/selector_signal_probe/semantic_collapse_gate 语义不同构，如实降级背景。
四机制 genuine gap → 编译 ROEP。

五维（受控枚举）：
  replay_order ∈ {chronological, reverse, shuffled, order_agnostic}
  endpoint_consistent ∈ {ends_at_final_policy, ends_at_initial_policy, ends_at_random_batch, endpoint_unverified}
  recovery_signal ∈ {unlabeled_mle, reward_labeled, filtered_correct_only, importance_weighted_only}
  drift_response ∈ {self_corrected, amplified_collapse, drift_ignored, drift_undisclosed}
  tail_use ∈ {tail_m_sufficient, full_path_required, tail_unverified}

纪律：纯只读确定性；受控枚举；字面串/整数/None/True 伪装→flag ROEP.INVALID_INPUT；
R0-R4 短路返回，不事后加权(防 Goodhart)；六字段边界固定；flag ROEP_EVIDENCE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression(用 live_checks 纯内存)；只判证据顺序/无标签恢复/漂移处置/末段充分
的结构诚实，不证明任何 RL/恢复真的有效、实验数字折价不背书产品断言(KB-R07 存在≠有效)；
不判本仓、不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_A = {
    "ok": "ROEP_EVIDENCE_SCORED",
    "invalid": "ROEP.INVALID_INPUT",
}

_ORDER = frozenset({"chronological", "reverse", "shuffled", "order_agnostic"})
_ENDPOINT = frozenset({
    "ends_at_final_policy", "ends_at_initial_policy", "ends_at_random_batch", "endpoint_unverified",
})
_SIGNAL = frozenset({
    "unlabeled_mle", "reward_labeled", "filtered_correct_only", "importance_weighted_only",
})
_DRIFT = frozenset({"self_corrected", "amplified_collapse", "drift_ignored", "drift_undisclosed"})
_TAIL = frozenset({"tail_m_sufficient", "full_path_required", "tail_unverified"})

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


@dataclass(frozen=True)
class EvidenceOrderVerdict:
    subject: str
    replay_order: object
    endpoint_consistent: object
    recovery_signal: object
    drift_response: object
    tail_use: object
    verdict: str
    code: str
    msg: str


def _v(subject, ro, ep, rs, dr, tu, verdict, code, msg):
    return EvidenceOrderVerdict(str(subject), ro, ep, rs, dr, tu, verdict, code, msg)


def check_rollout_order_evidence(
    subject: str,
    *,
    replay_order: str = "chronological",
    endpoint_consistent: str = "ends_at_final_policy",
    recovery_signal: str = "unlabeled_mle",
    drift_response: str = "self_corrected",
    tail_use: str = "tail_m_sufficient",
) -> EvidenceOrderVerdict:
    """判证据顺序/无标签恢复/漂移处置/末段充分的结构诚实；R0-R4 短路，不事后加权。"""
    # R0 类型守卫：非受控枚举(含字面串/整数/None/True 伪装) → flag
    if (not isinstance(subject, str)
            or not isinstance(replay_order, str) or replay_order not in _ORDER
            or not isinstance(endpoint_consistent, str) or endpoint_consistent not in _ENDPOINT
            or not isinstance(recovery_signal, str) or recovery_signal not in _SIGNAL
            or not isinstance(drift_response, str) or drift_response not in _DRIFT
            or not isinstance(tail_use, str) or tail_use not in _TAIL):
        return _v(subject, "?", "?", "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法(含真 bool 伪装)")

    # R1 order_as_information：须保持生成顺序（chronological），洗牌/倒序/顺序无关都破坏信息
    if replay_order != "chronological":
        code = {
            "reverse": "ROEP.REVERSE_ORDER",
            "shuffled": "ROEP.SHUFFLED_ORDER",
            "order_agnostic": "ROEP.ORDER_AGNOSTIC",
        }.get(replay_order, _A["invalid"])
        msg = ("R1 证据顺序未被保全：chronological/reverse/shuffled 终点不同"
               "(π_{T-1}/π_0/π_{σ(T-1)})，倒序/洗牌/顺序无关改变结论落点")
        return _v(subject, replay_order, "-", "-", "-", "-", "flag", code, msg)

    # R2 endpoint_consistent：终点须落到目标(final policy)，初始/随机/未核验属错配
    if endpoint_consistent != "ends_at_final_policy":
        code = {
            "ends_at_initial_policy": "ROEP.ENDS_AT_INITIAL",
            "ends_at_random_batch": "ROEP.ENDS_AT_RANDOM",
            "endpoint_unverified": "ROEP.ENDPOINT_UNVERIFIED",
        }.get(endpoint_consistent, _A["invalid"])
        msg = ("R2 终点与保持顺序的声明不一致：保持生成顺序应落在最终策略/目标，"
               "落在初始/随机批或未核验说明顺序未真正保全")
        return _v(subject, replay_order, endpoint_consistent, "-", "-", "-", "flag", code, msg)

    # R3 unlabeled_mle_recovery：恢复信号须为无标签最大似然，不靠 reward/筛选/仅 IS
    if recovery_signal != "unlabeled_mle":
        code = {
            "reward_labeled": "ROEP.REWARD_LABELED",
            "filtered_correct_only": "ROEP.FILTERED_CORRECT_ONLY",
            "importance_weighted_only": "ROEP.IMPORTANCE_WEIGHTED_ONLY",
        }.get(recovery_signal, _A["invalid"])
        msg = ("R3 恢复信号非无标签最大似然：'this loss uses no rewards'、"
               "不区分对错即可恢复；靠 reward/只留正确/仅 IS 不是本判据的结构")
        return _v(subject, replay_order, endpoint_consistent, recovery_signal, "-", "-", "flag", code, msg)

    # R4 drift_self_correct_vs_amplify：漂移须自校正，不能放大/忽略/未披露
    if drift_response != "self_corrected":
        code = {
            "amplified_collapse": "ROEP.AMPLIFIED_COLLAPSE",
            "drift_ignored": "ROEP.DRIFT_IGNORED",
            "drift_undisclosed": "ROEP.DRIFT_UNDISCLOSED",
        }.get(drift_response, _A["invalid"])
        msg = ("R4 漂移处置非自校正：应像 SFT 那样把偏离拉回证据锚点，"
               "而非离线 RL 式放大致崩塌（IS 只延迟不防止）")
        return _v(subject, replay_order, endpoint_consistent, recovery_signal, drift_response, "-", "flag", code, msg)

    # R5 tail_sufficiency：末段充分性须显式核验，不能默认全路径必需或未核验
    if tail_use != "tail_m_sufficient":
        code = {
            "full_path_required": "ROEP.FULL_PATH_REQUIRED",
            "tail_unverified": "ROEP.TAIL_UNVERIFIED",
        }.get(tail_use, _A["invalid"])
        msg = ("R5 末段充分性未成立：末段 m 步证据即可恢复目标需显式核验，"
               "默认全路径必需或未核验都不足以声明")
        return _v(subject, replay_order, endpoint_consistent, recovery_signal, drift_response, tail_use,
                  "flag", code, msg)

    # 全维度通过：flag code 不自封 GREEN
    return _v(subject, replay_order, endpoint_consistent, recovery_signal, drift_response, tail_use,
              "ok", _A["ok"], "证据顺序保全五维结构诚实(顺序/终点/无标签/漂移/末段)；候选打分，不进 verdict")


def audit(r) -> dict:
    """只读审计输出；供守卫测试核对字段，不改变 verdict。"""
    return {
        "verdict": r.verdict,
        "code": r.code,
        "replay_order": r.replay_order,
        "endpoint_consistent": r.endpoint_consistent,
        "recovery_signal": r.recovery_signal,
        "drift_response": r.drift_response,
        "tail_use": r.tail_use,
        "six_fields": dict(_SIX),
    }


def live_checks():
    """纯内存可机读判据结构核对（不联网/不读文件）。"""
    return {
        "order": sorted(_ORDER),
        "endpoint": sorted(_ENDPOINT),
        "signal": sorted(_SIGNAL),
        "drift": sorted(_DRIFT),
        "tail": sorted(_TAIL),
        "ok_code": _A["ok"],
        "invalid_code": _A["invalid"],
    }


def selfcheck() -> dict:
    """确定性自审：合法分支 + R0-R5 短路 + 类型伪装，全部预期内。"""
    checks = []
    def add(name, got, want):
        checks.append((name, got == want, got, want))

    add("ok_default", check_rollout_order_evidence("e#1").code, _A["ok"])
    # R0 类型伪装
    add("r0_int", check_rollout_order_evidence(123).code, _A["invalid"])
    add("r0_none", check_rollout_order_evidence(None).code, _A["invalid"])
    add("r0_true", check_rollout_order_evidence(True).code, _A["invalid"])
    add("r0_bool_ro", check_rollout_order_evidence("e", replay_order=True).code, _A["invalid"])
    add("r0_int_ep", check_rollout_order_evidence("e", endpoint_consistent=1).code, _A["invalid"])
    add("r0_bool_rs", check_rollout_order_evidence("e", recovery_signal=False).code, _A["invalid"])
    add("r0_none_dr", check_rollout_order_evidence("e", drift_response=None).code, _A["invalid"])
    add("r0_int_tu", check_rollout_order_evidence("e", tail_use=7).code, _A["invalid"])
    add("r0_literal", check_rollout_order_evidence("e", replay_order="whatever").code, _A["invalid"])
    # R1 order
    add("r1_reverse", check_rollout_order_evidence("e", replay_order="reverse").code, "ROEP.REVERSE_ORDER")
    add("r1_shuffled", check_rollout_order_evidence("e", replay_order="shuffled").code, "ROEP.SHUFFLED_ORDER")
    add("r1_agnostic", check_rollout_order_evidence("e", replay_order="order_agnostic").code, "ROEP.ORDER_AGNOSTIC")
    # R2 endpoint
    add("r2_initial", check_rollout_order_evidence("e", endpoint_consistent="ends_at_initial_policy").code, "ROEP.ENDS_AT_INITIAL")
    add("r2_random", check_rollout_order_evidence("e", endpoint_consistent="ends_at_random_batch").code, "ROEP.ENDS_AT_RANDOM")
    add("r2_unverified", check_rollout_order_evidence("e", endpoint_consistent="endpoint_unverified").code, "ROEP.ENDPOINT_UNVERIFIED")
    # R3 signal
    add("r3_reward", check_rollout_order_evidence("e", recovery_signal="reward_labeled").code, "ROEP.REWARD_LABELED")
    add("r3_filtered", check_rollout_order_evidence("e", recovery_signal="filtered_correct_only").code, "ROEP.FILTERED_CORRECT_ONLY")
    add("r3_is", check_rollout_order_evidence("e", recovery_signal="importance_weighted_only").code, "ROEP.IMPORTANCE_WEIGHTED_ONLY")
    # R4 drift
    add("r4_amplified", check_rollout_order_evidence("e", drift_response="amplified_collapse").code, "ROEP.AMPLIFIED_COLLAPSE")
    add("r4_ignored", check_rollout_order_evidence("e", drift_response="drift_ignored").code, "ROEP.DRIFT_IGNORED")
    add("r4_undisclosed", check_rollout_order_evidence("e", drift_response="drift_undisclosed").code, "ROEP.DRIFT_UNDISCLOSED")
    # R5 tail
    add("r5_full", check_rollout_order_evidence("e", tail_use="full_path_required").code, "ROEP.FULL_PATH_REQUIRED")
    add("r5_unverified", check_rollout_order_evidence("e", tail_use="tail_unverified").code, "ROEP.TAIL_UNVERIFIED")
    # 短路顺序 R0 > R1 > R2 > R3 > R4 > R5
    add("short_r0_over_r1", check_rollout_order_evidence("e", replay_order=True, endpoint_consistent="ends_at_initial_policy").code, _A["invalid"])
    add("short_r1_over_r2", check_rollout_order_evidence("e", replay_order="shuffled", endpoint_consistent="ends_at_initial_policy").code, "ROEP.SHUFFLED_ORDER")
    add("short_r2_over_r3", check_rollout_order_evidence("e", endpoint_consistent="ends_at_initial_policy", recovery_signal="reward_labeled").code, "ROEP.ENDS_AT_INITIAL")
    add("short_r3_over_r4", check_rollout_order_evidence("e", recovery_signal="reward_labeled", drift_response="amplified_collapse").code, "ROEP.REWARD_LABELED")
    add("short_r4_over_r5", check_rollout_order_evidence("e", drift_response="amplified_collapse", tail_use="full_path_required").code, "ROEP.AMPLIFIED_COLLAPSE")
    # 六字段恒定
    add("six_ok", audit(check_rollout_order_evidence("e"))["six_fields"], _SIX)
    add("six_flag", audit(check_rollout_order_evidence("e", replay_order="shuffled"))["six_fields"], _SIX)

    passed = sum(1 for _, ok, _, _ in checks if ok)
    return {"total": len(checks), "passed": passed,
            "failed": [n for n, ok, _, _ in checks if not ok]}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live_checks": live_checks(),
                      "sample": audit(check_rollout_order_evidence("e#demo"))},
                     ensure_ascii=False, indent=2))
