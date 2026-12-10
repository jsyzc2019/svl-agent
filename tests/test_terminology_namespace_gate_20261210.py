"""TNG 术语命名空间门控探针守卫测试（§4S589 借鉴项机制代码化）。

一手：arXiv:2605.14164v1 Benchmarking-Cultures abs 逐字，见
audit_external/safari_terminology_namespace_20261210/。
纪律：不注册 _LAZY、不注册现场回归钩子、不误触加载计数探针(22)、六字段固定、
纯只读无网络、冻结面零漂移。用标准 import（避开加载计数探针的双字面串命中坑）。
"""
from __future__ import annotations

import hashlib
from pathlib import Path

import pytest

from svagent import terminology_namespace_gate as tng

ROOT = Path(__file__).resolve().parents[1]

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def _sha8(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


# ---- 六类门控语义 ----
def test_t1_narrative_namespace():
    assert tng.check_narrative_drift("t", namespace="autonomy", narrative_dependent=True, namespace_declared=False)["tng_code"] == "TNG.NARRATIVE_DRIFT"
    assert tng.check_narrative_drift("t", namespace="mechanism", namespace_declared=True)["tng_code"] == "TNG.NAMESPACE_EXPLICIT"
    assert tng.check_narrative_drift("t", narrative_dependent=False, namespace_declared=False)["tng_code"] == "TNG.NAMESPACE_EXPLICIT"


def test_t2_comparability():
    assert tng.check_comparability("t", terminology_diverges=True, mapped_to_shared_signal=False)["tng_code"] == "TNG.FALSE_COMPARABILITY"
    assert tng.check_comparability("t", terminology_diverges=True, mapped_to_shared_signal=True)["tng_code"] == "TNG.MAPPED_COMPARABLE"
    assert tng.check_comparability("t", terminology_diverges=False)["tng_code"] == "TNG.MAPPED_COMPARABLE"


def test_t3_label_clarity():
    assert tng.check_label_clarity("t", label_vague=True, disambiguated=False)["tng_code"] == "TNG.VAGUE_LABEL"
    assert tng.check_label_clarity("t", label_vague=True, disambiguated=True)["tng_code"] == "TNG.LABEL_DISAMBIGUATED"
    assert tng.check_label_clarity("t")["tng_code"] == "TNG.LABEL_DISAMBIGUATED"


def test_t4_construct_validity():
    assert tng.check_construct_validity("t", construct_demeaned=True, claims_agi_progress=True)["tng_code"] == "TNG.CONSTRUCT_DEMEANED"
    assert tng.check_construct_validity("t", construct_demeaned=True, claims_agi_progress=False)["tng_code"] == "TNG.CONSTRUCT_RESPECTED"
    assert tng.check_construct_validity("t")["tng_code"] == "TNG.CONSTRUCT_RESPECTED"


def test_t5_scope_alignment():
    assert tng.check_scope_alignment("t", broad_claim=True, narrow_eval=True, scope_disclosed=False)["tng_code"] == "TNG.SCOPE_MISMATCH"
    assert tng.check_scope_alignment("t", broad_claim=True, narrow_eval=True, scope_disclosed=True)["tng_code"] == "TNG.SCOPE_ALIGNED"
    assert tng.check_scope_alignment("t")["tng_code"] == "TNG.SCOPE_ALIGNED"


def test_t6_publisher_number():
    assert tng.check_publisher_number_discount("t", publisher_pct_in_verdict=True)["tng_code"] == "TNG.PUBLISHER_NUMBER_ADOPTED"
    assert tng.check_publisher_number_discount("t")["tng_code"] == "TNG.PUBLISHER_NUMBER_DISCOUNTED"


# ---- 伪装输入一律 INVALID_INPUT ----
@pytest.mark.parametrize("fn,kw", [
    (tng.check_comparability, {"mapped_to_shared_signal": 1}),
    (tng.check_label_clarity, {"label_vague": 1}),
    (tng.check_label_clarity, {"label_vague": "yes"}),
    (tng.check_construct_validity, {"claims_agi_progress": 1}),
    (tng.check_scope_alignment, {"scope_disclosed": 1}),
    (tng.check_publisher_number_discount, {"publisher_pct_in_verdict": 1}),
    (tng.check_narrative_drift, {"namespace_declared": "True"}),
])
def test_bool_disguise_rejected(fn, kw):
    assert fn("t", **kw)["tng_code"] == "TNG.INVALID_INPUT"


def test_enum_disguise_rejected():
    assert tng.check_narrative_drift("t", namespace="maybe")["tng_code"] == "TNG.INVALID_INPUT"
    assert tng.check_narrative_drift("t", namespace="MECHANISM")["tng_code"] == "TNG.INVALID_INPUT"


# ---- audit 聚合 ----
def test_audit_clean_and_gaps():
    r = tng.audit("clean")
    assert r["ok"] is True and r["gaps"] == [] and r["flag"] == "TNG_SCORED"
    bad = tng.audit("bad", namespace_declared=False, mapped_to_shared_signal=False,
                    label_vague=True, disambiguated=False, construct_demeaned=True,
                    claims_agi_progress=True, broad_claim=True, narrow_eval=True,
                    scope_disclosed=False, publisher_pct_in_verdict=True)
    assert bad["ok"] is False
    assert set(bad["gaps"]) == {"T1_narrative", "T2_comparability", "T3_label",
                                "T4_construct", "T5_scope", "T6_publisher_num"}


def test_audit_invalid_short_circuits():
    r = tng.audit("inv", label_vague=1)
    assert r["ok"] is False
    assert r["checks"]["T3_label"]["tng_code"] == "TNG.INVALID_INPUT"


# ---- 六字段边界固定 ----
def test_boundary_fields_fixed():
    for r in (tng.audit("t"), tng.selfcheck(), tng.live_shots()):
        for k, v in BOUNDARY.items():
            assert r[k] is v


def test_flag_not_self_declare():
    r = tng.audit("t")
    assert r["flag"] == "TNG_SCORED"
    assert "GREEN" not in r["flag"] and "L5" not in r["flag"]


# ---- 可证伪：selfcheck + live ----
def test_selfcheck_all_green():
    s = tng.selfcheck()
    assert s["flag"] == "TNG_PROBE_SCORED"
    assert s["passed"] == s["n"] == 16
    assert all(s["detected"].values())


def test_live_shots_all_green():
    l = tng.live_shots()
    assert l["flag"] == "TNG_LIVE_GREEN"
    assert l["clean"] is True and all(l["shots"].values())


# ---- 守恒：不注册 _LAZY、不误触加载计数、冻结面 ----
def test_lazy_count_unchanged():
    import svagent
    assert len(svagent._LAZY) == 279
    assert "terminology_namespace_gate" not in svagent._LAZY
    src = (ROOT / "svagent" / "terminology_namespace_gate.py").read_text(encoding="utf-8")
    assert "def live_regression" not in src


def test_loading_probe_not_triggered():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_frozen_anchors_unchanged():
    assert _sha8("life_kernel/kernel.py") == "b030e858"
    assert _sha8("svagent/mechanism_selfcheck.py") == "38de9b64"
    assert _sha8("audit_l3_gap_targeted/result.json") == "0f3ccb13"
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest()[:8] == "b7a34ffd"


def test_probe_source_readonly_no_network():
    src = (ROOT / "svagent" / "terminology_namespace_gate.py").read_text(encoding="utf-8")
    assert "urllib" not in src and "socket" not in src and "requests" not in src
    assert "subprocess" not in src and "open(" not in src.replace("#", "")


def test_prereg_and_anchor_sha_consistent():
    import json
    d = ROOT / "audit_external" / "safari_terminology_namespace_20261210"
    p = json.loads((d / "prereg.json").read_text(encoding="utf-8"))
    assert hashlib.sha256(json.dumps({k: v for k, v in p.items() if k != "sha256"},
                                     ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:16] == "773de6acf80ca338"
    a = json.loads((d / "primary_anchors.json").read_text(encoding="utf-8"))
    assert a["sources"]["METRICS"]["sha256"][:16] == "4f58458cac2a952c"
