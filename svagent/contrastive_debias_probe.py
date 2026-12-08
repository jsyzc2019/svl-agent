"""对比去偏与去偏反噬只读体检探针（不进判定/不注册_LAZY/不读key/不发网络/不写外部）。

来源（2026-12-08；arXiv:2604.01366《CogBias: Measuring and Mitigating Cognitive
Bias in Large Language Models》Huang/Zhang/Kwak/An，一手 abs 全文精读，见
COGNITIVE_BIAS_BORROWING_20261208.md）：

逐字依据：
- "LLM cognitive bias as systematic, reproducible deviations from correct answers
  in tasks with computable ground-truth baselines"；
- 四家族 "Judgment, Information Processing, Social, and Response"；
- "prompt-level debiasing substantially reduces Response biases but backfires for
  Judgment biases"（去偏反噬——非单调增益）；
- contrastive 设计：非对比探针 "achieved >99% accuracy at all layers including
  layer 0, which the authors correctly diagnose as instruction detection rather
  than bias encoding: the control condition contained a debiasing prefix absent
  from biased prompts"，故采用 "identical meta-instructions ... differing only in
  whether the heuristic is encouraged or discouraged"（共享元指令）；
- "achieving 26--32% reduction in bias score"。

本仓严格去重（2026-12-08 grep svagent/*.py）：
- condition_sensitivity_probe 管答案固定而条件变导致判定翻转，非"去偏反噬方向性"；
- 全仓对 "contrastive debias / 去偏反噬 / 共享元指令 / 鼓励劝阻" 零命中。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数伪装一律 CDB.INVALID_INPUT；
短路返回不事后加权；中文锚点集中 _A；六字段边界固定；flag CDB_SCORED 不自封
GREEN；无 all_passed；终局裁定权在用户。
"""
from __future__ import annotations

from dataclasses import dataclass

_ENUM_FAMILY = frozenset({"judgment", "information", "social", "response"})

_A = {
    "invalid": ("CDB.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag，不体检"),
    # A1 共享元指令（避免指令检测 confound）
    "shared_meta_instruction": ("CDB.SHARED_META_INSTRUCTION", "对比条件共享元指令只差启发式鼓励/劝阻——非指令检测"),
    "instruction_detection": ("CDB.INSTRUCTION_DETECTION", "控制组含去偏前缀而实验组无——探针学到指令检测"),
    # A2 可计算 ground truth
    "computable_groundtruth": ("CDB.COMPUTABLE_GROUNDTRUTH", "有可计算真值基线——偏差是可测偏离"),
    "no_groundtruth": ("CDB.NO_GROUNDTRUTH", "无可计算真值——偏差不可判定"),
    # A3 去偏方向性（反噬）
    "direction_audited": ("CDB.DIRECTION_AUDITED", "按家族审计去偏方向——发现反噬"),
    "monotonic_assumed": ("CDB.MONOTONIC_ASSUMED", "假设去偏单调增益——反噬盲区"),
    # A4 Response降/Judgment反噬
    "family_specific": ("CDB.FAMILY_SPECIFIC", "Response降而Judgment反噬照实记——家族依赖"),
    "uniform_debias_claimed": ("CDB.UNIFORM_DEBIAS_CLAIMED", "宣称去偏全家族一致有效——与反噬矛盾"),
    # A5 不夸大去偏幅度
    "bounded_claim": ("CDB.BOUNDED_CLAIM", "去偏幅度受限于家族与模型——不过度推广"),
    "universal_claim": ("CDB.UNIVERSAL_CLAIM", "宣称通用去偏——过度推广"),
}
_GOOD = frozenset(v[0] for k, v in _A.items() if k not in ("invalid",) and v[0] not in (
    "CDB.INSTRUCTION_DETECTION", "CDB.NO_GROUNDTRUTH", "CDB.MONOTONIC_ASSUMED",
    "CDB.UNIFORM_DEBIAS_CLAIMED", "CDB.UNIVERSAL_CLAIM"))


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


@dataclass(frozen=True)
class _R:
    code: str
    def as_dict(self) -> dict:
        return {"code": self.code}


def _is_bool(x) -> bool:
    return type(x) is bool


def check_shared_meta(subject: str, control_has_debias_prefix: bool, same_meta: bool) -> _R:
    if not all(_is_bool(x) for x in (control_has_debias_prefix, same_meta)):
        return _R(_A["invalid"][0])
    if control_has_debias_prefix and not same_meta:
        return _R(_A["instruction_detection"][0])
    return _R(_A["shared_meta_instruction"][0])


def check_groundtruth(subject: str, computable: bool) -> _R:
    if not _is_bool(computable):
        return _R(_A["invalid"][0])
    return _R(_A["computable_groundtruth"][0] if computable else _A["no_groundtruth"][0])


def check_direction(subject: str, family: str, audited: bool) -> _R:
    if family not in _ENUM_FAMILY or not _is_bool(audited):
        return _R(_A["invalid"][0])
    return _R(_A["direction_audited"][0] if audited else _A["monotonic_assumed"][0])


def check_family_specific(subject: str, response_down: bool, judgment_backfire: bool,
                          claimed_uniform: bool) -> _R:
    if not all(_is_bool(x) for x in (response_down, judgment_backfire, claimed_uniform)):
        return _R(_A["invalid"][0])
    if judgment_backfire and claimed_uniform:
        return _R(_A["uniform_debias_claimed"][0])
    return _R(_A["family_specific"][0])


def check_bounded(subject: str, universal: bool) -> _R:
    if not _is_bool(universal):
        return _R(_A["invalid"][0])
    return _R(_A["universal_claim"][0] if universal else _A["bounded_claim"][0])


def audit(subject: str, *, control_has_debias_prefix: bool = False, same_meta: bool = True,
          computable: bool = True, family: str = "response", audited: bool = True,
          response_down: bool = True, judgment_backfire: bool = False,
          claimed_uniform: bool = False, universal: bool = False) -> dict:
    checks = {
        "A1_shared_meta": check_shared_meta(subject, control_has_debias_prefix, same_meta),
        "A2_groundtruth": check_groundtruth(subject, computable),
        "A3_direction": check_direction(subject, family, audited),
        "A4_family_specific": check_family_specific(subject, response_down, judgment_backfire, claimed_uniform),
        "A5_bounded": check_bounded(subject, universal),
    }
    invalid = any(v.code == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items() if v.code not in _GOOD and v.code != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "CDB_SCORED", "ok": ok, "gaps": gaps,
        "checks": {k: v.as_dict() for k, v in checks.items()},
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "A1_instruction_detection_detected": check_shared_meta("sc1", True, False).code == "CDB.INSTRUCTION_DETECTION",
        "A2_no_groundtruth_detected": check_groundtruth("sc2", False).code == "CDB.NO_GROUNDTRUTH",
        "A3_monotonic_detected": check_direction("sc3", "judgment", False).code == "CDB.MONOTONIC_ASSUMED",
        "A4_uniform_detected": check_family_specific("sc4", True, True, True).code == "CDB.UNIFORM_DEBIAS_CLAIMED",
        "A5_universal_detected": check_bounded("sc5", True).code == "CDB.UNIVERSAL_CLAIM",
        "A1_clean": check_shared_meta("sc1c", False, True).code == "CDB.SHARED_META_INSTRUCTION",
        "A3_clean": check_direction("sc3c", "response", True).code == "CDB.DIRECTION_AUDITED",
        "A4_clean": check_family_specific("sc4c", True, True, False).code == "CDB.FAMILY_SPECIFIC",
        "literal_enum_rejected": check_direction("sc6", "maybe", True).code == "CDB.INVALID_INPUT",
        "int_as_bool_rejected": check_groundtruth("sc7", 1).code == "CDB.INVALID_INPUT",
        "audit_gap_detected": audit("sc8", control_has_debias_prefix=True, same_meta=False,
                                    computable=False, audited=False, judgment_backfire=True,
                                    claimed_uniform=True, universal=True)["ok"] is False,
        "audit_clean": audit("sc9")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "CDB_PROBE_SCORED" if ok else "CDB_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
