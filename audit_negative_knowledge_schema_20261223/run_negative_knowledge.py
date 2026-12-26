"""负知识 schema 与规则模板体检主脚本（只读生产面，只写本审计目录）。"""
from __future__ import annotations

import hashlib
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import negative_knowledge as NK  # noqa: E402

PREREG = HERE / "prereg.json"
SIDECAR = HERE / "prereg.json.sha256"
TEMPLATE = HERE / "rule_template.md"
LEDGER = HERE / "negative_knowledge.jsonl"
RESULT = HERE / "result.json"
DIR_MANIFEST = HERE / "manifest.json"
GOV_DOCS = ["AGENTS.md", "OPERATING_AUTHORITY.md", "PUSH_POLICY.md"]


def sha256_file(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def check_prereg() -> dict:
    declared = SIDECAR.read_text().split()[0]
    actual = sha256_file(PREREG)
    assert declared == actual, "prereg sidecar mismatch"
    return json.loads(PREREG.read_text(encoding="utf-8"))


def check_frozen_inputs(prereg: dict) -> dict:
    rows = {}
    for rel, expected in prereg["frozen_inputs_sha256"].items():
        actual = sha256_file(ROOT / rel)
        rows[rel] = {"expected": expected, "actual": actual, "ok": actual == expected}
    return {"all_ok": all(v["ok"] for v in rows.values()), "files": rows}


def negative_injections() -> dict:
    base = {
        "entry_id": "nk_test", "candidate": "c", "trigger_condition": "t",
        "failure_reason": "f", "applicable_scope": "s", "retry_condition": "r",
        "discriminating_counterexample": "x", "evidence_sha256": "a" * 64,
        "source_ledger": "src", "verdict_unchanged": True, "enters_verdict": False,
    }
    bad_sha = dict(base, evidence_sha256="xyz")
    bad_boundary = dict(base, enters_verdict=True)
    bad_causal = dict(base, predicted_at="2026-12-23T10:00:00Z", observed_at="2026-12-23T09:00:00Z")
    missing = {k: v for k, v in base.items() if k != "retry_condition"}
    conflict = NK.detect_rule_conflicts([
        {"rule_id": "A", "trigger": "同 一 触发", "directive": "must:foo"},
        {"rule_id": "B", "trigger": "同一触发", "directive": "must_not:foo"},
    ])
    clean_conflict = NK.detect_rule_conflicts([
        {"rule_id": "A", "trigger": "同一触发", "directive": "must:foo"},
        {"rule_id": "B", "trigger": "同一触发", "directive": "must:bar"},
    ])
    return {
        "missing_required_field": NK.validate_negative_entry(missing)["code"] == "NK_MISSING_FIELD",
        "bad_evidence_sha256": NK.validate_negative_entry(bad_sha)["code"] == "NK_INVALID_INPUT",
        "boundary_violation": NK.validate_negative_entry(bad_boundary)["code"] == "NK_BOUNDARY_VIOLATION",
        "causality_violation": NK.validate_negative_entry(bad_causal)["code"] == "NK_CAUSALITY_VIOLATION",
        "clean_entry_ok": NK.validate_negative_entry(base)["code"] == "NK_OK",
        "rule_conflict_detected": conflict["conflict_count"] == 1 and conflict["code"] == "RULE_CONFLICT",
        "clean_rules_no_conflict": clean_conflict["ok"] is True,
        "bad_status": NK.parse_rule_template("## RULE: X\n- 触发条件: t\n- 适用范围: s\n- 反例与区分案例: x\n- 状态: bogus\n")["errors"][0]["code"] == "NK_INVALID_INPUT",
        "missing_counterexample": NK.parse_rule_template("## RULE: Y\n- 触发条件: t\n- 适用范围: s\n- 状态: draft\n")["errors"][0]["missing"] == ["counterexample"],
    }


def append_entries(entries: list[dict]) -> dict:
    existing = set()
    if LEDGER.exists():
        for line in LEDGER.read_text(encoding="utf-8").splitlines():
            s = line.strip()
            if s:
                existing.add(json.loads(s)["entry_id"])
    added = 0
    with LEDGER.open("a", encoding="utf-8") as f:
        for e in entries:
            if e["entry_id"] not in existing:
                f.write(json.dumps(e, ensure_ascii=False, sort_keys=True) + "\n")
                existing.add(e["entry_id"])
                added += 1
    return {"added": added, "total_unique": len(existing), "ledger": str(LEDGER.relative_to(ROOT))}


def write_dir_manifest() -> dict:
    files = sorted(p for p in HERE.iterdir() if p.is_file() and p.name not in ("manifest.json",))
    data = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}
    DIR_MANIFEST.write_text(json.dumps({"files": data, "count": len(data)}, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return {"files": len(data), "sha256": sha256_file(DIR_MANIFEST)}


def main() -> int:
    t0 = time.time()
    prereg = check_prereg()
    frozen = check_frozen_inputs(prereg)
    src_ledger = ROOT / "audit_e1_dual_gate_shadow_20261223/rejection_ledger.jsonl"
    migrated = NK.migrate_e1_ledger(src_ledger.read_text(encoding="utf-8").splitlines())
    validations = [NK.validate_negative_entry(e) for e in migrated["entries"]]
    appended = append_entries(migrated["entries"])
    parsed = NK.parse_rule_template(TEMPLATE.read_text(encoding="utf-8"))
    conflicts = NK.detect_rule_conflicts(parsed["rules"])
    doc_audit = NK.audit_governance_docs(GOV_DOCS, lambda p: (ROOT / p).read_text(encoding="utf-8"))
    injections = negative_injections()
    gate_inputs = {
        "prereg_sidecar_ok": True,
        "frozen_inputs_all_ok": frozen["all_ok"],
        "migrated_count": migrated["count"],
        "migrated_all_valid": all(v["ok"] for v in validations),
        "template_parsed_ok": parsed["ok"] and parsed["count"] == 2,
        "no_rule_conflict": conflicts["ok"],
        "production_docs_untouched": all(frozen["files"][p]["ok"] for p in GOV_DOCS),
        "negative_injections_all_red_or_green_as_expected": all(injections.values()),
    }
    result = {
        "prereg_sha8": hashlib.sha256(PREREG.read_bytes()).hexdigest()[:8],
        "frozen_inputs": frozen,
        "migration": {"source": migrated["source"], "count": migrated["count"],
                      "entries": migrated["entries"], "validations": validations,
                      "appended": appended},
        "rule_template": {"path": str(TEMPLATE.relative_to(ROOT)), "parsed": parsed,
                          "conflicts": conflicts},
        "governance_docs_coverage": doc_audit,
        "negative_injections": injections,
        "gate_inputs": gate_inputs,
        "wall_sec_total": round(time.time() - t0, 3),
        **NK.boundary_fields(),
    }
    RESULT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    write_dir_manifest()
    print(json.dumps({"gate_inputs": gate_inputs, "result": str(RESULT.relative_to(ROOT))}, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
