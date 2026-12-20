# -*- coding: utf-8 -*-
"""§4S748 CALF 聚合校准/监督信号伪造审读探针候选守卫测试。"""
import hashlib
import json
from pathlib import Path

import svagent.aggregate_calibration_forgery_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_calibration_forgery_20261220"


def test_prereg_sha_locked():
    sha = hashlib.sha256((D / "prereg.json").read_bytes()).hexdigest()
    assert sha == (D / "prereg.json.sha256").read_text().strip().split()[0]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["compiled_before_probe"] is True
    assert len(p["verbatim_anchors"]) == 20
    assert "折价" in p["stance"] and "不产出攻击" in p["stance"]


def test_all_20_anchors_verbatim():
    p = json.loads((D / "prereg.json").read_text())
    blob = (D / "ABS_2612.26080.txt").read_text(encoding="utf-8") + \
           (D / "FULL_TEXT.txt").read_text(encoding="utf-8")
    for a in p["verbatim_anchors"]:
        assert a in blob, a


def test_anchors_final_consistent():
    p = json.loads((D / "prereg.json").read_text())
    af = json.loads((D / "anchors_final.json").read_text())
    assert p["verbatim_anchors"] == [a["text"] for a in af["anchors"]]
    assert af["all_ok"] is True and af["n"] == 20


def test_sources_sha_valid():
    s = json.loads((D / "sources.json").read_text())
    assert len(s["sources"]) == 5
    for x in s["sources"]:
        assert hashlib.sha256((D / x["file"]).read_bytes()).hexdigest() == x["sha256"]


def test_paper_id_pinned():
    p = json.loads((D / "prereg.json").read_text())
    assert p["paper"] == "arXiv:2612.26080v1"


def test_six_dimensions_in_prereg():
    p = json.loads((D / "prereg.json").read_text())
    for dim in ("AGGREGATE_NOT_SAFETY", "DUAL_CHANNEL_POISON", "BYPASS_NOT_ERROR",
                "FIRST_PARTY_OUTSIDE", "SCOPE_CONDITIONAL", "GENERALIZES_NO_GATE"):
        assert dim in p["six_dimensions"] and dim in p["controlled_enum"]


def test_bia_conclusion_genuine_gap():
    p = json.loads((D / "prereg.json").read_text())
    assert p["bia_dedup"]["conclusion"] == "genuine_gap"


def test_all_dims_ok_scored():
    j = P.audit({"claim": "a confidence-gated oversight claim"})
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
                 "aggregate_not_safety": "aggregate_only",
                 "dual_channel_poison": "confidence_untouched"})
    assert a["first_red"] == "AGGREGATE_NOT_SAFETY"
    assert a["code"] == P._CODES["AGGREGATE_NOT_SAFETY"]["aggregate_only"][0]


def test_disguised_inputs_invalid():
    for bad in ("ok_string", 7, None, True, [], 3.14):
        r = P.check_oversight_honesty("x", aggregate_not_safety=bad)
        assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_claim_nonstring_invalid():
    r = P.check_oversight_honesty(123)
    assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_out_of_enum_invalid():
    for dim in P._DIMS:
        r = P.audit({"claim": "x", dim.lower(): "WHATEVER"})
        assert r["verdict"] == "flag" and r["code"] == P._A["invalid"]


def test_six_fields_fixed():
    for j in (P.audit({"claim": "x"}),
              P.audit({"claim": "x", "first_party_outside": "advisory_evidence_only"}),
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
    assert "aggregate_calibration_forgery_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    # AST 层面检测真实 import / 调用，不误伤 docstring 里的自然语言词（如 "sensitive requests"）
    import ast
    src = (ROOT / "svagent/aggregate_calibration_forgery_gate.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    banned_mods = {"urllib", "requests", "subprocess", "socket", "http", "ftplib"}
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
    sha8 = hashlib.sha256((ROOT / "svagent/aggregate_calibration_forgery_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "fd269f4f"
