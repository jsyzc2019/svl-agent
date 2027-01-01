# -*- coding: utf-8 -*-
"""OFI 守卫（§4S896，OpenFactory instructions 行机制代码化）。

红→绿见证：audit_openfactory_20261231/witness_run_ofi.json
（阉割 verify_references 存在性检查 → 红臂 DEAD_REFERENCE_FOUND 断言失败）。
"""
from __future__ import annotations

from pathlib import Path

from svagent.openfactory_instructions_gate import (SIX_FIELDS,
                                                   extract_references,
                                                   scan_docs, selfcheck)


def _mk(root: Path, name: str, text: str) -> None:
    (root / name).write_text(text, encoding="utf-8")


def test_01_selfcheck_green():
    r = selfcheck()
    assert r["clean"] and r["flag"] == "OFI_SELFCHECK_GREEN", r


def test_02_dead_path_and_dead_command_found(tmp_path):
    _mk(tmp_path, "BAD.md",
        "see `svagent/nope_missing.py` and run `python3.11 tools/gone.py`\n")
    r = scan_docs(["BAD.md"], tmp_path)
    assert r["status"] == "DEAD_REFERENCE_FOUND", r
    assert len(r["problems"]) == 2, r
    assert {p["kind"] for p in r["problems"]} == {"path", "command"}
    for p in r["problems"]:
        assert p["looked"].startswith("looked for "), p


def test_03_real_refs_clean(tmp_path):
    (tmp_path / "tools").mkdir()
    (tmp_path / "tools" / "real.py").write_text("# real\n", encoding="utf-8")
    _mk(tmp_path, "GOOD.md",
        "use `tools/real.py` and run `python3.11 tools/real.py --x`\n")
    r = scan_docs(["GOOD.md"], tmp_path)
    assert r["status"] == "ALL_REFERENCES_REAL" and r["problems"] == [], r
    # 同路径同行去重为 1 条，且命令引用被识别
    assert r["refs_total"] == 1, r


def test_04_missing_doc_reported_as_problem(tmp_path):
    r = scan_docs(["GONE.md"], tmp_path)
    assert r["status"] == "DEAD_REFERENCE_FOUND", r
    assert r["problems"][0]["kind"] == "doc_missing", r


def test_05_six_fields_constant():
    import tempfile
    root = Path(tempfile.mkdtemp())
    sc = selfcheck()
    assert all(sc[k] is v for k, v in SIX_FIELDS.items()), sc
    for out in (scan_docs(["X.md"], root), scan_docs(["GONE.md"], root)):
        assert out["six_fields"] == SIX_FIELDS, out


def test_06_extraction_is_prefix_whitelisted():
    # 任意路径/外链不在白名单，不误报（false alarm = checker 缺陷）
    refs = extract_references("see `etc/passwd` and `https://x/y/z.md` and `life_kernel/kernel.py`")
    paths = [r["path"] for r in refs]
    assert paths == ["life_kernel/kernel.py"], paths


def test_07_live_agents_md_references_real():
    """真实台账守卫：本仓两份路标文档的全部仓内引用必须真实存在。"""
    root = Path(__file__).resolve().parents[1]
    r = scan_docs(["AGENTS.md", "REPOSITORY_MAP.md"], root)
    assert r["problems"] == [], f"路标文档存在死引用: {r['problems']}"
    assert r["refs_total"] > 50, r
