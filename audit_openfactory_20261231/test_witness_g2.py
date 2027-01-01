import target_gate as gm
import tempfile
from pathlib import Path


def test_silent_deletion_must_be_detected():
    root = Path(tempfile.mkdtemp())
    (root / "tools").mkdir()
    (root / "tools" / "status.py").write_text("# ok\n", encoding="utf-8")
    (root / "conftest.py").write_text("# ok\n", encoding="utf-8")
    m = {"guards": ["tools/status.py", "conftest.py"], "count": 2}
    assert gm.check_guards(m, root)["status"] == "ALL_PRESENT"
    (root / "conftest.py").unlink()  # 静默删除
    r = gm.check_guards(m, root)
    assert r["status"] == "SILENT_DELETION" and r["missing"] == ["conftest.py"], r
