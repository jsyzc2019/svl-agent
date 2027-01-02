# im4codes/imcodes 精研消融报告（两遍深读）

**审计目录**：`audit_imcodes_20270101/`
**prereg（分析前锁）**：sha8 `afbd68bb` · **一手取证**：46 文件 816,213 B（首批 41 文件 543,543 B + 第二遍增量 5 文件 272,670 B），清单 sha8 见 `sources/sha256sums.txt`
**路由**：source-driven（Δ+0.3333）· **写回**：KB 646→648（KB-EXT-IMC-01/02，白名单授权）
**两遍协议**（用户指令「深度精研2遍」）：第一遍全景（README/AGENTS.md/部署与文档骨架）→ 第二遍针对性回验（跨供应商审计契约/执行池/记忆投影/配额槽位一手代码级核对，增量取证 5 核心实现文件）

## 1. 取证方式（如实）

- 沿用 allowlist 通道 `api.github.com` contents API（PAT 仅内存不打印不入仓）；文件树首次请求 60s 超时（1.69/2.22MB），加长至 240s 重试完整取回（7,245 项，无 truncated）。
- **排除声明**：web/landing/test 资产约 97MB、native 二进制、README.i18n 其余 5 语种（同构翻译）；配额均衡仅有测试文件与文档描述，核心实现未单独取证（如实标注：7-day quota 均衡结论基于 README/AGENTS 文档面，非代码级核验）。

## 2. 仓库画像

IM.codes：**自托管 AI Agent IM 工作台**（2026-03 建仓，912 stars，TypeScript+Rust monorepo 6,864 文件 210MB，2027-01-01 仍在推送，100% 自举开发）。架构：浏览器/移动端 → WebSocket → 自托管 Server（Hono+PostgreSQL，60+ 路由）→ Daemon（tmux/ConPTY 进程代理 + 18 个 SDK transport 供应商）+ Rust edge 受控节点。核心能力：全局任务模式（Main Window 分解、记忆共享 Sub-Window 并行）、跨供应商 Executor×Auditor 评审回路、7 天配额自动均衡与执行池故障转移、pgvector 跨机同步记忆、RCU 远程计算机使用 + 免费 4K 远程桌面、手机端全功能指挥。

## 3. 关键洞见（两遍深读一手命中）

1. **审计收敛契约**（第二遍代码级核验，`task-pairs/messages.ts`）：PASS/REWORK 裁决受确定性契约校验——PASS 不得带 blocking 级发现、REWORK 须 ≥1 blocking；违反者「verdict recorded but not applied」，并内联返回精确再提交指令（契约 ID + blocking 集 + 标记格式示例），形成**带教学的收敛回路**而非静默丢弃或人工仲裁。零发现 PASS 禁止把未加括号的清单升格为 findings。→ KB-EXT-IMC-01。
2. **默认同族次级审计员的经济学反差**（`task-pairs/pool.ts` L13-15）：无执行池时默认审计员是 Brain 同族次级模型（anthropic→sonnet 等），「never another vendor, never the family's flagship」——省配额优先于偏差独立性；跨供应商审计须显式配置。与 KB-EXT-FLE-02 跨族消解自偏好形成两档对照：**自评风险场景必须跨族，纯执行场景可同族省配额**——按风险显式选择。
3. **记忆消费可见化**（`memory.ts` + AGENTS.md）：problem→solution 结构化卡片 + 可见召回卡四元元数据（why-recalled/relevance/recall count/last-used）；4 层持久身份（user/project/session/pair）永不压缩；/handoff 显式交接替代 compaction 遗忘；跨机投影对非属主一律 404「missing」防存在性探测；pod-sticky `?serverId=` 约定使 per-pod 内存态显式寻址。→ KB-EXT-IMC-02。
4. **AGENTS.md 治理层与本仓高度同构（佐证不打卡）**：lint:max-lines-ratchet（新文件硬帽 1500/2000 行 CI gate + 旧文件棘轮只降不升）≈ 本仓 §8 左移阶梯；test-session-guard「新命名族必须同变更内更新守卫及其测试」≈ 红绿见证；零容忍共享字符串常量（先 grep shared 再 import，NEVER 两处定义）≈ 本仓 baselines 单源；mega-file shrink-only 渐进解耦 ≈ 冻结面外增量纪律。全仓无共享文件系统的多机架构亦与本仓「远端 main 唯一权威副本」设计同构。

## 4. BIA 去重三分

| 分档 | 计数 | 明细 |
|---|---|---|
| fully_covered（不重复造卡） | 4 | 盲评机械件（KB-EXT-DAR01 已含选票 schema 校验）、跨族评审偏差消解（KB-EXT-FLE-02）、记忆压缩遗忘（KB-AUDIT12）、单源常量/左移阶梯（本仓 §8 已机制化，AGENTS.md 为佐证） |
| partial（补增量并入新卡） | 2 | 消费可见化/4 层身份/404 防探测 → KB-EXT-IMC-02；同族 vs 跨族审计经济学 → KB-EXT-IMC-01 |
| structural_gap（新建卡） | 1 | 审计收敛契约（verdict-not-applied 教学性拒绝回路）→ KB-EXT-IMC-01 |

## 5. 写回

- KB-EXT-IMC-01（external_finding）：审计收敛契约 + 裁决一致性校验 + 同族/跨族审计两档选择。
- KB-EXT-IMC-02（external_finding）：记忆消费可见化 + 持久身份分离 + 显式寻址路由 + 404 防探测。
- 授权：operational-autonomy 白名单（§4S901）+ TRUST_ROOT_ACK 显式携带，首跑通过。

## 6. 判定边界

三值 GAP_INCONCLUSIVE / l3=false / absolute=false 零接触；六字段恒定；冻结面零接触；advisor-only 不进判定链；终局裁定权归用户。
