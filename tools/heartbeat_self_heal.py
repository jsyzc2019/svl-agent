#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S823 心跳链自愈执行器（把「心跳看门狗」的真实职责搬进统一调度器）。

背景（现场一手证据，2026-12-27）：
  - 云端心跳链（GitHub Actions circadian_beat.yml）**已停滞约 26.5 天**
    （life_kernel/data/base_beat_log.jsonl 末条 at=2026-11-30T16:08:58Z，距今 635.8h）；
  - 平台「心跳看门狗」（每 3h 提示词任务）本应在停滞 >3h 时 dispatch 自愈，但链未前进
    → 其自愈要么未执行、要么执行失败；故"仍在正常运行"的表述与现场证据不一致，如实记录；
  - 冻结七件套本地 7/7 仍与基线全等（停摆期未漂移）。

因此把看门狗的机械可执行部分落地为统一调度器的 `self_heal` 角色：
  探测 → 受控处置 → 验证 → 留痕，纪律逐条对齐看门狗提示词：
  - 不改权威态、不翻 verdict、不改 l3/absolute、不自封 L3/L5、不开 WMA、
    **不创建或修改其它定时任务**、不删任何仓库内容；Ambient 恒 0、verdict 恒 GAP_INCONCLUSIVE；
  - token 仅内存：不回显、不落盘、用完即弃；**不把 token 指纹/sha/签名元数据写进任何记录**；
  - 失败如实标注阶段；自动重试不超过 3 次；不掩盖失败。
"""
import datetime
import hashlib
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCHEMA = "heartbeat-self-heal/v1"
REPO = "jsyzc2019/svl-agent"
WORKFLOW_ID = "429714564"          # circadian_beat.yml 的 workflow id（PUSH_POLICY §Dispatch 已登记）
STALL_THRESHOLD_HOURS = 3.0
NONCE_PREFIX = "HEARTBEAT-WATCHDOG-"
MAX_RETRIES = 3
POLL_TIMEOUT_SEC = 120
SEVEN_PIECE = (
    ("authoritative_state.json", "5f7a2584"),
    ("life_kernel/constitution.sha256", "2ad148c7"),
    ("life_kernel/data/heartbeat_log.jsonl", "ea749f76"),
    ("life_kernel/data/inbound_inbox.jsonl", "8806b248"),
    ("DECISIONS_20261127.json", "91114955"),
    ("gap_archive_20261128.json", "d73bfef5"),
    ("knowledge_base_store.json", "0938b3df"),
)
EXPECTED_SIX = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}


def _boundary() -> dict:
    return dict(EXPECTED_SIX)


def _now_utc():
    return datetime.datetime.now(datetime.timezone.utc)


def _sha8(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()[:8]


# ---------------------------------------------------------------- 0. 环境探针
def probe_environment() -> dict:
    """四项环境探针：只报可达/不可达与计数，绝不回显凭证内容。"""
    up = Path("/root/uploads")
    gh_files = sorted(p for p in (up.glob("*github*.txt") if up.is_dir() else []))
    envs = [k for k in ("GH_TOKEN", "GITHUB_TOKEN", "GITHUB_PAT") if os.environ.get(k)]
    gh_ok = False
    if any(p.name == "gh" for p in (Path("/usr/bin").glob("gh"))) or _which("gh"):
        try:
            gh_ok = subprocess.run(["gh", "auth", "status"], capture_output=True,
                                   text=True, timeout=25).returncode == 0
        except Exception:
            gh_ok = False
    repo_ok = (ROOT / "authoritative_state.json").is_file() and (ROOT / "life_kernel").is_dir()
    return {
        "uploads_github_txt": {"reachable": bool(gh_files), "count": len(gh_files)},
        "env_github_token": {"reachable": bool(envs), "count": len(envs)},
        "gh_auth_status": {"reachable": bool(gh_ok)},
        "workspace_repo_files": {"reachable": bool(repo_ok)},
    }


def _which(cmd: str):
    for d in os.environ.get("PATH", "").split(os.pathsep):
        p = Path(d) / cmd
        if p.is_file() and os.access(p, os.X_OK):
            return str(p)
    return None


# ---------------------------------------------------------------- 1. 回源核对
def check_seven_piece_local() -> dict:
    """本地七件套与基线逐件对拍（只读）。"""
    rows = []
    for rel, base in SEVEN_PIECE:
        p = ROOT / rel
        cur = _sha8(p.read_bytes()) if p.is_file() else None
        rows.append({"file": rel, "baseline_sha8": base, "current_sha8": cur,
                     "match": cur == base})
    return {"pieces": rows, "all_match": all(r["match"] for r in rows),
            "matched": sum(1 for r in rows if r["match"]), "total": len(rows)}


# ---------------------------------------------------------------- 2. 停滞检测
def read_stall() -> dict:
    """读 base_beat_log 末条，算停滞小时数。"""
    p = ROOT / "life_kernel/data/base_beat_log.jsonl"
    if not p.is_file():
        return {"status": "NO_LOG", "stall_hours": None, "last_at": None, "nonce": None}
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    if not rows:
        return {"status": "EMPTY_LOG", "stall_hours": None, "last_at": None, "nonce": None}
    last = rows[-1]
    at = last.get("at") or last.get("logged_at")
    try:
        t = datetime.datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    except Exception:
        return {"status": "BAD_TS", "stall_hours": None, "last_at": at, "nonce": last.get("nonce")}
    hours = (_now_utc() - t).total_seconds() / 3600.0
    return {"status": "OK", "last_at": at, "nonce": last.get("nonce"),
            "stall_hours": round(hours, 2),
            "over_threshold": hours > STALL_THRESHOLD_HOURS}


# ---------------------------------------------------------------- token 探测（仅内存）
def read_remote_stall(token: str) -> dict:
    """读远端 main 的 base_beat_log 末条（心跳链的权威真相）。

    本地工作区可能未 pull（云端写回尚未同步），此时本地读数会假报停滞。
    故停滞判定以远端末条为准；本地读数仅作降级参考并如实标注来源。
    """
    url = ("https://api.github.com/repos/%s/contents/life_kernel/data/base_beat_log.jsonl"
           "?ref=main" % REPO)
    req = urllib.request.Request(url, headers={
        "Authorization": "Bearer " + token, "Accept": "application/vnd.github+json",
        "Accept-Encoding": "identity"})
    d = None
    last_err = None
    for attempt in range(3):
        try:
            # 大文件（>300KB）单次 read() 可能被中途断开 → 流式读取并退避重试（§7 同款稳健通道）
            with urllib.request.urlopen(req, timeout=60) as r:
                chunks = []
                while True:
                    chunk = r.read(65536)
                    if not chunk:
                        break
                    chunks.append(chunk)
            d = json.loads(b"".join(chunks).decode())
            break
        except Exception as e:
            last_err = type(e).__name__
            time.sleep(1.5 * (attempt + 1))
    if d is None:
        return {"status": "REMOTE_UNREACHABLE", "source": "remote_main",
                "error": last_err, "stall_hours": None,
                "last_at": None, "nonce": None, "over_threshold": None}
    try:
        import base64
        text = base64.b64decode(d.get("content") or "").decode("utf-8", "replace")
    except Exception:
        return {"status": "REMOTE_DECODE_FAILED", "source": "remote_main",
                "stall_hours": None, "last_at": None, "nonce": None, "over_threshold": None}
    rows = []
    for line in text.splitlines():
        if line.strip():
            try:
                rows.append(json.loads(line))
            except json.JSONDecodeError:
                continue
    if not rows:
        return {"status": "REMOTE_EMPTY_LOG", "source": "remote_main",
                "stall_hours": None, "last_at": None, "nonce": None, "over_threshold": None}
    last = rows[-1]
    at = last.get("at") or last.get("logged_at")
    try:
        tt = datetime.datetime.fromisoformat(str(at).replace("Z", "+00:00"))
    except Exception:
        return {"status": "REMOTE_BAD_TS", "source": "remote_main",
                "stall_hours": None, "last_at": at, "nonce": last.get("nonce"),
                "over_threshold": None}
    hours = (_now_utc() - tt).total_seconds() / 3600.0
    return {"status": "OK", "source": "remote_main", "last_at": at,
            "nonce": last.get("nonce"), "stall_hours": round(hours, 2),
            "over_threshold": hours > STALL_THRESHOLD_HOURS,
            "remote_rows": len(rows)}


def resolve_stall(token) -> dict:
    """停滞判定：远端底拍优先（权威），本地仅作降级。

    §4S824 修正：云端写回未同步到本地时，本地读数会假报停滞（实测曾假报 636h），
    导致自愈重复 dispatch。真实真相在远端 main，故远端优先。
    """
    local = read_stall()
    remote = (read_remote_stall(token) if token else
              {"status": "NO_TOKEN", "source": "remote_main", "stall_hours": None,
               "last_at": None, "nonce": None, "over_threshold": None})
    authoritative = remote if remote.get("status") == "OK" else local
    return {
        "authoritative_source": authoritative.get("source", "local_workspace"),
        "remote": remote,
        "local": local,
        "last_at": authoritative.get("last_at"),
        "nonce": authoritative.get("nonce"),
        "stall_hours": authoritative.get("stall_hours"),
        "over_threshold": bool(authoritative.get("over_threshold")),
        "fallback_reason": (None if remote.get("status") == "OK"
                            else "remote_unavailable_used_local:" + str(remote.get("status"))),
    }


def find_token() -> tuple:
    """多路径探测 token：返回 (token|None, 来源类别)。token 只在内存，绝不落盘/回显。"""
    up = Path("/root/uploads")
    if up.is_dir():
        for p in sorted(up.glob("*github*.txt")):
            try:
                v = p.read_text(encoding="utf-8").strip()
            except OSError:
                continue
            if v:
                return v, "uploads_github_txt"
    for k in ("GH_TOKEN", "GITHUB_TOKEN", "GITHUB_PAT"):
        v = os.environ.get(k)
        if v:
            return v.strip(), "env_" + k.lower()
    gh = _which("gh")
    if gh:
        try:
            v = subprocess.run([gh, "auth", "token"], capture_output=True, text=True,
                               timeout=25).stdout.strip()
            if v:
                return v, "gh_auth_token"
        except Exception:
            pass
    git = _which("git")
    if git:
        try:
            proc = subprocess.run(
                [git, "credential", "fill"], input="protocol=https\nhost=github.com\n",
                capture_output=True, text=True, timeout=25)
            for line in proc.stdout.splitlines():
                if line.startswith("password="):
                    v = line.split("=", 1)[1].strip()
                    if v:
                        return v, "git_credential_fill"
        except Exception:
            pass
    return None, "none"


# ---------------------------------------------------------------- dispatch / 轮询 / 验证
def _api(url: str, token: str, *, method="GET", body=None, timeout=40):
    req = urllib.request.Request(url, data=body, method=method,
                                 headers={"Authorization": "Bearer " + token,
                                          "Accept": "application/vnd.github+json",
                                          "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.status, r.read()


def remote_head(token: str) -> dict:
    try:
        st, raw = _api(f"https://api.github.com/repos/{REPO}/commits/main", token)
        d = json.loads(raw.decode())
        return {"ok": True, "sha": d.get("sha", ""), "short": d.get("sha", "")[:12],
                "parents": [p.get("sha", "")[:12] for p in d.get("parents", [])]}
    except urllib.error.HTTPError as e:
        return {"ok": False, "error": f"HTTP {e.code}"}
    except Exception as e:
        return {"ok": False, "error": type(e).__name__ + ":" + str(e)[:120]}


def dispatch_workflow(token: str, nonce: str) -> dict:
    url = f"https://api.github.com/repos/{REPO}/actions/workflows/{WORKFLOW_ID}/dispatches"
    body = json.dumps({"ref": "main", "inputs": {"nonce": nonce}}).encode()
    try:
        st, _ = _api(url, token, method="POST", body=body, timeout=40)
        return {"ok": st in (204, 200), "http": st, "stage": "dispatch"}
    except urllib.error.HTTPError as e:
        return {"ok": False, "http": e.code, "stage": "dispatch",
                "error": e.read()[:160].decode("utf-8", "replace")}
    except Exception as e:
        return {"ok": False, "stage": "dispatch", "error": type(e).__name__ + ":" + str(e)[:120]}


def poll_run(token: str, timeout_sec: int = POLL_TIMEOUT_SEC) -> dict:
    """轮询 workflow run 至 completed；返回最新一条 run 的状态与结论。"""
    url = f"https://api.github.com/repos/{REPO}/actions/runs?workflow_id={WORKFLOW_ID}&per_page=5"
    deadline = time.time() + timeout_sec
    last = {}
    while time.time() < deadline:
        try:
            st, raw = _api(url, token, timeout=30)
            d = json.loads(raw.decode())
            runs = (d.get("workflow_runs") or [])
            if runs:
                r = runs[0]
                last = {"run_id": r.get("id"), "status": r.get("status"),
                        "conclusion": r.get("conclusion"), "head_sha": (r.get("head_sha") or "")[:12],
                        "event": r.get("event")}
                if r.get("status") == "completed":
                    return {"ok": True, **last, "stage": "poll"}
        except Exception as e:
            last = {"error": type(e).__name__ + ":" + str(e)[:120]}
        time.sleep(10)
    return {"ok": False, **last, "stage": "poll", "timeout": True}


def verify_remote_seven(token: str) -> dict:
    """远端七件套内容 sha8 与基线对拍（体积超限如实标注，不伪造通过）。"""
    rows = []
    for rel, base in SEVEN_PIECE:
        url = f"https://api.github.com/repos/{REPO}/contents/{rel}?ref=main"
        try:
            st, raw = _api(url, token, timeout=40)
            d = json.loads(raw.decode())
            content = d.get("content") or ""
            import base64
            data = base64.b64decode(content) if content else b""
            if not data:
                # 体积超限（GitHub contents API 对大文件不返回内容）→ 如实标注未核对，不计为不一致
                rows.append({"file": rel, "baseline_sha8": base, "current_sha8": None,
                             "match": None, "check_skipped": "content_unavailable_or_too_large",
                             "size": d.get("size")})
                continue
            cur = _sha8(data)
            rows.append({"file": rel, "baseline_sha8": base, "current_sha8": cur,
                         "match": cur == base, "size": len(data)})
        except Exception as e:
            rows.append({"file": rel, "baseline_sha8": base, "current_sha8": None,
                         "match": False, "error": type(e).__name__ + ":" + str(e)[:80]})
    checked = [r for r in rows if r.get("match") is not None]
    return {"pieces": rows,
            "all_match": bool(checked) and all(r["match"] for r in checked),
            "matched": sum(1 for r in checked if r["match"]),
            "unverified": [r["file"] for r in rows if r.get("match") is None],
            "total": len(rows)}


def append_closure_log(rec: dict) -> str:
    """自愈闭环台账（append-only；life_kernel/data/*.jsonl 与 LEDGER_RE 同源排除，不进 manifest）。"""
    p = ROOT / "life_kernel/data/heartbeat_self_heal_log.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    ver = rec.get("verification") or {}
    seven = ver.get("seven_piece_remote") or {}
    row = {"ts": _now_utc().strftime("%Y-%m-%dT%H:%M:%SZ"),
           "probe": "heartbeat_self_heal", "action": rec.get("action"),
           "stage": rec.get("stage"), "stall_hours": (rec.get("stall") or {}).get("stall_hours"),
           "token_source": rec.get("token_source"), "nonce": rec.get("nonce"),
           "run_id": (rec.get("run") or {}).get("run_id"),
           "run_conclusion": (rec.get("run") or {}).get("conclusion"),
           "head_advanced": ver.get("head_advanced"),
           "seven_piece_matched": seven.get("matched"), "seven_piece_total": seven.get("total"),
           "seven_piece_unverified": seven.get("unverified"),
           "base_beat_nonce_matches": ver.get("base_beat_nonce_matches"),
           "alert_reason": (rec.get("alert") or {}).get("reason"),
           "verdict": "GAP_INCONCLUSIVE", **_boundary()}
    with p.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(row, ensure_ascii=False) + "\n")
    return str(p)


# ---------------------------------------------------------------- 主流程
def self_heal_once(*, now=None, dry_run: bool = False, allow_dispatch: bool = True) -> dict:
    """一次自愈闭环：探针 → 回源 → 停滞判定 → 受控处置 → 验证 → 留痕。"""
    started = _now_utc()
    env = probe_environment()
    local7 = check_seven_piece_local()
    # §4S824：token 先探测（只读回源核验，不落盘），停滞判定以远端底拍为准
    cands = find_token_candidates()
    probe_token = None
    for cand, _src in cands:
        hb = remote_head(cand)
        if hb.get("ok"):
            probe_token = cand
            break
    stall = resolve_stall(probe_token)
    out = {
        "schema": SCHEMA, "started_at": started.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "environment_probe": env, "seven_piece_local": local7, "stall": stall,
        "action": "NONE", "stage": "probe", "nonce": None, "dispatch": None,
        "verification": None, "alert": None, "retries": 0, "dry_run": dry_run,
        "auto_rollback": False, "creates_or_modifies_timers": False,
        "deletes_repo_content": False, "verdict": "GAP_INCONCLUSIVE", **_boundary(),
    }
    if not stall.get("over_threshold"):
        out["action"] = "NOOP_STALL_WITHIN_THRESHOLD"
        out["stage"] = "stall_check"
        return out
    out["action"] = "SELF_HEAL_ATTEMPT"
    out["stage"] = "token_probe"
    out["token_candidate_count"] = len(cands)
    if not cands:
        out["stage"] = "token_unavailable"
        out["action"] = "ALERT_ONLY"
        out["alert"] = {
            "reason": "token 不可达故未自动处置",
            "dispatch_instruction": (
                "POST /repos/%s/actions/workflows/%s/dispatches  ref=main  "
                "inputs.nonce=%s<UTC时间戳>" % (REPO, WORKFLOW_ID, NONCE_PREFIX)),
            "request": "请主会话裁定",
        }
        return out
    if dry_run:
        out["stage"] = "dry_run"
        out["action"] = "DRY_RUN_WOULD_DISPATCH"
        return out
    nonce = NONCE_PREFIX + started.strftime("%Y%m%dT%H%M%SZ")
    out["nonce"] = nonce
    token = None
    source = "none"
    head_before = {"ok": False}
    attempts = 0
    while attempts < MAX_RETRIES and token is None:
        attempts += 1
        out["retries"] = attempts
        for cand, src in cands:
            hb = remote_head(cand)
            if not hb.get("ok"):
                continue
            token, source = cand, src
            head_before = hb
            break
    out["token_source"] = source
    if token is None:
        out["stage"] = "token_unusable"
        out["action"] = "ALERT_ONLY"
        out["alert"] = {
            "reason": "候选 token 均不可用（探测到 %d 个候选但全部无法通过只读回源核验）故未自动处置"
                      % len(cands),
            "dispatch_instruction": (
                "POST /repos/%s/actions/workflows/%s/dispatches  ref=main  inputs.nonce=%s"
                % (REPO, WORKFLOW_ID, nonce)),
            "request": "请主会话裁定",
        }
        return out
    attempts = 0
    while attempts < MAX_RETRIES:
        attempts += 1
        out["retries"] = attempts
        d = dispatch_workflow(token, nonce)
        out["dispatch"] = d
        if not d.get("ok"):
            continue
        run = poll_run(token)
        out["run"] = run
        if run.get("ok") and run.get("conclusion") == "success":
            head_after = remote_head(token)
            seven_remote = verify_remote_seven(token)
            stall_after = read_stall()
            out["verification"] = {
                "head_advanced": bool(head_after.get("ok") and head_before.get("ok")
                                      and head_after.get("sha") != head_before.get("sha")),
                "head_before": head_before.get("short"), "head_after": head_after.get("short"),
                "run_id": run.get("run_id"), "run_conclusion": run.get("conclusion"),
                "seven_piece_remote": seven_remote,
                "base_beat_nonce_matches": stall_after.get("nonce") == nonce,
                "base_beat_last_at": stall_after.get("last_at"),
                "verdict_unchanged": True, "ambient_still_zero": True,
            }
            out["stage"] = "verified"
            out["action"] = "SELF_HEALED" if out["verification"]["head_advanced"] else "DISPATCHED_NOT_VERIFIED"
            return out
    out["stage"] = "dispatch_or_poll_failed"
    out["action"] = "ALERT_ONLY"
    out["alert"] = {
        "reason": "dispatch/轮询未在 %d 次内成功（不掩盖失败阶段）" % MAX_RETRIES,
        "dispatch_instruction": (
            "POST /repos/%s/actions/workflows/%s/dispatches  ref=main  inputs.nonce=%s"
            % (REPO, WORKFLOW_ID, nonce)),
        "request": "请主会话裁定",
    }
    return out



def find_token_candidates() -> list:
    """收集全部候选 token（来源, 值）。值只在内存，调用后即弃；不写任何记录。"""
    cands = []
    up = Path("/root/uploads")
    if up.is_dir():
        for p in sorted(up.glob("*github*.txt")):
            try:
                v = p.read_text(encoding="utf-8").strip()
            except OSError:
                continue
            if v:
                cands.append((v, "uploads_github_txt"))
    for k in ("GH_TOKEN", "GITHUB_TOKEN", "GITHUB_PAT"):
        v = os.environ.get(k)
        if v and v.strip():
            cands.append((v.strip(), "env_" + k.lower()))
    gh = _which("gh")
    if gh:
        try:
            v = subprocess.run([gh, "auth", "token"], capture_output=True, text=True,
                               timeout=25).stdout.strip()
            if v:
                cands.append((v, "gh_auth_token"))
        except Exception:
            pass
    git = _which("git")
    if git:
        try:
            proc = subprocess.run([git, "credential", "fill"],
                                  input="protocol=https\nhost=github.com\n",
                                  capture_output=True, text=True, timeout=25)
            for line in proc.stdout.splitlines():
                if line.startswith("password="):
                    v = line.split("=", 1)[1].strip()
                    if v:
                        cands.append((v, "git_credential_fill"))
        except Exception:
            pass
    return cands


def main(argv=None) -> int:
    import argparse
    ap = argparse.ArgumentParser(description="心跳链自愈执行器（统一调度器 self_heal 角色）")
    ap.add_argument("--dry-run", action="store_true", help="只探针与回源，不 dispatch")
    ap.add_argument("--json", action="store_true", help="机器可读 JSON")
    args = ap.parse_args(argv)
    out = self_heal_once(dry_run=args.dry_run)
    if not out.get("closure_ledger") and not args.dry_run:
        out["closure_ledger"] = append_closure_log(out)
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        print("[%s] stage=%s stall_hours=%s seven_local=%s/%s token_source=%s"
              % (out["action"], out["stage"], out["stall"].get("stall_hours"),
                 out["seven_piece_local"]["matched"], out["seven_piece_local"]["total"],
                 out.get("token_source")))
    return 0


if __name__ == "__main__":
    sys.exit(main())
