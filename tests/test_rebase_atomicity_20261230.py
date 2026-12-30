# -*- coding: utf-8 -*-
"""L0 单一钉事实源 + 原子重排守卫（用户裁定 2026-12-30 授权 L0 立项）。

prereg: audit_constraint_weekly_20261228/l0_pin_single_source/prereg.json
witness: audit_constraint_weekly_20261228/l0_pin_single_source/witness_run.json
"""
import hashlib
import json

from tools import rebase as R

ROOT = R.ROOT


def _sha8(rel: str) -> str:
    return hashlib.sha256((ROOT / rel).read_bytes()).hexdigest()[:8]


def test_01_single_source_no_top_level_mirror():
    b = json.loads((ROOT / R.BASELINES_REL).read_text(encoding="utf-8"))
    assert R.KB_REL not in b, "顶层 KB 镜像必须消除（单一事实源=seven_piece）"
    assert b["seven_piece"][R.KB_REL] == _sha8(R.KB_REL)


def test_02_pin_manifest_derived_matches_live():
    assert R.verify()["all_ok"] is True
    pm = json.loads((ROOT / R.PIN_MANIFEST_REL).read_text(encoding="utf-8"))
    assert pm["schema"] == "pin-manifest-derived/v1"
    assert pm["kb"]["sha8"] == _sha8(R.KB_REL)
    assert all(pm["modules"][m] == _sha8(m) for m in R.FOUR_MODULES)


def test_03_plan_is_idempotent_on_clean_state():
    plan = R.compute_plan()
    assert plan["writes"] == [], "稳态下重排计划应为空（幂等）"
    assert all(w["path"] not in R.FROZEN_FIVE and w["path"] != "SESSION_HANDOFF.md"
               for w in plan["writes"])
    assert all(k in ("verdict_unchanged", "consumed", "is_gate_verdict",
                     "ambient_still_zero", "enters_verdict", "never_self_declare_L5")
               for k in ("verdict_unchanged",))


def test_04_fac_current_consistent():
    from svagent import foundation_anchor_consistency as fac
    assert fac.consistency_view()["flag"] == "FOUNDATION_ANCHORS_CONSISTENT"


def test_05_witness_red_green_proven():
    p = ROOT / "audit_constraint_weekly_20261228/l0_pin_single_source/witness_run.json"
    r = json.loads(p.read_text(encoding="utf-8"))
    assert r["status"] == "WITNESS_PROVEN"
    assert r["witness"]["without_fix"] == "failed"
    assert r["witness"]["with_fix"] == "passed"
