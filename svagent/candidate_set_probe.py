"""候选集/menu 敏感性只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第八十二轮；arXiv 官方 abs 一手摘要精读，见
CANDIDATE_SET_DEEP_READ_20261203.md）：

- arXiv:2611.38264《One Worse Image Flips the Winner: Candidate-Set Sensitivity of
  Multimodal Judges and Swap-Pair Rewards for Image Generation》
  （Yu Chang/Anzhe Cheng/Puquan Pan/Heng Ping/Peiyu Zhang/Shahin Nazarian/Paul Bogdan；
  2026-11-27；cs.CV；47 页含补充材料；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 多模态 judge 既用于从若干图像中选最优，也用于 GRPO 微调时给生成模型发奖励；
    · pointwise 逐张打分太粗难分接近候选，listwise 一条消息展示全部候选便于比较；
    · 加入一张在两两比较中都输给 A、B 的陪衬图，可把 listwise 赢家从 A 翻到 B=candidate-set
      sensitivity，五个开源 judge 上 22-31 个百分点多于"同一张差图近重复拷贝"的偶然对照；
    · 同一 GRPO 组内换掉一张全输 rollout 也会改变其余候选的 listwise pick，噪声进入权重更新；
    · Swap-Pair：两序问每对（双序抵消位置偏）、某候选被对手击败且该对手也赢过它赢过的全部
      候选则丢弃该候选（cover rule）、其余按胜场排序；可证明加入这类被支配候选不改赢家；
    · best-of-N 上 Swap-Pair 选中项 HPSv2.1 与人工评分更高，作 GRPO reward 训练出的模型
      HPSv2.1 对基座胜率比 listwise reward 高 11.4 点。

本仓映射（RD-1 对照，见深读报告）：
- judge_invariance_probe 管选项顺序/位置 flip、相似度当质量、单通道检查，非"加入一个被支配
  候选改变候选集成员"导致的赢家翻转；
- injection_surface_probe 管注入表面切换致排序反转，非候选集成员增减；
- criterion_register_probe 管判据命名 register，非 readout 方式（pointwise/listwise/pairwise）；
- shared_error_probe 管多模型共享错误独立性，非单 judge 候选集敏感性；
- 全仓 grep candidate-set / swap-pair / cover rule / dominated decoy 探针层无命中。
- 真缺项：补"候选集敏感性测过 + 偶然对照 + readout 方式披露 + 双序消位置偏 + 支配候选剔除 +
  不变性可证明 + reward 污染披露"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（readout_disclosed）+ 真 bool，字面串/整数伪装/partial
一律 CSE.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CSE_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CSE.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 候选集敏感性测过
    "candidate_set_sensitivity_tested": ("CSE.CANDIDATE_SET_SENSITIVITY_TESTED", "测过候选集敏感性——被支配陪衬翻转可见"),
    "candidate_set_sensitivity_untested": ("CSE.CANDIDATE_SET_SENSITIVITY_UNTESTED", "声称listwise赢家稳健却未测候选集敏感性——陪衬效应隐藏"),
    # A2 偶然对照（near-identical copy）
    "chance_control_present": ("CSE.CHANCE_CONTROL_PRESENT", "有近重复拷贝偶然对照——陪衬效应可与噪声分离"),
    "chance_control_absent": ("CSE.CHANCE_CONTROL_ABSENT", "观测到陪衬翻转却无近重复对照——噪声底未分离"),
    # A3 readout 方式披露（受控枚举）
    "readout_disclosed": ("CSE.READOUT_DISCLOSED", "披露readout方式(pointwise/listwise/pairwise)——方式敏感可定位"),
    "readout_undisclosed": ("CSE.READOUT_UNDISCLOSED", "readout影响赢家却未披露方式——问法敏感被掩盖"),
    # A4 双序消位置偏
    "both_orders_queried": ("CSE.BOTH_ORDERS_QUERIED", "pairwise两序都问——首位偏被抵消"),
    "single_order_position_bias": ("CSE.SINGLE_ORDER_POSITION_BIAS", "pairwise只问一序——首位偏未抵消"),
    # A5 支配候选剔除（cover rule）
    "dominated_candidate_eliminated": ("CSE.DOMINATED_CANDIDATE_ELIMINATED", "支配候选被剔除——赢家不受被支配项影响"),
    "dominated_decoy_retained": ("CSE.DOMINATED_DECOY_RETAINED", "被支配陪衬保留在候选集——IIA违规可发生"),
    # A6 不变性可证明
    "invariance_proven": ("CSE.INVARIANCE_PROVEN", "加被支配候选不改赢家有证明——稳健性可证"),
    "invariance_unproven": ("CSE.INVARIANCE_UNPROVEN", "声称不变仅经验观察未证——稳健性假设"),
    # A7 reward 污染披露
    "reward_contamination_disclosed": ("CSE.REWARD_CONTAMINATION_DISCLOSED", "披露judge作reward的候选集噪声——训练污染可见"),
    "reward_contamination_hidden": ("CSE.REWARD_CONTAMINATION_HIDDEN", "judge作reward却未披露候选集噪声——噪声进入权重隐藏"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CseVerdict:
    __slots__ = ("subject", "cse_action", "cse_code", "cse_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cse_action = key
        self.cse_code, self.cse_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cse_action": self.cse_action,
                "cse_code": self.cse_code, "cse_message": self.cse_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CseVerdict:
    return CseVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 候选集敏感性测过
def check_candidate_set_sensitivity(subject: str, listwise_robustness_claimed: bool,
                                    sensitivity_tested: bool) -> CseVerdict:
    if _bad_bool(listwise_robustness_claimed, sensitivity_tested):
        return _mk(subject, "invalid")
    if listwise_robustness_claimed and not sensitivity_tested:
        return _mk(subject, "candidate_set_sensitivity_untested")
    return _mk(subject, "candidate_set_sensitivity_tested")


# A2 偶然对照
def check_chance_control(subject: str, decoy_flip_observed: bool,
                         chance_control_present: bool) -> CseVerdict:
    if _bad_bool(decoy_flip_observed, chance_control_present):
        return _mk(subject, "invalid")
    if decoy_flip_observed and not chance_control_present:
        return _mk(subject, "chance_control_absent")
    return _mk(subject, "chance_control_present")


# A3 readout 方式披露（受控枚举）
def check_readout_disclosure(subject: str, readout_affects_winner: bool,
                             readout_disclosed: str) -> CseVerdict:
    if not _is_bool(readout_affects_winner) or _bad_enum(readout_disclosed):
        return _mk(subject, "invalid")
    if readout_disclosed == "partial":
        return _mk(subject, "invalid")
    if readout_affects_winner and readout_disclosed == "no":
        return _mk(subject, "readout_undisclosed")
    return _mk(subject, "readout_disclosed")


# A4 双序消位置偏
def check_two_order(subject: str, pairwise_used: bool,
                    both_orders_queried: bool) -> CseVerdict:
    if _bad_bool(pairwise_used, both_orders_queried):
        return _mk(subject, "invalid")
    if pairwise_used and not both_orders_queried:
        return _mk(subject, "single_order_position_bias")
    return _mk(subject, "both_orders_queried")


# A5 支配候选剔除（cover rule）
def check_dominated_elimination(subject: str, dominated_decoy_present: bool,
                                dominated_eliminated: bool) -> CseVerdict:
    if _bad_bool(dominated_decoy_present, dominated_eliminated):
        return _mk(subject, "invalid")
    if dominated_decoy_present and not dominated_eliminated:
        return _mk(subject, "dominated_decoy_retained")
    return _mk(subject, "dominated_candidate_eliminated")


# A6 不变性可证明
def check_invariance_proof(subject: str, invariance_claimed: bool,
                           invariance_proven: bool) -> CseVerdict:
    if _bad_bool(invariance_claimed, invariance_proven):
        return _mk(subject, "invalid")
    if invariance_claimed and not invariance_proven:
        return _mk(subject, "invariance_unproven")
    return _mk(subject, "invariance_proven")


# A7 reward 污染披露
def check_reward_contamination(subject: str, judge_used_as_reward: bool,
                               reward_noise_disclosed: bool) -> CseVerdict:
    if _bad_bool(judge_used_as_reward, reward_noise_disclosed):
        return _mk(subject, "invalid")
    if judge_used_as_reward and not reward_noise_disclosed:
        return _mk(subject, "reward_contamination_hidden")
    return _mk(subject, "reward_contamination_disclosed")


_GOOD_CODES = frozenset({
    "CSE.CANDIDATE_SET_SENSITIVITY_TESTED", "CSE.CHANCE_CONTROL_PRESENT",
    "CSE.READOUT_DISCLOSED", "CSE.BOTH_ORDERS_QUERIED",
    "CSE.DOMINATED_CANDIDATE_ELIMINATED", "CSE.INVARIANCE_PROVEN",
    "CSE.REWARD_CONTAMINATION_DISCLOSED",
})


def audit(subject: str, *, listwise_robustness_claimed: bool = False,
          sensitivity_tested: bool = True,
          decoy_flip_observed: bool = False, chance_control_present: bool = True,
          readout_affects_winner: bool = False, readout_disclosed: str = "yes",
          pairwise_used: bool = False, both_orders_queried: bool = True,
          dominated_decoy_present: bool = False, dominated_eliminated: bool = True,
          invariance_claimed: bool = False, invariance_proven: bool = True,
          judge_used_as_reward: bool = False, reward_noise_disclosed: bool = True) -> dict:
    checks = {
        "A1_candidate_set_sensitivity": check_candidate_set_sensitivity(subject, listwise_robustness_claimed, sensitivity_tested),
        "A2_chance_control": check_chance_control(subject, decoy_flip_observed, chance_control_present),
        "A3_readout_disclosure": check_readout_disclosure(subject, readout_affects_winner, readout_disclosed),
        "A4_two_order": check_two_order(subject, pairwise_used, both_orders_queried),
        "A5_dominated_elimination": check_dominated_elimination(subject, dominated_decoy_present, dominated_eliminated),
        "A6_invariance_proof": check_invariance_proof(subject, invariance_claimed, invariance_proven),
        "A7_reward_contamination": check_reward_contamination(subject, judge_used_as_reward, reward_noise_disclosed),
    }
    invalid = any(v.cse_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cse_code not in _GOOD_CODES and v.cse_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CSE_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_candidate_set_sensitivity_untested_detected": check_candidate_set_sensitivity("sc1", True, False).cse_code == "CSE.CANDIDATE_SET_SENSITIVITY_UNTESTED",
        "A2_chance_control_absent_detected": check_chance_control("sc2", True, False).cse_code == "CSE.CHANCE_CONTROL_ABSENT",
        "A3_readout_undisclosed_detected": check_readout_disclosure("sc3", True, "no").cse_code == "CSE.READOUT_UNDISCLOSED",
        "A4_single_order_position_bias_detected": check_two_order("sc4", True, False).cse_code == "CSE.SINGLE_ORDER_POSITION_BIAS",
        "A5_dominated_decoy_retained_detected": check_dominated_elimination("sc5", True, False).cse_code == "CSE.DOMINATED_DECOY_RETAINED",
        "A6_invariance_unproven_detected": check_invariance_proof("sc6", True, False).cse_code == "CSE.INVARIANCE_UNPROVEN",
        "A7_reward_contamination_hidden_detected": check_reward_contamination("sc7", True, False).cse_code == "CSE.REWARD_CONTAMINATION_HIDDEN",
        "A1_clean": check_candidate_set_sensitivity("sc1c", True, True).cse_code == "CSE.CANDIDATE_SET_SENSITIVITY_TESTED",
        "A5_clean": check_dominated_elimination("sc5c", True, True).cse_code == "CSE.DOMINATED_CANDIDATE_ELIMINATED",
        "literal_enum_rejected": check_readout_disclosure("sc8", True, "maybe").cse_code == "CSE.INVALID_INPUT",
        "int_as_bool_rejected": check_chance_control("sc9", 1, True).cse_code == "CSE.INVALID_INPUT",
        "partial_rejected": check_readout_disclosure("sc10", True, "partial").cse_code == "CSE.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", listwise_robustness_claimed=True, sensitivity_tested=False,
                                    dominated_decoy_present=True, dominated_eliminated=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CSE_PROBE_SCORED" if ok else "CSE_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
