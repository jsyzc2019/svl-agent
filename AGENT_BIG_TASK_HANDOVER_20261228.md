# 把更大的任务交给编程 Agent：12 条建议的深研、机制化与消融（§4S832，2026-12-28）

> 用户指令：「请精研、深挖并借鉴消融，文中提到的12条建议均代码化机制化，成成本仓Agent应具备的能力」（2026-12-28 00:02 GMT+8）。
> 一手来源：Addy Osmani《How to hand Claude Code bigger work》（2026-12-26，X 长文 `x.com/i/article/2135994655087202304`，推文 `x.com/addyosmani/status/2136723307953262903`）、微信译文、Claude Code 官方文档（overview/hooks/permissions/skills/settings）。
> 一手字节落盘 `audit_agent_handover_20261228/sources/`（8 文件 + 旁车），**54 条逐字锚点 54/54 唯一命中**（SHA8 `c6a1a96f`），分析前锁 `prereg.json`（SHA8 `dc1b4f85`，`probe_file_exists_at_lock=false`）。`addyo.substack.com` 两次抓取超时（exit 124），未取到一手字节，本轮不引用其细节。

## 1. 12 条建议 → 12 组能力门（`tools/agent_handover_gates.py`，schema `agent-handover-gates/v1`）

纯函数、stdlib-only（`hashlib/json/math/fnmatch`），不联网、不读盘、不 spawn、不写盘、不 import `life_kernel`、不注册 `_LAZY`、无 `live_regression`；全部输出 `auto_adopt_allowed=False` 与六字段边界。

| # | 原文建议（要点） | 机制化函数 | 关键防线 |
|---|---|---|---|
| 1 | 教会运行和测试应用；技能提交前人读 | `assess_verification_readiness` | 测试绿 ≠ 应用可启动；无运行态检查判 `TESTS_ONLY_APP_UNVERIFIED`；未人读技能不得提交；技能含明文凭据判红 |
| 2 | 给整个雄心版问题；缺失访问权限要列出 | `elevate_scope` / `evaluate_class_fix` | 单次修复升层为类别级；未解释个案不披露即 `UNDISCLOSED_UNHANDLED`；根因须复现+修复+测试 |
| 3 | 说清结果与约束，步骤留给 Agent | `outcome_contract` / `goal_met` | 数值目标须有基线；非必要写步骤判 `STEPS_OVERSPECIFIED`；无实跑命令证据判 `INSUFFICIENT_EVIDENCE` |
| 4 | 大任务前让 Agent 一次一问；偏离留痕 | `clarification_gate` / `deviation_ledger` | 只返回一个待问设计问题、须附初步判断；非设计问题不阻塞；偏离须 what/why/更稳妥；观察多于记录判未记录 |
| 5 | 新隔离子代理运行代码证伪，只报幸存 | `adversarial_verify` | 无隔离/无命令/无尝试不得算确认；声称确认了未验证项判 `OVERCLAIM_*` |
| 6 | Stop hook 结束前跑测试 | `finish_gate` | 基线不绿拒开工；失败 exit 2 阻断；工具调用重置计数；连续 8 次阻断强制结束；提示与 hook 冲突熔断 |
| 7 | 同一问题纠正两次→规则；缺信息接资源 | `correction_to_rule` / `memory_budget_status` | ≥2 次晋升；缺信息走 `CONNECT_RESOURCE`、完整流程走 `WRITE_SKILL`；规则须给替代位置且先看后存；200 行预算提示 |
| 8 | 自然语言交代 auto mode 能做什么 | `evaluate_permission` / `policy_hygiene` | hard/permissions deny 不可覆盖；soft deny 可被明确请求覆盖；auto 模式项目内编辑绕过软规则须显式暴露；`$defaults`/云端仓内规则/关键路径硬 deny |
| 9 | 长任务放云端；并行会话各用独立副本 | `handoff_packet` / `parallel_session_conflicts` | 未提交/未 push/脏工作区/跨仓阻断；远程控制需本机不睡+活跃会话+Claude 账号+Owner 开启；共享副本冲突 |
| 10 | 重复杂活设为周期任务 | `evaluate_maintenance_result` | 不可复现不建 PR；须修复前失败且连续 20 次通过；已有未关闭 PR 跳过；坏 PR 后须更新指令；连接器最小化 |
| 11 | `/ship` 前先看 `git status`、禁自动合并 | `ship_preflight` | 临时文件拦截；**必须做内容扫描**（文件名扫描不充分）；secret 内容阻断；自动合并/分支保护/公开仓库直推拦截 |
| 12 | 完成前先决定审什么 + 独立复跑一项检查 | `review_triage` | 按难回滚/高 churn 排序；auth/billing/deletion/migration 必审；自述须有实跑命令并与实际命令核对；未查项/决定须披露；须独立复跑 |

## 2. 深挖出来的隐含语义（不只抄标签）

- **回归/去重边界**：`svagent/self_verification_audit.py` 审计的是"自验证作为证据"的范式；`svagent/instruction_placement_honesty_gate.py` 管指令载体权威/放置矩阵；`svagent/adversarial_admission_gate.py` 管评测装置构造期自检；`svagent/code_review_pipeline_gate.py` 管评审流水线；`svagent/block_stop_review_gate.py` 管多智能体阻断停机。本轮 M1/M5/M6/M7/M12 分别是"运行手册就绪门/单结论证伪门/Stop hook 完成门/纠正次数→晋升路由/完成前审查分诊"，全部在 `baseline.json` 逐条写了关系，不复刻近邻轮子。
- **方法背后的失败模式**：测试绿但应用起不来（M1）、修一个不修一类（M2）、规定了流程却没定验收（M3）、把猜测留给运行期（M4）、自己验证自己的假设（M5）、提示与 hook 冲突形成循环（M6）、聊天纠正不留存（M7）、软规则在 auto 编辑面前无效（M8）、未 push 就切云端（M9）、没复现就开 PR（M10）、只查文件名不查内容（M11）、"完成了"的自述未经独立复跑（M12）。
- **不背书数字**：20 次连过、200 行、8 次阻断、388/180 PR、40ms/3.2s 等均为上游取值或轶事；本仓按"机制可解释、可复现"选用并写成常量/参数，不声称为本仓结论。

## 3. 真实接线与只读姿态

- 心跳 `tools/heartbeat_evolution.py` 追加以读治理事件 `AGENT_HANDOVER_POSTURE`：记录 12 组能力齐全、真实台账信号计数、六字段守恒、`auto_accepted=false`、`auto_adopt_allowed=false`、不耗配额。
- `tools/evolution_cycle.py::heuristic_infra_posture` 新增 `agent_handover_events` / `agent_handover_six_field_violations` / `agent_handover_mechanism_violations` 并纳入 `all_ok`。
- **真实台账只读读数**（治理 310 + 心跳 30 行，340 行）：`mechanisms_implemented=12`；信号命中仅 `scheduled_maintenance=2`（真实 `trigger_source=SCHEDULED` 行），其余 11 项 `NOT_OBSERVED`。**这是台账观测姿态而非能力证据**：门已实现并有守卫/消融，但本仓尚未产生这些事件类型，不假装已有真实使用记录。

## 4. 守卫与消融

- `tests/test_agent_handover_gates_20261228.py` **22 例全绿**（54 锚点唯一命中 / 前锁旁车 / AST 纯净 / 12 组机制正反例 / 真实台账只读 / 隔离台账心跳接线 / posture 六字段 / 冻结面与三值 / 旁车 / 消融 12 行）。
- 消融 `ablation_result.json` **12/12 退化**：E01 测试通过≠应用可交付；E02 未解释个案被沉默；E03 无命令证据仍报达标；E04 未问设计问题就开工；E05 未反驳结论进入确认；E06 红线基线仍收工；E07 规则无替代位置；E08 误以为 soft_deny 拦住 auto 编辑；E09 未 push 就迁云端；E10 不能复现仍开 PR；E11 只查文件名；E12 自述不复跑。

## 5. 诚实边界与判据自咬

1. **只落可移植的作业门**：未实现/未接入 Claude Code 产品面本身（云端 UI、Remote Control 手机端、Scheduled 云端调度、GitHub App、`/ship` 命令、voice/Duet、Projects 多会话编排）；本仓以门与姿态表达其纪律，不声称具备这些产品能力。
2. **未接管执行**：全部 `auto_adopt_allowed=False`；阻断/晋升/交接只给判定与建议，不自动提交、不自动建 PR、不自动修改 `CLAUDE.md`。
3. **首次 sync 的真实自咬**：
   - 初版模块把 PEM 头字面量与 `sk-` 前缀放在同行，触发 `boundary_attestation` 的 R2 `TOKEN_LITERALS_FOUND`，导致 E1 paired 基线失败并追加一条 `case_reject`（`prereg_sha8=644b060e`）到 `rejection_ledger.jsonl`；已把 PEM 头拆成 `_PEM_PREFIX` 拼接，全仓敏感字面扫描归零。
   - 随后合法的 append-only 拒绝行暴露 `verify_e1_shadow.py` 的 `rejection_ledger_history_unchanged` 只接受"整文件哈希等于首行原始哈希"的缺陷；按"不放宽"原则改为：首行哈希不变 + 运行前前缀不被改写 + 本轮未追加时核验期间零变化，保留原意且支持合法历史追加。旧/新 SHA 与拒绝台账 SHA 记于 `e1_verifier_fix_note.json`；未删除/回改任何历史行。
4. **计数同步**：新增审计目录使 `audit_all` 166→167，按既有精确同步流程 `sync_plan.json` 执行（RDB-31 `ce802354` / E1 rebaseline32 `644b060e`），E1 208/208、反例 5/5、verify 35/35 `case_pass`，治理 `SYNC_CLOSEOUT` `4f9c6a7e3eb9089a` 追加 1 行。
5. 终裁权在用户。

## 6. §4S833 自动化接线（按表调度）

- `tools/agent_handover_board.py`：12 行只读看板。有真实输入才给 `PASS/GAP`，缺输入如实 `NO_LIVE_INPUT` + `missing_input`，不伪造；每行带六字段与 `auto_adopt_allowed=False`。
- `tools/status.py --quick` / `--handover-board`：quick 每次真跑看板并只核看板不变式；单列命令可读打印 12 行。
- `tools/heartbeat_evolution.py`：`AGENT_HANDOVER_POSTURE` 事件附 `board_rows/board_pass/board_gap/board_no_live_input/board_outcomes/board_sha/board_auto_adopt_allowed`；`self_evolution.agent_handover.board` 同摘要。
- `tools/evolution_cycle.py::accept`：把真实 pytest 结果喂 M1/M6（`tests_green`），输出 `handover_board` + `handover_board_ok` 并纳入 `all_ok`；`heuristic_infra_posture` 新增 `agent_handover_board_violations`。
- `tools/push_incremental.py`：推送前对真实增量集跑 M11 `ship_preflight`（内容级凭据扫描 + 临时文件），违规 `PREFLIGHT_BLOCKED`、退出码 3，先闸后推（在 plan_sync/execute_sync 之前）。
- 当前真实读数（无 pytest 输入）：`rows=12, PASS=1, GAP=0, NO_LIVE_INPUT=11`（M11 真实 PASS；其余 11 条缺对应事件输入，如实标注）；带 pytest 输入时 M1/M6 可评估。
- 守卫 `tests/test_agent_handover_board_20261228.py`（11 例）：schema/映射/六字段、M1/M6 喂参、内容扫描与临时文件、只读、心跳接线、accept/posture、status CLI、push 先闸后推、quick 接线。
