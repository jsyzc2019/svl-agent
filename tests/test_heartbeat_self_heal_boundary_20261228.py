# -*- coding: utf-8 -*-
"""§4S835-rootfix 守卫：心跳自愈凭据边界默认拒绝 + 调度到期可见性。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "tools/heartbeat_self_heal.py"


def test_01_default_denies_all_credentials():
    from tools import heartbeat_self_heal as H
    assert H.find_token_candidates() == []
    assert H.find_token() == (None, "credential_boundary_default_denied")
    assert H.AUTHORIZED_TOKEN_SHA12 == "b37508a257f5"
    assert H.AUTHORIZED_TOKEN_FILE == "/root/uploads/1797239083756135096-svl-pat-write.txt"


def test_02_authorized_probe_only_registered_write_scope():
    from tools import heartbeat_self_heal as H
    tok, src = H.find_token(allow_authorized_probe=True)
    assert src == "registered_write_scope"
    assert tok and hashlib.sha256(tok.encode("ascii")).hexdigest()[:12] == H.AUTHORIZED_TOKEN_SHA12
    del tok
    assert H.find_token_candidates(allow_authorized_probe=True)[0][1] == "registered_write_scope"
    # 全权限 / 未登记 / 伪造路径一律拒绝（不猜、不试）
    import pytest
    mp = pytest.MonkeyPatch()
    try:
        for bad in ("/root/uploads/1796123214251217447-github-svl-all_20261124_112155.txt",
                    "/root/uploads/1798261156776172844-svl-github-all.txt"):
            mp.setattr(H, "AUTHORIZED_TOKEN_FILE", bad)
            assert H.find_token(allow_authorized_probe=True) == (None, "authorized_token_unavailable")
            assert H.find_token_candidates(allow_authorized_probe=True) == []
    finally:
        mp.undo()


def test_03_default_self_heal_never_networks_or_dispatches(monkeypatch):
    from tools import heartbeat_self_heal as H
    def _boom(*a, **kw):
        raise AssertionError("default self_heal_once must not touch network")
    monkeypatch.setattr(H, "remote_head", _boom)
    monkeypatch.setattr(H, "dispatch_workflow", _boom)
    monkeypatch.setattr(H, "poll_run", _boom)
    out = H.self_heal_once()
    assert out["stall"]["over_threshold"] is True
    assert out["action"] == "ALERT_ONLY"
    assert out["stage"] == "dispatch_not_authorized"
    assert out["allow_remote_probe"] is False and out["allow_dispatch"] is False
    assert out["credential_boundary"] == "default_deny_registered_write_scope_only"
    assert out["dispatch"] is None and out["verification"] is None
    assert out["alert"]["request"] == "请主会话裁定"
    assert out["verdict"] == "GAP_INCONCLUSIVE"
    for k, v in H.EXPECTED_SIX.items():
        assert out.get(k) == v


def test_04_source_no_multipath_enumeration():
    import ast
    src = MOD.read_text(encoding="utf-8")
    tree = ast.parse(src)
    # 只审 AST 可执行字符串常量（剔除注释与 docstring 中对旧漏洞的描述），禁字面不放宽
    docs = set()
    for n in ast.walk(tree):
        if isinstance(n, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and n.body:
            first = n.body[0]
            if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) \
                    and isinstance(first.value.value, str):
                docs.add(id(first.value))
    code = "\n".join(n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)
                     and isinstance(n.value, str) and id(n) not in docs)
    # uploads_github_txt / env_github_token 是 probe_environment 的只计数键名（既有 test_02 锁定），
    # 本身不产生凭据读取；真正禁止的是多路径凭据枚举来源。
    for forbidden in ('glob("*github*.txt")', "git credential", "gh_auth_token",
                      "gh auth token", "git_credential_fill"):
        assert forbidden not in code, "多路径凭据枚举已禁止: " + forbidden
    assert '"Bearer " + token' in src, "保留 _api 的 header 形态但不默认调用"
    assert "AUTHORIZED_TOKEN_SHA12" in src and "find_token_candidates(" in src


def test_05_scheduler_status_exposes_overdue_not_executed():
    from tools import unified_scheduler as US
    view = US.status_view()
    assert "overdue_not_executed" in view and "last_state_ts" in view
    expected = [r for r in US.ROLES
                if view["roles"][r]["due"] and not view["roles"][r]["already_done"]]
    assert view["overdue_not_executed"] == expected
    assert isinstance(view["last_state_ts"], str) and view["last_state_ts"].endswith("Z")
    assert json.dumps(view, ensure_ascii=False)


def test_06_quick_exposes_scheduler_overdue_readonly():
    from tools import status as S
    from tools import unified_scheduler as US
    ok, detail = S.do_quick(verbose=False)
    assert ok is True
    assert detail["scheduler_overdue"]["roles"] == US.status_view()["overdue_not_executed"]
    assert detail["scheduler_overdue"]["last_state_ts"] == US.status_view()["last_state_ts"]


def test_07_user_authorized_dispatch_scoped_to_registered_write_pat():
    from tools import heartbeat_self_heal as H
    from tools import unified_scheduler as US
    assert H.USER_AUTHORIZED_DISPATCH is True
    assert H.AUTHORIZATION_RECEIPT == "audit_self_evolution_rootfix_20261228/dispatch_auth_receipt.json"
    rec = json.loads((ROOT / H.AUTHORIZATION_RECEIPT).read_text(encoding="utf-8"))
    assert rec["result"]["http"] == 204 and rec["result"]["ok"] is True
    assert rec["closure_verification"]["nonce_matches"] is True
    assert rec["token_sha12"] == H.AUTHORIZED_TOKEN_SHA12
    assert US.ROLES["self_heal"]["command"][1:] == [
        "tools/heartbeat_self_heal.py", "--authorized-dispatch"]
    # 授权模式仍严格限定指纹白名单，且默认 CLI 无开关不授权
    assert H.self_heal_once(dry_run=True)["allow_dispatch"] is False
    out = H.self_heal_once(dry_run=True, allow_dispatch=True, allow_remote_probe=True)
    assert out["allow_dispatch"] is True and out["allow_remote_probe"] is True
    assert out["credential_boundary"] == "default_deny_registered_write_scope_only"
    for k, v in H.EXPECTED_SIX.items():
        assert out.get(k) == v
