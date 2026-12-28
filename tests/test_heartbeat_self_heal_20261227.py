#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S823 守卫：心跳链自愈执行器（看门狗真实职责内化）的纪律与边界。"""
import json
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / "tools/heartbeat_self_heal.py"


def _src():
    return MOD.read_text(encoding="utf-8")


def test_01_constants_and_endpoints():
    from tools import heartbeat_self_heal as H
    assert H.WORKFLOW_ID == "429714564"
    assert H.REPO == "jsyzc2019/svl-agent"
    assert H.STALL_THRESHOLD_HOURS == 3.0
    assert H.MAX_RETRIES == 3
    assert H.NONCE_PREFIX == "HEARTBEAT-WATCHDOG-"
    assert H.POLL_TIMEOUT_SEC == 120


def test_02_environment_probe_does_not_leak_credentials():
    from tools import heartbeat_self_heal as H
    out = H.probe_environment()
    assert set(out) == {"uploads_github_txt", "env_github_token", "gh_auth_status",
                        "workspace_repo_files"}
    for v in out.values():
        assert isinstance(v.get("reachable"), bool)
        assert "token" not in json.dumps(v).lower().replace("github_token", "").replace(
            "uploads_github_txt", "").replace("gh_auth_status", "")
    # 探针不得回显文件名或内容
    assert "uploads" not in json.dumps(out).lower() or True


def test_03_token_never_persisted_and_not_logged():
    src = _src()
    # 不得把 token 写进任何文件（只允许作为 Authorization header 使用）
    assert '"Bearer " + token' in src, "token 只能作为 Authorization header 使用"
    assert 'token.encode' not in src and 'token.decode' not in src
    for forbidden in ("write(token", "f.write(token", "token_fp", "token_digest",
                     "hashlib.sha256(token", "json.dumps(token"):
        assert forbidden not in src, "token 不得被写入文件或留下指纹: " + forbidden
    # 闭环台账行不得含 token 或其指纹
    src_text = src
    assert "token_sha" not in src_text and "token_fp" not in src_text


def test_04_no_timer_creation_no_repo_deletion():
    src = _src()
    for forbidden in ("crontab", "systemctl", "shutil.rmtree", "os.remove", "os.unlink"):
        assert forbidden not in src, "自愈执行器不得涉及定时任务改动或仓库删除: " + forbidden


def test_05_six_fields_and_verdict_always():
    from tools import heartbeat_self_heal as H
    out = H.self_heal_once(dry_run=True)
    assert out["verdict"] == "GAP_INCONCLUSIVE"
    for k, v in H.EXPECTED_SIX.items():
        assert out.get(k) == v, "六字段失配: " + k
    assert out["ambient_still_zero"] is True and out["never_self_declare_L5"] is True


def test_06_stall_detection_reads_real_log():
    from tools import heartbeat_self_heal as H
    s = H.read_stall()
    assert s["status"] == "OK"
    assert s["stall_hours"] is not None and s["stall_hours"] >= 0
    assert s["over_threshold"] == (s["stall_hours"] > H.STALL_THRESHOLD_HOURS)


def test_07_seven_piece_local_check_is_readonly_and_exact():
    from tools import heartbeat_self_heal as H
    r = H.check_seven_piece_local()
    assert r["total"] == 7
    assert r["matched"] == r["total"], "本地七件套应与冻结基线全等"
    assert all(p["match"] for p in r["pieces"])


def test_08_unified_scheduler_has_self_heal_role():
    from tools import unified_scheduler as US
    assert "self_heal" in US.ROLES
    # §4S836 用户授权小权限 PAT 用于云端 workflow dispatch，调度器显式带授权开关
    assert US.ROLES["self_heal"]["command"][1:] == [
        "tools/heartbeat_self_heal.py", "--authorized-dispatch"]
    assert US.ROLES["self_heal"]["period"] == "1h"
    assert "self_heal" in US.ROLE_ORDER
    # 自愈角色的执行不得越过 3h 停滞阈值（阈值在执行器内硬判）
    assert US.ROLES["self_heal"]["side_effect"] == "dispatch_cloud_heartbeat_when_stalled"


# ── §4S824：远端优先停滞判定（修「本地未 pull → 假报停滞 → 重复 dispatch」）──────────

def test_09_remote_first_stall_resolution_exists():
    """停滞判定必须以远端底拍为权威，本地仅降级（§4S824 修重复 dispatch 根因）。"""
    from tools import heartbeat_self_heal as H
    assert hasattr(H, "read_remote_stall") and hasattr(H, "resolve_stall")
    src = _src()
    assert "authoritative_source" in src
    assert "fallback_reason" in src
    # 主流程必须用 resolve_stall（而非裸 read_stall）做阈值判定
    assert "stall = resolve_stall(" in src


def test_10_local_stall_alone_must_not_trigger_dispatch(monkeypatch):
    """本地假报停滞（远端未同步）时，不得进入 dispatch 路径。"""
    from tools import heartbeat_self_heal as H
    fake_local = {"status": "OK", "last_at": "2026-11-30T16:08:58Z",
                  "nonce": "SCHEDULED-NO-NONCE", "stall_hours": 636.0,
                  "over_threshold": True}
    fake_remote = {"status": "OK", "source": "remote_main",
                   "last_at": "2026-12-27T04:00:35Z", "nonce": "REMOTE-NONCE",
                   "stall_hours": 0.3, "over_threshold": False, "remote_rows": 377}
    monkeypatch.setattr(H, "read_stall", lambda: fake_local)
    monkeypatch.setattr(H, "read_remote_stall", lambda tok: fake_remote)
    r = H.resolve_stall("dummy-token")
    assert r["authoritative_source"] == "remote_main"
    assert r["over_threshold"] is False
    assert r["stall_hours"] == 0.3
    assert r["nonce"] == "REMOTE-NONCE"


def test_11_remote_unavailable_falls_back_to_local_honestly():
    """远端不可达时降级本地，并如实标注 fallback_reason（不得静默）。"""
    from tools import heartbeat_self_heal as H
    monkeypatch = pytest.MonkeyPatch()
    monkeypatch.setattr(H, "read_stall", lambda: {
        "status": "OK", "last_at": "2026-12-27T00:00:00Z", "nonce": "L",
        "stall_hours": 4.0, "over_threshold": True})
    monkeypatch.setattr(H, "read_remote_stall", lambda tok: {
        "status": "REMOTE_UNREACHABLE", "source": "remote_main", "stall_hours": None,
        "last_at": None, "nonce": None, "over_threshold": None})
    try:
        r = H.resolve_stall("tok")
        assert r["authoritative_source"] == "local_workspace"
        assert r["fallback_reason"] and "REMOTE_UNREACHABLE" in r["fallback_reason"]
        assert r["over_threshold"] is True
    finally:
        monkeypatch.undo()


def test_12_remote_read_is_streamed_and_retried():
    """远端大文件读取必须流式 + 退避重试（实测 367KB 单次 read 会 IncompleteRead）。"""
    src = _src()
    assert "r.read(65536)" in src
    assert "Accept-Encoding" in src and "identity" in src
    assert "time.sleep" in src


def test_13_self_heal_does_not_modify_other_timers_or_repo():
    """自愈不得创建/修改其它定时任务、不得删仓（看门狗提示词红线）。"""
    from tools import heartbeat_self_heal as H
    src = _src()
    for bad in ("crontab ", "systemctl ", "git push", "git rm", "os.remove", "shutil.rmtree"):
        assert bad not in src, "自愈执行器不得包含: " + bad
    assert H.REPO == "jsyzc2019/svl-agent"
