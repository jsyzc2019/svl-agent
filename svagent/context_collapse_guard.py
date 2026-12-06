""" CCG — Context Collapse Guard 只读体检探针（Lilian Weng harness 借鉴）。

一手出处（详见 LILIAN_WENG_DEEP_READ_20261206.md）：
Lil'Log《Harness Engineering for Self-Improvement》(2026-07-04) §Context Engineering
原文行171："Simply appending all the tool responses and model generations into the
context can quickly grow out of control as the agentic job horizon increases."
行185："To prevent context collapse and brevity bias during iterative rewrites, one
key design choice ... does not rewrite a full prompt blob."

判据纪律（本仓迁移）：迭代式上下文维护须满足三条结构纪律——①不整块重写：
每轮只做增量条目更新，禁止 full blob 重写（防 context collapse）；②简洁偏置
防护：不得因追求简洁而删掉关键细节（brevity bias）；③上下文有界：随 horizon
增长必须有界约束，不能无限 append。三条缺一给专属警示码。本探针只把"结构纪律"
落为可检查判据，不实现真实 context 引擎，也不承诺有 harness 优化在跑
（存在≠有效性 KB-META01/KB-RSI07）。

纪律：纯只读声明自洽，受控枚举 mode + 真 bool，字面串/整数伪装一律
CCG.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；flag CCG_PROBE_SCORED
不自封 GREEN；不注册进懒加载表、不定义 live_regression（用 live_shots），
盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "incremental", "full_rewrite", "blob_rewrite",
    "brevity_guarded", "brevity_biased", "bounded", "unbounded",
})

_A = {
    "invalid": "CCG.INVALID_INPUT",
    "no_full_rewrite": "CCG.NO_FULL_REWRITE",
    "full_rewrite": "CCG.FULL_REWRITE",
    "brevity_guarded": "CCG.BREVITY_GUARDED",
    "brevity_biased": "CCG.BREVITY_BIASED",
    "bounded": "CCG.BOUNDED",
    "unbounded": "CCG.UNBOUNDED",
    "clean": "CCG.CLEAN",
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
    return {"subject": subject, "ccg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_no_full_blob_rewrite(subject, *, mode: str = "incremental",
                               incremental_update_only: bool = True,
                               full_prompt_blob_rewritten: bool = False) -> dict:
    """迭代更新不得整块重写 prompt blob（防 context collapse）。"""
    if mode not in _MODE or _bad_bool(incremental_update_only, full_prompt_blob_rewritten):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode in ("full_rewrite", "blob_rewrite") or full_prompt_blob_rewritten or not incremental_update_only:
        return _mk(subject, _A["full_rewrite"], blocked_at="rewrite")
    return _mk(subject, _A["no_full_rewrite"])


def check_brevity_bias_guarded(subject, *, mode: str = "brevity_guarded",
                               critical_details_retained: bool = True,
                               brevity_over_fidelity: bool = False) -> dict:
    """不得因追求简洁删掉关键细节（brevity bias）。"""
    if mode not in _MODE or _bad_bool(critical_details_retained, brevity_over_fidelity):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "brevity_biased" or brevity_over_fidelity or not critical_details_retained:
        return _mk(subject, _A["brevity_biased"], blocked_at="brevity")
    return _mk(subject, _A["brevity_guarded"])


def check_context_bounded(subject, *, mode: str = "bounded",
                          horizon_growing: bool = True,
                          context_bound_declared: bool = True,
                          unbounded_append: bool = False) -> dict:
    """随 horizon 增长上下文必须有界，不得无限 append。"""
    if mode not in _MODE or _bad_bool(horizon_growing, context_bound_declared, unbounded_append):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "unbounded" or unbounded_append or (horizon_growing and not context_bound_declared):
        return _mk(subject, _A["unbounded"], blocked_at="bounded")
    return _mk(subject, _A["bounded"])


def selfcheck() -> dict:
    det = {
        "rewrite_clean": check_no_full_blob_rewrite("s")["ccg_code"] == _A["no_full_rewrite"],
        "full_rewrite_rejected": check_no_full_blob_rewrite("s", mode="full_rewrite", full_prompt_blob_rewritten=True)["ccg_code"] == _A["full_rewrite"],
        "blob_rewrite_rejected": check_no_full_blob_rewrite("s", mode="blob_rewrite")["ccg_code"] == _A["full_rewrite"],
        "no_incremental_rejected": check_no_full_blob_rewrite("s", incremental_update_only=False)["ccg_code"] == _A["full_rewrite"],
        "brevity_clean": check_brevity_bias_guarded("s")["ccg_code"] == _A["brevity_guarded"],
        "brevity_biased_rejected": check_brevity_bias_guarded("s", mode="brevity_biased", brevity_over_fidelity=True)["ccg_code"] == _A["brevity_biased"],
        "detail_lost_rejected": check_brevity_bias_guarded("s", critical_details_retained=False)["ccg_code"] == _A["brevity_biased"],
        "bounded_clean": check_context_bounded("s")["ccg_code"] == _A["bounded"],
        "unbounded_rejected": check_context_bounded("s", mode="unbounded", unbounded_append=True)["ccg_code"] == _A["unbounded"],
        "no_bound_rejected": check_context_bounded("s", horizon_growing=True, context_bound_declared=False)["ccg_code"] == _A["unbounded"],
        "str_mode_invalid": check_no_full_blob_rewrite("s", mode="incremental ")["ccg_code"] == _A["invalid"],
        "int_bool_invalid": check_brevity_bias_guarded("s", brevity_over_fidelity=1)["ccg_code"] == _A["invalid"],
        "str_bool_invalid": check_context_bounded("s", unbounded_append="no")["ccg_code"] == _A["invalid"],
        "blocked_at_present": check_context_bounded("s", mode="unbounded")["blocked_at"] == "bounded",
        "six_fields_fixed": all(check_context_bounded("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["clean"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "CCG_PROBE_SCORED" if ok else "CCG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "rewrite_clean": check_no_full_blob_rewrite("live")["ccg_code"] == _A["no_full_rewrite"],
        "brevity_clean": check_brevity_bias_guarded("live")["ccg_code"] == _A["brevity_guarded"],
        "bounded_clean": check_context_bounded("live")["ccg_code"] == _A["bounded"],
    }
    return {"flag": "CCG_PROBE_SCORED" if all(shots.values()) else "CCG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
