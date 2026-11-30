#!/usr/bin/env bash
# [已弃用 / 危险] 此脚本用 `git add -A` + `git push` 全量推送本地快照，切勿用于日常同步。
# 原因：本仓工作区为 tarball 快照，life_kernel/data/*.jsonl 是 runner 独占台账；
# 全量推送会把本地旧快照的台账写回，覆盖 runner 并发写入——即 §4S171 取证的"写后丢失"病根。
# 正确同步：Git Data API 以远端 HEAD full tree 为 base_tree 增量提交，待推清单排除 runner
# 台账，PATCH ref 前调 check_sync_plan_guard 断言 SYNC_PLAN_SAFE（详见 SESSION_HANDOFF.md §4S171–§4S175）。
# 此脚本仅留极端兜底；如必须用，先确认本地台账与远端一致，否则会复发覆盖 bug。
# GitHub 推送兜底脚本：token 从环境变量读（仅内存），不落盘、不打印、不入 git 历史。
# 用法：GITHUB_TOKEN=<PAT> bash tools/push_with_token.sh "<commit message>"
# 前提：本工作区为 tarball 快照（无 .git），脚本临时 git init 后推送。
set -euo pipefail

# [§4S214 / 安全档 S1] 运行时硬阻断：本脚本为已弃用兜底，默认拒绝执行。
# 唯一受支持的同步通道是 tools/sync_via_api.py（Git Data API 增量提交 + 双闸门），
# 见 §4S186/§4S188。仅当显式设置 ALLOW_LEGACY_FULL_PUSH=1 时才放行——
# opt-in 是承认风险的故意动作，不是默认便利；不设/设其他值一律 REFUSED。
# 此门禁为纯前置守卫，不改下方推送功能本体，删除本段即可回滚。
if [[ "${ALLOW_LEGACY_FULL_PUSH:-}" != "1" ]]; then
  echo "REFUSED: tools/push_with_token.sh 已弃用（全量推送会复发台账覆盖 bug，§4S171/§4S186）。" >&2
  echo "唯一同步通道：python3 tools/sync_via_api.py --files <清单> --token-file <path> --require-selfcheck" >&2
  echo "如确需极端兜底，显式设置 ALLOW_LEGACY_FULL_PUSH=1 并先确认本地台账与远端一致。" >&2
  exit 3
fi

if [[ -z "${GITHUB_TOKEN:-}" ]]; then
  echo "ERROR: 需先注入 GITHUB_TOKEN（仅内存，不落盘）；无 token 不推送、不伪造。" >&2
  exit 2
fi
MSG="${1:-Safari §4ge: aggregation independence premise refined}"
REPO="https://github.com/jsyzc2019/svl-agent.git"
ROOT="$(cd "$(dirname "$0")/.." && pwd)"

cd "$ROOT"
if [[ ! -d .git ]]; then
  git init -q
  git remote add origin "$REPO"
fi
# basic auth：用户名 x-access-token，token 仅经 http.extraHeader 内存传递
AUTH="basic $(printf 'x-access-token:%s' "$GITHUB_TOKEN" | base64 | tr -d '\n')"
git add -A
git -c http.extraHeader="AUTHORIZATION: $AUTH" \
    -c http.version=HTTP/1.1 \
    -c http.postBuffer=524288000 \
    commit -m "$MSG"
git -c http.extraHeader="AUTHORIZATION: $AUTH" \
    -c http.version=HTTP/1.1 \
    -c http.postBuffer=524288000 \
    push -u origin HEAD:main

echo "PUSH_DONE; 现场复核远端 HEAD："
curl -s -H "Accept: application/vnd.github+json" \
  "https://api.github.com/repos/jsyzc2019/svl-agent/commits/main" \
  | python3 -c "import sys,json; d=json.load(sys.stdin); print(d.get('sha','?')[:12], d.get('commit',{}).get('message','').splitlines()[0][:80])"
# 不打印 token；extraHeader 仅进程级，不写 config
