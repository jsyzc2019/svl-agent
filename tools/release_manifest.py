#!/usr/bin/env python3
"""可验证发布 manifest（P2-6 / 审计 M-09）。

仓库交付形态无 .git，无法用 commit/tag/signature 核来源。本工具提供确定性替代：
对交付文件逐个做 SHA256，汇总为规范序列的 digest，落 RELEASE_MANIFEST.json；
verify 子命令重算逐文件与汇总 digest，任何改动/缺失/越界即非零退出。

不伪造 git 历史、不宣称 tag/签名；只回答「这一组字节是否与被记录的清单一致」。

用法：
  python3 tools/release_manifest.py build              # 生成 RELEASE_MANIFEST.json
  python3 tools/release_manifest.py verify             # 回源校验，全等 rc=0
  python3 tools/release_manifest.py verify --manifest X.json --root /path
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

# 运行时/历史产物：不随发布清单固定（会随每次心跳/取数变动）。
EXCLUDE_NAMES = {
    "heartbeat_log.jsonl", "agi_essay_result.json", "rsi_structure_result.json",
    "RELEASE_MANIFEST.json",
}
EXCLUDE_DIRS = {"__pycache__", ".git", ".pytest_cache", "build"}
EXCLUDE_SUFFIX = (".pyc", ".tmp", ".swp", ".log")  # pm2 运行日志属运行时产物，不随清单固定
# P1 整改（PRODUCTION_AUDIT_20261206）：发布指纹与推送范围同源。
# 与 tools/sync_via_api.py 的 LEDGER_RE 同款——runner 运行态台账不随发布清单固定，
# 否则每次心跳/beat 写入都会让 canonical_digest 抖动，且与推送排除口径冲突。
LEDGER_RE = re.compile(r"^life_kernel/data/[^/]+\.jsonl$")
MAX_FILE_BYTES = 32 * 1024 * 1024        # 单个文件上限（PDF/zip 等大件排除）


def _iter_files(root: Path):
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDE_DIRS)
        for fn in sorted(filenames):
            if fn in EXCLUDE_NAMES or fn.endswith(EXCLUDE_SUFFIX):
                continue
            full = Path(dirpath) / fn
            rel = full.relative_to(root).as_posix()
            if LEDGER_RE.match(rel):
                continue  # runner 台账：与推送排除同源
            if full.is_symlink():
                raise ValueError(f"发布清单拒绝符号链接: {rel}")
            try:
                if full.stat().st_size > MAX_FILE_BYTES:
                    continue
            except OSError:
                continue
            if not full.is_file():
                continue
            yield rel, full


def build(root: Path) -> dict:
    files = []
    for rel, full in _iter_files(root):
        h = hashlib.sha256()
        with full.open("rb") as fh:
            for chunk in iter(lambda: fh.read(1 << 20), b""):
                h.update(chunk)
        files.append({"path": rel, "sha256": h.hexdigest(),
                      "bytes": full.stat().st_size})
    files.sort(key=lambda e: e["path"])
    # 规范序列 digest：逐行 "sha256  path\n"，防歧义、可独立复算。
    canonical = "".join(f"{e['sha256']}  {e['path']}\n" for e in files)
    digest = hashlib.sha256(canonical.encode("utf-8")).hexdigest()
    return {
        "schema": "svl-release-manifest/v1",
        "policy": "不含 .git；逐文件 sha256 + 规范序列 digest；排除运行时产物与大件",
        "excluded_names": sorted(EXCLUDE_NAMES),
        "excluded_dirs": sorted(EXCLUDE_DIRS),
        "excluded_ledger_pattern": LEDGER_RE.pattern,  # P1：与 sync_via_api 同源
        "max_file_bytes": MAX_FILE_BYTES,
        "file_count": len(files),
        "canonical_digest": digest,
        "files": files,
    }


def verify(root: Path, manifest_path: Path) -> dict:
    expected = json.loads(manifest_path.read_text(encoding="utf-8"))
    current = build(root)
    exp_files = {e["path"]: e["sha256"] for e in expected["files"]}
    cur_files = current["files"]
    cur_map = {e["path"]: e["sha256"] for e in cur_files}
    missing = sorted(set(exp_files) - set(cur_map))
    added = sorted(set(cur_map) - set(exp_files))
    changed = sorted(p for p in set(exp_files) & set(cur_map)
                     if exp_files[p] != cur_map[p])
    digest_ok = current["canonical_digest"] == expected["canonical_digest"]
    ok = digest_ok and not missing and not added and not changed
    return {
        "ok": ok,
        "digest_ok": digest_ok,
        "expected_digest": expected["canonical_digest"],
        "current_digest": current["canonical_digest"],
        "n_expected": len(exp_files), "n_current": len(cur_map),
        "missing": missing, "added": added, "changed": changed,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("command", choices=("build", "verify"))
    ap.add_argument("--root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--manifest", default=None)
    args = ap.parse_args()
    root = Path(args.root).resolve()
    manifest = Path(args.manifest) if args.manifest else root / "RELEASE_MANIFEST.json"
    if args.command == "build":
        data = build(root)
        manifest.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n",
                            encoding="utf-8")
        print(f"RELEASE_MANIFEST_BUILT files={data['file_count']} "
              f"digest={data['canonical_digest']}")
        return 0
    result = verify(root, manifest)
    print("RELEASE_MANIFEST_VERIFY " + ("OK" if result["ok"] else "FAIL"))
    print(json.dumps(result, ensure_ascii=False))
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
