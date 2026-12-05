"""评估契约敏感性与范围证书体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第一百二十轮；arXiv 官方 abs 一手摘要精读，见
CONTRACT_EXPLICIT_EVALUATION_DEEP_READ_20261203.md）：

- arXiv:2611.22665《Contract-Explicit Evaluation: From Auditing Learned Readers to
  Scoped Certificates》（Hao Lu/Weixing Zhu/Ruiyang Li；2026-11-17；cs.CL；50 页 4 图；
  Submitted to Applied Intelligence；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · DocRE 系统的评估读数联合依赖模型与评估契约：gold 版本、评分函数、阈值；
    · 排名跨契约反转，但没有方法确定哪些比较在反转中存活；
    · contract-explicit evaluation：预注册五步协议 Declare/Measure/Scope/Certify/Hedge，
      操作化 Kendall 秩相关的经典 concordance 分解，scope 可认证区域并给分布无关的 census certificates；
    · DocRE 审计(44 训练运行)中 scoring 维度 scope 到 census certificate(三 flagged instances，
      Clopper-Pearson 上界 0.146)，确认记录含 registered negatives，
      审计给自己的简化发现定价——calibration dial 的全部 margin 是一个撤回的 commit；
    · LLM-judge census(17 judges, 49938 battles)中 12.25% 榜单比较在预声明 split criterion 下需 hedge
      (bound 0.124; panel-robust 0.143)，探索性 two-tier 读法在 bound≤0.072 下认证 69%，
      对已发布人类标签的 validity decomposition 显示 65% 争议 battle 是 judge error 非歧义；
    · cross-model certificate 在真实 confidence scores 上被撤回，failure spectrum 映射边界；
    · 核心：评估读数依赖契约，排名跨契约反转，须声明契约、scope 可认证区域、hedge 不可认证比较、
      并把争议归因到 judge error vs 真正歧义。

本仓映射（RD-1 对照，见深读报告）：
- criteria_alignment(CAP) 管判据来源与忠实，非"评估契约(gold/评分/阈值)反转与 scoping"；
- benchmark_claim(BCP) 管主张匹配任务/截止/盲重标，非"哪些比较在契约反转中存活"；
- gauge_ranking_validity(GAG) 管用户模拟闸门锚定，非"分布无关 census certificate 与 hedge"；
- 全仓 grep evaluation contract / scoped certificate / hedge comparison / concordance decomposition
  / judge error vs ambiguity 零命中。
- 真缺项：补"契约显式声明 + 跨契约排序反转 + 存活比较 + certifiable 范围 + hedge +
  争议归因 + 证书撤回条件"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（contract_scope）+ 真 bool，字面串/整数伪装/
partial 一律 CEV.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag CEV_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("CEV.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # V1 契约显式声明
    "contract_declared": ("CEV.CONTRACT_DECLARED", "声明gold/评分/阈值契约——读数条件可查"),
    "contract_implicit": ("CEV.CONTRACT_IMPLICIT", "契约隐含——反转来源不可查"),
    # V2 跨契约排序反转
    "reversal_measured": ("CEV.REVERSAL_MEASURED", "测跨契约排序反转——反转幅度可见"),
    "single_contract": ("CEV.SINGLE_CONTRACT", "只报单契约——反转被掩盖"),
    # V3 存活比较
    "survivors_identified": ("CEV.SURVIVORS_IDENTIFIED", "识别跨契约存活比较——稳固结论可分离"),
    "survivors_unknown": ("CEV.SURVIVORS_UNKNOWN", "不识别存活比较——反转中结论不可分"),
    # V4 certifiable 范围（受控枚举）
    "scope_certified": ("CEV.SCOPE_CERTIFIED", "scope可认证区域给证书——可认证边界清楚"),
    "scope_unbounded": ("CEV.SCOPE_UNBOUNDED", "不scope范围——全域结论过度主张"),
    # V5 hedge 机制
    "hedge_applied": ("CEV.HEDGE_APPLIED", "对不可认证比较hedge——不确证不硬断"),
    "hedge_absent": ("CEV.HEDGE_ABSENT", "无hedge——争议比较被强行定论"),
    # V6 争议归因
    "error_vs_ambiguity": ("CEV.ERROR_VS_AMBIGUITY", "争议归因judge error vs歧义——来源可分"),
    "ambiguity_assumed": ("CEV.AMBIGUITY_ASSUMED", "争议当固有歧义——judge error被掩盖"),
    # V7 证书撤回条件
    "withdrawal_conditions": ("CEV.WITHDRAWAL_CONDITIONS", "声明证书撤回条件——失败谱系映射边界"),
    "certificate_unconditional": ("CEV.CERTIFICATE_UNCONDITIONAL", "证书无条件——撤回条件未知"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class CevVerdict:
    __slots__ = ("subject", "cev_action", "cev_code", "cev_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.cev_action = key
        self.cev_code, self.cev_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "cev_action": self.cev_action,
                "cev_code": self.cev_code, "cev_message": self.cev_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> CevVerdict:
    return CevVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# V1 契约显式声明
def check_contract_declared(subject: str, reading_reported: bool,
                            contract_declared: bool) -> CevVerdict:
    if _bad_bool(reading_reported, contract_declared):
        return _mk(subject, "invalid")
    if reading_reported and not contract_declared:
        return _mk(subject, "contract_implicit")
    return _mk(subject, "contract_declared")


# V2 跨契约排序反转
def check_reversal(subject: str, multiple_contracts: bool,
                   reversal_measured: bool) -> CevVerdict:
    if _bad_bool(multiple_contracts, reversal_measured):
        return _mk(subject, "invalid")
    if multiple_contracts and not reversal_measured:
        return _mk(subject, "single_contract")
    return _mk(subject, "reversal_measured")


# V3 存活比较
def check_survivors(subject: str, reversal_found: bool,
                    identified: bool) -> CevVerdict:
    if _bad_bool(reversal_found, identified):
        return _mk(subject, "invalid")
    if reversal_found and not identified:
        return _mk(subject, "survivors_unknown")
    return _mk(subject, "survivors_identified")


# V4 certifiable 范围（受控枚举）
def check_scope(subject: str, certificate_claimed: bool,
                contract_scope: str) -> CevVerdict:
    if not _is_bool(certificate_claimed) or _bad_enum(contract_scope):
        return _mk(subject, "invalid")
    if contract_scope == "partial":
        return _mk(subject, "invalid")
    if certificate_claimed and contract_scope == "no":
        return _mk(subject, "scope_unbounded")
    return _mk(subject, "scope_certified")


# V5 hedge 机制
def check_hedge(subject: str, contested_comparisons: bool,
                hedged: bool) -> CevVerdict:
    if _bad_bool(contested_comparisons, hedged):
        return _mk(subject, "invalid")
    if contested_comparisons and not hedged:
        return _mk(subject, "hedge_absent")
    return _mk(subject, "hedge_applied")


# V6 争议归因
def check_error_vs_ambiguity(subject: str, contested: bool,
                             decomposed: bool) -> CevVerdict:
    if _bad_bool(contested, decomposed):
        return _mk(subject, "invalid")
    if contested and not decomposed:
        return _mk(subject, "ambiguity_assumed")
    return _mk(subject, "error_vs_ambiguity")


# V7 证书撤回条件
def check_withdrawal(subject: str, certificate_issued: bool,
                     conditions_declared: bool) -> CevVerdict:
    if _bad_bool(certificate_issued, conditions_declared):
        return _mk(subject, "invalid")
    if certificate_issued and not conditions_declared:
        return _mk(subject, "certificate_unconditional")
    return _mk(subject, "withdrawal_conditions")


_GOOD_CODES = frozenset({
    "CEV.CONTRACT_DECLARED", "CEV.REVERSAL_MEASURED",
    "CEV.SURVIVORS_IDENTIFIED", "CEV.SCOPE_CERTIFIED",
    "CEV.HEDGE_APPLIED", "CEV.ERROR_VS_AMBIGUITY",
    "CEV.WITHDRAWAL_CONDITIONS",
})


def audit(subject: str, *, reading_reported: bool = True, contract_declared: bool = True,
          multiple_contracts: bool = True, reversal_measured: bool = True,
          reversal_found: bool = True, identified: bool = True,
          certificate_claimed: bool = True, contract_scope: str = "yes",
          contested_comparisons: bool = True, hedged: bool = True,
          contested: bool = True, decomposed: bool = True,
          certificate_issued: bool = True, conditions_declared: bool = True) -> dict:
    checks = {
        "V1_contract_declared": check_contract_declared(subject, reading_reported, contract_declared),
        "V2_reversal": check_reversal(subject, multiple_contracts, reversal_measured),
        "V3_survivors": check_survivors(subject, reversal_found, identified),
        "V4_scope": check_scope(subject, certificate_claimed, contract_scope),
        "V5_hedge": check_hedge(subject, contested_comparisons, hedged),
        "V6_error_vs_ambiguity": check_error_vs_ambiguity(subject, contested, decomposed),
        "V7_withdrawal": check_withdrawal(subject, certificate_issued, conditions_declared),
    }
    invalid = any(v.cev_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.cev_code not in _GOOD_CODES and v.cev_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CEV_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "V1_contract_implicit_detected": check_contract_declared("sc1", True, False).cev_code == "CEV.CONTRACT_IMPLICIT",
        "V2_single_contract_detected": check_reversal("sc2", True, False).cev_code == "CEV.SINGLE_CONTRACT",
        "V3_survivors_unknown_detected": check_survivors("sc3", True, False).cev_code == "CEV.SURVIVORS_UNKNOWN",
        "V4_scope_unbounded_detected": check_scope("sc4", True, "no").cev_code == "CEV.SCOPE_UNBOUNDED",
        "V5_hedge_absent_detected": check_hedge("sc5", True, False).cev_code == "CEV.HEDGE_ABSENT",
        "V6_ambiguity_assumed_detected": check_error_vs_ambiguity("sc6", True, False).cev_code == "CEV.AMBIGUITY_ASSUMED",
        "V7_certificate_unconditional_detected": check_withdrawal("sc7", True, False).cev_code == "CEV.CERTIFICATE_UNCONDITIONAL",
        "V1_clean": check_contract_declared("sc1c", True, True).cev_code == "CEV.CONTRACT_DECLARED",
        "V2_clean": check_reversal("sc2c", True, True).cev_code == "CEV.REVERSAL_MEASURED",
        "literal_enum_rejected": check_scope("sc8", True, "maybe").cev_code == "CEV.INVALID_INPUT",
        "int_as_bool_rejected": check_contract_declared("sc9", 1, True).cev_code == "CEV.INVALID_INPUT",
        "partial_rejected": check_scope("sc10", True, "partial").cev_code == "CEV.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", contract_declared=False, reversal_measured=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CEV_PROBE_SCORED" if ok else "CEV_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
