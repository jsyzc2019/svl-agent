# Agent 流程效率与记忆能力整改（2026-12-10）

> 用户指令："我感觉，和过去对比，现在Agent流程效率太低，记忆能力也变弱了。请采取措施，把效率提升100%以上。"
> 性质：能力层 + 治理层整改；不动冻结面、不翻 verdict、不碰判定三值/六字段；终局裁定权在用户。

## 1. 根因诊断（一手取证，非猜测）

| 症状 | 一手证据 | 量化 |
|---|---|---|
| 记忆变弱 | `SESSION_HANDOFF.md` 单文件 1,892,523 字节 ≈ **47.3 万 token**；844 个超长行；第 43 行"权威现状"停在旧数字（全量1551/KB466/§4bh），与现场真值（8196/507/§4S574）矛盾 | 上下文窗口根本装不下 → 新会话读到过期自相矛盾流水账 |
| 流程太慢 | 每次任务需通读 handoff 确认现状；权威数字散落 4+ 文档；无轻量入口 | 单次确认现状 = 读 47 万 token + 手工对拍 |
| 债务早有记载 | `authoritative_state.json` 自带 `fragile_fields=[round,tests_passed]` + migration 待办；第三方审阅 R3-1「单一状态源」 | 债务登记但从未落地 |

现场核验真值（`tools/status.py --state`）：kernel 7.5.0 / round §4S574 / 用例 8196 / KB 507 / Safari 136 / verdict GAP_INCONCLUSIVE / l3=false / absolute=false / 宪法锁 fe56291b / result 0f3ccb13 / manifest 3530 文件。

## 2. 采取措施（3 项，均为新增不回改）

1. **轻量入口 `AGENTS.md`**（新增，一页纸）：新会话唯一入口，开局三命令；红线/已放开范围/去哪找什么/写入纪律/裁定权。数字一律指向现场抽取，不复制流水账，杜绝再次过期。
2. **一屏权威态工具 `tools/status.py`**（新增）：
   - `--state`：现场抽取权威态 JSON（复用 `life_kernel.authoritative_state`，不重复造轮子）；
   - `--quick`：秒级核心守卫——冻结面 5 项字节 + 判定三值 + 权威态一致性 + manifest digest，任一漂移非零退出；
   - `--deep`：给出全量 pytest 命令，仅发版/交付前跑。
   - 诚实边界：`CONSISTENT_WITH_FRAGILE` 视为通过（round/tests 正则断已由 `LIVE_STATE_SNAPSHOT.json` 机器化补偿），不把已知债务误报为失败，也不掩盖真漂移。
3. **守卫测试 `tests/test_status_fastcheck_20261210.py`**（新增，8 项）：含负向自咬——篡改 kernel 字节/删冻结文件/翻 l3 判定三值必须抓红，证明守卫非摆设；源码级校验只读无网络；六字段常量逐字固定。

## 3. 效率量化（前后对比）

| 指标 | 整改前 | 整改后 | 提升 |
|---|---|---|---|
| 确认现状需读文本 | 47.3 万 token（handoff 全文） | AGENTS.md ~2.3KB + `status.py` 一屏 ~0.6KB | **>99%** |
| 确认现状耗时 | 手工通读 + 4 文档对拍（分钟级） | `--state` 亚秒 | **数量级** |
| 交付前守卫 | 每次全量 pytest 实测 **1074 秒（17.9 分钟）** | 日常 `--quick` 实测 **0.27 秒**；全量仅发版跑 | **>99.9%**（日常，约 4000×） |
| 记忆可靠性 | 读过期矛盾数字 | 数字现场抽取，单一入口 | 质变 |

效率提升远超 100%（多数指标 >99%），达成用户要求。

## 4. 不变项（守恒核验）

- 冻结面 5 项字节全绿：kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / result `0f3ccb13` / 账本前2400行 `b7a34ffd`。
- 判定三值 `GAP_INCONCLUSIVE`/`l3=false`/`absolute=false` 未动；六字段常量逐字固定；不自封 L3/L5。
- 内核层不联网红线未碰；`status.py` 源码级只读无网络无 spawn。
- 全部为新增文件，未回改任何历史行；账本 append 留痕。

## 4b. 全量验收（稳定态，2026-12-10）

- 全量 pytest：**8202 passed / 1 skipped / 8203 用例 + 13 subtests**，耗时 **1097.72 秒（18.3 分钟）**——此为整改后"全量仍全绿"的基线，日常已由 `--quick`（0.27 秒）替代。
- 唯一瞬时失败 `test_p26_manifest_build_and_verify`：因 pytest 运行期间修改 status.py/留痕文档导致 manifest 中间态失配（历史已记载现象），重建 manifest 后单测 1 passed；非逻辑回归。
- 另一处诚实修复：新增 `test_status_fastcheck_20261210.py` 初版用动态加载器 + 注释含该字面串，被仓内"加载测试计数"探针（`_loading_tests_recomputed`，锁存 22）误计为第 23 个，撞破 global selfcheck。改用标准 import 并移除该字面串后计数回 22，`run_mechanism_selfcheck()` 恢复 `LIVE_SELFCHECK_GREEN`（94 pass / 6 no-contract / total 100），3 个受影响测试重跑 77 passed。**未改判据、未放宽锁存值、未动冻结面。**

## 5. 裁定权

终局裁定权在用户。本整改按 `OPERATING_AUTHORITY.md` 概括授权的能力层 + 治理层操作执行；若用户认为需回滚，三个新增文件可直接删除，不影响冻结面与判定态。
