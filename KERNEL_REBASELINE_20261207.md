# kernel.py 授权再基线 + 审计整改落地记录（2026-12-07）

> 用户指令：「授权对 kernel.py 再基线，以启用 F1/F4/F5 补丁，以及 F2/F3/F8/F9 的处置。」
> 依据：`SELF_EVOLUTION_AUDIT_20261207.md`（F1–F9）+ `AUDIT_REMEDIATION_20261207.md`（上轮回退记录）+ prereg `prereg_kernel_rebaseline_20261207.json`（SHA `52a9dba0…` 先锁后改）。
> 铁律：**先锁 prereg 再动代码；地基锚按契约同步到真实字节，不放宽工具、不删锚换绿；改设计层须用户裁定；append-only 账本**。

## 1. 用户裁定（本轮全部收齐）

| 项 | 裁定 | 落地方式 |
|---|---|---|
| F1/F4/F5 | 启用补丁 | 从历史记录还原三处 kernel.py 补丁并落地 |
| F3 | heartbeat_log 移出七件套 | baselines 7→6、kernel loader/实读列表同步、宪法修正案 A3 记录 |
| F2 | 随 F3 解耦 | CI white-list 纳入 heartbeat_log 真实提交，不再 stash/drop 丢弃 |
| F8 | 确认 A2 有效 | START_HERE.md/html 统一"默认自动放行、沉默不构成否决"表述 |
| F9 | 单独立项，本轮不动 | 不改 knowledge_base_store 七件套与 schema |

## 2. 为什么这是一次级联再基线（技术核心）

`life_kernel/kernel.py` 的 sha8 `2cd9fdbe` 是**地基锚**，被 7 个源码自审模块 + 40+ 测试硬编码；这些锚字典里的期望值又互相引用（`boundary_attestation` / `evidence_quality_audit` 等既是锚定者又被锚定）。改 kernel.py 字节会沿依赖链传播。

依赖图取证结论：**无环 DAG**（顶层锚定者 `boundary_attestation`/`evidence_quality_audit` 在 ACA/FAC 里是 `None` 跳过，打破循环），故迭代收敛到不动点有保证。

收敛算法（脚本 `artifact/…/rebaseline_20261207/converge.py`）：
1. 被锚定文件全集 19 个（17 地基 + ACA + 数据台账）；
2. 每轮刷新全部被锚文件真实 sha8，把三类锚字面量（字典 `"path": "sha8"`、常量 `_FROZEN_KERNEL_SHA8`、断言 `sha8(path)=="sha8"`）更新为真实值；
3. 迭代至无文件变化，**核验所有锚期望值 == 真实字节 sha8（不一致数=0）**。

演练（隔离副本）5 轮收敛、0 不一致后，才落地工作区；工作区同样 5 轮收敛、0 不一致。

## 3. 各项落地实证

### F1（record=False 零污染）
- `circadian_live` 在 `record=False 且 log_path=None` 时派生一次性临时目录替代 log_path，使下游 `execute_agenda→evolve/pareto_walk/autonomous_agenda` 的 `_sibling` 派生台账全落隔离目录。
- 实测：裸调 `base_beat(record=False)` 后 21 本真实台账哈希逐一不变（本轮与审计现场都复核）。

### F4（verified 披露）
- `_direction_content_verdict` 保留 `verified` 键向后兼容，新增 `verified_scope = "direction_novelty_only_not_semantic_truth"`，明示其仅表示 novelty_guard 字面标签不相似、非语义验证。

### F5（SEEK 常量披露）
- `execute_agenda` 的 SEEK 分支 `out` 增加 `honesty` 字段，明示方向为固定常量、真新方向须外部摄食喂回。

### F3（进化台账解冻，7→6）
- `baselines.json.seven_piece` 删 `heartbeat_log.jsonl`，7→6；`_doc` 记录用户裁定。
- `kernel.py`：`_load_seven_baseline` 的 `len!=7→!=6` 且 `expected` 键集合删除该键；4 处"七件套实读"文件列表删除该路径；`recovery_chain_probe` 的 `seven_keys` 同步。
- `tests/test_baseline_single_source.py` 的 `EXPECTED` 删键；`test_write_through.py` 的 `==7→==6`。
- `foundation_anchor_consistency.py` / `p3_readiness.py` / `idempotency_unlock_view.py` 三处 `seven_piece_n == 7 → == 6`。
- **宪法写入**：新增 `constitution_amendment_a3.json`（与宪法本体/A1/A2 同级、immutable、SHA 锁死），记录解冻设计取舍与边界声明；不接入三锁（三锁仍为 body/A1/A2 三件，不放宽）。

### F2（自检通道解耦）
- CI workflow `circadian_beat.yml`：white-list 台账加入 `heartbeat_log.jsonl`（4→5 本），心跳真实 add+commit，不再被 stash 丢弃；salvage 兜底同步加入；stash 仅清理其余旁路台账。
- 这消除了"内核自写→自检报 SEVEN_DRIFT→workflow 丢弃→56 次假警报"的自伤循环根因（真实漂移仍显式暴露，不放宽检测）。

### F8（A2 确认）
- `START_HERE.md` / `START_HERE.html` 的裁定权表述统一为：用户保留删仓否决权与主动否决权，此外默认自动放行、沉默不构成否决（A1-V/A2）；事实层裁定归机械证据。

## 4. 历史合法再基线的先例遵循

两处"历史锚点对拍"判据按仓内先例同步（非放宽）：
- `prereg_idempotency_reexec_20261204.json` 的 `locked_post_wire_sha256`：其 `_note` 明写"合法变更后反向再基线：新 post 锁当前 kernel SHA"。本轮按同先例把 `2cd9fdbe0…` 更新为新 kernel 完整 sha `b030e8583…`（pre 链原值保留证明预注册先行）。
- `svagent/remediation_convergence.py` 的 `_HIST.kernel_lines`：`_HIST` 注释明写"§4S480 P0 合法变更后重新锁定基线：行数 8239→8277"。本轮按同先例 `8277→8297`（+20 行来自 F1/F4/F5/F3 补丁），函数数仍 130。

## 5. 门禁与基线验证（改后）

| 检查 | 结果 |
|---|---|
| selfcheck | `LIVE_SELFCHECK_GREEN 94/100` ✅ |
| foundation_zero_drift（7 入口） | 全 READY ✅ |
| 盲区 | 98/98/98 ✅ |
| _LAZY | 279 ✅ |
| prereg_integrity | 125/125/0（+本 prereg）✅ |
| 权威态 | `5f7a2584` 未变 ✅ |
| 冻结前 2400 行 | `b7a34ffd95bb` 未变 ✅ |
| 七件套 | 6 项（heartbeat_log 已移出）✅ |
| kernel.py | `2cd9fdbe → b030e858`（合法再基线）|
| baselines.json | `46a99d2c → 8d5ff638`（合法再基线）|
| constitution.json | `fe56291b` 未变 ✅ |
| heartbeat_log.jsonl | `ea749f76` 未变（本轮 CI 未真跑）✅ |
| 六字段固定边界 / 判定三值 / 三锁 | 未动 ✅ |
| F1 零污染实测 | 裸调 `base_beat(record=False)` 后 21 本台账字节零变化 ✅ |
| 整改回归测试 | `tests/test_audit_remediation_20261207.py` 24 项全绿 ✅ |
| 全量 pytest | 见 §6 |

## 6. 全量 pytest

- **PYTEST_EXIT=0**，collected **7759**（基线 7745 + 本轮整改新增 14 项），零失败、零错误，耗时 17m45s。
- manifest：3324 文件，`RELEASE_MANIFEST_VERIFY OK`（missing/added/changed 全空）。
- 说明：再基线过程中按 §4S481/482 SOP 同步了 16+ 份 prereg 当前字节锁与 digest、重签 sha、同步测试硬编码锚点断言、豁免 4 份 digest 前缀锁 prereg；这些是"当前字节锁随合法变更同步"，历史 pre 锁（`pre_patch_sha256`/`locked_post_wire_sha256`）与宪法本体字节保留不动。

## 7. 已知边界（本轮不动，留后续）

1. **heartbeat_log 字节对拍的历史断言**：25 个测试文件硬编码 `ea749f76` 作为"冻结七件套字节对拍"。F3 解冻且 CI 真实提交心跳后，heartbeat_log 会增长、字节变化，这些断言将失效。本轮 CI 未真跑、字节未变故全量绿；后续需把这些"冻结字节对拍"断言改为"append-only 存在性/格式校验"。这是 F3 的预期遗留债，不在本 prereg 范围。
2. **heartbeat_writeback_guard.py 文档**：docstring 与 M3 判据仍以"heartbeat_log 属冻结七件套"建模（事故历史输入，字面量测试，不影响全量）。F3 后表述过时，留文档债。
3. A3 独立锁存但不接入三锁——三锁语义保持"本体+A1+A2"三件不变；若未来要四锁须另行用户裁定。
4. F9（知识库回写/schema 清洗）本轮不动，依用户裁定单独立项。

## 8. 一句话给用户

kernel.py 地基锚在你授权下完成级联再基线（5 轮收敛、0 不一致），F1/F4/F5 补丁启用，F3 将进化台账移出冻结集（7→6）并写入 A3 修正案，F2 让心跳真实持久化，F8 确认 A2 后统一表述；所有门禁恢复绿（selfcheck 94、地基锚 7 入口全 READY、盲区 98、prereg 125/125/0、全量 pytest 见 §6），判定三值/六字段/三锁/宪法本体零改动。未推送 GitHub，待你裁定。
