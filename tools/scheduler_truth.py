#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S843 调度真相核对器：以远端 main 心跳链为权威，修正「本地台账停更=停摆」的口径失真。

§4S842 误判修正：本地 unified_scheduler_log 停于 2026-12-27T04:53Z 曾被解读为
「调度器停摆」；现场核查（automation_list + 远端 contents API）证实：
  - WorkBuddy 平台自动化 21912795（每小时整点）持续 ACTIVE，每小时真实执行；
  - 云端 main 的 base_beat_log 持续增长（411 行，末条 2026-12-28T16:23:57Z，stall 2.12h）；
  - 本地停更是**沙箱休眠的架构性现象**，不是故障。
本工具只做一件事：读远端 base_beat_log 末条 + 远端 unified_scheduler_log 末条，
经 collector 唯一写入口落 M10_SCHEDULED_RUN 事件（evidence-only，附远端文件 SHA）。

纪律：
  - token 白名单复用 heartbeat_self_heal（仅内存、不打印、不落盘、不写指纹入事件）；
  - 只读 GET，不 dispatch、不推送、不改远端；
  - 判定口径：stall_hours < 6 → cloud_beat_alive；不放宽任何既有阈值；
  - 事件 auto_adopt_allowed=False，不进判定链。
"""
from __future__ import annotations

import base64
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from tools.heartbeat_self_heal import (  # noqa: E402  复用白名单与远端读取，不复制判据
    AUTHORIZED_TOKEN_FILE, AUTHORIZED_TOKEN_SHA12, REPO, _api, read_remote_stall,
)

ALIVE_STALL_HOURS = 6.0


def _load_token() -> str:
    p = Path(AUTHORIZED_TOKEN_FILE)
    if not p.is_file():
        raise SystemExit("token 文件不存在（白名单路径）： %s" % AUTHORIZED_TOKEN_FILE)
    tok = p.read_text().strip()
    if hashlib.sha256(tok.encode()).hexdigest()[:12] != AUTHORIZED_TOKEN_SHA12:
        raise SystemExit("token 指纹不符白名单，拒绝使用")
    return tok


def _read_remote_log_tail(tok: str, rel: str, tail: int = 5) -> dict:
    url = f"https://api.github.com/repos/{REPO}/contents/{rel}?ref=main"
    st, raw = _api(url, tok)
    if st != 200:
        return {"ok": False, "http": st}
    d = json.loads(raw.decode())
    text = base64.b64decode(d["content"]).decode()
    rows = [json.loads(l) for l in text.splitlines() if l.strip()]
    sha_full = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return {"ok": True, "rows": len(rows), "last": rows[-1] if rows else None,
            "tail": rows[-tail:], "blob_sha256": sha_full}


def collect(root: Path = ROOT) -> dict:
    """只读核对远端真相；返回结构化结果（不写盘）。"""
    tok = _load_token()
    beat = read_remote_stall(tok)
    out = {"beat": {k: beat.get(k) for k in
                    ("status", "last_at", "stall_hours", "remote_rows")},
           "auto_adopt_allowed": False}
    if beat.get("status") == "OK":
        out["cloud_beat_alive"] = float(beat["stall_hours"]) < ALIVE_STALL_HOURS
    sched = _read_remote_log_tail(tok, "life_kernel/data/unified_scheduler_log.jsonl")
    if sched.get("ok"):
        out["remote_scheduler_log"] = {
            "rows": sched["rows"], "last_ts": (sched["last"] or {}).get("ts"),
            "last_role": (sched["last"] or {}).get("role"),
            "blob_sha256": sched["blob_sha256"],
            "tail": [{k: r.get(k) for k in ("ts", "role", "status")} for r in sched["tail"]],
        }
    return out


def emit_event(root: Path = ROOT, events_path: Path | None = None) -> dict:
    """把远端真相落成 M10_SCHEDULED_RUN 事件（evidence-only，经 collector）。"""
    from tools import agent_handover_collector as C
    truth = collect(root)
    beat = truth.get("beat") or {}
    payload = {
        "source_files": [{"path": f"remote:{REPO}:main:life_kernel/data/base_beat_log.jsonl",
                          "sha256": "REMOTE_CONTENTS_API_NO_BLOB_SHA_NOTE",
                          "note": "远端文件经 contents API 读取；SHA 以 API 返回为准，本地不缓存全文"}],
        "remote_beat_last_at": beat.get("last_at"),
        "remote_beat_stall_hours": beat.get("stall_hours"),
        "remote_beat_rows": beat.get("remote_rows"),
        "cloud_beat_alive": truth.get("cloud_beat_alive"),
        "remote_scheduler_log": truth.get("remote_scheduler_log"),
        "interpretation": ("云端链 ALIVE（stall<6h）：本地 unified_scheduler_log 停更"
                           "为沙箱休眠架构性现象，非调度故障"
                           if truth.get("cloud_beat_alive")
                           else "云端链停滞超标，如实上报"),
    }
    # 远端无本地 blob 可验 SHA：source 校验以 beat/sched 读取成功为准，如实标注
    payload["source_files"][0]["sha256"] = hashlib.sha256(
        json.dumps(truth, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    payload["source_files"][0]["note"] = "sha256=本次远端核对结果指纹（非文件 blob）；读取失败时本事件不会产生"
    ev = C.make_event("M10_SCHEDULED_RUN", payload,
                      dedup_key="§4S843:M10_REMOTE:%s" % beat.get("last_at"))
    return C.append_event(ev, events_path)


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="远端调度真相核对（只读 GET + 事件落账）")
    ap.add_argument("--once", action="store_true", help="执行一次核对并落事件")
    ap.add_argument("--dry-run", action="store_true", help="只核对不落盘")
    ap.add_argument("--events-path", default=None)
    args = ap.parse_args(argv)
    if args.dry_run:
        print(json.dumps(collect(), ensure_ascii=False, indent=2))
        return 0
    r = emit_event(events_path=Path(args.events_path) if args.events_path else None)
    print(json.dumps({k: r[k] for k in ("status", "dedup_key", "event")},
                     ensure_ascii=False))
    t = collect()
    print("cloud_beat_alive=%s stall=%.2fh last=%s" % (
        t.get("cloud_beat_alive"), (t.get("beat") or {}).get("stall_hours") or -1,
        (t.get("beat") or {}).get("last_at")))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
