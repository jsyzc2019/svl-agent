"""scorer_specific_metamorphic_probe 只读探针回归测试（2026-12-03 Safari 第一百零七轮）。

纪律：不进判定、不注册_LAZY、token真值0；只验探针自身可证伪性与边界。
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "svagent"))
import scorer_specific_metamorphic_probe as sane


BOUNDARY = {
    "verdict_unchanged": True, "consumed": False,
    "is_gate_verdict": False, "ambient_still_zero": True,
    "enters_verdict": False, "never_self_declare_L5": True,
}


def test_selfcheck_all_green():
    r = sane.selfcheck()
    assert r["flag"] == "SANE_PROBE_SCORED"
    assert r["passed"] == r["n"] == 14
    assert all(r["detected"].values())


@pytest.mark.parametrize("key", list(BOUNDARY))
def test_selfcheck_boundary(key):
    r = sane.selfcheck()
    assert r[key] is BOUNDARY[key]


def test_all_check_codes_present():
    want = {
        "invalid",
        "recipes_scorer_specific", "recipes_generic",
        "recipes_auto_derived", "recipes_hand_authored",
        "recipe_intent_checked", "recipe_intent_blind",
        "instance_realizes_relation", "instance_relation_broken",
        "inventory_grows", "inventory_static",
        "deficiencies_detected", "deficiencies_missed",
        "ranking_aligned", "ranking_unvalidated",
    }
    assert want <= set(sane._A)
    for key in want:
        assert sane._A[key][0].startswith("SANE.")


@pytest.mark.parametrize("fn,args", [
    (sane.check_scorer_specific, ("s", True, False)),
    (sane.check_auto_derived, ("s", True, True)),
    (sane.check_instance_relation, ("s", True, False)),
    (sane.check_inventory_growth, ("s", True, False)),
    (sane.check_deficiencies, ("s", True, False)),
    (sane.check_ranking_alignment, ("s", True, False)),
])
def test_gap_codes(fn, args):
    v = fn(*args)
    assert v.sane_code != "SANE.INVALID_INPUT"
    assert v.sane_code not in sane._GOOD_CODES
    d = v.as_dict()
    for k, val in BOUNDARY.items():
        assert d[k] is val


@pytest.mark.parametrize("fn,args", [
    (sane.check_recipe_intent, ("s", True, "maybe")),
    (sane.check_recipe_intent, ("s", True, "partial")),
    (sane.check_recipe_intent, ("s", 1, "yes")),
])
def test_enum_invalid(fn, args):
    assert fn(*args).sane_code == "SANE.INVALID_INPUT"


def test_no_is_gap_not_invalid():
    assert sane.check_recipe_intent("s", True, "no").sane_code == "SANE.RECIPE_INTENT_BLIND"
    assert sane.check_recipe_intent("s", True, "yes").sane_code == "SANE.RECIPE_INTENT_CHECKED"


def test_int_as_bool_rejected():
    assert sane.check_scorer_specific("s", 1, True).sane_code == "SANE.INVALID_INPUT"


def test_audit_boundary():
    r = sane.audit("s", capability_identified=True, recipes_tailored=False)
    assert r["ok"] is False
    assert "V1_scorer_specific" in r["gaps"]
    for k, val in BOUNDARY.items():
        assert r[k] is val
    assert r["flag"] == "SANE_SCORED"


def test_audit_clean():
    r = sane.audit("s")
    assert r["ok"] is True
    assert r["gaps"] == []


def test_no_all_passed_key():
    assert "all_passed" not in sane.selfcheck()
    assert "all_passed" not in sane.audit("s")


# --- P2 跨 PYTHONHASHSEED 稳健性守护(2026-12-04,承§4S462评估V2补强) ---
# 实测 seed=0/1/2/42 下 selfcheck flag 恒定,固化为可证伪回归保护。
@pytest.mark.parametrize("seed", ["0", "1", "2", "42"])
def test_hashseed_invariance(seed):
    import os
    import sys
    import subprocess
    code = (
        "import sys; sys.path.insert(0,'svagent');"
        "import scorer_specific_metamorphic_probe as m;"
        "print(m.selfcheck()['flag'])"
    )
    env = dict(os.environ)
    env["PYTHONHASHSEED"] = seed
    out = subprocess.check_output([sys.executable, "-c", code], cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))), env=env)
    assert out.decode().strip() == "SANE_PROBE_SCORED"
