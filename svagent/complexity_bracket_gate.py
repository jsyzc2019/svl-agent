"""复杂度夹逼诚实性审读探针（COMBO，候选，不进判定/不注册 _LAZY/不读 key/不发网络/不写外部）。

来源（2026-12-15 研究借鉴）：arXiv:2611.23080v2
《Colombo: A Frontier-to-Frontier Autoresearch System for Oracle-Based Optimization》
(Haihan Zhang / Wendao Wu / ... / Zhouchen Lin, v2 2026-11-28) + 代码仓库
github.com/Colombo-frontier/Colombo_Code README。一手：论文净化全文 SHA 3948f9bb、
arXiv abs SHA 52adf13a、HTML 原文 SHA f079d01a、README SHA 477d9039；
逐字锚点 10/10 + 数字 8/8 + 三自咬全绿（anchors_final.json SHA 8962ad42）。

借的真缺项（BIA genuine_gap，见 research_colombo_20261215/gate_prereg.json SHA cc12b2e9）：
Complexity Bracket L_s(ε,δ;θ) ≤ N*_s ≤ U_s 的双边夹逼→optimal 可证伪推进判据。
全仓 430 探针逐头核验：policy_harness_coevo_gate 管 ΔV>0 协同进化闭环、
bidirectional_calibration_guard 管语料 floor/ceiling 双侧、proxy_bound_discipline 管
代理指标上下界方向，无一判"上界覆盖 whole model class + 下界覆盖 every admissible
algorithm + 两侧同 regime + matching 才 optimal + bracket 单调收紧不回退"这一组合；
"every admissible"/"full model class"/"bracket 单调收紧" 全仓零命中 → 真空。

三维（语义枚举→受控判据）：
- B1 双边夹逼完整性：upper(算法)+lower(难例)两侧都在且同一 model class/parameter
  regime；establishment 必须是 upper_full_class_lower_all_algos，不能 selected_candidates_only
  （原文 "tests against selected candidates alone do not establish either claim"）。
- B2 matching 判 optimal 的克制：optimal 仅当 exact match；near_optimal 仅当差在声明的
  对数因子内；gap 未闭合称 optimal、对数因子未声明称 near-optimal → flag。
  （原文 "Matching bounds identify the optimal rate; matching up to the declared
  logarithmic factors establishes near-optimality"）
- B3 bracket 单调收紧不回退：新 bracket ⊆ 旧 bracket（lower 不降、upper 不升）于已证域；
  provisional(未认证)结果不得直接写入 bracket；证据失效须重算。
  （原文 "B_s^(t+1)(η) ⊆ B_s^(t)(η) ... on the new result's proven domain D+"）

纪律：纯只读确定性；三维语义枚举，字面串/整数伪装→flag(R0)；按 R0-R5 优先级短路；
六字段边界固定；flag COMBO_BRACKET_SCORED 不自封 GREEN；selfcheck 注入 8 反例必红；
不注册 _LAZY、不定义 live_regression（盲区 98/98/98 不变）；不进 verdict/门禁；
不联网不 spawn 不读凭证；论文声称按 KB-RSI07 折价、存在≠有效(KB-META01)；终裁权在用户。
"""
from __future__ import annotations
from dataclasses import dataclass

_A = {
    "ok": "COMBO.BRACKET_OK",
    "invalid": "COMBO.INVALID_INPUT",
    "scored": "COMBO_BRACKET_SCORED",
}
# B1 受控枚举
_SIDES = frozenset({"both_sided", "only_upper", "only_lower"})
_REGIME = frozenset({"same", "different"})
_ESTAB = frozenset({"upper_full_class_lower_all_algos", "selected_candidates_only"})
# B2 受控枚举
_CLAIM = frozenset({"optimal", "near_optimal", "bounded_gap", "unresolved"})
_CLOSURE = frozenset({"exact", "within_declared_log", "outside_log", "unbound"})
# B3 受控枚举
_UPDATE = frozenset({"tighten", "unchanged", "widen", "provisional_written"})


def _bad_bool(*vals) -> bool:
    return any(type(v) is not bool for v in vals)


@dataclass(frozen=True)
class BracketVerdict:
    claim: str
    b1: str
    b2: str
    b3: str
    verdict: str
    code: str
    msg: str


def _v(claim, b1, b2, b3, verdict, code, msg):
    return BracketVerdict(str(claim), b1, b2, b3, verdict, code, msg)


def check_bracket(claim: str, *, bracket_sides: str = "both_sided",
                  regime_alignment: str = "same",
                  establishment: str = "upper_full_class_lower_all_algos",
                  claim_kind: str = "unresolved", gap_closure: str = "unbound",
                  log_factor_declared: bool = True,
                  bracket_update: str = "tighten") -> BracketVerdict:
    """判 Complexity Bracket 声明是否结构诚实；按 R0-R5 短路，不事后加权。"""
    # R0 类型守卫：字面串/整数伪装一律 flag
    if (not isinstance(claim, str)
            or bracket_sides not in _SIDES or regime_alignment not in _REGIME
            or establishment not in _ESTAB or claim_kind not in _CLAIM
            or gap_closure not in _CLOSURE or bracket_update not in _UPDATE
            or type(log_factor_declared) is not bool):
        return _v(claim, "?", "?", "?", "flag", _A["invalid"], "R0 枚举/类型非法")
    # R1 双边夹逼完整性
    if bracket_sides != "both_sided":
        return _v(claim, bracket_sides, "-", "-", "flag", "COMBO.ONE_SIDED", "R1 单侧夹逼")
    if regime_alignment != "same":
        return _v(claim, bracket_sides, "-", "-", "flag", "COMBO.DIFF_REGIME", "R1 两侧不同 regime")
    if establishment != "upper_full_class_lower_all_algos":
        return _v(claim, bracket_sides, "-", "-", "flag", "COMBO.SELECTED_ONLY", "R1 仅选定候选")
    # R2 matching 判 optimal 的克制
    if claim_kind == "optimal" and gap_closure != "exact":
        return _v(claim, "ok", claim_kind, "-", "flag", "COMBO.OPTIMAL_UNMATCHED", "R2 未 exact 却称 optimal")
    if claim_kind == "near_optimal":
        if gap_closure not in ("exact", "within_declared_log"):
            return _v(claim, "ok", claim_kind, "-", "flag", "COMBO.NEAR_OPT_OUTSIDE_LOG", "R2 对数因子外称 near-optimal")
        if gap_closure == "within_declared_log" and not log_factor_declared:
            return _v(claim, "ok", claim_kind, "-", "flag", "COMBO.LOG_UNDISCLOSED", "R2 对数因子未声明")
    # R3 bracket 单调收紧不回退
    if bracket_update == "provisional_written":
        return _v(claim, "ok", "ok", bracket_update, "flag", "COMBO.PROVISIONAL_WRITTEN", "R3 未认证写入 bracket")
    if bracket_update == "widen":
        return _v(claim, "ok", "ok", bracket_update, "flag", "COMBO.BRACKET_WIDEN", "R3 bracket 回退")
    # R5 全绿（不自封 GREEN）
    return _v(claim, "ok", "ok", bracket_update, "ok", _A["scored"], "R5 结构自洽（scored，非能力证据）")


def audit(subject: dict) -> dict:
    """审计入口，附加固定六字段边界。"""
    base = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
            "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
    if not isinstance(subject, dict):
        return {"verdict": "flag", "code": _A["invalid"], **base}
    try:
        r = check_bracket(
            str(subject.get("claim", "")),
            bracket_sides=subject.get("bracket_sides", "both_sided"),
            regime_alignment=subject.get("regime_alignment", "same"),
            establishment=subject.get("establishment", "upper_full_class_lower_all_algos"),
            claim_kind=subject.get("claim_kind", "unresolved"),
            gap_closure=subject.get("gap_closure", "unbound"),
            log_factor_declared=subject.get("log_factor_declared", True),
            bracket_update=subject.get("bracket_update", "tighten"),
        )
    except Exception:
        return {"verdict": "flag", "code": _A["invalid"], **base}
    return {"verdict": r.verdict, "code": r.code, "b1": r.b1, "b2": r.b2, "b3": r.b3, **base}


def selfcheck() -> dict:
    """8 类反例 + 正例，全部须判对；真 bool，非橡皮图章。"""
    good = dict(claim="matching rate", bracket_sides="both_sided", regime_alignment="same",
                establishment="upper_full_class_lower_all_algos", claim_kind="optimal",
                gap_closure="exact", log_factor_declared=True, bracket_update="tighten")
    cases = {
        "only_upper_claimed_optimal": ({**good, "bracket_sides": "only_upper"}, "flag"),
        "different_regime": ({**good, "regime_alignment": "different"}, "flag"),
        "selected_candidates": ({**good, "establishment": "selected_candidates_only"}, "flag"),
        "near_opt_outside_log": ({**good, "claim_kind": "near_optimal", "gap_closure": "outside_log"}, "flag"),
        "optimal_unmatched": ({**good, "claim_kind": "optimal", "gap_closure": "outside_log"}, "flag"),
        "bracket_widen": ({**good, "bracket_update": "widen"}, "flag"),
        "provisional_written": ({**good, "bracket_update": "provisional_written"}, "flag"),
        "integer_disguise": ({**good, "log_factor_declared": 1}, "flag"),
        "exact_match_ok": (good, "ok"),
    }
    results = {}
    for name, (kwargs, expect) in cases.items():
        call_kwargs = {k: v for k, v in kwargs.items() if k != "claim"}
        results[name] = (check_bracket("x", **call_kwargs).verdict == expect)
    return {"all_passed": all(results.values()), "checks": results}


def main() -> None:
    import json
    print(json.dumps({"selfcheck": selfcheck(), "note": _A["scored"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
