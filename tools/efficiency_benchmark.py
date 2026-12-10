#!/usr/bin/env python3
"""全流程效率基准（2026-12-10）：现场测量新规范体系 vs 旧流水账路径。

诚实口径（两类效率分开测，不混为一谈）：
  A. 机器时间（秒）：命令执行 CPU/墙钟时间——新旧都是亚秒，差距小。
  B. 上下文效率（token/字节）：Agent 为"确认现状+查规范"必须读入的文本量——
     这才是"记忆变弱/流程变慢"的真正大头，也是本轮效率提升的主战场。

只读、不联网、不写文件。输出 JSON 可复算。
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY = sys.executable


def _timed(cmd: list[str]) -> tuple[float, str]:
    t = time.perf_counter()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
    return time.perf_counter() - t, p.stdout


def measure() -> dict:
    # ── 新路径：status 工具 ──
    t_state, out_state = _timed([PY, "tools/status.py", "--state"])
    t_sop, out_sop = _timed([PY, "tools/status.py", "--sop", "accept"])
    t_quick, out_quick = _timed([PY, "tools/status.py", "--quick"])

    new_bytes = len(out_state.encode()) + len(out_sop.encode()) + len(out_quick.encode())
    new_time = t_state + t_sop + t_quick

    # ── 旧路径：手工通读 handoff 找权威数字 + 读治理文档查规范 ──
    handoff = (ROOT / "SESSION_HANDOFF.md").read_bytes()
    docs = ["AGENTS.md", "OPERATING_AUTHORITY.md", "PUSH_POLICY.md", "WORK_ITEMS.md", "REPOSITORY_MAP.md"]
    old_bytes = len(handoff) + sum((ROOT / d).stat().st_size for d in docs)

    # 旧路径机器时间：grep 权威行 + cat 治理文档（模拟人工检索动作）
    t0 = time.perf_counter()
    subprocess.run(["grep", "-n", "权威现状", "SESSION_HANDOFF.md"], cwd=ROOT,
                   capture_output=True)
    subprocess.run(["cat"] + docs, cwd=ROOT, capture_output=True)
    old_time = time.perf_counter() - t0

    # token 估算：中文按 1.5 字节/token 保守估（UTF-8 中文 3 字节，取中间偏保守）
    old_tokens = int(old_bytes / 2)
    new_tokens = int(new_bytes / 2)

    return {
        "schema": "efficiency-benchmark/v1",
        "note": "A=机器时间(秒)；B=上下文文本量(字节/token)，主战场是B——Agent 必须读入的文本量",
        "new_path": {
            "status_state_sec": round(t_state, 4),
            "status_sop_sec": round(t_sop, 4),
            "status_quick_sec": round(t_quick, 4),
            "total_sec": round(new_time, 4),
            "bytes": new_bytes,
            "tokens_est": new_tokens,
        },
        "old_path": {
            "total_sec": round(old_time, 4),
            "bytes": old_bytes,
            "tokens_est": old_tokens,
            "handoff_bytes": len(handoff),
            "docs_bytes": old_bytes - len(handoff),
        },
        "speedup": {
            "context_bytes_x": round(old_bytes / new_bytes, 1),
            "context_tokens_x": round(old_tokens / new_tokens, 1) if new_tokens else None,
            # 诚实说明：grep/cat 的机器 CPU 时间是亚秒级，本就不是瓶颈；
            # 真正瓶颈是 Agent 必须读入的上下文 token。故 wall_time 不参与 3× 判定。
            "wall_time_note": (
                f"旧路径 grep+cat 机器时间 {old_time:.4f}s，新路径 status {new_time:.4f}s；"
                "两者均亚秒，机器时间非瓶颈，效率提升以上下文文本量为准"
            ),
        },
        "verdict": "≥3×" if (old_bytes / new_bytes) >= 3 else "<3×",
    }


if __name__ == "__main__":
    r = measure()
    print(json.dumps(r, ensure_ascii=False, indent=2))
