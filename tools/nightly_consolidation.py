#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""夜间巩固轨道 CLI —— 让人脑睡眠清理机制借鉴"真跑起来"的可执行入口。

用法：
    python3.11 tools/nightly_consolidation.py            # 打印画像报告到 stdout
    python3.11 tools/nightly_consolidation.py --json     # 机器可读 JSON
    python3.11 tools/nightly_consolidation.py --max N    # 限定真跑候选数（默认 12）

这是什么：一条**离线只读体检轨道**。它调 svagent.sleep_consolidation_gate.live_sweep()
现场 AST 冲刷全 svagent/*.py + 硬超时真跑候选判据 selfcheck，产出"僵尸分级画像"。

它不是什么：不是在线判定、不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不注册 _LAZY、
不联网、不 spawn、不写工作区、不改任何探针文件。分级只标记不删除；DORMANT 非废弃。
是否把某个候选转正/归档，终裁权在用户。

为什么它自己不是"新僵尸"：它有真实可执行的 main()，任何人可随时真跑、产出报告、可复核；
它的可运行性由本仓守卫测试守护。它不是躺着的判据，而是一条被真实调用的轨道。
但——它仍是候选机制（§9c），不因"能跑"就被采用进判定路径。selfcheck 全绿≠系统更健康（KB-R07）。
"""
from __future__ import annotations

import argparse
import json
import sys
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)


def render_text(sweep: dict) -> str:
    lines = []
    lines.append("=" * 68)
    lines.append("  夜间巩固轨道 · 离线判据体检画像（Sleep Consolidation）")
    lines.append("=" * 68)
    lines.append(f"  扫描 py 模块        : {sweep['all_py_modules']}")
    lines.append(f"  含判据入口模块      : {sweep['scanned_modules']}")
    lines.append(f"  硬超时真跑候选      : {sweep['n_real_run']}")
    lines.append(f"  副作用检查          : {sweep['side_effect']}")
    lines.append("  --- 稳态分级（SHY，只标记不删除）---")
    lines.append(f"    AWAKE（清醒/clean绿）: {sweep['n_awake']}")
    lines.append(f"    SCORED_ONLY（评分型）: {sweep['n_scored']}")
    lines.append(f"    NO_CONTRACT（无契约）: {sweep['n_no_contract']}")
    lines.append(f"    DORMANT（沉睡/未跑） : {sweep['n_dormant']}")
    lines.append("  --- 画像明细（前 20 条）---")
    for p in sweep["portraits"][:20]:
        el = f"{p['elapsed_ms']}ms" if p.get("elapsed_ms") is not None else "-"
        lines.append(f"    [{p['grade']:12s}] {p['module']:38s} {p['replay_outcome']:14s} {el}")
    if len(sweep["portraits"]) > 20:
        lines.append(f"    ... 其余 {len(sweep['portraits']) - 20} 条（--json 查看全部）")
    lines.append("-" * 68)
    lines.append("  边界：verdict=GAP_INCONCLUSIVE / 不进门禁 / 不翻三值 / 不自封 GREEN")
    lines.append("        分级只标记不删除；DORMANT 非废弃，转正/归档由用户裁定。")
    lines.append("=" * 68)
    return "\n".join(lines)


def main(argv=None):
    ap = argparse.ArgumentParser(description="夜间巩固轨道：离线判据体检画像（只读）")
    ap.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    ap.add_argument("--max", type=int, default=12, help="限定真跑候选数（默认 12）")
    args = ap.parse_args(argv)

    from svagent.sleep_consolidation_gate import live_sweep, selfcheck
    sc = selfcheck()
    sweep = live_sweep(max_replay=max(0, args.max))

    if args.json:
        print(json.dumps({"selfcheck": sc, "sweep": sweep}, ensure_ascii=False, indent=2, default=str))
    else:
        print(render_text(sweep))
        print(f"\n[selfcheck] {sc['flag']}  shots={sc['shots']}  clean={sc['clean']}")
    # 退出码：仅当 selfcheck 未净或出现副作用时非零（真实体检信号，非判定）
    return 0 if (sc["clean"] and sweep["side_effect"] == "ZERO") else 2


if __name__ == "__main__":
    raise SystemExit(main())
