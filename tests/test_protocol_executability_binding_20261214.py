"""PEB 候选探针守卫测试（Relic 组织级可执行协议借鉴, 2026-12-14）。

prereg: research_relic_20261214/prereg.json (SHA 30916243)
一手: arXiv:2609.32965 摘要 + Relic/Relic-Agent README + 4 文档交叉
边界: 候选探针代码化≠采用(§9c); 不进 verdict/门禁; 不改冻结面; 终裁权在用户。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent.protocol_executability_binding import (
    _A, _ENFORCEMENT, _boundary_fields,
    check_binding_completeness, check_evidence_tied_to_state,
    check_prose_not_predicate, check_block_before_side_effect,
    check_port_revalidation, audit, selfcheck, live_shots,
)

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "research_relic_20261214"
PREREG_SHA = "30916243c5f72f0f86e7b2954a569f34d11fc338cce425eabd956311a8a43129"


# ---------- 一手取证守卫 ----------

def test_evidence_files_exist():
    for f in ("prereg.json", "prereg.json.sha256", "sources.json", "anchors.json"):
        assert (D / f).is_file()
    for f in ("arxiv_abs.html", "arxiv_abstract.txt", "relic_repo.html",
              "relic_repo_readme.txt", "relic_agent_repo_readme.txt",
              "doc_protocol_lifecycle.txt", "doc_governance.txt",
              "doc_environment_porting.txt", "doc_release_scope.txt"):
        assert (D / "downloads" / f).is_file()


def test_prereg_sha_matches():
    raw = (D / "prereg.json").read_bytes()
    sidecar = (D / "prereg.json.sha256").read_text().split()[0]
    assert hashlib.sha256(raw).hexdigest() == sidecar == PREREG_SHA


def test_source_shas_match():
    idx = {s["file"]: s["sha256"] for s in json.loads((D / "sources.json").read_text())["sources"]}
    assert len(idx) == 14
    for f, sha in idx.items():
        assert hashlib.sha256((D / f).read_bytes()).hexdigest() == sha, f


def test_all_verbatim_anchors_present():
    anchors = json.loads((D / "anchors.json").read_text())["anchors"]
    assert len(anchors) == 24
    cache = {}
    for item in anchors:
        src = item["src"]
        if src not in cache:
            cache[src] = (D / "downloads" / src).read_text(encoding="utf-8")
        assert item["a"] in cache[src], item["a"]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["prereg_locked_before_code"] is True
    assert p["anchor_count"] == 24


# ---------- 判据 C1: 四要素绑定完备性 ----------

def test_c1_trigger_unbound():
    assert check_binding_completeness("s", trigger_bound=False)["peb_code"] == _A["binding_incomplete"]


def test_c1_responsibility_unbound():
    assert check_binding_completeness("s", responsible_roles_bound=False)["peb_code"] == _A["binding_incomplete"]


def test_c1_evidence_unbound():
    assert check_binding_completeness("s", required_evidence_bound=False)["peb_code"] == _A["binding_incomplete"]


def test_c1_consequence_unbound():
    assert check_binding_completeness("s", execution_consequence_bound=False)["peb_code"] == _A["binding_incomplete"]


def test_c1_clean():
    assert check_binding_completeness("s")["peb_code"] == _A["binding_ok"]


# ---------- 判据 C2: 证据绑定状态转换 ----------

def test_c2_prose_only():
    assert check_evidence_tied_to_state("s", prose_only=True)["peb_code"] == _A["evidence_not_tied"]


def test_c2_not_tied():
    assert check_evidence_tied_to_state("s", evidence_tied_to_transition=False)["peb_code"] == _A["evidence_not_tied"]


def test_c2_clean():
    assert check_evidence_tied_to_state("s")["peb_code"] == _A["binding_ok"]


# ---------- 判据 C3: 散文非可执行谓词 ----------

def test_c3_prose_no_predicate():
    assert check_prose_not_predicate("s", checklist_prose_only=True)["peb_code"] == _A["prose_not_predicate"]


def test_c3_no_predicate():
    assert check_prose_not_predicate("s", executable_predicate_present=False)["peb_code"] == _A["prose_not_predicate"]


def test_c3_clean():
    assert check_prose_not_predicate("s")["peb_code"] == _A["binding_ok"]


# ---------- 判据 C4: 副作用前阻断不可绕过 ----------

def test_c4_after_effect():
    assert check_block_before_side_effect("s", check_before_mutation=False)["peb_code"] == _A["check_after_effect"]


def test_c4_composed_bypass():
    assert check_block_before_side_effect("s", no_composed_bypass=False)["peb_code"] == _A["composed_bypass"]


def test_c4_notify_requires_no_block_position():
    r = check_block_before_side_effect("s", enforcement_action="notify",
                                       check_before_mutation=False, no_composed_bypass=False)
    assert r["peb_code"] == _A["binding_ok"]


def test_c4_clean():
    assert check_block_before_side_effect("s")["peb_code"] == _A["binding_ok"]


# ---------- 判据 C5: 移植复验 ----------

def test_c5_port_not_revalidated():
    r = check_port_revalidation("s", protocol_loaded_from_package=True,
                                new_env_semantics_changed=True,
                                revalidated_for_new_action_evidence=False)
    assert r["peb_code"] == _A["port_not_revalidated"]


def test_c5_same_env_clean():
    r = check_port_revalidation("s", protocol_loaded_from_package=True,
                                new_env_semantics_changed=False,
                                revalidated_for_new_action_evidence=False)
    assert r["peb_code"] == _A["binding_ok"]


def test_c5_clean():
    assert check_port_revalidation("s")["peb_code"] == _A["binding_ok"]


# ---------- 输入守卫 ----------

def test_enum_guard():
    assert check_block_before_side_effect("s", enforcement_action="ban")["peb_code"] == _A["invalid"]


def test_enum_set_exact():
    assert _ENFORCEMENT == frozenset({"block", "notify", "none"})


def test_bool_guard():
    assert check_binding_completeness("s", trigger_bound="yes")["peb_code"] == _A["invalid"]


def test_int_guard():
    assert check_prose_not_predicate("s", executable_predicate_present=1)["peb_code"] == _A["invalid"]


def test_string_bool_guard_port():
    assert check_port_revalidation("s", new_env_semantics_changed="true")["peb_code"] == _A["invalid"]


# ---------- audit 短路与边界 ----------

@pytest.mark.parametrize("kw,code", [
    ({"trigger_bound": False}, "binding_incomplete"),
    ({"prose_only": True}, "evidence_not_tied"),
    ({"checklist_prose_only": True}, "prose_not_predicate"),
    ({"check_before_mutation": False}, "check_after_effect"),
    ({"no_composed_bypass": False}, "composed_bypass"),
    ({"protocol_loaded_from_package": True, "new_env_semantics_changed": True,
      "revalidated_for_new_action_evidence": False}, "port_not_revalidated"),
])
def test_audit_short_circuits(kw, code):
    r = audit("s", **kw)
    assert r["ok"] is False
    assert r["blocked_at"] == _A[code]


def test_audit_clean():
    r = audit("s")
    assert r["ok"] is True
    assert r["blocked_at"] is None


def test_audit_invalid_propagates():
    r = audit("s", enforcement_action="ban")
    assert r["ok"] is False
    assert r["blocked_at"] == _A["invalid"]


# ---------- 六字段边界 ----------

def test_boundary_fields_locked():
    assert _boundary_fields() == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


def test_every_result_carries_boundary():
    for r in (check_binding_completeness("s"), check_evidence_tied_to_state("s"),
              check_prose_not_predicate("s"), check_block_before_side_effect("s"),
              check_port_revalidation("s"), audit("s")):
        for k, v in _boundary_fields().items():
            assert r[k] is v


# ---------- selfcheck / live ----------

def test_selfcheck_all_detected():
    s = selfcheck()
    assert s["flag"] == "PEB_PROBE_SCORED"
    assert s["passed"] == s["n"]
    assert all(s["detected"].values())


def test_live_all_green():
    v = live_shots()
    assert v["flag"] == "PEB_LIVE_GREEN"
    assert v["clean"] is True
    assert all(v["shots"].values())


def test_selfcheck_does_not_self_declare_green_verdict():
    s = selfcheck()
    assert s["flag"] != "GREEN"
    assert s["enters_verdict"] is False
    assert s["is_gate_verdict"] is False


def test_no_live_regression_symbol():
    import svagent.protocol_executability_binding as m
    assert not hasattr(m, "live_regression")
