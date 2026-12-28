# §4S837 每周制约普查与根因修复（首期 · 2026-12-28）

> 用户裁定：「从本Agent持续自进化及其自动化机制的记录里找出所有制约，查清并修复根因。尽量查全，每周做一次。我这里给你一枚具有Workflow权限的Github的token（见附件），授权可用于云端，依本仓Agent工程规范安全保管使用。」
> 分析前锁：`audit_constraint_weekly_20261228/prereg.json`（SHA256 `31c14d1565a82…`，锁定在制约目录定稿与机制修正之前）；首期周报 `audit_constraint_weekly_20261228/weekly_2026-W53.json` + `.sha256`。

## 一、覆盖范围（负面断言覆盖律）

本轮「查全」的口径是**已声明覆盖的记录集合**，不把「没查到」说成「不存在」：

| 类别 | 覆盖源 |
|---|---|
| 治理层 | `AGENTS.md`、`OPERATING_AUTHORITY.md`、`PUSH_POLICY.md`、`WORK_ITEMS.md`、`PLATFORM_TASKS_RETIREMENT_20261227.md` |
| 自进化/自动化记录 | `SELF_EVOLUTION_ROOTFIX_20261228.md`、`RSI_ROADMAP_GATES_20261228.md`、`AGENT_BIG_TASK_HANDOVER_20261228.md`、`MINIMAL_UNLOCK_CHANGELOG_20261228.md`、`audit_self_evolution_*`、`audit_rsi_roadmap_20261228`、`audit_agent_handover_20261228` |
| 自动化实现 | `tools/{unified_scheduler,heartbeat_self_heal,heartbeat_evolution,nightly_consolidation,status,agent_handover_board,push_incremental,local_credential_check}.py`、`.github/workflows/*.yml` |
| 真实台账与平台态 | 6 本 `life_kernel/data/*.jsonl`、平台自动化列表（3 条）、GitHub `main` 只读回源（4 本台账 + 最近提交链） |
| **明确未覆盖** | 平台侧任务运行日志（无 API 授权）、workflow 内部步骤日志（仅回源 main 末条）、未登记凭据内容（不猜不试）、冻结审计目录全量历史 |

## 二、制约全集（14 条，按权威分类）

| ID | 分类 | 制约 | 一手根因 | 处置 |
|---|---|---|---|---|
| C-01 | A 技术性 | workflow 权限凭据未登记、dispatch 绑定无 workflow scope 的写 PAT | 凭据白名单只有两份，职责未分离 | **已修** |
| C-02 | A 技术性 | 云端统一调度器幂等台账未提交 main | `circadian_beat.yml` 提交白名单 6 本滞后于统一调度器，云端状态被 stash 丢弃 | **已修**（待下一拍生效） |
| C-03 | A 技术性 | 本地/云端状态割裂，心跳停滞假报 667h | 平台自动化在独立沙箱执行、本地不 pull；远端实为 0.77h | **已修**（只读回源） |
| C-04 | A 技术性 | 自愈 nonce 核验读本地未同步台账造成假阴性 | 数据源选错，非判据失真 | **已修**（远端权威） |
| C-05 | B 红线 | 冻结五件套字节锁、判定三值 `GAP_INCONCLUSIVE/false/false` 与六字段 | 防自封/失控/不可验证的质量护栏 | **保持不可解除** |
| C-06 | B 红线 | 内核不联网、推送双闸门、凭据仅内存不出域白名单 | 安全护栏 | **保持不可解除** |
| C-07 | C 真实输入缺失 | 12 项看板 7 项 `NO_LIVE_INPUT` | 缺结构化作业源，非判据 bug | **fail-closed 保持** |
| C-08 | C 真实输入缺失 | RSI Roadmap 四门 `READY_NO_LIVE_INPUT` | 无共同起点+固定预算+冻结评估器的双臂台账 | **不编造对照** |
| C-09 | C 真实输入缺失 | 巩固轨道 `n_dormant=331 / scanned=343 / real_run=12` | 每夜名额上限 12 且多数探针无 CLEAN_GREEN 契约 | **不增名额不改分级，周报暴露** |
| C-10 | A 技术性 | 每周新建顶层 `audit_*` 会反复触发 10 例精确计数失配 | 精确计数守卫与审计目录布局耦合 | **已修**（固定单一顶层目录，每周只追加周报） |
| C-11 | D 平台/用户 | 平台每小时 ACTIVE 任务真实执行不可本地观测 | 无平台执行日志 API；本地无常驻进程 | **待云端白名单生效后回源核验** |
| C-12 | D 平台/用户 | 212 条历史提案、E1 阈值 X/Y、跨夜 meta-level gain 消融 | 终裁权在用户 | **保留积累再判** |
| C-13 | A 技术性 | 推送 `.github/workflows/*` 缺 `workflow` scope 致建树 404 | 实测 write PAT 对该路径 `POST /git/trees` 404，workflow PAT 201；凭据选择未按路径分用 | **已修**（路径驱动最小权限） |
| C-02-EVIDENCE | A 技术性 | 云端白名单生效前 `unified_scheduler_log.jsonl=FILE_ABSENT` | 需下一拍云端 workflow 提交 | **只读观测，不空转 dispatch** |

## 三、根因修复与代码落地

1. **workflow 凭据最小权限分用**：新 token 仅以 SHA12 `7df3b449f117`、文件名、40B、`600` 登记于仓外 `/root/uploads/CREDENTIALS_MANIFEST.md`（凭据 5，scope `repo, workflow, write:packages`，`/user` 只读 200 核验）；`tools/local_credential_check.py` 注册三把已登记 PAT 的本地内存校验；`tools/heartbeat_self_heal.py` 新增 `find_dispatch_token` 与 `AUTHORIZED_DISPATCH_TOKEN_SHA12`，**dispatch 专用于 workflow token**，不回退到写 PAT、全权限或未登记凭据；默认拒绝不变。
2. **云端提交白名单**：`.github/workflows/circadian_beat.yml` 提交与兜底 salvage 两处白名单加入 `unified_scheduler_log.jsonl`（6→7 本），使云端 `--role self_evolution` 的幂等状态真实落 main。
3. **云端姿态只读回源**：新增 `tools/cloud_posture.py`（默认零凭据/零网络，仅 `--authorized-cloud` 读 workflow token，requests stream + identity 稳健通道），输出 local/remote 对照与诊断；不并入 QUICK `all_ok`。
4. **自愈 nonce 判据自咬**：`self_heal_once` 改以远端 main 末条校验 dispatch nonce，本地读数另记 `base_beat_nonce_matches_local`，不掩盖本地未 pull 事实。
5. **每周普查固化**：新增 `tools/constraint_weekly_audit.py`（只读、可重复、六字段守恒、`auto_adopt_allowed=False`、路径白名单写入），每周只写 `audit_constraint_weekly_20261228/weekly_YYYY-Www.json`；首期 `weekly_2026-W53.json` 已落盘并配 `.sha256` 旁车。
6. **精确同步**：按 `audit_constraint_weekly_20261228/sync_plan.json` 完成 170→171（RDB-35 / E1-36，E1 208/208、反例 5/5、verify 35/35 `case_pass`），不放宽任何精确断言。
7. **推送路径最小权限（C-13）**：`tools/push_incremental.py` 在增量集含 `.github/workflows/*` 时切到已登记 workflow PAT（指纹白名单不变），其余批次仍用 write PAT；实测发现 write PAT 建树 404 的根因即缺 `workflow` scope。

## 四、每周自动化与验收

- 用户选定每周日 22:00（Asia/Shanghai）注册平台自动化 `22031427`「每周制约普查（自进化与自动化机制·只读）」，每次生成 `audit_constraint_weekly_20261228/weekly_YYYY-Www.json` + 旁车、重建 manifest 并复核 QUICK；只读、不进判定链、不自动采纳。


- 相关守卫 `tests/test_constraint_weekly_audit_20261228.py`（7 例）与凭据/自愈/看板/同步守卫全绿；`status --quick` **QUICK GREEN**；冻结五件套与判定三值六字段零漂移；manifest digest 以现场输出为准。
- 本文与周报均不固化 manifest digest 以免自指漂移；未打印、未入仓任何 token 明文；全权限 `d8c6f7b78594` 与未登记 `205e48fe414e` 均未出域、未猜试。
- 终裁权始终在用户。
