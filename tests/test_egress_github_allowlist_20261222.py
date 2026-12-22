"""github.com / raw.githubusercontent.com 纳入出域 allowlist 专项测试（2026-12-22）。

一手授权：用户 2026-12-22 08:37 GMT+8「批准」——回应「是否批准把 github.com +
raw.githubusercontent.com 加入只读 allowlist（hf 维持暂不启用）」。prereg SHA8 9ee22dec。
纪律：只加两个精确主机、裸域/伪装拒绝、既有域与 checks 数量不破坏、六字段、锚点守恒、负向可证伪。
"""
import hashlib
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
NEW_DOMAINS = ("github.com", "raw.githubusercontent.com")


def s8(path):
    with open(os.path.join(ROOT, path), "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


# --- G1: 新域 allow ---
def test_01_github_in_allowlist():
    assert "github.com" in ef.ALLOWLIST


def test_02_raw_githubusercontent_in_allowlist():
    assert "raw.githubusercontent.com" in ef.ALLOWLIST


def test_03_check_host_github_allow():
    for u in ("https://github.com/hypervolve-ai/rsi-compass",
              "https://github.com/"):
        assert ef.check_host(u)["ef_code"] == ef._A["fetch_ok"], u


def test_04_check_host_raw_githubusercontent_allow():
    u = "https://raw.githubusercontent.com/hypervolve-ai/rsi-compass/main/README.md"
    assert ef.check_host(u)["ef_code"] == ef._A["fetch_ok"]


# --- G2: 裸域/伪装 deny ---
def test_05_github_smuggle_deny():
    for u in ("https://github.com.evil.com/x", "http://github.com.evil.com",
              "https://github.com@evil.com/x"):
        assert ef.check_host(u)["ef_code"] == ef._A["host_denied"], u


def test_06_raw_githubusercontent_smuggle_deny():
    for u in ("https://raw.githubusercontent.com.evil.com/x",
              "https://raw.githubusercontent.com@evil.com/x"):
        assert ef.check_host(u)["ef_code"] == ef._A["host_denied"], u


def test_07_hf_still_denied():
    # 用户裁定 hf 维持暂不启用；直连超时 + gated + token 不入仓
    for u in ("https://huggingface.co/api/datasets",
              "https://datasets-server.huggingface.co/"):
        assert ef.check_host(u)["ef_code"] == ef._A["host_denied"], u


# --- G3: 既有域仍 allow ---
def test_08_old_domains_still_allowed():
    for u in ("https://export.arxiv.org/api/query", "https://arxiv.org/abs/2401.00001",
              "https://api.crossref.org/works", "https://api.github.com/repos/x/y",
              "https://api.semanticscholar.org/graph/v1/paper",
              "https://www.preprints.org/manuscript/202610.2999"):
        assert ef.check_host(u)["ef_code"] == ef._A["fetch_ok"], u


# --- G4: checks 数量与结构未破坏 ---
def test_09_audit_checks_count_unchanged():
    assert len(ef.audit()["checks"]) == 24  # 新域只入 ALLOWLIST，不动 audit checks


def test_10_selfcheck_count_unchanged():
    r = ef.selfcheck()
    assert (r["flag"], r["n"], r["passed"]) == ("EF_SCORED", 12, 12)


def test_11_audit_still_green():
    assert ef.audit()["ok"] is True
    assert ef.audit()["flag"] == "EF_SCORED"


def test_12_allowlist_tuple_of_str_no_duplicate():
    assert isinstance(ef.ALLOWLIST, tuple)
    assert all(type(x) is str for x in ef.ALLOWLIST)
    assert len(ef.ALLOWLIST) == len(set(ef.ALLOWLIST))


def test_13_custom_allowlist_override_still_works():
    # 自定义 allowlist 覆盖默认，证明判据非硬编码新域特例
    assert ef.check_host("https://github.com/x", allowlist=("only.this",))["ef_code"] == ef._A["host_denied"]
    assert ef.check_host("https://only.this/x", allowlist=("only.this",))["ef_code"] == ef._A["fetch_ok"]


# --- 边界与锚点 ---
def test_14_boundary_fields_frozen():
    assert ef._boundary_fields() == BOUNDARY


def test_15_all_returns_carry_boundary():
    rs = [ef.check_host("https://github.com/x"), ef.check_focus("ai"),
          ef.credential_boundary(), ef.audit(), ef.selfcheck(), ef.live_shots()]
    for r in rs:
        for k, v in BOUNDARY.items():
            assert r.get(k) is v


def test_16_frozen_anchors_intact():
    assert s8("life_kernel/kernel.py") == "b030e858"
    assert s8("life_kernel/constitution.json") == "fe56291b"


def test_17_prereg_sidecar_full_sha():
    line = open(os.path.join(ROOT, "audit_external/prereg_egress_github_20261222.json.sha256")).read().strip()
    want = line.split()[0]
    got = hashlib.sha256(open(os.path.join(ROOT, "audit_external/prereg_egress_github_20261222.json"), "rb").read()).hexdigest()
    assert got == want
    assert want.startswith("9ee22dec")
