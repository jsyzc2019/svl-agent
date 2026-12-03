"""噪声监督与评估信号隔离只读体检探针（不进判定、不注册 _LAZY、不读 key、不发网络、不写外部）。

来源（2026-12-02 研究借鉴；一手=QinLab-WFU/DUaH GitHub 官方源码，AAAI 2027 论文
《Deep Uncertainty-aware Hashing via Adaptive Supervision for Image Retrieval with
Noisy Labels》实现）：
- network.py：ResNet50Mod 同时输出语义嵌入 x_semantic 与不确定性 x_uncertainty
  （双线性头），uncertainty 头给出 per-bit 方差信号。
- loss.py ProxyAnchorMod/ProxyNCAMod：
    cos = 1 - (1 - cos_ori) * exp(-(D_var + 4) / (5 * D_mu))
  方差 D_var 越大，指数项越小，距离越被压缩 → 高不确定样本的监督被降权
  （uncertainty-aware adaptive supervision，不确定度参与损失而非只作展示）。
- train.py train_epoch：训练用 batch_labels = noisy_labels[indices]（噪声标签），
  但训练内 mAP 监控用 calc_map_eval(m_ori.sign(), clean_labels)（干净标签）——
  训练循环内部的监控信号使用了训练过程不可见的 GT（clean labels），
  这是"评估信号来源 vs 训练信号来源"的分离问题；本模块对此体检。
- train.py / _utils.py：每个网格点 seed_everything(seed) + config.json 落盘全部参数；
  validate_smart 用独立 GPU + deepcopy 模型 + 独立线程做验证（评估者与被评对象物理隔离）。

本仓映射（RD-1 对照，见 DUAH_DEEP_READ_20261202.md）：
- 训练内监控 GT 泄漏 ↔ 本仓 backtest_integrity(回测污染)/benchleaking_honesty(benchmark
  分数污染)/invariant_probe.check_feedback_source_separation(反馈源分离) 均不覆盖
  "训练循环内部监控信号用了训练不可见 GT"这一具体维度 → 真缺项，代码化。
- 不确定性降权监督 ↔ 本仓 claim_rigor_probe 管"过自信无校准"(声明层)，无"样本级不确定
  度应降权"体检 → 真缺项，代码化。
- config 落盘 + 每网格点重置 seed + 评估者 deepcopy 隔离 ↔ 本仓版本元组/评估隔离纪律
  已有对应(invariant_probe.version_tuple 等)，RD-3 沉淀不重复。

纪律：
- 纯确定性：不 import 神经网络、不发网络、不读 key、不写外部文件。
- 只体检并如实报 GAP，不改被检对象、不下判定结论、不解锁 GATED、不自封 L5。
  GAP 是测量事实不是 gate verdict；consumed=False/is_gate_verdict=False。
- flag 用 SCORED 语义不自封 GREEN；边界四值固定；字面串 nsp_.INVALID_INPUT。
- 可证伪：selfcheck 校验"探针能否检出注入的反例"，不是"声明是否干净"。
- 入参必须是真 bool / 受控枚举，字符串 "yes"/"no" 不算真值。
"""
import os

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

_A = {
    "invalid": "nsp_.INVALID_INPUT",
    "clean": "NOISY_SUPERVISION_CLEAN",
    "gap": "NOISY_SUPERVISION_GAP_DETECTED",
    "flag": "NOISY_SUPERVISION_FLAG",
    "selfcheck_ok": "NOISY_SUPERVISION_PROBE_SCORED",
    "selfcheck_gap": "NOISY_SUPERVISION_PROBE_GAP",
}

_SIGNAL_SOURCE = {"train_visible_noisy", "train_invisible_clean", "declared_none"}
_UNC_WEIGHT = {"downweighted", "ignored", "declared_none"}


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
    one = "nsp_.INVALID_INPUT:入参不符(需真bool/受控枚举,字面串不算真值),不体检。"
    if why:
        one += " " + why
    return {"subject": subject, "code": _A["invalid"], "ok": False,
            "one_page": one, **_boundary_fields()}


def _is_bool(v) -> bool:
    return isinstance(v, bool)


def check_in_loop_monitor_signal_leak(subject: str, train_signal_source: str,
                                      monitor_signal_source: str,
                                      monitor_uses_invisible_gt: bool) -> dict:
    """DUaH train.py：训练用 noisy labels，训练内 mAP 却用 clean labels。
    "训练循环内部监控信号用了训练不可见的 GT"且被用作早停/选择 → GAP。
    注意：本探针不判 paper 的做法对错，只体检"是否声明/隔离"——声明了即为边界清楚。
    """
    if (not isinstance(subject, str) or train_signal_source not in _SIGNAL_SOURCE
            or monitor_signal_source not in _SIGNAL_SOURCE
            or not _is_bool(monitor_uses_invisible_gt)):
        return _invalid(subject)
    leak = (monitor_uses_invisible_gt and train_signal_source == "train_visible_noisy"
            and monitor_signal_source == "train_invisible_clean")
    code = _A["gap"] if leak else _A["clean"]
    detail = "IN_LOOP_GT_LEAK" if leak else "MONITOR_SIGNAL_BOUNDED"
    return {
        "subject": subject, "code": code, "ok": True,
        "nsp_dimension": "in_loop_monitor_signal",
        "nsp_train_signal": train_signal_source,
        "nsp_monitor_signal": monitor_signal_source,
        "nsp_uses_invisible_gt": monitor_uses_invisible_gt,
        "nsp_detail": detail, "nsp_gap": leak,
        "one_page": "训练信号=%s/监控信号=%s(用不可见GT=%s): %s%s"
                    % (train_signal_source, monitor_signal_source, monitor_uses_invisible_gt,
                       detail, "——训练内监控用了训练不可见的GT且与训练信号不同源,未声明即泄漏" if leak else ""),
        **_boundary_fields(),
    }


def check_uncertainty_adaptive_supervision(subject: str, uncertainty_modelled: bool,
                                           uncertainty_weight: str) -> dict:
    """DUaH loss.py：不确定性（方差）参与损失并对高不确定样本降权。
    若声称"不确定性感知/噪声标签鲁棒"，但不确定度未建模或未进入监督权重 → GAP。
    """
    if (not isinstance(subject, str) or not _is_bool(uncertainty_modelled)
            or uncertainty_weight not in _UNC_WEIGHT):
        return _invalid(subject)
    gap = uncertainty_modelled and uncertainty_weight == "ignored"
    code = _A["gap"] if gap else _A["clean"]
    detail = "UNCERTAINTY_NOT_WEIGHTED" if gap else "UNCERTAINTY_BOUNDED"
    return {
        "subject": subject, "code": code, "ok": True,
        "nsp_dimension": "uncertainty_adaptive_supervision",
        "nsp_uncertainty_modelled": uncertainty_modelled,
        "nsp_uncertainty_weight": uncertainty_weight,
        "nsp_detail": detail, "nsp_gap": gap,
        "one_page": "不确定度已建模=%s/进入监督权重=%s: %s%s"
                    % (uncertainty_modelled, uncertainty_weight, detail,
                       "——声称不确定性感知却未让不确定度参与监督" if gap else ""),
        **_boundary_fields(),
    }


def check_reproducibility_isolation(subject: str, config_persisted: bool,
                                    seed_reset_per_run: bool,
                                    evaluator_decoupled: bool) -> dict:
    """DUaH 的可复现纪律：config.json 落盘、每网格点 seed_everything、评估者 deepcopy
    到独立 GPU 独立线程。三项任一缺失 → GAP（复现边界不清）。
    """
    vals = (config_persisted, seed_reset_per_run, evaluator_decoupled)
    if not isinstance(subject, str) or not all(_is_bool(v) for v in vals):
        return _invalid(subject)
    gap = not (config_persisted and seed_reset_per_run and evaluator_decoupled)
    code = _A["gap"] if gap else _A["clean"]
    detail = "REPRO_ISOLATION_INCOMPLETE" if gap else "REPRO_ISOLATION_OK"
    missing = [n for n, v in zip(("config_persisted", "seed_reset_per_run", "evaluator_decoupled"), vals) if not v]
    return {
        "subject": subject, "code": code, "ok": True,
        "nsp_dimension": "reproducibility_isolation",
        "nsp_config_persisted": config_persisted,
        "nsp_seed_reset_per_run": seed_reset_per_run,
        "nsp_evaluator_decoupled": evaluator_decoupled,
        "nsp_missing": missing,
        "nsp_detail": detail, "nsp_gap": gap,
        "one_page": "可复现隔离(config落盘=%s/每轮重置seed=%s/评估者解耦=%s): %s%s"
                    % (config_persisted, seed_reset_per_run, evaluator_decoupled, detail,
                       "——缺:" + ",".join(missing) if gap else ""),
        **_boundary_fields(),
    }


def audit(claim: dict) -> dict:
    """对一条"噪声标签鲁棒哈希/监督"声明做三维体检。claim 为结构化 dict：
      subject, train_signal_source, monitor_signal_source, monitor_uses_invisible_gt,
      uncertainty_modelled, uncertainty_weight,
      config_persisted, seed_reset_per_run, evaluator_decoupled
    任一字段非法 -> INVALID_INPUT；否则逐体检并汇总 GAP。
    不进判定、不下结论、不改被检声明、不自封 L5。
    """
    if not isinstance(claim, dict):
        return _invalid("<claim>")
    s = claim.get("subject")
    checks = [
        check_in_loop_monitor_signal_leak(s, claim.get("train_signal_source"),
                                          claim.get("monitor_signal_source"),
                                          claim.get("monitor_uses_invisible_gt")),
        check_uncertainty_adaptive_supervision(s, claim.get("uncertainty_modelled"),
                                               claim.get("uncertainty_weight")),
        check_reproducibility_isolation(s, claim.get("config_persisted"),
                                        claim.get("seed_reset_per_run"),
                                        claim.get("evaluator_decoupled")),
    ]
    invalid = [c for c in checks if c["code"] == _A["invalid"]]
    if invalid:
        return _invalid(s if isinstance(s, str) else "<claim>", "字段非法:%d项" % len(invalid))
    gaps = [c["nsp_detail"] for c in checks if c.get("nsp_gap")]
    overall = _A["gap"] if gaps else _A["clean"]
    return {
        "subject": s, "code": overall, "ok": True,
        "nsp_dimensions": checks, "nsp_gaps": gaps,
        "one_page": "噪声监督声明体检=%s(GAP %d 项:%s)"
                    % (overall, len(gaps), ",".join(gaps) or "无"),
        **_boundary_fields(),
    }


def selfcheck() -> dict:
    """可证伪自检：验证探针能否检出三类注入反例 + 字面串伪装 + 干净声明放行。
    不是验证"声明是否干净"——那是 audit 的事。flag=SCORED 不自封 GREEN。
    """
    base = dict(subject="sc", train_signal_source="train_visible_noisy",
                monitor_signal_source="train_visible_noisy", monitor_uses_invisible_gt=False,
                uncertainty_modelled=True, uncertainty_weight="downweighted",
                config_persisted=True, seed_reset_per_run=True, evaluator_decoupled=True)
    clean = audit(base)
    cases = {
        "clean_pass": clean["code"] == _A["clean"],
        "in_loop_gt_leak_gap": audit(dict(base, monitor_signal_source="train_invisible_clean",
                                          monitor_uses_invisible_gt=True))["nsp_gaps"] == ["IN_LOOP_GT_LEAK"],
        "declared_clean_monitor_ok": audit(dict(base, monitor_signal_source="train_invisible_clean",
                                                 monitor_uses_invisible_gt=True,
                                                 train_signal_source="train_invisible_clean"))["code"] == _A["clean"],
        "uncertainty_ignored_gap": audit(dict(base, uncertainty_weight="ignored"))["nsp_gaps"] == ["UNCERTAINTY_NOT_WEIGHTED"],
        "uncertainty_not_modelled_ok": audit(dict(base, uncertainty_modelled=False,
                                                  uncertainty_weight="ignored"))["code"] == _A["clean"],
        "repro_missing_config_gap": audit(dict(base, config_persisted=False))["nsp_gaps"] == ["REPRO_ISOLATION_INCOMPLETE"],
        "repro_all_ok": audit(dict(base, evaluator_decoupled=True))["code"] == _A["clean"],
        "literal_string_rejected": audit(dict(base, config_persisted="yes"))["code"] == _A["invalid"],
        "bad_enum_rejected": audit(dict(base, train_signal_source="maybe"))["code"] == _A["invalid"],
        "boundary_fixed": all(clean[k] == v for k, v in _boundary_fields().items()),
        "no_selfseal_l5": clean["consumed"] is False and clean["is_gate_verdict"] is False,
        "multi_gap": len(audit(dict(base, uncertainty_weight="ignored",
                                    config_persisted=False))["nsp_gaps"]) == 2,
    }
    passed = sum(1 for v in cases.values() if v)
    total = len(cases)
    ok = passed == total
    return {
        "flag": _A["selfcheck_ok"] if ok else _A["selfcheck_gap"],
        "passed": passed, "total": total, "cases": cases,
        "one_page": "噪声监督探针自检 %d/%d%s" % (passed, total, "全过" if ok else "有失败"),
        **_boundary_fields(),
    }


if __name__ == "__main__":
    import json
    print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
