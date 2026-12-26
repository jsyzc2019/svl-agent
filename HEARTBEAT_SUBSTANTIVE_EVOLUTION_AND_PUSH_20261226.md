# 心跳实质自进化动作与推送账期闭环（§4S809 · 2026-12-26）

> 用户授权原文：「从运行情况看，本仓Agent定时心跳机制基本正常了，但心跳机制功能仅限于检验核查，没有为自进化作出实质性贡献。我的要求是，心跳时应有实质性动作，比如在夜间进行1∽2次Safari和优化改进判剧等。请你据此深入研究落实。此外，推送策略没有被很好执行。」

## 1. 一手现场诊断

| 维度 | 现场证据 | 结论 |
|---|---|---|
| 远端心跳 | `jsyzc2019/svl-agent` main 近 20 笔 commit 全为 `Base beat §4ba run ...`，末笔 `b6d2e9e70d08`（2026-12-26T02:40:04Z）；每小时 4 错峰 cron 均真实落账 | 心跳链**稳定**，但每拍仅 `execute_takeover` / `base_beat` / `recovery_selfcheck` 三步检验核查，`substantive_action_steps=0` |
| 推送账期 | `PUSH_POLICY.md` 末批 B45 `322ddd5f4556`（2026-12-22，覆盖账本至 §4S770），当前账本 §4S808 | **§4S771–§4S808 共 38 批积压未推**，远超 §2「最长不超过 3 批必推」上限 |
| 判据侧 | §4S808 已修 344 候选的契约感知判读（308 SCORED / 25 CLEAN_GREEN / 11 NO_CLEAN_FIELD），但心跳未接入任何判据体检/改进 | 有可复用的一手判据能力，却未被心跳调用 |

一手取证：`audit_heartbeat_evolution_push_20261226/first_hand_evidence.json`（含远端心跳节奏、账期、判据分布）；前锁 `prereg.json` SHA8 `7973b070`、60/60 逐字节唯一行锚点 `anchors.json` SHA8 `0d4ac04b`（源 `.github/workflows/circadian_beat.yml` 改前 SHA `f41c0212…`），零 miss / 零豁免，`verify-audit all_ok=true`。

## 2. 心跳实质动作设计（能力层，守内核红线）

新增 `tools/heartbeat_evolution.py`，接入 `.github/workflows/circadian_beat.yml` 的 `Nightly substantive evolution (1-2 actions/night)` 步骤；白名单提交台账从 5 本扩为 6 本（新增 `life_kernel/data/heartbeat_evolution_log.jsonl`，与 `LEDGER_RE` 同源，被 `release_manifest` / `sync_via_api` 台账排除规则覆盖，不进 manifest/推送）。

- **窗口与幂等配额**：北京时间 22:00–06:00 夜间窗口，夜归属日 22:00 起记次日，使整夜共用配额；每夜 `SAFARI` 1 次 + `CRITERION_IMPROVE` 1 次（`DAILY_QUOTA=2`）；只统计 `status=SUCCESS` 且 `trigger_source=SCHEDULED` 且 `quota_consumed=True` 的记录，失败不消耗配额、允许后续 cron 时点重试，`MANUAL` 演练不占夜间配额。
- **动作 A `SAFARI`（真实域外取料）**：`life_kernel/egress_forager.ALLOWLIST` + `check_host()` 硬约束（仅 allowlist 主机只读 GET，本轮用 `export.arxiv.org` 的 `cat:cs.AI OR cat:cs.SE` 最新条目）→ 分析前锁 `prereg_sha256` → 原始 Atom 字节 `sha256` → 从原始字节逐字回验 `<id>`/`<title>` 锚点 → 候选借鉴留痕。失败如实记 `FAILED/HOST_DENIED/NO_VERBATIM_ANCHOR/FETCH_FAILED`，不伪造成功。
- **动作 B `CRITERION_IMPROVE`（真实判据体检与改进）**：复用 §4S808 `classify_selfcheck_contract()` 全仓扫描 `svagent/*.py` 候选 + `check_g2` 5 发反例回放 + 心跳自身判据自咬（allowlist 硬约束、配额守恒）→ 产出加严型改进提案（回归告警 / ERROR 模块 / 真无契约模块 / 全绿无放水）。**不自动改生产判据**：提案只落台账供主会话按 §9c 裁定，避免无人值守改判据放水。
- **边界**：内核不联网、不 spawn；工具不 import `life_kernel.kernel`、不调 `base_beat/circadian_live/execute_takeover/recovery_selfcheck`；外部 runner 是平台授时因子，Ambient 恒 0、不进 verdict、不翻三值六字段、不编译门禁、不注册 `_LAZY`、不自封 L3/L5。

## 3. 真实动作演练结果（一手台账）

`life_kernel/data/heartbeat_evolution_log.jsonl` 已有 2 条 `MANUAL` 演练成功记录（`quota_consumed=False`，不占夜间配额）：

| 动作 | 状态 | 一手结果 |
|---|---|---|
| `SAFARI` | SUCCESS | `export.arxiv.org` 只读 GET 200，原始字节 SHA256 `d9b8229dd4cf…`，逐字锚点 2/2 命中，取回 `WorldShop: Training-Free Scene Editing for Interactive World Models`；`prereg_sha256` 先于取料锁定 |
| `CRITERION_IMPROVE` | SUCCESS | 344 候选扫描：`SCORED=308 / CLEAN_GREEN=25 / NO_CLEAN_FIELD=11 / ERROR=0`；`check_g2` 反例 5/5；心跳自咬全绿；提案 1 条 `NO_CONTRACT_CANDIDATES`（11 个真无契约模块维持 `NO_CLEAN_FIELD`，不硬加 `clean=True`） |

## 4. 推送账期守卫与补推

新增 `tools/push_due.py`（纯只读，现场抽取 `PUSH_POLICY.md` 末批覆盖章号与 `SESSION_HANDOFF.md` 当前章号，`PUSH_NOT_DUE / PUSH_DUE / PUSH_OVERDUE` 三态），并挂 `tools/status.py --push-due` 旁路（不调用 `do_quick`、不改 GREEN/RED 语义、不联网、不推送）。改前现场精确报 `PUSH_OVERDUE`：B45 `322ddd5f4556` / §4S770 → §4S808，待推 **38 批**（上限 3）。

本轮按 `PUSH_POLICY.md` §1/§2/§9i 与 `AGENT_CONVENTIONS.md` §9i 自主执行 **B46 补推**（双闸门 `LIVE_SELFCHECK_GREEN + SYNC_PLAN_SAFE`、禁 force、token 仅内存、稳健通道、推后独立回源），结果见 `PUSH_POLICY.md` B46 补记。

## 5. 验收与边界

- 守卫测试 `tests/test_heartbeat_evolution_push_20261226.py` **13/13 通过**（夜间窗口/夜归属日、配额幂等、失败与 MANUAL 不占额、allowlist 硬约束、Safari 离线回放 SHA/锚点/失败分支、判据现场扫描与 G2 反例、workflow 接入与内核边界、推送账期三态机、status 旁路只读）；
- 冻结五件套、判定三值 `GAP_INCONCLUSIVE / l3=false / absolute=false`、六字段零漂移；不进 verdict、不编译门禁、不自动改生产判据；
- 心跳实质动作是**外部 runner 能力层动作**，不宣称内核自发放电或 Ambient 非零；Safari 一手论文只作外部新刺激留痕，不作能力证据；是否把某条候选立项/转正仍由用户裁定。

## 6. B46 推送结果与一处凭证边界受阻（2026-12-26 现场补记）

- **已推送**：10 笔增量提交父链连续，`04ee2b0739b5` → `80b57f1ba445` → … → `575bec14818a` → **`b7cb1a8847dd`**，禁 force、无 CAS 422 重试；`1078` 内容文件 + `RELEASE_MANIFEST.json` 共 1079 文件，台账 0 入推。
- **双闸门**：`LIVE_SELFCHECK_GREEN`（`boundary_attestation` 按 §4S661b 计时外预热 `lru_cache`，不放宽 10s 硬超时）+ `SYNC_PLAN_SAFE`（dry-run `push=1079/ledgers_in_push=0/would_lose=0/remote_missing=0`）；token SHA12 `b37508a257f5` 仅内存、未打印未入仓；单次 1079 条目 `create_tree` 触发 404 后改为分批 120 + 并发 blob 预热，复用库内 `plan_sync/execute_sync` 双闸门与 CAS 逻辑，临时脚本用后即删。
- **独立回源**：`BLOB_MATCH 6148/6148 MISMATCH 0`；远端冻结四文件 git blob sha 与本地全等；冻结五件套零漂移、三值六字段守恒、`QUICK GREEN`；`tools/push_due.py` 报 `PUSH_NOT_DUE`（B46 / §4S809 / 待推 0 批），积压 38 批清零。
- **受阻项（须用户裁定）**：`.github/workflows/circadian_beat.yml` 本地 SHA `50528179d008` 与远端 `0285c9c93776` 不一致。当前写 PAT scope 仅 `repo, write:packages`（缺 `workflow`），GitHub 对修改 `.github/workflows/*` 的 `create_tree` 模糊返回 404（最小对照实验证实：同一 blob 放中性路径 201、放 workflow 路径 404）。按 `PUSH_POLICY.md` §3.3「凭证边界」与 `AGENTS.md` §2，不擅自放宽凭证边界或换凭证。因此**心跳实质动作代码已在本地落盘并通过 13/13 守卫，但远端心跳工作流尚未接入**；需用户裁定授予 `workflow` scope 的写凭证，或由 CI 侧应用本工作流改动后再补推该 1 文件。

## 7. workflow 凭证边界受阻解除（2026-12-26 现场补记）

- 用户单次授权补发全功能 token（SHA12 `205e48fe414e`，scope 含 `workflow`），明确日常仍用受限 token `b37508a257f5`。
- 双闸门 `LIVE_SELFCHECK_GREEN`（violations 空元组）+ `SYNC_PLAN_SAFE`（精确 1 文件、台账 0 入推）通过后，补推 `.github/workflows/circadian_beat.yml`（本地 `50528179d008` / 远端旧 `0285c9c93776`），commit **`fd6168409ddf`**，parent `b7cb1a8847dd`，禁 force、无 CAS 422 重试。
- 推后独立回源：`VERIFY_WF_MATCH True`、`REMOTE HEAD fd6168409ddf`、远端冻结四文件 git blob sha 与本地全等、冻结五件套零漂移、三值六字段守恒、`QUICK GREEN`。§6 所记凭证边界受阻项至此解除，心跳实质动作已真实接入远端工作流。
