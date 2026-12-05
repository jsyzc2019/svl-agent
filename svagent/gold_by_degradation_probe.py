"""降级造金标judge审计体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百零二轮；arXiv 官方 abs 一手摘要精读，见
GOLD_BY_DEGRADATION_DEEP_READ_20261203.md）：

- arXiv:2606.22329《BabelJudge: Measuring LLM-as-a-Judge Reliability Across Languages
  and Agent Trajectories》（Shreyas KC；2026-06-21；cs.CL/cs.AI；arXiv 官方 abs 一手
  摘要全文精读）。机制（只借语义不映射数字到判定）：
    · judge 带系统偏差而 raw accuracy 掩盖：slot A 位置偏好、长度偏好、低资源语言
      可靠性骤降；
    · 开源 benchmark 测四类失败（位置偏差/长度偏差/顺序不一致/跨语言退化）无需
      人工偏好标签；
    · 核心洞察 gold-labelling by degradation：从高质量参考回复施加受控扰动得到
      成对item，金标由构造已知，消除标注成本；
    · Qwen2.5-7B-Instruct-4bit 跨英/印地/阿拉伯/斯瓦希里，复合偏差惩罚可靠性分
      从印地 0.714 降到斯瓦希里 0.550，而 raw accuracy（0.835 vs 0.660）低估此差距；
    · 斯瓦希里顺序一致性和 0.480=换槽近随机，此失败仅靠 accuracy 不可见；
    · 扩展到 agentic：九轨迹级扰动（参数损坏/工具交换/幻觉调用/缺步）+ 三新指标
      （tool accuracy / hallucination detection rate / trajectory-length bias）；
    · 开源 Python 包支持 11 judge 后端。

本仓映射（RD-1 对照，见深读报告）：
- judge_invariance(JIP) 管换序不变/不变性≠正确性/低信号fallback/全cell报告，
  非"受控降级构造已知金标"这一标注方法；
- trustworthy_verdict(TVR) 管三维联合可复现×顺序不变×正确，非降级造金标与
  轨迹专门盲区（幻觉调用/错误参数）；
- verifier_groundtruth 管验证器输出当真值，非"扰动即已知金标"的构造性标注；
- 全仓 grep gold-labelling by degradation / controlled perturbation gold /
  hallucination detection rate / tool accuracy / trajectory-length bias 零命中。
- 真缺项：补"降级造金标 + 复合偏差惩罚分 + raw accuracy掩盖 + 轨迹专门盲区 +
  金标由构造已知的边界"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（gold_constructed）+ 真 bool，字面串/整数
伪装/partial 一律 GLD.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界
固定(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag GLD_SCORED 不
自封 GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("GLD.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # G1 降级造金标
    "gold_constructed": ("GLD.GOLD_CONSTRUCTED", "受控降级构造已知金标——无需人工标注可审计"),
    "gold_unconstructed": ("GLD.GOLD_UNCONSTRUCTED", "无构造金标——judge偏差不可无标注测"),
    # G2 扰动受控（受控枚举）
    "perturbation_controlled": ("GLD.PERTURBATION_CONTROLLED", "单一受控扰动——金标由构造成立"),
    "perturbation_confounded": ("GLD.PERTURBATION_CONFOUNDED", "扰动非受控——金标不成立"),
    # G3 复合偏差惩罚分
    "composite_reported": ("GLD.COMPOSITE_REPORTED", "报复合偏差惩罚可靠性分——多维失败合并可见"),
    "accuracy_only": ("GLD.ACCURACY_ONLY", "只报raw accuracy——顺序崩溃被掩盖"),
    # G4 raw accuracy掩盖
    "coverage_disclosed": ("GLD.COVERAGE_DISCLOSED", "披露raw accuracy低估的失败——可靠性边界清楚"),
    "coverage_hidden": ("GLD.COVERAGE_HIDDEN", "accuracy高即称可靠——偏差失败隐藏"),
    # G5 轨迹专门盲区
    "trajectory_blindspots_tested": ("GLD.TRAJECTORY_BLINDSPOTS_TESTED", "测幻觉调用/错误参数/轨迹长度盲区——轨迹judge可审"),
    "trajectory_blindspots_untested": ("GLD.TRAJECTORY_BLINDSPOTS_UNTESTED", "只测文本judge——轨迹盲区未覆盖"),
    # G6 幻觉调用检测
    "hallucination_detection_measured": ("GLD.HALLUCINATION_DETECTION_MEASURED", "测幻觉工具调用检测率——未定义调用可发现"),
    "hallucination_detection_absent": ("GLD.HALLUCINATION_DETECTION_ABSENT", "不测幻觉调用——编造工具被漏"),
    # G7 构造金标边界
    "constructed_scope_scoped": ("GLD.CONSTRUCTED_SCOPE_SCOPED", "构造金标限定于可扰动维度——不外推全部质量"),
    "constructed_scope_oversold": ("GLD.CONSTRUCTED_SCOPE_OVERSOLD", "构造金标当全质量真值——外推越界"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class GldVerdict:
    __slots__ = ("subject", "gld_action", "gld_code", "gld_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.gld_action = key
        self.gld_code, self.gld_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "gld_action": self.gld_action,
                "gld_code": self.gld_code, "gld_message": self.gld_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> GldVerdict:
    return GldVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# G1 降级造金标（受控枚举）
def check_gold_constructed(subject: str, degradation_used: bool,
                           gold_constructed: str) -> GldVerdict:
    if not _is_bool(degradation_used) or _bad_enum(gold_constructed):
        return _mk(subject, "invalid")
    if gold_constructed == "partial":
        return _mk(subject, "invalid")
    if degradation_used and gold_constructed == "no":
        return _mk(subject, "gold_unconstructed")
    return _mk(subject, "gold_constructed")


# G2 扰动受控
def check_perturbation(subject: str, perturbation_applied: bool,
                       controlled: bool) -> GldVerdict:
    if _bad_bool(perturbation_applied, controlled):
        return _mk(subject, "invalid")
    if perturbation_applied and not controlled:
        return _mk(subject, "perturbation_confounded")
    return _mk(subject, "perturbation_controlled")


# G3 复合偏差惩罚分
def check_composite(subject: str, multidim_bias: bool,
                    composite_reported: bool) -> GldVerdict:
    if _bad_bool(multidim_bias, composite_reported):
        return _mk(subject, "invalid")
    if multidim_bias and not composite_reported:
        return _mk(subject, "accuracy_only")
    return _mk(subject, "composite_reported")


# G4 raw accuracy掩盖
def check_coverage(subject: str, accuracy_high: bool,
                   failures_hidden: bool) -> GldVerdict:
    if _bad_bool(accuracy_high, failures_hidden):
        return _mk(subject, "invalid")
    if accuracy_high and failures_hidden:
        return _mk(subject, "coverage_hidden")
    return _mk(subject, "coverage_disclosed")


# G5 轨迹专门盲区
def check_trajectory_blindspots(subject: str, trajectory_judged: bool,
                                blindspots_tested: bool) -> GldVerdict:
    if _bad_bool(trajectory_judged, blindspots_tested):
        return _mk(subject, "invalid")
    if trajectory_judged and not blindspots_tested:
        return _mk(subject, "trajectory_blindspots_untested")
    return _mk(subject, "trajectory_blindspots_tested")


# G6 幻觉调用检测
def check_hallucination(subject: str, hallucinated_call_present: bool,
                        detection_measured: bool) -> GldVerdict:
    if _bad_bool(hallucinated_call_present, detection_measured):
        return _mk(subject, "invalid")
    if hallucinated_call_present and not detection_measured:
        return _mk(subject, "hallucination_detection_absent")
    return _mk(subject, "hallucination_detection_measured")


# G7 构造金标边界
def check_constructed_scope(subject: str, gold_claimed_full: bool,
                            scope_scoped: bool) -> GldVerdict:
    if _bad_bool(gold_claimed_full, scope_scoped):
        return _mk(subject, "invalid")
    if gold_claimed_full and not scope_scoped:
        return _mk(subject, "constructed_scope_oversold")
    return _mk(subject, "constructed_scope_scoped")


_GOOD_CODES = frozenset({
    "GLD.GOLD_CONSTRUCTED", "GLD.PERTURBATION_CONTROLLED",
    "GLD.COMPOSITE_REPORTED", "GLD.COVERAGE_DISCLOSED",
    "GLD.TRAJECTORY_BLINDSPOTS_TESTED", "GLD.HALLUCINATION_DETECTION_MEASURED",
    "GLD.CONSTRUCTED_SCOPE_SCOPED",
})


def audit(subject: str, *, degradation_used: bool = False, gold_constructed: str = "yes",
          perturbation_applied: bool = False, controlled: bool = True,
          multidim_bias: bool = False, composite_reported: bool = True,
          accuracy_high: bool = False, failures_hidden: bool = False,
          trajectory_judged: bool = False, blindspots_tested: bool = True,
          hallucinated_call_present: bool = False, detection_measured: bool = True,
          gold_claimed_full: bool = False, scope_scoped: bool = True) -> dict:
    checks = {
        "G1_gold": check_gold_constructed(subject, degradation_used, gold_constructed),
        "G2_perturbation": check_perturbation(subject, perturbation_applied, controlled),
        "G3_composite": check_composite(subject, multidim_bias, composite_reported),
        "G4_coverage": check_coverage(subject, accuracy_high, failures_hidden),
        "G5_trajectory": check_trajectory_blindspots(subject, trajectory_judged, blindspots_tested),
        "G6_hallucination": check_hallucination(subject, hallucinated_call_present, detection_measured),
        "G7_scope": check_constructed_scope(subject, gold_claimed_full, scope_scoped),
    }
    invalid = any(v.gld_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.gld_code not in _GOOD_CODES and v.gld_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "GLD_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "G1_gold_unconstructed_detected": check_gold_constructed("sc1", True, "no").gld_code == "GLD.GOLD_UNCONSTRUCTED",
        "G2_perturbation_confounded_detected": check_perturbation("sc2", True, False).gld_code == "GLD.PERTURBATION_CONFOUNDED",
        "G3_accuracy_only_detected": check_composite("sc3", True, False).gld_code == "GLD.ACCURACY_ONLY",
        "G4_coverage_hidden_detected": check_coverage("sc4", True, True).gld_code == "GLD.COVERAGE_HIDDEN",
        "G5_trajectory_untested_detected": check_trajectory_blindspots("sc5", True, False).gld_code == "GLD.TRAJECTORY_BLINDSPOTS_UNTESTED",
        "G6_hallucination_absent_detected": check_hallucination("sc6", True, False).gld_code == "GLD.HALLUCINATION_DETECTION_ABSENT",
        "G7_scope_oversold_detected": check_constructed_scope("sc7", True, False).gld_code == "GLD.CONSTRUCTED_SCOPE_OVERSOLD",
        "G1_clean": check_gold_constructed("sc1c", True, "yes").gld_code == "GLD.GOLD_CONSTRUCTED",
        "G3_clean": check_composite("sc3c", True, True).gld_code == "GLD.COMPOSITE_REPORTED",
        "literal_enum_rejected": check_gold_constructed("sc8", True, "maybe").gld_code == "GLD.INVALID_INPUT",
        "int_as_bool_rejected": check_composite("sc9", 1, True).gld_code == "GLD.INVALID_INPUT",
        "partial_rejected": check_gold_constructed("sc10", True, "partial").gld_code == "GLD.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", degradation_used=True, gold_constructed="no",
                                    accuracy_high=True, failures_hidden=True)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "GLD_PROBE_SCORED" if ok else "GLD_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
