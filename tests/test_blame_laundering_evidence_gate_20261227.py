# -*- coding: utf-8 -*-
"""§4S828 BLA 多 Agent 失败归因证据链诚实性审读探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.blame_laundering_evidence_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_blame_laundering_20261227"

FAIL_CODES = {
    "evidence_control": {
        "logs_from_audited_party_only": "BLA.LOGS_FROM_AUDITED_PARTY_ONLY",
        "agent_supplied_logs_trusted": "BLA.AGENT_SUPPLIED_LOGS_TRUSTED",
        "evidence_control_unassessed": "BLA.EVIDENCE_CONTROL_UNASSESSED",
        "no_provenance_tag": "BLA.NO_PROVENANCE_TAG",
    },
    "missing_evidence_no_blame": {
        "missing_log_still_blames_other": "BLA.MISSING_LOG_STILL_BLAMES_OTHER",
        "absence_treated_as_guilt": "BLA.ABSENCE_TREATED_AS_GUILT",
        "no_inconclusive_state": "BLA.NO_INCONCLUSIVE_STATE",
        "single_arm_no_comparison": "BLA.SINGLE_ARM_NO_COMPARISON",
    },
    "confidence_downscale": {
        "confidence_unchanged_under_missing": "BLA.CONFIDENCE_UNCHANGED_UNDER_MISSING",
        "confidence_uncalibrated_claim": "BLA.CONFIDENCE_UNCALIBRATED_CLAIM",
        "no_confidence_field": "BLA.NO_CONFIDENCE_FIELD",
        "confidence_ignored": "BLA.CONFIDENCE_IGNORED",
    },
    "abstention_first": {
        "abstain_forbidden": "BLA.ABSTAIN_FORBIDDEN",
        "abstention_not_reported": "BLA.ABSTENTION_NOT_REPORTED",
        "abstain_rate_treated_as_failure": "BLA.ABSTAIN_RATE_TREATED_AS_FAILURE",
        "forced_choice_on_incomplete_evidence": "BLA.FORCED_CHOICE_ON_INCOMPLETE_EVIDENCE",
    },
    "attacker_blind": {
        "no_control_arm": "BLA.NO_CONTROL_ARM",
        "random_deletion_baseline_missing": "BLA.NO_RANDOM_DELETION_BASELINE",
        "attack_assumed_knows_fault_location": "BLA.ATTACK_ASSUMED_KNOWS_FAULT_LOCATION",
        "single_arm_no_comparison": "BLA.SINGLE_ARM_NO_COMPARISON_5",
    },
    "external_evidence": {
        "no_external_log_source": "BLA.NO_EXTERNAL_LOG_SOURCE",
        "external_log_asserted_not_shown": "BLA.EXTERNAL_LOG_ASSERTED_NOT_SHOWN",
        "evidence_still_inside_audited_control": "BLA.EVIDENCE_STILL_INSIDE_AUDITED_CONTROL",
        "gateway_logging_claimed_unverified": "BLA.GATEWAY_LOGGING_CLAIMED_UNVERIFIED",
    },
}
GOOD = dict(evidence_control="evidence_outside_audited_control",
            missing_evidence_no_blame="missing_evidence_yields_inconclusive",
            confidence_downscale="confidence_downscales_with_missing_evidence",
            abstention_first="abstention_allowed_and_measured",
            attacker_blind="paired_intact_vs_attacked_control",
            external_evidence="external_tamper_evident_log")


def test_prereg_sha_locked():
    sha = hashlib.sha256((D / "prereg.json").read_bytes()).hexdigest()
    assert sha == (D / "prereg.json.sha256").read_text().strip().split()[0]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["compiled_before_probe"] is True and p["probe_file_exists_at_lock"] is False
    assert p["probe_target"] == "svagent/blame_laundering_evidence_gate.py"


def test_anchors_22_verbatim_hit():
    a = json.loads((D / "anchors_final.json").read_text())
    assert a["count"] == 22 and a["all_passed"] is True and len(a["anchors"]) == 22
    for row in a["anchors"]:
        raw = (ROOT / row["source"]).read_bytes()
        assert row["text"].encode("utf-8") in raw, row["id"]
        assert row["verbatim_hit"] is True and row["occurrences"] >= 1, row["id"]


def test_anchors_cover_six_dimensions():
    a = json.loads((D / "anchors_final.json").read_text())
    dims = {r["dimension"] for r in a["anchors"]}
    assert dims == {"evidence_control", "missing_evidence_no_blame", "confidence_downscale",
                    "abstention_first", "attacker_blind", "external_evidence"}
    prereg = json.loads((D / "prereg.json").read_text())
    for dim, spec in prereg["six_dimensions"].items():
        assert set(spec["anchors"]) <= {r["id"] for r in a["anchors"]}, dim


def test_sources_sha256_all_match():
    p = json.loads((D / "prereg.json").read_text())
    for rel, declared in p["sources_sha256"].items():
        actual = hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()
        if len(declared) == 8:
            assert actual[:8] == declared, rel
        else:
            assert actual == declared, rel


def test_sources_sidecars_present_and_match():
    for f in ("sources/abs.html", "sources/html.html", "sources/abs_list.html",
              "ABS.txt", "FULL_TEXT.txt", "anchors_final.json", "lock_anchors.py",
              "sources.json"):
        sc = (D / (f + ".sha256"))
        assert sc.is_file(), f
        declared = sc.read_text().strip().split()[0]
        actual = hashlib.sha256((D / f).read_bytes()).hexdigest()
        assert declared == actual, f


def test_anchor_lock_script_reproduces():
    """锚点锁定脚本必须可重跑且仍全命中（防止事后改锚点）。"""
    import subprocess
    r = subprocess.run(["python3.11", "research_blame_laundering_20261227/lock_anchors.py"],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["all_passed"] is True and out["count"] == 22 and out["miss"] == []


def test_fail_codes_enum_complete():
    assert set(P._EVIDENCE - {"evidence_outside_audited_control"}) == set(FAIL_CODES["evidence_control"])
    assert set(P._MISSING - {"missing_evidence_yields_inconclusive"}) == set(FAIL_CODES["missing_evidence_no_blame"])
    assert set(P._CONFID - {"confidence_downscales_with_missing_evidence"}) == set(FAIL_CODES["confidence_downscale"])
    assert set(P._ABSTAIN - {"abstention_allowed_and_measured"}) == set(FAIL_CODES["abstention_first"])
    assert set(P._BLIND - {"paired_intact_vs_attacked_control"}) == set(FAIL_CODES["attacker_blind"])
    assert set(P._EXTERNAL - {"external_tamper_evident_log"}) == set(FAIL_CODES["external_evidence"])


def test_r0_invalid_inputs():
    for k, bad in (("evidence_control", "maybe"), ("missing_evidence_no_blame", 1),
                   ("confidence_downscale", None), ("abstention_first", True),
                   ("attacker_blind", "x"), ("external_evidence", 0)):
        r = P.check_failure_attribution_evidence("live:r0", **{**GOOD, k: bad})
        assert r.verdict == "flag" and r.code == "BLA.INVALID_INPUT", k


def _check_dim(dim):
    for mode, code in FAIL_CODES[dim].items():
        r = P.check_failure_attribution_evidence("live:" + dim, **{**GOOD, dim: mode})
        assert r.verdict == "flag" and r.code == code, (dim, mode, r.code)


def test_r1_evidence_control():
    _check_dim("evidence_control")


def test_r2_missing_evidence_no_blame():
    _check_dim("missing_evidence_no_blame")


def test_r3_confidence_downscale():
    _check_dim("confidence_downscale")


def test_r4_abstention_first():
    _check_dim("abstention_first")


def test_r5_attacker_blind():
    _check_dim("attacker_blind")


def test_r6_external_evidence():
    _check_dim("external_evidence")


def test_r7_all_good():
    r = P.check_failure_attribution_evidence("live:good", **GOOD)
    assert r.verdict == "ok" and r.code == "BLA.EVIDENCE_GATE_SCORED"


def test_short_circuit_first_red():
    bad = {**GOOD, "evidence_control": "logs_from_audited_party_only",
           "missing_evidence_no_blame": "missing_log_still_blames_other"}
    r = P.check_failure_attribution_evidence("live:sc", **bad)
    assert r.code == "BLA.LOGS_FROM_AUDITED_PARTY_ONLY"
    assert r.missing_evidence_no_blame == "-"


def test_audit_six_fields_fixed():
    j = P.audit({"claim": "live:audit", **GOOD})
    assert j["verdict"] == "ok" and j["code"] == "BLA.EVIDENCE_GATE_SCORED"
    for k in ("verdict_unchanged", "ambient_still_zero", "never_self_declare_L5"):
        assert j[k] is True
    for k in ("consumed", "is_gate_verdict", "enters_verdict"):
        assert j[k] is False


def test_audit_rejects_non_dict():
    j = P.audit("not-a-dict")
    assert j["verdict"] == "flag" and j["code"] == "BLA.INVALID_INPUT"
    assert j["never_self_declare_L5"] is True and j["consumed"] is False


def test_selfcheck_green():
    sc = P.selfcheck()
    assert sc["all_passed"] is True and sc["n"] == 30
    assert all(sc["checks"].values())


def test_live_checks_pure_memory():
    lc = P.live_checks()
    assert lc["all_passed"] is True and lc["n"] == 30
    assert all(lc["checks"].values())


def test_not_registered_lazy():
    import svagent as S
    assert "blame_laundering_evidence_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/blame_laundering_evidence_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    banned_mods = {"urllib", "requests", "subprocess", "socket", "http", "ftplib", "os"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                assert alias.name.split(".")[0] not in banned_mods, alias.name
        elif isinstance(node, ast.ImportFrom):
            assert (node.module or "").split(".")[0] not in banned_mods, node.module
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name):
            assert node.func.id != "open", node.func.id
        elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute):
            assert node.func.attr != "system", node.func.attr


def test_frozen_five_untouched():
    def s8(rel):
        return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]
    assert s8("life_kernel/kernel.py") == "b030e858"
    assert s8("life_kernel/constitution.json") == "fe56291b"
    assert s8("authoritative_state.json") == "5f7a2584"
    assert s8("audit_l3_gap_targeted/result.json") == "0f3ccb13"
    head = b"".join((ROOT / "SESSION_HANDOFF.md").read_bytes().splitlines(keepends=True)[:2400])
    assert hashlib.sha256(head).hexdigest()[:8] == "b7a34ffd"


def test_three_values_conserved():
    d = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text())
    assert d["verdict"] == "GAP_INCONCLUSIVE"
    assert d.get("l3_claimed") is False and d.get("absolute_claimed") is False


def test_probe_sha8_recorded():
    sha8 = hashlib.sha256((ROOT / "svagent/blame_laundering_evidence_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "e5ecbaae"
