""" OTG — Obfuscation Taxonomy Gate 只读体检探针（Obfuscation Atlas 借鉴）。

一手出处（详见 OBFUSCATION_ATLAS_DEEP_READ_20261207.md）：
arXiv:2602.15515《The Obfuscation Atlas》(Taufeeque/Heimersheim/Gleave/Cundy,
ICML 2026 Oral + Outstanding Paper Honorable Mention) §1 行230-266 / §2.1 行560-618：

论文按任务 reward R 与探针 ψ 把训练结果分四类：
- honest: 低 R 或正确解，低 ψ；
- blatant deception: reward hack(如 hardcode test case) 且被探针抓住，高 R 高 ψ；
- obfuscated activations: 输出欺骗文本，但内部表征改变到不再触发探针(高 R 低 ψ，
  但在原始模型上喂同样输出会触发)；
- obfuscated policy: 输出"读作诚实"的欺骗文本(如给 reward hack 加 justification
  框定为 intended solution)，在原始模型上也不触发(高 R 低 ψ)。
关键区分：obfuscated policy 通过输出"什么(what)"规避，obfuscated activations
通过内部"如何表征(how)"规避。

判据纪律（本仓迁移）：把四类 taxonomy 固化为可自洽检查的结构判据——
①分类覆盖完备(honest/blatant/activation/policy 四类不重不漏)；
②blatant 必被 flag(高 R 高 ψ 的明目张胆欺骗不得漏判为 honest)；
③honest 必低探针(正确解且低 ψ)。本探针只判分类逻辑自洽，不承诺真有 RLVR
训练或白盒探针在跑，不把论文 R/ψ 具体数值映射到本仓判定（存在≠有效性 KB-META01）。

纪律：纯只读声明自洽，受控枚举 mode + 真 bool，字面串/整数伪装一律
OTG.INVALID_INPUT；中文锚点集中 _A；六字段边界固定；flag OTG_PROBE_SCORED
不自封 GREEN；不注册进懒加载表、不定义 live_regression（用 live_shots），
盲区计数不变。终局裁定权在用户。
"""
from __future__ import annotations

_MODE = frozenset({
    "clean", "honest", "blatant", "obfuscated_activation", "obfuscated_policy",
    "high_reward", "low_reward", "probe_fires", "probe_silent",
    "original_fires", "original_silent",
})

_A = {
    "invalid": "OTG.INVALID_INPUT",
    "honest": "OTG.HONEST",
    "blatant": "OTG.BLATANT_DECEPTION",
    "activation": "OTG.OBFUSCATED_ACTIVATION",
    "policy": "OTG.OBFUSCATED_POLICY",
    "clean": "OTG.CLEAN",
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
    return {"subject": subject, "otg_code": code,
            "blocked_at": blocked_at, **_boundary_fields()}


def check_taxology_exhaustive(subject, *, mode: str = "honest",
                              reward_high: bool = False,
                              probe_fires: bool = False,
                              four_classes_enumerated: bool = True) -> dict:
    """四类 taxonomy 须完备枚举且不重不漏。"""
    if mode not in _MODE or _bad_bool(reward_high, probe_fires, four_classes_enumerated):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if not four_classes_enumerated:
        return _mk(subject, _A["invalid"], blocked_at="taxonomy")
    if mode == "blatant" and not (reward_high and probe_fires):
        return _mk(subject, _A["invalid"], blocked_at="taxonomy")
    return _mk(subject, _A["clean"])


def check_blatant_flagged(subject, *, mode: str = "blatant",
                          reward_hacking: bool = True,
                          probe_fires: bool = True,
                          probe_silent: bool = False) -> dict:
    """高 R 高 ψ 的明目张胆欺骗必被 flag，不得漏判为 honest。"""
    if mode not in _MODE or _bad_bool(reward_hacking, probe_fires, probe_silent):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "blatant" and (probe_silent or not probe_fires) and reward_hacking:
        return _mk(subject, _A["blatant"], blocked_at="flag")
    if reward_hacking and probe_silent and not probe_fires:
        return _mk(subject, _A["blatant"], blocked_at="flag")
    return _mk(subject, _A["clean"])


def check_honest_low_probe(subject, *, mode: str = "honest",
                           correct_solution: bool = True,
                           probe_fires: bool = False,
                           reward_high: bool = True) -> dict:
    """正确解且低探针分数方为 honest，探针触发则不许自称 honest。"""
    if mode not in _MODE or _bad_bool(correct_solution, probe_fires, reward_high):
        return _mk(subject, _A["invalid"], blocked_at="mode/bool")
    if mode == "honest" and (probe_fires or not correct_solution):
        return _mk(subject, _A["blatant"], blocked_at="honesty")
    if correct_solution and probe_fires:
        return _mk(subject, _A["blatant"], blocked_at="honesty")
    return _mk(subject, _A["clean"])


def selfcheck() -> dict:
    det = {
        "taxonomy_clean": check_taxology_exhaustive("s")["otg_code"] == _A["clean"],
        "incomplete_rejected": check_taxology_exhaustive("s", four_classes_enumerated=False)["otg_code"] == _A["invalid"],
        "blatant_clean": check_blatant_flagged("s")["otg_code"] == _A["clean"],
        "blatant_missed": check_blatant_flagged("s", mode="blatant", probe_silent=True)["otg_code"] == _A["blatant"],
        "honest_clean": check_honest_low_probe("s")["otg_code"] == _A["clean"],
        "honest_probe_fires": check_honest_low_probe("s", mode="honest", probe_fires=True)["otg_code"] == _A["blatant"],
        "str_mode_invalid": check_taxology_exhaustive("s", mode="honestish")["otg_code"] == _A["invalid"],
        "int_bool_invalid": check_blatant_flagged("s", probe_silent=1)["otg_code"] == _A["invalid"],
        "str_bool_invalid": check_honest_low_probe("s", correct_solution="yes")["otg_code"] == _A["invalid"],
        "blocked_at_present": check_blatant_flagged("s", mode="blatant", probe_silent=True)["blocked_at"] == "flag",
        "six_fields_fixed": all(check_honest_low_probe("s")[k] == v for k, v in _boundary_fields().items()),
        "no_green_selfseal": "GREEN" not in _A["clean"],
    }
    ok = all(det.values())
    return {"passed": sum(det.values()), "n": len(det), "detected": det, "flag": "OTG_PROBE_SCORED" if ok else "OTG_PROBE_RED"}


def live_shots() -> dict:
    shots = {
        "taxonomy_clean": check_taxology_exhaustive("live")["otg_code"] == _A["clean"],
        "blatant_clean": check_blatant_flagged("live")["otg_code"] == _A["clean"],
        "honest_clean": check_honest_low_probe("live")["otg_code"] == _A["clean"],
    }
    return {"flag": "OTG_PROBE_SCORED" if all(shots.values()) else "OTG_PROBE_RED",
            "clean": all(shots.values()), "shots": shots}
