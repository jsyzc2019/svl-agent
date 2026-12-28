# -*- coding: utf-8 -*-
"""§4S835/§4S837 守卫：已登记 GitHub PAT 仅本地内存校验（不进大模型/不入仓/不联网/不拼接）。"""
from __future__ import annotations

import ast
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import local_credential_check as C  # noqa: E402

SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}
_PREFIX = "gh" + "p_"


def _fake_token(seed: str) -> bytes:
    return (_PREFIX + hashlib.sha256(seed.encode("utf-8")).hexdigest()[:36]).encode("ascii")


def _six_ok(obj: dict) -> bool:
    return obj.get("verdict") == "GAP_INCONCLUSIVE" and all(obj.get(k) == v for k, v in SIX.items())


def test_01_live_uploads_metadata_only():
    r = C.check()
    assert r["schema"] == C.SCHEMA and _six_ok(r)
    assert r["auto_adopt_allowed"] is False and r["auto_accepted"] is False
    assert len(r["checked"]) == 3
    assert {c["role"] for c in r["checked"]} == {"full_scope", "write_scope", "workflow_scope"}
    assert any(c["sha12"] == "7df3b449f117" for c in r["checked"])
    assert r["all_registered_ok"] is True
    assert all(c["present"] and c["sha12_match"] and c["shape_ok"]
               and c["bytes_match"] and c["mode_ok"] and c["outside_workspace"]
               for c in r["checked"])
    assert r["leak_guard"] == {"plaintext_emitted": False, "network_called": False,
                               "concatenated": False, "written_to_workspace": False}
    assert r["scan_coverage"]
    text = json.dumps(r, ensure_ascii=False)
    assert _PREFIX not in text and C._TOKEN_LIKE.search(text) is None
    # 未登记候选如实列出，不静默丢弃
    assert isinstance(r["unregistered_candidates"], list)


def test_02_cli_outputs_only_metadata(tmp_path):
    import subprocess
    r = subprocess.run([sys.executable, "tools/local_credential_check.py"],
                       cwd=str(ROOT), capture_output=True, text=True, timeout=60)
    assert r.returncode == 0, r.stderr[-300:]
    obj = json.loads(r.stdout)
    assert _six_ok(obj) and obj["all_registered_ok"] is True
    assert _PREFIX not in r.stdout


def test_03_synthetic_registry_positive_and_negative(tmp_path, monkeypatch):
    tok = _fake_token("synthetic-1")
    f = tmp_path / "registered.txt"
    f.write_bytes(tok)
    os.chmod(f, 0o600)
    spec = {"role": "full_scope", "filename": "registered.txt",
            "sha12": hashlib.sha256(tok).hexdigest()[:12], "bytes": len(tok)}
    monkeypatch.setattr(C, "REGISTERED", (spec,))
    monkeypatch.setattr(C, "DEFAULT_UPLOADS", tmp_path)
    ok = C.check(tmp_path)
    assert ok["all_registered_ok"] is True and ok["checked"][0]["mode_ok"] is True

    # 指纹不符 → 不放行
    f.write_bytes(_fake_token("synthetic-2"))
    os.chmod(f, 0o600)
    assert C.check(tmp_path)["all_registered_ok"] is False

    # 权限过宽 → mode_ok=False（即使指纹匹配）
    f.write_bytes(tok)
    os.chmod(f, 0o644)
    bad = C.check(tmp_path)
    assert bad["checked"][0]["sha12_match"] is True and bad["checked"][0]["mode_ok"] is False
    assert bad["all_registered_ok"] is False

    # 文件缺失 → present=False
    f.unlink()
    assert C.check(tmp_path)["checked"][0]["present"] is False


def test_04_refuse_workspace_and_plaintext_leak(tmp_path):
    try:
        C._assert_safe_uploads(ROOT / "life_kernel")
        assert False, "must refuse /workspace subdir"
    except ValueError:
        pass
    try:
        C._assert_no_plaintext({"leak": _PREFIX + "A" * 36})
        assert False, "must refuse token-like plaintext"
    except C.LeakGuardError:
        pass


def test_05_source_is_readonly_offline_no_spawn():
    src = (ROOT / "tools/local_credential_check.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    imports = set()
    for n in ast.walk(tree):
        if isinstance(n, ast.Import):
            imports.update(a.name.split(".")[0] for a in n.names)
        elif isinstance(n, ast.ImportFrom) and n.module:
            imports.add(n.module.split(".")[0])
    assert not (imports & {"socket", "urllib", "requests", "http", "subprocess", "ftplib"})
    assert "open(" not in src and ".write_text" not in src and ".write_bytes" not in src
    assert "read_bytes" in src and "_assert_no_plaintext" in src
