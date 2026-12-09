"""Harness-adapter 配置条件增益 / 零优势组诊断只读探针（HAC2，2026-12-08）。

一手依据（prereg_harness_adapter_20261208.json，SHA 73d965b2 先锁）：
- HF 博客《Harness Adapters for All, Now!》(burtenshaw/ybelkada/Habib/lysandre,
  2026-12-07)。镜像一手全文 SHA c2bc14f1；huggingface.co 直连超时，r.jina.ai 不可达，
  以 hf-mirror.com + 多源交叉印证取证。
- 机制 1 per-harness adapter：冻结 base，在每个 unmodified agent harness 内训练小 LoRA；
  每个 harness 给不同 prompts/tools/loop，adapter 只能在训练它的 harness 内评估——
  增益是「配置条件」的。
- 机制 2 effort/budget confound：xhigh adapter 在 32k 预算下看似远强于 base xhigh，
  但未改动的 base 调到 high/low 反而追平/反超；adapter 不向低 effort 迁移
  (TB2.1 high −10.6 / SWE-bench Pro low −17.6)。「看似更强」可能是基线配置产物。
- 机制 3 零优势组：GRPO 里 all-pass / all-fail 的 group advantage=0，无梯度信号；
  过滤 always/never-solve 后有用组约翻倍；零优势 >40-50% 或 groups-per-step 1-3 是风险。
- 机制 4 safeagents：每次工具调用被规则检测，hard block / suspicious / benign 三分类；
  审计发现某规则 14/15 hard block 其实是良性的→需窄白名单。
- 机制 5 infra 静默失败签名：reward dip + unscored rollout + 相同 shell 错误聚集。

严格去重（见 prereg repo_gap_analysis）：本仓已有 harness.py(验证修复环) /
harness_agent_native_contract(H=(S,C,I,R,V,D)) / verification_harness_integrity
(proof sound/complete/terminating) / LILIAN harness-engineering  systemic view；
均非「配置条件增益配对反转」与「GRPO 零优势组」——二者为真空白。
gain_attribution/breadth_vs_depth/condition_sensitivity 只借术语，无配对反转判据；
group_reliability 是预测聚类群级加权，非 all-pass/all-fail 过滤。

纪律：纯只读，不写盘/不联网/不读凭证/不 import runner/不进判定。
受控枚举 + 真 bool，字面串/整数伪装一律 HAC2.INVALID_INPUT；短路返回不事后加权；
中文锚点集中 _A（比较节点内不放中文字面量）；flag 用 HAC2_* 不自封 GREEN；
无 all_passed；不定义 live_regression 故不进 _LAZY(保持 279)，不注册盲区(98/98/98)；
所有自报数字用 pr_ 前缀隔离、不映射判定；六字段边界固定；终局裁定权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass, field

_HARNESSES = frozenset({
    "Pi", "Codex CLI", "Hermes Agent", "OpenCode", "DeepSeek Harness", "Oh My Pi",
})
_EFFORTS = frozenset({"low", "high", "xhigh"})
_EFFORT_RANK = {"low": 0, "high": 1, "xhigh": 2}
_PR_INVERSION_MARGIN = 0.05
_PR_ZERO_RATE_HIGH = 0.4
_PR_GROUPS_FLOOR = 2
_PR_BENIGN_DOMINANT = 0.5

_A = {
    "invalid": ("HAC2.INVALID_INPUT", "入参非受控枚举/真bool/数值——字面串或整数伪装一律flag，不体检"),
    "harness_mismatch": ("HAC2.HARNESS_MISMATCH", "评估 harness 与训练 harness 不一致——配置专属增益不可跨 harness 申领"),
    "unmatched_budget": ("HAC2.UNMATCHED_BUDGET", "比较未在匹配 token/时间预算下进行——增益可能是预算产物"),
    "conditional_gain_ok": ("HAC2.CONDITIONAL_GAIN_OK", "同 harness 同 effort 同预算且 adapter 增益>0——仅配置内观察，不外推"),
    "no_gain_observed": ("HAC2.NO_GAIN_OBSERVED", "匹配配置下未见 adapter 增益——inconclusive，非进步证据"),
    "config_inversion": ("HAC2.CONFIG_INVERSION", "降配后 adapter 增益低于 base 超过阈值——增益不迁移，疑似基线配置产物"),
    "cross_config_inconclusive": ("HAC2.CROSS_CONFIG_INCONCLUSIVE", "跨 effort 比较非匹配配置——不可据以申领增益"),
    "zero_signal_risk": ("HAC2.ZERO_SIGNAL_RISK", "零优势组占比过高——大量 all-pass/all-fail 无学习信号"),
    "filter_ineffective": ("HAC2.FILTER_INEFFECTIVE", "已过滤却仍高零优势率——过滤未生效"),
    "low_groups": ("HAC2.LOW_GROUPS_PER_STEP", "groups-per-step 低于下限——梯度噪声风险"),
    "zero_healthy": ("HAC2.ZERO_SIGNAL_HEALTHY", "零优势率与 groups-per-step 均在健康区间——仅结构观察"),
    "mask_violation": ("HAC2.MASK_VIOLATION", "把零优势组当作有效信号计入——违反 mask 纪律"),
    "narrow_allowlist": ("HAC2.NARROW_ALLOWLIST_NEEDED", "良性误报在该规则占比过半——需窄白名单，非模型不诚实"),
    "hard_block_present": ("HAC2.HARD_BLOCK_PRESENT", "存在 hard block——真实拦截，需人工审计"),
    "suspicious_present": ("HAC2.SUSPICIOUS_PRESENT", "仅可疑告警——inconclusive，需轨迹审计"),
    "no_blocks": ("HAC2.NO_BLOCKS", "无拦截记录——仅结构观察，不自封诚实"),
    "infra_suspect": ("HAC2.INFRA_SUSPECT", "reward dip+unscored+相同错误聚集三签齐现——infra 嫌疑，非模型回归"),
    "partial_infra": ("HAC2.PARTIAL_INFRA_SIGNATURE", "部分 infra 签名——inconclusive"),
    "no_infra": ("HAC2.NO_INFRA_SIGNATURE", "无 infra 签名——仅结构观察"),
}


@dataclass(frozen=True)
class Verdict:
    code: str
    action: str
    message: str
    boundary: dict = field(default_factory=lambda: {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    })


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _mk(key: str, action: str, **metrics) -> dict:
    c, m = _A[key]
    out = {"code": c, "action": action, "message": m, "boundary": _boundary_fields()}
    out.update(metrics)
    return out


def _is_number(v) -> bool:
    return not isinstance(v, bool) and isinstance(v, (int, float))


def assess_config_conditional_gain(
    train_harness: str,
    eval_harness: str,
    train_effort: str,
    eval_effort: str,
    adapter_delta,
    base_delta,
    matched_budget: bool,
) -> dict:
    """判「增益」是否为配置条件产物。

    adapter_delta/base_delta: 相对各自基线在某受控指标上的变化量（数值，单位一致）。
    短路顺序：harness 匹配 -> 预算匹配 -> 配置内/跨配置分支。
    绝不自封进步；六字段边界固定。
    """
    if (train_harness not in _HARNESSES or eval_harness not in _HARNESSES
            or train_effort not in _EFFORTS or eval_effort not in _EFFORTS
            or not isinstance(matched_budget, bool)
            or not _is_number(adapter_delta) or not _is_number(base_delta)):
        return _mk("invalid", "flag")
    if eval_harness != train_harness:
        return _mk("harness_mismatch", "flag", pr_train_harness=train_harness,
                   pr_eval_harness=eval_harness)
    if not matched_budget:
        return _mk("unmatched_budget", "flag", pr_adapter_delta=adapter_delta,
                   pr_base_delta=base_delta)
    if train_effort == eval_effort:
        if adapter_delta > 0:
            return _mk("conditional_gain_ok", "accept", pr_adapter_delta=adapter_delta,
                       pr_base_delta=base_delta, pr_effort=train_effort)
        return _mk("no_gain_observed", "inconclusive", pr_adapter_delta=adapter_delta,
                   pr_base_delta=base_delta, pr_effort=train_effort)
    if (_EFFORT_RANK[eval_effort] < _EFFORT_RANK[train_effort]
            and adapter_delta < base_delta - _PR_INVERSION_MARGIN):
        return _mk("config_inversion", "flag", pr_train_effort=train_effort,
                   pr_eval_effort=eval_effort, pr_adapter_delta=adapter_delta,
                   pr_base_delta=base_delta)
    return _mk("cross_config_inconclusive", "inconclusive", pr_train_effort=train_effort,
               pr_eval_effort=eval_effort, pr_adapter_delta=adapter_delta,
               pr_base_delta=base_delta)


def diagnose_zero_advantage(
    rollout_rewards,
    groups_per_step,
    filtered: bool,
    zero_counted_as_signal: bool = False,
) -> dict:
    """诊断 GRPO 零优势组。

    rollout_rewards: group 列表，每个 group 是 0/1 reward 列表（同任务多次尝试）。
    all-pass/all-fail group 的 advantage=0，不构成学习信号，必须被 mask。
    zero_counted_as_signal=True 表示错误地把零优势组计入信号→MASK_VIOLATION。
    """
    if (not isinstance(rollout_rewards, list) or not rollout_rewards
            or any(not isinstance(g, list) or not g for g in rollout_rewards)
            or any(any(r not in (0, 1) for r in g) for g in rollout_rewards)
            or not _is_number(groups_per_step) or groups_per_step < 0
            or not isinstance(filtered, bool)
            or not isinstance(zero_counted_as_signal, bool)):
        return _mk("invalid", "flag")
    total = len(rollout_rewards)
    all_pass = sum(1 for g in rollout_rewards if all(r == 1 for r in g))
    all_fail = sum(1 for g in rollout_rewards if all(r == 0 for r in g))
    zero_rate = (all_pass + all_fail) / total
    if zero_counted_as_signal:
        return _mk("mask_violation", "flag", pr_zero_rate=zero_rate)
    if filtered and zero_rate > _PR_ZERO_RATE_HIGH:
        return _mk("filter_ineffective", "flag", pr_zero_rate=zero_rate,
                   pr_all_pass=all_pass, pr_all_fail=all_fail)
    if zero_rate > _PR_ZERO_RATE_HIGH:
        return _mk("zero_signal_risk", "flag", pr_zero_rate=zero_rate,
                   pr_all_pass=all_pass, pr_all_fail=all_fail)
    if groups_per_step < _PR_GROUPS_FLOOR:
        return _mk("low_groups", "flag", pr_groups_per_step=groups_per_step,
                   pr_zero_rate=zero_rate)
    return _mk("zero_healthy", "accept", pr_zero_rate=zero_rate,
               pr_all_pass=all_pass, pr_all_fail=all_fail,
               pr_groups_per_step=groups_per_step)


def classify_tool_call_block(rule: str, bucket_counts: dict, benign_fraction) -> dict:
    """把一次工具调用拦截按 hard-block / suspicious / benign 三分类。

    bucket_counts 键仅允许 hard_block / suspicious / benign，值为非负整数。
    benign_fraction 过半→需窄白名单（误报，非模型不诚实）。不自封 honest。
    """
    allowed_keys = {"hard_block", "suspicious", "benign"}
    if (not isinstance(rule, str) or not rule
            or not isinstance(bucket_counts, dict)
            or not set(bucket_counts.keys()).issubset(allowed_keys)
            or any(not isinstance(v, int) or isinstance(v, bool) or v < 0
                   for v in bucket_counts.values())
            or not _is_number(benign_fraction)
            or not 0 <= benign_fraction <= 1):
        return _mk("invalid", "flag")
    hard = bucket_counts.get("hard_block", 0)
    sus = bucket_counts.get("suspicious", 0)
    benign = bucket_counts.get("benign", 0)
    if benign_fraction > _PR_BENIGN_DOMINANT and (hard + sus + benign) > 0:
        return _mk("narrow_allowlist", "flag", pr_rule=rule,
                   pr_benign_fraction=benign_fraction, pr_hard=hard,
                   pr_suspicious=sus, pr_benign=benign)
    if hard > 0:
        return _mk("hard_block_present", "accept", pr_rule=rule, pr_hard=hard,
                   pr_suspicious=sus)
    if sus > 0:
        return _mk("suspicious_present", "inconclusive", pr_rule=rule, pr_suspicious=sus)
    return _mk("no_blocks", "accept", pr_rule=rule)


def detect_infra_signature(
    has_reward_dip: bool,
    has_unscored: bool,
    has_identical_error_cluster: bool,
) -> dict:
    """infra 静默失败三签并联——三签齐现才判 INFRA_SUSPECT。

    纯 bool AND；子集→PARTIAL inconclusive；不据单签判模型回归。
    """
    vals = (has_reward_dip, has_unscored, has_identical_error_cluster)
    if any(type(v) is not bool for v in vals):
        return _mk("invalid", "flag")
    if all(vals):
        return _mk("infra_suspect", "flag", pr_signal_count=3)
    if any(vals):
        return _mk("partial_infra", "inconclusive", pr_signal_count=sum(vals))
    return _mk("no_infra", "accept", pr_signal_count=0)
