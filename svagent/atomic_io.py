"""崩溃安全的原子写工具（P0-3 / 审计 C-03）。

直接 write_text/open("w") 覆盖唯一状态文件，崩溃半写会把旧有效状态破坏成
不可解析的残片（实测 after_crash_bytes=b'{"version":' → JSONDecodeError）。
本模块提供：
  - atomic_write_text(path, text)：同目录临时文件 → flush → fsync → os.replace。
    POSIX 上 os.replace 是原子的：崩溃后要么旧文件完整、要么新文件完整。
  - append_jsonl_record(path, row)：单行一次性写 + flush + fsync，保证 JSONL
    追加的记录崩溃后要么整行在、要么整行不在（不留半行）。

只读、无外部依赖；不修改调用方的数据语义，只替换写盘机制。
"""
from __future__ import annotations

import json
import os
import tempfile
from pathlib import Path
from typing import Any


def atomic_write_text(path: str | Path, text: str, encoding: str = "utf-8") -> None:
    """原子写文本：崩溃后 path 必为旧内容或新内容之一，绝不含半写残片。"""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix="." + target.name + ".", suffix=".tmp",
                               dir=str(target.parent))
    try:
        with os.fdopen(fd, "w", encoding=encoding) as fh:
            fh.write(text)
            fh.flush()
            os.fsync(fh.fileno())
        os.replace(tmp, target)
    except BaseException:
        # 失败时清理临时文件；绝不触碰 target（旧状态保持完整）
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def atomic_write_json(path: str | Path, payload: Any, **dump_kwargs: Any) -> None:
    """原子写 JSON（json.dumps + atomic_write_text）。"""
    kwargs = {"ensure_ascii": False, "indent": 2}
    kwargs.update(dump_kwargs)
    atomic_write_text(path, json.dumps(payload, **kwargs))


def append_jsonl_record(path: str | Path, row: dict[str, Any]) -> None:
    """崩溃安全的 JSONL 单行追加：整行一次性落盘并 fsync，不留半行。"""
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(row, ensure_ascii=False) + "\n"
    with target.open("a", encoding="utf-8") as fh:
        fh.write(line)          # 单行 write；POSIX 常规文件追加语义下不穿插
        fh.flush()
        os.fsync(fh.fileno())
