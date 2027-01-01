# -*- coding: utf-8 -*-
"""cloud-copy-freshness/v1：远端 main 工作副本新鲜度门禁（advisor-only，只读）。

背景（§4S907 F1）：推送回执 SUCCEEDED 核对的是「提交回源存在」，不等于云端
自动化环境工作副本已随推更新——云端首跑月报数字停在 §4S871 而现场为 §4S906。
用户裁定（2027-01-01 11:11 GMT+8）：同意把云端环境数据新鲜度纳入推送闭环核验。

机制：推送成功后对远端 main 只读 GET LIVE_STATE_SNAPSHOT.json（api.github.com
——推送通道既有域，非新增 allowlist；token 仅内存、不打印不入仓），比较远端
live_round 与本地权威快照 live_round：
  FRESH          远端==本地（远端已跟上；云端自动化副本若仍滞后则问题在其同步链路，另行取证）
  REMOTE_STALE   远端<本地（推送未生效或快照未随推，推送闭环缺陷）
  LOCAL_STALE    远端>本地（本地落后远端，需回源拉取）
  FETCH_FAILED   取不到远端快照（如实上报，不伪造）
边界：不进判定链、不自动采纳、不翻 verdict、六字段恒定、冻结面零接触。
"""
from __future__ import annotations

import base64
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}

ROUND_RE = re.compile(r"§4S(\d+)")


def parse_round(round_str) -> int | None:
    """『§4S906』→ 906；无法解析返回 None（不伪造序数）。"""
    if not round_str:
        return None
    m = ROUND_RE.search(str(round_str))
    return int(m.group(1)) if m else None


def classify(local_round, remote_round) -> str | None:
    """比较两侧 live_round 序数；任一侧不可解析返回 None（不伪造）。"""
    ln, rn = parse_round(local_round), parse_round(remote_round)
    if ln is None or rn is None:
        return None
    if ln == rn:
        return "FRESH"
    return "REMOTE_STALE" if rn < ln else "LOCAL_STALE"


def fetch_remote_live_round(repo: str, token: str, timeout: int = 30) -> dict:
    """只读 GET contents API 取远端 main 的 LIVE_STATE_SNAPSHOT.json live_round。"""
    url = "https://api.github.com/repos/%s/contents/LIVE_STATE_SNAPSHOT.json?ref=main" % repo
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer %s" % token,
        "Accept": "application/vnd.github+json",
        "User-Agent": "svl-agent-freshness-gate",
    })
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            payload = json.loads(resp.read().decode("utf-8"))
        raw = base64.b64decode(payload.get("content") or "")
        snap = json.loads(raw.decode("utf-8"))
        return {"remote_live_round": snap.get("live_round"), "error": None}
    except Exception as e:  # noqa: BLE001 —— 任何失败如实上报不伪造
        return {"remote_live_round": None, "error": "%s: %s" % (type(e).__name__, e)}


def probe(repo: str, token: str) -> dict:
    """完整探针：本地权威快照 vs 远端 main 快照 → FRESH/REMOTE_STALE/LOCAL_STALE/FETCH_FAILED。"""
    try:
        local = json.loads((ROOT / "LIVE_STATE_SNAPSHOT.json").read_text(encoding="utf-8"))
        local_round = local.get("live_round")
    except Exception as e:  # noqa: BLE001
        return {"schema": "cloud-copy-freshness/v1", "status": "FETCH_FAILED",
                "local_live_round": None, "remote_live_round": None,
                "error": "local snapshot: %s" % e, **SIX}
    far = fetch_remote_live_round(repo, token)
    if far.get("error") or far.get("remote_live_round") is None:
        return {"schema": "cloud-copy-freshness/v1", "status": "FETCH_FAILED",
                "local_live_round": local_round, "remote_live_round": None,
                "error": far.get("error"), **SIX}
    status = classify(local_round, far["remote_live_round"])
    return {"schema": "cloud-copy-freshness/v1", "status": status,
            "local_live_round": local_round, "remote_live_round": far["remote_live_round"],
            "error": None, **SIX}


def selfcheck() -> dict:
    """无网络自检：分类全分支 + 六字段恒定（可证伪）。"""
    cases = [
        (("§4S906", "§4S906"), "FRESH"),
        (("§4S906", "§4S871"), "REMOTE_STALE"),
        (("§4S871", "§4S906"), "LOCAL_STALE"),
        (("§4S906", None), None),
        (("§4S906", "bogus"), None),
    ]
    ok = all(classify(*inp) == want for inp, want in cases)
    return {"schema": "cloud-copy-freshness-selfcheck/v1", "ok": bool(ok),
            "cases": len(cases), **SIX}
