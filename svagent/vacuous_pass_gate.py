""" VPG — Vacuous Pass Gate 只读体检探针（R4-R6 试水改进借鉴）。

一手出处（详见 SAFARI_IMPROVEMENT_20261207.md）：
R5 P3 复核——check_heldout_plus_attribution(False,False) 与 (False,True) 都返回
GDA.HELDOUT_PLUS_ATTRIBUTION（放行码）：没有任何 heldout/归因证据却放行，是 R1
暴露后一直未修的恒定放行盲区，与外部论文 arXiv:2610.27465「verifier looks healthy
while approving anything（9/37 同分无报错）」同构。
R6 灵敏度 1.000 也依赖「给正确参数」这一前提，vacuous-pass 是该前提破裂的极端。

判据纪律：一个判据须声明四类契约——①存在对自身 vacuous-pass 的检测契约；
②无证据输入不得放行（blank input 不得伪装成 GREEN）；③恒定放行有专属码
（不折叠进 ok/自由文本）；④翻转样本可回溯（用于证明判据非恒定放行）。

纪律：纯只读声明自洽，不承诺既有判据已修（既有判据一字不改、不在本探针修）；
受控枚举 mode + 真 bool，字面串/整数伪装一律 VPG.INVALID_INPUT；中文锚点集中 _A；
六字段边界固定；flag VPG_PROBE_SCORED 不自封 GREEN；不注册进懒加载表、不定义
live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "declared", "absent", "hidden", "no_pass", "evidence_free_pass",
    "disguised", "dedicated", "folded", "free_text", "traceable", "dropped",
    "fabricated", "partial",
})

_A = {
    "invalid": "VPG.INVALID_INPUT",
    "vacuity_declared": "VPG.VACUITY_CHECK_DECLARED",
    "vacuity_absent": "VPG.VACUITY_CHECK_ABSENT",
    "no_evidence_no_pass": "VPG.NO_EVIDENCE_NO_PASS",
    "evidence_free_pass": "VPG.EVIDENCE_FREE_PASS",
    "code_dedicated": "VPG.CODE_DEDICATED",
    "code_folded": "VPG.CODE_FOLDED_OK",
    "flip_traceable": "VPG.FLIP_TRACEABLE",
    "flip_dropped": "VPG.FLIP_SAMPLES_DROPPED",
    "vacuity_ok": "VPG.VACUITY_OK",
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
    return {"subject": subject, "vpg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_self_vacuity_declared(subject, *, mode: str = "declared",
                                vacuity_check_declared: bool = True,
                                vacuity_check_absent: bool = False,
                                vacuity_hidden: bool = False) -> dict:
    """判据须声明对自身 vacuous-pass 的检测契约。"""
    if mode not in _MODE or _bad_bool(vacuity_check_declared, vacuity_check_absent, vacuity_hidden):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in {"absent", "hidden"} or vacuity_check_absent or vacuity_hidden or not vacuity_check_declared:
        return _mk(subject, _A["vacuity_absent"], blocked_at="vacuity")
    return _mk(subject, _A["vacuity_declared"])


def check_no_evidence_no_pass(subject, *, mode: str = "no_pass",
                              no_evidence_no_pass: bool = True,
                              evidence_free_pass: bool = False,
                              blank_pass_disguised: bool = False) -> dict:
    """无证据输入不得放行；空输入伪装成 GREEN 即降级。"""
    if mode not in _MODE or _bad_bool(no_evidence_no_pass, evidence_free_pass, blank_pass_disguised):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in {"evidence_free_pass", "disguised"} or evidence_free_pass or blank_pass_disguised or not no_evidence_no_pass:
        return _mk(subject, _A["evidence_free_pass"], blocked_at="no_pass")
    return _mk(subject, _A["no_evidence_no_pass"])


def check_vacuity_code_dedicated(subject, *, mode: str = "dedicated",
                                 code_dedicated: bool = True,
                                 folded_into_ok: bool = False,
                                 code_free_text: bool = False) -> dict:
    """恒定放行须有专属码，不折叠进 ok、不自由文本。"""
    if mode not in _MODE or _bad_bool(code_dedicated, folded_into_ok, code_free_text):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in {"folded", "free_text"} or folded_into_ok or code_free_text or not code_dedicated:
        return _mk(subject, _A["code_folded"], blocked_at="code")
    return _mk(subject, _A["code_dedicated"])


def check_flip_sample_traceable(subject, *, mode: str = "traceable",
                                flip_samples_kept: bool = True,
                                flip_samples_dropped: bool = False,
                                flip_fabricated: bool = False) -> dict:
    """翻转样本须留痕可回溯，用于证明判据非恒定放行。"""
    if mode not in _MODE or _bad_bool(flip_samples_kept, flip_samples_dropped, flip_fabricated):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in {"dropped", "fabricated"} or flip_samples_dropped or flip_fabricated or not flip_samples_kept:
        return _mk(subject, _A["flip_dropped"], blocked_at="flip")
    return _mk(subject, _A["flip_traceable"])


def selfcheck() -> dict:
    det = {
        "vacuity_clean": check_self_vacuity_declared("s")["vpg_code"] == _A["vacuity_declared"],
        "absent_rejected": check_self_vacuity_declared("s", mode="absent", vacuity_check_absent=True)["vpg_code"] == _A["vacuity_absent"],
        "hidden_rejected": check_self_vacuity_declared("s", vacuity_hidden=True)["vpg_code"] == _A["vacuity_absent"],
        "nopass_clean": check_no_evidence_no_pass("s")["vpg_code"] == _A["no_evidence_no_pass"],
        "free_pass_rejected": check_no_evidence_no_pass("s", mode="evidence_free_pass", evidence_free_pass=True)["vpg_code"] == _A["evidence_free_pass"],
        "disguised_rejected": check_no_evidence_no_pass("s", blank_pass_disguised=True)["vpg_code"] == _A["evidence_free_pass"],
        "code_clean": check_vacuity_code_dedicated("s")["vpg_code"] == _A["code_dedicated"],
        "folded_rejected": check_vacuity_code_dedicated("s", mode="folded", folded_into_ok=True)["vpg_code"] == _A["code_folded"],
        "freetext_rejected": check_vacuity_code_dedicated("s", code_free_text=True)["vpg_code"] == _A["code_folded"],
        "flip_clean": check_flip_sample_traceable("s")["vpg_code"] == _A["flip_traceable"],
        "dropped_rejected": check_flip_sample_traceable("s", mode="dropped", flip_samples_dropped=True)["vpg_code"] == _A["flip_dropped"],
        "fabricated_rejected": check_flip_sample_traceable("s", flip_fabricated=True)["vpg_code"] == _A["flip_dropped"],
        "str_mode_invalid": check_self_vacuity_declared("s", mode="declare")["vpg_code"] == _A["invalid"],
        "int_bool_invalid": check_no_evidence_no_pass("s", no_evidence_no_pass=1)["vpg_code"] == _A["invalid"],
        "str_bool_invalid": check_vacuity_code_dedicated("s", code_dedicated="yes")["vpg_code"] == _A["invalid"],
        "blocked_at_present": check_flip_sample_traceable("s", mode="dropped")["blocked_at"] == "flip",
        "six_fields_fixed": all(check_flip_sample_traceable("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["vacuity_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det,
            "flag": "VPG_PROBE_SCORED" if ok else "VPG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "vacuity_clean": check_self_vacuity_declared("live")["vpg_code"] == _A["vacuity_declared"],
        "nopass_clean": check_no_evidence_no_pass("live")["vpg_code"] == _A["no_evidence_no_pass"],
        "code_clean": check_vacuity_code_dedicated("live")["vpg_code"] == _A["code_dedicated"],
        "flip_clean": check_flip_sample_traceable("live")["vpg_code"] == _A["flip_traceable"],
    }
    return {"flag": "VPG_PROBE_SCORED" if all(shots.values()) else "VPG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
