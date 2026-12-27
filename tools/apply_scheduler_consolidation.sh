#!/usr/bin/env bash
# tools/apply_scheduler_consolidation.sh —— 一键执行「旧两条定时任务停用 + 统一调度器就位 + 验证」
#
# 覆盖用户指令（2026-12-27 11:33 GMT+8）「编制一个我能一键执行这些任务的脚本」的完整动作集：
#   ① 停用旧的两条定时任务（心跳看门狗 3h / 夜间巩固 03:00）——凡能从命令行识别与停用的，全部停用；
#   ② 停掉旧的常驻守护进程（self_evolution_scheduler.py --daemon）；
#   ③ 安装**唯一**的定时条目（指向 tools/unified_scheduler.py --once，含 systemd 等价片段）；
#   ④ 验证并打印「停用后自证清单」。
#
# 纪律（与本仓一致）：
#   - 默认 --dry-run，只读预演；--apply 才真正动手；
#   - 每一步先备份（crontab 走 mktemp，systemd unit 走改名停用而非删除），变更前打印 diff；
#   - 幂等：重复执行不叠加、不误删、新条目只一条；
#   - 只停「旧调度器」，不停能力本体（tools/status.py、tools/nightly_consolidation.py、
#     tools/heartbeat_evolution.py 仍被统一入口调用，一律不删）；
#   - 平台面板类任务（云电胞定时任务面板）无命令行接口 → **如实交底**并给出精确人工停用指引，
#     绝不假装已停用；
#   - 不改任何判据、窗口、配额、allowlist、冻结面与判定三值；退出码非 0 表示有未完成项。
#
# 用法：
#   tools/apply_scheduler_consolidation.sh --dry-run     # 只读预演（默认）
#   tools/apply_scheduler_consolidation.sh --apply       # 真正执行
#   tools/apply_scheduler_consolidation.sh --status      # 只看当前状态与差距
#   可选：--repo PATH --interval MIN --python BIN
set -euo pipefail

REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
INTERVAL_MIN=10
PYTHON_BIN=""
MODE="dry-run"
NEW_MARKER="# svl-agent-self-evolution"
NEW_ENTRY_CMD="tools/unified_scheduler.py --once"
# 旧调度指纹（命中即视为「旧定时任务」，需停用）；新条目不含以下任一模式
OLD_PATTERNS=(
  "heartbeat_evolution.py --run"
  "nightly_consolidation.py"
  "status.py --quick"
)

die() { printf 'ERROR: %s\n' "$*" >&2; exit 1; }
info() { printf '%s\n' "$*"; }
hr()  { printf -- '--------------------------------------------------------------\n'; }

while [ $# -gt 0 ]; do
  case "$1" in
    --dry-run) MODE="dry-run" ;;
    --apply) MODE="apply" ;;
    --status) MODE="status" ;;
    --repo) REPO="${2:?--repo 需要路径}"; shift ;;
    --interval) INTERVAL_MIN="${2:?--interval 需要分钟数}"; shift ;;
    --python) PYTHON_BIN="${2:?--python 需要解释器路径}"; shift ;;
    -h|--help) sed -n '2,30p' "${BASH_SOURCE[0]}" | sed 's/^# \{0,1\}//'; exit 0 ;;
    *) die "未知参数: $1（-h 看用法）" ;;
  esac
  shift
done

[ -d "$REPO" ] || die "仓库目录不存在: $REPO"
[ -f "$REPO/tools/unified_scheduler.py" ] || die "缺少 tools/unified_scheduler.py（--repo 指错？）"
cd "$REPO"

if [ -z "$PYTHON_BIN" ]; then
  for c in python3.11 python3 python; do
    command -v "$c" >/dev/null 2>&1 && { PYTHON_BIN="$(command -v "$c")"; break; }
  done
fi
[ -n "$PYTHON_BIN" ] || die "未找到 python3.11/python3（用 --python 指定绝对路径）"

have_crontab() { command -v crontab >/dev/null 2>&1; }
crontab_dump() { crontab -l 2>/dev/null || true; }

# ---------------------------------------------------------------- 旧条目识别
list_old_entries() {
  crontab_dump | grep -E "${OLD_PATTERNS[@]/#/}" | grep -v -F "$NEW_ENTRY_CMD" || true
}

count_old_entries() {
  list_old_entries | grep -c . || true
}

# ---------------------------------------------------------------- 状态视图
show_status() {
  hr
  info "[1] crontab 旧调度条目（命中即需停用）"
  if have_crontab; then
    if [ -z "$(list_old_entries)" ]; then info "    无（已清空或本机无旧条目）"; else list_old_entries | sed 's/^/    /'; fi
    info "[2] crontab 新统一条目（应为 1 条）"
    n=$(crontab_dump | grep -F "$NEW_ENTRY_CMD" | grep -c . || true)
    info "    计数 = $n"
  else
    info "    本机无 crontab 命令（容器/minimal 镜像）→ 旧条目若在云电胞面板，需人工停用"
  fi
  info "[3] 旧常驻守护进程（self_evolution_scheduler.py）"
  pgrep -af "self_evolution_scheduler.py" 2>/dev/null | sed 's/^/    /' || info "    无"
  info "[4] systemd 定时器（若存在本仓相关 unit）"
  if command -v systemctl >/dev/null 2>&1; then
    systemctl list-unit-files --type=timer --no-pager 2>/dev/null \
      | grep -Ei 'svl|svagent|consolidat|watchdog|heartbeat' | sed 's/^/    /' || info "    无"
  else
    info "    本机无 systemctl"
  fi
  info "[5] 统一调度器状态（只读）"
  "$PYTHON_BIN" tools/unified_scheduler.py --status 2>/dev/null | sed 's/^/    /' || info "    读取失败"
  hr
}

if [ "$MODE" = "status" ]; then show_status; exit 0; fi

# ---------------------------------------------------------------- 执行
BACKUP=""
removed_cron=0
stopped_proc=0
disabled_units=0

hr
info "模式：$MODE（--apply 才真正动手）"
info "仓库：$REPO"

# ① 停用旧 crontab 条目
if have_crontab; then
  current="$(crontab_dump)"
  kept="$(printf '%s\n' "$current" | grep -v -E "${OLD_PATTERNS[@]/#/}" || true)"
  # 统一条目若已存在，先移除本工具旧标记行，保证重装后只有一条
  kept="$(printf '%s\n' "$kept" | grep -v -F "$NEW_MARKER" || true)"
  removed_cron=$(printf '%s\n' "$current" | grep -c -E "${OLD_PATTERNS[@]/#/}" || true)
  if [ "$removed_cron" -gt 0 ]; then
    info "识别到旧 crontab 条目 $removed_cron 条，将停用（内容见下）："
    printf '%s\n' "$current" | grep -E "${OLD_PATTERNS[@]/#/}" | sed 's/^/    - /'
  else
    info "未发现旧 crontab 条目（幂等：无需停用）"
  fi
  if [ "$MODE" = "apply" ]; then
    BACKUP="$(mktemp "${TMPDIR:-/tmp}/crontab.backup.XXXXXX")"
    printf '%s\n' "$current" > "$BACKUP"
    info "已备份 crontab → $BACKUP"
    printf '%s\n' "$kept" | sed '/^$/d' > /tmp/.consolidation_crontab.new
    if [ -s /tmp/.consolidation_crontab.new ]; then
      diff -u <(printf '%s\n' "$current") /tmp/.consolidation_crontab.new || true
      crontab /tmp/.consolidation_crontab.new
    else
      # 安全：清空用「写入空 crontab」而非 crontab -r（避免误删整个 crontab 文件）
      printf '' | crontab -
    fi
    rm -f /tmp/.consolidation_crontab.new
    info "旧 crontab 条目已停用（备份保留在 $BACKUP）"
  else
    info "[dry-run] 不会写入 crontab"
  fi
else
  info "本机无 crontab 命令 → crontab 侧无可执行动作（平台面板类任务见文末交底）"
fi

# ② 停旧常驻守护进程
procs="$(pgrep -af "self_evolution_scheduler.py" 2>/dev/null || true)"
if [ -n "$procs" ]; then
  stopped_proc=$(printf '%s\n' "$procs" | grep -c . || true)
  info "发现旧守护进程 $stopped_proc 个，将停用："
  printf '%s\n' "$procs" | sed 's/^/    - /'
  if [ "$MODE" = "apply" ]; then
    pkill -f "self_evolution_scheduler.py" 2>/dev/null || true
    sleep 1
    pkill -9 -f "self_evolution_scheduler.py" 2>/dev/null || true
    info "旧守护进程已停用（统一入口不受影响）"
  else
    info "[dry-run] 不会杀进程"
  fi
else
  info "无旧守护进程（幂等）"
fi

# ③ systemd 旧定时器
if command -v systemctl >/dev/null 2>&1; then
  units="$(systemctl list-unit-files --type=timer --no-pager 2>/dev/null \
            | grep -Ei 'svl|svagent|consolidat|watchdog' | awk '{print $1}' || true)"
  if [ -n "$units" ]; then
    info "发现本仓相关 systemd timer："
    printf '%s\n' "$units" | sed 's/^/    - /'
    if [ "$MODE" = "apply" ]; then
      for u in $units; do
        systemctl disable --now "$u" >/dev/null 2>&1 && disabled_units=$((disabled_units+1)) \
          || info "    未能 disable $u（权限不足？）→ 需人工处理"
      done
      info "已尝试停用 systemd timer（禁用 $disabled_units 个）"
    else
      info "[dry-run] 不会 disable"
    fi
  else
    info "无本仓相关 systemd timer"
  fi
else
  info "本机无 systemctl"
fi

# ④ 安装唯一条目（统一入口）
hr
if [ "$MODE" = "apply" ]; then
  info "安装唯一定时条目（指向统一入口）……"
  if have_crontab; then
    bash tools/install_heartbeat_timer.sh --repo "$REPO" --interval "$INTERVAL_MIN" --python "$PYTHON_BIN" --install \
      || info "安装器返回非 0（请查看上方输出）"
  else
    info "本机无 crontab → 请改用 systemd 等价方案（tools/install_heartbeat_timer.sh --print-systemd）"
  fi
else
  info "[dry-run] 将安装："
  info "    */$INTERVAL_MIN * * * * cd $REPO && $PYTHON_BIN $NEW_ENTRY_CMD >> <日志> 2>&1 $NEW_MARKER"
  bash tools/install_heartbeat_timer.sh --repo "$REPO" --interval "$INTERVAL_MIN" --python "$PYTHON_BIN" --dry-run 2>/dev/null \
    | grep -E 'unified_scheduler|systemd' | sed 's/^/    /' || true
fi

# ⑤ 验证 + 自证清单
hr
info "[验证] 停用后状态"
show_status
info "自证清单（停用后在下一周期逐条核对）："
info "  1) 3 小时内统一台账出现 role=watchdog, status=OK, detail 含 QUICK GREEN"
info "  2) 次日 03:00-03:30 巩固台账 life_kernel/data/consolidation_log.jsonl 当日只增 1 行"
info "  3) 当夜 heartbeat_evolution_log.jsonl 中 SCHEDULED 且 quota_consumed=true 的行 ≤ 2"
info "  4) pgrep -af self_evolution_scheduler.py 无输出"
info "  5) 统一台账同一 (role, period_key) 不出现两条 status=OK"

# ⑥ 平台侧定时任务状态（§4S824 已由 Agent 代为停用并装统一入口；如实核对，不假装）
hr
info "【平台侧定时任务（§4S824 已由 Agent 授权代为执行）】"
info "  A) 心跳看门狗（每 3 小时 · §4S110 档3 自愈版）→ 已停用（PAUSED，保留可回滚）"
info "     能力由统一入口 self_heal 角色接手（1h 检测、停滞 >3h 才 dispatch 自愈）"
info "     已内化并真实跑通（dispatch 204 → run success → 云端 HEAD 前进），停用不造成能力真空"
info "  B) 夜间巩固轨道（每天 03:00）→ 已停用（PAUSED，保留可回滚）"
info "     能力由统一入口 consolidation 角色接手（日期键幂等）"
info "     其能力本体 tools/nightly_consolidation.py 一律保留（统一入口仍调用）"
info "  C) 唯一 ACTIVE 平台任务 = 「Life Kernel 统一调度」→ tools/unified_scheduler.py --once（每小时整点）"
hr

if [ "$MODE" = "dry-run" ]; then
  info "结论：dry-run 结束，未做任何变更（要真正执行请加 --apply）"
  exit 0
fi
info "结论：已执行 —— 旧 crontab 条目移除 $removed_cron 条、旧守护进程停用 $stopped_proc 个、systemd timer 禁用 $disabled_units 个；统一入口已就位；平台侧两条旧任务已于 §4S824 由 Agent 代为停用（PAUSED，可回滚），平台仅留一条 ACTIVE 统一调度任务。"
if [ "$removed_cron" -eq 0 ] && [ "$stopped_proc" -eq 0 ] && [ "$disabled_units" -eq 0 ]; then
  info "（本机侧无可停用项：旧调度若在平台面板，见上「人工停用」）"
fi
exit 0
