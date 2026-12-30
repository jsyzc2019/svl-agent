#!/usr/bin/env python3
"""§4S855 补记十三：proof_claim_comparator 动态口径只读核验引擎。

确定性核验预注册规则 R0-R6 的不变量；输出 result.json 只含不变量结论与锁状态，
不含随仓库合法增长的漂移字段集合——避免本审计目录自身重蹈快照式期望腐坏。
只读、不联网、不进判定链、六字段恒定。
"""
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
WS = ROOT.parent
sys.path.insert(0, str(WS))

from svagent.proof_claim_comparator import (  # noqa: E402
    _pcc_independent_partition,
    current_comparison,
    live_regression,
    weak_proposition_injection,
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def check_sidecar(target_name: str) -> bool:
    lp = ROOT / (target_name + ".sha256")
    tp = ROOT / target_name
    return lp.is_file() and tp.is_file() and lp.read_text().split()[0] == sha256_bytes(tp.read_bytes())


def main() -> int:
    sidecars_ok = all(check_sidecar(p.name) for p in sorted(ROOT.glob("*.json")))
    manifest = json.loads((ROOT / "manifest.json").read_text(encoding="utf-8"))
    manifest_ok = all(
        (ROOT / e["path"]).is_file() and sha256_bytes((ROOT / e["path"]).read_bytes()) == e["sha256"]
        for e in manifest["files"]
    )
    prereg_lock = check_sidecar("prereg.json")
    gate_lock = check_sidecar("gate_rules.json")
    manifest_lock = check_sidecar("manifest.json")

    cv = current_comparison()
    part = _pcc_independent_partition()
    wi = weak_proposition_injection()
    lr = live_regression()

    r0 = sha256_bytes((WS / "prereg_compounding_archive_view_20261201.json").read_bytes())[:16] == "16c2e41fe54b0d6d"
    r1 = (sorted(cv["pcc_drift_fields"]) == part["drift"]
          and sorted(cv["pcc_equivalent_fields"]) == part["equivalent"]
          and sorted(cv["pcc_missing_fields"]) == part["missing"])
    r2 = (bool(part["drift"])
          and cv["pcc_flag"] == "PCC_SOUNDNESS_GAP_DETECTED"
          and not cv["pcc_equivalence"])
    r3 = (not (set(part["drift"]) & set(part["equivalent"]))
          and set(part["drift"]) | set(part["equivalent"]) | set(part["missing"]) == set(part["challenge"])
          and cv["pcc_n_fields"] == 8)
    r4 = (wi["pcc_flag"] == "PCC_WEAK_INJECT_DETECTED"
          and sorted(wi["pcc_remaining_drift"]) == wi["pcc_expected_remaining_drift"]
          and wi["pcc_weakened_field"] in part["drift"]
          and bool(wi["pcc_expected_remaining_drift"]))
    src = (WS / "svagent/proof_claim_comparator.py").read_text(encoding="utf-8")
    r5 = ('{"formal_nodes", "unique_ids"' not in src
          and '{"self_refs", "readme_stats_tests"}' not in src
          and "_pcc_independent_partition" in src)
    witness = json.loads((ROOT / "witness_run.json").read_text(encoding="utf-8"))
    r6 = witness["status"] == "WITNESS_PROVEN" and witness["gate"]["witness_proven"] is True

    rules = {"R0": r0, "R1": r1, "R2": r2, "R3": r3, "R4": r4, "R5": r5, "R6": r6}
    checks = {"sidecars_complete": sidecars_ok,
              "manifest_entries_match": manifest_ok,
              "prereg_lock": prereg_lock,
              "gate_rules_lock": gate_lock,
              "manifest_lock": manifest_lock,
              **rules}
    out = {
        "schema": "audit-result/v1",
        "id": "audit_pcc_dynamic_oracle_20261230",
        "prereg_sha8": hashlib.sha256((ROOT / "prereg.json").read_bytes()).hexdigest()[:8],
        "verdict": "STRUCTURAL_DEBT_ROOTED_DYNAMIC_ORACLE",
        "auto_adopt_allowed": False,
        "checks": checks,
        "all_ok": all(checks.values()),
        "invariants": {
            "pcc_n_fields": cv["pcc_n_fields"],
            "n_drift": len(part["drift"]),
            "n_equivalent": len(part["equivalent"]),
            "n_missing": len(part["missing"]),
            "weakened_field_dynamic": wi["pcc_weakened_field"],
            "live_regression_flag": lr["pcc_flag"],
            "live_regression_n_checks": lr["pcc_n_checks"],
            "witness_status": witness["status"],
        },
        "note": "result.json 只记不变量与锁状态，不记随仓库增长的具体漂移字段集合，避免自身快照腐坏",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "ambient_still_zero": True,
        "enters_verdict": False,
        "never_self_declare_L5": True,
        "final_ruling_belongs_to_user": True,
    }
    (ROOT / "result.json").write_text(json.dumps(out, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    (ROOT / "result.json.sha256").write_text(sha256_bytes((ROOT / "result.json").read_bytes()) + "\n", encoding="utf-8")
    print("ALL_OK:", out["all_ok"], "| checks:", checks)
    return 0 if out["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
