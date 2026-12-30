#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""memory_cycle —— 记忆蒸馏与验证样本欠账可视（unified_scheduler 只读角色）。

根治对象（prereg fbc1c196，audit_toolchain_sufficiency_20261229，引用面实测）：
  - 记忆蒸馏是用户裁定的永久项目（AGENTS §9），但 memory_distiller 零调度驱动，
    蒸馏只在会话手动触发，无会话触及即静默停摆（机制空转）；
  - 验证样本库（144 条）建成后无周期收割通路，将退化回『一次性样本零引用』老病。

本包装器每日一次（04:00 后，与 consolidation 03:00 错峰）做**只读欠账盘点**：
  - memory_distiller.distill()：确定性蒸馏，报「待蒸馏候选」与 skipped 明细计数；
  - memory_distiller.validate_kb()：KB schema 体检（只报告不回改）；
  - validation_sample_bank.harvest(write=False)：只读回收候选计数（写库须 --write+授权，V4）；
  - validation_sample_bank.stats()：库总量。
全程不写 KB、不写 bank、不写任何日志（写入闸门原样保留：TRUST_ROOT_ACK / authorization-ref）；
输出单行 JSON 摘要（供 unified_scheduler detail 抓取）；异常如实 FAILED exit 1，不伪造成功。
auto_adopt_allowed=False；不进判定链；终裁权归用户。
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
for p in (str(ROOT), str(ROOT / "tools")):
    if p not in sys.path:
        sys.path.insert(0, p)

import memory_distiller as MD  # noqa: E402
import validation_sample_bank as VSB  # noqa: E402

SCHEMA = "memory-cycle-watch/v1"


def _distill_snapshot(root: str = str(ROOT)) -> dict:
    """蒸馏快照（单跳以便测试注入故障）：候选计数 + digest8 + skipped 分类。"""
    d = MD.distill(root)
    skipped_kinds: dict[str, int] = {}
    for s in d.get("skipped", []):
        r = s.get("reason", "?")
        skipped_kinds[r] = skipped_kinds.get(r, 0) + 1
    return {"distill_candidates": len(d.get("candidates", [])),
            "distill_skipped": len(d.get("skipped", [])),
            "distill_skip_kinds": skipped_kinds,
            "distill_digest8": hashlib.sha256(d["digest"].encode()).hexdigest()[:8]}


def run() -> dict:
    out: dict = {"schema": SCHEMA, "status": "OK", "auto_adopt_allowed": False,
                 "note": "advisor-only 只读欠账可视：写入仍须 --write+授权"
                         "（KB:TRUST_ROOT_ACK / bank:V4），不自动采纳，不进判定链"}
    try:
        kb = MD.load_kb(str(ROOT))
        out["kb_count"] = len(kb.get("items", []))
        v = MD.validate_kb(str(ROOT))
        out["schema_drift"] = v["schema_drift"]
        out["schema_clean"] = v["schema_clean"]
        out.update(_distill_snapshot())
        h = VSB.harvest(write=False)
        out["harvest_candidates"] = len(h.get("candidates", []))
        out["harvest_skipped"] = len(h.get("skipped", []))
        s = VSB.stats()
        out["bank_total"] = s.get("total", 0)
    except Exception as e:  # 如实失败：调度器标 FAILED 上报，不静默吞错
        out["status"] = "FAILED"
        out["error"] = type(e).__name__ + ":" + str(e)[:200]
    return out


def main(argv=None) -> int:
    out = run()
    print(json.dumps(out, ensure_ascii=False))
    return 1 if out["status"] == "FAILED" else 0


if __name__ == "__main__":
    sys.exit(main())
