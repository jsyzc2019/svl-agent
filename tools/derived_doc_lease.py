#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""派生文档租约（L3，根治 2026-12-30 全量 pytest 期间整点调度重写派生文档
导致 manifest 中途失配的并发竞态）。

机制：/tmp 租约文件（进程级互斥，非审计产物故不入仓）。
  - build_readme_stats.py --write 事务全程持锁；
  - 第二个写方持锁期间到达 → 立即 SKIP（exit 75），绝不并发交错写；
  - 事务本体 = 写 4 文档 + LIVE_STATE_SNAPSHOT + **同事务重建 RELEASE_MANIFEST**
    （legacy 只写文档不重建 manifest，这就是竞态根因）。
"""
from __future__ import annotations

import json
import os
import sys
import time
from contextlib import contextmanager
from pathlib import Path

LEASE_PATH = Path(os.environ.get("DERIVED_DOC_LEASE", "/tmp/derived_doc_lease.json"))
STALE_SECONDS = 600  # 崩溃残留租约 10 分钟后视为过期可接管
SKIP_EXIT = 75


def _read() -> dict | None:
    try:
        return json.loads(LEASE_PATH.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, PermissionError):
        return None


def _is_stale(holder: dict) -> bool:
    return (time.time() - holder.get("ts", 0)) > STALE_SECONDS


@contextmanager
def lease(label: str = "derived-docs"):
    """持锁上下文；被他人持有时抛 LeaseHeld（调用方转 SKIP）。"""
    holder = _read()
    if holder and not _is_stale(holder):
        raise LeaseHeld(holder)
    LEASE_PATH.write_text(json.dumps({"label": label, "pid": os.getpid(),
                                      "ts": time.time()}), encoding="utf-8")
    try:
        yield holder
    finally:
        cur = _read()
        if cur and cur.get("pid") == os.getpid():
            LEASE_PATH.unlink(missing_ok=True)


class LeaseHeld(RuntimeError):
    def __init__(self, holder: dict):
        super().__init__(f"lease held by pid={holder.get('pid')} label={holder.get('label')}")
        self.holder = holder


def held() -> bool:
    h = _read()
    return bool(h and not _is_stale(h))


if __name__ == "__main__":
    print(json.dumps({"lease_path": str(LEASE_PATH), "held": held()}, ensure_ascii=False))
    sys.exit(0)
