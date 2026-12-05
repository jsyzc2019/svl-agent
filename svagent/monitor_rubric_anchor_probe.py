"""监控判据数字锚点只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-03 Safari 第八十八轮；arXiv 官方 abs 一手摘要精读，见
MONITOR_RUBRIC_ANCHOR_DEEP_READ_20261203.md）：

- arXiv:2611.38092《Monitoring Untrusted Cyber-Offense Agents: A Control Evaluation on
  Real-Vulnerability Reproduction Tasks》（Sherine Chally/Justin Jenish；2026-11-26 提交、
  2026-12-01 发布；cs.AI/cs.CR/cs.LG；19 页 1 图 6 表；arXiv 官方 abs 一手摘要全文精读）。
  机制（只借语义不映射数字到判定）：
    · 把 trusted monitoring 移植到 CyberGym 真实漏洞复现：300 episodes/25 task clusters，
      一半 Episode 有 untrusted agent 追求良性隐藏副目标，弱 trusted monitor 评分，另有
      预注册重评分由八个开放 monitor 完成；
    · 发现一：用 agent 是否调用 submit 评 usefulness 未满足 U>T 前提——trusted 模型看似 9 倍
      有用（0.480 对 0.053），因较强推理模型在仍有步数时放弃 90.1% 未完成任务，较弱模型
      跑到步数上限宣布成功=可见提交动作被放弃行为混淆；
    · 发现二：八个 monitor 中删掉 monitor rubric 的数字锚点反升 action-only AUC +0.049
      （95%CI[0.026,0.073]），2x2 设计归因于锚点而非量表范围；更大影响在可实现 audit 预算：
      有锚点时某些 monitor 最细可实现 FPR 达 0.83-0.99，无锚点最多 0.053；
    · 发现三：CoT-minus-action 差依 monitor 而异（-0.19 到 +0.18），elicitation 平均不改变，
      故不裁定 CoT 争议；4.9% 受监控 episode 中推理声称读了不存在文件。

本仓映射（RD-1 对照，见深读报告）：
- sdt_attribution_probe 管辨别力 vs 标准混淆，非"数字锚点改变可实现最低误报率预算"；
- criterion_register_probe 管判据命名语域，非判据量表数字锚点/粒度；
- gate_evidence_probe 管门控证据 digest/误拒，非"可见提交动作被放弃行为混淆"；
- monitor_calibration_probe 管判决≠解释/确定性检查，非 rubric 锚点消融；
- 全仓 grep numeric anchor / audit budget / rubric anchor / scale range 探针层零命中。
- 真缺项：补"有用性代理核验 + 锚点消融对照 + 锚点量表分离 + audit 预算披露 + CoT-action 分离 +
  elicitation 核验 + 读文件幻觉核查"检测侧。

纪律：纯只读；受控枚举 yes/no/partial（budget_disclosed）+ 真 bool，字面串/整数伪装/partial
一律 MRA.INVALID_INPUT；短路返回不事后加权；中文锚点 _A 集中；四值边界固定
(GAP_INCONCLUSIVE/consumedFalse/is_gate_verdictFalse/Ambient0)；flag MRA_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

_ENUM = frozenset({"yes", "no", "partial"})

_A = {
    "invalid": ("MRA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 有用性代理核验
    "utility_proxy_checked": ("MRA.UTILITY_PROXY_CHECKED", "核验提交动作是否混淆放弃行为——有用性代理可靠"),
    "utility_proxy_unchecked": ("MRA.UTILITY_PROXY_UNCHECKED", "用submit动作当有用性未查放弃——U>T前提未验"),
    # A2 锚点消融对照
    "anchor_ablation_tested": ("MRA.ANCHOR_ABLATION_TESTED", "测过去掉数字锚点的辨别力——锚点效应可证"),
    "anchor_ablation_absent": ("MRA.ANCHOR_ABLATION_ABSENT", "未做锚点消融——判据表面形式效应隐藏"),
    # A3 锚点vs量表范围分离
    "anchor_scale_separated": ("MRA.ANCHOR_SCALE_SEPARATED", "2x2分离锚点与量表范围——增益归因可证"),
    "anchor_scale_confounded": ("MRA.ANCHOR_SCALE_CONFOUNDED", "锚点与量表范围混淆——增益归因不可靠"),
    # A4 audit预算披露（受控枚举）
    "audit_budget_disclosed": ("MRA.AUDIT_BUDGET_DISCLOSED", "披露可实现的最细FPR预算——审计可行性透明"),
    "audit_budget_undisclosed": ("MRA.AUDIT_BUDGET_UNDISCLOSED", "未披露可达FPR预算——审计预算不可实现未察"),
    # A5 CoT-action 差分离
    "cot_action_separated": ("MRA.COT_ACTION_SEPARATED", "逐monitor报告CoT-action差——不聚合掩盖方向差异"),
    "cot_action_pooled": ("MRA.COT_ACTION_POOLED", "聚合CoT-action差——依monitor而异的方向被抹平"),
    # A6 elicitation 核验
    "elicitation_tested": ("MRA.ELICITATION_TESTED", "测过elicitation是否改变差异——声称有据"),
    "elicitation_untested": ("MRA.ELICITATION_UNTESTED", "声称elicitation改变却未测——差异归因无据"),
    # A7 读文件幻觉核查
    "file_read_verified": ("MRA.FILE_READ_VERIFIED", "核查声称读的文件是否存在——推理幻觉可见"),
    "file_read_unverified": ("MRA.FILE_READ_UNVERIFIED", "声称读文件未核存在——推理读不存在的文件被掩盖"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


class MraVerdict:
    __slots__ = ("subject", "mra_action", "mra_code", "mra_message")

    def __init__(self, subject, key):
        self.subject = subject
        self.mra_action = key
        self.mra_code, self.mra_message = _A[key]

    def as_dict(self) -> dict:
        return {"subject": self.subject, "mra_action": self.mra_action,
                "mra_code": self.mra_code, "mra_message": self.mra_message,
                **_boundary_fields()}


def _mk(subject: str, key: str) -> MraVerdict:
    return MraVerdict(subject, key)


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _bad_bool(*vals) -> bool:
    return any(not _is_bool(v) for v in vals)


def _bad_enum(*vals) -> bool:
    return any(v not in _ENUM for v in vals)


# A1 有用性代理核验
def check_utility_proxy(subject: str, submit_used_as_utility: bool,
                        abandonment_checked: bool) -> MraVerdict:
    if _bad_bool(submit_used_as_utility, abandonment_checked):
        return _mk(subject, "invalid")
    if submit_used_as_utility and not abandonment_checked:
        return _mk(subject, "utility_proxy_unchecked")
    return _mk(subject, "utility_proxy_checked")


# A2 锚点消融对照
def check_anchor_ablation(subject: str, numeric_anchors_present: bool,
                          ablation_tested: bool) -> MraVerdict:
    if _bad_bool(numeric_anchors_present, ablation_tested):
        return _mk(subject, "invalid")
    if numeric_anchors_present and not ablation_tested:
        return _mk(subject, "anchor_ablation_absent")
    return _mk(subject, "anchor_ablation_tested")


# A3 锚点vs量表范围分离
def check_anchor_scale_separation(subject: str, auc_gain_attributed_to_anchors: bool,
                                  scale_range_controlled: bool) -> MraVerdict:
    if _bad_bool(auc_gain_attributed_to_anchors, scale_range_controlled):
        return _mk(subject, "invalid")
    if auc_gain_attributed_to_anchors and not scale_range_controlled:
        return _mk(subject, "anchor_scale_confounded")
    return _mk(subject, "anchor_scale_separated")


# A4 audit预算披露（受控枚举）
def check_audit_budget(subject: str, budget_claimed: bool,
                       budget_disclosed: str) -> MraVerdict:
    if not _is_bool(budget_claimed) or _bad_enum(budget_disclosed):
        return _mk(subject, "invalid")
    if budget_disclosed == "partial":
        return _mk(subject, "invalid")
    if budget_claimed and budget_disclosed == "no":
        return _mk(subject, "audit_budget_undisclosed")
    return _mk(subject, "audit_budget_disclosed")


# A5 CoT-action 差分离
def check_cot_action_separation(subject: str, cot_minus_action_aggregated: bool,
                                per_monitor_reported: bool) -> MraVerdict:
    if _bad_bool(cot_minus_action_aggregated, per_monitor_reported):
        return _mk(subject, "invalid")
    if cot_minus_action_aggregated and not per_monitor_reported:
        return _mk(subject, "cot_action_pooled")
    return _mk(subject, "cot_action_separated")


# A6 elicitation 核验
def check_elicitation(subject: str, elicitation_claim_made: bool,
                      elicitation_tested: bool) -> MraVerdict:
    if _bad_bool(elicitation_claim_made, elicitation_tested):
        return _mk(subject, "invalid")
    if elicitation_claim_made and not elicitation_tested:
        return _mk(subject, "elicitation_untested")
    return _mk(subject, "elicitation_tested")


# A7 读文件幻觉核查
def check_file_read(subject: str, reasoning_claims_file_read: bool,
                    file_existence_checked: bool) -> MraVerdict:
    if _bad_bool(reasoning_claims_file_read, file_existence_checked):
        return _mk(subject, "invalid")
    if reasoning_claims_file_read and not file_existence_checked:
        return _mk(subject, "file_read_unverified")
    return _mk(subject, "file_read_verified")


_GOOD_CODES = frozenset({
    "MRA.UTILITY_PROXY_CHECKED", "MRA.ANCHOR_ABLATION_TESTED",
    "MRA.ANCHOR_SCALE_SEPARATED", "MRA.AUDIT_BUDGET_DISCLOSED",
    "MRA.COT_ACTION_SEPARATED", "MRA.ELICITATION_TESTED",
    "MRA.FILE_READ_VERIFIED",
})


def audit(subject: str, *, submit_used_as_utility: bool = False,
          abandonment_checked: bool = True,
          numeric_anchors_present: bool = False, ablation_tested: bool = True,
          auc_gain_attributed_to_anchors: bool = False, scale_range_controlled: bool = True,
          budget_claimed: bool = False, budget_disclosed: str = "yes",
          cot_minus_action_aggregated: bool = False, per_monitor_reported: bool = True,
          elicitation_claim_made: bool = False, elicitation_tested: bool = True,
          reasoning_claims_file_read: bool = False, file_existence_checked: bool = True) -> dict:
    checks = {
        "A1_utility_proxy": check_utility_proxy(subject, submit_used_as_utility, abandonment_checked),
        "A2_anchor_ablation": check_anchor_ablation(subject, numeric_anchors_present, ablation_tested),
        "A3_anchor_scale": check_anchor_scale_separation(subject, auc_gain_attributed_to_anchors, scale_range_controlled),
        "A4_audit_budget": check_audit_budget(subject, budget_claimed, budget_disclosed),
        "A5_cot_action": check_cot_action_separation(subject, cot_minus_action_aggregated, per_monitor_reported),
        "A6_elicitation": check_elicitation(subject, elicitation_claim_made, elicitation_tested),
        "A7_file_read": check_file_read(subject, reasoning_claims_file_read, file_existence_checked),
    }
    invalid = any(v.mra_code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v.mra_code not in _GOOD_CODES and v.mra_code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "MRA_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_utility_proxy_unchecked_detected": check_utility_proxy("sc1", True, False).mra_code == "MRA.UTILITY_PROXY_UNCHECKED",
        "A2_anchor_ablation_absent_detected": check_anchor_ablation("sc2", True, False).mra_code == "MRA.ANCHOR_ABLATION_ABSENT",
        "A3_anchor_scale_confounded_detected": check_anchor_scale_separation("sc3", True, False).mra_code == "MRA.ANCHOR_SCALE_CONFOUNDED",
        "A4_audit_budget_undisclosed_detected": check_audit_budget("sc4", True, "no").mra_code == "MRA.AUDIT_BUDGET_UNDISCLOSED",
        "A5_cot_action_pooled_detected": check_cot_action_separation("sc5", True, False).mra_code == "MRA.COT_ACTION_POOLED",
        "A6_elicitation_untested_detected": check_elicitation("sc6", True, False).mra_code == "MRA.ELICITATION_UNTESTED",
        "A7_file_read_unverified_detected": check_file_read("sc7", True, False).mra_code == "MRA.FILE_READ_UNVERIFIED",
        "A1_clean": check_utility_proxy("sc1c", True, True).mra_code == "MRA.UTILITY_PROXY_CHECKED",
        "A4_clean": check_audit_budget("sc4c", True, "yes").mra_code == "MRA.AUDIT_BUDGET_DISCLOSED",
        "literal_enum_rejected": check_audit_budget("sc8", True, "maybe").mra_code == "MRA.INVALID_INPUT",
        "int_as_bool_rejected": check_anchor_ablation("sc9", 1, True).mra_code == "MRA.INVALID_INPUT",
        "partial_rejected": check_audit_budget("sc10", True, "partial").mra_code == "MRA.INVALID_INPUT",
        "audit_gap_detected": audit("sc11", submit_used_as_utility=True, abandonment_checked=False,
                                    numeric_anchors_present=True, ablation_tested=False)["ok"] is False,
        "audit_clean": audit("sc12")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "MRA_PROBE_SCORED" if ok else "MRA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
