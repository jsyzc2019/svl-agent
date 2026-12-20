# -*- coding: utf-8 -*-
"""§4S743 EviMem 证据治理审读探针候选守卫测试。"""
import hashlib
import json
from pathlib import Path

import svagent.evimem_evidence_governance_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_evimem_20261219"


def test_prereg_sha_locked():
    sha = hashlib.sha256((D / "prereg.json").read_bytes()).hexdigest()
    assert sha == (D / "prereg.json.sha256").read_text().strip().split()[0]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["locked_before_code"] is True
    assert len(p["verbatim_anchors"]) == 20
    assert p["direction"].startswith("只读体检候选探针")


def test_all_20_anchors_verbatim():
    p = json.loads((D / "prereg.json").read_text())
    blob = (D / "ABS_2612.27408.txt").read_text(encoding="utf-8") + \
           (D / "FULL_TEXT.txt").read_text(encoding="utf-8")
    for a in p["verbatim_anchors"]:
        assert a in blob, a


def test_anchors_final_consistent():
    p = json.loads((D / "prereg.json").read_text())
    af = json.loads((D / "anchors_final.json").read_text())
    assert p["verbatim_anchors"] == af["anchors"] and af["verified"] is True


def test_sources_sha_valid():
    s = json.loads((D / "sources.json").read_text())
    assert len(s["sources"]) == 5
    for x in s["sources"]:
        assert hashlib.sha256((D / x["file"]).read_bytes()).hexdigest() == x["sha256"]


def test_paper_id_pinned():
    p = json.loads((D / "prereg.json").read_text())
    assert p["paper"] == "arXiv:2612.27408v1"


def test_all_dims_ok_scored():
    j = P.audit({"claim": "a memory reuse claim"})
    assert j["verdict"] == "ok" and j["code"] == P._A["ok"]
    assert j["first_red"] == ""


def test_each_failure_mode_code():
    for dim, modes in P._CODES.items():
        kw = dim.lower()
        for mode in modes:
            r = P.audit({"claim": "x", kw: mode})
            assert r["verdict"] == "flag", (dim, mode)
            assert r["code"] == modes[mode][0], (dim, mode, r["code"])
            assert r["first_red"] == dim


def test_first_red_priority():
    a = P.audit({"claim": "x",
                 "two_stage_separation": "storage_equals_authority",
                 "paired_counterfactual": "no_comparator"})
    assert a["first_red"] == "TWO_STAGE_SEPARATION"
    assert a["code"] == P._CODES["TWO_STAGE_SEPARATION"]["storage_equals_authority"][0]


def test_disguised_inputs_invalid():
    for bad in ("ok_string", 7, None, True, [], 3.14):
        r = P.check_evidence_governance("x", two_stage_separation=bad)
        assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_claim_nonstring_invalid():
    r = P.check_evidence_governance(123)
    assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_out_of_enum_invalid():
    for dim in P._DIMS:
        r = P.audit({"claim": "x", dim.lower(): "WHATEVER"})
        assert r["verdict"] == "flag" and r["code"] == P._A["invalid"]


def test_six_fields_fixed():
    for j in (P.audit({"claim": "x"}),
              P.audit({"claim": "x", "two_stage_separation": "single_stage"}),
              P.audit({"claim": 123})):
        for k, v in P._SIX.items():
            assert j[k] is v


def test_selfcheck_green():
    sc = P.selfcheck()
    assert sc["all_passed"] is True and sc["n"] == 24
    assert all(sc["checks"].values())


def test_live_checks_pure_memory():
    lc = P.live_checks()
    assert lc["n"] == 24 and lc["detected"] == 24
    assert lc["flag"] == P._A["ok"]


def test_not_registered_lazy():
    import svagent as S
    assert "evimem_evidence_governance_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/evimem_evidence_governance_gate.py").read_text(encoding="utf-8")
    for tok in ("urllib", "requests", "subprocess", "os.system", "socket", "open("):
        assert tok not in src, tok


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
    sha8 = hashlib.sha256((ROOT / "svagent/evimem_evidence_governance_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "27cc45e2"
