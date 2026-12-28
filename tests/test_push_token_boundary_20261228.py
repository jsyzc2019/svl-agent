# -*- coding: utf-8 -*-
"""§4S835 守卫：推送认证只用已登记小权限 write PAT，指纹不符即拒、全权限不出域。"""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools import push_incremental as P  # noqa: E402
from tools import sync_via_api as S  # noqa: E402


def test_01_default_token_is_registered_write_scope():
    assert P.TOKEN_FILE == "/root/uploads/1797239083756135096-svl-pat-write.txt"
    assert P.AUTHORIZED_TOKEN_SHA12 == "b37508a257f5"
    raw = Path(P.TOKEN_FILE).read_bytes()
    assert hashlib.sha256(raw).hexdigest()[:12] == P.AUTHORIZED_TOKEN_SHA12
    del raw
    P._assert_authorized_token(P.TOKEN_FILE)


def test_02_refuse_local_only_and_unregistered(tmp_path):
    local_only = "/root/uploads/1796123214251217447-github-svl-all_20261124_112155.txt"
    unregistered = "/root/uploads/1798261156776172844-svl-github-all.txt"
    for p in (local_only, unregistered):
        try:
            P._assert_authorized_token(p)
            assert False, "must refuse non-authorized credential: " + p
        except S.SyncRefused:
            pass
    rogue = tmp_path / "rogue.txt"
    rogue.write_bytes(("gh" + "p_" + "A" * 36).encode("ascii"))
    try:
        P._assert_authorized_token(str(rogue))
        assert False, "must refuse rogue token"
    except S.SyncRefused:
        pass


def test_03_fingerprint_guard_before_read_and_no_plaintext():
    src = (ROOT / "tools/push_incremental.py").read_text(encoding="utf-8")
    assert src.index("_assert_authorized_token(args.token_file)") < src.index("S.read_token(args.token_file)")
    assert "1796123214251217447" not in src and "1798261156776172844" not in src
    for bad in ("print(token", "print(tok)", "write(token", 'token="ghp'):
        assert bad not in src
