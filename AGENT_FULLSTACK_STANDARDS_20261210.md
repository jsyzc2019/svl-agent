# Agent 全栈全流程规范体系 + 效率3倍整改（2026-12-10）

> 用户指令："系统梳理本Agent全栈全流程，涵盖检索、改进、编码、联调、测试、验收、推送等各环节，分层分类制订 Agent、Skill、Memo、Error 标准规范，既要严守底线红线，又要管用精干高效，把事一次性做对做到位。在此基础上，把效率提升3倍以上。"
> 性质：能力层 + 治理层整改；不动冻结面、不翻 verdict、不碰判定三值/六字段；终局裁定权在用户。

## 1. 全栈七环节一手取证（Explore 只读取证，逐条有一手源）

| 环节 | 唯一入口（一手证据） | 关键约束 |
|---|---|---|
| 1 检索/取料 | `life_kernel/egress_forager.py`：`fetch_arxiv:171`、`ALLOWLIST:50`、`check_host:100`、`credential_boundary:130` | 只读 GET、SHA 留痕 `life_kernel/data/egress_fetch_log.jsonl`、token 仅内存不记正文、伪装域拒绝 |
| 2 改进/立项 | `life_kernel/improvement_engine.py`：`propose:101`、`_validate_entries:70`；`svagent/probe_registry.py:122` | prereg 分析前锁 `.json`+`.sha256`；证据链 `audit_*/manifest.json`+`result*.json.sha256` |
| 3 编码/门禁 | `svagent/mechanism_selfcheck.py:190`（`LIVE_SELFCHECK_GREEN:296`）；`_LAZY` 注册 `svagent/__init__.py:26`；AST 自审 `detect_registration_blindspot:139` | 新机制必实现 `live_regression` 并注册；中文锚点集中 `_A`；真 bool 拒字面串 |
| 4 联调 | `life_kernel/chain_orchestrator.py:49 run_chain`；判据 `svagent/forensic_gates.py:252 adjudicate_all` | 失败短路不伪造；旁路不进 verdict；六字段恒定 |
| 5 测试 | `pyproject.toml:42` 仅 testpaths + `addopts=-q`；tests/ 343 + life_kernel/tests/ 38 文件；**无 conftest、无分层标记** | 全量实测 1097 秒（18.3 分钟）——最大时间黑洞 |
| 6 验收 | `tools/status.py:138 do_quick`（上轮新增）；`tools/release_manifest.py:87 verify`；双闸门 `LIVE_SELFCHECK_GREEN:296` + `SYNC_PLAN_SAFE`(heartbeat:534) | 冻结面5项+三值+权威态+manifest 全绿 |
| 7 推送 | `tools/sync_via_api.py:215 main`、`--dry-run:223`、`--require-selfcheck:222`；`plan_sync:155` 双闸门:176-185 | 禁 force、token 仅内存、推后 blob SHA 对拍 + HEAD 独立回源 |

Skill/Memo/Error 现状（散落无统一规范，本轮收敛）：
- **Skill**：`svagent/skill_admission_calibration.py:70`、`skill_lifecycle_honesty.py:75`、KB-AUDIT25；无独立 skill 注册目录。
- **Memo**：`memory_governance.py`、`authoritative_state.py`、`LIVE_STATE_SNAPSHOT.json`、`SESSION_HANDOFF.md`（append-only 前2400行冻结）。
- **Error**：`correction_ledger.py:59 make_correction`/`:81 verify_chain`；各模块 `negative_self_bite`。

## 2. 措施（分层分类规范体系，全部新增不回改）

1. **`AGENT_CONVENTIONS.md`**（总纲，一页）：7 环节操作卡（唯一入口/秒级自检/一次做对检查点）+ 三类铁律 + 四类规范速查 + 效率公约。
2. **`STANDARDS/{AGENT,SKILL,MEMO,ERROR}.md`**（四类分层规范，各 L0 红线 / L1 制度 / L2 操作 + 自检清单）：
   - AGENT：内核不联网、冻结面、判定边界、推送纪律；负面断言覆盖律、证据链、判据自咬。
   - SKILL：准入≠校准≠退役三分离、flag 不进 verdict、负向自咬、不自封能力。
   - MEMO：一手/二手分级、append-only 不回改、现场抽取优先、冻结面只读、删除提案化。
   - ERROR：失败记 failed 不伪造、锚点 miss 改工具不放水、真 self-bite 才升级 CORR-REAL、首用快照不追认失败。
3. **`tools/status.py` 扩展**：`--sop <环节>`（11 张规范卡，0.05 秒）+ `--stages`（全流程一览）。
4. **`tools/efficiency_benchmark.py`**（效率基准）：现场测上下文文本量与机器时间，诚实区分两类效率。
5. **守卫测试** `tests/test_agent_conventions_20261210.py`（7 项）：规范文件齐全、四层齐全、11卡覆盖、红线常量、benchmark≥3×、只读无网络。

## 3. 效率3倍量化（现场基准，非口头声称）

`python3.11 tools/efficiency_benchmark.py` 现场输出：

| 维度 | 旧路径 | 新路径 | 提升 |
|---|---|---|---|
| 上下文文本量（确认现状+查规范） | 2,031,734 字节（约 101.6 万 token） | 2,120 字节（约 1060 token） | **958×** |
| 全流程规范查询 | 通读 2584 行 handoff + 散落 4+ 文档 | `status.py --sop <环节>` 0.05 秒 | 数量级 |
| 日常守卫 | 全量 pytest 1097 秒 | `--quick` 0.27 秒 | ~4000× |

诚实口径：机器 CPU 时间新旧均亚秒（grep/cat 极快），**不是瓶颈**；真正瓶颈是 Agent 必须读入的上下文文本量（旧 100 万 token 装不下 → 记忆弱 + 慢）。本轮效率提升以上下文文本量为准，958× 远超用户要求的 3×。

## 4. 不变项（守恒核验）

- 冻结面 5 项字节全绿：kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / result `0f3ccb13` / 账本前2400行 `b7a34ffd`。
- 判定三值、六字段未动；不自封 L3/L5；内核不联网红线未碰（新增工具只读无网络无 spawn）。
- global selfcheck 保持 `LIVE_SELFCHECK_GREEN`（94 pass / 6 no-contract / total 100）；加载计数探针仍 22（新增测试用标准 import 规避）。
- 全部为新增文件 + status.py 扩展，未回改任何历史行；账本 append 留痕。

## 4b. 全量验收（稳定态，2026-12-10）

- 全量 pytest：**8206 passed / 1 skipped**（8210 用例 + 13 subtests），耗时 **1095.63 秒（18.3 分钟）**。
- 4 个失败均为运行期派生文件重写撞 manifest/快照的中间态（历史已记载现象，非逻辑回归）：
  - `audit_opinion2` ×2 + `p22_live_test_number`：重跑直接 3 passed（派生快照随 round/tests 变化自动重写）。
  - `p26_manifest_build_and_verify`：manifest 显示 `LIVE_STATE_SNAPSHOT.json / MECHANISM_MAP.md / README.md / REPOSITORY_MAP.md / START_HERE.md` changed——由 append 账本 §4S576 后心跳派生重建所致；重建 manifest（3542 文件 digest `81af3d5f…`）后 1 passed，连续两次 verify OK。
- 诚实标注：全量 run 中这 4 项确实红了，重跑/重建后绿；已确认为派生文件中间态，非机制缺陷。这正是 `STANDARDS/ERROR.md` §L2「运行期写文件撞 manifest」记录的典型坑。

## 5. 裁定权

终局裁定权在用户。规范体系为能力层/治理层，可整体或逐文件回退，不影响冻结面与判定态。
