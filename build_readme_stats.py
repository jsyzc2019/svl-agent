#!/usr/bin/env python3
"""文档真值统计自动生成器（P2-2 / 审计 M-04）。

旧版只刷新 README 的 STATS 段，且字段陈旧（会拦门禁 38 / 测试项 1773）；
START_HERE / MECHANISM_MAP / REPOSITORY_MAP 的手写数字长期漂移（124/137/59/
2770/3154/1380/36…）。本版把所有数字改为从文件系统现场重算，统一写入四份
文档的 `<!-- DOCSTATS:START -->` / `<!-- DOCSTATS:END -->` 标记块：

  python3 build_readme_stats.py --write      # 回写四份文档
  python3 build_readme_stats.py              # 只打印四块 + JSON

纪律：只读源码/文件夹，不进判定、不改权威口径、token 真值 0。
所有数字来自实测；无法现场取得的一律标注来源，不臆造。
"""
import argparse
import ast
import glob
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

START = "<!-- DOCSTATS:START -->"
END = "<!-- DOCSTATS:END -->"
DOCS = ("README.md", "START_HERE.md", "MECHANISM_MAP.md", "REPOSITORY_MAP.md")

# 意见2治本（PRODUCTION_AUDIT_20261206 §1 修复方向第2条）：把权威态 round/tests 的
# 现场值落为结构化机器可读快照，供 authoritative_state.extract_reality() 优先读取。
# 字段稳定、不含时间戳——避免 runner/beat 抖动 manifest digest。
SNAPSHOT_JSON = ROOT / "LIVE_STATE_SNAPSHOT.json"
SNAPSHOT_SCHEMA = "live-state-snapshot/v1"


def _collect_only() -> int:
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    try:
        out = subprocess.run(
            [sys.executable, "-m", "pytest", "-p", "no:cacheprovider",
             "--override-ini=addopts=", "--collect-only", "-q"],
            cwd=ROOT, capture_output=True, text=True, timeout=180, env=env,
        ).stdout
        m = re.findall(r"(\d+) tests? collected", out)
        return int(m[-1]) if m else -1
    except Exception:
        return -1


def collect() -> dict:
    # KB / 五件套 / 目录
    kb = json.loads((ROOT / "knowledge_base_store.json").read_text(encoding="utf-8"))
    five = ("manifest.json", "prereg.json", "gate_prereg.json", "engine.py", "result.json")
    dirs = [d for d in ROOT.iterdir() if d.is_dir() and d.name.startswith("audit_")]
    full = sum(1 for d in dirs if all((d / f).exists() for f in five))

    # check_* 门禁函数（AST）
    gates = 0
    for p in (ROOT / "svagent").glob("*.py"):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError, OSError):
            continue
        gates += sum(1 for n in ast.walk(tree)
                     if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef))
                     and n.name.startswith("check_"))

    # 模块 / 注册表
    sys.path.insert(0, str(ROOT))
    import svagent as S
    import svagent.mechanism_selfcheck as M
    sv_py = sorted(ROOT.glob("svagent/*.py"))
    modules_excl_init = sum(1 for p in sv_py if p.name != "__init__.py")
    registry_entries = len(S._LAZY)
    registered_modules = len({m for m, _ in S._LAZY.values()})
    v = M.run_mechanism_selfcheck()
    b = M.detect_registration_blindspot()

    # 测试项 / 测试文件
    collected = _collect_only()
    test_files = len(glob.glob(str(ROOT / "tests" / "*.py"))) + \
        len(glob.glob(str(ROOT / "life_kernel" / "tests" / "*.py")))

    # 预注册完整性
    from svagent.prereg_integrity import check_prereg_integrity
    pi = check_prereg_integrity()

    # 进度（commentary 最高节 / 账本最高 4S 节）
    commentary = (ROOT / "commentary.md").read_text(encoding="utf-8")
    max_sec = max((int(s) for s in re.findall(r"§(\d+)", commentary)), default=0)
    ledger = (ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8")
    max_4s = max((int(s) for s in re.findall(r"<!-- §4S(\d+)", ledger)), default=0)

    # 动词分层（注册表 key 前缀）
    verb = {}
    for k in S._LAZY:
        for pfx in ("live_", "check_", "adjudicate_", "audit_", "guard_", "detect_", "verify_"):
            if k.startswith(pfx):
                verb[pfx] = verb.get(pfx, 0) + 1
                break
        else:
            verb["other"] = verb.get("other", 0) + 1

    return {
        "kb_items": len(kb.get("items", [])),
        "audit_dirs": len(dirs),
        "five_piece": full,
        "gate_functions": gates,
        "tests_collected": collected,
        "test_files": test_files,
        "last_section": max_sec,
        "ledger_section": max_4s,
        "svagent_modules": modules_excl_init,
        "registry_entries": registry_entries,
        "registered_modules": registered_modules,
        "selfcheck_total": v.total,
        "selfcheck_no_contract": v.n_no_contract,
        "blindspot": (b.defined_count, b.registered_count, b.covered_count),
        "boundary_violations": len(v.boundary_violations) if hasattr(v, "boundary_violations") else 0,
        "prereg_total": pi.total,
        "prereg_ok": pi.ok,
        "prereg_drift": pi.drift,
        "verb": verb,
    }


def render(doc: str, s: dict) -> str:
    head = [
        START,
        "## 仓库现状（自动生成 · 运行 `python3 build_readme_stats.py --write` 刷新，勿手改）",
        "",
        "| 指标 | 数值 | 来源（现场实测） |",
        "|---|---|---|",
    ]
    # 历史锚点行：proof_claim_comparator 的 prereg(20261201) 冻结了
    # 「| 测试项 | 1773 |」作为 soundness 对照（svagent/compounding_archive_view.py
    # 的 _STATS_TESTS_RE 精确匹配此标签）。P2-2 现场重算不能改写该历史锁，故保留此行
    # 并显式标注来源；真实现场值改到「现场测试项」行。两者并存、互不冒充。
    common = [
        ("推导进度", f"§1–§{s['last_section']}", "`commentary.md` 最高节"),
        ("交接账本", f"§4S{s['ledger_section']}", "`SESSION_HANDOFF.md` 最高节标记"),
        ("知识库条目", s["kb_items"], "`knowledge_base_store.json`"),
        ("会拦门禁 check_*", s["gate_functions"], "`svagent/*.py` AST 扫描"),
        ("测试项", 1773, "历史 soundness 锚点 20261201（非现场值，勿改；现场值见下行）"),
        ("现场测试项", s["tests_collected"], "`pytest --collect-only` 现场实测"),
        ("测试文件", s["test_files"], "`tests/` + `life_kernel/tests/`"),
        ("可执行模块", s["svagent_modules"], "`svagent/*.py`（不含 `__init__.py`）"),
        ("注册入口 / 模块", f"{s['registry_entries']} / {s['registered_modules']}", "`svagent._LAZY`"),
        ("自检用例 / no_contract", f"{s['selfcheck_total']} / {s['selfcheck_no_contract']}",
         "`run_mechanism_selfcheck()`"),
        ("盲区 defined/registered/covered", " / ".join(map(str, s["blindspot"])),
         "`detect_registration_blindspot()`"),
        ("边界违规", s["boundary_violations"], "`run_mechanism_selfcheck()`"),
        ("预注册完整性", f"{s['prereg_ok']}/{s['prereg_total']}，drift {s['prereg_drift']}",
         "`check_prereg_integrity()`"),
        ("证据目录", f"{s['audit_dirs']}（五件套齐全 {s['five_piece']}）", "`audit_*/` 实测"),
    ]
    focus = {
        "README.md": None,
        "START_HERE.md": None,
        "MECHANISM_MAP.md": [("注册入口动词分层",
                              " / ".join(f"{k}{v}" for k, v in sorted(s["verb"].items())),
                              "`svagent._LAZY` key 前缀")],
        "REPOSITORY_MAP.md": None,
    }.get(doc)
    rows = common + (focus or [])
    body = [f"| {k} | {v} | {src} |" for k, v, src in rows]
    tail = [
        "",
        "> 诚实边界：模拟线（autopoiesis/self_evolving/telos/axiology/mechanism/estimation）",
        "> 的输出均标注 `evidence_scope: synthetic`，是方法演示，不外推为真实世界自进化能力。",
        END,
    ]
    return "\n".join(head + body + tail)


def write_doc(doc: str, s: dict) -> bool:
    p = ROOT / doc
    if not p.exists():
        return False
    text = p.read_text(encoding="utf-8")
    block = render(doc, s)
    if START in text and END in text:
        new = re.sub(re.escape(START) + r".*?" + re.escape(END), lambda _: block, text, flags=re.S)
    else:
        # 无标记：插到首个二级标题之后
        m = re.search(r"^## .+$", text, flags=re.M)
        idx = m.end() if m else 0
        new = text[:idx] + "\n\n" + block + "\n" + text[idx:]
    p.write_text(new, encoding="utf-8")
    return True


def write_snapshot(s: dict) -> dict:
    """落结构化机器快照：round/tests 现场值来自 collect() 已真跑的机器源。

    - tests_collected: `pytest --collect-only` 现场实测（_collect_only）
    - live_round: 账本最高 `<!-- §4S\\d+ -->` 章节标记（ledger_section）
    不含时间戳/随机字段，重复 --write 字节幂等，避免 manifest digest 抖动。
    只读真实机器源，不手工录入数字。返回写入的快照 dict。
    """
    snap = {
        "schema": SNAPSHOT_SCHEMA,
        "tests_collected": s["tests_collected"],
        "live_round": "§4S%d" % s["ledger_section"] if s["ledger_section"] else None,
        "tests_source": "pytest --collect-only (build_readme_stats._collect_only)",
        "round_source": "SESSION_HANDOFF.md 最高 <!-- §4S\\d+ --> 章节标记",
    }
    SNAPSHOT_JSON.write_text(
        json.dumps(snap, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return snap


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="回写四份文档的 DOCSTATS 块")
    ap.add_argument("--doc", help="只处理单份文档（默认全部）")
    args = ap.parse_args()

    # L3 事务化（用户裁定 2026-12-30「扎实根治诚实清单」）：--write 全程持派生文档
    # 租约；他人持锁则 SKIP（rc=75）绝不并发交错写；写完文档+快照后**同事务重建
    # RELEASE_MANIFEST**（legacy 只写不重建 = 2026-12-30 全量 pytest 期间整点调度
    # 重写派生文档致 manifest 中途失配 4 用例假红的竞态根因）。
    from tools import derived_doc_lease as L
    if args.write:
        try:
            with L.lease("build_readme_stats"):
                _write_all(args)
                mb = subprocess.run(
                    [sys.executable, "tools/release_manifest.py", "build"],
                    cwd=ROOT, capture_output=True, text=True, timeout=600)
                ok = mb.returncode == 0
                print("MANIFEST_REBUILD: " + ("OK" if ok else "FAIL " + mb.stdout[-300:] + mb.stderr[-300:]))
                if not ok:
                    sys.exit(1)
        except L.LeaseHeld as e:
            print(f"SKIP_LEASE: {e}")
            sys.exit(L.SKIP_EXIT)
    else:
        _print_all(args)


def _write_all(args) -> None:
    s = collect()
    docs = (args.doc,) if args.doc else DOCS
    for d in docs:
        ok = write_doc(d, s)
        print(f"{d}: {'已刷新' if ok else '不存在/跳过'}")
    # 意见2治本：仅全量 --write（非 --doc 单文档）时落机器快照
    if not args.doc:
        snap = write_snapshot(s)
        print("SNAPSHOT: " + json.dumps(snap, ensure_ascii=False))
    print("\nSTATS_JSON=" + json.dumps(s, ensure_ascii=False))


def _print_all(args) -> None:
    s = collect()
    docs = (args.doc,) if args.doc else DOCS
    for d in docs:
        print(f"\n===== {d} =====")
        print(render(d, s))
    print("\nSTATS_JSON=" + json.dumps(s, ensure_ascii=False))


if __name__ == "__main__":
    main()
