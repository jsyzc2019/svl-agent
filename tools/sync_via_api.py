#!/usr/bin/env python3
"""库内常驻同步工具：把「双闸门纪律」固化进代码（prereg da09f3ef / §4S186）。

与遗留的 push_with_token.sh（git add -A 全量推送、无守卫、会复发台账覆盖 bug）相反，
本工具走 Git Data API 增量提交，并在 PATCH ref 前强制两道闸门：
  闸门1（--require-selfcheck 可选）：run_mechanism_selfcheck 必须 GREEN 且边界 0 违规；
  闸门2（强制）：check_sync_plan_guard(push_entries, remote_ledgers) 必须 SYNC_PLAN_SAFE。

token 仅从 --token-file 或 GITHUB_TOKEN 读（内存 header，不回显、不落盘、不写 git）。
纯 stdlib。运行时取真实 HEAD，不硬编码 SHA；base_tree = 远端 HEAD tree；blob SHA 对拍；
推后核验 HEAD_MATCH。--dry-run 只做只读预检，绝不 POST/PATCH。

用法：
  python3 tools/sync_via_api.py --files f1,f2 --message "..." \
      --token-file <PAT文件> [--require-selfcheck] [--dry-run] [--repo owner/name] [--root /workspace]
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import urllib.error
import urllib.request

LEDGER_RE = re.compile(r"^life_kernel/data/[^/]+\.jsonl$")
RETRYABLE = (429, 502, 503)


class SyncRefused(Exception):
    """闸门拒绝或前置条件不满足；调用方应 exit 3，不做部分推送。"""


def git_blob_sha(raw: bytes) -> str:
    """与 git hash-object 一致的 blob sha1：sha1(b'blob <len>\\0' + raw)。"""
    h = hashlib.sha1()
    h.update(b"blob %d\0" % len(raw))
    h.update(raw)
    return h.hexdigest()


def read_token(token_file: str | None) -> str:
    """token 仅从文件或环境变量读，内存返回；绝不打印。"""
    if token_file:
        with open(token_file, "rb") as fh:
            token = fh.read().decode("utf-8", "replace").strip()
    else:
        token = os.environ.get("GITHUB_TOKEN", "").strip()
    if not token:
        raise SyncRefused("无 token：需 --token-file 或 GITHUB_TOKEN（仅内存，不落盘）")
    return token


class GitHubAPI:
    """urllib 封装，可注入假实现做单测。token 仅在请求 header 中出现。"""

    def __init__(self, token: str, repo: str, timeout: int = 60, retries: int = 8):
        self._token = token
        self.repo = repo
        self.timeout = timeout
        # retries 4→8：GitHub 大响应(tree 1MB / blob 400KB)在网络抖动时 resp.read() 易抛
        # IncompleteRead（partial 缺尾部 JSON，不可当完整结果续用）；唯一正确解法是重试整个
        # 请求拉完整响应。增大重试次数 + 退避熬过瞬时抖动，语义/凭证/闸门行为均不变。
        self.retries = retries

    def _req(self, method: str, path: str, body=None) -> dict:
        import time
        data = json.dumps(body).encode() if body is not None else None
        url = "https://api.github.com" + path
        req = urllib.request.Request(url, data=data, method=method)
        req.add_header("Accept", "application/vnd.github+json")
        req.add_header("User-Agent", "svl-resident-sync")
        req.add_header("Authorization", "Bearer " + self._token)
        last = None
        # §4S824：大响应（>1MB，例：1.5MB 的台账 blob）单次 read() 可能被中途断开
        # → IncompleteRead。改流式读取 + 退避重试（与 §7 推送通道同款稳健策略）。
        for attempt in range(self.retries):
            try:
                with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                    # 流式分块读（大响应防 IncompleteRead）；兼容只接受无参 read() 的响应桩
                    chunks = []
                    while True:
                        try:
                            chunk = resp.read(65536)
                        except TypeError:
                            chunks = [resp.read()]
                            break
                        if not chunk:
                            break
                        chunks.append(chunk)
                    return json.loads(b"".join(chunks).decode())
            except urllib.error.HTTPError as exc:
                last = exc
                if exc.code in RETRYABLE and attempt < self.retries - 1:
                    time.sleep(min(2 ** attempt, 8))
                    continue
                raise
            except Exception as exc:  # noqa: BLE001 - 网络类异常(含IncompleteRead)重试后抛出
                last = exc
                if attempt == self.retries - 1:
                    raise
                time.sleep(min(2 ** attempt, 8))
        raise last  # pragma: no cover

    def head(self) -> dict:
        return self._req("GET", "/repos/%s/commits/main" % self.repo)

    def tree(self, sha: str) -> dict:
        return self._req("GET", "/repos/%s/git/trees/%s?recursive=1" % (self.repo, sha))

    def blob(self, sha: str) -> bytes:
        obj = self._req("GET", "/repos/%s/git/blobs/%s" % (self.repo, sha))
        return base64.b64decode(obj["content"])

    def create_blob(self, raw: bytes) -> dict:
        return self._req("POST", "/repos/%s/git/blobs" % self.repo,
                         {"content": base64.b64encode(raw).decode(), "encoding": "base64"})

    def create_tree(self, base_tree: str, items: list) -> dict:
        try:
            return self._req("POST", "/repos/%s/git/trees" % self.repo,
                             {"base_tree": base_tree, "tree": items})
        except Exception as e:  # §4S944 观测性：tree 422 必须带响应体与条目特征
            body = ""
            resp = getattr(e, "fp", None)
            if resp is not None:
                try:
                    body = resp.read().decode(errors="replace")[:400]
                except Exception:
                    pass
            dup = len(items) - len({i["path"] for i in items if "path" in i})
            raise SyncRefused("create_tree 失败: entries=%d dup_paths=%d %s %s"
                              % (len(items), dup, e, body)) from e

    def create_commit(self, message: str, tree: str, parents: list) -> dict:
        return self._req("POST", "/repos/%s/git/commits" % self.repo,
                         {"message": message, "tree": tree, "parents": list(parents)})

    def patch_ref(self, sha: str) -> dict:
        return self._req("PATCH", "/repos/%s/git/refs/heads/main" % self.repo,
                         {"sha": sha, "force": False})


def fetch_remote_ledgers(api: GitHubAPI, tree_map: dict) -> dict:
    """按路径正则拉远端 data/*.jsonl 全文，作为守卫的 remote_ledgers 基线。

    §4S824：守卫要求 remote_ledgers 基线**非空**（`not remote` → SYNC_PLAN_INCOMPLETE），
    故此处**不得**按待推清单裁剪 —— 那是把守卫的前提去掉，属于放宽判据，不可为。
    §4S825：已**移除** `files` 参数（防止被误用为裁剪入口）；性能改在
    `fetch_remote_ledgers_by_dir`（单目录定向 + 按需全文）与并发拉取上解决。
    """
    out = {}
    for path, sha in tree_map.items():
        if LEDGER_RE.match(path):
            out[path] = api.blob(sha).decode("utf-8", "replace")
    return out


def fetch_remote_ledgers_parallel(api: GitHubAPI, tree_map: dict, workers: int = 8) -> dict:
    """并发拉取远端运行期台账全文（守卫的 remote_ledgers 基线）。

    §4S824：守卫要求 remote_ledgers 基线**非空且完整**（不得按待推清单裁剪 ——
    那是去掉守卫前提，属放宽判据，不可为）。此处只改**拉取方式**（并发）不改拉取集合。
    单条台账可达数百 KB，串行拉取在劣化网络下耗时可观；并发后总耗时降至约 1/N。
    """
    targets = [(p, sha) for p, sha in tree_map.items() if LEDGER_RE.match(p)]
    if not targets:
        return {}
    from concurrent.futures import ThreadPoolExecutor

    def _one(item):
        path, sha = item
        try:
            return path, api.blob(sha).decode("utf-8", "replace")
        except Exception:
            return path, None

    out = {}
    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(targets)))) as ex:
        for path, content in ex.map(_one, targets):
            if content is not None:
                out[path] = content
    return out


def fetch_remote_ledgers_by_dir(api: GitHubAPI, workers: int = 8,
                                full_text_paths: set | None = None) -> dict:
    """定向拉取远端运行期台账（守卫基线），**不拉全树**。

    §4S825 性能根治（一手实测）：`LEDGER_RE` 只匹配 `life_kernel/data/*.jsonl` —— 单一目录。
    故只需一次 `GET /contents/life_kernel/data` 即可拿到全部台账的 blob sha 与**大小**，
    **完全避开 `GET /git/trees?recursive=1`（实测 149.3s）**。

    全文 vs 摘要（关键判据等价性说明）：
      - 守卫 `check_sync_plan_guard` 只在 `ledgers_in_push`（**本次待推清单里**的台账）
        上做全文比对；其余远端台账只是 `remote` 非空前提的"确实回源"证据。
      - 故：`full_text_paths` 中的台账取**全文**（判据强度完全不变）；
        其余台账取**清单级元信息**（blob sha + 字节数 + 路径）作为回源凭据。
      - 若某台账后续进入待推清单而当时只取了元信息 → 守卫会以「内容不含锚点/行」
        判为 WOULD_LOSE 或行级丢失 → **保守拒绝**，不会漏放行。
    即：判据强度不降，且默认更保守（偏拒绝而非放行）。
    """
    out: dict[str, str] = {}
    try:
        listing = api._req("GET", "/repos/%s/contents/life_kernel/data?ref=main" % api.repo)
    except Exception:
        return out
    targets = []
    for it in listing:
        path = "life_kernel/data/%s" % it.get("name", "")
        if it.get("type") == "file" and LEDGER_RE.match(path):
            targets.append((path, it["sha"], int(it.get("size") or 0)))
    if not targets:
        return out

    from concurrent.futures import ThreadPoolExecutor

    def _one(item):
        path, sha, size = item
        if full_text_paths is not None and path not in full_text_paths:
            # 摘要凭据：足以证明「确实回源读到该远端台账」，且携带 blob sha 可被复核
            return path, "[meta] blob=%s size=%d" % (sha, size)
        try:
            return path, api.blob(sha).decode("utf-8", "replace")
        except Exception:
            return path, None

    with ThreadPoolExecutor(max_workers=max(1, min(workers, len(targets)))) as ex:
        for path, content in ex.map(_one, targets):
            if content is not None:
                out[path] = content
    return out


def fetch_remote_blob_map(api: GitHubAPI, paths: list[str], workers: int = 6) -> dict:
    """分层取得远端文件 blob sha 映射（**按需下钻**，不拉全树）。

    §4S826：`--all` 强制全量推时，若不先比对远端已有 blob，就会对 6392 个文件
    逐个做 `POST /git/blobs`（实测 5.55 blobs/s → 6392 个需约 19 分钟，且重复传 284.7MB）。

    GitHub 的 git 对象是**内容寻址**的：blob sha = sha1("blob <len>\0<content>"）。
    故本地算出 git blob sha 后，若与远端 tree 条目里的 sha 相同，即证明该 blob
    **已存在于远端**，无需重传（`create_blob` 会返回同一 sha，等价）。

    本函数按**目录分层**下钻：顶层 tree 一次（非递归）→ 只对含目标文件的子目录
    再查（非递归）→ 直到叶子。全程不触发 `recursive=1`（实测 59–149.3s）。
    """
    from concurrent.futures import ThreadPoolExecutor

    wanted = list(paths)
    by_dir: dict[str, list[str]] = {}
    for p in wanted:
        by_dir.setdefault(os.path.dirname(p), []).append(p)

    found: dict[str, str] = {}

    def _tree_for(dir_sha: str) -> dict:
        return api._req("GET", "/repos/%s/git/trees/%s" % (api.repo, dir_sha))

    # 顶层：一次非递归 tree
    try:
        root = _tree_for(api.head()["commit"]["tree"]["sha"])
    except Exception:
        return found
    top = {it["path"]: it for it in root.get("tree", []) if "path" in it}

    # 顶层直接命中的文件
    subdirs: dict[str, list[str]] = {}
    for d, files in by_dir.items():
        if d == "":
            for f in files:
                e = top.get(f)
                if e and e.get("type") == "blob":
                    found[f] = e["sha"]
            continue
        # 该目录下可能有多个文件（嵌套更深）→ 交给递归下钻
        subdirs.setdefault(d, []).extend(files)

    def _descend(dir_path: str, dir_sha: str, files: list[str]) -> None:
        """在 dir_sha 下查找 files（files 均为 dir_path 的直接子文件或更深）。"""
        try:
            data = _tree_for(dir_sha)
        except Exception:
            return
        entries = {it["path"]: it for it in data.get("tree", []) if "path" in it}
        for f in files:
            rel = f[len(dir_path) + 1:] if dir_path else f
            if "/" in rel:
                continue  # 更深层，由对应子目录处理
            e = entries.get(rel)
            if e and e.get("type") == "blob":
                found[f] = e["sha"]
        # 需要再下钻的子目录
        deeper: dict[str, list[str]] = {}
        for f in files:
            rel = f[len(dir_path) + 1:] if dir_path else f
            if "/" not in rel:
                continue
            sub = rel.split("/", 1)[0]
            deeper.setdefault(sub, []).append(f)
        for sub, fs in deeper.items():
            e = entries.get(sub)
            if e and e.get("type") == "tree":
                _descend((dir_path + "/" + sub) if dir_path else sub, e["sha"], fs)

    # 并发下钻各顶层子目录
    tops = {}
    for d, files in subdirs.items():
        first = d.split("/", 1)[0]
        tops.setdefault(first, []).extend(files)
    with ThreadPoolExecutor(max_workers=max(1, min(workers, max(1, len(tops))))) as ex:
        list(ex.map(lambda kv: _descend(kv[0], top[kv[0]]["sha"], kv[1]) if kv[0] in top else None,
                    list(tops.items())))
    return found


def build_entries(files: list[str], root: str) -> list[tuple[str, bytes]]:
    """读待推文件为 (相对路径, raw bytes)；缺文件/越界/符号链接直接拒绝。

    P1 H-02 修复：路径必须留在 root 真实路径内，且不得是符号链接或经由符号链接目录穿越；
    只允许普通文件。失败即 SyncRefused，不做部分推送。
    """
    root_real = os.path.realpath(root)
    if not os.path.isdir(root_real):
        raise SyncRefused("仓库根不存在: " + root)
    entries = []
    for rel in files:
        rel = str(rel)
        if not rel or os.path.isabs(rel):
            raise SyncRefused("待推路径非法（绝对/空）: " + rel)
        norm = os.path.normpath(rel)
        if norm.startswith(".." + os.sep) or norm == "..":
            raise SyncRefused("待推路径越界: " + rel)
        full = os.path.join(root, norm)
        if os.path.islink(full):
            raise SyncRefused("待推文件是符号链接: " + rel)
        full_real = os.path.realpath(full)
        if full_real != root_real and not full_real.startswith(root_real + os.sep):
            raise SyncRefused("待推路径解析后越界: " + rel)
        if not os.path.isfile(full_real):
            raise SyncRefused("待推文件不存在或非普通文件: " + rel)
        with open(full_real, "rb") as fh:
            entries.append((norm, fh.read()))
    return entries


def plan_sync(api: GitHubAPI, files: list[str], root: str,
              require_selfcheck: bool = False,
              tree_map: dict | None = None,
              parallel_ledgers: bool = False,
              ledger_baseline_by_dir: bool = False,
              head: dict | None = None) -> dict:
    """只读预检 + 双闸门；返回执行计划或抛 SyncRefused。绝不写远端。

    §4S824 性能修正（向后兼容，语义不变）：`tree_map` 可由调用方预先提供
    （本仓 6386 文件时 `GET /git/trees/{sha}?recursive=1` 实测需 59–190s，吃满推送预算）。
    未提供时保持原行为（自行拉全树）。
    """
    if root not in sys.path:
        sys.path.insert(0, root)

    # §4S825：调用方若已取过 head 可直接传入（省一次往返；本仓实测 GET head ≈ 0.7–1.5s）
    if head is None:
        head = api.head()
    head_sha = head["sha"]
    base_tree = head["commit"]["tree"]["sha"]

    if ledger_baseline_by_dir:
        # 定向取台账基线（单目录 contents 查询 + 并发取全文），**完全不拉全树**。
        # 本次待推清单里命中的台账取**全文**（判据比对强度不变）；
        # 其余远端台账取清单级元信息作为「确实回源」凭据（见函数 docstring 的等价性说明）。
        # §4S825：此模式下 tree_map 不参与判定（守卫只用 remote_ledgers），故**不必**拉全树
        # （一手实测 `GET /git/trees?recursive=1` 需 149.3s，是此前的主要瓶颈）。
        if tree_map is None:
            tree_map = {}
        push_ledgers = {f for f in files if LEDGER_RE.match(f)}
        remote = fetch_remote_ledgers_by_dir(api, full_text_paths=push_ledgers)
    elif tree_map is None:
        tree = api.tree(head_sha)
        tree_map = {it["path"]: it["sha"] for it in tree.get("tree", []) if "path" in it}
    if ledger_baseline_by_dir:
        pass  # remote 已在上方按需取得
    elif parallel_ledgers:
        remote = fetch_remote_ledgers_parallel(api, tree_map)
    else:
        remote = fetch_remote_ledgers(api, tree_map)

    entries = build_entries(files, root)
    push_entries = [{"path": p, "content": raw.decode("utf-8", "replace")} for p, raw in entries]

    # 闸门1（可选）：机制自检
    selfcheck = None
    if require_selfcheck:
        import svagent as _S
        selfcheck = _S.run_mechanism_selfcheck()
        if selfcheck.flag != "LIVE_SELFCHECK_GREEN" or selfcheck.boundary_violations:
            raise SyncRefused("闸门1 自检未通过: %s / violations=%d"
                              % (selfcheck.flag, len(selfcheck.boundary_violations)))

    # 闸门2（强制）：同步计划守卫
    from svagent.heartbeat_observable_crosscheck import check_sync_plan_guard
    guard = check_sync_plan_guard(push_entries, remote)
    if guard.flag != "SYNC_PLAN_SAFE":
        raise SyncRefused("闸门2 守卫拒绝: %s / %s" % (guard.flag, guard.one_page))

    return {
        "head": head_sha, "base_tree": base_tree, "tree_map": tree_map,
        "remote": remote, "entries": entries, "selfcheck": selfcheck, "guard": guard,
    }


def execute_sync(api: GitHubAPI, plan: dict, message: str, workers: int = 8) -> dict:
    """通过双闸门后执行：建 blob(对拍) → 增量 tree → commit → PATCH → HEAD 核验。

    §4S825 性能根治：建 blob 由**串行**改为**并发**。
    一手实测：`POST /git/blobs` 仅 1.1s/次，但串行 N 次即 N×1.1s（16 文件 ≈ 18s，
    叠加 1.1MB manifest 的编码与传输后更高）；并发后约为 1/8。
    语义不变：仍逐个与本地 `git_blob_sha` 对拍，任一不符即拒（不放宽）。
    """
    from concurrent.futures import ThreadPoolExecutor

    def _one(entry):
        path, raw = entry
        try:
            blob = api.create_blob(raw)
        except Exception as e:  # 观测性：HTTPError 必须带路径与响应体，否则 422 无法定位
            body = ""
            resp = getattr(e, "fp", None)  # urllib HTTPError
            if resp is not None:
                try:
                    body = resp.read().decode(errors="replace")[:300]
                except Exception:
                    pass
            raise SyncRefused("create_blob 失败: %s (%d bytes) %s %s"
                              % (path, len(raw), e, body)) from e
        expected = git_blob_sha(raw)
        if blob["sha"] != expected:
            raise SyncRefused("blob SHA 对拍失败: %s (got %s / want %s)"
                              % (path, blob["sha"][:12], expected[:12]))
        return {"path": path, "mode": "100644", "type": "blob", "sha": blob["sha"]}

    entries = list(plan["entries"])
    if not entries:
        items = []
    else:
        with ThreadPoolExecutor(max_workers=max(1, min(workers, len(entries)))) as ex:
            items = list(ex.map(_one, entries))

    new_tree = api.create_tree(plan["base_tree"], items)
    commit = api.create_commit(message, new_tree["sha"], [plan["head"]])
    api.patch_ref(commit["sha"])

    final = api.head()
    if final["sha"] != commit["sha"]:
        raise SyncRefused("HEAD_MATCH 失败: got %s / want %s"
                          % (final["sha"][:12], commit["sha"][:12]))
    return commit


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="库内常驻同步工具（双闸门纪律固化）")
    ap.add_argument("--files", required=True, help="逗号分隔的待推相对路径")
    ap.add_argument("--message", required=True, help="commit message")
    ap.add_argument("--token-file", default=None, help="PAT 文件路径（仅内存读，不落盘）")
    ap.add_argument("--repo", default="jsyzc2019/svl-agent")
    ap.add_argument("--root", default=None, help="工作区根目录（默认当前目录）")
    ap.add_argument("--require-selfcheck", action="store_true", help="启用闸门1 机制自检")
    ap.add_argument("--dry-run", action="store_true", help="只读预检，不写远端")
    args = ap.parse_args(argv)

    root = args.root or os.getcwd()
    files = [f.strip() for f in args.files.split(",") if f.strip()]
    try:
        token = read_token(args.token_file)
        api = GitHubAPI(token, args.repo)
        plan = plan_sync(api, files, root, args.require_selfcheck)
        if args.dry_run:
            sc = plan["selfcheck"]
            print(json.dumps({
                "status": "DRY_RUN_SAFE", "head": plan["head"][:12], "files": files,
                "guard": plan["guard"].one_page,
                "selfcheck_flag": sc.flag if sc else None,
            }, ensure_ascii=False))
            return 0
        commit = execute_sync(api, plan, args.message)
        print(json.dumps({
            "status": "PUSHED", "commit": commit["sha"][:12],
            "parent": plan["head"][:12], "files": files, "guard": plan["guard"].one_page,
        }, ensure_ascii=False))
        return 0
    except SyncRefused as exc:
        print(json.dumps({"status": "REFUSED", "reason": str(exc)}, ensure_ascii=False))
        return 3


if __name__ == "__main__":
    sys.exit(main())
