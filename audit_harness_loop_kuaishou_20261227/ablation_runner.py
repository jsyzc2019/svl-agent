#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S827 机制消融（确定性、只读、临时不写真实台账）。

唯一变量 = 某机制「在 / 不在」；所有样本与入参逐字节相同；
结果落 ablation_result.json（不冒充能力证据，只证结构判别力）。
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
D = Path(__file__).resolve().parent


def main() -> int:
    import sys
    sys.path.insert(0, str(ROOT))
    from tools import harness_loop_attribution as HLA

    matrix = HLA.ablation_matrix()
    # 真实台账上的一手对照：前置处理能折叠多少、识别多少异常节点
    def _rows(rel):
        p = ROOT / rel
        return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]

    gov = _rows("life_kernel/data/evolution_governance_log.jsonl")
    hb = _rows("life_kernel/data/heartbeat_evolution_log.jsonl")
    pre = HLA.preprocess_trajectory(gov, hb)
    merged = HLA.co_cause_merge(pre["abnormal_nodes"])
    posture = HLA.harness_loop_posture(gov, hb)

    out = {
        "schema": "harness_loop_ablation_v1",
        "unique_variable": "每行 ablation 只剥离单一机制，其余样本与入参逐字节相同",
        "matrix": matrix,
        "real_ledger_probe": {
            "governance_rows": len(gov),
            "heartbeat_rows": len(hb),
            "raw_rows": pre["raw_rows"],
            "abnormal_nodes": pre["node_count"],
            "collapsed_duplicates": pre["collapsed_duplicates"],
            "by_module": pre["by_module"],
            "co_cause_count": merged["co_cause_count"],
            "special_case_count": merged["special_case_count"],
            "posture_status": posture["status"],
            "diagnostic_scope": posture["diagnostic_scope"],
            "top_co_causes": [
                {"co_cause_id": c["co_cause_id"], "module": c["module"],
                 "mechanism": c["mechanism"], "trigger": c["trigger"],
                 "distinct_cases": c["distinct_cases"], "instances": c["instances"],
                 "is_co_cause": c["is_co_cause"]}
                for c in posture["top_co_causes"]],
        },
        "all_degrades": matrix["all_degrades"],
        "row_count": matrix["row_count"],
        "evidence_scope": "structural_mechanism_ablation_not_capability_evidence",
        "boundary": {"no_auto_criteria_edit": True, "no_verdict_flip": True,
                     "no_frozen_change": True, "no_gate_compilation": True},
    }
    p = D / "ablation_result.json"
    p.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    h = hashlib.sha256(p.read_bytes()).hexdigest()
    (D / "ablation_result.json.sha256").write_text(f"{h}  ablation_result.json\n", encoding="utf-8")
    print(json.dumps({"rows": matrix["row_count"], "all_degrades": matrix["all_degrades"],
                      "abnormal_nodes": pre["node_count"], "co_cause_count": merged["co_cause_count"],
                      "sha8": h[:8]}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
