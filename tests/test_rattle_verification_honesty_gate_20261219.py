# -*- coding: utf-8 -*-
"""§4S742 Rattle 验证诚实性审读探针候选守卫测试。"""
import hashlib
import json
from pathlib import Path

import svagent.rattle_verification_honesty_gate as P

ROOT = Path(__file__).resolve().parent.parent
D = ROOT / "research_rattle_20261219"


def test_prereg_sha_locked():
    sha = hashlib.sha256((D / "prereg.json").read_bytes()).hexdigest()
    assert sha == (D / "prereg.json.sha256").read_text().strip().split()[0]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["locked_before_code"] is True
    assert len(p["verbatim_anchors"]) == 17
    assert p["direction"].startswith("只读体检候选探针")


def test_all_17_anchors_verbatim():
    p = json.loads((D / "prereg.json").read_text())
    text = "\n".join((D / f).read_text(encoding="utf-8")
                     for f in ("README.md", "THREAT_MODEL.md", "THREAT_MODEL_DETAILS.md", "SKILL.md"))
    for a in p["verbatim_anchors"]:
        assert a in text, a


def test_sources_sha_valid():
    s = json.loads((D / "sources.json").read_text())
    assert len(s["sources"]) == 4
    for x in s["sources"]:
        assert hashlib.sha256((D / x["file"]).read_bytes()).hexdigest() == x["sha256"]


def test_commit_sha_pinned():
    s = json.loads((D / "sources.json").read_text())
    assert s["commit_sha"] == "3237c1496bb7566637d2bacf51c67d8c984d4e56"


def test_all_dims_ok_scored():
    j = P.audit({"claim": "a verified program"})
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
                 "trusted_base_explicit": "no_trusted_base",
                 "mir_boundary_honesty": "scope_overclaimed"})
    assert a["first_red"] == "TRUSTED_BASE_EXPLICIT"
    assert a["code"] == P._CODES["TRUSTED_BASE_EXPLICIT"]["no_trusted_base"][0]


def test_disguised_inputs_invalid():
    for bad in ("ok_string", 7, None, True, [], 3.14):
        r = P.check_verification_honesty("x", trusted_base_explicit=bad)
        assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_claim_nonstring_invalid():
    r = P.check_verification_honesty(123)
    assert r.verdict == "flag" and r.code == P._A["invalid"]


def test_out_of_enum_invalid():
    for dim in P._DIMS:
        r = P.audit({"claim": "x", dim.lower(): "WHATEVER"})
        assert r["verdict"] == "flag" and r["code"] == P._A["invalid"]


def test_six_fields_fixed():
    for j in (P.audit({"claim": "x"}),
              P.audit({"claim": "x", "trusted_base_explicit": "no_trusted_base"}),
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
    assert "rattle_verification_honesty_gate" not in str(S._LAZY)


def test_no_live_regression():
    assert not hasattr(P, "live_regression")


def test_no_network_io_spawn():
    src = (ROOT / "svagent/rattle_verification_honesty_gate.py").read_text(encoding="utf-8")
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
    # 探针 sha8 已在深读报告/账本记录，此处锁定当前实现字节前缀
    sha8 = hashlib.sha256((ROOT / "svagent/rattle_verification_honesty_gate.py").read_bytes()).hexdigest()[:8]
    assert sha8 == "eee5044d"
