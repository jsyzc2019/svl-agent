"""证据链强制执行器 — 把 SHA256 锁从「声明性装饰」变成「有执行者的门禁」（审计 F2/F3）。

审计实测：篡改 prereg.json 后锁失配，但 engine.py 照跑并输出 ALL: True —— 锁无强制力。
本模块提供 verify_chain()（校验三锁 + 五件套完整度）与 require_intact()（失配即拒判），
供取证入口 adjudicate_* 与 engine.py 前置调用。

真实格式探测（32 个 audit 目录，不误判不放水）：
  - 单行锁：64 位 hex，校验同名 *.json（prereg.sha256 → prereg.json）；
  - 清单锁：每行 "<64hex>  <filename>"，逐行校验各源文件（source.sha256 / 部分 manifest.sha256）；
  - 历史目录命名/齐全度不一（32 目录仅 15 五件套齐全）——本模块如实标注，不伪造缺失证据。
"""
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

_HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")
_FIVE = ("manifest.json", "prereg.json", "gate_prereg.json", "engine.py", "result.json")
_CORE_LOCKS = ("prereg", "gate_prereg", "manifest")


def sha256_file(path: str | Path) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


@dataclass(frozen=True)
class LockCheck:
    lock: str
    kind: str          # single | manifest | missing_lock | missing_target
    ok: bool
    detail: str = ""


@dataclass(frozen=True)
class ChainReport:
    directory: str
    five_piece_complete: bool
    missing_files: tuple[str, ...]
    locks: tuple[LockCheck, ...]
    intact: bool          # 三锁全部 ok（缺失锁不算 ok）
    integrity_note: str   # 诚实标注：历史证据/五件套不齐/锁缺失等

    def to_dict(self) -> dict[str, Any]:
        return {
            "directory": self.directory,
            "five_piece_complete": self.five_piece_complete,
            "missing_files": list(self.missing_files),
            "locks": [{"lock": l.lock, "kind": l.kind, "ok": l.ok, "detail": l.detail}
                      for l in self.locks],
            "intact": self.intact,
            "integrity_note": self.integrity_note,
        }


def _parse_lock(text: str) -> tuple[str, str]:
    """返回 (kind, content)：单行 hex → single；多行/含文件名 → manifest。"""
    stripped = text.strip()
    lines = [ln.strip() for ln in stripped.splitlines() if ln.strip()]
    if len(lines) == 1 and _HEX64.match(lines[0].split()[0]):
        return "single", lines[0]
    return "manifest", stripped


def _check_single(lock_path: Path, name: str, root: Path) -> LockCheck:
    lock = lock_path.name
    hexv = lock_path.read_text(encoding="utf-8").strip().split()[0]
    target = None
    for cand in (root / (name + ".json"), root / name):
        if cand.is_file():
            target = cand
            break
    if target is None:
        return LockCheck(lock, "missing_target", False, "锁对应的目标文件不存在")
    ok = _HEX64.match(hexv) is not None and hexv.lower() == sha256_file(target).lower()
    return LockCheck(lock, "single", ok, "" if ok else f"锁失配: {target.name}")


def _resolve_lock_target(raw: str, lock_path: Path, root: Path) -> tuple[Path | None, str]:
    """把锁内路径解析为证据根内的真实文件；越界一律拒绝（审计 H-01 路径穿越）。

    历史锁路径基准不统一：有的相对锁所在目录（downloads/ALL_SHA256.txt 写纯
    basename），有的相对证据根（source.sha256 写 basename 或带顶层目录名）。
    两种基准都尝试，但解析结果的 realpath 必须落在 root 内。返回 (路径, 原因)：
    绝对路径/含 ../ → ABSOLUTE_PATH / TRAVERSAL；存在但 realpath 越界（含符号链接
    外指）→ OUT_OF_ROOT；候选文件均不存在 → MISSING_TARGET（历史锁列了未下载文件，
    属诚实标注而非穿越）。任何非 OK 结果都不建立索引。
    """
    if not raw or raw.startswith(("/", "\\")):
        return None, "ABSOLUTE_PATH"
    p = Path(raw)
    if ".." in p.parts or p.drive:
        return None, "TRAVERSAL"
    try:
        root_real = root.resolve()
    except OSError:
        return None, "UNRESOLVABLE"
    saw_candidate = False
    for base in (lock_path.parent, root):
        cand = base / p
        try:
            if not cand.is_file():
                continue
        except OSError:
            continue
        saw_candidate = True
        try:
            real = cand.resolve()
        except (OSError, RuntimeError):
            continue
        if real == root_real or root_real in real.parents:
            return real, "OK"
        return None, "OUT_OF_ROOT"
    return None, "MISSING_TARGET" if not saw_candidate else "UNRESOLVABLE"


def _check_manifest(lock_path: Path, root: Path) -> LockCheck:
    lock = lock_path.name
    bad: list[str] = []
    checked = 0
    for ln in lock_path.read_text(encoding="utf-8").splitlines():
        parts = ln.split()
        if len(parts) < 2 or not _HEX64.match(parts[0]):
            continue
        h, fn = parts[0], parts[1]
        src, why = _resolve_lock_target(fn, lock_path, root)
        if src is None:
            bad.append(fn + "(" + why + ")")
            continue
        checked += 1
        if h.lower() != sha256_file(src).lower():
            bad.append(fn)
    ok = checked > 0 and not bad
    return LockCheck(lock, "manifest", ok,
                     "" if ok else f"清单失配/缺失 {len(bad)} 项: {', '.join(bad[:5])}")


def verify_chain(directory: str | Path) -> ChainReport:
    """校验一个证据目录：三锁 + 五件套完整度，返回结构化报告（不抛错）。

    诚实适配历史形态：部分目录用 source.sha256 / evidence.sha256 清单锁替代
    manifest.sha256（如 audit_flashprove / audit_async_subagents）。manifest 锁缺失时
    回退到这些清单锁，并在 note 标注"清单代 manifest"——不放水也不误判。
    """
    root = Path(directory)
    missing = tuple(f for f in _FIVE if not (root / f).exists())
    checks: list[LockCheck] = []
    manifest_alternative = ""
    for name in _CORE_LOCKS:
        lp = root / (name + ".sha256")
        if not lp.exists():
            if name == "manifest":
                # 历史等价：source/evidence 清单锁代替 manifest 锁
                for alt in ("source", "evidence"):
                    ap = root / (alt + ".sha256")
                    if ap.exists():
                        chk = _check_manifest(ap, root)
                        checks.append(LockCheck(
                            name + ".sha256", "manifest_alt", chk.ok,
                            (chk.detail + f"（{alt}.sha256 清单代 manifest）") if not chk.ok
                            else f"{alt}.sha256 清单代 manifest",
                        ))
                        manifest_alternative = alt
                        break
                else:
                    checks.append(LockCheck(name + ".sha256", "missing_lock", False, "核心锁缺失"))
            else:
                checks.append(LockCheck(name + ".sha256", "missing_lock", False, "核心锁缺失"))
            continue
        kind, _ = _parse_lock(lp.read_text(encoding="utf-8"))
        if kind == "single":
            checks.append(_check_single(lp, name, root))
        else:
            checks.append(_check_manifest(lp, root))
    intact = all(c.ok for c in checks)
    alt_note = f"（{manifest_alternative} 清单代 manifest）" if manifest_alternative else ""
    if not missing and intact:
        note = f"五件套齐全、三锁校验通过{alt_note}"
    elif missing and intact:
        note = f"三锁校验通过{alt_note}，但五件套不齐（缺 {', '.join(missing)}）——历史证据，非同口径"
    elif not missing and not intact:
        note = "五件套齐全，但锁失配/缺失——禁止作为可信证据"
    else:
        note = f"历史证据：五件套不齐（缺 {', '.join(missing)}）且锁不完整——仅供参考，不可用于取证裁决"
    return ChainReport(str(root), not missing, missing, tuple(checks), intact, note)


def _collect_source_locks(root: Path, *, detailed: bool = False):
    """递归汇总目录下所有锁文件里的 (路径 -> hash)。

    修复(审计 F2 / 外部报告 §F2)：旧版只扫根层 *.sha256，漏掉了 downloads/
    子目录里的 ALL_SHA256.txt（默认证据源实际锁在这里），导致「锁存在却判 unlocked」
    的假阴性。现递归收集三类锁：*.sha256 与 *SHA256.txt 清单，以及 manifest.json
    里的 {path, sha256} 条目（部分历史目录如 audit_silent_failure 的 paper_flat.txt
    只锁在 manifest 中，manifest 本身又由 manifest.sha256 锁定）。

    修复(审计 H-01 路径穿越)：旧版用 Path(path).name 建索引，丢弃全部路径信息，
    使锁内 ../outside.txt 被当作证据根内的 outside.txt 接受。现每条路径先经
    _resolve_lock_target() 校验 realpath 在 root 内，越界条目拒收并记入 rejected；
    合法条目同时建「相对证据根路径」主键与「basename」兼容键（历史清单多写 basename）。
    detailed=True 时返回 (locked, rejected) 供 verify_sources 写入 trace。
    """
    locked: dict[str, str] = {}
    rejected: list[dict[str, str]] = []
    try:
        root_real = root.resolve()
    except OSError:
        root_real = root

    def add_entry(raw: str, digest: str, lock_path: Path) -> None:
        resolved, why = _resolve_lock_target(raw, lock_path, root)
        if resolved is None:
            rejected.append({"lock": str(lock_path), "path": raw, "reason": why})
            return
        low = digest.lower()
        locked[Path(raw).name] = low
        try:
            locked[resolved.relative_to(root_real).as_posix()] = low
        except ValueError:
            pass

    for lp in root.rglob("*"):
        if not lp.is_file():
            continue
        if lp.name == "manifest.json":
            try:
                mf = json.loads(lp.read_text(encoding="utf-8"))
            except (OSError, ValueError):
                continue
            # manifest 结构：{"sources": [{"path": ..., "sha256": ...}, ...]} 或顶层列表
            entries = mf.get("sources", mf.get("files", [])) if isinstance(mf, dict) else mf
            if isinstance(entries, list):
                for e in entries:
                    if not isinstance(e, dict):
                        continue
                    h, path = e.get("sha256"), e.get("path") or e.get("name")
                    if isinstance(h, str) and _HEX64.match(h) and isinstance(path, str):
                        add_entry(path, h, lp)
            continue
        if not (lp.name.endswith(".sha256") or lp.name.upper().endswith("SHA256.TXT")):
            continue
        try:
            lines = lp.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        for ln in lines:
            parts = ln.split()
            if len(parts) >= 2 and _HEX64.match(parts[0]):
                add_entry(parts[-1].lstrip("*"), parts[0], lp)
    if detailed:
        return locked, rejected
    return locked


def verify_sources(directory: str | Path, sources: list[str],
                   snapshot: dict[str, bytes] | None = None) -> dict[str, Any]:
    """精确校验取证实际使用的源文件：哈希须出现在目录某锁中且逐字匹配。

    修复(审计 F2 / 外部报告 §F2)：以前无锁来源只记入 unlocked 就放行，等于
    「核心锁通过 ≠ 本次证据已锁定」的缺口。现先看递归锁覆盖：锁存在且匹配→True，
    锁存在但不符→False(tampered)，无锁→None(unlocked)。是否拒判由调用方
    _require_chain 统一决定（默认拒判，显式 allow_unlocked_sources=True 才降级）。

    修复(审计 H-01 验读同源 TOCTOU)：snapshot 非 None 时用调用方一次读盘冻结的
    字节算哈希，绝不重新读盘；返回的 verified_digests 即「所验字节」的哈希，
    与 EvidenceBundle.from_snapshot() 产出的 source_sha256 同源可逐字对拍。
    snapshot 缺路径时记入 snapshot_missing 并拒判，绝不回退读盘重新开窗口。

    修复(审计 H-01 路径穿越)：锁内路径先经 containment 校验（越界条目拒收）；
    source 自身的 realpath 也必须落在证据根内，越界源记入 out_of_root 并按
    无锁(None) 处理——默认拒判，显式降级时 trace 仍带 out_of_root 标注。
    绝不再用 basename 跨根匹配锁（这正是 ../outside.txt 被接受的根因）。
    """
    root = Path(directory)
    try:
        root_real = root.resolve()
    except OSError:
        root_real = root
    locked, rejected = _collect_source_locks(root, detailed=True)
    checks: dict[str, bool] = {}
    verified: dict[str, str] = {}
    missing: list[str] = []
    out_of_root: list[str] = []
    for src in sources:
        p = Path(src)
        try:
            real = p.resolve()
            in_root = real == root_real or root_real in real.parents
        except (OSError, RuntimeError):
            real, in_root = None, False
        if snapshot is not None:
            key = str(p)
            if key not in snapshot:
                missing.append(key)
                continue
            actual = hashlib.sha256(snapshot[key]).hexdigest().lower()
        else:
            actual = sha256_file(p).lower()
        recorded = None
        if in_root:
            try:
                rel = real.relative_to(root_real).as_posix()
            except (ValueError, AttributeError):
                rel = None
            recorded = locked.get(rel) if rel else None
            if recorded is None:
                recorded = locked.get(p.name)  # 历史清单多写 basename，仅对根内文件兼容
        else:
            out_of_root.append(str(p))
        verified[p.name] = actual
        checks[p.name] = (recorded == actual) if recorded else None  # None=无锁/越界
    if missing:
        checks.update({Path(m).name: False for m in missing})
    return {
        "checks": checks,
        "verified_digests": verified,
        "same_byte_mode": snapshot is not None,
        "snapshot_missing": missing,
        "out_of_root": out_of_root,
        "rejected_lock_entries": rejected,
        "all_verified": not missing and not out_of_root
                        and all(v is True for v in checks.values()),
        "unlocked": [k for k, v in checks.items() if v is None],
        "tampered": [k for k, v in checks.items() if v is False],
    }


class ChainIntegrityError(RuntimeError):
    """证据链失配时抛出——取证入口/engine 捕获后拒判。"""


def require_intact(directory: str | Path) -> ChainReport:
    """强制执行：三锁全部通过才放行；失配/缺失即抛 ChainIntegrityError 拒判。"""
    report = verify_chain(directory)
    if not report.intact:
        bad = [f"{c.lock}:{c.detail or c.kind}" for c in report.locks if not c.ok]
        raise ChainIntegrityError(
            f"证据链失配，拒绝取证裁决: {directory} | " + "; ".join(bad)
        )
    return report


def audit_all(root: str | Path = "/workspace") -> dict[str, Any]:
    """批量链审：对全仓 audit_* 目录产出完整度/锁状态报告（诚实标注历史目录）。"""
    root = Path(root)
    dirs = sorted(d for d in root.iterdir()
                  if d.is_dir() and d.name.startswith("audit_"))
    reports = [verify_chain(d) for d in dirs]
    return {
        "total": len(reports),
        "five_piece_complete": sum(1 for r in reports if r.five_piece_complete),
        "three_locks_intact": sum(1 for r in reports if r.intact),
        "both_ok": sum(1 for r in reports if r.five_piece_complete and r.intact),
        "reports": [r.to_dict() for r in reports],
    }


def live_regression() -> dict:
    """自测：真目录放行；篡改锁拒判；清单锁识别；历史目录如实标注。"""
    checks: dict[str, bool] = {}
    root = Path(__file__).resolve().parent.parent
    evo = root / "audit_evosteer"
    checks["real_chain_intact"] = verify_chain(evo).intact
    checks["real_five_complete"] = verify_chain(evo).five_piece_complete

    # 篡改 prereg.json → 锁失配 → require_intact 拒判（临时改后必还原）
    import shutil, tempfile
    with tempfile.TemporaryDirectory() as td:
        tmp = Path(td) / "audit_tamper"
        shutil.copytree(evo, tmp)
        p = tmp / "prereg.json"
        p.write_text(p.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        checks["tamper_detected"] = not verify_chain(tmp).intact
        try:
            require_intact(tmp)
            checks["tamper_rejected"] = False
        except ChainIntegrityError:
            checks["tamper_rejected"] = True

    # H-01 路径穿越自测（审计补强）：../ 锁条目拒收；越界 source / 符号链接外指均拒判
    with tempfile.TemporaryDirectory() as td:
        base = Path(td)
        case = base / "audit_case"
        (case / "downloads").mkdir(parents=True)
        outside = base / "outside.txt"
        outside.write_text("OUTSIDE\n", encoding="utf-8")
        h = hashlib.sha256(outside.read_bytes()).hexdigest()
        lock = case / "downloads" / "ALL_SHA256.txt"
        lock.write_text(f"{h}  ../outside.txt\n", encoding="utf-8")
        locked, rejected = _collect_source_locks(case, detailed=True)
        checks["traversal_entry_rejected"] = (
            not locked and any(r["reason"] == "TRAVERSAL" for r in rejected))
        outside_check = verify_sources(case, [str(outside)])
        checks["outside_source_refused"] = (
            outside_check["all_verified"] is False and bool(outside_check["out_of_root"]))
        link = case / "link.txt"
        link.symlink_to(outside)
        lock.write_text(f"{h}  link.txt\n", encoding="utf-8")
        link_check = verify_sources(case, [str(link)])
        checks["symlink_escape_refused"] = (
            link_check["all_verified"] is False and bool(link_check["out_of_root"]))

    # 多行清单锁识别（不误判为失配）——挑一个已存在的清单锁目录
    aud = audit_all(str(root))
    checks["batch_ran"] = aud["total"] >= 30
    checks["no_false_all_intact"] = aud["three_locks_intact"] < aud["total"]
    return {"checks": checks, "all_passed": all(checks.values())}
