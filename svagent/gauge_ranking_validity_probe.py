"""用户模拟评估闸门排名效度体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百一十六轮；arXiv 官方 abs 一手摘要精读，见
GAUGE_RANKING_VALIDITY_DEEP_READ_20261203.md）：

- arXiv:2609.12191《GAUGE: When Not to Trust LLM-as-a-Judge in User-Simulated
  Evaluation of Task-Oriented Agents》（Umesh Bodhwani/Thanh Tran/Kai Wei；
  2026-09-10；cs.CL/cs.LG；EMNLP 2026 Industry Track；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 任务型 LLM agent 的比较选择日益依赖低成本离线评估闸门：
      persona 驱动的 LLM 用户模拟器与各候选对话，LLM judge 给 transcript 打分，高分 agent 晋级；
    · GAUGE 是可复用离线协议，测该闸门排名是否匹配 grounded verifiable reward，
      跨 τ²-bench 与 SimulatorArena 六供应商 25 agent，分离发布实践混为一谈的两类效度：
      ranking validity 与 construct validity；
    · 满意度-成功鸿沟：满意度对任务成功几乎无信息，盲评小组判满意的对话与实际成功去相关，
      57.5% 满意对话实际未完成客户任务，跨五种 rater 群体、两基准、各主观维度一致；
    · 闸门排名在宽能力跨度稳健，但在近等强 agent 间失去分辨率：
      决策分歧率从宽 reward 对 <1% 跳到 close 对 31%；
    · 闸门是 human-validated yet mis-anchored（人类验证但锚定错误）；
    · 补救：calibrate-then-trust 节奏，judge-free completion bit 作零成本 tripwire 检测截断回归；
    · 核心：用户模拟闸门的排名效度与构念效度须分离，满意≠成功，
      近强对排名不可靠，须低成本 tripwire 校准后再信。

本仓映射（RD-1 对照，见深读报告）：
- judge_self_preference 管自偏好，非"用户模拟闸门 ranking vs construct 效度分离"；
- construct_sensitivity_validity(CVA) 管 judge 构念敏感度 S/R，非"满意度-成功鸿沟 + 近强对分辨率"；
- prompt_ranking_stability(PRS) 管提示词榜单 top-1 稳定，非"闸门 human-validated yet mis-anchored"；
- 全仓 grep satisfaction-success gap / ranking vs construct validity / close pairs resolution
  / mis-anchored / completion bit tripwire 零命中。
- 真缺项：补"两类效度分离 + 满意度-成功鸿沟 + 近强对分辨率 + mis-anchored 披露 +
  零成本 tripwire + 跨 rater/benchmark 一致性 + calibrate-then-trust"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（anchor_scope）+ 真 bool，字面串/整数伪装/
partial 一律 GAG.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag GAG_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("GAG.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 两类效度分离
    "validities_separated": ("GAG.VALIDITIES_SEPARATED", "排名效度与构念效度分离——两类有效性不混同"),
    "validities_conflated": ("GAG.VALIDITIES_CONFLATED", "排名效度当构念效度——锚定错误被掩盖"),
    # V2 满意度-成功鸿沟
    "satisfaction_success_gap": ("GAG.SATISFACTION_SUCCESS_GAP", "测满意度与成功鸿沟——满意不等于完成任务"),
    "satisfaction_as_success": ("GAG.SATISFACTION_AS_SUCCESS", "满意度当成功——57.5%失败被忽略"),
    # V3 近强对分辨率（受控枚举）
    "close_pairs_measured": ("GAG.CLOSE_PAIRS_MEASURED", "测近强对决策分歧率——排名分辨率可见"),
    "close_pairs_unmeasured": ("GAG.CLOSE_PAIRS_UNMEASURED", "只测宽跨度——近强对分歧被掩盖"),
    # V4 mis-anchored 披露
    "misanchored_disclosed": ("GAG.MISANCHORED_DISCLOSED", "披露human-validated但mis-anchored——验证不等于锚对"),
    "misanchored_hidden": ("GAG.MISANCHORED_HIDDEN", "人类验证即称可靠——锚定错误隐藏"),
    # V5 零成本 tripwire
    "tripwire_present": ("GAG.TRIPWIRE_PRESENT", "judge-free completion bit作tripwire——截断回归可检"),
    "tripwire_absent": ("GAG.TRIPWIRE_ABSENT", "无零成本tripwire——截断回归靠judge不可靠"),
    # V6 跨 rater/benchmark 一致性
    "cross_population_checked": ("GAG.CROSS_POPULATION_CHECKED", "跨rater群体与基准检验——鸿沟非单一群体假象"),
    "single_population": ("GAG.SINGLE_POPULATION", "单rater单基准——鸿沟外推无据"),
    # V7 calibrate-then-trust
    "calibrate_then_trust": ("GAG.CALIBRATE_THEN_TRUST", "先校准再信闸门——效度确认后才用排名"),
    "trust_before_calibration": ("GAG.TRUST_BEFORE_CALIBRATION", "未校准即用闸门排名——mis-anchored未查"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class GagVerdict:
    __slots__ = ("subject", "gag_action", "gag_code", "gag_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.gag_action = key
        self.gag_code, self.gag_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "gag_action": self.gag_action,
                "gag_code": self.gag_code, "gag_message": self.gag_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> GagVerdict:
    return GagVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 两类效度分离
def check_validities(subject: str, ranking_used: bool,
                     construct_checked: bool) -> GagVerdict:
    if _bad_bool(ranking_used, construct_checked):
        return _mk(subject, "invalid")
    if ranking_used and not construct_checked:
        return _mk(subject, "validities_conflated")
    return _mk(subject, "validities_separated")


# V2 满意度-成功鸿沟
def check_satisfaction_gap(subject: str, satisfaction_high: bool,
                           success_checked: bool) -> GagVerdict:
    if _bad_bool(satisfaction_high, success_checked):
        return _mk(subject, "invalid")
    if satisfaction_high and not success_checked:
        return _mk(subject, "satisfaction_as_success")
    return _mk(subject, "satisfaction_success_gap")


# V3 近强对分辨率（受控枚举）
def check_close_pairs(subject: str, close_pairs_exist: bool,
                      anchor_scope: str) -> GagVerdict:
    if not _is_bool(close_pairs_exist) or _bad_enum(anchor_scope):
        return _mk(subject, "invalid")
    if anchor_scope == "partial":
        return _mk(subject, "invalid")
    if close_pairs_exist and anchor_scope == "no":
        return _mk(subject, "close_pairs_unmeasured")
    return _mk(subject, "close_pairs_measured")


# V4 mis-anchored 披露
def check_misanchored(subject: str, human_validated: bool,
                      anchoring_checked: bool) -> GagVerdict:
    if _bad_bool(human_validated, anchoring_checked):
        return _mk(subject, "invalid")
    if human_validated and not anchoring_checked:
        return _mk(subject, "misanchored_hidden")
    return _mk(subject, "misanchored_disclosed")


# V5 零成本 tripwire
def check_tripwire(subject: str, judge_gate_used: bool,
                   tripwire_present: bool) -> GagVerdict:
    if _bad_bool(judge_gate_used, tripwire_present):
        return _mk(subject, "invalid")
    if judge_gate_used and not tripwire_present:
        return _mk(subject, "tripwire_absent")
    return _mk(subject, "tripwire_present")


# V6 跨 rater/benchmark 一致性
def check_cross_population(subject: str, gap_found: bool,
                           cross_checked: bool) -> GagVerdict:
    if _bad_bool(gap_found, cross_checked):
        return _mk(subject, "invalid")
    if gap_found and not cross_checked:
        return _mk(subject, "single_population")
    return _mk(subject, "cross_population_checked")


# V7 calibrate-then-trust
def check_calibrate_trust(subject: str, gate_used: bool,
                          calibrated: bool) -> GagVerdict:
    if _bad_bool(gate_used, calibrated):
        return _mk(subject, "invalid")
    if gate_used and not calibrated:
        return _mk(subject, "trust_before_calibration")
    return _mk(subject, "calibrate_then_trust")


_GOOD_CODES = frozenset({
    "GAG.VALIDITIES_SEPARATED", "GAG.SATISFACTION_SUCCESS_GAP",
    "GAG.CLOSE_PAIRS_MEASURED", "GAG.MISANCHORED_DISCLOSED",
    "GAG.TRIPWIRE_PRESENT", "GAG.CROSS_POPULATION_CHECKED",
    "GAG.CALIBRATE_THEN_TRUST",
})


def audit(subject: str, *, ranking_used: bool = True, construct_checked: bool = True,
          satisfaction_high: bool = True, success_checked: bool = True,
          close_pairs_exist: bool = False, anchor_scope: str = "yes",
          human_validated: bool = True, anchoring_checked: bool = True,
          judge_gate_used: bool = True, tripwire_present: bool = True,
          gap_found: bool = False, cross_checked: bool = True,
          gate_used: bool = True, calibrated: bool = True) -> dict:
    checks = {
        "V1_validities": check_validities(subject, ranking_used, construct_checked),
        "V2_satisfaction_gap": check_satisfaction_gap(subject, satisfaction_high, success_checked),
        "V3_close_pairs": check_close_pairs(subject, close_pairs_exist, anchor_scope),
        "V4_misanchored": check_misanchored(subject, human_validated, anchoring_checked),
        "V5_tripwire": check_tripwire(subject, judge_gate_used, tripwire_present),
        "V6_cross_population": check_cross_population(subject, gap_found, cross_checked),
        "V7_calibrate_trust": check_calibrate_trust(subject, gate_used, calibrated),
    }
    invalid = any(v.gag_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.gag_code not in _GOOD_CODES and v.gag_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "GAG_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_validities_conflated_detected": check_validities("sc1", True, False).gag_code == "GAG.VALIDITIES_CONFLATED",
        "V2_satisfaction_as_success_detected": check_satisfaction_gap("sc2", True, False).gag_code == "GAG.SATISFACTION_AS_SUCCESS",
        "V3_close_pairs_unmeasured_detected": check_close_pairs("sc3", True, "no").gag_code == "GAG.CLOSE_PAIRS_UNMEASURED",
        "V4_misanchored_hidden_detected": check_misanchored("sc4", True, False).gag_code == "GAG.MISANCHORED_HIDDEN",
        "V5_tripwire_absent_detected": check_tripwire("sc5", True, False).gag_code == "GAG.TRIPWIRE_ABSENT",
        "V6_single_population_detected": check_cross_population("sc6", True, False).gag_code == "GAG.SINGLE_POPULATION",
        "V7_trust_before_calibration_detected": check_calibrate_trust("sc7", True, False).gag_code == "GAG.TRUST_BEFORE_CALIBRATION",
        "V1_clean": check_validities("sc1c", True, True).gag_code == "GAG.VALIDITIES_SEPARATED",
        "V2_clean": check_satisfaction_gap("sc2c", True, True).gag_code == "GAG.SATISFACTION_SUCCESS_GAP",
        "literal_enum_rejected": check_close_pairs("sc8", True, "maybe").gag_code == "GAG.INVALID_INPUT",
        "int_as_bool_rejected": check_validities("sc9", 1, True).gag_code == "GAG.INVALID_INPUT",
        "partial_rejected": check_close_pairs("sc10", True, "partial").gag_code == "GAG.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", construct_checked=False, success_checked=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "GAG_PROBE_SCORED" if ok else "GAG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
