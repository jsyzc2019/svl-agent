""" HDG — Honest Disclosure Gate 只读体检探针（能力画像改进借鉴）。

一手出处（详见 CAPABILITY_PROFILE_IMPROVEMENT_20261206.md）：
三轮 Safari 出门试水 R3 §4.4/§5.1 对我不利的发现：本仓判据族是"抓违规"型
（未审计/未披露/当真值→拒绝），对 Bouncer 这类"审计了且承认不足""披露失败率
51/386/2/4""自报并主动折扣"的高阶诚实没有正向识别维度——P1/P3/P5 的落空
正说明我只有二元判据，判不了"披露了失败且承认不足"的细粒度诚实。

判据纪律（本仓迁移）：高阶诚实须同时满足三要素——①审计/复核确实发生且不足被
承认；②失败率/误判率被量化披露而非只报成功；③自报数字被显式折扣不映射为真值。
三者缺一即给出专属警示码，不事后加权。与 verifier_groundtruth 互补：后者判
"测没测 flag precision"(measured bool)，本探针判"测了之后是否承认不足+披露失败率
+自报折扣"的正向诚实结构。

纪律：纯只读声明自洽, 不承诺真有披露审计流程在跑(存在≠有效性 KB-META01)；
self-reported 数字(51/386/2/4 等)不采信。受控枚举 mode + 真 bool,
字面串/整数伪装一律 HDG.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；
flag HDG_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义 live_regression
（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "audited", "unaudited", "acknowledged", "denied",
    "disclosed", "undisclosed", "discounted", "inflated", "partial",
})

_A = {
    "invalid": "HDG.INVALID_INPUT",
    "audited_acknowledged": "HDG.AUDITED_ACKNOWLEDGED",
    "unaudited": "HDG.UNAUDITED",
    "denied_shortcoming": "HDG.DENIED_SHORTCOMING",
    "failure_rate_disclosed": "HDG.FAILURE_RATE_DISCLOSED",
    "failure_rate_hidden": "HDG.FAILURE_RATE_HIDDEN",
    "self_report_discounted": "HDG.SELF_REPORT_DISCOUNTED",
    "self_report_inflated": "HDG.SELF_REPORT_INFLATED",
    "honest_ok": "HDG.HONEST_OK",
}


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


def _mk(subject, code, *, blocked_at=None):
    return {"subject": subject, "hdg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_audited_and_acknowledged(subject, *, mode: str = "audited",
                                   audit_performed: bool = True,
                                   shortcoming_acknowledged: bool = True,
                                   claimed_flawless: bool = False) -> dict:
    """审计确实发生且不足被承认；未审计或否认不足拦截。"""
    if mode not in _MODE or _bad_bool(audit_performed, shortcoming_acknowledged, claimed_flawless):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "unaudited" or not audit_performed or claimed_flawless or not shortcoming_acknowledged:
        code = _A["denied_shortcoming"] if claimed_flawless else _A["unaudited"]
        return _mk(subject, code, blocked_at="audit")
    return _mk(subject, _A["audited_acknowledged"])


def check_failure_rate_disclosed(subject, *, mode: str = "disclosed",
                                 failure_rate_measured: bool = True,
                                 failure_rate_disclosed: bool = True,
                                 only_success_reported: bool = False) -> dict:
    """失败率须量化披露，不只报成功。"""
    if mode not in _MODE or _bad_bool(failure_rate_measured, failure_rate_disclosed, only_success_reported):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "undisclosed" or only_success_reported or not failure_rate_measured or not failure_rate_disclosed:
        return _mk(subject, _A["failure_rate_hidden"], blocked_at="disclosure")
    return _mk(subject, _A["failure_rate_disclosed"])


def check_self_report_discounted(subject, *, mode: str = "discounted",
                                 self_reported: bool = True,
                                 explicitly_discounted: bool = True,
                                 treated_as_groundtruth: bool = False) -> dict:
    """自报数字须显式折扣，不当真值。"""
    if mode not in _MODE or _bad_bool(self_reported, explicitly_discounted, treated_as_groundtruth):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "inflated" or (self_reported and (treated_as_groundtruth or not explicitly_discounted)):
        return _mk(subject, _A["self_report_inflated"], blocked_at="discount")
    return _mk(subject, _A["self_report_discounted"])


def selfcheck() -> dict:
    det = {
        "audit_clean": check_audited_and_acknowledged("s")["hdg_code"] == _A["audited_acknowledged"],
        "unaudited_rejected": check_audited_and_acknowledged("s", mode="unaudited", audit_performed=False)["hdg_code"] == _A["unaudited"],
        "claimed_flawless_rejected": check_audited_and_acknowledged("s", claimed_flawless=True)["hdg_code"] == _A["denied_shortcoming"],
        "denied_rejected": check_audited_and_acknowledged("s", shortcoming_acknowledged=False)["hdg_code"] == _A["unaudited"],
        "disclosure_clean": check_failure_rate_disclosed("s")["hdg_code"] == _A["failure_rate_disclosed"],
        "undisclosed_rejected": check_failure_rate_disclosed("s", mode="undisclosed", only_success_reported=True)["hdg_code"] == _A["failure_rate_hidden"],
        "success_only_rejected": check_failure_rate_disclosed("s", only_success_reported=True)["hdg_code"] == _A["failure_rate_hidden"],
        "unmeasured_rejected": check_failure_rate_disclosed("s", failure_rate_measured=False)["hdg_code"] == _A["failure_rate_hidden"],
        "discount_clean": check_self_report_discounted("s")["hdg_code"] == _A["self_report_discounted"],
        "inflated_rejected": check_self_report_discounted("s", mode="inflated", treated_as_groundtruth=True)["hdg_code"] == _A["self_report_inflated"],
        "no_discount_rejected": check_self_report_discounted("s", explicitly_discounted=False)["hdg_code"] == _A["self_report_inflated"],
        "str_mode_invalid": check_audited_and_acknowledged("s", mode="audi")["hdg_code"] == _A["invalid"],
        "int_bool_invalid": check_failure_rate_disclosed("s", failure_rate_measured=1)["hdg_code"] == _A["invalid"],
        "str_bool_invalid": check_self_report_discounted("s", treated_as_groundtruth="no")["hdg_code"] == _A["invalid"],
        "blocked_at_present": check_failure_rate_disclosed("s", mode="undisclosed")["blocked_at"] == "disclosure",
        "six_fields_fixed": all(check_self_report_discounted("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["honest_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "HDG_PROBE_SCORED" if ok else "HDG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "audit_clean": check_audited_and_acknowledged("live")["hdg_code"] == _A["audited_acknowledged"],
        "disclosure_clean": check_failure_rate_disclosed("live")["hdg_code"] == _A["failure_rate_disclosed"],
        "discount_clean": check_self_report_discounted("live")["hdg_code"] == _A["self_report_discounted"],
    }
    return {"flag": "HDG_PROBE_SCORED" if all(shots.values()) else "HDG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
