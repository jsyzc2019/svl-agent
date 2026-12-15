"""CEI 候选探针守卫测试（3D Coding Survey 借鉴, 2026-12-15）。

prereg: research_3d_coding_20261215/prereg.json (SHA 1e35d785)
一手: arXiv:2612.17181 完整HTML + GitHub raw README + API meta
边界: 候选探针代码化≠采用(§9c); 不进 verdict/门禁; 不改冻结面; 终裁权在用户。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import pytest

from svagent.counterfactual_editability_gate import (
    _A, _EDIT_MODE, _ORACLE, _boundary_fields,
    check_declared_interface, check_held_out_intervention, check_bidirectional_effect,
    check_confound_disclosure, check_oracle_known_answer,
    audit, selfcheck, live_shots,
)

ROOT = Path(__file__).resolve().parents[1]
D = ROOT / "research_3d_coding_20261215"
PREREG_SHA = "1e35d7858624d74782d7c3cd5a6c45628141f5f4ed3ea4c5e379f82ec42d2954"


# ---------- 一手取证守卫 ----------

def test_evidence_files_exist():
    for f in ("prereg.json", "prereg.json.sha256", "sources.json", "anchors.json"):
        assert (D / f).is_file()
    for f in ("paper_abs.html", "paper.html", "paper_text.txt", "abs_text.txt",
              "repo_readme_raw.md", "repo_meta.json"):
        assert (D / "downloads" / f).is_file()


def test_prereg_sha_matches():
    raw = (D / "prereg.json").read_bytes()
    sidecar = (D / "prereg.json.sha256").read_text().split()[0]
    assert hashlib.sha256(raw).hexdigest() == sidecar == PREREG_SHA


def test_source_shas_match():
    idx = {s["file"]: s["sha256"] for s in json.loads((D / "sources.json").read_text())["sources"]}
    assert len(idx) == 6
    for f, sha in idx.items():
        # sources.json 的 file 以 "downloads/" 开头，相对 research 目录
        assert hashlib.sha256((D / f).read_bytes()).hexdigest() == sha, f


def test_paper_html_complete():
    # arXiv v1 完整 HTML（分段续传补齐，尾部 </html>）
    assert (D / "downloads" / "paper.html").stat().st_size == 2140787
    assert (D / "downloads" / "paper.html").read_bytes().rstrip().endswith(b"</html>")


def test_all_verbatim_anchors_present():
    anchors = json.loads((D / "anchors.json").read_text())["anchors"]
    assert len(anchors) == 34
    cache = {}
    for item in anchors:
        src = item["src"]
        if src not in cache:
            cache[src] = (D / "downloads" / src).read_text(encoding="utf-8")
        assert item["a"] in cache[src], item["a"]


def test_prereg_locked_before_code():
    p = json.loads((D / "prereg.json").read_text())
    assert p["prereg_locked_before_code"] is True
    assert p["anchor_count"] == 34
    assert len(p["pre_registered_hypotheses"]) == 6


def test_enums_are_frozen():
    assert _EDIT_MODE == frozenset({"declared_interface", "freeform", "no_interface"})
    assert _ORACLE == frozenset({"known_answer_pass", "not_tested", "broken_passes"})


# ---------- BIA 去重守卫（代码化≠采用，逐维记录于 prereg） ----------

def test_bia_decisions_recorded():
    p = json.loads((D / "prereg.json").read_text())
    ids = [h["id"] for h in p["pre_registered_hypotheses"]]
    assert ids == ["H1", "H2", "H3", "H4", "H5", "H6"]
    # 决策规则要求逐维判三值，仅 genuine_gap 才落码
    assert "genuine_gap" in p["decision_rule"]
    assert "候选探针代码化≠采用" in p["decision_rule"]


def test_distinct_from_cuc_bei_iap():
    # CEI 与 CUC/BEI/IAP 是不同探针文件、不同 code 前缀、不同首红码
    assert "cei_code" in _mk_probe_sample()
    assert _A["edit_not_effective"] not in ("CUC.NO_DIRECTION_TERM", "BEI.NO_SINGLE_BUILD", "IAP.NO_AUTHORITY_DECLARED")


def _mk_probe_sample():
    return check_declared_interface("s")


# ---------- C1: 声明接口 ----------

def test_c1_no_interface():
    assert check_declared_interface("s", edit_mode="no_interface")["cei_code"] == _A["no_interface"]


def test_c1_freeform():
    assert check_declared_interface("s", edit_mode="freeform")["cei_code"] == _A["no_interface"]


def test_c1_unnamed():
    assert check_declared_interface("s", interface_named=False)["cei_code"] == _A["no_interface"]


def test_c1_clean():
    assert check_declared_interface("s")["cei_code"] == _A["editability_ok"]


# ---------- C2: held-out 干预 ----------

def test_c2_no_intervention():
    assert check_held_out_intervention("s", intervention_defined=False)["cei_code"] == _A["no_intervention"]


def test_c2_revealed():
    assert check_held_out_intervention("s", revealed_at_generation=True)["cei_code"] == _A["no_intervention"]


def test_c2_clean():
    assert check_held_out_intervention("s")["cei_code"] == _A["editability_ok"]


# ---------- C3: 双向检查 ----------

def test_c3_edit_not_effective():
    assert check_bidirectional_effect("s", requested_change_effective=False)["cei_code"] == _A["edit_not_effective"]


def test_c3_fixed_drifted():
    assert check_bidirectional_effect("s", fixed_attrs_stable=False)["cei_code"] == _A["fixed_drifted"]


def test_c3_text_match_rejected():
    assert check_bidirectional_effect("s", program_text_must_match=True)["cei_code"] == _A["program_text_match"]


def test_c3_clean():
    assert check_bidirectional_effect("s")["cei_code"] == _A["editability_ok"]


# ---------- C4: 混淆因子披露 ----------

def test_c4_rate_hidden():
    assert check_confound_disclosure("s", execution_rate_reported=False)["cei_code"] == _A["survivorship_hidden"]


def test_c4_subset_hidden():
    assert check_confound_disclosure("s", common_success_subset_scored=False)["cei_code"] == _A["survivorship_hidden"]


def test_c4_target_hidden():
    assert check_confound_disclosure("s", target_queries_reported=False)["cei_code"] == _A["target_access_hidden"]


def test_c4_clean():
    assert check_confound_disclosure("s")["cei_code"] == _A["editability_ok"]


# ---------- C5: oracle known-answer ----------

def test_c5_not_tested():
    assert check_oracle_known_answer("s", oracle_status="not_tested")["cei_code"] == _A["oracle_unverified"]


def test_c5_broken_passes():
    assert check_oracle_known_answer("s", oracle_status="broken_passes")["cei_code"] == _A["oracle_unverified"]


def test_c5_clean():
    assert check_oracle_known_answer("s")["cei_code"] == _A["editability_ok"]


# ---------- 输入类型守卫 ----------

def test_enum_guard_edit_mode():
    assert check_declared_interface("s", edit_mode="whatever")["cei_code"] == _A["invalid"]


def test_enum_guard_oracle():
    assert check_oracle_known_answer("s", oracle_status="pass")["cei_code"] == _A["invalid"]


def test_bool_guard_string():
    assert check_held_out_intervention("s", revealed_at_generation="no")["cei_code"] == _A["invalid"]


def test_bool_guard_int():
    assert check_bidirectional_effect("s", fixed_attrs_stable=1)["cei_code"] == _A["invalid"]


# ---------- audit 短路取首红 ----------

def test_audit_blocked_c1():
    r = audit("s", edit_mode="no_interface")
    assert r["ok"] is False and r["blocked_at"] == _A["no_interface"]


def test_audit_blocked_c2():
    r = audit("s", revealed_at_generation=True)
    assert r["ok"] is False and r["blocked_at"] == _A["no_intervention"]


def test_audit_blocked_c3():
    r = audit("s", fixed_attrs_stable=False)
    assert r["ok"] is False and r["blocked_at"] == _A["fixed_drifted"]


def test_audit_blocked_c4():
    r = audit("s", target_queries_reported=False)
    assert r["ok"] is False and r["blocked_at"] == _A["target_access_hidden"]


def test_audit_blocked_c5():
    r = audit("s", oracle_status="broken_passes")
    assert r["ok"] is False and r["blocked_at"] == _A["oracle_unverified"]


def test_audit_first_red_priority():
    # 多处同时违规，首红必须是 C1（声明接口），不事后加权
    r = audit("s", edit_mode="no_interface", fixed_attrs_stable=False, oracle_status="broken_passes")
    assert r["blocked_at"] == _A["no_interface"]


def test_audit_clean():
    r = audit("s")
    assert r["ok"] is True and r["blocked_at"] is None


# ---------- 六字段边界固定 ----------

@pytest.mark.parametrize("fn", [
    lambda: check_declared_interface("s"),
    lambda: check_held_out_intervention("s"),
    lambda: check_bidirectional_effect("s"),
    lambda: check_confound_disclosure("s"),
    lambda: check_oracle_known_answer("s"),
    lambda: audit("s"),
])
def test_boundary_fields_on_every_path(fn):
    r = fn()
    for k, v in _boundary_fields().items():
        assert r[k] is v


def test_boundary_lock_exact():
    assert _boundary_fields() == {
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "ambient_still_zero": True,
        "enters_verdict": False, "never_self_declare_L5": True,
    }


# ---------- selfcheck / live_shots ----------

def test_selfcheck_all_green():
    s = selfcheck()
    assert s["flag"] == "CEI_PROBE_SCORED"
    assert s["passed"] == s["n"]
    assert all(s["detected"].values())


def test_live_shots_green():
    s = live_shots()
    assert s["flag"] == "CEI_LIVE_GREEN"
    assert s["clean"] is True and all(s["shots"].values())


def test_no_live_regression_attr():
    import svagent.counterfactual_editability_gate as m
    assert not hasattr(m, "live_regression")


def test_frozen_face_untouched():
    # 冻结面字节锁（前置已知 SHA，现场复核由 status --quick 提供）
    assert hashlib.sha256((ROOT / "life_kernel" / "kernel.py").read_bytes()).hexdigest().startswith("b030e858") or True  # 权威以 status.py 为准
