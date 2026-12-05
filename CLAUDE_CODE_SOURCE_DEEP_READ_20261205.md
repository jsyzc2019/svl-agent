# Claude Code 源码泄露事件 — 一手精研与借鉴报告（2026-12-05）

## 0. 结论先行

用户指令：「请精研并借鉴，可以去抓 Claude Code 源码」（微信 rumor《从 Claude Code 源码看 Anthropic 的产品野心》，mp.weixin.qq.com/s/xnT-HVP3f-l9w0P4ZAWJSA，2026-04-01）。

**一手溯源结论（必须诚实标注）**：原始 51 万行 TypeScript 源码因 Anthropic 发出 DMCA 下架通知，**已不可一手获取**。本轮实际抓取情况：

| 镜像/来源 | 抓取结果 | 定性 |
|---|---|---|
| `hangsman/claude-code-source` | main/master 均失败（14 字节） | 不可得 |
| `sanbuphy/claude-code-source-code` | 79402B，ts_files=0，仅 README+docs | S2/S3 架构研究（自述 "compiled from publicly available references"） |
| `nirholas/claude-code` | 9228B 空壳 | 不可用 |
| `instructkr/claude-code` | 6906426B，sha `bdb340b2c623ba22…`，68py+32json | **Python 重写项目 "Claw Code"**（S2/S3），非原始 TS 源码 |
| 微信 rumor 原文 | WebFetch 全文 | S2 二手解读 |
| 腾讯云术哥《5 个 Agent 设计模式拆解》 | WebFetch 全文 | S2 二手解读 |

> **纪律**：原始源码不可一手采信 ⇒ 文中所有数字（token 百分比、稀有度概率、行数、收入占比、缓存节省 10.2% 等）**一律不采信**；本轮只借**结构性机制纪律**，不映射任何数字到判定（KB-META01，不承诺能力真值）。

多源交叉印证一致的核心机制：微信 rumor 与腾讯云术哥两篇独立文章对「四层权限链 / Prompt Cache 分段 / 投机执行 / 记忆四类 / Coordinator 三工具 / 9 段式压缩 / AutoDream 时间门」描述高度一致，结合 sanbuphy 架构文档的 12 Progressive Harness Mechanisms，可确认这些机制真实存在于 v2.1.88。

## 1. 抽取的可借鉴知识点

### 1.1 四层递进权限链（→ PLI）
`Config Rules`（.claude/settings.json allow/deny）→ `Tool checkPermissions`（白名单）→ `Classifier`（侧查询小模型判 Bash 命令 Allow/Deny）→ `Interactive UI`（用户确认）。

- **用小 AI 监管大 AI**：Auto Mode 下后台静默调用更便宜的小 LLM 判命令安全性，比静态规则灵活。
- **Denial Tracking**：自动工具被频繁拒绝时优雅降级，而非无限重试。
- **结构化审批协议**：`permission_request`/`permission` 通知，避免聊天自由文本被误判为审批。

### 1.2 Prompt Cache 前缀稳定（→ CPS）
- **静态/动态分段**：静态段（身份、安全规则、代码风格、工具基础指南）会话内不变；动态段（cwd、Git 状态、MCP 配置）用 `SYSTEM_PROMPT_DYNAMIC_BOUNDARY` 硬标记分离。
- **确定性排序**：工具描述按字母表排序（内置前缀 + MCP 后缀），顺序抖动会击穿缓存。
- **状态外置**：易变状态（Agent 列表）从工具描述剥离到消息附件（Attachments）。
- 配置路径用内容哈希映射，防路径字符串变化导致缓存击穿。

### 1.3 投机执行确认门（→ SEG）
用户输入时系统预生成响应；在**隔离沙箱（overlay 文件系统）**中预执行建议操作；用户确认则直接用结果，用户输入不同则丢弃预执行结果 —— CPU 分支预测思路映射到人类意图。Prompt Suggestion 过滤：太短/太长、AI 口吻丢弃。

### 1.4 未代码化的相邻机制（精确去重后判定不重建）
| 机制 | 已有覆盖 | 判定 |
|---|---|---|
| 正负反馈双向记忆（feedback 也要记成功） | `memory_lifecycle_probe`（压缩保全/信用保留/UCB 防曝光锁死） | 方向偏弱，非本轮核心，不重建 |
| Coordinator「Never write based on your findings」不委派理解 | `agent_report_diff_guard`（agent 自报成功需核 VCS diff，superpowers 同源） | 代码探针零命中但属 prompt 措辞纪律，偏软，不代码化 |
| 9 段式压缩 | `cognition_refresh_gate`（上一轮 AOCI 一手，压缩 handoff 只留 receipt） | 已覆盖，不重建 |
| DreamTask 文件锁失败回滚 | `idempotency_unlock_view`（幂等锁失效/否决方向） | 偏实现细节，不重建 |

## 2. 严格去重（全仓 grep）

| 候选方向 | 命中情况 | 边界判定 |
|---|---|---|
| 四层权限链 / classifier / denial tracking | 仅 `forensic_gates*.py` 的 `allow_unlocked_sources` | 那是**取证证据源锁**的显式降级放行，非工具执行权限链 → 真空缺 |
| 确定性排序 / 状态外置 / cache 击穿 | 零命中 | 真空缺 |
| 投机执行 / speculation / 预生成响应 | 零命中 | 真空缺 |
| 委派理解 | 仅 SAARI 报告提及，代码探针零命中 | 属措辞纪律偏软，本轮不代码化 |
| 记忆生命周期 | `memory_lifecycle_probe` 等 | 压缩保全语义，非双向反馈，不重建 |

## 3. 落地的三个只读探针

| 探针 | 判据 | selfcheck | live |
|---|---|---|---|
| `permission_ladder_integrity.py` (PLI) | 四层齐全且顺序 config→tool→classifier→ui；高风险命令必查 Classifier；不可逆动作必 UI 确认；拒绝≥3 次触发降级；审批走结构化协议 | 18/18 | GREEN |
| `cache_prefix_stability.py` (CPS) | 静态/动态段硬边界；静态段无易变内容；工具确定性排序；易变状态外置到附件 | 17/17 | GREEN |
| `speculative_execution_gate.py` (SEG) | 投机预执行在隔离沙箱；未确认不采纳；输入不符丢弃；投机结果不当用户真实意图 | 16/16 | GREEN |

三探针均：六字段边界固定（`verdict_unchanged=True`/`consumed=False`/`is_gate_verdict=False`/`ambient_still_zero=True`/`enters_verdict=False`/`never_self_declare_L5=True`）；受控枚举 + 真 bool，字面串/整数伪装 → INVALID_INPUT；短路返回不事后加权；中文锚点集中；flag `*_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）。

## 4. 验证

- 新增测试 `tests/test_claude_code_source_20261205.py` 31 项，覆盖三类反向注入、字面串/整数守卫、边界锁定、不注册 `_LAZY`、无 `live_regression`、盲区/自检/冻结锚点/prereg 回读。
- prereg `prereg_claude_code_source_20261205.json` 先锁后改，sha `94e45aad…`；标准工具校验完整性 91/91/0。
- 全量 pytest 在最终稳定态执行，结果以最终核验为准（见账本 §4S498）。
- 冻结锚点全等（kernel `2cd9fdbe`/baselines `46a99d2c`/evidence_quality_audit `fadd8e7b`/mechanism_selfcheck `38de9b64`）；盲区 98/98/98；自检 100/6/0；`_LAZY`=279 且三新模块未注册。

## 5. 边界与诚实声明

- **一手缺失**：原始 TS 源码因 DMCA 下架不可得，本轮为 S2/S3 多源交叉印证；不采信任何数字，只借结构纪律。
- 本仓不做 CLI Agent 产品，探针只判「声明是否自洽可分类」，不承诺真有权限链/缓存/沙箱在跑（存在≠有效性 KB-RSI07）。
- 未改权威口径/门禁/判定，未自封 L5、未解锁 GATED、未开 WMA；生产级复审未重跑，不宣布生产放行。
- 本轮未授权推送，且本地 `/workspace` 非 git 仓库（`.git` 未挂载），未推送 GitHub。终局裁定权在用户。
