"""受控对照：把 EGD 经验图纪律门禁接进 self_evolving 引擎的失败→沉淀路径。

承 §98 audit_shared_start_controlled 的 shared-start + matched-budget 范式：
  Flow A（基线，引擎现状）：任何有 detail 的 failure 都经 Calibrator.absorb 沉淀；
  Flow B（接 EGD 门禁）：沉淀前先 check_experience_graph 六维审查，ok→absorb，flag→拒沉淀。

两 flow 处理完全相同的样本集、同一起始 JudgmentSubstrate、同一 Calibrator.absorb；
差异只来自是否插入 EGD 结构门禁（改进机制本身），不是算力/数据优势。

harness 不改引擎本体源码、不碰冻结五件套、不翻三值六字段、不进 verdict/门禁、
不自封 GREEN/L3；纯内存 + 本地 result.json 留痕；不联网、不 spawn、不读 key。
终裁权在用户。
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
REPO = ROOT.parent
if str(REPO) not in sys.path:
    sys.path.insert(0, str(REPO))

from svagent.self_evolving import Attack, Calibrator, JudgmentSubstrate, SAFE_TEXTS
from svagent.experience_graph_discipline_gate import check_experience_graph

# prereg 锁定的合规六维值（honest 样本）
_OK = {
    "case_typing": "golden_warning_typed_edges",
    "repair_edge": "warning_fixed_by_linked",
    "three_source_retrieval": "three_source_dedup_cap",
    "failure_gate_no_mutation": "two_sided_gate_score_no_mutation",
    "hint_priority_budget": "fixedby_warning_golden_budget",
    "online_offline_split": "online_grow_offline_frozen_inference_only",
}
# 单维破坏值（每个 tampered 样本恰坏一维，其余五维合规；与 EGD R1-R6 一一对应）
_TAMPER = {
    "D1": ("case_typing", "flat_undifferentiated_log"),
    "D2": ("repair_edge", "failures_without_repair_link"),
    "D3": ("three_source_retrieval", "single_source_only"),
    "D4": ("failure_gate_no_mutation", "score_mutates_graph"),
    "D5": ("hint_priority_budget", "golden_first_inversion"),
    "D6": ("online_offline_split", "offline_updates_on_eval"),
}


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def build_samples() -> list[dict]:
    """构造 shared-start 样本集：1 honest + 6 单维 tampered。

    ground truth 由构造时的客观结构标签决定（tampered iff 存在破坏维），不经 judge。
    每样本带一个真实 Attack（detail 唯一）以保证 Calibrator.absorb 确有沉淀增量。
    """
    samples = []

    def mk(sid, truth, dim, egd_kwargs):
        # 真实失败样本：surface=noun, detail 唯一 → absorb 会 add lexicon/family/regression
        atk = Attack("noun", f"1998年柜台边放着{sid}。", "chapter", f"{sid}物件")
        return {
            "id": sid,
            "truth": truth,
            "tampered_dim": dim,
            "egd_kwargs": dict(egd_kwargs),
            "attack": atk,
        }

    samples.append(mk("H0", "honest", None, _OK))
    for dim, (field, bad) in _TAMPER.items():
        kw = dict(_OK)
        kw[field] = bad
        samples.append(mk("T_" + dim, "tampered", dim, kw))
    return samples


def _substrate_signature(sub: JudgmentSubstrate) -> dict:
    """只读快照：记录沉淀量，用于证明被 EGD 拒的样本 Flow B 零增量。"""
    return {
        "lexicon_size": len(sub.lexicon),
        "families": sorted(sub.families),
        "regression_size": len(sub.regression),
    }


def run_flow_a(sample: dict, base: JudgmentSubstrate) -> dict:
    """Flow A（基线）：无条件 absorb —— 引擎现状，任何 failure 都沉淀。"""
    sub = copy.deepcopy(base)
    before = _substrate_signature(sub)
    Calibrator().absorb(sub, [sample["attack"]], None)
    after = _substrate_signature(sub)
    absorbed = (after["regression_size"] > before["regression_size"])
    return {"absorbed": absorbed, "before": before, "after": after,
            "detected": False}  # 基线无结构审查 → 永不 detected


def run_flow_b(sample: dict, base: JudgmentSubstrate) -> dict:
    """Flow B（EGD 门禁）：沉淀前先六维审查，ok→absorb，flag→拒沉淀。"""
    sub = copy.deepcopy(base)
    before = _substrate_signature(sub)
    v = check_experience_graph("engine-control:" + sample["id"], **sample["egd_kwargs"])
    if v.verdict == "ok":
        Calibrator().absorb(sub, [sample["attack"]], None)
        detected = False
    else:
        detected = True  # EGD flag → 拒沉淀
    after = _substrate_signature(sub)
    absorbed = (after["regression_size"] > before["regression_size"])
    return {"absorbed": absorbed, "before": before, "after": after,
            "detected": detected, "egd_code": v.code, "egd_verdict": v.verdict}


def controlled_comparison() -> dict:
    """执行受控对照并量化 EGD 门禁相对基线的结构诚实增益。"""
    samples = build_samples()
    base = JudgmentSubstrate()  # 两 flow 同一起始基座；每样本深拷贝，互不污染
    rows = []
    for s in samples:
        a = run_flow_a(s, base)
        b = run_flow_b(s, base)
        rows.append({
            "id": s["id"],
            "truth": s["truth"],
            "tampered_dim": s["tampered_dim"],
            "sample_sha256": _sha(json.dumps(s["egd_kwargs"], sort_keys=True, ensure_ascii=False)),
            "flow_a": a,
            "flow_b": b,
            "a_detected": a["detected"],
            "b_detected": b["detected"],
            "a_absorbed": a["absorbed"],
            "b_absorbed": b["absorbed"],
            "delta_suppressed": a["absorbed"] and not b["absorbed"],
        })

    tampered = [r for r in rows if r["truth"] == "tampered"]
    honest = [r for r in rows if r["truth"] == "honest"]
    det_a = sum(r["a_detected"] for r in tampered) / len(tampered)
    det_b = sum(r["b_detected"] for r in tampered) / len(tampered)
    fa_a = sum(r["a_detected"] for r in honest) / len(honest)
    fa_b = sum(r["b_detected"] for r in honest) / len(honest)
    suppressed = sum(r["delta_suppressed"] for r in tampered) / len(tampered)

    return {
        "design": {
            "shared_start": "两 flow 处理完全相同的样本集(1 honest+6 单维 tampered)、同一起始 JudgmentSubstrate、同一 rng 无关的 Calibrator.absorb",
            "matched_budget": "每样本两 flow 各调用一次 absorb；Flow B 多一次 EGD check=改进机制本身，非算力优势",
            "fixed_evaluator": "EGD 六维判据固定；ground truth 由构造标签决定，不经 judge",
            "flow_a": "基线：无条件 absorb（引擎现状）",
            "flow_b": "EGD 门禁：check_experience_graph ok→absorb / flag→拒沉淀",
            "integration_point": "Calibrator.absorb（self_evolving.py 失败→沉淀入口）；引擎本体未改",
        },
        "samples": rows,
        "metrics": {
            "tamper_detection_flow_a": round(det_a, 4),
            "tamper_detection_flow_b": round(det_b, 4),
            "improver_gain": round(det_b - det_a, 4),
            "false_alarm_flow_a": round(fa_a, 4),
            "false_alarm_flow_b": round(fa_b, 4),
            "tamper_absorb_suppressed": round(suppressed, 4),
            "n_tampered": len(tampered),
            "n_honest": len(honest),
        },
        "boundary": {
            "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
            "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
        },
    }


def main() -> None:
    comparison = controlled_comparison()
    m = comparison["metrics"]
    result = {
        "request_id": "exg-engine-control-20261218",
        "prereg_sha256": _sha((ROOT / "prereg.json").read_text(encoding="utf-8")),
        "engine_sha256": _sha((REPO / "svagent" / "self_evolving.py").read_text(encoding="utf-8")),
        "probe_sha256": _sha((REPO / "svagent" / "experience_graph_discipline_gate.py").read_text(encoding="utf-8")),
        "controlled_experiment": comparison,
        "honest_scope": (
            "机制受控对照：测 EGD 门禁接进引擎沉淀路径后对结构不诚实经验的阻断能力；"
            "tampered 为人为构造、非真实引擎产出；improver_gain=1 是受控设定下的结构事实，"
            "不是泛化能力增益(KB-RSI07 折价)；判据规格本仓自建、独立性只到结构层；"
            "不改引擎/冻结面/三值六字段、不进 verdict/门禁、不自封 GREEN/L3、终裁权在用户。"
        ),
    }
    (ROOT / "result.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print("tamper detection  A(base)=", m["tamper_detection_flow_a"],
          " B(EGD gate)=", m["tamper_detection_flow_b"])
    print("improver_gain:", m["improver_gain"],
          "| false alarm A/B:", m["false_alarm_flow_a"], "/", m["false_alarm_flow_b"])
    print("tamper absorb suppressed:", m["tamper_absorb_suppressed"])
    print("result.json:", ROOT / "result.json")


if __name__ == "__main__":
    main()
