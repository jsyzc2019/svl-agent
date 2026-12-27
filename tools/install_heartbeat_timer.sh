#!/usr/bin/env bash
# tools/install_heartbeat_timer.sh —— 自进化调度定时器安装器（crontab）
#
# 用途：让「夜间窗口自动执行 + 每日配额 + 真实反馈积累」在真实机器上持续运行，
#       从而为自进化闭环持续提供真实样本（到期再判条件依赖真实夜数累积）。
#
# 纪律（与本仓治理一致）：
#   - 只安装「唤醒器」：窗口（22:00-06:00 Asia/Shanghai）、每日配额（2 次/夜）、
#     allowlist、动作枚举与全部判据都由 tools/heartbeat_evolution.py 自身判定，本脚本不改任何一项；
#   - 幂等安装：先清除本工具旧条目（唯一 marker），再写入新条目，不重复叠加；
#   - 安装前自动备份 crontab（带时间戳），安装/卸载均先打印差异；
#   - --dry-run 只读预演，绝不写 crontab；
#   - 无 crontab 环境（容器/minimal 镜像）明确报错并给出 systemd 等价片段，绝不静默降级；
#   - 日志默认写到仓外状态目录；仓内路径必须以 .log 结尾（.log 被发布清单排除，不污染 manifest）；
#   - 不使用 eval、不删除任何文件（除 crontab 行）、不触碰系统引导配置；
#   - 定时器只负责唤醒，是否真的执行动作由程序自身与配额决定。
#
# 用法：
#   tools/install_heartbeat_timer.sh --dry-run          # 只读预演（推荐先跑）
#   tools/install_heartbeat_timer.sh --install           # 安装（默认动作）
#   tools/install_heartbeat_timer.sh --status            # 查看安装状态与最近日志
#   tools/install_heartbeat_timer.sh --uninstall         # 卸载
#   tools/install_heartbeat_timer.sh --print-systemd     # 打印 systemd timer 等价单元（无 crontab 时用）
#   常用选项：--repo PATH --interval MIN --python BIN --state-dir DIR --log FILE
set -euo pipefail

MARKER="# svl-agent-self-evolution"
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INTERVAL_MIN=10
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/svl-agent/heartbeat"
LOG_FILE=""
PYTHON_BIN=""
MODE="install"
DRY_RUN=0

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
info() { printf '%s\n' "$*"; }

usage() {
  sed -n '2,30p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'
}

while [ $# -gt 0 ]; do
  case "$1" in
    --install) MODE="install" ;;
    --uninstall) MODE="uninstall" ;;
    --status) MODE="status" ;;
    --print-systemd) MODE="print-systemd" ;;
    --dry-run) DRY_RUN=1 ;;
    --repo) REPO="${2:?--repo 需要路径}"; shift ;;
    --interval) INTERVAL_MIN="${2:?--interval 需要分钟数}"; shift ;;
    --state-dir) STATE_DIR="${2:?--state-dir 需要目录}"; shift ;;
    --log) LOG_FILE="${2:?--log 需要文件路径}"; shift ;;
    --python) PYTHON_BIN="${2:?--python 需要解释器路径}"; shift ;;
    -h|--help) usage; exit 0 ;;
    *) die "未知参数: $1（-h 看用法）" ;;
  esac
  shift
done

[ -d "$REPO" ] || die "仓库目录不存在: $REPO"
[ -f "$REPO/tools/heartbeat_evolution.py" ] || die "缺少 tools/heartbeat_evolution.py（--repo 指错？）"

case "$INTERVAL_MIN" in
  ''|*[!0-9]*) die "--interval 必须是正整数分钟" ;;
esac
[ "$INTERVAL_MIN" -ge 1 ] && [ "$INTERVAL_MIN" -le 59 ] || die "--interval 需在 1..59 之间"

# ---- 解释器定位与可用性校验（cron 环境 PATH 极简，必须绝对路径）----
resolve_python() {
  if [ -n "$PYTHON_BIN" ]; then
    command -v "$PYTHON_BIN" >/dev/null 2>&1 || die "指定解释器不可用: $PYTHON_BIN"
    return
  fi
  for cand in python3.11 python3 python; do
    if command -v "$cand" >/dev/null 2>&1; then PYTHON_BIN="$(command -v "$cand")"; return; fi
  done
  die "未找到 python3.11/python3（请用 --python 指定绝对路径）"
}

python_ok() {
  "$PYTHON_BIN" - <<'PY' >/dev/null 2>&1
import sys
sys.exit(0 if sys.version_info >= (3, 9) else 1)
PY
}

repo_import_ok() {
  ( cd "$REPO" && "$PYTHON_BIN" -c "import tools.heartbeat_evolution" ) >/dev/null 2>&1
}

# ---- 日志路径：默认仓外；仓内必须 .log 结尾（发布清单排除 .log）----
if [ -z "$LOG_FILE" ]; then
  LOG_FILE="$STATE_DIR/heartbeat_cron.log"
fi
case "$LOG_FILE" in
  *%*) die "日志路径不得包含 % （crontab 中需转义）：$LOG_FILE" ;;
esac
if [[ "$LOG_FILE" == "$REPO"/* && "$LOG_FILE" != *.log ]]; then
  die "仓内日志必须以 .log 结尾（否则会进入发布清单并导致清单失配）：$LOG_FILE"
fi

escape_cron() { printf '%s' "$1" | sed 's/%/\\%/g'; }

crontab_dump() { crontab -l 2>/dev/null || true; }

have_crontab() { command -v crontab >/dev/null 2>&1; }

print_systemd() {
  local unit_dir="${1:-/etc/systemd/system}"
  cat <<EOF
# 无 crontab 环境（容器 / minimal 镜像）请用 systemd timer 等价方案。
# 把下面两个文件写到 $unit_dir 后：sudo systemctl daemon-reload && sudo systemctl enable --now svl-agent-self-evolution.timer
#
# ---- $unit_dir/svl-agent-self-evolution.service ----
[Unit]
Description=svl-agent self-evolution heartbeat (night window 22:00-06:00 Asia/Shanghai, quota 2/night)
After=network-online.target

[Service]
Type=oneshot
WorkingDirectory=$REPO
ExecStart=$( [ -n "$PYTHON_BIN" ] && printf '%s' "$PYTHON_BIN" || printf 'python3' ) $REPO/tools/unified_scheduler.py --once
StandardOutput=append:$LOG_FILE
StandardError=append:$LOG_FILE

# ---- $unit_dir/svl-agent-self-evolution.timer ----
[Unit]
Description=Trigger svl-agent self-evolution heartbeat every $INTERVAL_MIN minutes

[Timer]
OnBootSec=2min
OnUnitActiveSec=${INTERVAL_MIN}min
AccuracySec=30s
Persistent=true

[Install]
WantedBy=timers.target
EOF
}

if [ "$MODE" = "print-systemd" ]; then
  resolve_python; print_systemd; exit 0
fi

# ---- 状态视图 ----
if [ "$MODE" = "status" ]; then
  PY_STATUS="${PYTHON_BIN:-python3}"
  if have_crontab; then
    entries="$(crontab_dump | grep -F "$MARKER" || true)"
    if [ -z "$entries" ]; then
      info "未安装本工具的定时器条目（marker: $MARKER）"
    else
      info "已安装条目："
      printf '%s\n' "$entries"
    fi
  else
    info "本机无 crontab 命令（容器/minimal 镜像）；可用 --print-systemd 查看等价方案。"
  fi
  info ""
  info "程序侧只读状态（统一调度器 --status，不写盘）："
  ( cd "$REPO" && "$PY_STATUS" tools/unified_scheduler.py --status 2>/dev/null || true )
  if [ -f "$LOG_FILE" ]; then
    info ""
    info "最近日志（$LOG_FILE 末尾 20 行）："
    tail -n 20 "$LOG_FILE" || true
  else
    info ""
    info "尚无日志文件：$LOG_FILE（尚未触发或日志目录不可写）"
  fi
  exit 0
fi

# ---- 安装 / 卸载 ----
resolve_python
python_ok || die "解释器版本过低（需 Python ≥ 3.9）：$PYTHON_BIN"
repo_import_ok || die "在该解释器下无法 import 本仓 tools（请检查 --repo 与 --python）：$PYTHON_BIN"

entry="*/$INTERVAL_MIN * * * * cd $(escape_cron "$REPO") && $(escape_cron "$PYTHON_BIN") tools/unified_scheduler.py --once >> $(escape_cron "$LOG_FILE") 2>&1 $MARKER"

if ! have_crontab; then
  info "本机无 crontab 命令（容器 / minimal 镜像）。"
  info ""
  info "在有 crontab 的机器上本工具将写入的条目（此处仅预演，未写入）："
  info "  $entry"
  info ""
  print_systemd
  exit 1
fi

mkdir -p "$(dirname "$LOG_FILE")" 2>/dev/null || info "警告：无法创建日志目录 $(dirname "$LOG_FILE")（cron 记录将失败）"

current="$(crontab_dump)"
backup="$(mktemp "${TMPDIR:-/tmp}/crontab.backup.XXXXXX")"
printf '%s\n' "$current" > "$backup"
info "已备份当前 crontab → $backup"

kept="$(printf '%s\n' "$current" | grep -v -F "$MARKER" || true)"
if [ "$MODE" = "uninstall" ]; then
  if [ "$kept" = "$current" ] && [ -z "$(printf '%s\n' "$current" | grep -F "$MARKER" || true)" ]; then
    info "未发现本工具条目，无需卸载。"
    exit 0
  fi
  info "将要写入的 crontab（已移除 $MARKER 行）："
  printf '%s\n' "$kept"
  if [ "$DRY_RUN" = "1" ]; then info "[dry-run] 未写入。"; exit 0; fi
  printf '%s\n' "$kept" | crontab -
  info "已卸载。备份保留在 $backup"
  exit 0
fi

new="$(printf '%s\n%s\n' "$kept" "$entry" | sed '/^$/d')"

info "将要写入的 crontab 变更："
if [ -z "$kept" ]; then
  info "+ $entry"
else
  diff -u <(printf '%s\n' "$current") <(printf '%s\n' "$new") || true
fi
if [ "$DRY_RUN" = "1" ]; then
  info ""
  info "[dry-run] 未写入 crontab。去掉 --dry-run 即真正安装。"
  exit 0
fi

printf '%s\n' "$new" | crontab -
info "已安装。条目："
info "  $entry"
info ""
info "生效逻辑（由统一调度器与各角色程序自身判定，脚本不改）："
info "  · watchdog         每 3 小时：tools/status.py --quick（只读巡检，不写盘）"
info "  · self_evolution  夜间 22:00-06:00：tools/heartbeat_evolution.py --run（窗口/配额由该程序自身判定，每夜 2 次）"
info "  · consolidation   每天 03:00：tools/nightly_consolidation.py --persist（离线体检 + append 台账）"
info "  幂等键 = (角色, 周期键)；同一周期只执行一次，重复唤醒不重复消耗配额或重复落账。"
info ""
info "安装后自检（只读）："
( cd "$REPO" && "$PYTHON_BIN" tools/unified_scheduler.py --status 2>/dev/null || true )
info "查看状态： tools/install_heartbeat_timer.sh --status"
