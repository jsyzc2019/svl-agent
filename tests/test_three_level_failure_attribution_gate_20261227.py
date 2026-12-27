# -*- coding: utf-8 -*-
"""§4S829 TLF 多 Agent 失败评估/归因稳定性诚实性探针候选守卫测试。"""
import ast
import hashlib
import json
from pathlib import Path

import svagent.three_level_failure_attribution_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_three_level_error_live_20261227"

FAIL_CODES = {
    "free_truth_boundary": {
        "labeled_benchmark_only": "TLF.LABELED_BENCHMARK_ONLY",
        "population_coverage_unstated": "TLF.POPULATION_COVERAGE_UNSTATED",
        "resolution_anchored_to_system_output": "TLF.RESOLUTION_ANCHORED_TO_SYSTEM_OUTPUT",
        "no_eligibility_gate": "TLF.NO_ELIGIBILITY_GATE",
    },
    "anchor_free_scoring": {
        "scored_on_echoed_narrative": "TLF.SCORED_ON_ECHOED_NARRATIVE",
        "anchoring_risk_unmitigated": "TLF.ANCHORING_RISK_UNMITIGATED",
        "absolute_level_read_as_truth": "TLF.ABSOLUTE_LEVEL_READ_AS_TRUTH",
        "no_delta_tracking": "TLF.NO_DELTA_TRACKING",
    },
    "commit_before_comparison": {
        "read_judged_artifact_first": "TLF.READ_JUDGED_ARTIFACT_FIRST",
        "no_anti_anchoring_step": "TLF.NO_ANTI_ANCHORING_STEP",
        "commit_not_required": "TLF.COMMIT_NOT_REQUIRED",
        "anchor_from_prior_evaluation": "TLF.ANCHOR_FROM_PRIOR_EVALUATION",
    },
    "loss_point_routing": {
        "last_touched_agent_blamed": "TLF.LAST_TOUCHED_AGENT_BLAMED",
        "no_deterministic_ordering": "TLF.NO_DETERMINISTIC_ORDERING",
        "no_remediation_owner": "TLF.NO_REMEDIATION_OWNER",
        "undifferentiated_failure_class": "TLF.UNDIFFERENTIATED_FAILURE_CLASS",
    },
    "reliability_as_bound": {
        "exact_shares_claimed_as_finding": "TLF.EXACT_SHARES_CLAIMED_AS_FINDING",
        "no_agreement_coefficient": "TLF.NO_AGREEMENT_COEFFICIENT",
        "human_adjudication_claimed": "TLF.HUMAN_ADJUDICATION_CLAIMED",
        "fine_grained_used_for_routing": "TLF.FINE_GRAINED_USED_FOR_ROUTING",
    },
    "deterministic_screening": {
        "nondeterminism_in_decision_path": "TLF.NONDETERMINISM_IN_DECISION_PATH",
        "single_stage_all_llm": "TLF.SINGLE_STAGE_ALL_LLM",
        "rules_without_per_rule_ablation": "TLF.RULES_WITHOUT_PER_RULE_ABLATION",
        "construction_artifact_undisclosed": "TLF.CONSTRUCTION_ARTIFACT_UNDISCLOSED",
    },
}
GOOD = dict(free_truth_boundary="resolution_record_as_free_truth_with_coverage_boundary",
            anchor_free_scoring="scored_on_actions_and_deltas_not_echoed_narrative",
            commit_before_comparison="verdict_committed_before_reading_judged_artifact",
            loss_point_routing="first_loss_point_routed_to_remediation_owner",
            reliability_as_bound="claim_limited_to_measured_agreement",
            deterministic_screening="deterministic_path_decides_nondeterministic_only_explains")


def test_prereg_sha_locked():
    sha = hashlib.sha256((D / "prereg.json").read_bytes()).hexdigest()
    assert sha == (D / "prereg.json.sha256").read_text().strip().split()[0]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["compiled_before_probe"] is True and p["probe_file_exists_at_lock"] is False
    assert p["probe_target"] == "svagent/three_level_failure_attribution_gate.py"


def test_anchors_27_verbatim_hit():
    a = json.loads((D / "anchors_final.json").read_text())
    assert a["count"] == 27 and a["all_passed"] is True and len(a["anchors"]) == 27
    for row in a["anchors"]:
        raw = (ROOT / row["source"]).read_bytes()
        assert row["text"].encode("utf-8") in raw, row["id"]
        assert row["verbatim_hit"] is True and row["occurrences"] >= 1, row["id"]


def test_anchors_cover_six_dimensions():
    a = json.loads((D / "anchors_final.json").read_text())
    dims = {r["dimension"] for r in a["anchors"]}
    assert dims == {"free_truth_boundary", "anchor_free_scoring", "commit_before_comparison",
                    "loss_point_routing", "reliability_as_bound", "deterministic_screening"}
    prereg = json.loads((D / "prereg.json").read_text())
    ids = {r["id"] for r in a["anchors"]}
    for dim, spec in prereg["six_dimensions"].items():
        assert spec["ok"] in getattr(P, {
            "free_truth_boundary": "_TRUTH",
            "anchor_free_scoring": "_ANCHOR",
            "commit_before_comparison": "_COMMIT",
            "loss_point_routing": "_LOSS",
            "reliability_as_bound": "_BOUND",
            "deterministic_screening": "_SCREEN",
        }[dim]), dim
        assert set(spec["anchors"]) <= ids, dim
        assert set(spec["failures"]) == set(FAIL_CODES[dim]), dim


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
    r = subprocess.run(["python3.11", "research_three_level_error_live_20261227/lock_anchors.py"],
                       cwd=ROOT, capture_output=True, text=True, timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    out = json.loads(r.stdout.strip().splitlines()[-1])
    assert out["all_passed"] is True and out["count"] == 27 and out["miss"] == []


def test_fail_codes_enum_complete():
    assert set(P._TRUTH - {"resolution_record_as_free_truth_with_coverage_boundary"}) == set(FAIL_CODES["free_truth_boundary"])
    assert set(P._ANCHOR - {"scored_on_actions_and_deltas_not_echoed_narrative"}) == set(FAIL_CODES["anchor_free_scoring"])
    assert set(P._COMMIT - {"verdict_committed_before_reading_judged_artifact"}) == set(FAIL_CODES["commit_before_comparison"])
    assert set(P._LOSS - {"first_loss_point_routed_to_remediation_owner"}) == set(FAIL_CODES["loss_point_routing"])
    assert set(P._BOUND - {"claim_limited_to_measured_agreement"}) == set(FAIL_CODES["reliability_as_bound"])
    assert set(P._SCREEN - {"deterministic_path_decides_nondeterministic_only_explains"}) == set(FAIL_CODES["deterministic_screening"])


def test_r0_invalid_inputs():
    for k, bad in (("free_truth_boundary", "maybe"), ("anchor_free_scoring", 1),
                   ("commit_before_comparison", None), ("loss_point_routing", True),
                   ("reliability_as_bound", "x"), ("deterministic_screening", 0)):
        r = P.check_attribution_stability("live:r0", **{**GOOD, k: bad})
        assert r.verdict == "flag" and r.code == "TLF.INVALID_INPUT", k


def _check_dim(dim):
    for mode, code in FAIL_CODES[dim].items():
        r = P.check_attribution_stability("live:" + dim, **{**GOOD, dim: mode})
        assert r.verdict == "flag" and r.code == code, (dim, mode, r.code)


def test_r1_free_truth_boundary():
    _check_dim("free_truth_boundary")


def test_r2_anchor_free_scoring():
    _check_dim("anchor_free_scoring")


def test_r3_commit_before_comparison():
    _check_dim("commit_before_comparison")


def test_r4_loss_point_routing():
    _check_dim("loss_point_routing")


def test_r5_reliability_as_bound():
    _check_dim("reliability_as_bound")


def test_r6_deterministic_screening():
    _check_dim("deterministic_screening")


def test_r7_all_good():
    r = P.check_attribution_stability("live:good", **GOOD)
    assert r.verdict == "ok" and r.code == "TLF.ATTRIBUTION_STABILITY_SCORED"


def test_short_circuit_first_red():
    bad = {**GOOD, "free_truth_boundary": "labeled_benchmark_only",
           "anchor_free_scoring": "scored_on_echoed_narrative"}
    r = P.check_attribution_stability("live:sc", **bad)
    assert r.code == "TLF.LABELED_BENCHMARK_ONLY"
    assert r.anchor_free_scoring == "-"


def test_audit_six_fields_fixed():
    j = P.audit({"claim": "live:audit", **GOOD})
    assert j["verdict"] == "ok" and j["code"] == "TLF.ATTRIBUTION_STABILITY_SCORED"
    for k in ("verdict_unchanged", "ambient_still_zero", "never_self_declare_L5"):
        assert j[k] is True
    for k in ("consumed", "is_gate_verdict", "enters_verdict"):
        assert j[k] is False


def test_audit_rejects_non_dict():
    j = P.audit("not-a-dict")
    assert j["verdict"] == "flag" and j["code"] == "TLF.INVALID_INPUT"
    assert j["never_self_declare_L5"] is True and j["consumed"] is False


def test_selfcheck_green():
    sc = P.selfcheck()
    assert sc["all_passed"] is True and sc["n"] == 31
    assert all(sc["checks"].values())


def test_live_checks_pure_memory():
    lc = P.live_checks()
    assert lc["all_passed"] is True and lc["n"] == 31
    assert all(lc["checks"].values())


def test_not_registered_lazy():
    import svagent as S
    assert "three_level_failure_attribution_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/three_level_failure_attribution_gate.py").read_text(encoding="utf-8")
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
    sha8 = hashlib.sha256((ROOT / "svagent/three_level_failure_attribution_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "fc13114f"
