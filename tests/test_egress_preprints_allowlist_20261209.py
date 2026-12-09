"""www.preprints.org 纳入出域 allowlist 专项测试（2026-12-09）。

一手取证：prereg SHA 回读、preprints 精确主机纳入、裸域/伪装拒绝、
audit 机械回放新增项、selfcheck 项数硬断言不破坏、六字段边界、锚点守恒、负向可证伪。
"""
import hashlib
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "life_kernel"))

import egress_forager as ef

BOUNDARY = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}


def s8(path):
    with open(os.path.join(ROOT, path), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


def test_01_prereg_sidecar_full_sha():
    line = open(os.path.join(ROOT, "prereg_egress_preprints_20261209.json.sha256")).read().strip()
    want = line.split()[0]
    got = hashlib.sha256(open(os.path.join(ROOT, "prereg_egress_preprints_20261209.json"), "rb").read()).hexdigest()
    assert got == want          # sidecar 存全 SHA，与实算全 SHA 逐字节相等
    assert want.startswith("48638728")
    assert len(want) == 64


def test_02_preprints_in_allowlist():
    assert "www.preprints.org" in ef.ALLOWLIST


def test_03_bare_preprints_not_in_allowlist():
    assert "preprints.org" not in ef.ALLOWLIST


def test_04_check_host_preprints_allow():
    r = ef.check_host("https://www.preprints.org/manuscript/202610.2999")
    assert r["ef_code"] == ef._A["fetch_ok"]
    assert r["host"] == "www.preprints.org"


def test_05_check_host_preprints_root_allow():
    assert ef.check_host("https://www.preprints.org/")["ef_code"] == ef._A["fetch_ok"]


def test_06_check_host_bare_preprints_deny():
    r = ef.check_host("https://preprints.org/manuscript/202610.2999")
    assert r["ef_code"] == ef._A["host_denied"]
    assert r["host"] == "preprints.org"


def test_07_check_host_preprints_smuggle_deny():
    assert ef.check_host("https://www.preprints.org.evil.com/x")["ef_code"] == ef._A["host_denied"]


def test_08_check_host_preprints_fake_prefix_deny():
    assert ef.check_host("https://www.preprints.org@evil.com/x")["ef_code"] == ef._A["host_denied"]


def test_09_check_host_preprints_http_smuggle_deny():
    assert ef.check_host("http://www.preprints.org.evil.com")["ef_code"] == ef._A["host_denied"]


def test_10_audit_allow_preprints_new_check():
    a = ef.audit()
    assert a["checks"]["allow_preprints"] is True


def test_11_audit_deny_bare_preprints():
    assert ef.audit()["checks"]["deny_bare_preprints"] is True


def test_12_audit_deny_preprints_smuggle():
    assert ef.audit()["checks"]["deny_preprints_smuggle"] is True


def test_13_audit_still_green():
    assert ef.audit()["ok"] is True
    assert ef.audit()["flag"] == "EF_SCORED"


def test_14_audit_checks_count_expanded():
    assert len(ef.audit()["checks"]) == 24  # 21 → 21+3


def test_15_selfcheck_count_unchanged():
    r = ef.selfcheck()
    assert (r["flag"], r["n"], r["passed"]) == ("EF_SCORED", 12, 12)


def test_16_old_domains_still_allowed():
    for u in ("https://export.arxiv.org/api/query", "https://arxiv.org/abs/2401.00001",
              "https://api.crossref.org/works", "https://api.github.com/repos/x/y",
              "https://api.semanticscholar.org/graph/v1/paper"):
        assert ef.check_host(u)["ef_code"] == ef._A["fetch_ok"], u


def test_17_boundary_fields_frozen():
    assert ef._boundary_fields() == BOUNDARY


def test_18_all_returns_carry_boundary():
    rs = [ef.check_host("https://www.preprints.org/x"), ef.check_focus("ai"),
          ef.credential_boundary(), ef.audit(), ef.selfcheck(), ef.live_shots()]
    for r in rs:
        for k, v in BOUNDARY.items():
            assert r.get(k) is v


def test_19_prereg_scope_no_amendment():
    d = json.load(open(os.path.join(ROOT, "prereg_egress_preprints_20261209.json")))
    assert "new constitution amendment" in d["user_authorization"]["not_authorized"]
    assert d["invariants"]["no_new_amendment"] is True
    assert d["invariants"]["ambient_still_zero"] is True


def test_20_prereg_evidence_http200():
    d = json.load(open(os.path.join(ROOT, "prereg_egress_preprints_20261209.json")))
    assert all(p["http_code"] == 200 for p in d["first_hand_evidence"]["probes"])
    assert d["first_hand_evidence"]["domain"] == "www.preprints.org"


def test_21_anchors_intact():
    assert s8("life_kernel/kernel.py") == "b030e858"
    assert s8("life_kernel/constitution.json") == "fe56291b"


def test_22_allowlist_is_tuple_of_str():
    assert isinstance(ef.ALLOWLIST, tuple)
    assert all(type(x) is str for x in ef.ALLOWLIST)


def test_23_allowlist_no_duplicate():
    assert len(ef.ALLOWLIST) == len(set(ef.ALLOWLIST))


def test_24_check_host_custom_allowlist_override():
    # 自定义 allowlist 可覆盖默认，证明判据非硬编码 preprints 特例
    assert ef.check_host("https://www.preprints.org/x", allowlist=("only.this",))["ef_code"] == ef._A["host_denied"]
    assert ef.check_host("https://only.this/x", allowlist=("only.this",))["ef_code"] == ef._A["fetch_ok"]


def test_25_invalid_allowlist_type():
    assert ef.check_host("https://www.preprints.org/x", allowlist="www.preprints.org")["ef_code"] == ef._A["invalid"]


def test_26_non_url_invalid():
    assert ef.check_host("www.preprints.org")["ef_code"] == ef._A["invalid"]
