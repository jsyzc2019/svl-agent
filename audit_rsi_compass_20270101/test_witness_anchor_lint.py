import hashlib
import tempfile
from pathlib import Path

import target_gate as ALL


def test_stale_anchor_literal_is_caught():
    with tempfile.TemporaryDirectory() as td:
        p = Path(td)
        (p / "m.py").write_text("x = 1\n", encoding="utf-8")
        live = hashlib.sha256((p / "m.py").read_bytes()).hexdigest()[:8]
        stale = "00000000" if live != "00000000" else "11111111"
        (p / "test_x.py").write_text(
            f'def f():\n    assert sha8("m.py") == "{stale}"\n', encoding="utf-8")
        r = ALL.scan(str(p), base=str(p))
        assert r["status"] == "STALE_ANCHORS", r
        assert r["mismatches"], r
