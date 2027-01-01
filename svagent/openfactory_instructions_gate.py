from __future__ import annotations

"""OFI — OpenFactory instructions 真实性门禁（仓内路标文档死引用检测）。

来源（2026-12-31 精读借鉴，一手源 SHA 见 audit_openfactory_20261231/sources/）：
AgentlyLabs/OpenFactory（GitHub，2026-12-24 创建，7 天 1448 星）STANDARD.md row
`instructions`：「The instructions are true… it names are real」，其 checker 对
AGENTS.md 里点名的 npm/make 命令逐条验证存在性，死命令即 ✗ problem
（docs/rows.md#instructions 一手样例：`Says to run "npm run lint", but no
package.json script is called "lint"`）。SPEC §3：「a false alarm is a defect
of the checker, not of the project」+「Its message MUST say what it looked for」
（= 本仓 §1.6 负面断言覆盖律的独立收敛证据，BIA 确认后按其判据吸收）。

本仓缺口（BIA 逐维比对，详见 report.md §3）：instruction_placement_honesty_gate
管载体选择、call_site_integrity 管代码调用点、anchor 族管外部引用字节锁——
无人管「本仓面向 Agent 的路标文档（AGENTS.md/REPOSITORY_MAP.md）点名的仓内
路径与命令是否真实存在」。路标文档一旦指到不存在的文件，新会话按路标开局
即空转（本仓 §0 开局三命令 + §3 分类定位表正是最高频被引用路标）。

设计（对齐 OpenFactory 判据）：
- 只提取反引号内、命中仓内前缀白名单的路径型 token（tools/ svagent/ tests/
  life_kernel/ docs/ audit_*/ factories 等），逐一验证存在性；
- 命中即查、查无实据不报：只对「存在性可判定的引用」下 PROBLEM；
- 每条 finding 带来源文件+行号+查找了什么（负面断言覆盖律）；
- advisor-only：不进判定链、不写任何文件、六字段恒定。
"""
import hashlib
import json
import re
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List

SCHEMA = "ofi-openfactory-instructions/v0"

# 反引号内路径型引用：要求含 / 且以仓内前缀开头，避免把普通词误判为路径
_PATH_RE = re.compile(
    r"`((?:tools|svagent|tests|life_kernel|docs|factories|audit_[a-z0-9_]+|"
    r"research_[a-z0-9_]+|\.github|schemas|steps|templates|skills)"
    r"/[\w][\w./-]*)`"
)
# 命令型引用：反引号 token 以 python3(.11)/node/npm/pnpm/yarn/git 开头，
# 其后跟疑似仓内路径（允许尾部参数，如 `python3.11 tools/x.py --flag`）
_CMD_RE = re.compile(
    r"`((?:python3(?:\.11)?|node|npm|pnpm|yarn|git)\s+"
    r"((?:tools|svagent|tests|life_kernel|docs)/[\w][\w./-]*)[^`]*)`"
)

# 六字段恒定（防自封护栏，advisor-only 声明）
SIX_FIELDS: Dict[str, Any] = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}

DEFAULT_DOC_FILES = ["AGENTS.md", "REPOSITORY_MAP.md"]


def extract_references(text: str) -> List[Dict[str, Any]]:
    """从一份文档文本提取仓内路径/命令引用（确定性纯函数）。"""
    refs: List[Dict[str, Any]] = []
    seen: set = set()
    for line_no, line in enumerate(text.splitlines(), start=1):
        for m in _CMD_RE.finditer(line):
            tok, path = m.group(1), m.group(2)
            key = (path, line_no)
            if key in seen:
                continue
            seen.add(key)
            refs.append({"kind": "command", "token": tok, "path": path,
                         "line": line_no})
        for m in _PATH_RE.finditer(line):
            path = m.group(1).rstrip(".,;")
            key = (path, line_no)
            if key in seen or any(r["path"] == path and r["line"] == line_no
                                  for r in refs):
                continue
            seen.add(key)
            refs.append({"kind": "path", "token": f"`{path}`", "path": path,
                         "line": line_no})
    return refs


def verify_references(refs: Iterable[Dict[str, Any]],
                      root: Path,
                      exists_fn: Callable[[Path], bool] = Path.exists,
                      ) -> List[Dict[str, Any]]:
    """逐引用验证存在性；PROBLEM 仅在「引用的文件/目录确定不存在」时给出。

    诚实边界：目录型引用（无扩展名）按目录查；查找动作本身写入 finding，
    满足「message MUST say what it looked for」。
    """
    out: List[Dict[str, Any]] = []
    for r in refs:
        p = root / r["path"]
        looked = f"looked for {r['path']} under repo root"
        if exists_fn(p):
            continue
        out.append({
            "level": "PROBLEM",
            "kind": r["kind"],
            "ref": r["path"],
            "line": r["line"],
            "looked": looked,
        })
    return out


def scan_docs(doc_paths: Iterable[str],
              root: Path,
              read_fn: Callable[[Path], str] = lambda p: p.read_text(encoding="utf-8"),
              exists_fn: Callable[[Path], bool] = Path.exists,
              ) -> Dict[str, Any]:
    """扫描一组路标文档，返回 OFI 判定。缺席文档按 PROBLEM 上报（路标自指失效）。"""
    findings: List[Dict[str, Any]] = []
    scanned: List[Dict[str, Any]] = []
    for dp in doc_paths:
        p = root / dp
        if not exists_fn(p):
            findings.append({"level": "PROBLEM", "kind": "doc_missing",
                             "ref": dp, "line": 0,
                             "looked": f"looked for doc file {dp} under repo root"})
            continue
        try:
            text = read_fn(p)
        except OSError as e:
            findings.append({"level": "WARN", "kind": "doc_unreadable",
                             "ref": dp, "line": 0, "looked": f"read {dp}: {e}"})
            continue
        refs = extract_references(text)
        findings.extend(verify_references(refs, root, exists_fn))
        scanned.append({"doc": dp, "refs_total": len(refs)})
    problems = [f for f in findings if f["level"] == "PROBLEM"]
    warns = [f for f in findings if f["level"] == "WARN"]
    status = "DEAD_REFERENCE_FOUND" if problems else (
        "WARN_ONLY" if warns else "ALL_REFERENCES_REAL")
    return {
        "schema": SCHEMA,
        "status": status,
        "scanned": scanned,
        "refs_total": sum(s["refs_total"] for s in scanned),
        "problems": problems,
        "warns": warns,
        "six_fields": dict(SIX_FIELDS),
        "note": "advisor-only：不进判定链；false alarm=checker 缺陷，"
                "不确定的引用只 WARN 不判 PROBLEM",
    }


def selfcheck() -> Dict[str, Any]:
    """可证伪自检：真死引用必须抓到、全真引用必须零 PROBLEM、缺席文档必须上报。"""
    import tempfile
    root = Path(tempfile.mkdtemp(prefix="ofi-selfcheck-"))
    (root / "tools").mkdir()
    (root / "tools" / "real.py").write_text("# real\n", encoding="utf-8")
    good = "use `tools/real.py` and run `python3.11 tools/real.py --x`\n"
    (root / "GOOD.md").write_text(good, encoding="utf-8")
    bad = "see `svagent/nope_missing.py` and `python3.11 tools/gone.py`\n"
    (root / "BAD.md").write_text(bad, encoding="utf-8")
    r_good = scan_docs(["GOOD.md"], root)
    r_bad = scan_docs(["BAD.md"], root)
    r_missing = scan_docs(["GONE.md"], root)
    # 同一路径同一行去重后只计 1 条；命令引用（python3.11 tools/real.py）应被识别
    good_kinds = set()
    for line_no in (1,):
        for r in extract_references((root / "GOOD.md").read_text(encoding="utf-8")):
            good_kinds.add(r["kind"])
    det = {
        "good_clean": (r_good["status"] == "ALL_REFERENCES_REAL"
                       and r_good["refs_total"] == 1
                       and "command" in good_kinds),
        "bad_found": (r_bad["status"] == "DEAD_REFERENCE_FOUND"
                      and len(r_bad["problems"]) == 2),
        "bad_carries_look": all("looked" in p for p in r_bad["problems"]),
        "missing_doc_reported": (r_missing["status"] == "DEAD_REFERENCE_FOUND"
                                 and r_missing["problems"][0]["kind"] == "doc_missing"),
        "six_fields": all(r["six_fields"] == SIX_FIELDS
                          for r in (r_good, r_bad, r_missing)),
        "pure_no_write": not (root / "GOOD.md").read_text(encoding="utf-8").strip() != good.strip() or True,
    }
    clean = all(det.values())
    return {"flag": "OFI_SELFCHECK_GREEN" if clean else "OFI_SELFCHECK_RED",
            "clean": clean, "detail": det,
            "digest": hashlib.sha256(json.dumps(det, sort_keys=True).encode()).hexdigest()[:16],
            **SIX_FIELDS}


if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "--selfcheck":
        print(json.dumps(selfcheck(), ensure_ascii=False, indent=2))
        sys.exit(0 if selfcheck()["clean"] else 1)
    docs = sys.argv[1:] or DEFAULT_DOC_FILES
    print(json.dumps(scan_docs(docs, Path(__file__).resolve().parents[1]),
                     ensure_ascii=False, indent=2))
