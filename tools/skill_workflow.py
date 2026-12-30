#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S841 流程型 skill 工作流 CLI（advisor-only，不进判定链）。

子命令：
  list                     列出已引入的 Δ>0 流程型 skill 与一手消融证据
  route  --task "<描述>"   任务→流程路由建议（元技能机制化）
  check  --workflow <id> --target <文件> [--json]
                           对产物执行该流程的确定性结构检查（exit 0/1）
  assumptions <a> <b> ...  Surface Assumptions 格式化（非平凡任务动手前）

边界：全部只读；不联网、不 spawn、不写盘；输出为建议，采纳权在用户。
"""
from __future__ import annotations

import argparse
import json
import sys

sys.path.insert(0, ".")

from svagent.skill_workflows import (  # noqa: E402
    WORKFLOW_ORDER,
    WORKFLOWS,
    check_adr_entry,
    check_append_only,
    check_constraints_declared,
    check_source_citations,
    check_spec_before_impl,
    check_tdd_witness,
    declare_assumptions,
    load_json_target,
    load_target,
    route_task,
)

_CHECKERS = {
    "constraint-driven": lambda p: check_constraints_declared(load_target(p)),
    "spec-driven": lambda p: check_spec_before_impl(load_target(p), impl_started=True),
    "test-driven": lambda p: check_tdd_witness(load_json_target(p)),
    "documentation-and-adrs": lambda p: check_adr_entry(load_target(p)),
    "source-driven": lambda p: check_source_citations(load_target(p)),
}


def cmd_list(_args: argparse.Namespace) -> int:
    print("已引入本仓工作流的流程型 skill（Δ>0，真实 LLM 两臂消融，"
          "audit_skill_ablation26_20261228/summary_20261228.json）：")
    for wf_id in WORKFLOW_ORDER:
        w = WORKFLOWS[wf_id]
        print(f"  {w['skill']:<34} Δjudge={w['delta_judge_mean']:+.4f} "
              f"({w['wins']}W/{w['ties']}T/{w['losses']}L)")
        print(f"    触发：{w['trigger']}")
        print(f"    契约：{w['contract']}")
    print("\n边界：advisor-only；不进判定链、不自动采纳、不碰冻结面；终局裁定权归用户。")
    return 0


def cmd_route(args: argparse.Namespace) -> int:
    routes = route_task(args.task)
    if not routes:
        print("未命中任何流程路由词；默认走 constraint-driven 先列约束。")
        return 0
    for r in routes:
        w = WORKFLOWS[r["workflow"]]
        print(f"→ {r['workflow']}  (Δ{w['delta_judge_mean']:+.4f})  命中：{'、'.join(r['hits'])}")
    print("建议：按首位候选走对应契约；动手前先 declare assumptions。")
    return 0


def cmd_check(args: argparse.Namespace) -> int:
    if args.workflow == "shipping-and-launch":
        res = {"ok": False,
               "findings": ["shipping 门用 launch_checklist(results_dict) 编排，"
                            "四项实测结果由既有守卫产出，不在此处重判"]}
    elif args.workflow == "using-agent-skills":
        res = {"ok": False,
               "findings": ["元技能用 route 子命令；无产物可检"]}
    elif args.workflow == "append-only":
        # 专用用法：--target new 文件，--baseline old 文件
        res = check_append_only(load_target(args.baseline), load_target(args.target))
    else:
        checker = _CHECKERS.get(args.workflow)
        if checker is None:
            print(f"未知流程：{args.workflow}；可选：{', '.join(sorted(WORKFLOWS))} + append-only",
                  file=sys.stderr)
            return 2
        res = checker(args.target)
    if args.json:
        print(json.dumps(res, ensure_ascii=False))
    else:
        print(("PASS" if res["ok"] else "FAIL") +
              ("" if res["ok"] else "："))
        for f in res["findings"]:
            print(f"  - {f}")
    return 0 if res["ok"] else 1


def cmd_assumptions(args: argparse.Namespace) -> int:
    print(declare_assumptions(args.assumptions))
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("list").set_defaults(func=cmd_list)
    r = sub.add_parser("route")
    r.add_argument("--task", required=True)
    r.set_defaults(func=cmd_route)
    c = sub.add_parser("check")
    c.add_argument("--workflow", required=True)
    c.add_argument("--target", required=True)
    c.add_argument("--baseline", help="append-only 用：历史文本文件")
    c.add_argument("--json", action="store_true")
    c.set_defaults(func=cmd_check)
    a = sub.add_parser("assumptions")
    a.add_argument("assumptions", nargs="+")
    a.set_defaults(func=cmd_assumptions)
    args = ap.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
