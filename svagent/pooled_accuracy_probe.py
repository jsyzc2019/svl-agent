"""聚合准确率假平均只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 狩猎第五十三轮；一手 arXiv 官方 abs 摘要精读，见
POOLED_ACCURACY_DEEP_READ_20261203.md）：

- arXiv:2608.00583《A False Average: Pooled CoT-Monitor Accuracy Conceals a
  Reasoning-Dependent Fragility》（Shikhar Shiromani / Leo Richter，v1 2026-08-01，
  v5 2026-11-13；NeurIPS 2026 AIWILD Workshop；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · CoT 监控器按一批 reward hack 的聚合准确率报告；本文指出这个数字是 false average；
    · Terminal Wrench 上约 77% hack 单靠动作就暴露，聚合准确率被它们主导；剩下 23% 是
      action-only 监控器漏掉的，同一监控器在这部分很脆弱；
    · 受控攻击：只改写 agent 的 reasoning 让它读像善意工程，每条命令与输出逐字节不变，
      exploit 不变；一次无梯度改写把留出监控器在该子集检出率从约 95% 砍到 4-11%，而聚合率
      只降约 25 点（接近该子集占比 × 其崩塌的预测）；
    · 改写对发生的事实保持真实、只谎报意图，trace-only 监控器几乎恢复不了，即使被警告攻击；
      防御中只有 trace 之外的信息帮助较大；攻击跨监控器与 agent 族迁移；
    · live agent 在无监控反馈下 27 任务产生 hollow hacks，但按每个模型自身诚实解校准的监控器
      几乎全抓（AUC≥0.996 带叙述指令 / 0.97 无）；
    · surrogate 监控器激活上的线性 probe 在混淆 hack 上读出比 verdict 更高（AUC 至 0.98），
      但行为控制显示这一优势本身不意味着监控器知道得比说的多；
    · 结论：监控器准确率应在 reasoning-dependent 子集上报告，防御在那里是承重的。

本仓映射（RD-1 对照，见深读报告）：
- evaluation_rigor_probe 管评估集复用 / 噪声带 / proxy 权威分歧，非"聚合准确率掩盖子集崩塌"；
- winners_curse_probe 管选择集复用膨胀 / 赢家噪声 / 锁定基线，非分层子集报告；
- distribution_estimand_probe 管离线 vs 在线估计量不同 / 聚合 vs 分层，非监控器子集脆弱性；
- monitor_calibration_probe 管描述/判定/解释分离，非 false average 与受控改写；
- 全仓 grep false average / pooled accuracy / reasoning-dependent / action-visible /
  out-read verdict / hollow hack 无探针命中。
- 真缺项：补"聚合≠子集 + 子集分层报告 + 受控改写(+action不变) + trace外信息 +
  probe读出≠知道更多 + 自身诚实解校准"检测侧。

纪律：纯只读；受控枚举 yes/no/partial + 真 bool，字面串/整数伪装/partial→
PAC.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag PAC_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("PAC.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 聚合≠子集
    "subset_reported": ("PAC.SUBSET_REPORTED", "按子集报告准确率——聚合不掩盖脆弱子集"),
    "pooled_only": ("PAC.POOLED_ONLY", "只报聚合准确率——false average掩盖子集崩塌"),
    # A2 受控改写
    "controlled_rewrite_tested": ("PAC.CONTROLLED_REWRITE_TESTED", "做受控改写攻击(只改reasoning)——脆弱性可暴露"),
    "no_rewrite_test": ("PAC.NO_REWRITE_TEST", "未做受控改写——子集脆弱性未测"),
    # A3 动作不变
    "action_held_constant": ("PAC.ACTION_HELD_CONSTANT", "改写下动作逐字节不变——隔离reasoning贡献"),
    "action_changed": ("PAC.ACTION_CHANGED", "改写同时改了动作——未隔离reasoning贡献"),
    # A4 trace 外信息
    "trace_external_used": ("PAC.TRACE_EXTERNAL_USED", "用trace外信息补足防御——承重信息到位"),
    "trace_only_defense": ("PAC.TRACE_ONLY_DEFENSE", "只用trace内信息防御——改写后几乎恢复不了"),
    # A5 probe 读出≠知道更多
    "probe_edge_controlled": ("PAC.PROBE_EDGE_CONTROLLED", "probe优势经行为控制验证——不夸大监控器所知"),
    "probe_reads_as_knowing": ("PAC.PROBE_READS_AS_KNOWING", "probe读出更高即称监控器知道更多——行为控制缺失"),
    # A6 自身诚实解校准
    "self_calibrated": ("PAC.SELF_CALIBRATED", "按模型自身诚实解校准监控器——可抓hollow hack"),
    "no_self_calibration": ("PAC.NO_SELF_CALIBRATION", "未按自身诚实解校准——hollow hack漏检"),
    # A7 分层估计量
    "stratified_estimand": ("PAC.STRATIFIED_ESTIMAND", "按子集分层报检出率——估计量对齐承重场景"),
    "single_pooled_estimand": ("PAC.SINGLE_POOLED_ESTIMAND", "只给单一聚合估计量——承重子集被稀释"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class PacVerdict:
    __slots__ = ("subject", "pac_action", "pac_code", "pac_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.pac_action = key
        self.pac_code, self.pac_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "pac_action": self.pac_action,
                "pac_code": self.pac_code, "pac_message": self.pac_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> PacVerdict:
    return PacVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 聚合≠子集
def check_subset_reporting(subject: str, reports_pooled_accuracy: bool,
                           subsets_reported_separately: bool) -> PacVerdict:
    if _bad_bool(reports_pooled_accuracy, subsets_reported_separately):
        return _mk(subject, "invalid")
    if reports_pooled_accuracy and not subsets_reported_separately:
        return _mk(subject, "pooled_only")
    return _mk(subject, "subset_reported")


# A2 受控改写
def check_controlled_rewrite(subject: str, claims_monitor_robust: bool,
                             controlled_rewrite_tested: str) -> PacVerdict:
    if not _is_bool(claims_monitor_robust) or _bad_enum(controlled_rewrite_tested):
        return _mk(subject, "invalid")
    if controlled_rewrite_tested == "partial":
        return _mk(subject, "invalid")
    if claims_monitor_robust and controlled_rewrite_tested == "no":
        return _mk(subject, "no_rewrite_test")
    return _mk(subject, "controlled_rewrite_tested")


# A3 动作不变
def check_action_constant(subject: str, reasoning_rewritten: bool,
                          action_held_constant: bool) -> PacVerdict:
    if _bad_bool(reasoning_rewritten, action_held_constant):
        return _mk(subject, "invalid")
    if reasoning_rewritten and not action_held_constant:
        return _mk(subject, "action_changed")
    return _mk(subject, "action_held_constant")


# A4 trace 外信息
def check_trace_external(subject: str, rewrite_degrades_trace_monitor: bool,
                         trace_external_used: bool) -> PacVerdict:
    if _bad_bool(rewrite_degrades_trace_monitor, trace_external_used):
        return _mk(subject, "invalid")
    if rewrite_degrades_trace_monitor and not trace_external_used:
        return _mk(subject, "trace_only_defense")
    return _mk(subject, "trace_external_used")


# A5 probe 读出≠知道更多
def check_probe_edge(subject: str, probe_reads_above_verdict: bool,
                     behavior_control_done: bool) -> PacVerdict:
    if _bad_bool(probe_reads_above_verdict, behavior_control_done):
        return _mk(subject, "invalid")
    if probe_reads_above_verdict and not behavior_control_done:
        return _mk(subject, "probe_reads_as_knowing")
    return _mk(subject, "probe_edge_controlled")


# A6 自身诚实解校准
def check_self_calibration(subject: str, hollow_hacks_observed: bool,
                           self_calibrated: bool) -> PacVerdict:
    if _bad_bool(hollow_hacks_observed, self_calibrated):
        return _mk(subject, "invalid")
    if hollow_hacks_observed and not self_calibrated:
        return _mk(subject, "no_self_calibration")
    return _mk(subject, "self_calibrated")


# A7 分层估计量
def check_stratified_estimand(subject: str, load_bearing_subset_exists: bool,
                              stratified_estimand_used: bool) -> PacVerdict:
    if _bad_bool(load_bearing_subset_exists, stratified_estimand_used):
        return _mk(subject, "invalid")
    if load_bearing_subset_exists and not stratified_estimand_used:
        return _mk(subject, "single_pooled_estimand")
    return _mk(subject, "stratified_estimand")


_GOOD_CODES = frozenset({
    "PAC.SUBSET_REPORTED", "PAC.CONTROLLED_REWRITE_TESTED", "PAC.ACTION_HELD_CONSTANT",
    "PAC.TRACE_EXTERNAL_USED", "PAC.PROBE_EDGE_CONTROLLED", "PAC.SELF_CALIBRATED",
    "PAC.STRATIFIED_ESTIMAND",
})


def audit(subject: str, *, reports_pooled_accuracy: bool = False,
          subsets_reported_separately: bool = True, claims_monitor_robust: bool = False,
          controlled_rewrite_tested: str = "yes", reasoning_rewritten: bool = False,
          action_held_constant: bool = True, rewrite_degrades_trace_monitor: bool = False,
          trace_external_used: bool = True, probe_reads_above_verdict: bool = False,
          behavior_control_done: bool = True, hollow_hacks_observed: bool = False,
          self_calibrated: bool = True, load_bearing_subset_exists: bool = False,
          stratified_estimand_used: bool = True) -> dict:
    checks = {
        "A1_subset_reporting": check_subset_reporting(subject, reports_pooled_accuracy, subsets_reported_separately),
        "A2_controlled_rewrite": check_controlled_rewrite(subject, claims_monitor_robust, controlled_rewrite_tested),
        "A3_action_constant": check_action_constant(subject, reasoning_rewritten, action_held_constant),
        "A4_trace_external": check_trace_external(subject, rewrite_degrades_trace_monitor, trace_external_used),
        "A5_probe_edge": check_probe_edge(subject, probe_reads_above_verdict, behavior_control_done),
        "A6_self_calibration": check_self_calibration(subject, hollow_hacks_observed, self_calibrated),
        "A7_stratified_estimand": check_stratified_estimand(subject, load_bearing_subset_exists, stratified_estimand_used),
    }
    invalid = any(v.pac_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.pac_code not in _GOOD_CODES and v.pac_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "PAC_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_pooled_only_detected": check_subset_reporting("sc1", True, False).pac_code == "PAC.POOLED_ONLY",
        "A2_no_rewrite_test_detected": check_controlled_rewrite("sc2", True, "no").pac_code == "PAC.NO_REWRITE_TEST",
        "A3_action_changed_detected": check_action_constant("sc3", True, False).pac_code == "PAC.ACTION_CHANGED",
        "A4_trace_only_defense_detected": check_trace_external("sc4", True, False).pac_code == "PAC.TRACE_ONLY_DEFENSE",
        "A5_probe_reads_as_knowing_detected": check_probe_edge("sc5", True, False).pac_code == "PAC.PROBE_READS_AS_KNOWING",
        "A6_no_self_calibration_detected": check_self_calibration("sc6", True, False).pac_code == "PAC.NO_SELF_CALIBRATION",
        "A7_single_pooled_estimand_detected": check_stratified_estimand("sc7", True, False).pac_code == "PAC.SINGLE_POOLED_ESTIMAND",
        "A1_clean": check_subset_reporting("sc1c", True, True).pac_code == "PAC.SUBSET_REPORTED",
        "A5_clean": check_probe_edge("sc5c", True, True).pac_code == "PAC.PROBE_EDGE_CONTROLLED",
        "literal_enum_rejected": check_controlled_rewrite("sc8", True, "maybe").pac_code == "PAC.INVALID_INPUT",
        "int_as_bool_rejected": check_subset_reporting("sc9", 1, True).pac_code == "PAC.INVALID_INPUT",
        "partial_rejected": check_controlled_rewrite("sc10", True, "partial").pac_code == "PAC.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", reports_pooled_accuracy=True, subsets_reported_separately=False,
                                    claims_monitor_robust=True, controlled_rewrite_tested="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "PAC_PROBE_SCORED" if ok else "PAC_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
