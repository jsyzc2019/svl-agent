"""SVA — Self-Verification Audit 自验证盲区审计探针（FEM 论文借鉴，机制代码化）。

本轮 Safari（§4S586）把借鉴项从"纸面同构映射"落成可运行机制。
一手出处（arXiv:2611.21176v2 abs 逐字原文，见 audit_external/safari_self_verification_audit_20261210/）：
- Hamdi/Shor/Lejeune《Scientific Coding with Large Language Models: Evidence from
  Finite Element Analysis》(cs.SE) abs 逐字：
  "we analyze 249 failed agentic trajectories and identify six categories of self-verification
   failure. The most common are inadequate test coverage (73.1%) and reliance on generic
   consistency checks (70.3%), and in 28.5% of cases the tests share an error with the
   implementation."
  "an exploratory configuration with separate coder and tester agents achieves the highest
   observed scores ... These results identify consistency across attempts and independent
   verification as the main obstacles to trusting LLM-generated scientific code."
  "gains vary across models and harnesses, and regressions also occur."

机制（只借语义不映射 publisher 数字到判定）：
- S1 自验证通过≠正确：靠"自身检查通过"宣称正确是认知错误（→ 本仓 ERROR.md 自洽≠有效）；
- S2 测试覆盖不足 / 通用一致性检查不足：二者是两大类失败，不足以证真；
- S3 测试-实现共谋：测试与实现共享同一错误时自验证必然通过却不发现（28.5% 现象）；
- S4 独立验证打破共谋：coder/tester 信息集分离可打破同源错误（→ 三角色分离）；
- S5 回归存在：agentic 修订会引入回归，须 paired 双侧看（→ R3-2/E1 paired）；
- S6 数字折价：publisher 百分比仅背景不采信，不进判据；
- S7 flag 不自封、不进 verdict、六字段固定。

严格去重（全仓 grep 一手核验）：
- shared_error_probe（SHE）管"多模型一致被当独立证据"（答案键错/teacher 传递/grader 偏好/recusal），
  非"单个 agent 自验证失败分类 + 测试-实现共谋"；
- verifier_collapse_probe / verifier_groundtruth_probe 管验证器坍缩/输出当真值，非自验证失败分类；
- evaluation_rigor_probe / judge_information_set_probe 管评估严谨度/信息集，非本码；
- 全仓 grep self-verification-failure / tests-share-error / separate-coder-tester 零命中 → 真空。

纪律：纯只读；受控枚举 + 真 bool，字面串/整数/partial 伪装一律 SVA.INVALID_INPUT；
短路返回；中文锚点集中 _A；六字段边界固定；flag SVA_SCORED 不自封 GREEN；
selfcheck + live_shots 可证伪；不注册 _LAZY、不定义 live_regression（_LAZY 恒 279）；
避免 spec_from_file_location + kernel 字面串双命中加载计数探针。
候选机制明示：不编译进生产门禁、不改判据、不碰冻结面、不进 verdict；终裁权在用户。
"""
from __future__ import annotations

_ENUM_MODE = frozenset({"self", "independent"})

_A = {
    "invalid": ("SVA.INVALID_INPUT", "入参非受控枚举/真bool——字面串或整数伪装一律flag"),
    # S1 自验证通过≠正确
    "self_check_as_truth": ("SVA.SELF_CHECK_AS_TRUTH", "把'自身检查通过'当正确——自洽≠有效"),
    "self_check_not_truth": ("SVA.SELF_CHECK_NOT_TRUTH", "自身检查通过不冒领为正确——克制"),
    # S2 测试覆盖不足 / 通用一致性检查不足
    "coverage_inadequate": ("SVA.COVERAGE_INADEQUATE", "测试覆盖不足——未触达数值真值"),
    "coverage_adequate": ("SVA.COVERAGE_ADEQUATE", "测试覆盖充分"),
    "generic_consistency_only": ("SVA.GENERIC_CONSISTENCY_ONLY", "仅靠通用一致性检查——无法证真"),
    "ground_truth_checked": ("SVA.GROUND_TRUTH_CHECKED", "有数值真值对照——非仅一致性"),
    # S3 测试-实现共谋
    "shared_error_blind": ("SVA.SHARED_ERROR_BLIND", "测试与实现共享同一错误——自验证必然漏检"),
    "no_shared_error": ("SVA.NO_SHARED_ERROR", "测试与实现无同源错误"),
    # S4 独立验证打破共谋
    "independent_breaks_shared": ("SVA.INDEPENDENT_BREAKS_SHARED", "独立 coder/tester 信息集分离——打破同源"),
    "same_source_collusion": ("SVA.SAME_SOURCE_COLLUSION", "同源验证未隔离——共谋未打破"),
    # S5 回归存在须 paired 双侧
    "regression_unaccounted": ("SVA.REGRESSION_UNACCOUNTED", "有回归却未 paired 双侧报出——单侧美化"),
    "regression_paired": ("SVA.REGRESSION_PAIRED", "回归已 paired 双侧报出——诚实"),
    # S6 publisher 数字折价
    "publisher_number_adopted": ("SVA.PUBLISHER_NUMBER_ADOPTED", "publisher 百分比进判据——越界采信"),
    "publisher_number_discounted": ("SVA.PUBLISHER_NUMBER_DISCOUNTED", "publisher 数字仅背景不采信"),
}


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


def _mk(subject, key):
    code, msg = _A[key]
    return {"subject": subject, "sva_code": code, "sva_message": msg}


def check_self_check_not_truth(subject, *, self_check_passed=True, claims_correct=False) -> dict:
    """S1：自身检查通过不冒领为正确。"""
    if _bad_bool(self_check_passed, claims_correct):
        return _mk(subject, "invalid")
    if self_check_passed and claims_correct:
        return _mk(subject, "self_check_as_truth")
    return _mk(subject, "self_check_not_truth")


def check_coverage(subject, *, tests_cover_numeric_truth=True) -> dict:
    """S2a：测试须触达数值真值，非覆盖不足。"""
    if _bad_bool(tests_cover_numeric_truth):
        return _mk(subject, "invalid")
    return _mk(subject, "coverage_adequate" if tests_cover_numeric_truth else "coverage_inadequate")


def check_generic_consistency(subject, *, only_generic_consistency=False, numeric_ground_truth=True) -> dict:
    """S2b：仅靠通用一致性检查不足以证真，须有数值真值对照。"""
    if _bad_bool(only_generic_consistency, numeric_ground_truth):
        return _mk(subject, "invalid")
    if only_generic_consistency and not numeric_ground_truth:
        return _mk(subject, "generic_consistency_only")
    return _mk(subject, "ground_truth_checked")


def check_shared_error(subject, *, tests_share_impl_error=False) -> dict:
    """S3：测试与实现共享同一错误 → 自验证必然漏检。"""
    if _bad_bool(tests_share_impl_error):
        return _mk(subject, "invalid")
    return _mk(subject, "shared_error_blind" if tests_share_impl_error else "no_shared_error")


def check_independent_verification(subject, *, mode="independent", info_set_isolated=True,
                                   shared_error_present=False) -> dict:
    """S4：独立 coder/tester 信息集隔离可打破同源错误。"""
    if mode not in _ENUM_MODE or _bad_bool(info_set_isolated, shared_error_present):
        return _mk(subject, "invalid")
    if mode == "independent" and info_set_isolated:
        return _mk(subject, "independent_breaks_shared")
    if shared_error_present and not info_set_isolated:
        return _mk(subject, "same_source_collusion")
    return _mk(subject, "independent_breaks_shared" if mode == "independent" else "same_source_collusion")


def check_regression_paired(subject, *, regression_occurred=False, paired_two_sided=False) -> dict:
    """S5：有回归须 paired 双侧报出，不得单侧美化。"""
    if _bad_bool(regression_occurred, paired_two_sided):
        return _mk(subject, "invalid")
    if regression_occurred and not paired_two_sided:
        return _mk(subject, "regression_unaccounted")
    return _mk(subject, "regression_paired")


def check_publisher_number_discount(subject, *, publisher_pct_in_verdict=False) -> dict:
    """S6：publisher 百分比仅背景，不进判据。"""
    if _bad_bool(publisher_pct_in_verdict):
        return _mk(subject, "invalid")
    return _mk(subject, "publisher_number_adopted" if publisher_pct_in_verdict else "publisher_number_discounted")


_GOOD = frozenset({
    "SVA.SELF_CHECK_NOT_TRUTH", "SVA.COVERAGE_ADEQUATE", "SVA.GROUND_TRUTH_CHECKED",
    "SVA.NO_SHARED_ERROR", "SVA.INDEPENDENT_BREAKS_SHARED", "SVA.REGRESSION_PAIRED",
    "SVA.PUBLISHER_NUMBER_DISCOUNTED",
})


def audit(subject, *, self_check_passed=True, claims_correct=False,
          tests_cover_numeric_truth=True, only_generic_consistency=False, numeric_ground_truth=True,
          tests_share_impl_error=False, mode="independent", info_set_isolated=True,
          shared_error_present=False, regression_occurred=False, paired_two_sided=False,
          publisher_pct_in_verdict=False) -> dict:
    checks = {
        "S1_self_check": check_self_check_not_truth(
            subject, self_check_passed=self_check_passed, claims_correct=claims_correct),
        "S2a_coverage": check_coverage(subject, tests_cover_numeric_truth=tests_cover_numeric_truth),
        "S2b_generic": check_generic_consistency(
            subject, only_generic_consistency=only_generic_consistency, numeric_ground_truth=numeric_ground_truth),
        "S3_shared_error": check_shared_error(subject, tests_share_impl_error=tests_share_impl_error),
        "S4_independent": check_independent_verification(
            subject, mode=mode, info_set_isolated=info_set_isolated, shared_error_present=shared_error_present),
        "S5_regression": check_regression_paired(
            subject, regression_occurred=regression_occurred, paired_two_sided=paired_two_sided),
        "S6_publisher_num": check_publisher_number_discount(
            subject, publisher_pct_in_verdict=publisher_pct_in_verdict),
    }
    invalid = any(v["sva_code"] == _A["invalid"][0] for v in checks.values())
    gaps = [k for k, v in checks.items()
            if v["sva_code"] not in _GOOD and v["sva_code"] != _A["invalid"][0]]
    ok = (not invalid) and not gaps
    return {
        "subject": subject, "flag": "SVA_SCORED", "ok": ok, "gaps": gaps,
        "checks": checks, **_boundary_fields(),
    }


def selfcheck() -> dict:
    det = {
        "S1_as_truth_detected": check_self_check_not_truth("s1", self_check_passed=True, claims_correct=True)["sva_code"] == "SVA.SELF_CHECK_AS_TRUTH",
        "S1_clean": check_self_check_not_truth("s1c")["sva_code"] == "SVA.SELF_CHECK_NOT_TRUTH",
        "S2a_inadequate_detected": check_coverage("s2a", tests_cover_numeric_truth=False)["sva_code"] == "SVA.COVERAGE_INADEQUATE",
        "S2a_clean": check_coverage("s2ac")["sva_code"] == "SVA.COVERAGE_ADEQUATE",
        "S2b_generic_detected": check_generic_consistency("s2b", only_generic_consistency=True, numeric_ground_truth=False)["sva_code"] == "SVA.GENERIC_CONSISTENCY_ONLY",
        "S2b_clean": check_generic_consistency("s2bc")["sva_code"] == "SVA.GROUND_TRUTH_CHECKED",
        "S3_shared_detected": check_shared_error("s3", tests_share_impl_error=True)["sva_code"] == "SVA.SHARED_ERROR_BLIND",
        "S3_clean": check_shared_error("s3c")["sva_code"] == "SVA.NO_SHARED_ERROR",
        "S4_collusion_detected": check_independent_verification("s4", mode="self", info_set_isolated=False, shared_error_present=True)["sva_code"] == "SVA.SAME_SOURCE_COLLUSION",
        "S4_clean": check_independent_verification("s4c")["sva_code"] == "SVA.INDEPENDENT_BREAKS_SHARED",
        "S5_unaccounted_detected": check_regression_paired("s5", regression_occurred=True)["sva_code"] == "SVA.REGRESSION_UNACCOUNTED",
        "S5_clean": check_regression_paired("s5c")["sva_code"] == "SVA.REGRESSION_PAIRED",
        "S6_adopted_detected": check_publisher_number_discount("s6", publisher_pct_in_verdict=True)["sva_code"] == "SVA.PUBLISHER_NUMBER_ADOPTED",
        "S6_clean": check_publisher_number_discount("s6c")["sva_code"] == "SVA.PUBLISHER_NUMBER_DISCOUNTED",
        "bool_guard": check_coverage("gb", tests_cover_numeric_truth=1)["sva_code"] == "SVA.INVALID_INPUT",
        "enum_guard": check_independent_verification("ge", mode="maybe")["sva_code"] == "SVA.INVALID_INPUT",
        "audit_gap_detected": audit("ga", claims_correct=True, tests_cover_numeric_truth=False,
                                    only_generic_consistency=True, numeric_ground_truth=False,
                                    tests_share_impl_error=True, mode="self", info_set_isolated=False,
                                    regression_occurred=True, publisher_pct_in_verdict=True)["ok"] is False,
        "audit_clean": audit("gc")["ok"] is True,
    }
    n = len(det)
    passed = sum(1 for v in det.values() if v)
    ok = all(det.values())
    return {
        "flag": "SVA_PROBE_SCORED" if ok else "SVA_PROBE_GAP",
        "detected": det, "n": n, "passed": passed, **_boundary_fields(),
    }


def live_shots() -> dict:
    """现场回归：clean green + 各类注入各被对应检查检出。"""
    clean = audit("live_clean")["ok"] is True
    shots = {
        "self_as_truth": audit("l1", claims_correct=True)["ok"] is False,
        "coverage_inadequate": audit("l2", tests_cover_numeric_truth=False)["ok"] is False,
        "generic_only": audit("l3", only_generic_consistency=True, numeric_ground_truth=False)["ok"] is False,
        "shared_error": audit("l4", tests_share_impl_error=True)["ok"] is False,
        "collusion": audit("l5", mode="self", info_set_isolated=False, shared_error_present=True)["ok"] is False,
        "regression_unaccounted": audit("l6", regression_occurred=True)["ok"] is False,
        "publisher_adopted": audit("l7", publisher_pct_in_verdict=True)["ok"] is False,
        "boundary": _boundary_fields() == {
            "verdict_unchanged": True, "consumed": False,
            "is_gate_verdict": False, "ambient_still_zero": True,
            "enters_verdict": False, "never_self_declare_L5": True,
        },
    }
    ok = clean and all(shots.values())
    return {"flag": "SVA_LIVE_GREEN" if ok else "SVA_LIVE_GAP",
            "clean": clean, "shots": shots, **_boundary_fields()}


if __name__ == "__main__":
    import json
    print(json.dumps({"selfcheck": selfcheck(), "live": live_shots()}, ensure_ascii=False, indent=2))
