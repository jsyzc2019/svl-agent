"""NK-2 负知识闭环独立 verify（只读；裁决树机械导出，不硬编码 branch）。"""
from __future__ import annotations

import sys
sys.dont_write_bytecode = True

import argparse
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "audit_negative_knowledge_schema_20261223"))
import negative_knowledge as NK  # noqa: E402
import closure_run as RUN  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--prereg", default=None)
    args = ap.parse_args()
    if args.prereg:
        RUN.PREREG = Path(args.prereg).resolve()
        RUN.SIDECAR = RUN.PREREG.with_suffix(".json.sha256")
    checks: dict[str, bool] = {}
    r = json.loads(RUN.RESULT.read_text(encoding="utf-8"))
    prereg = json.loads(RUN.PREREG.read_text(encoding="utf-8"))
    frozen = RUN.check_frozen(prereg)

    checks["prereg_sidecar_ok"] = RUN.SIDECAR.read_text().split()[0] == RUN.sha(RUN.PREREG.read_bytes())
    checks["immutable_inputs_all_ok"] = frozen["immutable_all_ok"]
    checks["production_doc_prefix_all_ok"] = frozen["prefix_all_ok"]
    checks["result_frozen_matches_live"] = (
        r["frozen"]["immutable"] == frozen["immutable"]
        and r["frozen"]["production_doc_prefix"] == frozen["production_doc_prefix"])
    checks["six_fields_constant"] = (
        r["verdict_unchanged"] is True and r["consumed"] is False
        and r["is_gate_verdict"] is False and r["ambient_still_zero"] is True
        and r["enters_verdict"] is False and r["never_self_declare_L5"] is True)
    checks["three_values_conserved"] = r["three_values"] == RUN.THREE_VALUES

    ws1 = r["ws1_isolated_writer"]
    nk = ws1["entry"]["negative_knowledge_fields"]
    checks["ws1_schema_valid"] = NK.validate_negative_entry(nk)["ok"] is True
    checks["ws1_both_fields_derived_not_fabricated"] = (
        ws1["retry_condition_available"] and ws1["counterexample_available"]
        and ws1["provenance"]["retry_condition"].startswith("derived_deterministically_from:")
        and ws1["provenance"]["discriminating_counterexample"].startswith("derived_deterministically_from:"))
    checks["ws1_prod_ledger_untouched"] = ws1["prod_ledger_untouched"]
    sample = [json.loads(s) for s in RUN.SAMPLE.read_text(encoding="utf-8").splitlines() if s.strip()]
    checks["ws1_sample_idempotent_one_line"] = len(sample) == 1 and sample[0]["dedup_key"] == ws1["dedup_key"]

    ws2 = r["ws2_rule_gate"]
    live_rules = []
    for p in RUN.GOV_DOCS:
        live_rules.extend(NK.parse_rule_template((ROOT / p).read_text(encoding="utf-8"))["rules"])
    checks["ws2_rules_match_live"] = live_rules == ws2["rules"] and len(live_rules) == 3
    checks["ws2_full_template_3_of_3"] = ws2["full_template_docs"] == 3 and ws2["docs_total"] == 3
    checks["ws2_no_rule_conflict"] = NK.detect_rule_conflicts(live_rules)["ok"] is True and ws2["conflicts"]["conflict_count"] == 0

    ws3 = r["ws3_ablation"]
    cells = ws3["cells"]
    checks["ws3_cells_2x2_x2phases"] = len(cells) == 8 and {(c["phase"], c["D1_negative_knowledge_fields"], c["D2_rule_four_fields_gate"]) for c in cells} == {
        (p, d1, d2) for p in ("pre_writer", "post_writer") for d1 in (False, True) for d2 in (False, True)}
    checks["ws3_summary_recomputed"] = ws3["summary"] == RUN.ws3_dimension_ablation(ws1, ws2)["summary"]
    checks["ws3_no_not_recorded_as_retry"] = all(
        c["retry_condition_available"] is True for c in cells if c["proposal_action"] != "repeat_bad_proposal")
    checks["negative_injections_all_pass"] = all(RUN.negative_injections(prereg, frozen, ws1, ws2).values())
    checks["gate_inputs_all_true"] = all(r["gate_inputs"].values())

    branch = "case_pass" if checks["gate_inputs_all_true"] and checks["negative_injections_all_pass"] else "case_reject"
    n = len(checks)
    print("VERIFY %d/%d PASS" % (sum(1 for v in checks.values() if v), n))
    for k, v in checks.items():
        if not v:
            print("  FAIL", k)
    print("decision_branch=" + branch)
    return 0 if branch == "case_pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
