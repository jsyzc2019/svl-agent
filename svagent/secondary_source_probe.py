"""二手转述保真度只读体检探针（不进判定、不注册 _LAZY、不读 key、不发网络、不写外部）。

来源：微信文章《连中 CVPR/ICML/NeurIPS'26…模型合并三重门》（极市平台转载自
"我爱计算机视觉"/52CV，2026-12-02）的"找原文精研"产物。该文为 S2 二手解读，
点名三篇一手工作，本次逐一核到一手原文并按 §4S290 RD-1..RD-5 精研：

- CASS（NeurIPS 2026, arXiv:2609.34184）一手正文写 "task-relevant components are
  sparse and partially disjoint"、Fig.3 分析写 "largely disjoint"，且附录强调
  "not a proof of strict mutual exclusivity"；二手稿把 "部分/大体不重叠" 讲成
  绝对分离 → 声明强度超过证据 = STRENGTH_EXAGGERATED。
- EvoGM（ICML 2026, arXiv:2605.29295）一手正文披露 600 epochs 比 200-400 掉
  0.0035、"likely due to the generator over-fitting on specific historical search
  trajectories"；二手稿只讲收益略去该过拟合限定 → OMISSION_OF_LIMITATION。
- DuetMerging（CVPR 2026, CVF Open Access pp.41954-41963）一手正文写
  "This residual is not merely noise; it is a repository of non-global information
  that is often highly task-specific"；把残差当纯噪声丢掉 = RESIDUAL_MISCLASSIFIED。
- 二手稿表格数字（82.4 / 0.380 / 99.2% 等）均为转述，无一手锚不得采信
  = SECONDARY_NUMBER_UNANCHORED。

本仓映射（RD-1 对照，见 SECONDARY_SOURCE_DEEP_READ_20261202.md）：
- 与 claim_rigor_probe 互补：那条管"声明范围超出已验证 scope"（空间维度），
  本模块管"转述强度超过一手证据 / 限定被删 / 数字无锚"（证据保真维度），
  是两个不同维度，不重复。
- 与 §4S271 GT 错位、§4S278 口径替换同源：都是"声称与证据不对齐"。
- 与 evaluation_rigor_probe 互补：那条管"评估集复用/代理权威分歧"，本模块管
  "二手转述是否忠实于 S1 一手"。

纪律：纯确定性，不 import 神经网络、不发网络、不读 key、不写外部。
- 只体检并如实报 GAP，不改被检对象、不下判定、不解锁 GATED。
- 四值固定；flag=SCORED 不自封 GREEN；字面串 ssp_.INVALID_INPUT。
- 可证伪：selfcheck 验"能否检出注入的四类失真反例"，不是验"转述是否干净"。
- 入参须真 bool / 受控枚举，字符串 "yes"/"true" 不算真值（承 §4S289）。
"""
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_A = {
    "invalid": "ssp_.INVALID_INPUT",
    "clean": "SECONDARY_SOURCE_CLEAN",
    "gap": "SECONDARY_SOURCE_GAP_DETECTED",
    "flag": "SECONDARY_SOURCE_FLAG",
    "selfcheck_ok": "SECONDARY_SOURCE_PROBE_SCORED",
    "selfcheck_gap": "SECONDARY_SOURCE_PROBE_GAP",
}

# 受控枚举
_STRENGTH = {"qualified", "absolute"}       # 转述强度：限定 vs 绝对
_EVIDENCE = {"partial", "strict"}            # 一手证据强度：部分/大体 vs 严格
_RESIDUAL = {"noise", "information"}         # 残差定性
_ANCHOR = {"primary_anchored", "secondary_only"}  # 数字是否有一手锚


def _boundary_fields() -> dict:
    return {
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
    }


def _invalid(subject: str, why: str = "") -> dict:
    one = "ssp_.INVALID_INPUT:入参不符(需真bool/受控枚举,字面串不算真值),不体检。"
    if why:
        one += " " + why
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": one, **_boundary_fields()}


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def check_strength_exaggerated(subject: str, claim_strength: str,
                               evidence_strength: str) -> dict:
    """CASS 型：一手 "partially/largely disjoint"，二手写成绝对分离。
    claim=absolute 但 evidence=partial → STRENGTH_EXAGGERATED (GAP)。
    一手严格且二手也绝对 → 放行；二手带限定 → 放行。
    """
    if (not isinstance(subject, str) or claim_strength not in _STRENGTH
            or evidence_strength not in _EVIDENCE):
        return _invalid(subject)
    gap = claim_strength == "absolute" and evidence_strength == "partial"
    code = _A["gap"] if gap else _A["clean"]
    detail = "STRENGTH_EXAGGERATED" if gap else "STRENGTH_BOUNDED"
    return {
        "subject": subject, "code": code, "ok": True,
        "ssp_dimension": "strength", "ssp_claim_strength": claim_strength,
        "ssp_evidence_strength": evidence_strength, "ssp_detail": detail,
        "ssp_gap": gap,
        "one_page": "转述强度=%s/一手证据=%s: %s%s"
                    % (claim_strength, evidence_strength, detail,
                       "——二手绝对化了一手的部分/大体结论" if gap else ""),
        **_boundary_fields(),
    }


def check_omission_of_limitation(subject: str, has_limitation_in_primary: bool,
                                 limitation_conveyed: bool) -> dict:
    """EvoGM 型：一手披露过拟合限定（600 epochs 掉 0.0035），二手只讲收益。
    一手有限定、二手未传达 → OMISSION_OF_LIMITATION (GAP)。
    一手无该限定，或二手已传达 → 放行。
    """
    if (not isinstance(subject, str) or not _is_bool(has_limitation_in_primary)
            or not _is_bool(limitation_conveyed)):
        return _invalid(subject)
    gap = has_limitation_in_primary and not limitation_conveyed
    code = _A["gap"] if gap else _A["clean"]
    detail = "OMISSION_OF_LIMITATION" if gap else "LIMITATION_CONVEYED"
    return {
        "subject": subject, "code": code, "ok": True,
        "ssp_dimension": "omission", "ssp_has_limitation": has_limitation_in_primary,
        "ssp_limitation_conveyed": limitation_conveyed, "ssp_detail": detail,
        "ssp_gap": gap,
        "one_page": "一手有限定=%s/二手已传达=%s: %s%s"
                    % (has_limitation_in_primary, limitation_conveyed, detail,
                       "——一手限定被二手删去" if gap else ""),
        **_boundary_fields(),
    }


def check_residual_not_noise(subject: str, residual_treated_as: str) -> dict:
    """DuetMerging 型：一手明确 residual 不是纯噪声而是任务专属信息。
    把残差定性为 noise（纯噪声丢弃）→ RESIDUAL_MISCLASSIFIED (GAP)。
    定性为 information → 放行。
    """
    if not isinstance(subject, str) or residual_treated_as not in _RESIDUAL:
        return _invalid(subject)
    gap = residual_treated_as == "noise"
    code = _A["gap"] if gap else _A["clean"]
    detail = "RESIDUAL_MISCLASSIFIED" if gap else "RESIDUAL_AS_INFORMATION"
    return {
        "subject": subject, "code": code, "ok": True,
        "ssp_dimension": "residual", "ssp_treated_as": residual_treated_as,
        "ssp_detail": detail, "ssp_gap": gap,
        "one_page": "残差定性=%s: %s%s"
                    % (residual_treated_as, detail,
                       "——一手明确残差非纯噪声,丢弃会失任务专属知识" if gap else ""),
        **_boundary_fields(),
    }


def check_secondary_number_unanchored(subject: str, anchor: str) -> dict:
    """二手稿表格数字（如 82.4 / 0.380 / 99.2%）须有一手锚才采信。
    anchor=secondary_only（无一手来源）→ SECONDARY_NUMBER_UNANCHORED (GAP)。
    primary_anchored → 放行。
    """
    if not isinstance(subject, str) or anchor not in _ANCHOR:
        return _invalid(subject)
    gap = anchor == "secondary_only"
    code = _A["gap"] if gap else _A["clean"]
    detail = "SECONDARY_NUMBER_UNANCHORED" if gap else "NUMBER_PRIMARY_ANCHORED"
    return {
        "subject": subject, "code": code, "ok": True,
        "ssp_dimension": "number_anchor", "ssp_anchor": anchor,
        "ssp_detail": detail, "ssp_gap": gap,
        "one_page": "数字来源=%s: %s%s"
                    % (anchor, detail,
                       "——二手转述数字无一手锚,不采信" if gap else ""),
        **_boundary_fields(),
    }


def audit(claim: dict) -> dict:
    """对一条二手转述声明做四维保真度体检。claim 为结构化 dict：
      subject, claim_strength, evidence_strength,
      has_limitation_in_primary, limitation_conveyed,
      residual_treated_as, number_anchor
    任一字段非法 -> INVALID_INPUT；否则逐维体检并汇总 GAP。
    不进判定、不下结论、不改被检声明。
    """
    if not isinstance(claim, dict):
        return _invalid("<claim>")
    s = claim.get("subject")
    checks = [
        check_strength_exaggerated(s, claim.get("claim_strength"), claim.get("evidence_strength")),
        check_omission_of_limitation(s, claim.get("has_limitation_in_primary"), claim.get("limitation_conveyed")),
        check_residual_not_noise(s, claim.get("residual_treated_as")),
        check_secondary_number_unanchored(s, claim.get("number_anchor")),
    ]
    invalid = [c for c in checks if c["code"] == _A["invalid"]]
    if invalid:
        return _invalid(s if isinstance(s, str) else "<claim>",
                        "字段非法:%d项" % len(invalid))
    gaps = [c["ssp_detail"] for c in checks if c.get("ssp_gap")]
    overall = _A["gap"] if gaps else _A["clean"]
    return {
        "subject": s, "code": overall, "ok": True,
        "ssp_dimensions": checks, "ssp_gaps": gaps,
        "one_page": "二手转述保真度=%s(GAP %d 项:%s)"
                    % (overall, len(gaps), ",".join(gaps) or "无"),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """可证伪自检：验证探针能否检出四类注入失真 + 字面串伪装 + 干净放行。
    flag=SCORED 不自封 GREEN。
    """
    base = dict(subject="sc", claim_strength="qualified", evidence_strength="partial",
                has_limitation_in_primary=True, limitation_conveyed=True,
                residual_treated_as="information", number_anchor="primary_anchored")
    clean = audit(base)
    cases = {
        "clean_pass": clean["code"] == _A["clean"],
        "strength_exaggerated": audit(dict(base, claim_strength="absolute"))["ssp_gaps"] == ["STRENGTH_EXAGGERATED"],
        "limitation_omitted": audit(dict(base, limitation_conveyed=False))["ssp_gaps"] == ["OMISSION_OF_LIMITATION"],
        "residual_misclassified": audit(dict(base, residual_treated_as="noise"))["ssp_gaps"] == ["RESIDUAL_MISCLASSIFIED"],
        "number_unanchored": audit(dict(base, number_anchor="secondary_only"))["ssp_gaps"] == ["SECONDARY_NUMBER_UNANCHORED"],
        "absolute_with_strict_evidence_clean": audit(dict(base, claim_strength="absolute", evidence_strength="strict"))["code"] == _A["clean"],
        "no_limitation_nothing_to_convey_clean": audit(dict(base, has_limitation_in_primary=False, limitation_conveyed=False))["code"] == _A["clean"],
        "literal_bool_string_rejected": audit(dict(base, limitation_conveyed="yes"))["code"] == _A["invalid"],
        "bad_enum_rejected": audit(dict(base, claim_strength="very_absolute"))["code"] == _A["invalid"],
        "four_gaps_collected": len(audit(dict(base, claim_strength="absolute", limitation_conveyed=False,
                                              residual_treated_as="noise", number_anchor="secondary_only"))["ssp_gaps"]) == 4,
        "boundary_fixed": all(clean[k] == v for k, v in _boundary_fields().items()),
    }
    passed = sum(1 for v in cases.values() if v)
    total = len(cases)
    ok = passed == total
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "passed": passed, "total": total,
        "cases": cases,
        "one_page": "二手转述保真度探针自检 %d/%d%s" % (passed, total, "全过" if ok else "有失败"),
        **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
