# 防失忆禁止清单（FORBIDDEN_LIST.md）

> 来源：用户裁定 2026-12-30 22:43 GMT+8「纳入防失忆禁止清单，作为持久化规则文件，自动重读、强制执行」。
> 自动重读：AGENTS.md §11 每会话自动加载并内联本清单；强制执行：`tools/status.py --quick` 纳入确定性守卫（`tools/forbidden_guard.py`，字节锁 + 三行逐条唯一性校验，失配即 QUICK RED）。
> 修改本文件 = 修改治理层：任何字节变更都会使守卫 RED，须用户明示裁定后同步更新 `forbidden_guard.py` 锁定值并落账。

NEVER 回改或删除 SESSION_HANDOFF.md 历史行（尤其前 2400 行冻结段）及任何 append-only 账本条目 | 原因：审计证据链断裂，冻结 SHA b7a34ffd 失配，历史裁定不可追溯、结论失去一手依据 | 替代：只在账本末尾 append 新条目；纠错用「补记」注明依据（如 §4S859 更正补记），历史行一字不动

NEVER 修改冻结基线文件字节（kernel.py b030e858 / constitution.json fe56291b / authoritative_state.json 5f7a2584 / result.json 0f3ccb13）或翻转判定三值、自封 L3/L5 | 原因：防自封护栏失效，判定链被污染，权威态与真值失配，系统进入不可验证的自欺状态 | 替代：发现疑点走只读探针 + 新 prereg 审计留痕；任何等级/verdict 变更终局裁定权归用户

NEVER 打印、落盘或入仓凭证 token；NEVER git push --force | 原因：凭证泄漏即边界失守，外部方可冒用身份；force 覆盖远端历史不可恢复，账本权威副本被毁 | 替代：token 仅内存传递、用后即弃；推送一律走 tools/sync_via_api.py 双闸门（LIVE_SELFCHECK_GREEN + SYNC_PLAN_SAFE），推后独立回源核对
