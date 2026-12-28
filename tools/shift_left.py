#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S839 Shift-Left 工作流工具：缺陷捕获后的左移检查、红绿见证与记录。

用户项目 0 原话（2026-12-28）：
  Fix this and shift left. What could have caught this before I did?
  Add that, and show me that it fails without your fix.

子命令：
  prompt   --error "<观察到的错误>" [--caught-at ...]  输出原话模板与四步动作
  select   --candidates <json>                        选最早可捕获检查
  validate --record <json>                            校验缺陷记录（须红→绿见证）
  witness  --spec <json> [--out <json>]               在临时目录实跑红→绿见证
  record   --record <json> [--dry-run]               校验通过后 append-only 落账

默认零网络、零凭据读取；仅 witness 会起本地 pytest 子进程（临时目录，跑完即删）。
不改冻结面、不进判定链、不自动采纳。
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from svagent import shift_left_gate as G  # noqa: E402

DEFAULT_LEDGER = ROOT / "life_kernel" / "data" / "shift_left_log.jsonl"
WITNESS_TIMEOUT_SEC = 120


def _read_json(path: str | Path) -> dict:
    p = Path(path)
    if not p.is_file():
        raise FileNotFoundError(str(p))
    return json.loads(p.read_text(encoding="utf-8"))


def _now() -> str:
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _assert_ledger_path(path: Path, *, root: Path = ROOT) -> Path:
    rp = path.resolve()
    allowed = (Path(root) / "life_kernel" / "data").resolve()
    if rp.parent != allowed:
        raise ValueError(f"refuse to write shift-left ledger outside {allowed}: {rp}")
    return rp


def _tail(text: str, limit: int = 400) -> str:
    text = (text or "").strip()
    return text[-limit:]


def _run_one(srcdir: Path, node: str) -> dict:
    env = dict(os.environ)
    env["SHIFT_LEFT_TARGET"] = "target_gate.py"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    cmd = [sys.executable, "-m", "pytest", "-q", f"test_witness.py::{node}",
           "--override-ini=addopts=", "-p", "no:cacheprovider"]
    try:
        r = subprocess.run(cmd, cwd=str(srcdir), env=env, capture_output=True,
                           text=True, timeout=WITNESS_TIMEOUT_SEC)
        return {"exit_code": r.returncode, "stdout": _tail(r.stdout),
                "stderr": _tail(r.stderr), "command": " ".join(cmd)}
    except subprocess.TimeoutExpired:
        return {"exit_code": None, "stdout": "", "stderr": "timeout",
                "command": " ".join(cmd), "error": "timeout"}


def run_witness(spec_path: str | Path) -> dict:
    """在临时目录复现『无修复版本上失败、有修复版本上通过』。"""
    try:
        spec = _read_json(spec_path)
    except (OSError, json.JSONDecodeError) as e:
        return {"schema": "shift-left-witness-run/v1", "status": "SPEC_UNREADABLE",
                "reason": f"{type(e).__name__}: {e}", **_non_adopt()}
    for key in ("test_source", "with_fix_source", "node", "revert_patch"):
        if key not in spec:
            return {"schema": "shift-left-witness-run/v1", "status": "INVALID_SPEC",
                    "reason": f"missing {key}", **_non_adopt()}
    patches = spec.get("revert_patch")
    if not isinstance(patches, list) or not patches:
        return {"schema": "shift-left-witness-run/v1", "status": "INVALID_SPEC",
                "reason": "revert_patch must be a non-empty list", **_non_adopt()}
    test_src = ROOT / str(spec["test_source"])
    fix_src = ROOT / str(spec["with_fix_source"])
    if not test_src.is_file() or not fix_src.is_file():
        return {"schema": "shift-left-witness-run/v1", "status": "INVALID_SPEC",
                "reason": "test_source or with_fix_source missing", **_non_adopt()}
    with_text = fix_src.read_text(encoding="utf-8")
    without_text = with_text
    for i, p in enumerate(patches):
        if not isinstance(p, dict) or not isinstance(p.get("old"), str) or not isinstance(p.get("new"), str):
            return {"schema": "shift-left-witness-run/v1", "status": "INVALID_SPEC",
                    "reason": f"revert_patch[{i}] needs string old/new", **_non_adopt()}
        if without_text.count(p["old"]) != 1:
            return {"schema": "shift-left-witness-run/v1", "status": "INVALID_REVERT",
                    "reason": f"revert_patch[{i}].old does not match exactly once", **_non_adopt()}
        without_text = without_text.replace(p["old"], p["new"])
    if without_text == with_text:
        return {"schema": "shift-left-witness-run/v1", "status": "INVALID_REVERT",
                "reason": "revert_patch produced no change", **_non_adopt()}
    test_text = test_src.read_text(encoding="utf-8")
    node = str(spec["node"])
    with tempfile.TemporaryDirectory(prefix="shift-left-witness-") as td:
        base = Path(td)
        runs = {}
        for arm, module_text in (("without_fix", without_text), ("with_fix", with_text)):
            arm_dir = base / arm
            arm_dir.mkdir()
            (arm_dir / "test_witness.py").write_text(test_text, encoding="utf-8")
            (arm_dir / "target_gate.py").write_text(module_text, encoding="utf-8")
            runs[arm] = _run_one(arm_dir, node)

    def _status(run: dict, expected_rc: int) -> str:
        rc = run.get("exit_code")
        if rc == expected_rc:
            return "failed" if expected_rc == 1 else "passed"
        if rc is None:
            return "error"
        if rc == 1 and expected_rc == 0:
            return "failed"
        if rc == 5:
            return "error"
        return "error"

    witness = {
        "without_fix": _status(runs["without_fix"], 1),
        "with_fix": _status(runs["with_fix"], 0),
        "without_fix_exit_code": runs["without_fix"].get("exit_code"),
        "with_fix_exit_code": runs["with_fix"].get("exit_code"),
        "command": runs["with_fix"].get("command"),
    }
    gate = G.validate_witness(witness)
    status = gate["status"]
    if status != "WITNESS_PROVEN" and witness["without_fix"] == "failed" and witness["with_fix"] == "failed":
        status = "WITNESS_NOT_GREEN"
    return {
        "schema": "shift-left-witness-run/v1",
        "status": status,
        "name": spec.get("name"),
        "spec": str(spec_path),
        "spec_fingerprint": _sha16(spec),
        "witness": witness,
        "gate": gate,
        "runs": runs,
        "ts": _now(),
        **_non_adopt(),
    }


def append_record(record: dict, *, ledger_path: Path = DEFAULT_LEDGER,
                  dry_run: bool = False, root: Path = ROOT) -> dict:
    """校验记录后 append-only 写入台账；拒绝路径越界；不自动采纳。"""
    result = G.validate_record(record)
    if result["status"] != "ACCEPTED":
        return {"schema": "shift-left-record-write/v1", "status": "REJECTED",
                "check": result, **_non_adopt()}
    path = _assert_ledger_path(Path(ledger_path), root=root)
    row = {
        "schema": "shift-left-record/v1",
        "ts": _now(),
        "status": "ACCEPTED",
        "record": record,
        "check": result,
        **_non_adopt(),
    }
    if dry_run:
        return {"schema": "shift-left-record-write/v1", "status": "DRY_RUN_NO_WRITE",
                "ledger": str(path), "row": row, **_non_adopt()}
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False, separators=(",", ":")) + "\n")
    return {"schema": "shift-left-record-write/v1", "status": "APPENDED",
            "ledger": str(path), "fingerprint": result["fingerprint"], **_non_adopt()}


def _parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description="Shift-Left 缺陷修复工作流工具")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("prompt"); p.add_argument("--error", required=True); p.add_argument("--caught-at")
    s = sub.add_parser("select"); s.add_argument("--candidates", required=True)
    v = sub.add_parser("validate"); v.add_argument("--record", required=True)
    w = sub.add_parser("witness"); w.add_argument("--spec", required=True); w.add_argument("--out")
    r = sub.add_parser("record"); r.add_argument("--record", required=True)
    r.add_argument("--dry-run", action="store_true")
    r.add_argument("--ledger", default=str(DEFAULT_LEDGER))
    return ap.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = _parse_args(argv if argv is not None else sys.argv[1:])
    if args.cmd == "prompt":
        out = G.prompt_contract(args.error, caught_at=args.caught_at)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if out["status"] == "READY" else 1
    if args.cmd == "select":
        try:
            cands = _read_json(args.candidates)
            if isinstance(cands, dict):
                cands = cands.get("candidates")
        except (OSError, json.JSONDecodeError) as e:
            print(json.dumps({"status": "CANDIDATES_UNREADABLE", "reason": str(e)}, ensure_ascii=False))
            return 2
        out = G.select_earliest_check(cands)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if out["status"] in ("SELECTED", "NO_CATCHING_CHECK") else 1
    if args.cmd == "validate":
        try:
            rec = _read_json(args.record)
        except (OSError, json.JSONDecodeError) as e:
            print(json.dumps({"status": "RECORD_UNREADABLE", "reason": str(e)}, ensure_ascii=False))
            return 2
        out = G.validate_record(rec)
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0 if out["status"] == "ACCEPTED" else 1
    if args.cmd == "witness":
        out = run_witness(args.spec)
        if args.out:
            p = Path(args.out)
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps(out, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(json.dumps({k: out.get(k) for k in ("schema", "status", "name", "witness", "gate")},
                         ensure_ascii=False, indent=2))
        return 0 if out["status"] == "WITNESS_PROVEN" else 1
    if args.cmd == "record":
        try:
            rec = _read_json(args.record)
        except (OSError, json.JSONDecodeError) as e:
            print(json.dumps({"status": "RECORD_UNREADABLE", "reason": str(e)}, ensure_ascii=False))
            return 2
        try:
            out = append_record(rec, ledger_path=Path(args.ledger), dry_run=args.dry_run)
        except ValueError as e:
            print(json.dumps({"status": "PATH_REFUSED", "reason": str(e)}, ensure_ascii=False))
            return 2
        print(json.dumps({k: out.get(k) for k in ("schema", "status", "ledger", "fingerprint")},
                         ensure_ascii=False, indent=2))
        return 0 if out["status"] in ("APPENDED", "DRY_RUN_NO_WRITE") else 1
    return 2


def _sha16(obj) -> str:
    import hashlib
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False,
                                     separators=(",", ":")).encode("utf-8")).hexdigest()[:16]


def _non_adopt() -> dict:
    return {"auto_accepted": False, "auto_adopt_allowed": False, **G.EXPECTED_SIX}


if __name__ == "__main__":
    raise SystemExit(main())
