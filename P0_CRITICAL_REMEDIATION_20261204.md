# P0 Critical 整改报告（2026-12-04）

## 1. 背景

2026-12-04 09:28 本仓完成生产级端到端审计（`PRODUCTION_GRADE_E2E_AUDIT_20261204.md`），列出 5 项 Critical（C-01～C-05）。其中 C-05（发布包）已于当日 F2–F5 合并整改中修复。用户 11:14 指令"按你的计划节奏推进后续整改"，本轮完成剩余 **P0-1/2/3/4** 四项。

> 归属澄清：用户所称"今天新出的两份报告"实为本仓 09:28 自产（哈希与账本 §4S473 一致），非异家模型新报；异家报告是 uploads 里 11-27 的 54 行静态审阅。

## 2. 四项 Critical 修复

### P0-1 真值来源隔离与引用级接地（C-01）

**根因**：`is_user_said()` 只排 `topic/agent/system`，`source="assistant"` 在 `role="user"` 下被当原话；`concrete_grounded()` 用全局 `grounded_text()`，一句话可借用其它 claim 的细节。

**修复**：
- `core.NON_USER_SOURCES` 增 `assistant/llm/model/bot/generated/synthetic`。
- `GroundTruth` 新增 `grounded_text_for(claim_ids)`，只返回该句引用 claim 的文本/anchor。
- `verifiers.concrete_grounded()` 改用引用级接地。

**反例实测**：assistant 源被拒（`GT.SOURCE_UNTRUSTED`）；草稿"我妈妈有肺病"只引用 cook claim 时，`肺` 被 `EVIDENCE.DETAIL_LEAK` 拦截。

### P0-2 宪法三锁完整 SHA256 对拍（C-02）

**根因**：`verify_three_locks()` 只检查锁文件哈希是否以历史前缀开头，不重算正文——篡改 `constitution.json` 正文仍 `ok=True`，接管继续执行。

**修复**：改为解析每个锁文件的 `<完整sha> <路径>`，重算该路径正文文件 sha256，完整对拍才 ok；读取失败/失配即入 `broken`。`execute_takeover()` 与 `base_beat()` 三锁失败即 `halted=True` 停机。

**反例实测**：篡改 constitution.json 正文后三锁 `ok=False`、`broken=('body',)`；伪造三锁失败时接管 `executed=False`。

### P0-3 状态持久化原子写（C-03）

**根因**：直接 `write_text()` 覆盖唯一状态文件，崩溃半写把旧有效状态破坏为不可解析残片（实测 `{"version":` → JSONDecodeError）。

**修复**：新增 `svagent/atomic_io.py`（临时文件同目录 + flush + fsync + `os.replace`）；`autopoiesis.save`、`pdca.save_audit`、`evolution_closure._append_jsonl` 接入；`kernel.py` 本地 `_atomic_write` 替换 6 处写盘。

**反例实测**：replace 前崩溃→旧状态完整保留且可重载；正常写→新版本完整；JSONL 追加→无半行。

### P0-4 自进化证据链重建（C-04，5 个子问题）

| 子问题 | 修复 | 实测 |
|---|---|---|
| 保持率造假（回滚到 0 仍 1.0） | `CycleMetric` 加 `capability_ids`，按能力集合身份保持而非数量 | 回滚到 0 → retention 1.0→**0.0** |
| 状态指纹漏状态 | `_state_fingerprint` 覆盖 params/scopes/regression/metrics，递归规范化 | 篡改 params→指纹变；4 种子→1 个 SHA |
| RET 指纹跨种子漂移 + 漏验 after_fp | `fingerprint` 递归 canonical（set→sorted）；hashchain 验 before==after==load | 5 种子→1 SHA；篡改 after_fp→HASHCHAIN_BROKEN |
| 冻结集被训练污染 | 新增独立 `FROZEN_DETAIL_BANK`，与训练 `DETAIL_BANK` 零重叠 | 训练后 lexicon 中冻结词 **0 泄漏** |
| 真实成本台账 ECA 失败 | 新增 `audit_ledger()`，按 `cost_status` 分流，unrecorded 诚实计 gap 而非 INVALID_INPUT | 混合台账→ECA_GAP；全 unrecorded→ratio=1.0 不 SCORED；类型伪装仍 INVALID_INPUT |

## 3. 地基锚点连锁再基线（重要副作用）

`kernel.py` 是多个自检模块的"地基锚点"（冻结其字节哈希）。P0-2/P0-3 合法修改 kernel 后，触发整套"字节零漂移"预注册契约连锁：

- kernel sha8 `b8a24ac6` → `2cd9fdbe`；
- 迭代同步所有指向 kernel 的锚点引用（生产模块 + 测试 + prereg JSON）；
- `remediation_convergence` 口径锚点：kernel 行数 8239→8277、函数 128→130，并诚实标注"P0 合法变更后重锁"；
- `idempotency_unlock`：新增 `prereg_idempotency_reexec_20261204.json` 反向再基线（保留 20261201 历史 pre/post 证明预注册链完整），代码优先读新文件。

**说明**：这是用户授权的合法代码变更导致的地基再基线，非口径漂移、非历史篡改；全过程在账本 §4S480 留痕。

## 4. 验证结果

| 项目 | 结果 |
|---|---|
| P0 整改回归测试（新增 15 项） | 全过 |
| RET 探针测试（24 项） | 全过 |
| 机制自检 | `LIVE_SELFCHECK_GREEN` |
| token 敏感字面扫描 | 0 命中 |
| 全量测试 | **6406 项全部通过，PYTEST_RC=0，零失败** |

全量测试从审计基线（6382 项 / 1 failed）→ F2–F5 整改后（6391 项 / 2 failed，历史冻结漂移）→ 本轮 P0 整改后 **6406 项 / 0 failed**，实现全绿收敛。新增 24 项测试（9 项外部审计整改 + 15 项 P0 整改）。

## 5. 改动范围

本轮共改动约 40+ 文件：P0 核心实现 10 个（含新增 `atomic_io.py`、新预注册 JSON）、锚点同步生产模块 6 个、测试文件约 20 个、prereg JSON 36 份。

## 6. 边界声明

未改权威口径 0.6831、未进判定、未自封等级、未解锁 GATED、未注册 `_LAZY`、未开 WMA、未删仓；token 真值保持 0；账本既有证据仅追加（§4S480）；**未推送 GitHub，终局裁定权在用户**。
