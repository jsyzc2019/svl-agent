# 心跳写回链守卫 · 事故机制化报告（§4S259）

日期：2026-12-02 ｜ 模式：围墙内 · 零出域 ｜ 触发：用户「今天准备怎么野蛮生长」→ 选方向 1「事故机制化」

## 一句话

把今早那次心跳写回故障的**真实因果链**编译成只读判据层 `svagent/heartbeat_writeback_guard.py`（前缀 `hwg_`），而不是写一份事后说明。五个机制都能被机器判定、可被负向样本证伪。

## 为什么做这个

早上刚修完心跳停滞（§4S258，run `46765466176` success），但那是改 workflow 的**一次性修复**。事故里的因果——「非白名单文件写脏工作区 → rebase 卡死 → 台账写不回」——是这类 runner 写回结构的通用失效模式。把它编译成判据，下次任何心跳写回改动都能被机械核验，而不是靠人记住。

## 事故 → 机制的映射（非概念套壳）

| 真实事实（取证） | 编译成的判据 | 拦截面 |
|---|---|---|
| workflow 只 `git add` 4 本台账，成功 commit 3 files | `check_whitelist_commit`：非白名单进入 commit → `NONWHITELIST_COMMITTED` | 越界落盘 |
| `heartbeat_log.jsonl`（冻结 `ea749f76`）+ `agenda_log.jsonl` 写脏工作区，rebase 报 `You have unstaged changes` ×5 | `check_unstaged_blocks_rebase`：有脏文件却称 rebase 成功 → `UNSTAGED_BLOCKS_REBASE` | 忽略阻塞 |
| 冻结七件套随心跳落盘会破坏零漂移 | `check_frozen_never_committed`：冻结件进 commit → `FROZEN_COMMITTED` | 冻结红线 |
| v1 只 checkout `heartbeat_log` 单文件 → `agenda_log` 仍脏 → run `46765074440` 仍失败；v2 stash 全量 → `46765466176` 成功 | `check_guard_sufficiency`：checkout 单文件遇旁路文件 → `PARTIAL_GUARD`；stash 全量 → `GUARD_OK` | 守卫不足 |
| push 失败必须 salvage 台账到日志，不许吞错 | `check_salvage_traceability`：失败无 salvage → `SILENT_LOSS` | 静默丢账 |

## 纪律实现

- **纯只读**：不写盘、不联网、不读凭证、不 import runner、不进判定、不执行任何动作。
- 语义枚举 `yes/no/partial` + 结论枚举；非法字面串一律 `INVALID_INPUT`，短路返回不加权。
- 中文锚点集中在 `_A` 字典；AST 自审：Compare 节点内中文字面量 **0**。
- 边界字段：`GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0`，无 `all_passed`，不自封 L5。

## 预注册

- 文件：`prereg_heartbeat_writeback_guard_20261202.json`（+ `.sha256`）
- pre digest `344e73386417489b5…` 实现前锁定，post 回填后**全等**。
- `.sha256` = 回填后整文件哈希 `67e459344c5f…`。

## 验收

| 项 | 结果 |
|---|---|
| 专项测试 | 17 passed |
| 五机制闭环 | falsifiable `HWG_VALUE_CONFIRMED` / negative `HWG_NEGATIVE_DETECTED` / positive `HWG_POSITIVE_OK` |
| live_regression | `HWG_GREEN 6/6`，无 all_passed |
| 全量 pytest | 3021 collected（3004+17） |
| selfcheck | `LIVE_SELFCHECK_GREEN` total 93→**94** / pass 56 / no_contract 37→**38** / violations 0 |
| 盲区 | defined=registered=covered 91→**92**，`unregistered=()` `ghost=()`（动态守恒） |
| 冻结八件 | 8/8 零漂移（heartbeat_log 仍 `ea749f76`） |
| init SHA8 | `2e56f9fd` → `8ec11fe9`（25 测试文件断言 + 9 处 init SHA 机械同步，历史演进注释原样保留） |
| token 真值扫描 | 0 命中（历史纪律文字/省略号占位不计） |

## 诚实边界

- 判据只证「写回语义自洽」，不证任何 runner 真按此执行、不证心跳真自发放电（Ambient 恒 0）。
- 机制源自本仓真实事故，非文献借鉴、非独立验证；不给任何系统背书。
- 判定三值不动、冻结字节不动、删仓否决权完好；三禁区守住，本轮零出域。终局裁定权在用户。
