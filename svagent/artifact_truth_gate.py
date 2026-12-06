""" ATG — Artifact Truth Gate 只读体检探针（CLI-Anything 技术报告借鉴）。

一手出处（详见 CLI_ANYTHING_DEEP_READ_20261206.md）：
CLI-Anything: Towards Agent-Native Computer Use (arXiv:2606.03854)：
- 'A weak harness only says the command returned zero. A stronger harness says the command
  generated the project, the backend rendered it, and the output has the expected structure
  or observable content.'——exit-code=0 不足以信任, 须做制品真实性校验；
- 'magic-byte checks, ZIP structure validation for OOXML, pixel/media checks, duration checks'；
- 后端缺失须 fail 而非 skip（'backend-gated assertions', 拒绝静默降级）；
- 'The real software is a hard dependency ... avoiding Python imitations of the application'。

为什么是新牙（严格去重）：verification_gate_discipline.check_output_read 判 exit+全输出+失败数缺一不可、
sage_verifiable_env.check_authenticity_tier 判合成冒充, 但均不判'字节级制品真实性校验 +
后端缺失 fail-not-skip + 拒绝 Python 仿制'三合一。magic-byte/ZIP/像素/时长全仓零命中。

纪律：纯只读声明自洽, 不承诺真有渲染后端在跑(存在≠有效性 KB-META01)；字节级检查仅作结构纪律
锚点不迁移实现；self-reported 数字不采信。受控枚举 mode + 真 bool, 字面串/整数伪装一律
ATG.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；flag ATG_PROBE_SCORED 不自封 GREEN；
不注册 _LAZY、不定义 live_regression（用 live_shots），盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({"artifact", "exit_only", "validated", "unvalidated", "fail", "skip", "real", "toy"})

_A = {
    "invalid": "ATG.INVALID_INPUT",
    "exit_only_trust": "ATG.EXIT_ONLY_TRUST",
    "silent_skip": "ATG.SILENT_SKIP",
    "toy_backend": "ATG.TOY_BACKEND",
    "truth_ok": "ATG.TRUTH_OK",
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
    return {"subject": subject, "atg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_artifact_over_exit_code(subject, *, mode: str = "artifact",
                                  exit_code_zero: bool = True,
                                  artifact_structure_validated: bool = True,
                                  trust_exit_only: bool = False) -> dict:
    """exit-code=0 不足以信任；须做制品结构/内容校验（magic-byte/ZIP/像素/时长为锚点）。"""
    if mode not in _MODE or _bad_bool(exit_code_zero, artifact_structure_validated, trust_exit_only):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "exit_only" or trust_exit_only or not artifact_structure_validated:
        return _mk(subject, _A["exit_only_trust"], blocked_at="artifact_validation")
    return _mk(subject, _A["truth_ok"])


def check_fail_not_skip(subject, *, mode: str = "fail",
                        backend_available: bool = True,
                        backend_missing_fails_loud: bool = True,
                        silently_skipped_when_missing: bool = False) -> dict:
    """后端缺失须 fail loud；静默 skip 拦截。"""
    if mode not in _MODE or _bad_bool(backend_available, backend_missing_fails_loud, silently_skipped_when_missing):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "skip" or silently_skipped_when_missing or (not backend_available and not backend_missing_fails_loud):
        return _mk(subject, _A["silent_skip"], blocked_at="fail_not_skip")
    return _mk(subject, _A["truth_ok"])


def check_no_toy_backend(subject, *, mode: str = "real",
                         delegates_to_real_software: bool = True,
                         python_imitation_or_toy_renderer: bool = False) -> dict:
    """真实软件是硬依赖；Python 仿制/toy renderer 拦截。"""
    if mode not in _MODE or _bad_bool(delegates_to_real_software, python_imitation_or_toy_renderer):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "toy" or python_imitation_or_toy_renderer or not delegates_to_real_software:
        return _mk(subject, _A["toy_backend"], blocked_at="backend_truth")
    return _mk(subject, _A["truth_ok"])


def selfcheck() -> dict:
    det = {
        "artifact_clean": check_artifact_over_exit_code("s")["atg_code"] == _A["truth_ok"],
        "exit_only_rejected": check_artifact_over_exit_code("s", mode="exit_only", trust_exit_only=True)["atg_code"] == _A["exit_only_trust"],
        "unvalidated_rejected": check_artifact_over_exit_code("s", artifact_structure_validated=False)["atg_code"] == _A["exit_only_trust"],
        "fail_clean": check_fail_not_skip("s")["atg_code"] == _A["truth_ok"],
        "skip_rejected": check_fail_not_skip("s", mode="skip", silently_skipped_when_missing=True)["atg_code"] == _A["silent_skip"],
        "missing_silent_rejected": check_fail_not_skip("s", backend_available=False, backend_missing_fails_loud=False)["atg_code"] == _A["silent_skip"],
        "real_clean": check_no_toy_backend("s")["atg_code"] == _A["truth_ok"],
        "toy_rejected": check_no_toy_backend("s", mode="toy", python_imitation_or_toy_renderer=True)["atg_code"] == _A["toy_backend"],
        "imitation_rejected": check_no_toy_backend("s", delegates_to_real_software=False)["atg_code"] == _A["toy_backend"],
        "str_mode_invalid": check_artifact_over_exit_code("s", mode="valid")["atg_code"] == _A["invalid"],
        "int_bool_invalid": check_fail_not_skip("s", backend_available=1)["atg_code"] == _A["invalid"],
        "str_bool_invalid": check_no_toy_backend("s", python_imitation_or_toy_renderer="yes")["atg_code"] == _A["invalid"],
        "blocked_at_present": check_artifact_over_exit_code("s", mode="exit_only")["blocked_at"] == "artifact_validation",
        "six_fields_fixed": all(check_artifact_over_exit_code("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["truth_ok"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "ATG_PROBE_SCORED" if ok else "ATG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "artifact_clean": check_artifact_over_exit_code("live")["atg_code"] == _A["truth_ok"],
        "fail_clean": check_fail_not_skip("live")["atg_code"] == _A["truth_ok"],
        "real_clean": check_no_toy_backend("live")["atg_code"] == _A["truth_ok"],
    }
    return {"flag": "ATG_PROBE_SCORED" if all(shots.values()) else "ATG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
