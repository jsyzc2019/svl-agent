import target_gate as ofi


def test_dead_reference_must_be_found():
    import tempfile
    from pathlib import Path
    root = Path(tempfile.mkdtemp())
    (root / "BAD.md").write_text("see `svagent/nope_missing.py`\n", encoding="utf-8")
    r = ofi.scan_docs(["BAD.md"], root)
    assert r["status"] == "DEAD_REFERENCE_FOUND", r
    assert len(r["problems"]) == 1 and r["problems"][0]["ref"] == "svagent/nope_missing.py", r
