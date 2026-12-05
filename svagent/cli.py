"""svl-audit CLI — 一条命令完成「校验证据链 → 取证法官裁决 → 落证据」（审计 F7）。

暴露本仓核心能力给外部：给一段证据，出裁决，落可复核的取证痕迹。
原 28 道 check_* 是被动库、无生产调用点；本 CLI 是 FJ 取证入口的对外门面。

用法：
  python3 -m svagent.cli adjudicate            # 三道试点取证裁决（含链校验）
  python3 -m svagent.cli chain                 # 批量链审（32 目录完整度/锁状态）
  python3 -m svagent.cli bridge                # KB+取证缺口 → PDCA 消费痕迹
  svl-audit adjudicate                         # 安装后通过 console_scripts
"""
from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path
from typing import Any

_PKG_PARENT = Path(__file__).resolve().parent.parent


def _resolve_root() -> Path:
    """解析数据根：优先 SVL_REPO_ROOT，其次源码父目录。

    修复(外部报告 §F3 / 本仓审计 §4S473 C6)：wheel 安装后 __file__ 位于
    site-packages/svagent/，其父目录并无 audit_* / knowledge_base_store.json 等
    仓库数据。旧版静默用 site-packages 当根，导致 chain 空跑、bridge 找不到 KB。
    现支持显式环境变量指向源码仓；安装态缺数据时在 _require_data 里明确报错。
    """
    env = os.environ.get("SVL_REPO_ROOT")
    if env:
        return Path(env).expanduser().resolve()
    return _PKG_PARENT


_ROOT = _resolve_root()

# adjudicate/chain 需要的仓库级证据目录（wheel 不含这些历史档案）
_EVIDENCE_DIRS = ("audit_harnesspro", "audit_addy_critical_thinking", "audit_flashprove")


def _write_result(path: str, payload: dict[str, Any]) -> None:
    """--out 结果落盘：修复(审计 M-06) 原子写 + 拒绝跟随符号链接。

    旧版 Path(out).write_text 非原子且跟随符号链接——指向已存在文件时崩溃半写
    会破坏目标、且可借符号链接覆盖预期之外的路径。现复用 P0-3 的 atomic_write_text
    （同目录临时文件→fsync→os.replace），并在写前拒绝符号链接目标。
    """
    from .atomic_io import atomic_write_text
    target = Path(path)
    if target.is_symlink():
        raise ValueError(f"--out 拒绝写入符号链接目标: {target}")
    atomic_write_text(target, json.dumps(payload, ensure_ascii=False, indent=2))


def _require_data(kind: str) -> None:
    """安装态缺仓库数据时明确失败，避免静默产出空裁决（F3）。"""
    if kind == "evidence":
        missing = [d for d in _EVIDENCE_DIRS if not (_ROOT / d).is_dir()]
        if missing:
            raise FileNotFoundError(
                "取证/链审需要仓库证据目录，但未找到: " + ", ".join(missing) +
                "。当前数据根=" + str(_ROOT) +
                "。请设置 SVL_REPO_ROOT 指向含 audit_* 的源码仓，"
                "或从源码检出运行（wheel 安装不含历史证据档案）。"
            )


def cmd_adjudicate(args: argparse.Namespace) -> dict[str, Any]:
    _require_data("evidence")
    from .forensic_gates import adjudicate_all
    result = adjudicate_all()
    out = {
        "adjudications": result,
        "all_ok": all(v["action"] == "ok" for v in result.values()),
        "mode": "forensic",
    }
    if args.out:
        _write_result(args.out, out)
    return out


def cmd_chain(args: argparse.Namespace) -> dict[str, Any]:
    _require_data("evidence")
    from .evidence_chain import audit_all
    result = audit_all(str(_ROOT))
    summary = {k: v for k, v in result.items() if k != "reports"}
    if args.out:
        _write_result(args.out, result)
    return summary


def cmd_bridge(args: argparse.Namespace) -> dict[str, Any]:
    _require_data("evidence")
    from .growth_bridge import bridge_into_pdca, save_consumption
    from .knowledge_base import KnowledgeBase
    from .pdca import PDCALoop, Budget
    from .forensic_gates import adjudicate_all
    kb_path = _ROOT / "knowledge_base_store.json"
    if not kb_path.is_file():
        raise FileNotFoundError(
            "bridge 需要 knowledge_base_store.json，未找到于数据根 " + str(_ROOT) +
            "。请设置 SVL_REPO_ROOT 指向含该文件的源码仓。"
        )
    kb = KnowledgeBase.load(kb_path)
    adj = adjudicate_all()
    loop = PDCALoop(budget=Budget(max_cycles=2, patience=1, max_attempts=1))
    rep = bridge_into_pdca(loop, kb=kb, adjudications=adj)
    out = rep.to_dict()
    out["pdca_injected"] = len(loop._injected_opps)
    if args.out:
        save_consumption(rep, args.out)
    return out


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="svl-audit",
        description="svagent FJ 取证法官：证据链校验 → 取证裁决 → 落证据",
    )
    sub = p.add_subparsers(dest="command", required=True)
    for name, fn, helptext in (
        ("adjudicate", cmd_adjudicate, "三道试点取证裁决（含链校验）"),
        ("chain", cmd_chain, "批量证据链审（32 目录）"),
        ("bridge", cmd_bridge, "KB+取证缺口注入 PDCA 并落消费痕迹"),
    ):
        sp = sub.add_parser(name, help=helptext)
        sp.add_argument("--out", help="结果落盘路径（JSON）")
        sp.set_defaults(func=fn)
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        result = args.func(args)
    except Exception as e:
        print(json.dumps({"error": type(e).__name__, "message": str(e)},
                         ensure_ascii=False), file=sys.stderr)
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
