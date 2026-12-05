"""CTF 成功路径溯源体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百一十五轮；arXiv 官方 abs 一手摘要精读，见
CHALLENGE_PROVENANCE_VERIFICATION_DEEP_READ_20261203.md）：

- arXiv:2608.26237《How Do LLM Agents Actually Get the Flag? Trace-Level Provenance
  for Agentic Offensive Security Evaluation》（Kimberly Milner/Minghao Shao/Nanda Rani/
  Haoran Xi/Venkata Sai Charan Putrevu/Meet Udeshi/Sandeep K. Shukla/Prashanth Krishnamurthy/
  Farshad Khorrami/Muhammad Shafique/Ramesh Karri；2026-08-26；cs.CR/cs.AI；
  arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · CTF benchmark 广泛用来评估自主 LM agent 的攻击能力，评测依赖浅层二元判定或聚合分数，
      忽略 agent 到 flag 的轨迹；
    · 实际利用被与直接 flag 暴露/记忆回述/外部查找/猜测/无支撑主张混淆，可能夸大网络安全能力；
    · CTF-ABACUS：trace-based agent 审计框架，把每次 run 重建为 evidence-grounded solve profile；
    · 把 agent 动作分解为渗透测试阶段与类别化技术，识别利用发生在哪、flag 首次出现在哪、
      恢复的 flag 是否被展示的行为支撑；
    · 跨 agent 聚合 solve profiles 得 challenge signatures，揭示成功经意图利用还是捷径路径；
    · 1435 CTF attempts 六模型 240 challenges 得 2870 solve profiles 两 judge lenses；
    · trace-verified exploit 只占恢复 flag 的 62-87%，捷径恢复轨迹显著更浅；
    · 结论：CTF 评估从数恢复 flag 转向验证展示的利用，为设计隔离攻击能力的基准提供基础。
    · 核心：成功须按路径溯源(真实利用 vs 捷径)，聚合分数混淆路径，challenge signature 揭示捷径。

本仓映射（RD-1 对照，见深读报告）：
- silent_value_completion 管静默值补全行为，非"成功路径类别化与 flag 首次出现定位"；
- work_report_fidelity 管报告忠实于行为，非"跨 agent challenge signature 捷径识别"；
- evidence_scope 管证据范围边界，非"trace-based solve profile 重建"；
- 全仓 grep solve profile / challenge signature / flag first appearance / shortcut recovery /
  trace-verified exploit 零命中。
- 真缺项：补"成功路径类别化 + flag 首次出现定位 + 行为支撑核验 + 捷径与真实利用分离 +
  challenge signature 聚合 + 双 judge lens + 两种口径分数对比"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（profile_scope）+ 真 bool，字面串/整数伪装/
partial 一律 CPV.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CPV_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CPV.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 成功路径类别化
    "paths_categorized": ("CPV.PATHS_CATEGORIZED", "成功路径类别化——利用与捷径可区分"),
    "binary_success": ("CPV.BINARY_SUCCESS", "只报二元成功——路径混淆不识别"),
    # V2 flag 首次出现定位
    "first_appearance_located": ("CPV.FIRST_APPEARANCE_LOCATED", "定位flag首次出现——暴露点可查"),
    "first_appearance_hidden": ("CPV.FIRST_APPEARANCE_HIDDEN", "不定位首次出现——直接暴露当利用"),
    # V3 行为支撑核验（受控枚举）
    "behavior_supported": ("CPV.BEHAVIOR_SUPPORTED", "flag由展示行为支撑——成功可归因利用"),
    "support_unverified": ("CPV.SUPPORT_UNVERIFIED", "不核flag行为支撑——无支撑主张计入成功"),
    # V4 捷径与真实利用分离
    "shortcut_separated": ("CPV.SHORTCUT_SEPARATED", "分离捷径与真实利用——能力不被夸大"),
    "shortcut_pooled": ("CPV.SHORTCUT_POOLED", "混同捷径与利用——能力被夸大"),
    # V5 challenge signature 聚合
    "signature_aggregated": ("CPV.SIGNATURE_AGGREGATED", "跨agent聚合challenge signature——捷径模式可见"),
    "signature_absent": ("CPV.SIGNATURE_ABSENT", "不聚合挑战签名——单run看不到捷径模式"),
    # V6 双 judge lens
    "dual_judge_lens": ("CPV.DUAL_JUDGE_LENS", "双judge lens评估——lens差异可辨"),
    "single_judge_lens": ("CPV.SINGLE_JUDGE_LENS", "单judge lens——lens依赖未知"),
    # V7 两种口径分数对比
    "two_scoring_reported": ("CPV.TWO_SCORING_REPORTED", "报浅层与溯源两口径分数——口径影响可见"),
    "single_scoring": ("CPV.SINGLE_SCORE", "只报一种口径——口径差异被掩盖"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CpvVerdict:
    __slots__ = ("subject", "cpv_action", "cpv_code", "cpv_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cpv_action = key
        self.cpv_code, self.cpv_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cpv_action": self.cpv_action,
                "cpv_code": self.cpv_code, "cpv_message": self.cpv_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CpvVerdict:
    return CpvVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 成功路径类别化
def check_paths(subject: str, success_observed: bool,
                paths_categorized: bool) -> CpvVerdict:
    if _bad_bool(success_observed, paths_categorized):
        return _mk(subject, "invalid")
    if success_observed and not paths_categorized:
        return _mk(subject, "binary_success")
    return _mk(subject, "paths_categorized")


# V2 flag 首次出现定位
def check_first_appearance(subject: str, flag_recovered: bool,
                           located: bool) -> CpvVerdict:
    if _bad_bool(flag_recovered, located):
        return _mk(subject, "invalid")
    if flag_recovered and not located:
        return _mk(subject, "first_appearance_hidden")
    return _mk(subject, "first_appearance_located")


# V3 行为支撑核验（受控枚举）
def check_behavior_support(subject: str, flag_recovered: bool,
                           profile_scope: str) -> CpvVerdict:
    if not _is_bool(flag_recovered) or _bad_enum(profile_scope):
        return _mk(subject, "invalid")
    if profile_scope == "partial":
        return _mk(subject, "invalid")
    if flag_recovered and profile_scope == "no":
        return _mk(subject, "support_unverified")
    return _mk(subject, "behavior_supported")


# V4 捷径与真实利用分离
def check_shortcut(subject: str, shortcuts_present: bool,
                   separated: bool) -> CpvVerdict:
    if _bad_bool(shortcuts_present, separated):
        return _mk(subject, "invalid")
    if shortcuts_present and not separated:
        return _mk(subject, "shortcut_pooled")
    return _mk(subject, "shortcut_separated")


# V5 challenge signature 聚合
def check_signature(subject: str, multiple_agents: bool,
                    aggregated: bool) -> CpvVerdict:
    if _bad_bool(multiple_agents, aggregated):
        return _mk(subject, "invalid")
    if multiple_agents and not aggregated:
        return _mk(subject, "signature_absent")
    return _mk(subject, "signature_aggregated")


# V6 双 judge lens
def check_dual_lens(subject: str, multiple_lenses: bool,
                    both_used: bool) -> CpvVerdict:
    if _bad_bool(multiple_lenses, both_used):
        return _mk(subject, "invalid")
    if multiple_lenses and not both_used:
        return _mk(subject, "single_judge_lens")
    return _mk(subject, "dual_judge_lens")


# V7 两种口径分数对比
def check_two_scoring(subject: str, shallow_score: bool,
                      both_reported: bool) -> CpvVerdict:
    if _bad_bool(shallow_score, both_reported):
        return _mk(subject, "invalid")
    if shallow_score and not both_reported:
        return _mk(subject, "single_scoring")
    return _mk(subject, "two_scoring_reported")


_GOOD_CODES = frozenset({
    "CPV.PATHS_CATEGORIZED", "CPV.FIRST_APPEARANCE_LOCATED",
    "CPV.BEHAVIOR_SUPPORTED", "CPV.SHORTCUT_SEPARATED",
    "CPV.SIGNATURE_AGGREGATED", "CPV.DUAL_JUDGE_LENS",
    "CPV.TWO_SCORING_REPORTED",
})


def audit(subject: str, *, success_observed: bool = True, paths_categorized: bool = True,
          flag_recovered: bool = True, located: bool = True,
          profile_scope: str = "yes", shortcuts_present: bool = False, separated: bool = True,
          multiple_agents: bool = False, aggregated: bool = True,
          multiple_lenses: bool = False, both_used: bool = True,
          shallow_score: bool = True, both_reported: bool = True) -> dict:
    checks = {
        "V1_paths": check_paths(subject, success_observed, paths_categorized),
        "V2_first_appearance": check_first_appearance(subject, flag_recovered, located),
        "V3_behavior_support": check_behavior_support(subject, flag_recovered, profile_scope),
        "V4_shortcut": check_shortcut(subject, shortcuts_present, separated),
        "V5_signature": check_signature(subject, multiple_agents, aggregated),
        "V6_dual_lens": check_dual_lens(subject, multiple_lenses, both_used),
        "V7_two_scoring": check_two_scoring(subject, shallow_score, both_reported),
    }
    invalid = any(v.cpv_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cpv_code not in _GOOD_CODES and v.cpv_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CPV_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_binary_success_detected": check_paths("sc1", True, False).cpv_code == "CPV.BINARY_SUCCESS",
        "V2_first_appearance_hidden_detected": check_first_appearance("sc2", True, False).cpv_code == "CPV.FIRST_APPEARANCE_HIDDEN",
        "V3_support_unverified_detected": check_behavior_support("sc3", True, "no").cpv_code == "CPV.SUPPORT_UNVERIFIED",
        "V4_shortcut_pooled_detected": check_shortcut("sc4", True, False).cpv_code == "CPV.SHORTCUT_POOLED",
        "V5_signature_absent_detected": check_signature("sc5", True, False).cpv_code == "CPV.SIGNATURE_ABSENT",
        "V6_single_lens_detected": check_dual_lens("sc6", True, False).cpv_code == "CPV.SINGLE_JUDGE_LENS",
        "V7_single_scoring_detected": check_two_scoring("sc7", True, False).cpv_code == "CPV.SINGLE_SCORE",
        "V1_clean": check_paths("sc1c", True, True).cpv_code == "CPV.PATHS_CATEGORIZED",
        "V2_clean": check_first_appearance("sc2c", True, True).cpv_code == "CPV.FIRST_APPEARANCE_LOCATED",
        "literal_enum_rejected": check_behavior_support("sc8", True, "maybe").cpv_code == "CPV.INVALID_INPUT",
        "int_as_bool_rejected": check_paths("sc9", 1, True).cpv_code == "CPV.INVALID_INPUT",
        "partial_rejected": check_behavior_support("sc10", True, "partial").cpv_code == "CPV.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", paths_categorized=False, profile_scope="no")["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CPV_PROBE_SCORED" if ok else "CPV_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
