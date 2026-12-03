"""评估严谨性只读体检探针（不进判定、不注册 _LAZY、不读 key、不发网络、不写外部）。

来源：Kaggle RSNA Knee Abnormality Detection 2026 前五名 write-up（S1 一手官方赛事帖），
按 §4S290 阅读规则 RD-2 代码化。只固化"能代码化且不越界"的评估层纪律：

- 2nd place (MURAD) §3 原文：「A score there moves by about ±0.02 by chance, so we
  tuned on 24 and kept 34 to check each frozen version; later rules, such as the
  PF OA floor, used all 58, so those gains are clues, not proof.」
  → check_eval_set_reuse：评估集既被用来调参、又被当作 proof、且没有冻结 holdout
  = CLUE_NOT_PROOF (GAP)；24 tune / 34 frozen 的正确做法放行。
  → check_delta_vs_noise：小样本上观测增益落在噪声带内却声称 gain
  = DELTA_BELOW_NOISE_FLOOR (GAP)。
- 5th place (RB & Matheus & Tucker & Tony) §8 原文：「When a study's site was also
  in training, the same model scored 0.019 higher local AUC against the report
  labels, but not higher on the 58 expert-labelled studies.」
  → check_proxy_authority_divergence：代理指标涨、权威指标没涨，却把代理增益外推
  为权威增益 = PROXY_AUTHORITY_DIVERGENCE (GAP)。

本仓映射（RD-1 对照，见 KAGGLE_RSNA_TOP5_DEEP_READ_20261202.md）：
- 「clues, not proof」↔ 判定三值 GAP_INCONCLUSIVE / consumed=False /
  is_gate_verdict=False（证据不足只报 GAP，不下 gate verdict）。
- 「±0.02 噪声带」↔ §4S277 统一 flip 重跑、六项 delta 全 0 的噪声对照。
- 「代理涨权威不涨」↔ §4S271 GT 错位（报告标签≠专家标签）、§4S278 口径替换。
- 不重复造轮子：5th place「because both changed, we cannot attribute the gain to
  labels alone」（捆绑变更不归因）本仓 rsi_claim_audit_honesty 的 matched-budget
  gain isolation 已覆盖，本模块不重复；声明超范围外推在 claim_rigor_probe
  check_scope_extrapolation，本模块只查"指标类型错配"这一不同维度。

纪律：
- 纯确定性：不 import 神经网络、不发网络、不读 key、不写外部文件。
- 只体检并如实报 GAP，不改被检对象、不下判定结论、不解锁 GATED。
  GAP 是测量事实不是 gate verdict；consumed=False/is_gate_verdict=False。
- flag 用 SCORED 语义不自封 GREEN；边界四值固定；字面串 erp_.INVALID_INPUT。
- 可证伪：selfcheck 校验"探针能否检出注入的反例"，不是"数据是否干净"。
- 入参必须是真 bool / 真数值 / 受控格式，字符串 "yes"/"0.02" 不算真值
  （承 §4S289 控制信号不可伪造 / claim_rigor_probe 同款防护）。
"""
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_A = {
    "invalid": "erp_.INVALID_INPUT",
    "clean": "EVALUATION_RIGOR_CLEAN",
    "gap": "EVALUATION_RIGOR_GAP_DETECTED",
    "flag": "EVALUATION_RIGOR_FLAG",
    "selfcheck_ok": "EVALUATION_RIGOR_PROBE_SCORED",
    "selfcheck_gap": "EVALUATION_RIGOR_PROBE_GAP",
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


def _invalid(subject: str, why: str = "") -> dict:
    one = "erp_.INVALID_INPUT:入参不符(需真bool/真数值,字面串不算真值),不体检。"
    if why:
        one += " " + why
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": one, **_boundary_fields()}


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def _is_real(v) -> bool:
    """真数值：float/int 且有限、非负；bool 是 int 子类须排除，字符串不算。"""
    if isinstance(v, bool) or not isinstance(v, (int, float)):
        return False
    return v == v and v not in (float("inf"), float("-inf")) and v >= 0


def check_eval_set_reuse(subject: str, tuned_on_eval_set: bool,
                         has_frozen_holdout: bool, claimed_as_proof: bool) -> dict:
    """2nd place §3：小样本上反复用同一批数据调参后,其分数只能作 clue 不能作 proof。
    既用评估集调参、又声称 proof、又无冻结 holdout = CLUE_NOT_PROOF (GAP)。
    有冻结 holdout（如 24 tune / 34 frozen）则不判 GAP——那是正确做法。
    """
    if (not isinstance(subject, str) or not _is_bool(tuned_on_eval_set)
            or not _is_bool(has_frozen_holdout) or not _is_bool(claimed_as_proof)):
        return _invalid(subject)
    gap = tuned_on_eval_set and claimed_as_proof and not has_frozen_holdout
    code = _A["gap"] if gap else _A["clean"]
    detail = "CLUE_NOT_PROOF" if gap else "EVAL_SET_SEPARATED"
    return {
        "subject": subject, "code": code, "ok": True,
        "erp_dimension": "eval_set_reuse", "erp_tuned_on_eval_set": tuned_on_eval_set,
        "erp_has_frozen_holdout": has_frozen_holdout,
        "erp_claimed_as_proof": claimed_as_proof, "erp_detail": detail,
        "erp_gap": gap,
        "one_page": "评估集复用=%s(冻结holdout=%s/声称proof=%s): %s%s"
                    % (tuned_on_eval_set, has_frozen_holdout, claimed_as_proof, detail,
                       "——调参集不能当 proof,只能作 clue" if gap else ""),
        **_boundary_fields(),
    }


def check_delta_vs_noise(subject: str, sample_size: int, observed_delta: float,
                         noise_floor: float, claimed_gain: bool) -> dict:
    """2nd place §3：58 例上分数随机波动约 ±0.02；增益落在噪声带内不可声称 gain。
    claimed_gain 且 observed_delta < noise_floor = DELTA_BELOW_NOISE_FLOOR (GAP)。
    不声称 gain 或增益超噪声带均放行。
    """
    if (not isinstance(subject, str) or not isinstance(sample_size, int)
            or isinstance(sample_size, bool) or sample_size <= 0
            or not _is_real(observed_delta) or not _is_real(noise_floor)
            or noise_floor <= 0 or not _is_bool(claimed_gain)):
        return _invalid(subject)
    gap = claimed_gain and observed_delta < noise_floor
    code = _A["gap"] if gap else _A["clean"]
    detail = "DELTA_BELOW_NOISE_FLOOR" if gap else "DELTA_ABOVE_NOISE_FLOOR"
    return {
        "subject": subject, "code": code, "ok": True,
        "erp_dimension": "delta_vs_noise", "erp_sample_size": sample_size,
        "erp_observed_delta": observed_delta, "erp_noise_floor": noise_floor,
        "erp_claimed_gain": claimed_gain, "erp_detail": detail, "erp_gap": gap,
        "one_page": "样本=%d 增益=%.6g 噪声带=%.6g 声称gain=%s: %s%s"
                    % (sample_size, observed_delta, noise_floor, claimed_gain, detail,
                       "——增益落在噪声内,证据不足(GAP_INCONCLUSIVE)" if gap else ""),
        **_boundary_fields(),
    }


def check_proxy_authority_divergence(subject: str, proxy_gain: bool,
                                     authority_gain: bool,
                                     extrapolated_to_authority: bool) -> dict:
    """5th place §8：site 出现在训练里,report-label 代理 AUC +0.019,
    但 58 例专家标签上没涨。代理涨、权威没涨却外推 = PROXY_AUTHORITY_DIVERGENCE (GAP)。
    权威也涨（一致）或没外推（只报代理事实）均放行。
    """
    if (not isinstance(subject, str) or not _is_bool(proxy_gain)
            or not _is_bool(authority_gain) or not _is_bool(extrapolated_to_authority)):
        return _invalid(subject)
    gap = proxy_gain and not authority_gain and extrapolated_to_authority
    code = _A["gap"] if gap else _A["clean"]
    detail = "PROXY_AUTHORITY_DIVERGENCE" if gap else "AUTHORITY_ALIGNED"
    return {
        "subject": subject, "code": code, "ok": True,
        "erp_dimension": "proxy_authority", "erp_proxy_gain": proxy_gain,
        "erp_authority_gain": authority_gain,
        "erp_extrapolated": extrapolated_to_authority, "erp_detail": detail,
        "erp_gap": gap,
        "one_page": "代理涨=%s 权威涨=%s 外推=%s: %s%s"
                    % (proxy_gain, authority_gain, extrapolated_to_authority, detail,
                       "——代理增益不能外推为权威增益" if gap else ""),
        **_boundary_fields(),
    }


def audit(eval_claim: dict) -> dict:
    """对一条评估声明做三维严谨性体检。eval_claim 为结构化 dict：
      subject, tuned_on_eval_set, has_frozen_holdout, claimed_as_proof,
      sample_size, observed_delta, noise_floor, claimed_gain,
      proxy_gain, authority_gain, extrapolated_to_authority
    任一字段非法 -> INVALID_INPUT；否则逐维体检并汇总 GAP。
    不进判定、不下结论、不改被检声明。
    """
    if not isinstance(eval_claim, dict):
        return _invalid("<eval_claim>")
    s = eval_claim.get("subject")
    checks = [
        check_eval_set_reuse(s, eval_claim.get("tuned_on_eval_set"),
                             eval_claim.get("has_frozen_holdout"), eval_claim.get("claimed_as_proof")),
        check_delta_vs_noise(s, eval_claim.get("sample_size"), eval_claim.get("observed_delta"),
                             eval_claim.get("noise_floor"), eval_claim.get("claimed_gain")),
        check_proxy_authority_divergence(s, eval_claim.get("proxy_gain"),
                                         eval_claim.get("authority_gain"), eval_claim.get("extrapolated_to_authority")),
    ]
    invalid = [c for c in checks if c["code"] == _A["invalid"]]
    if invalid:
        return _invalid(s if isinstance(s, str) else "<eval_claim>",
                        "字段非法:%d项" % len(invalid))
    gaps = [c["erp_detail"] for c in checks if c.get("erp_gap")]
    overall = _A["gap"] if gaps else _A["clean"]
    return {
        "subject": s, "code": overall, "ok": True,
        "erp_dimensions": checks, "erp_gaps": gaps,
        "one_page": "评估严谨性=%s(GAP %d 项:%s)"
                    % (overall, len(gaps), ",".join(gaps) or "无"),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """可证伪自检：验证探针能否检出三类注入反例 + 字面串/数值串伪装 + 干净放行。
    不是验证"数据是否干净"——那是 audit 的事。flag=SCORED 不自封 GREEN。
    """
    base = dict(subject="sc", tuned_on_eval_set=False, has_frozen_holdout=True,
                claimed_as_proof=False, sample_size=58, observed_delta=0.005,
                noise_floor=0.02, claimed_gain=False,
                proxy_gain=False, authority_gain=False, extrapolated_to_authority=False)
    clean = audit(base)
    cases = {
        "clean_pass": clean["code"] == _A["clean"],
        "clue_not_proof": audit(dict(base, tuned_on_eval_set=True,
                                     has_frozen_holdout=False, claimed_as_proof=True))["erp_gaps"] == ["CLUE_NOT_PROOF"],
        "frozen_holdout_clean": audit(dict(base, tuned_on_eval_set=True,
                                           has_frozen_holdout=True, claimed_as_proof=True))["code"] == _A["clean"],
        "delta_below_noise": audit(dict(base, observed_delta=0.005,
                                        noise_floor=0.02, claimed_gain=True))["erp_gaps"] == ["DELTA_BELOW_NOISE_FLOOR"],
        "delta_above_noise_clean": audit(dict(base, observed_delta=0.05,
                                              noise_floor=0.02, claimed_gain=True))["code"] == _A["clean"],
        "proxy_authority_divergence": audit(dict(base, proxy_gain=True,
                                                 authority_gain=False, extrapolated_to_authority=True))["erp_gaps"] == ["PROXY_AUTHORITY_DIVERGENCE"],
        "authority_aligned_clean": audit(dict(base, proxy_gain=True,
                                              authority_gain=True, extrapolated_to_authority=True))["code"] == _A["clean"],
        "proxy_reported_no_extrap_clean": audit(dict(base, proxy_gain=True,
                                                     authority_gain=False, extrapolated_to_authority=False))["code"] == _A["clean"],
        "literal_bool_string_rejected": audit(dict(base, claimed_gain="yes"))["code"] == _A["invalid"],
        "numeric_string_rejected": audit(dict(base, noise_floor="0.02"))["code"] == _A["invalid"],
        "bad_sample_size_rejected": audit(dict(base, sample_size=0))["code"] == _A["invalid"],
        "boundary_fixed": all(clean[k] == v for k, v in _boundary_fields().items()),
    }
    passed = sum(1 for v in cases.values() if v)
    total = len(cases)
    ok = passed == total
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "passed": passed, "total": total,
        "cases": cases,
        "one_page": "评估严谨性探针自检 %d/%d%s" % (passed, total, "全过" if ok else "有失败"),
        **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
