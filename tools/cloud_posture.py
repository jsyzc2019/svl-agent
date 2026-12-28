#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S837 云端运行姿态只读回源（本地/云端状态割裂的可见性缺口根治）。

根因（一手证据 2026-12-28）：
  - 平台自动化 `21912795` 每小时整点 ACTIVE，但本地 `unified_scheduler_log.jsonl`
    末条停在 2026-12-27T04:53:32Z → `status --quick` 长期显示三角色到期未执行；
  - 云端 `circadian_beat.yml` 每 4 次/小时真实写回 `base_beat_log.jsonl`，
    本地仍停在 2026-11-30T16:08:58Z（假报 666h 停滞），远端实为 0.02h；
  - 云端 `--role self_evolution` 的幂等台账曾被 workflow 提交白名单 stash 丢弃，
    故云端执行在本地不可见（§4S837 已把 unified_scheduler_log.jsonl 加入白名单）。

本工具只做只读回源，不 pull、不写盘、不改判据、不并入 QUICK 的 all_ok：
  - 默认拒绝：不读任何凭据、不发任何远端请求；
  - 仅 `--authorized-cloud` 时经指纹白名单读已登记 workflow PAT（仅内存 header）；
  - 用 requests stream + Accept-Encoding:identity 规避大台账 IncompleteRead（§7 既定解法）；
  - 输出仅元数据/末条摘要，不打印 token、不进判定链、六字段恒定。
"""
from __future__ import annotations

import argparse
import base64
import datetime
import hashlib
import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCHEMA = "cloud-posture-readonly/v1"
REPO = "jsyzc2019/svl-agent"
SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}
REMOTE_LEDGERS = (
    "base_beat_log.jsonl",
    "unified_scheduler_log.jsonl",
    "heartbeat_evolution_log.jsonl",
    "heartbeat_self_heal_log.jsonl",
)


def _now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def _read_remote_ledger(token: str, rel: str, *, retries: int = 3) -> dict:
    """稳健流式只读 contents API；失败如实标注，不伪造成功。"""
    import requests
    url = "https://api.github.com/repos/%s/contents/life_kernel/data/%s?ref=main" % (REPO, rel)
    headers = {"Authorization": "Bearer " + token,
               "Accept": "application/vnd.github+json",
               "Accept-Encoding": "identity"}
    last_err = None
    for attempt in range(retries):
        try:
            with requests.get(url, headers=headers, stream=True, timeout=60) as r:
                if r.status_code == 404:
                    return {"status": "FILE_ABSENT", "rows": None, "last": None}
                if r.status_code != 200:
                    return {"status": "HTTP_%d" % r.status_code, "rows": None, "last": None}
                buf = b"".join(r.iter_content(65536))
            d = json.loads(buf.decode("utf-8"))
            text = base64.b64decode(d.get("content") or "").decode("utf-8", "replace")
            rows = [json.loads(line) for line in text.splitlines() if line.strip()]
            return {"status": "OK", "rows": len(rows), "last": rows[-1] if rows else None}
        except Exception as e:  # noqa: BLE001
            last_err = type(e).__name__
            time.sleep(1.0 * (attempt + 1))
    return {"status": "REMOTE_UNREACHABLE:" + str(last_err), "rows": None, "last": None}


def _local_last(rel: str) -> dict:
    p = ROOT / "life_kernel/data" / rel
    if not p.is_file():
        return {"rows": None, "last": None}
    try:
        rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
        return {"rows": len(rows), "last": rows[-1] if rows else None}
    except (OSError, json.JSONDecodeError):
        return {"rows": None, "last": None}


def _hours_since(ts) -> float | None:
    if not isinstance(ts, str) or not ts:
        return None
    try:
        t = datetime.datetime.fromisoformat(ts.replace("Z", "+00:00"))
        return round((_now_utc() - t).total_seconds() / 3600.0, 2)
    except ValueError:
        return None


def collect(*, allow_authorized_cloud: bool = False) -> dict:
    """只读云端姿态；默认拒绝凭据与网络。"""
    out = {
        "schema": SCHEMA,
        "ts": _now_utc().strftime("%Y-%m-%dT%H:%M:%SZ"),
        "authorized_cloud": bool(allow_authorized_cloud),
        "credential_scope": None,
        "remote": {},
        "local": {},
        "diagnosis": [],
        "auto_adopt_allowed": False,
        "auto_accepted": False,
        "verdict": "GAP_INCONCLUSIVE",
        **SIX,
    }
    if not allow_authorized_cloud:
        out["status"] = "CLOUD_POSTURE_NOT_AUTHORIZED"
        out["credential_scope"] = "credential_boundary_default_denied"
        return out
    from tools import heartbeat_self_heal as H
    tok, src = H.find_dispatch_token(allow_dispatch=True)
    if not tok:
        out["status"] = "AUTHORIZED_TOKEN_UNAVAILABLE"
        return out
    out["credential_scope"] = src
    try:
        for rel in REMOTE_LEDGERS:
            r = _read_remote_ledger(tok, rel)
            last = r.pop("last", None)
            out["remote"][rel] = {
                **r,
                "last_at": (last or {}).get("at") or (last or {}).get("ts"),
                "last_role": (last or {}).get("role"),
                "last_status": (last or {}).get("status"),
                "last_nonce": (last or {}).get("nonce"),
                "last_trigger_source": (last or {}).get("trigger_source"),
            }
            loc = _local_last(rel)
            out["local"][rel] = {
                "rows": loc["rows"],
                "last_at": (loc["last"] or {}).get("at") or (loc["last"] or {}).get("ts"),
                "last_role": (loc["last"] or {}).get("role"),
                "last_status": (loc["last"] or {}).get("status"),
            }
        beat_at = out["remote"][REMOTE_LEDGERS[0]]["last_at"]
        out["remote_beat_stall_hours"] = _hours_since(beat_at)
        out["local_beat_stall_hours"] = _hours_since(out["local"][REMOTE_LEDGERS[0]]["last_at"])
        sched_at = out["remote"][REMOTE_LEDGERS[1]]["last_at"]
        out["remote_scheduler_last_ts"] = sched_at
        out["local_scheduler_last_ts"] = out["local"][REMOTE_LEDGERS[1]]["last_at"]
        out["status"] = "OK" if out["remote"][REMOTE_LEDGERS[0]]["status"] == "OK" else "REMOTE_DEGRADED"
        if out["remote"][REMOTE_LEDGERS[1]]["status"] == "FILE_ABSENT":
            out["diagnosis"].append("cloud_unified_scheduler_ledger_absent: 云端统一调度状态尚未提交到 main")
        if out["local_beat_stall_hours"] and out["remote_beat_stall_hours"] is not None \
                and out["local_beat_stall_hours"] - out["remote_beat_stall_hours"] > 3.0:
            out["diagnosis"].append("local_vs_cloud_beat_split: 本地工作区未 pull 远端心跳写回，本地停滞读数为假报")
        if out["status"] == "OK":
            out["diagnosis"].append("remote_beat_authoritative: 停滞判定以远端 main 末条为准")
    finally:
        del tok
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="云端运行姿态只读回源（默认拒绝凭据与网络）")
    ap.add_argument("--authorized-cloud", action="store_true",
                    help="用户已授权 workflow PAT 仅用于只读回源（指纹白名单）")
    ap.add_argument("--json", action="store_true", help="机器可读 JSON")
    args = ap.parse_args(argv)
    r = collect(allow_authorized_cloud=args.authorized_cloud)
    if args.json:
        print(json.dumps(r, ensure_ascii=False, indent=2))
    else:
        print("[%s] remote_beat_stall=%sh local_beat_stall=%sh remote_scheduler_ts=%s"
              % (r["status"], r.get("remote_beat_stall_hours"),
                 r.get("local_beat_stall_hours"), r.get("remote_scheduler_last_ts")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
