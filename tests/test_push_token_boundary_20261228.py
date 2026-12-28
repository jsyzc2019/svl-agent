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


def test_04_workflow_scope_token_only_for_workflow_path_push():
    """§4S837：workflow 路径增量需 workflow scope，默认写 PAT 仍不可越权改 workflow。"""
    assert P.WORKFLOW_TOKEN_FILE == "/root/uploads/1798458002651373901-svl-github-flow.txt"
    assert P.WORKFLOW_TOKEN_SHA12 == "7df3b449f117"
    assert P.WORKFLOW_PATH_PREFIX == ".github/workflows/"
    raw = Path(P.WORKFLOW_TOKEN_FILE).read_bytes()
    assert hashlib.sha256(raw).hexdigest()[:12] == P.WORKFLOW_TOKEN_SHA12
    del raw
    # 默认守卫仍拒绝 workflow token；仅显式 allow_workflow=True 才接受
    try:
        P._assert_authorized_token(P.WORKFLOW_TOKEN_FILE)
        assert False, "workflow token must not be accepted by default push guard"
    except S.SyncRefused:
        pass
    P._assert_authorized_token(P.WORKFLOW_TOKEN_FILE, allow_workflow=True)
    src = (ROOT / "tools/push_incremental.py").read_text(encoding="utf-8")
    assert "any(p.startswith(WORKFLOW_PATH_PREFIX) for p in incremental)" in src
    assert "api = S.GitHubAPI(tok, REPO)  # 必须重建 api" in src
    assert src.index("_assert_authorized_token(args.token_file)") < src.index("S.read_token(args.token_file)")
