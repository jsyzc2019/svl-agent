# P1 高风险机制整改报告（2026-12-04）

## 1. 背景与范围

用户 2026-12-04 13:55 指令「请继续 P1」。范围为本仓生产级审计 `PRODUCTION_GRADE_E2E_AUDIT_20261204.md` §8 的 P1 十项，对应 High 发现 H-02/03/04/05/06/07/08/09/10/12。H-11、H-13 已在 P0 收敛；H-01 的无锁放行/锁解析已在前轮 F2 修复，本轮补齐其路径穿越与 TOCTOU 中可代码化部分（路径穿越），TOCTOU 逐字验读同源仍需独立裁定。

改动前预注册：`prereg_p1_high_risk_20261204.json`（sha256 `826c950d…224b6`）；基线反例证据 `P1_BASELINE_EVIDENCE_20261204.json`（sha256 `3a904938…7cb23`）。预注册锁保存改动前 14 个文件 SHA 与账本前 2400 行完整 SHA256，历史 pre 值不回改。

> 纪律：一手取证 → 真跑反例 → 代码化 → 回归 → 全量收敛。未改权威口径 0.6831、未进判定、未自封等级、**未推送 GitHub**。

## 2. 十项修复与反例验证

| 项 | 根因/基线反例 | 修复 | 反例后验证 |
|---|---|---|---|
| H-02 同步路径 | `../etc/hostname` 与符号链接均被 `build_entries` 读入且守卫 SAFE | 规范化路径、拒绝绝对/`..`/符号链接/`realpath` 越界 | 三类输入均 `SyncRefused` |
| H-03 外部重算 | 引擎退出 7 后仍读旧 `result.json` | 新增 `svagent/external_recompute_guard.py`，工作流在读结果前 `engine_exit_guard`，非零即 `sys.exit(3)` | 非零退出拒绝读取，零退出放行 |
| H-04 先 import 后准入 | `engine.py` 先 `exec_module` 后 `admit_source` | 拆 `read_judge_source`/`import_judge(src)`，准入失败不执行 | AST 级验证 admit 在 import 之前 |
| H-05 append-only | 仅 8 位前缀、且未接主校验 | 新增完整 SHA256 前缀锚 `verify_append_only_full`；接入 `run_mechanism_selfcheck` 全仓主自检；保留 legacy 前缀接口 | 篡改前 2400 行即 RED；合法 append 不误报 |
| H-06 假超时 | 0.35s 函数设 0.05s 超时仍完整执行后才标 TIMEOUT | SIGALRM 硬中断 `_hard_timeout`，异常从被测函数内部抛出 | 慢入口在完成前被中断，case=TIMEOUT |
| H-07 非事务回滚 | PDCA 多提案只回滚首个；self_evolving 提交失败保留污染 | PDCA 快照 predicates/meta/version/adopted_signals 整体恢复；self_evolving 深拷贝事务快照，commit 失败整体回滚 | 双提案全清；commit 失败状态与 no-op 基线一致 |
| H-08 集合比较丢序 | 远端 `a,a,b` vs 推送 `a,b` 仍 SAFE | `_missing_ordered_lines` 保序保重复子序列对拍；远端缺失不再 SAFE | `SYNC_PLAN_WOULD_LOSE` / `REMOTE_MISSING→INCOMPLETE` |
| H-09 治理绕过 | observe+explicit+accept=ok；listed=yes/addressed=no=ok；VF-01 引用默认推进；篡改账本仍 ATTESTED | 显式授权须被寻址；observe 模式一律降级；VF-01/VF-02 引用强制上收用户；边界实证改用预注册完整哈希基线 | 四类反例均被拒判/降级 |
| H-10 评估器伪满分 | 恒真 4 比较式假探针得 10/10 | CLI 默认启用动态反例：污染模块级单一源后重跑 selfcheck，结论不变则 V1 封顶 1；`--static-only` 保留旧模式 | 假壳 V1≤1；本仓 A/G 域动态反例 0 个未检出 |
| H-12 心跳陈旧 | 空序列/2020 时间戳仍 CLEAN | M1 空序列拒判 + 新鲜度；新增 M6 恢复入口+外部告警校验 | 空/陈旧/无恢复/无告警均被检出 |

## 3. 地基锚点连锁再基线

合法修改 `append_only_integrity.py`、`boundary_attestation.py`、`deliberation_engine.py` 后，多模块手写 8 位哈希锁与 prereg pre 锁触发连锁漂移。按 P0 先例区分：

- **当前字节锁**：生产模块/test FROZEN/prereg 当前锁同步到新值；
- **历史 pre/post 锁**：保留原值，证明预注册链未被篡改；
- **本轮 prereg P1**：完整保留改动前 SHA，不回改。

互引用哈希经过三轮收敛：`e48bc6f6→a9d920c0`、`ae089dfb→1d35bd20`、`10d2a2a4→c42faa5d`、`8ee940aa→fadd8e7b`、`327750e1→10f693ed`，并重算 `digest_of_pre_fields` 与相关 `.sha256` 签名。全过程不改权威态、不改七件套、不改 100 项计数。

## 4. 验证结果

| 项目 | 结果 |
|---|---|
| P1 新增回归测试（20 项） | 全过 |
| 相关既有测试 12 文件 | 全过 |
| 主自检 | `LIVE_SELFCHECK_GREEN`，`total=100 / n_pass=94 / no_contract=6 / boundary_violations=0 / full_anchor=FULL_ANCHOR_MATCH` |
| token 敏感字面 | 0 命中，`TOKEN_LITERALS_ZERO` |
| 构建残留 | 0 |
| 全量 pytest | **6426 collected / 0 failed / PYTEST_RC=0** |

测试演进：P0 收敛 6406 项/0 failed → 本轮 +20 项 P1 回归 → **6426 项/0 failed**。

## 5. 改动范围

核心实现 13 个（含新增 `svagent/external_recompute_guard.py`）；P1 测试 1 个；既有测试/预注册/手写锚点约 40 个文件受控再基线；新增预注册与基线证据 4 个文件。详细 SHA 见 `P1_BASELINE_EVIDENCE_20261204.json` 与账本 §4S484。

## 6. 边界声明

未改权威口径 0.6831、未进判定、未自封 L3/L5、未解锁 GATED、未注册 `_LAZY`、未开 WMA、未删仓；token 真值保持 0；账本既有证据仅追加；**未推送 GitHub，终局裁定权在用户**。
