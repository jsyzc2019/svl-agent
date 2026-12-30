#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""账本历史行写守卫（L1，用户裁定 2026-12-30「扎实根治诚实清单」）。

缺陷（2026-12-30 R5 写回实测）：批量文本替换曾把历史行 §4S855 补记十一中的
四模块 sha8 误改，靠人工发现回退——「历史行零回改」此前只是纪律口号，无可执行检查。

本守卫把纪律变为检查：
  1. frozen_prefix_ok：前 HANDOFF_FROZEN_LINES 行字节 sha8 == HANDOFF_FROZEN_SHA8
     （与 tools/status.py 独立同口径重算，互为交叉验证而非复用其结果）；
  2. sections_unchanged：append-only 检查点 life_kernel/data/handoff_sections_checkpoint.json
     中登记过的每个章节（`<!-- §4S… -->` 至下一标记前）字节 sha8 必须不变；
  3. run_guard：两项合并，任一失败即 FAIL（断言失败，不是导入错误）；
  4. checkpoint 子命令：append 新章节后显式刷新检查点（只增不删不改）。

红线：只读账本；检查点文件 append-only；不进判定链、不自动采纳。
用法：
  python3.11 tools/history_line_guard.py            # 现场守卫，FAIL 时 rc=1
  python3.11 tools/history_line_guard.py --checkpoint  # append 后刷新检查点
"""
from __future__ import annotations

import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HANDOFF_REL = "SESSION_HANDOFF.md"
CHECKPOINT_REL = "life_kernel/data/handoff_sections_checkpoint.json"
HANDOFF_FROZEN_LINES = 2400
HANDOFF_FROZEN_SHA8 = "b7a34ffd"
MARKER_RE = re.compile(r"<!-- §4S\d+[^>]*-->")
# 切分规范化 v2：节字节剥离尾部纯空白后再哈希——文件末节的 EOF 换行在 append 时
# 必然变化（边界歧义），不属内容篡改；节内容字节仍受全量保护。v1 为无规范化。
NORMALIZATION = "rstrip-trailing-whitespace/v2"
CHECKPOINT_SCHEMA = "handoff-sections-checkpoint/v2"
# 六字段恒定（advisor-only 边界）
SIX_FIELDS = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
              "ambient_still_zero": True, "enters_verdict": False,
              "never_self_declare_L5": True}


def split_sections(text: str) -> dict[str, str]:
    """按 `<!-- §4S… -->` 标记切分章节；节字节剥离尾部纯空白（规范化 v2），
    返回 {标记原文: 章节全文}。内容字节（含行内与行间空白）仍全量受保护。"""
    marks = list(MARKER_RE.finditer(text))
    out: dict[str, str] = {}
    for i, m in enumerate(marks):
        end = marks[i + 1].start() if i + 1 < len(marks) else len(text)
        out[m.group(0)] = text[m.start():end].rstrip()
    return out


def frozen_prefix_sha8(data: bytes) -> str:
    head = b"".join(data.splitlines(keepends=True)[:HANDOFF_FROZEN_LINES])
    return hashlib.sha256(head).hexdigest()[:8]


def frozen_prefix_ok(data: bytes) -> bool:
    return frozen_prefix_sha8(data) == HANDOFF_FROZEN_SHA8


def load_checkpoint() -> dict:
    p = ROOT / CHECKPOINT_REL
    if not p.exists():
        return {"schema": CHECKPOINT_SCHEMA, "sections": {}}
    return json.loads(p.read_text(encoding="utf-8"))


def sections_unchanged(text: str, checkpoint: dict | None = None) -> list[dict]:
    """检查点里登记过的章节字节必须原样存在；返回不一致列表（空=通过）。"""
    cp = checkpoint if checkpoint is not None else load_checkpoint()
    secs = split_sections(text)
    drifted = []
    for mark, expect in cp.get("sections", {}).items():
        cur = secs.get(mark)
        if cur is None:
            drifted.append({"marker": mark, "kind": "missing"})
        elif hashlib.sha256(cur.encode("utf-8")).hexdigest()[:8] != expect["sha8"]:
            drifted.append({"marker": mark, "kind": "modified",
                            "expect_sha8": expect["sha8"],
                            "actual_sha8": hashlib.sha256(cur.encode("utf-8")).hexdigest()[:8]})
    return drifted


def run_guard(handoff_path: Path | None = None) -> dict:
    p = handoff_path or (ROOT / HANDOFF_REL)
    data = p.read_bytes()
    text = data.decode("utf-8")
    drifted = sections_unchanged(text)
    result = {
        "schema": "history-line-guard/v1",
        "frozen_prefix_ok": frozen_prefix_ok(data),
        "drifted_sections": drifted,
        "sections_checked": len(load_checkpoint().get("sections", {})),
        "ok": frozen_prefix_ok(data) and not drifted,
    }
    result.update(SIX_FIELDS)
    return result


def refresh_checkpoint(dry_run: bool = False) -> dict:
    """append 后刷新检查点：只增不删不改（历史登记永不重写）。
    schema 升级（v1→v2 规范化口径变化）属一次性诚实迁移：按新口径全量重登记，
    并在检查点内留 migration 记录；内容字节本身不改。"""
    text = (ROOT / HANDOFF_REL).read_text(encoding="utf-8")
    secs = split_sections(text)
    cp = load_checkpoint()
    migrating = cp.get("schema") != CHECKPOINT_SCHEMA
    if migrating:
        cp = {"schema": CHECKPOINT_SCHEMA, "normalization": NORMALIZATION,
              "sections": {}, "migration_note": "v1→v2：切分规范化剥离节尾纯空白后全量重登记（2026-12-30 §4S858 落账时发现 v1 末节 EOF 边界歧义）"}
    added, kept = [], 0
    for mark, body in secs.items():
        sha8 = hashlib.sha256(body.encode("utf-8")).hexdigest()[:8]
        if mark in cp["sections"]:
            if cp["sections"][mark]["sha8"] != sha8:
                raise RuntimeError(f"检查点章节 {mark} 字节已变，拒绝覆盖（先修历史行再刷新）")
            kept += 1
        else:
            cp["sections"][mark] = {"sha8": sha8, "bytes": len(body.encode("utf-8"))}
            added.append(mark)
    cp["schema"] = CHECKPOINT_SCHEMA
    cp["normalization"] = NORMALIZATION
    if not dry_run:
        p = ROOT / CHECKPOINT_REL
        p.write_text(json.dumps(cp, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {"added": added, "kept": kept, "total": len(cp["sections"]),
            "migrated_from_v1": migrating, "dry_run": dry_run, **SIX_FIELDS}


def main() -> int:
    if "--checkpoint" in sys.argv:
        r = refresh_checkpoint(dry_run="--dry-run" in sys.argv)
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0
    r = run_guard()
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
