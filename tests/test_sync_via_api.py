"""库内常驻同步工具测试（§4S186/§4S188，prereg da09f3ef… 编译产物）。

重点：证明双闸门是真闸门而非摆设——would_lose/自检非绿/缺文件/SHA 错配/HEAD 错配
全部 REFUSED；dry-run 零写入；零凭证硬编码。用假 API 注入，不联网不写远端。
"""
import base64
import hashlib
import json
import pathlib

import pytest

from tools.sync_via_api import (
    SyncRefused, git_blob_sha, read_token, fetch_remote_ledgers,
    build_entries, plan_sync, execute_sync,
)


class FakeGuardVerdict:
    def __init__(self, flag="SYNC_PLAN_SAFE"):
        self.flag = flag
        self.one_page = "SYNC_PLAN_GUARD:test/%s" % flag


class FakeSelfCheck:
    def __init__(self, flag="LIVE_SELFCHECK_GREEN", violations=()):
        self.flag = flag
        self.boundary_violations = tuple(violations)


class FakeAPI:
    """可注入的假 GitHub API。记录写操作次数以证明 dry-run 零写入。"""
    def __init__(self, ledger_text=None, guard_verdict=None, selfcheck=None,
                 head="a" * 40, blob_sha_override=None, final_head=None):
        self.ledger_text = ledger_text or ""
        self.guard_verdict = guard_verdict or FakeGuardVerdict()
        self.selfcheck = selfcheck or FakeSelfCheck()
        self.head_sha = head
        self.final_head = final_head or head
        self.blob_sha_override = blob_sha_override
        self.writes = []
        self.tree_map = {"life_kernel/data/base_beat_log.jsonl": "b" * 40,
                         "README.md": "c" * 40}
        # 打桩 svagent 调用
        self._orig_guard = None
        self._orig_selfcheck = None

    def head(self):
        return {"sha": self.head_sha, "commit": {"tree": {"sha": "t" * 40}}}

    def tree(self, sha):
        return {"tree": [{"path": p, "sha": s} for p, s in self.tree_map.items()]}

    def blob(self, sha):
        # 真实 GitHubAPI.blob 返回 base64 解码后的 bytes
        return base64.b64decode(base64.b64encode(self.ledger_text.encode()))

    def create_blob(self, raw):
        self.writes.append("blob")
        return {"sha": self.blob_sha_override or git_blob_sha(raw)}

    def create_tree(self, base_tree, items):
        self.writes.append("tree")
        return {"sha": "nt" * 20}

    def create_commit(self, message, tree, parents):
        self.writes.append("commit")
        return {"sha": "d" * 40, "parents": [{"sha": p} for p in parents]}

    def patch_ref(self, sha):
        self.writes.append("patch")
        # 真实场景：PATCH 成功后 main 指向新 commit；除非显式构造 HEAD 错配
        if self.final_head == self.head_sha:
            self.head_sha = sha
        return {}

    def final_head(self):
        return {"sha": self.final_head}


def _stub(monkeypatch, api):
    """把 plan_sync 内部的守卫/自检调用替换为注入桩。"""
    import svagent.heartbeat_observable_crosscheck as hc
    import svagent as sv
    monkeypatch.setattr(hc, "check_sync_plan_guard",
                        lambda push_entries, remote: api.guard_verdict)
    monkeypatch.setattr(sv, "run_mechanism_selfcheck", lambda: api.selfcheck)


def test_git_blob_sha_matches_git_hash_object(tmp_path):
    """git_blob_sha 与 git hash-object 对拍（若本机有 git）。"""
    raw = b"hello\n"
    expect = hashlib.sha1(b"blob 6\0" + raw).hexdigest()
    assert git_blob_sha(raw) == expect


def test_build_entries_missing_file_refused(tmp_path):
    with pytest.raises(SyncRefused, match="不存在"):
        build_entries(["missing.txt"], str(tmp_path))


def test_build_entries_reads_bytes(tmp_path):
    (tmp_path / "a.txt").write_text("abc", encoding="utf-8")
    entries = build_entries(["a.txt"], str(tmp_path))
    assert entries == [("a.txt", b"abc")]


def test_fetch_remote_ledgers_filters_path(tmp_path):
    api = FakeAPI(ledger_text="run=1")
    out = fetch_remote_ledgers(api, api.tree_map)
    assert list(out) == ["life_kernel/data/base_beat_log.jsonl"]
    assert out["life_kernel/data/base_beat_log.jsonl"] == "run=1"


def test_plan_sync_safe_path(tmp_path, monkeypatch):
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    api = FakeAPI()
    _stub(monkeypatch, api)
    plan = plan_sync(api, ["README.md"], str(tmp_path))
    assert plan["guard"].flag == "SYNC_PLAN_SAFE"
    assert plan["head"] == "a" * 40
    assert api.writes == []  # 规划阶段零写入


def test_plan_sync_guard_refused(tmp_path, monkeypatch):
    """闸门2：守卫非 SAFE 必须 REFUSED——证明是真闸门。"""
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    api = FakeAPI(guard_verdict=FakeGuardVerdict("SYNC_PLAN_WOULD_LOSE"))
    _stub(monkeypatch, api)
    with pytest.raises(SyncRefused, match="闸门2"):
        plan_sync(api, ["README.md"], str(tmp_path))


def test_plan_sync_selfcheck_refused(tmp_path, monkeypatch):
    """闸门1：自检非 GREEN 必须 REFUSED。"""
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    api = FakeAPI(selfcheck=FakeSelfCheck("LIVE_SELFCHECK_RED"))
    _stub(monkeypatch, api)
    with pytest.raises(SyncRefused, match="闸门1"):
        plan_sync(api, ["README.md"], str(tmp_path), require_selfcheck=True)


def test_plan_sync_selfcheck_violation_refused(tmp_path, monkeypatch):
    """闸门1：GREN 但边界违规也必须 REFUSED。"""
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    api = FakeAPI(selfcheck=FakeSelfCheck("LIVE_SELFCHECK_GREEN", ["bad"]))
    _stub(monkeypatch, api)
    with pytest.raises(SyncRefused, match="闸门1"):
        plan_sync(api, ["README.md"], str(tmp_path), require_selfcheck=True)


def test_execute_sync_blob_sha_mismatch_refused(tmp_path, monkeypatch):
    """blob SHA 对拍失败必须 REFUSED，且不继续 commit/patch。"""
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    api = FakeAPI(blob_sha_override="f" * 40)
    _stub(monkeypatch, api)
    plan = plan_sync(api, ["README.md"], str(tmp_path))
    with pytest.raises(SyncRefused, match="SHA 对拍"):
        execute_sync(api, plan, "msg")
    assert "commit" not in api.writes and "patch" not in api.writes


def test_execute_sync_head_mismatch_refused(tmp_path, monkeypatch):
    """推后 HEAD 核验失败必须 REFUSED。"""
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    api = FakeAPI(final_head="e" * 40)
    _stub(monkeypatch, api)
    plan = plan_sync(api, ["README.md"], str(tmp_path))
    with pytest.raises(SyncRefused, match="HEAD_MATCH"):
        execute_sync(api, plan, "msg")


def test_execute_sync_happy_path(tmp_path, monkeypatch):
    (tmp_path / "README.md").write_text("x", encoding="utf-8")
    api = FakeAPI()
    _stub(monkeypatch, api)
    plan = plan_sync(api, ["README.md"], str(tmp_path))
    commit = execute_sync(api, plan, "msg")
    assert commit["sha"] == "d" * 40
    assert api.writes == ["blob", "tree", "commit", "patch"]


def test_read_token_from_file(tmp_path):
    p = tmp_path / "tok"
    p.write_text("ghp_dummy_not_real\n", encoding="utf-8")
    assert read_token(str(p)) == "ghp_dummy_not_real"


def test_read_token_missing_refused(monkeypatch):
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    with pytest.raises(SyncRefused, match="无 token"):
        read_token(None)


def test_no_credential_hardcoded():
    """零凭证硬编码：源码不含真实 token 前缀常量。"""
    src = pathlib.Path("tools/sync_via_api.py").read_text(encoding="utf-8")
    # 测试文件里的 "ghp_dummy" 是假值；工具源码本身不得含 token 字面量
    code = src.split('"""', 2)[-1]  # 去模块 docstring
    assert "ghp_" not in code
    assert "github_pat_" not in code


def test_req_retries_network_blip(monkeypatch):
    """大响应抖动 IncompleteRead：_req 重试整个请求拿到完整 body（partial 缺尾部不可续用），
    重试次数 4→8 且退避，语义/凭证/闸门不变。"""
    import http.client
    import time as time_mod
    import urllib.request
    from tools.sync_via_api import GitHubAPI

    monkeypatch.setattr(time_mod, "sleep", lambda _: None)  # 跳过退避等待

    api = GitHubAPI("dummy", "o/r", retries=5)
    calls = {"n": 0}

    class Resp:
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False
        def read(self):
            return b'{"ok": true}'

    def fake_urlopen(req, timeout):
        calls["n"] += 1
        if calls["n"] < 3:
            raise http.client.IncompleteRead(b'{"ok": tru')  # 缺尾部，重试整请求
        return Resp()

    monkeypatch.setattr(urllib.request, "urlopen", fake_urlopen)
    assert api._req("GET", "/x") == {"ok": True}
    assert calls["n"] == 3  # 前两次失败，第三次成功
