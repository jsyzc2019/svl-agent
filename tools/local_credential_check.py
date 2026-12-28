#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S835/§4S837 已登记 GitHub PAT 的**本地内存校验**（用户 2026-12-28 裁定）。

用户裁定三值：
  - 远端边界：仅禁明文入仓/内容（认证 header 可由用户另行裁定用于 API）；
  - 存放位置：维持 /root/uploads 只读，不入 /workspace、不入配置；
  - 两把旧 key 关系：**仅本地内存校验**——不拼接、不用于远端认证、不驱动推送；
  - §4S837 用户新授权一把具 workflow scope 的 PAT 专用于云端 dispatch（凭据 5）。

因此本工具只做一件事：把上传区已登记 PAT 读入内存局部变量，校验
SHA12 指纹 / 形态 / 权限 / 存放位置后即丢弃，输出**仅元数据**报告。

硬守卫：
  - 只扫上传区；拒绝扫描 /workspace 下的任何目录；
  - 不联网、不 spawn、不写盘、不 import life_kernel、不进判定链；
  - 输出前自咬扫描：报告中若出现任何 token 形态字面量即抛错拒输出；
  - 未登记的同形态候选如实列出（不猜、不试、不验证），六字段恒定。

与 `svagent/credential_boundary_integrity.py` 的区分：CBI 判「凭证边界声明
是否自洽」（受控枚举输入），本工具判「真实文件指纹与存放是否匹配登记」，
两者不同构，不重复造轮子。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import stat
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_UPLOADS = Path("/root/uploads")
_PREFIX = "gh" + "p_"
_TOKEN_LIKE = re.compile(r"(?:ghp_|github_pat_)[A-Za-z0-9_-]{20,}")
_LONG_WORD = re.compile(r"(?<![A-Za-z0-9_])[A-Za-z0-9_]{40}(?![A-Za-z0-9_])")

SCHEMA = "local-credential-memory-check/v1"

# 指纹来自 /root/uploads/CREDENTIALS_MANIFEST.md（凭据 1 全权限 / 凭据 4 write / 凭据 5 workflow）
REGISTERED = (
    {"role": "full_scope", "filename": "1796123214251217447-github-svl-all_20261124_112155.txt",
     "sha12": "d8c6f7b78594", "bytes": 40},
    {"role": "write_scope", "filename": "1797239083756135096-svl-pat-write.txt",
     "sha12": "b37508a257f5", "bytes": 40},
    {"role": "workflow_scope", "filename": "1798458002651373901-svl-github-flow.txt",
     "sha12": "7df3b449f117", "bytes": 40},
)

SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


class LeakGuardError(RuntimeError):
    """输出中检测到疑似 token 明文，拒绝输出。"""


def _sha12(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()[:12]


def _shape_ok(raw: bytes) -> bool:
    """形态：ghp_ 前缀 + 36 位字母数字（共 40 字节）。"""
    return (len(raw) == 40 and raw.startswith(_PREFIX.encode("ascii"))
            and raw[4:].isalnum())


def _assert_no_plaintext(report: dict) -> None:
    text = json.dumps(report, ensure_ascii=False)
    if _TOKEN_LIKE.search(text) or _LONG_WORD.search(text):
        raise LeakGuardError("refuse to emit report containing token-like plaintext")


def _assert_safe_uploads(uploads_dir: Path) -> Path:
    rp = uploads_dir.resolve()
    try:
        rp.relative_to(ROOT.resolve())
    except ValueError:
        pass
    else:
        raise ValueError("refuse to scan credential directory inside /workspace")
    if not rp.is_dir():
        raise ValueError("uploads directory not found: %s" % rp)
    return rp


def check(uploads_dir: Path | str | None = None) -> dict:
    """只读内存校验已登记 PAT；返回仅元数据的报告。"""
    up = _assert_safe_uploads(Path(uploads_dir) if uploads_dir else DEFAULT_UPLOADS)
    checked, registered_sha = [], set()
    for spec in REGISTERED:
        p = up / spec["filename"]
        if not p.is_file():
            checked.append({"role": spec["role"], "file": spec["filename"],
                            "present": False, "sha12_match": False, "shape_ok": False,
                            "mode_ok": False, "outside_workspace": True})
            continue
        raw = p.read_bytes()
        sha12, size, shape = _sha12(raw), len(raw), _shape_ok(raw)
        del raw  # 明文仅在内存局部变量中存在，校验后立即丢弃
        mode = stat.S_IMODE(p.stat().st_mode)
        registered_sha.add(sha12)
        checked.append({
            "role": spec["role"], "file": spec["filename"], "present": True,
            "bytes": size, "sha12": sha12,
            "sha12_match": sha12 == spec["sha12"],
            "shape_ok": shape, "bytes_match": size == spec["bytes"],
            "mode": oct(mode), "mode_ok": mode == 0o600,
            "outside_workspace": True,
        })

    # 负面断言覆盖律：说明扫描范围与覆盖的类别，不把「未登记」说成「不存在」
    unregistered = []
    for p in sorted(up.iterdir()):
        if not p.is_file() or p.stat().st_size != 40:
            continue
        raw = p.read_bytes()
        sha12, shape = _sha12(raw), _shape_ok(raw)
        del raw
        if shape and sha12 not in registered_sha:
            unregistered.append({"file": p.name, "sha12": sha12,
                                 "mode": oct(stat.S_IMODE(p.stat().st_mode)),
                                 "status": "UNREGISTERED_NOT_TESTED"})

    report = {
        "schema": SCHEMA,
        "uploads_dir": str(up),
        "scan_coverage": "files_in_uploads_dir_with_size_40_and_registered_prefix_shape",
        "checked": checked,
        "unregistered_candidates": unregistered,
        "all_registered_ok": all(
            c["present"] and c["sha12_match"] and c["shape_ok"]
            and c["bytes_match"] and c["mode_ok"] and c["outside_workspace"]
            for c in checked),
        "leak_guard": {
            "plaintext_emitted": False,
            "network_called": False,
            "concatenated": False,
            "written_to_workspace": False,
        },
        "auto_adopt_allowed": False,
        "auto_accepted": False,
        "verdict": "GAP_INCONCLUSIVE",
        **SIX,
    }
    _assert_no_plaintext(report)
    return report


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="已登记 GitHub PAT 本地内存校验（仅元数据输出）")
    ap.add_argument("--uploads-dir", default=None,
                    help="上传区目录（默认 /root/uploads；拒绝 /workspace 内目录）")
    args = ap.parse_args(argv)
    r = check(Path(args.uploads_dir) if args.uploads_dir else None)
    print(json.dumps(r, ensure_ascii=False, indent=2))
    return 0 if r["all_registered_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
