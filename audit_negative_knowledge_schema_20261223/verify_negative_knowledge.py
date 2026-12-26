"""负知识 schema 独立 verify（只读；裁决树机械导出，不硬编码 branch）。"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import negative_knowledge as NK  # noqa: E402
import run_negative_knowledge as RUN  # noqa: E402


def main() -> int:
    checks: dict[str, bool] = {}
    r = json.loads(RUN.RESULT.read_text(encoding="utf-8"))
    prereg = json.loads(RUN.PREREG.read_text(encoding="utf-8"))
    dm = json.loads(RUN.DIR_MANIFEST.read_text(encoding="utf-8"))
    frozen = RUN.check_frozen_inputs(prereg)

    checks["prereg_sidecar_ok"] = RUN.SIDECAR.read_text().split()[0] == RUN.sha256_file(RUN.PREREG)
    checks["frozen_inputs_all_ok"] = frozen["all_ok"]
    checks["result_frozen_matches_live"] = r["frozen_inputs"] == frozen
    checks["dir_manifest_complete"] = (
        dm["count"] == len(dm["files"]) == len([p for p in HERE.iterdir() if p.is_file() and p.name != "manifest.json"])
        and all(RUN.sha256_file(HERE / k) == v for k, v in dm["files"].items())
    )
    checks["six_fields_constant"] = (
        r["verdict_unchanged"] is True and r["consumed"] is False
        and r["is_gate_verdict"] is False and r["ambient_still_zero"] is True
        and r["enters_verdict"] is False and r["never_self_declare_L5"] is True
    )
    checks["gate_inputs_all_true"] = all(r["gate_inputs"].values())
    checks["negative_injections_all_pass"] = all(RUN.negative_injections().values())

    src = (ROOT / "audit_e1_dual_gate_shadow_20261223/rejection_ledger.jsonl").read_text(encoding="utf-8").splitlines()
    expected = NK.migrate_e1_ledger(src)["entries"]
    actual = [json.loads(s) for s in RUN.LEDGER.read_text(encoding="utf-8").splitlines() if s.strip()]
    checks["ledger_mechanical_from_e1"] = actual == expected
    checks["ledger_append_only_dedup"] = len({e["entry_id"] for e in actual}) == len(actual)

    parsed = NK.parse_rule_template(RUN.TEMPLATE.read_text(encoding="utf-8"))
    checks["template_parse_matches_result"] = parsed == r["rule_template"]["parsed"]
    checks["no_rule_conflict"] = NK.detect_rule_conflicts(parsed["rules"])["ok"] is True
    checks["governance_docs_read_only"] = all(
        frozen["files"][p]["ok"] for p in ("AGENTS.md", "OPERATING_AUTHORITY.md", "PUSH_POLICY.md")
    )
    checks["production_code_untouched"] = all(
        frozen["files"][p]["ok"] for p in ("svagent/improvement_memory.py",)
    )

    branch = "case_pass" if all(checks.values()) else "case_reject"
    n = len(checks)
    print("VERIFY %d/%d PASS" % (sum(1 for v in checks.values() if v), n))
    for k, v in checks.items():
        if not v:
            print("  FAIL", k)
    print("decision_branch=" + branch)
    return 0 if branch == "case_pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
