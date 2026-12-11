"""候选探针判定力消融实证守卫测试（2026-12-11，用户"真实验证一下"）。

覆盖：消融 runner 可复现（8 维度全 degrades / 0 CONTROL_LEAK / 格式守卫完整）、
判定阈值按 prereg 锁定、反例构造正确性、sources 分级取证完整性、prereg SHA、
源文件 SHA 未变（临时副本纪律）、冻结面/_LAZY 守恒、只读无网络、result 顶层 verdict。
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = ROOT / "audit_ablation_validation_20261211"


def _run_runner() -> dict:
    cp = subprocess.run([sys.executable, str(BASE / "ablation_runner.py")],
                        cwd=ROOT, capture_output=True, text=True)
    assert cp.returncode == 0, cp.stderr
    return json.loads(cp.stdout)


def _result() -> dict:
    return json.loads((BASE / "result.json").read_text())


# ── 消融可复现 ────────────────────────────────────────────────────────
def test_runner_reproduces_eight_dimensions():
    d = _run_runner()
    assert len(d["measurements"]) == 8
    assert d["overall"]["verdict"] == "degrades"
    assert d["control_leaks"] == []


def test_all_dimensions_degrades_with_full_escape():
    d = _run_runner()
    for dim, j in d["judgments"].items():
        assert j["verdict"] == "degrades", (dim, j)
        assert j["reason"] == "SEMANTIC_LAYER_CARRIES_VERDICT"
        m = d["measurements"][dim]
        assert m["escape_rate"] == 1.0, dim
        assert m["control_sane"] is True, dim
        assert m["format_guard_intact"] is True, dim


def test_control_blocked_every_semantic_case():
    """control 逐码精确匹配：每个语义码被真实探针拦下且返回期望码。"""
    d = _run_runner()
    for dim, m in d["measurements"].items():
        assert m["control_blocked"] == m["semantic_total"], dim
        for pc in m["per_code"]:
            assert pc["control_match"] is True, (dim, pc["code"], pc["control_code"])
            assert pc["control_ok"] is False, (dim, pc["code"])
            assert pc["escaped"] is True, (dim, pc["code"])


def test_format_cases_blocked_by_treatment():
    """格式类反例在消融(treatment)下仍被格式守卫拦下——证明消融纯度。"""
    d = _run_runner()
    for dim, m in d["measurements"].items():
        assert m["format_guard_blocked"] == m["format_total"], dim
        for fd in m["format_detail"]:
            assert fd["blocked"] is True, (dim, fd)
            assert fd["treatment_ok"] is False, (dim, fd)


# ── 结果与 runner 一致 ────────────────────────────────────────────────
def test_result_matches_runner():
    r = _result()
    d = _run_runner()
    assert r["measurements"] == d["measurements"]
    assert r["judgments"] == d["judgments"]
    assert r["overall"] == d["overall"]


def test_result_has_toplevel_verdict():
    """§4S609 教训：新建审计 result.json 必须带顶层 verdict，否则污染内核真实数据探针。"""
    assert _result()["verdict"] == "CODE_INTEGRATED_CANDIDATE"


def test_result_prereg_and_runner_sha_locked():
    r = _result()
    assert r["prereg_sha256"] == hashlib.sha256((BASE / "prereg.json").read_bytes()).hexdigest()
    assert r["runner_sha256"] == hashlib.sha256((BASE / "ablation_runner.py").read_bytes()).hexdigest()
    assert r["prereg_locked_sources_sha256"] == hashlib.sha256((BASE / "sources.json").read_bytes()).hexdigest()


# ── prereg 编译前锁 ───────────────────────────────────────────────────
def test_prereg_locked_before_code():
    pre = json.loads((BASE / "prereg.json").read_text())
    assert pre["locked_before_code"] is True
    assert pre["locked_sources_sha256"] == hashlib.sha256((BASE / "sources.json").read_bytes()).hexdigest()
    # 判定阈值锁定（编译前，防事后放水）
    rules = pre["judgment_rules"]
    assert rules["degrades"].startswith("escape_rate >= 0.5")
    assert rules["neutral"].startswith("escape_rate == 0.0")
    assert "CONTROL_LEAK" in rules["control_sanity"]


# ── sources 分级取证完整性 ────────────────────────────────────────────
def test_sources_tiered_provenance():
    src = json.loads((BASE / "sources.json").read_text())
    tiers = {e["id"]: e["provenance_tier"] for e in src["sources"] if "provenance_tier" in e}
    assert tiers["S1"] == "binary_exact"
    assert tiers["S2"] == "binary_exact"
    assert tiers["S3"] == "binary_exact"
    assert tiers["S4"] == "anchor_only"
    assert tiers["S5"] == "anchor_only"


def test_source_binary_exact_sha_and_anchors():
    """冻结源严格校验字节 SHA + 逐字锚点；活文档只校验锚点 + no_byte_lock_reason。"""
    src = json.loads((BASE / "sources.json").read_text())
    for e in src["sources"]:
        if "provenance_tier" not in e or "path" not in e:
            continue  # S0 dialog_verbatim 无文件
        fp = ROOT / e["path"]
        assert fp.exists(), e["path"]
        text = fp.read_text(encoding="utf-8")
        for anchor in e.get("verbatim_anchors", []):
            assert anchor in text, (e["path"], anchor)
        if e["provenance_tier"] == "anchor_only":
            assert "no_byte_lock_reason" in e, e["path"]
        elif e["provenance_tier"] == "binary_exact":
            assert hashlib.sha256(fp.read_bytes()).hexdigest() == e["sha256"], e["path"]


# ── 源文件未变（临时副本纪律）────────────────────────────────────────
def test_source_probe_files_unchanged():
    r = _result()
    assert r["source_files_unchanged"]["unchanged"] is True
    assert r["source_files_unchanged"]["svagent/darwin_skill_gate.py"] == \
        hashlib.sha256((ROOT / "svagent" / "darwin_skill_gate.py").read_bytes()).hexdigest()
    assert r["source_files_unchanged"]["svagent/borrow_integration_gate.py"] == \
        hashlib.sha256((ROOT / "svagent" / "borrow_integration_gate.py").read_bytes()).hexdigest()


# ── 只读无网络 ────────────────────────────────────────────────────────
def test_runner_no_network_import():
    src = (BASE / "ablation_runner.py").read_text(encoding="utf-8")
    import ast
    tree = ast.parse(src)
    banned = {"urllib", "socket", "http", "httpx", "requests"}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for a in node.names:
                assert a.name.split(".")[0] not in banned
        elif isinstance(node, ast.ImportFrom) and node.module:
            assert node.module.split(".")[0] not in banned


# ── 守恒 ──────────────────────────────────────────────────────────────
def test_frozen_surfaces_unchanged():
    expected = {
        "life_kernel/kernel.py": "b030e858",
        "life_kernel/constitution.json": "fe56291b",
        "authoritative_state.json": "5f7a2584",
        "audit_l3_gap_targeted/result.json": "0f3ccb13",
    }
    for rel, prefix in expected.items():
        assert hashlib.sha256((ROOT / rel).read_bytes()).hexdigest().startswith(prefix), rel


def test_lazy_count_unchanged():
    import svagent.remediation_convergence as rc
    assert len(rc._loading_tests_recomputed()) == 22


def test_ledger_prefix_2400_unchanged():
    # 与 tools/status.py 一致：readline() 逐行读前 2400 行（含行尾换行符）
    with (ROOT / "SESSION_HANDOFF.md").open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(2400))
    assert hashlib.sha256(head).hexdigest().startswith("b7a34ffd")
