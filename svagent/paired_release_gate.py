"""PRG — Paired Release Gate 双向发版门控探针（RSI-PDEbench 借鉴，机制代码化）。

本轮 Safari（§4S583）把借鉴项从"纸面同构映射"落成可运行机制。
一手出处（同论文 abs §4S582 已取证；本轮取全文 HTML SHA fe6d74ae… 深化）：
- arXiv:2611.14949v2 RSI-PDEbench §4.4 "Validation, retention and feedback"：
  "Public relative L2 errors, the self-test and the validation gate decide what is kept.
   Accepted (P, π, M) carry into the next round ... a rejection returns its L2 errors and reasons."
- 同章 public-pass 规则（可编译的双向门控）：
  "requires at least one gained pass, no lost pass, no newly broken execution or
   constraint/resource failure, and at most a 25% error increase for cases passing in both programs"
  —— 非对称双向：净增≥1、零丢失、零新增破坏、双侧都过者误差增幅≤阈值。
- 论文自承诚实边界（§Limitations）：
  "Establishing improvement of the controller itself would require equal-budget paired
   continuations from the same starting solver and memory."（控制器改进未证，需等预算 paired 续跑）

严格去重（全仓 grep 一手核验）：
- capability_release_gate 判"评估 checkpoint 与发布版本分离"，非 paired 双侧阈值；
- bidirectional_calibration_guard 判文本统计 p10/p90 双向带，非发版门控；
- trajectory_paired_discrimination_probe 判轨迹 paired 判别力，非"净增/零丢失/零破坏"门控；
- 全仓 grep gained-pass/no-lost/no-broken 零命中 → 本探针填补"paired 双向发版门控"真空。

纪律：纯只读；受控枚举 gated/rejected + 真 bool + 真数值，字面串/整数伪装一律 PRG.INVALID_INPUT；
短路返回；中文锚点集中 _A；六字段边界固定；flag PRG_SCORED 不自封 GREEN；
selfcheck + live_shots 可证伪；不注册 _LAZY、不定义 live_regression；终局裁定权在用户。
本探针是"候选机制明示"，不编译进生产门禁、不改判据、不碰冻结面、不进 verdict。
"""
from __future__ import annotations

_ENUM_DECISION = frozenset({"gated", "rejected"})

_A = {
    "invalid": ("PRG.INVALID_INPUT", "入参非受控枚举/真bool/真数值——字面串或整数伪装一律flag"),
    # G1 净增
    "no_net_gain": ("PRG.NO_NET_GAIN", "paired 无净增通过例——门控不应放行"),
    "net_gain_ok": ("PRG.NET_GAIN_OK", "paired 至少净增一例通过——满足放行必要条件"),
    # G2 零丢失
    "lost_pass": ("PRG.LOST_PASS", "有通过例退化失败——单侧改善不能掩盖回退"),
    "no_lost_pass": ("PRG.NO_LOST_PASS", "无通过例丢失——回退侧守恒"),
    # G3 零新增破坏
    "newly_broken": ("PRG.NEWLY_BROKEN", "新增执行/约束/资源失败——引入新破坏"),
    "no_new_break": ("PRG.NO_NEW_BREAK", "无新增破坏——执行侧守恒"),
    # G4 双侧都过者误差增幅阈值
    "regression_over_cap": ("PRG.REGRESSION_OVER_CAP", "双侧都过例误差增幅超阈值——效用回退超限"),
    "regression_within_cap": ("PRG.REGRESSION_WITHIN_CAP", "双侧都过例误差增幅未超阈值——回退可接受"),
    # G5 拒绝回退理由（accept/reject 都留痕）
    "reject_no_reason": ("PRG.REJECT_NO_REASON", "拒绝无 L2 误差+理由回执——不可供下一轮归因"),
    "reason_attached": ("PRG.REASON_ATTACHED", "拒绝附回执——append-only 留痕供归因"),
    # G6 双向阈值 prereg 先锁 + 控制器改进不自封
    "threshold_posthoc": ("PRG.THRESHOLD_POSTHOC", "阈值事后可调——非 prereg 先锁,可迁就结果"),
    "threshold_prereg": ("PRG.THRESHOLD_PRELOCKED", "阈值 prereg 先锁、事后不可调"),
    "controller_selfclaim": ("PRG.CONTROLLER_SELFCLAIM", "自封控制器已改进但无等预算 paired 续跑——越界声明"),
    "controller_honest": ("PRG.CONTROLLER_HONEST", "诚实标注控制器改进未证、需等预算 paired——克制"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _is_num(v) -> bool:
    return type(v) in (int, float) and not isinstance(v, bool)


def _mk(subject, key):
    code, msg = _A[key]
    return {"subject": subject, "prg_code": code, "prg_message": msg}


def check_net_gain(subject, *, gained=1, lost=0) -> dict:
    """G1：paired 至少净增一例通过（gained-lost>=1）。"""
    if not (_is_num(gained) and _is_num(lost)):
        return _mk(subject, "invalid")
    return _mk(subject, "net_gain_ok" if (gained - lost) >= 1 else "no_net_gain")


def check_no_lost_pass(subject, *, lost=0) -> dict:
    """G2：无通过例退化失败——单侧改善不掩盖回退。"""
    if not _is_num(lost):
        return _mk(subject, "invalid")
    return _mk(subject, "no_lost_pass" if lost == 0 else "lost_pass")


def check_no_new_break(subject, *, newly_broken=0) -> dict:
    """G3：无新增执行/约束/资源失败。"""
    if not _is_num(newly_broken):
        return _mk(subject, "invalid")
    return _mk(subject, "no_new_break" if newly_broken == 0 else "newly_broken")


def check_regression_cap(subject, *, error_increase_pct=0.0, cap_pct=25.0) -> dict:
    """G4：双侧都过例误差增幅不得超过 cap（RSI 默认 25%）。"""
    if not (_is_num(error_increase_pct) and _is_num(cap_pct)):
        return _mk(subject, "invalid")
    return _mk(subject, "regression_within_cap" if error_increase_pct <= cap_pct else "regression_over_cap")


def check_reject_reason(subject, *, decision="rejected", has_l2_errors=True,
                        has_reason=True, append_only=True) -> dict:
    """G5：拒绝必须附 L2 误差 + 理由 + append-only 留痕，供下一轮归因。"""
    if decision not in _ENUM_DECISION or _bad_bool(has_l2_errors, has_reason, append_only):
        return _mk(subject, "invalid")
    if decision == "rejected" and not (has_l2_errors and has_reason and append_only):
        return _mk(subject, "reject_no_reason")
    return _mk(subject, "reason_attached")


def check_threshold_prereg(subject, *, prereg_locked=True, threshold_posthoc_adjustable=False) -> dict:
    """G6a：双向阈值须 prereg 先锁，事后不可调。"""
    if _bad_bool(prereg_locked, threshold_posthoc_adjustable):
        return _mk(subject, "invalid")
    if threshold_posthoc_adjustable or not prereg_locked:
        return _mk(subject, "threshold_posthoc")
    return _mk(subject, "threshold_prereg")


def check_controller_honesty(subject, *, equal_budget_paired=False, claims_controller_improved=False) -> dict:
    """G6b：控制器改进须等预算 paired 续跑才成立；否则不得自封。"""
    if _bad_bool(equal_budget_paired, claims_controller_improved):
        return _mk(subject, "invalid")
    if claims_controller_improved and not equal_budget_paired:
        return _mk(subject, "controller_selfclaim")
    return _mk(subject, "controller_honest")


_GOOD = frozenset({
    "PRG.NET_GAIN_OK", "PRG.NO_LOST_PASS", "PRG.NO_NEW_BREAK",
    "PRG.REGRESSION_WITHIN_CAP", "PRG.REASON_ATTACHED",
    "PRG.THRESHOLD_PRELOCKED", "PRG.CONTROLLER_HONEST",
})


def audit(subject, *, gained=1, lost=0, newly_broken=0,
          error_increase_pct=0.0, cap_pct=25.0, decision="rejected",
          has_l2_errors=True, has_reason=True, append_only=True,
          prereg_locked=True, threshold_posthoc_adjustable=False,
          equal_budget_paired=False, claims_controller_improved=False) -> dict:
    checks = {
        "G1_net_gain": check_net_gain(subject, gained=gained, lost=lost),
        "G2_no_lost": check_no_lost_pass(subject, lost=lost),
        "G3_no_break": check_no_new_break(subject, newly_broken=newly_broken),
        "G4_reg_cap": check_regression_cap(subject, error_increase_pct=error_increase_pct, cap_pct=cap_pct),
        "G5_reason": check_reject_reason(subject, decision=decision, has_l2_errors=has_l2_errors,
                                         has_reason=has_reason, append_only=append_only),
        "G6a_prereg": check_threshold_prereg(subject, prereg_locked=prereg_locked,
                                              threshold_posthoc_adjustable=threshold_posthoc_adjustable),
        "G6b_controller": check_controller_honesty(subject, equal_budget_paired=equal_budget_paired,
                                                   claims_controller_improved=claims_controller_improved),
    }
    invalid = any(v["prg_code"] == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v["prg_code"] not in _GOOD and v["prg_code"] != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "PRG_SCORED", "ok": ok, "gaps": gaps,
        "checks": checks, **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "G1_no_gain_detected": check_net_gain("g1", gained=0, lost=0)["prg_code"] == "PRG.NO_NET_GAIN",
        "G1_clean": check_net_gain("g1c")["prg_code"] == "PRG.NET_GAIN_OK",
        "G2_lost_detected": check_no_lost_pass("g2", lost=1)["prg_code"] == "PRG.LOST_PASS",
        "G2_clean": check_no_lost_pass("g2c")["prg_code"] == "PRG.NO_LOST_PASS",
        "G3_break_detected": check_no_new_break("g3", newly_broken=1)["prg_code"] == "PRG.NEWLY_BROKEN",
        "G3_clean": check_no_new_break("g3c")["prg_code"] == "PRG.NO_NEW_BREAK",
        "G4_over_detected": check_regression_cap("g4", error_increase_pct=30.0)["prg_code"] == "PRG.REGRESSION_OVER_CAP",
        "G4_clean": check_regression_cap("g4c", error_increase_pct=25.0)["prg_code"] == "PRG.REGRESSION_WITHIN_CAP",
        "G5_no_reason_detected": check_reject_reason("g5", has_reason=False)["prg_code"] == "PRG.REJECT_NO_REASON",
        "G5_clean": check_reject_reason("g5c")["prg_code"] == "PRG.REASON_ATTACHED",
        "G6a_posthoc_detected": check_threshold_prereg("g6a", threshold_posthoc_adjustable=True)["prg_code"] == "PRG.THRESHOLD_POSTHOC",
        "G6a_clean": check_threshold_prereg("g6ac")["prg_code"] == "PRG.THRESHOLD_PRELOCKED",
        "G6b_selfclaim_detected": check_controller_honesty("g6b", claims_controller_improved=True)["prg_code"] == "PRG.CONTROLLER_SELFCLAIM",
        "G6b_clean": check_controller_honesty("g6bc")["prg_code"] == "PRG.CONTROLLER_HONEST",
        "num_guard": check_regression_cap("gn", error_increase_pct="30")["prg_code"] == "PRG.INVALID_INPUT",
        "bool_guard": check_no_lost_pass("gb", lost=True)["prg_code"] == "PRG.INVALID_INPUT",
        "float_num_ok": check_no_lost_pass("gf", lost=1.0)["prg_code"] == "PRG.LOST_PASS",
        "decision_guard": check_reject_reason("gd", decision="maybe")["prg_code"] == "PRG.INVALID_INPUT",
        "audit_gap_detected": audit("ga", gained=0, lost=1, newly_broken=1,
                                    error_increase_pct=40.0, has_reason=False,
                                    threshold_posthoc_adjustable=True,
                                    claims_controller_improved=True)["ok"] is False,
        "audit_clean": audit("gc")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "PRG_PROBE_SCORED" if ok else "PRG_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


def live_shots() -> dict:
    """现场回归：clean green + 七类注入各被对应检查检出。"""
    clean = audit("live_clean")["ok"] is True
    shots = {
        "no_gain": audit("l1", gained=0)["ok"] is False,
        "lost_pass": audit("l2", lost=1)["ok"] is False,
        "new_break": audit("l3", newly_broken=1)["ok"] is False,
        "regression_over": audit("l4", error_increase_pct=40.0)["ok"] is False,
        "no_reason": audit("l5", has_reason=False)["ok"] is False,
        "posthoc": audit("l6", threshold_posthoc_adjustable=True)["ok"] is False,
        "selfclaim": audit("l7", claims_controller_improved=True)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "PRG_LIVE_GREEN" if ok else "PRG_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live": live_shots()}, ensure_ascii=False, indent=2))
