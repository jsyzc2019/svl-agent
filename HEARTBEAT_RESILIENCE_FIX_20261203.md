# 心跳机制体系化修复记录 · 2026-12-03（账本 §4S300）

用户裁定：处理"心跳停滞"这一授权外的调度层问题，要求**体系化解决**，指出"现行云端定时巡检机制给搞成了形式"。

## 一、诊断（三层，均已坐实）

| 层 | 发现 | 证据 |
|---|---|---|
| ① workflow 本身 | **完好，非 bug** | `active`；cron `37 * * * *`；push 重试 5 次；并发串行；超时 15min |
| ② 停摆根因 | **GitHub 平台侧 schedule 退化** | `event=schedule` run 间隔从 6h 逐退到 24h；末次 `12-02T04:58:33Z` 后停摆约 26h；`pushed_at=12-02T04:58:41Z`、仓库非 disabled |
| ③ "形式化"根源 | **巡检 prompt 写死了"只标注不处置"** | 第3条"停滞>3h 如实标注" + 第4条禁止任何处置 → 每 6h 只报"又停了 17h"，无自愈链 |

本地日志末条 `11-30T16:08Z`、远端末拍 `12-02T04:58Z`——两者已不同步（巡检沙箱与主会话为隔离环境）。

## 二、处置（三层，按用户裁定：自动 dispatch + 巡检提频 3h）

**第一层 · 止血（已完成）**
- 用已授权 token（内存读取，不回显、不落盘）触发 `workflow_dispatch`（workflow id `429714564`，nonce `HEARTBEAT-RECOVER-20261202T224902Z`）
- run `46988735138` **success**；HEAD `6b210fa5` → `57856e56`
- 远端七件套实算 **7/7 仍等于冻结基线**；verdict 不变、Ambient 仍 0

**第二层 · 长效看门狗（已配置）**
- automation `16661215` 更名"心跳看门狗（§4S110 档3·自愈）"，频率 `每6h → 每3h`
- prompt 从"只读标注"升级为 `检测 → 受控处置 → 验证 → 留痕` 闭环：
  - 停滞 ≤3h：不处置；停滞 >3h：多路径探 token（`/root/uploads` + 环境变量 + `gh auth` + `git credential`）
  - token 可达 → dispatch + 轮询 success + 验证 HEAD 前进 / 七件套 7/7 / nonce 一致 / verdict 不变
  - token 不可达 → 投递 WATCHDOG 告警（附精确 dispatch 指令），**绝不静默**
- 新增 §0 环境探针：每班必报 token / 凭证 / workspace 四项可达性（不回显内容）

**第三层 · 治本触发冗余（已上线）**
- 经 Contents API（sha 锁 `7feda721`）更新 `.github/workflows/circadian_beat.yml`，commit `68ffdce4`
- 单 cron `37` 分 → 双错峰 `17` / `47` 分：平台随机丢弃一个触发点时仍有备份
- 新增**幂等守卫**：同一 UTC 小时已有心跳则 `sys.exit(0)` 跳过——使双 cron 每小时最多仍一跳，**频率语义不变**

## 三、验证证据

| 检查 | 结果 |
|---|---|
| workflow 回读 | 双 cron `17`/`47` 在、幂等守卫在、旧单 cron `37` 已移除 |
| YAML 语法 | `yaml.safe_load` OK |
| 幂等逻辑单测 | `SAME_HOUR_SKIP=True`、`DIFF_HOUR_BEAT=True` |
| 端到端 dispatch | run `46989849878` success 后，`base_beat_log` 仍 **18 行**，末条 nonce 仍为止血那次 → **幂等 PASS，未写重复台账** |
| 最终远端 | HEAD `68ffdce4`，七件套 `SEVEN_PIECES_INTACT=True` |
| token 安全 | 改动文件真值扫描 0 命中；账本与报告无 token 明文 |

## 四、诚实边界

- 根因在 GitHub 平台调度层，**非本仓可控**；双错峰是"降低停摆概率"，不是根除。
- 巡检沙箱 token 可达性未在本次实测（run 结果走平台投递路径）；14 班证据显示其 `/root/uploads` 仅 `.init`。若不可达，看门狗按设计退化为"告警 + 主会话止血"，不掩盖。
- 此轮为**运维层修复，不进判定**；未改权威态 / verdict / l3 / absolute，未自封 L3/L5，未开 WMA，未删仓；Ambient 恒 0（平台定时触发 ≠ 内核自发放电）。
- 判定三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False`，权威口径 `0.6831` 均未动。终局裁定权在用户。
