# -*- coding: utf-8 -*-
"""§4S738 ExperienceCompiler 实例-接地纪律候选探针守卫测试。"""
import hashlib
import json
from pathlib import Path

import svagent.experience_compiler_grounding_gate as E

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_experiencecompiler_20261219"
SUBJ = {"experience_instance": {"instruction": "schedule", "initial_workspace": {},
                                "executed_trace": [], "final_workspace": {}}}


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
    text = (D / "METHOD_2612.22033.txt").read_text(encoding="utf-8") \
        + (D / "ABS_2612.22033.txt").read_text(encoding="utf-8") \
        + (D / "FULL_TEXT.txt").read_text(encoding="utf-8")
    for a in p["verbatim_anchors"]:
        assert a in text, a


def test_sources_sha_valid():
    s = json.loads((D / "sources.json").read_text())
    assert len(s["sources"]) == 5
    for x in s["sources"]:
        assert hashlib.sha256((D / x["path"]).read_bytes()).hexdigest() == x["sha256"]


def test_all_dims_ok_scored():
    j = E.judge(SUBJ)
    assert j["ok"] is True and j["flag"] == E.FLAG and j["code"] == E.FLAG


def test_each_failure_mode_code():
    for dim, modes in E._ENUM.items():
        for m in modes[1:]:
            r = E.judge(SUBJ, modes={dim: m})
            assert r["ok"] is False and r["code"] == "EC." + dim + "_" + m.upper()
            assert r["first_failure"] == dim


def test_audit_first_failure_priority():
    a = E.audit(SUBJ, modes={"VERIFIED_INSTANCE": "failed_compiled",
                             "SOURCE_LINKAGE": "link_dropped"})
    assert a["first_failure"] == "VERIFIED_INSTANCE"
    assert a["passed"] == 4 and a["total"] == 6


def test_disguised_inputs_invalid():
    for bad in ("artifact_string", 7, None, True, [], 3.14):
        assert E.judge(bad)["code"] == E.INVALID


def test_out_of_enum_mode_invalid():
    for dim in E._ENUM:
        r = E.judge(SUBJ, modes={dim: "WHATEVER"})
        assert r["ok"] is False and r["code"] == E.INVALID


def test_six_fields_fixed():
    for j in (E.judge(SUBJ), E.judge(SUBJ, modes={"SOURCE_LINKAGE": "link_dropped"})):
        for k, v in E.SIX_FIELDS.items():
            assert j[k] is v


def test_selfcheck_green():
    sc = E.selfcheck()
    assert sc["failed"] == [] and sc["passed"] == sc["total"] == 35
    assert sc["flag"] == "SCG_SELFCHECK_GREEN"


def test_live_checks_pure_memory():
    lc = E.live_checks()
    assert lc["passed"] == lc["total"] == 32
    assert lc["flag"] == E.FLAG


def test_not_registered_lazy():
    import svagent as S
    assert "experience_compiler_grounding_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(E, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/experience_compiler_grounding_gate.py").read_text(encoding="utf-8")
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
