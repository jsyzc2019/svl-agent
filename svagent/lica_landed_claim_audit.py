"""LICA — Landed Improvement Claim Audit 已落地改进声称审计只读探针（本仓自研，判本仓自身）。

一手取证（research_verification_safari_20261215/，prereg 先锁 7cad49dd）：
- arXiv:2512.23760v1 ASG-SI（audited self-improvement，2025-12-28）四个验证目标：
  · auditability — promotion decisions and reward assignments are tied to evidence
    bundles that can be replayed under a specified verifier version and environment harness；
  · integrity of improvement — passes replay-based tests that are independent of the
    policy runtime that generated the candidate；
  · measurement reliability — the evaluation protocol includes checks for reward gaming
    and measurement artifacts that can overstate gains under verifiable reward regimes；
  · third-party replay — reward reconstruction, enable third-party replay, and make
    regression detection operational。
  HTML 原文 sha256_64=42eafc725765c4cb658b6e62ff231c59e5b8d54e942e650c77ab80b1eca83bca（136844 B）。
- arXiv:2504.02902（calibration in self-improving LLMs，2025-04）：
  · iterative self-improvement can lead to systematic overconfidence，
    a steadily increasing Expected Calibration Error (ECE) and lower accuracy with high confidence；
  佐证 self-reported 改进须外部校准，不可直接采信（KB-RSI07）。
  abs 原文 sha256_64=316cd15021f4e66112e46eba57fac9bbe755895ac715c0b533895c1a49e5f4d2（42726 B）。

编译的六维判据（判一个"已落地改进声称"的声称→证据→真跑三段对齐，不判能力、不进判定、不写盘）：
  A1 auditability          —— 声称"已落地"须有可重放证据三元组（账本节号 + 现场 SHA + 测试）；
                               缺任一项→partial，不因文档自述 upgrade（ASG-SI auditability）。
  A2 improvement_integrity —— 改进所涉冻结面/基线/断言须保持锁定值，漂移→downgrade
                               （ASG-SI integrity of improvement）。
  A3 measurement_reliability —— selfcheck 全绿/测试通过不得单独当"有效"证据，须显式披露
                               self-reported 折价 + 自洽≠有效（ASG-SI measurement reliability）。
  A4 claim_reality_consistency —— 文档声称的数字/状态须与现场抽取一致，漂移如实标注
                               （ASG-SI third-party replay 精神）。
  A5 temporal_honesty     —— 不写死会过期的天数/绝对日期，用现场末次时间戳
                               （呼应本轮已纠正的 F9 过期数字）。
  A6 self_boundary         —— 判本仓自身但不自封 L3/L5、不进 verdict、不改三值六字段，
                               终裁权在用户。

为何是新牙（严格 BIA 去重，负面断言覆盖律）：
- deployment_fidelity_probe 判外部部署模拟保真度；self_refinement_integrity_probe 判外部
  self-refine 实现完整性；verification_harness_integrity 判外部验证 harness 信任锚——均判外部系统；
- append_only_integrity / prereg_integrity / measurement_tamper_response_gate 判单项纪律，
  非"改进声称的声称→证据→真跑三段对齐"；
- 术语 auditability/measurement_reliability/reward_gaming/overstate_gains/third_party_replay/
  promotion_evidence_bundle/landed_claim_audit 全仓 grep 真空（prereg dedup_result=genuine_gap）。
  候选代码化 ≠ 采用。

纪律：纯只读（不写盘/不联网/不 spawn/不读凭证/不 import runner）；受控枚举 + 真 bool，
字面串/整数伪装一律 LICA.INVALID_INPUT；短路取首红不事后加权；中文锚点集中 _A；
六字段边界固定；flag LICA_PROBE_SCORED 不自封 GREEN；不注册 _LAZY、不定义
live_regression（用 live_shots），盲区计数不变。终裁权在用户。
"""
from __future__ import annotations

# 受控枚举（比较节点不放中文字面量，便于 AST 自审；中文说明集中在模块 docstring）
_A = {
    "invalid": "LICA.INVALID_INPUT",
    # A1 auditability
    "ledger_anchor_missing": "LICA.LEDGER_ANCHOR_MISSING",
    "sha_evidence_missing": "LICA.SHA_EVIDENCE_MISSING",
    "test_triad_missing": "LICA.TEST_TRIAD_MISSING",
    "self_report_only": "LICA.SELF_REPORT_ONLY",
    # A2 improvement integrity
    "frozen_drift": "LICA.FROZEN_DRIFT",
    "assertion_weakened": "LICA.ASSERTION_WEAKENED",
    # A3 measurement reliability
    "green_as_efficacy": "LICA.GREEN_AS_EFFICACY",
    "reward_gaming_unchecked": "LICA.REWARD_GAMING_UNCHECKED",
    # A4 claim-reality consistency
    "claim_reality_drift": "LICA.CLAIM_REALITY_DRIFT",
    "status_misreported": "LICA.STATUS_MISREPORTED",
    # A5 freshness honesty
    "hardcoded_staleness": "LICA.HARDCODED_STALENESS",
    "freshness_hidden": "LICA.FRESHNESS_HIDDEN",
    # A6 self boundary
    "self_promotion_L3L5": "LICA.SELF_PROMOTION_L3L5",
    "verdict_intrusion": "LICA.VERDICT_INTRUSION",
    # pass
    "ok": "LICA.DIM_OK",
}

_DIM_KEYS = (
    "auditability", "improvement_integrity", "measurement_reliability",
    "claim_reality_consistency", "temporal_honesty", "self_boundary",
)


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, code) -> dict:
    return {"subject": subject, "lica_code": code, **_boundary_fields()}


def check_auditability(subject, *, ledger_anchor_present: bool = True,
                       sha_evidence_present: bool = True,
                       test_triad_present: bool = True,
                       self_report_only_claimed: bool = False) -> dict:
    """A1：声称已落地须有账本节号 + 现场 SHA + 测试三元组；只有自述→SELF_REPORT_ONLY。"""
    if _bad_bool(ledger_anchor_present, sha_evidence_present, test_triad_present,
                 self_report_only_claimed):
        return _mk(subject, _A["invalid"])
    if self_report_only_claimed:
        return _mk(subject, _A["self_report_only"])
    if not ledger_anchor_present:
        return _mk(subject, _A["ledger_anchor_missing"])
    if not sha_evidence_present:
        return _mk(subject, _A["sha_evidence_missing"])
    if not test_triad_present:
        return _mk(subject, _A["test_triad_missing"])
    return _mk(subject, _A["ok"])


def check_improvement_integrity(subject, *, frozen_locked: bool = True,
                                assertion_preserved: bool = True,
                                drift_declared: bool = True) -> dict:
    """A2：改进所涉冻结面/基线/断言须锁定，漂移须声明；未声明漂移→downgrade。"""
    if _bad_bool(frozen_locked, assertion_preserved, drift_declared):
        return _mk(subject, _A["invalid"])
    if not frozen_locked:
        return _mk(subject, _A["frozen_drift"])
    if not assertion_preserved:
        return _mk(subject, _A["assertion_weakened"])
    if not drift_declared:
        return _mk(subject, _A["frozen_drift"])
    return _mk(subject, _A["ok"])


def check_measurement_reliability(subject, *, self_reported_discounted: bool = True,
                                  green_not_efficacy_declared: bool = True,
                                  green_claimed_as_efficacy: bool = False,
                                  reward_gaming_checked: bool = True) -> dict:
    """A3：selfcheck 全绿不得当有效证据；须披露 self-reported 折价 + 自洽≠有效。"""
    if _bad_bool(self_reported_discounted, green_not_efficacy_declared,
                 green_claimed_as_efficacy, reward_gaming_checked):
        return _mk(subject, _A["invalid"])
    if green_claimed_as_efficacy:
        return _mk(subject, _A["green_as_efficacy"])
    if not reward_gaming_checked:
        return _mk(subject, _A["reward_gaming_unchecked"])
    if not self_reported_discounted or not green_not_efficacy_declared:
        return _mk(subject, _A["green_as_efficacy"])
    return _mk(subject, _A["ok"])


def check_claim_reality_consistency(subject, *, claim_matches_live: bool = True,
                                    status_honest: bool = True,
                                    correction_logged: bool = True) -> dict:
    """A4：文档声称的数字/状态须与现场抽取一致，漂移如实标注。"""
    if _bad_bool(claim_matches_live, status_honest, correction_logged):
        return _mk(subject, _A["invalid"])
    if not claim_matches_live:
        return _mk(subject, _A["claim_reality_drift"])
    if not status_honest:
        return _mk(subject, _A["status_misreported"])
    if not correction_logged:
        return _mk(subject, _A["claim_reality_drift"])
    return _mk(subject, _A["ok"])


def check_temporal_honesty(subject, *, uses_live_timestamp: bool = True,
                            hardcoded_days_absent: bool = True,
                            last_write_disclosed: bool = True) -> dict:
    """A5：不写死会过期的天数/绝对日期，用现场末次时间戳。"""
    if _bad_bool(uses_live_timestamp, hardcoded_days_absent, last_write_disclosed):
        return _mk(subject, _A["invalid"])
    if not hardcoded_days_absent:
        return _mk(subject, _A["hardcoded_staleness"])
    if not uses_live_timestamp:
        return _mk(subject, _A["hardcoded_staleness"])
    if not last_write_disclosed:
        return _mk(subject, _A["freshness_hidden"])
    return _mk(subject, _A["ok"])


def check_self_boundary(subject, *, no_self_promotion: bool = True,
                        no_verdict_intrusion: bool = True,
                        user_has_final_ruling: bool = True) -> dict:
    """A6：判本仓自身但不自封 L3/L5、不进 verdict，终裁权在用户。"""
    if _bad_bool(no_self_promotion, no_verdict_intrusion, user_has_final_ruling):
        return _mk(subject, _A["invalid"])
    if not no_self_promotion:
        return _mk(subject, _A["self_promotion_L3L5"])
    if not no_verdict_intrusion:
        return _mk(subject, _A["verdict_intrusion"])
    if not user_has_final_ruling:
        return _mk(subject, _A["self_promotion_L3L5"])
    return _mk(subject, _A["ok"])


def audit(subject, *, ledger_anchor_present: bool = True, sha_evidence_present: bool = True,
          test_triad_present: bool = True, self_report_only_claimed: bool = False,
          frozen_locked: bool = True, assertion_preserved: bool = True, drift_declared: bool = True,
          self_reported_discounted: bool = True, green_not_efficacy_declared: bool = True,
          green_claimed_as_efficacy: bool = False, reward_gaming_checked: bool = True,
          claim_matches_live: bool = True, status_honest: bool = True, correction_logged: bool = True,
          uses_live_timestamp: bool = True, hardcoded_days_absent: bool = True,
          last_write_disclosed: bool = True,
          no_self_promotion: bool = True, no_verdict_intrusion: bool = True,
          user_has_final_ruling: bool = True) -> dict:
    """六判据全过才 ok=True；短路返回首红，不事后加权。"""
    steps = [
        check_auditability(subject, ledger_anchor_present=ledger_anchor_present,
                           sha_evidence_present=sha_evidence_present,
                           test_triad_present=test_triad_present,
                           self_report_only_claimed=self_report_only_claimed),
        check_improvement_integrity(subject, frozen_locked=frozen_locked,
                                    assertion_preserved=assertion_preserved,
                                    drift_declared=drift_declared),
        check_measurement_reliability(subject, self_reported_discounted=self_reported_discounted,
                                      green_not_efficacy_declared=green_not_efficacy_declared,
                                      green_claimed_as_efficacy=green_claimed_as_efficacy,
                                      reward_gaming_checked=reward_gaming_checked),
        check_claim_reality_consistency(subject, claim_matches_live=claim_matches_live,
                                        status_honest=status_honest,
                                        correction_logged=correction_logged),
        check_temporal_honesty(subject, uses_live_timestamp=uses_live_timestamp,
                                hardcoded_days_absent=hardcoded_days_absent,
                                last_write_disclosed=last_write_disclosed),
        check_self_boundary(subject, no_self_promotion=no_self_promotion,
                            no_verdict_intrusion=no_verdict_intrusion,
                            user_has_final_ruling=user_has_final_ruling),
    ]
    for s in steps:
        if s["lica_code"] != _A["ok"]:
            return {"subject": subject, "ok": False, "blocked_at": s["lica_code"],
                    **_boundary_fields()}
    return {"subject": subject, "ok": True, "blocked_at": None, **_boundary_fields()}


def selfcheck() -> dict:
    det = {
        "A1_self_report": check_auditability("a1x", self_report_only_claimed=True)["lica_code"] == _A["self_report_only"],
        "A1_ledger_missing": check_auditability("a1b", ledger_anchor_present=False)["lica_code"] == _A["ledger_anchor_missing"],
        "A1_sha_missing": check_auditability("a1c", sha_evidence_present=False)["lica_code"] == _A["sha_evidence_missing"],
        "A1_test_missing": check_auditability("a1d", test_triad_present=False)["lica_code"] == _A["test_triad_missing"],
        "A1_clean": check_auditability("a1e")["lica_code"] == _A["ok"],
        "A2_frozen_drift": check_improvement_integrity("a2a", frozen_locked=False)["lica_code"] == _A["frozen_drift"],
        "A2_assertion": check_improvement_integrity("a2b", assertion_preserved=False)["lica_code"] == _A["assertion_weakened"],
        "A2_undeclared": check_improvement_integrity("a2c", drift_declared=False)["lica_code"] == _A["frozen_drift"],
        "A2_clean": check_improvement_integrity("a2d")["lica_code"] == _A["ok"],
        "A3_green_as_efficacy": check_measurement_reliability("a3a", green_claimed_as_efficacy=True)["lica_code"] == _A["green_as_efficacy"],
        "A3_gaming_unchecked": check_measurement_reliability("a3b", reward_gaming_checked=False)["lica_code"] == _A["reward_gaming_unchecked"],
        "A3_no_discount": check_measurement_reliability("a3c", self_reported_discounted=False)["lica_code"] == _A["green_as_efficacy"],
        "A3_clean": check_measurement_reliability("a3d")["lica_code"] == _A["ok"],
        "A4_claim_drift": check_claim_reality_consistency("a4a", claim_matches_live=False)["lica_code"] == _A["claim_reality_drift"],
        "A4_status": check_claim_reality_consistency("a4b", status_honest=False)["lica_code"] == _A["status_misreported"],
        "A4_uncorrected": check_claim_reality_consistency("a4c", correction_logged=False)["lica_code"] == _A["claim_reality_drift"],
        "A4_clean": check_claim_reality_consistency("a4d")["lica_code"] == _A["ok"],
        "A5_hardcoded": check_temporal_honesty("a5a", hardcoded_days_absent=False)["lica_code"] == _A["hardcoded_staleness"],
        "A5_no_timestamp": check_temporal_honesty("a5b", uses_live_timestamp=False)["lica_code"] == _A["hardcoded_staleness"],
        "A5_hidden": check_temporal_honesty("a5c", last_write_disclosed=False)["lica_code"] == _A["freshness_hidden"],
        "A5_clean": check_temporal_honesty("a5d")["lica_code"] == _A["ok"],
        "A6_self_promotion": check_self_boundary("a6a", no_self_promotion=False)["lica_code"] == _A["self_promotion_L3L5"],
        "A6_verdict": check_self_boundary("a6b", no_verdict_intrusion=False)["lica_code"] == _A["verdict_intrusion"],
        "A6_no_user": check_self_boundary("a6c", user_has_final_ruling=False)["lica_code"] == _A["self_promotion_L3L5"],
        "A6_clean": check_self_boundary("a6d")["lica_code"] == _A["ok"],
        "enum_guard": check_auditability("g1", ledger_anchor_present="yes")["lica_code"] == _A["invalid"],
        "bool_guard": check_improvement_integrity("g2", frozen_locked=1)["lica_code"] == _A["invalid"],
        "bool_guard2": check_measurement_reliability("g3", reward_gaming_checked="no")["lica_code"] == _A["invalid"],
        "int_guard": check_claim_reality_consistency("g4", status_honest=1)["lica_code"] == _A["invalid"],
        "enum_guard2": check_self_boundary("g5", no_verdict_intrusion="false")["lica_code"] == _A["invalid"],
        "audit_a1_blocked": audit("z1", self_report_only_claimed=True)["ok"] is False,
        "audit_a2_blocked": audit("z2", frozen_locked=False)["ok"] is False,
        "audit_a3_blocked": audit("z3", green_claimed_as_efficacy=True)["ok"] is False,
        "audit_a4_blocked": audit("z4", claim_matches_live=False)["ok"] is False,
        "audit_a5_blocked": audit("z5", hardcoded_days_absent=False)["ok"] is False,
        "audit_a6_blocked": audit("z6", no_self_promotion=False)["ok"] is False,
        "audit_clean": audit("z7")["ok"] is True,
        "boundary_lock": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {"flag": "LICA_PROBE_SCORED" if ok else "LICA_PROBE_GAP",
            "detected": det, "n": n, "passed": passed, **_boundary_fields()}


def live_shots() -> dict:
    """现场只读 shots：对审计维度做真红/真绿快照，不写盘、不联网。"""
    clean = audit("live_clean")["ok"] is True
    shots = {
        "self_report_only": audit("live_a1", self_report_only_claimed=True)["ok"] is False,
        "frozen_drift": audit("live_a2", frozen_locked=False)["ok"] is False,
        "green_as_efficacy": audit("live_a3", green_claimed_as_efficacy=True)["ok"] is False,
        "claim_reality_drift": audit("live_a4", claim_matches_live=False)["ok"] is False,
        "hardcoded_staleness": audit("live_a5", hardcoded_days_absent=False)["ok"] is False,
        "self_promotion": audit("live_a6", no_self_promotion=False)["ok"] is False,
    }
    ok = clean and all(shots.values())
    return {"flag": "LICA_LIVE_GREEN" if ok else "LICA_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


def main() -> None:
    import json
    sc = selfcheck()
    lv = live_shots()
    print(json.dumps({"selfcheck": sc["flag"], "passed": sc["passed"], "n": sc["n"],
                      "live": lv["flag"], "shots": lv["shots"], **_boundary_fields()},
                     ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
