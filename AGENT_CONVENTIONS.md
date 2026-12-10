# AGENT_CONVENTIONS.md — 全栈全流程规范总纲（v1.0，2026-12-10）

> 一句话：把事一次性做对做到位 = 每环节走唯一入口 + 严守 L0 红线 + 用工具自证。
> 本文件是**索引 + 操作卡**，不是真相源。真相现场核验：`python3.11 tools/status.py`。
> 四类分层规范见 [`STANDARDS/`](STANDARDS/)：AGENT / SKILL / MEMO / ERROR，每类分 L0 红线 / L1 制度 / L2 操作三层。

## 0. 三条铁律（覆盖全流程）

1. **红线不可破**：内核不联网、冻结面字节锁、判定三值/六字段、推送双闸门——见 §7，改前必停。
2. **真相只现场取**：任何数字/状态一律现场抽取，不读流水账散文、不复制过期值。`status.py --state` 是唯一权威态入口。
3. **一次做对**：每环节有唯一入口工具，先 dry-run 看 plan，再执行，再回源验证；证据链落盘（SHA + prereg）才可进下一步。

## 1-7 全栈七环节操作卡

| 环节 | 唯一入口 | 秒级自检 | 一次性做对的检查点 |
|---|---|---|---|
| **1 检索/取料** | `life_kernel/egress_forager.py`（`fetch_arxiv:171` / `ALLOWLIST:50` / `check_host:100`） | `status.py --sop fetch` | allowlist 内只读 GET；SHA 留痕落 `life_kernel/data/egress_fetch_log.jsonl`；token 仅内存、不记正文；新增域名须用户裁定 |
| **2 改进/立项** | `life_kernel/improvement_engine.py`（`propose:101`）；`svagent/probe_registry.py`（`register_probe:122`） | `status.py --sop improve` | prereg **分析前**锁 `.json`+`.sha256`；证据链 `audit_*/manifest.json`+`result*.json.sha256`；一手/二手分级；严格去重 |
| **3 编码/门禁** | `svagent/mechanism_selfcheck.py`（`run_mechanism_selfcheck:190`）；`_LAZY` 注册 `svagent/__init__.py:26` | `status.py --sop code` | 新机制必实现 `live_regression` + 注册 `_LAZY`；AST 自审 `detect_registration_blindspot:139`；中文锚点集中 `_A`；真 bool 拒绝字面串；判据自咬改工具不放水 |
| **4 联调** | `life_kernel/chain_orchestrator.py`（`run_chain:49`）；判据 `svagent/forensic_gates.py`（`adjudicate_all:252`） | `status.py --sop chain` | 失败短路不伪造；旁路机制不进 verdict；六字段边界恒定；端到端只读探针复算 |
| **5 测试** | `python3.11 tools/status.py --quick`（秒级守卫）；全量见 `--deep` | `status.py --sop test` | 日常 quick（冻结面+三值+manifest），全量仅交付前；新增测试注意不要误触全局计数探针（见 STANDARDS/ERROR.md §L2） |
| **6 验收** | `tools/status.py --quick`（`do_quick:138`）+ `tools/release_manifest.py verify`（:87） | `status.py --sop accept` | 冻结面 5 项字节 + 判定三值 + 权威态一致性 + manifest digest 全绿；双闸门 `LIVE_SELFCHECK_GREEN`(:296) + `SYNC_PLAN_SAFE`(heartbeat:534) |
| **7 推送** | `tools/sync_via_api.py`（`main:215`，`--dry-run:223`） | `status.py --sop push` | 先 dry-run 看 plan；双闸门全绿才推；禁 force；token 仅内存不打印不入仓；推后 blob SHA 对拍 + HEAD 独立回源 |

## 8. 四类规范速查（详见 STANDARDS/）

| 规范 | 管什么 | L0 红线（不可破） | 入口 |
|---|---|---|---|
| **AGENT** | 身份/权限/裁定权 | 内核不联网、不自封 L3/L5、终裁权归用户 | `AGENTS.md` + `OPERATING_AUTHORITY.md` |
| **SKILL** | 能力准入/退役/生命周期 | 准入≠校准≠退役三分离；技能不自升格为判据 | `svagent/skill_admission_calibration.py`、`skill_lifecycle_honesty.py` |
| **MEMO** | 记忆写入/权威态/账本 | 一手/二手分级、append-only 不回改、现场抽取优先 | `life_kernel/memory_governance.py`、`authoritative_state.py`、`LIVE_STATE_SNAPSHOT.json` |
| **ERROR** | 认错/自咬/失败留痕 | 锚点 miss 改工具不放水、失败记 failed 不伪造、真 self-bite 才升级 | `life_kernel/correction_ledger.py`、各 `negative_self_bite` |

## 9. 效率公约（本轮新增，效率再提 3×）

- **开局只跑一条**：`python3.11 tools/status.py --quick`（0.3 秒）替代通读 47 万 token 流水账。
- **分环节核验**：`status.py --sop <环节>` 只加载该环节规范卡，不吞全流程。
- **全量按需**：全量 pytest（约 18 分钟）仅交付前跑；日常 quick 覆盖 99.9% 守卫面。
- **写后即重建**：任何文件增改后必须 `python3.11 tools/release_manifest.py build`，否则 manifest verify 失配（历史已多次踩坑）。

## 10. 裁定权

终局裁定权始终在用户。本文件与 `AGENTS.md`、`OPERATING_AUTHORITY.md`、`PUSH_POLICY.md` 并列治理层；冲突时更晚的用户裁定优先。本规范全部为**能力层/治理层**，不碰冻结面、不翻 verdict、不改判定三值/六字段。
