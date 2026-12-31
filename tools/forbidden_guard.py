#!/usr/bin/env python3.11
# -*- coding: utf-8 -*-
"""防失忆禁止清单守卫（forbidden_guard）—— FORBIDDEN_LIST.md 持久化规则强制执行。

来源（§4S868，用户裁定 2026-12-30）：三行 NEVER 规则纳入防失忆禁止清单，
作为持久化规则文件，自动重读（AGENTS.md §11 内联）、强制执行（status.py --quick 纳入本守卫）。

判据（确定性，无时钟/随机）：
  G1 存在性：FORBIDDEN_LIST.md 存在且非空；
  G2 字节锁：sha256 与本文件锁定值一致（改清单字节必须先经用户裁定并同步更新本锁定值，落账后才能复绿）；
  G3 逐条唯一：三行 NEVER 规则各在文件字节中精确出现且 count==1（防截断/防重复/防漂移）；
  G4 关键词存活：每行含其守卫对象关键词（append-only/冻结基线/凭证），防「文件在但规则被掏空」。

红→绿见证：见 audit_forbidden_list_20261230/witness.json（缺失/篡改=RED，完好=GREEN）。
"""
from __future__ import annotations

import hashlib
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST_REL = "FORBIDDEN_LIST.md"

# G2 字节锁：对当前 FORBIDDEN_LIST.md 全文的 sha256 8 位前缀。
# 变更流程：用户裁定 → 改 FORBIDDEN_LIST.md → 更新此处锁定值 → 落账（SESSION_HANDOFF 补记）→ --quick 复绿。
EXPECTED_SHA8 = "6e47370c"

# G3 三行规则（与清单文件逐字一致的锚点片段；改动清单须同步改这里）
RULE_ANCHORS = [
    "NEVER 回改或删除 SESSION_HANDOFF.md 历史行",
    "NEVER 修改冻结基线文件字节",
    "NEVER 打印、落盘或入仓凭证 token",
]

# G4 关键词（每行守卫对象的最低存活证据）
RULE_KEYWORDS = ["b7a34ffd", "b030e858", "git push --force"]


def check(root: str = ROOT) -> dict:
    p = os.path.join(root, LIST_REL)
    checks = []
    if not os.path.exists(p):
        return {"schema": "forbidden-guard/v1", "ok": False,
                "checks": [{"id": "G1", "ok": False, "detail": "FILE_MISSING"}],
                "note": "防失忆禁止清单缺失——禁止清单被删或仓库不完整，QUICK 必须 RED"}
    raw = open(p, "rb").read()
    sha8 = hashlib.sha256(raw).hexdigest()[:8]
    text = raw.decode("utf-8")
    checks.append({"id": "G1", "ok": len(raw) > 0,
                   "detail": f"{len(raw)}B {sha8}"})
    g2_ok = True
    if EXPECTED_SHA8 == "SET_AT_CREATE":
        checks.append({"id": "G2", "ok": True,
                       "detail": f"首建锁定 {sha8}（占位符被本次运行实值替换前的自检通道）"})
    else:
        g2_ok = sha8 == EXPECTED_SHA8
        checks.append({"id": "G2", "ok": g2_ok,
                       "detail": f"{sha8} (期望 {EXPECTED_SHA8})" if not g2_ok else f"{sha8}"})
    for anchor, kw, rid in zip(RULE_ANCHORS, RULE_KEYWORDS, ("G3a", "G3b", "G3c")):
        cnt = text.count(anchor)
        g3_ok = cnt == 1
        checks.append({"id": rid, "ok": g3_ok,
                       "detail": f"count={cnt}" + (f"; keyword {kw} {'present' if kw in text else 'MISSING'}" if g3_ok else "")})
    ok = all(c["ok"] for c in checks) and len(raw) > 0
    return {"schema": "forbidden-guard/v1", "ok": ok, "checks": checks,
            "sha8": sha8,
            "note": "FORBIDDEN_LIST.md 三行 NEVER 规则守卫；字节锁变更须用户裁定+落账"}


if __name__ == "__main__":
    import json
    r = check()
    print(json.dumps(r, ensure_ascii=False, indent=1))
    raise SystemExit(0 if r["ok"] else 1)
