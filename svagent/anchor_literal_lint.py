#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""锚字面量滞后 lint（ALL，advisor-only，§4S903 补记 / §8 shift-left）。

缺陷背景：§4S901 根修 remediation_convergence.py 与四模块互锁锚后，25 个测试文件里
``sha8("svagent/x.py") == "<旧锚>"`` / ``assertEqual(_sha8("svagent/x.py"), "<旧锚>")``
一类**直写字面量断言**未随 live 锚同步（§4S901 的 rebase 映射只对「当轮 live sha」
做替换，历史旧 token 不在映射内），导致这些测试在 QUICK GREEN 下静默变红。
本 lint 把该检查左移到可自动执行层：扫描测试目录中的锚字面量断言，与文件现场 sha8
逐一比对，不匹配即 STALE_ANCHORS。

边界：只读、stdlib-only、不联网、不 spawn、不改任何文件、不进判定链、不自封等级。
"""
from __future__ import annotations

import glob
import hashlib
import os
import re

_SIX = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

# sha8("path.py") == "token"
_PAT_A = re.compile(r"""sha8\(\s*["']([\w/.\-]+)["']\s*\)\s*==\s*["']([0-9a-f]{8})["']""")
# assertEqual(_sha8("path.py"), "token")
_PAT_B = re.compile(r"""assertEqual\(\s*_sha8\(\s*["']([\w/.\-]+)["']\s*\)\s*,\s*["']([0-9a-f]{8})["']""")


def _sha8(path: str) -> str:
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:8]


def scan(root: str = "tests", base: str = ".") -> dict:
    """扫描 root 下 *.py 的锚字面量断言，与 base 目录下现场文件 sha8 比对。"""
    files = sorted(glob.glob(os.path.join(root, "*.py")))
    assertions = 0
    mismatches = []
    for p in files:
        try:
            text = open(p, encoding="utf-8").read()
        except OSError:
            continue
        for pat in (_PAT_A, _PAT_B):
            for m in pat.finditer(text):
                rel, tok = m.group(1), m.group(2)
                target = rel if os.path.isabs(rel) else os.path.join(base, rel)
                if not os.path.exists(target):
                    continue
                assertions += 1
                cur = _sha8(target)
                if cur != tok:
                    mismatches.append({"test": p, "target": rel,
                                       "written": tok, "live": cur})
    return {
        "schema": "anchor-literal-lint/v1",
        "files_scanned": len(files),
        "assertions_checked": assertions,
        "mismatches": mismatches,
        "status": "CLEAN" if not mismatches else "STALE_ANCHORS",
        **_SIX,
    }


def selfcheck() -> dict:
    return {"schema": "anchor-literal-lint-selfcheck/v1", **_SIX}
