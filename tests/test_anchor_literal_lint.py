import hashlib
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from svagent import anchor_literal_lint as ALL  # noqa: E402

_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def test_01_repo_test_literals_match_live():
    r = ALL.scan("tests")
    assert r["status"] == "CLEAN", r["mismatches"][:5]
    assert r["assertions_checked"] > 0


def test_02_detects_stale_literal(tmp_path):
    mod = tmp_path / "m.py"
    mod.write_text("x = 1\n", encoding="utf-8")
    live = hashlib.sha256(mod.read_bytes()).hexdigest()[:8]
    stale = "00000000" if live != "00000000" else "11111111"
    (tmp_path / "test_x.py").write_text(
        'def f():\n'
        f'    assert sha8("m.py") == "{stale}"\n'
        f'    assert assertEqual(_sha8("m.py"), "{live}") is None\n', encoding="utf-8")
    r = ALL.scan(str(tmp_path), base=str(tmp_path))
    assert r["status"] == "STALE_ANCHORS"
    assert r["mismatches"] and r["mismatches"][0]["written"] == stale


def test_03_fixed_literal_is_clean(tmp_path):
    mod = tmp_path / "m2.py"
    mod.write_text("y = 2\n", encoding="utf-8")
    live = hashlib.sha256(mod.read_bytes()).hexdigest()[:8]
    (tmp_path / "test_y.py").write_text(
        f'def f():\n    assert sha8("m2.py") == "{live}"\n', encoding="utf-8")
    r = ALL.scan(str(tmp_path), base=str(tmp_path))
    assert r["status"] == "CLEAN" and r["mismatches"] == []


def test_04_boundary_six_fields_constant():
    assert ALL._SIX == _SIX
    assert ALL.selfcheck()["verdict_unchanged"] is True
