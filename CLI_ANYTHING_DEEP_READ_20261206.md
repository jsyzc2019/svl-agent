# CLI-Anything《Towards Agent-Native Computer Use》一手精研与借鉴

> 用户请求：精研并借鉴 `https://github.com/HKUDS/CLI-Anything` + `https://arxiv.org/abs/2606.03854`
> 精研日期：2026-12-06　纪律：prereg 先锁后改（`prereg_cli_anything_deep_read_20261206.json` SHA `f6c6daca…`）；只借结构纪律不迁移代码；self-reported 数字折扣不采信。

## 1. 一手取证

| 项 | 内容 |
|---|---|
| 技术报告 | `CLI-Anything: Towards Agent-Native Computer Use`，Yuhao Yang / Tianyu Fan / Chao Huang，arXiv:2606.03854，2026-06-02 提交，cs.HC |
| GitHub | `HKUDS/CLI-Anything`，Apache-2.0；主文档 README + `cli-anything-plugin/HARNESS.md`（SOP source of truth） |
| 一手获取 | WebFetch 取 arXiv abs + HTML v1 全文 + GitHub README 全文成功；论文未给 agent 任务完成率 benchmark，明确"评估 interface system 而非传统 agent task success" |
| 立场 | 不是否定 GUI，而是"GUI 可作 fallback 与人类显示面，但不应是多数 LLM-agent workflow 的默认控制面"；核心论断 `If an artifact can be checked by code, it can often be built through code.` |

## 2. 逐字锚点（结构纪律）

1. **agent-native interface 属性**：`stable verbs, explicit state, JSON output, durable history, programmatic validation, installable tools, and a way to discover the right interface at task time`（GUI 压缩状态进像素、依赖指向与焦点、隐藏项目图、假设连续感知）。
2. **最小软件契约 H=(S,C,I,R,V,D)**：S 持久状态空间（项目/会话/undo 历史/live preview/原生制品）、C 命令词表（领域 mutation + probe）、I 检查面（JSON status/list/info/schema/history/preview-summary）、R 渲染导出关系（委托真软件或原生后端）、V 验证层（单元/E2E/subprocess/文件格式/像素/媒体/后端门控断言）、D 发现层（SKILL.md/registry/安装策略/入口/CLI-Hub 记录）。
3. **六不变量**：Explicit state（工作区须命名/保存/可检查，隐藏焦点不得为唯一真值）、Typed actions（命令映射领域操作，鼠标手势退为 fallback 实现细节，失败给可操作错误）、Cheap inspection（提交下一步前能廉价问"改了什么"）、Backend truth（最终渲染/导出用真软件或诚实原生后端）、Programmatic verification（验证用户将打开的那个制品，中间文件与退出码仅为佐证）、Discoverability（能从结构化元数据 find/install/read/invoke）。
4. **Verification Becomes Execution**：`A weak harness only says "the command returned zero." A stronger harness says "the command generated the project, the backend rendered it, and the output has the expected structure or observable content."` 构建面与验证面在同一 artifact boundary 相遇。
5. **Backend truth / no-toy**：真实软件是硬依赖（`libreoffice --headless`/`blender --background`/`ffmpeg`/`sox`），`avoiding Python imitations of the application`；制品校验 `magic-byte checks, ZIP structure validation for OOXML, pixel/media checks, duration checks`；失败模式修复 `artifact validation over exit-code trust`；后端缺失须报错而非优雅降级（README：no fallbacks, no graceful degradation，测试失败而非 skip）。
6. **State Is the Agent Workspace**：JSON 项目文件 + session 文件 + undo/redo 栈 + dry-run + 确定性 JSON（diff 友好）+ 文件锁防并发写；`workspace becomes a state graph with executable transitions and inspectable history`。
7. **Preview truthfulness**：`Truthfulness is the central design constraint. The protocol explicitly rejects toy renderers and GUI screen scraping as a source of preview truth.` producer（真后端 + 源指纹 + recipe + 诚实制品）与 consumer（CLI-Hub 只读取、不渲染、不改项目）分离；bundle = `manifest.json` + `summary.json` + `artifacts/`；live 加 `session.json`（可变当前头）+ `trajectory.json`（append-only 命令→预览历史）。
8. **Harness Lift 五阶段**：interface archaeology（后端引擎/GUI→API/原生数据模型）→ stateful harness → truthful preview → agent-readable skill（Phase 6.5）→ CLI-Hub 分发。
9. **数字（self-reported，折扣）**：65 harness / 18 public / 61 skills / 29+11 类目 / 87.8% agent share / 7.19× agent-human call ratio；README 自身测试数口径不一（2280+ vs 2461，且 1732+579+19=2330）。按 KB-RSI07/META01 不采信为普遍规律，不作判定映射，仅作锚点。

## 3. 严格去重（Explore very thorough，10 锚点）

| 锚点 | 判定 | 证据 |
|---|---|---|
| 1 H=(S,C,I,R,V,D) 六元组 | **真空缺** | 六元组/`H=(S,C,I,R,V,D)`/命令词表/发现层全零命中；`interface_contract_honesty`(4维)、`external_benchmark_probe.interface_contract`(6字段) 是探针纪律字段非 H 六元组 |
| 2 六不变量 | 部分重叠 | `invariant_probe` 是 DeepInfer/ReHarness 不变量别名；六条散见 `session_continuity`/`sage_verifiable_env.check_authenticity_tier`/`verification_gate_discipline` |
| 3 验证即执行 | 部分重叠 | `verification_gate_discipline.check_proof_command`/`verification_harness_integrity.check_certificate`；"同 artifact boundary/可检查即可构建"零命中 |
| 4 backend/no-toy | 部分重叠 | `verification_gate_discipline.check_output_read`（exit+全输出+失败数）、`sage_verifiable_env.check_authenticity_tier`；字节级制品校验/fail-not-skip 零命中 |
| 5 状态 workspace | 部分重叠 | `durable_task_persistence`/`no_replay_recovery.check_step_idempotent`/`atomic_io`/`hook_dispatch_governance_probe.check_dryrun_preview`/`append_only_integrity`；undo-redo、diff 友好 JSON 零命中 |
| 6 preview 真值 | 部分重叠 | `overview_delivery_integrity.check_body_delivery`/`compounding_archive_view`；producer-consumer + 源指纹 + trajectory.json 零命中 |
| 7 廉价检查/持久史 | 已覆盖 | `agent_report_diff_guard.check_diff_evidence`/`generational_evidence_audit`/`append_only_integrity.verify_append_only`/`dual_anchor_observer` |
| 8 可发现性 | 部分重叠 | `probe_registry`(自述空态未接线)/`skill_lifecycle_honesty`/`capability_evidence_matrix`；find/install/read/invoke + 任务时发现零命中 |
| 9 类型化动作/可操作错误 | 部分重叠 | `silent_failure_honesty`/`tool_failure_fabrication_probe`/`hook_dispatch_governance_probe.check_fail_visible_nonblocking`；actionable-error 零命中 |
| 10 自报折扣 | 已覆盖 | `benchmark_claim_probe`/`compat_scope_honesty`/KB-RSI07/KB-META01 贯穿 40+ 探针 |

**结论**：锚点 7/10 已覆盖否决重建；取锚点 1（真空缺 H 六元组）+ 锚点 4（实质缺口 制品真实性/后端真值）+ 锚点 6（实质缺口 preview 真值/producer-consumer）三组。锚点 3 并入 HAC 的 backend_truth 子检查，不重复造轮子。

## 4. 三只读探针落点

| 探针 | 文件 | 检查 | selfcheck |
|---|---|---|---|
| HAC 六元组契约 | `svagent/harness_agent_native_contract.py` | `check_six_tuple_completeness`（六元组缺维拦截）/ `check_explicit_inspectable_state`（隐藏焦点为唯一真值拦截）/ `check_backend_truth_boundary`（Python 仿制/验证不落制品边界拦截） | 15/15 |
| ATG 制品真实性 | `svagent/artifact_truth_gate.py` | `check_artifact_over_exit_code`（只信 exit=0 拦截）/ `check_fail_not_skip`（后端缺失静默 skip 拦截）/ `check_no_toy_backend`（Python imitation/toy renderer 拦截） | 15/15 |
| PTG 预览真值 | `svagent/preview_truth_gate.py` | `check_producer_consumer_split`（consumer 渲染/改项目、角色耦合拦截）/ `check_append_only_trajectory`（trajectory 覆盖写拦截）/ `check_source_fingerprint_truth`（screen-scrape 为真值/无源指纹拦截） | 15/15 |

骨架统一：受控枚举 `mode` + 真 bool，字面串/整数伪装 → `*.INVALID_INPUT`；中文锚点集中 `_A`；`blocked_at` 命中即短路；六字段固定；flag `*_PROBE_SCORED` 不自封 GREEN；不注册进懒加载表、不定义 `live_regression`（用 `live_shots`）。测试 `tests/test_cli_anything_deep_read_20261206.py` 58 项反向注入守卫全过；自检维持 `LIVE_SELFCHECK_GREEN` 100/6/0，盲区 98/98/98，`_LAZY`=279。

## 5. 五条可迁移借鉴

1. **接口契约六要素化**——把任何暴露给 agent 的工具显式建模为 H=(状态/命令/检查/渲染/验证/发现) 六元组，缺一维即不完整契约；比"能调用"更硬的可用性判据。
2. **退出码不等于真值**——`exit=0` 只是必要非充分；须校验用户真正打开的那个制品的结构/内容（字节级/格式/像素/时长为锚点），后端缺失要 fail loud 而非静默降级。
3. **只读观察者不染指被观察对象**——producer/consumer 职责分离、consumer 只读不渲染不改；append-only 轨迹把命令与状态绑定，可 replay、可审计；与本仓 `dual_anchor_observer`/`append_only_integrity` 同源印证。
4. **状态是一等工作面而非过程副产品**——命名/保存/可检查的状态图 + undo/redo + dry-run + 确定性 JSON + 并发写锁，让 agent 的探索可恢复、可 diff、可回放。
5. **存在 ≠ 有效性，自报数字一律折扣**——README 自身测试数三口径不一（2280+/2461/2330），87.8%/7.19× 无原始埋点可核；只借结构纪律，不把自报数字映射为判定或普遍规律。
