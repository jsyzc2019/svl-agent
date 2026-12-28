# Context Engineering 深研与机制化借鉴（§4S838）

> **一手源**：[X 帖 2137102686830899375](https://x.com/FishWoWaterA/status/2137102686830899375)（作者 FishWoWaterA，2026-12-27 08:26Z，1045 赞 / 137 转 / 74 评 / 98076 阅）→ [万字长文 2137101490087149568](https://x.com/i/article/2137101490087149568)《Context Engineering：从拆解 Codex 与 Claude Code Compaction 讲起》
> **一手取证**：`audit_context_compaction_20261228/fxtwitter_raw.json`（85266B，SHA256 `7d4cbe11d6a70358…`）、`article_full.md`（233 blocks / 14182 字，SHA256 `93067e96ff8036eb…`）、`verbatim_anchors.json`（29 条逐字唯一锚点，全部 `count=1`，SHA256 `837f2bd27614518d…`，符合本仓新纪律 `id/file/text` + `all_passed`）
> **分析前锁**：`audit_context_compaction_20261228/prereg.json`（SHA256 `1575631eb187e8…`）
> **交叉核验**（allowlist 内只读 GET + SHA）：`openai/codex@bf070786` 的 `compact_token_budget.rs`、`prompts/templates/compact/prompt.md`、`summary_prefix.md`；`badlogic/pi-mono` 的 `compaction.md`。**29 条锚点与源码逐字一致，未发现转述失真**；其中 Codex 注释跨行且重复出现两次，锚点取含函数签名的真实多行子串保持唯一，未放宽判据。
> **下载通道声明**：`api.fxtwitter.com` 属用户显式链接下载通道，非心跳 allowlist；本轮不改 `life_kernel.egress_forager.ALLOWLIST`，不进判定链。

---

## 一、核心论断：不是「如何记得更全」，而是「遗忘之后如何找回」

文章以「agent 刚完成上下文压缩，就重新提出用户早已否决的方案」开篇。其失败模式不是报错，而是**拿着一份通顺、完整、自洽的摘要，在错误的方向上越走越远**（锚点 A01）。作者指出：摘要必然有损，且在压缩发生的时刻无人能预知十步之后需要哪个细节（A04）；语言模型没有操作系统的缺页中断——**摘要遗漏一条约束时不会产生任何信号，模型只能看到一份表面完整的摘要**（A18）。

因此目标被重新表述为：**我们可以允许模型遗忘，但必须赋予它找回信息的能力**（A02）；「我会首先确保，它在遗忘之后知道去哪里寻找答案」（A19）。原文的关键区分是：加密决定谁能够读取内容，压缩决定哪些内容得以保留，两者之间没有必然联系（A05）——不把厂商加密项误当成更优压缩。

这与本仓的痛点高度同构：`SESSION_HANDOFF.md` 已 2584 行 / 844 个超长行，前 2400 行冻结；`AGENTS.md` 开篇即自陈「靠它接续会读到过期自相矛盾的流水账」，因此把 `AGENTS.md` 定位为「路标而非真相源」，权威数字一律现场跑 `tools/status.py` 抽取。本仓实际上已经用「真实环境权威」部分解决了文章所说的无声遗忘，但**尚未形成索引、触发、检索三要素的可执行闭环**。

---

## 二、六种做法与两家实现逐章对照

### 2.1 六种压缩做法（作者归纳）

| # | 做法 | 作用位置 | 成本 / 信息损失 | 本仓现状 |
|---|---|---|---|---|
| 1 | 分层压缩 tiered compaction | 调度层 | 低成本优先，高成本后备 | **新增** `tiered_compaction_selector` |
| 2 | 清理旧工具结果 observation masking | 历史 observation | 低 / 低，可重取 | **新增** M1 第一层 |
| 3 | 遮蔽动作空间 action space masking | 解码阶段 | 保留工具定义前缀，缓存友好 | 本仓无动态工具集，不适用 |
| 4 | 结构化摘要 structured summary | 摘要栏目 | 中 / 中，便于发现遗漏 | **新增** `handoff_summary_contract` |
| 5 | 可恢复压缩 restorable compression | 删除内容留指针 | 中 / 低（可查回） | **新增** `build_pointer_index` 等 |
| 6 | 状态外置 external state | 窗口之外 | 窗口只载当前工作所需 | 本仓 append-only 账本 + manifest 已具备基础 |

原文特别区分第 2 项与第 3 项：Manus 的遮蔽针对「接下来可执行的动作」（工具定义位于前部，增删会使其后缓存失效），清理旧结果针对「此前获得的观察」（修改历史 observation），两者实现位置与缓存影响不同。

### 2.2 Codex 三条路径（开源代码逐字核实）

1. **阈值与路由**：默认阈值为窗口 90%，用户只能调低；`turn.rs` 先查 token budget 特性，再按供应商是否支持远端压缩在远端/本地间选择。
2. **本地路径**：压缩 prompt 仅九行，要求撰写**交接摘要（handoff summary）**——「Create a handoff summary for another LLM that will resume the task.」（交叉核验 SHA `ab0c334d…`）；配套前缀要求「Use this to build on the work that has already been done and avoid duplicating work.」（SHA `e9b088e7…`）。**从后向前保留用户消息原文约 2 万 tokens，跳过以往摘要**，避免多次压缩误差累积。作者提炼：「最不能失真的内容，不应当经过摘要」（A03）。
3. **远端路径**：服务端返回加密 compaction 项 + 客户端保留约 6.4 万 tokens 用户消息；内容不透明，任务偏离时开发者无法查看/修正摘要遗漏。
4. **换窗路径**：`compact_token_budget.rs` 明确「Token-budget compaction skips model/server summarization and installs a fresh context window instead.」（SHA `a6a25ef7…`）；剩余约 6144 tokens 时提醒先保存笔记再 `new_context`，预算耗尽时禁止继续执行或给最终答案，仅允许写一次笔记后换窗。当前标记 `UnderDevelopment`、默认关闭。

### 2.3 Claude Code 三层压缩（成本递增，推迟模型调用）

| 层 | 机制 | 触发与缓存细节 |
|---|---|---|
| 1 | microcompact（observation masking） | 清理 Read/Bash/Grep 旧输出；时间触发（缓存已过期）或 `cache_edits` 计数触发（缓存有效时指示服务端删除，保前缀） |
| 2 | session memory compact | 后台持续维护 `summary.md`；复用已有笔记替换较早历史，几乎无等待 |
| 3 | full compact | 填九栏（含「用户所有消息」专栏）；**先分析后摘要**（`<analysis>` 草稿丢弃）、**明确禁止调用工具**、**连续失败三次熔断** |

压缩后重建：根目录 `CLAUDE.md`、auto memory 从磁盘重读，skill 在 5000/25000 tokens 预算内重附；文件处理从「重新注入最近文件 50K」转向「最多给五个路径按需读取」——**方向是更多依靠指针与主动读取**。

### 2.4 上下文 / 会话 / 记忆三概念与 OS 类比失效点

| 概念 | 定义 | 类比 |
|---|---|---|
| Context window | 当前轮次可见，容量有限且每轮计费 | RAM |
| Session log | 实际发生的完整记录，只追加、不修改，窗口之外 | disk |
| Memory | 从过往经历筛选出的、预期未来有价值的信息 | 换出/缓存策略 |

Compaction ≈ 内存压缩；Session handover ≈ checkpoint / restore。**类比失效处正是缺页中断**：程序访问不在内存的地址时硬件触发 page fault，OS 调回页面且程序无感；语言模型没有对应机制。因此仅保存原始轨迹不够，还必须解决**索引、触发、检索**三件事（A10–A17）。

### 2.5 恢复机制对照：Codex history+notes vs Claude forked agent

- **Codex（PR #39827）**：`history` 四个只读工具（`list_windows`、`list_items`、`read_item`、`search_contents`）+ `notes` 五个读写工具（按前缀列/读/搜/追加/写，虚拟路径不落项目目录）。四项设计值得注意：①**笔记必须记录 window ID 与 item ID**（笔记兼具摘要与索引）；②`search_contents` 执行**区分大小写的字面子串查找，无 embedding**（适合函数名/报错/路径精确查找，局限是无法处理同义表述）；③新窗口可自动载入近期笔记（不载入/仅名称/完整内容三档）；④支持 `agent_name` 读取其他 agent 历史，缓解多 agent 逐层转述损失。代价：依赖 OpenAI 后端登录，历史最终一致。
- **Claude Code**：后台 forked subagent 维护唯一 `summary.md`，权限仅编辑该文件；1 万 tokens 后建笔记，此后每新增 5 千 tokens 且累计 3 次工具调用或自然停顿才更新；`cache-safe forking` 继承父会话前缀，只为末尾新增部分付全价。代价是 fork 成本，因此缓存至关重要。
- **关键区分**：session memory 服务当前会话延续，auto memory 跨会话保存项目经验与用户偏好；二者之间必须经过筛选，否则长期记忆积累低价值内容。

### 2.6 作者的设计主张：从容量触发到信息缺口触发

**容量与完备性是两个独立维度，而现有的触发机制通常只考虑前者**（A08）：窗口仅用 30% 时可能已缺一条关键约束，用 85% 时也可能不缺任何信息。作者主张把完备性判断纳入 agent loop，在执行关键动作前依次：识别缺口（gap detection）→ 逐项检索 notes / history / 真实环境 → 核对冲突（以环境为准并更新 notes）→ 依据充分才执行，仍有缺口则向用户确认或改用可逆动作。触发时机须具体：刚换窗口、准备不可逆操作、即将推翻先前决定、同一错误第二次出现。并须显式标注「本次省略了哪些内容」、检索本身也要预算（先索引再片段）。

### 2.7 Harness 工程取舍与实施顺序

- **专用 harness**：用绑定换取 `cache_edits` 等未公开能力、按模型目录定制 reminder 措辞与阈值、服务端加密状态；代价是供应商锁定，换模型时 reminder 注入位置、notes/history 训练契合度、加密项兼容、缓存重建全成问题。
- **通用 harness（pi）**：`reserveTokens=16384`、`keepRecentTokens=20000`、结构化摘要（Goal / Constraints & Preferences / Progress / Key Decisions / Next Steps / Critical Context + 文件清单）、工具结果序列化截断 2000 字符、关闭摘要请求缓存写入、压缩作为 append-only `CompactionEntry`（带 `firstKeptEntryId`）、`session_before_compact` 扩展点。放弃缓存前缀复用，换取可移植性与廉价摘要模型。作者建议通用框架做到**稳健默认 + 充分扩展点 + 完整历史**，并提出 **portable record**：自有格式保存原始轨迹、纯文本笔记；厂商加密项与缓存标记只作可重建派生数据。
- **实施顺序（6 步）**：完整历史持久化（稳定 ID）→ 前缀稳定 → 分批清理旧工具结果 → 交接式结构化摘要（保用户原文、标明省略与位置）→ 字面搜索与按 ID 读取（积累未命中后再评估向量检索）→ 预算提醒、后台笔记与校验 agent。
- **五项评估指标**：约束保留率、决策召回率、重复失败率、恢复成本、缓存命中率；不要仅用压缩率评价。建议的简单对照实验是：开头设不显眼约束，跑至少三次压缩的任务，比较启用历史检索工具前后是否违反约束。

---

## 三、本仓机制化落地（5 组纯函数门 + 确定性对照）

全部实现于 `svagent/recoverable_compaction_gates.py`（stdlib-only，无网络/写盘/spawn，六字段恒定，不进 verdict、不自动采纳），对照实验在 `tools/compaction_ablation.py`，守卫在 `tests/test_recoverable_compaction_gates_20261228.py`（7 例全绿）。严格去重矩阵见 `audit_context_compaction_20261228/dedup_matrix.json`（11 行）——本仓既有 30+ 只读体检探针只判结构诚实，本轮只补**可执行闭环**的真实空白。

| 机制门 | 对应原文锚点 | 实现要点 |
|---|---|---|
| `tiered_compaction_selector` | A06 / §2.1 / §2.3 | 成本递增三层 + 连续失败 3 次熔断（`circuit_open`）+ `cache_prefix_preserved` 显式校验 |
| `handoff_summary_contract` | A01 / A03 / A10 / §1.2 / §4.2 | 固定七栏（含 `Omitted & Pointers`）；用户约束逐字回写并校验；省略项必须带地址；不显眼约束不进摘要 |
| `build_pointer_index` / `lookup_by_id` / `literal_search` / `retrieve_with_budget` | A07 / A12 / §3.1 | 稳定 `(window_id,item_id)` 唯一键；区分大小写字面搜索、无 embedding；先按 ID 后搜索；token 与片段双预算硬守卫，不静默截断 |
| `gap_triggered_action_gate` | A08 / A09 / A11 / §3.3 | 仅绑定 5 个高代价触发时机；四步链路；`notes→history→environment` 逐项检索；冲突以环境为准并标记 `notes_update_required`；有缺口且不可逆必须 `CONFIRM_WITH_USER` |
| `compaction_quality_metrics` / `portable_record_split` | A13–A17 / §4.3 | 五项指标 + 缺字段 `INSUFFICIENT_DATA`；基础记录与厂商派生数据分层 |

### 确定性回放对照（诚实边界）

`audit_context_compaction_20261228/ablation_20261228.json`：按原文 §4.4 建议，在开头设置不显眼约束（逐字取自 `AGENTS.md` §1.5「临时脚本用后即删、篡改测试只在临时副本」），使用本仓真实冻结五件套 SHA、判定三值、决策理由与已否决方案作事实源，执行 **3 轮压缩回放**。

| 指标 | 摘要-only | 摘要+可恢复指针索引 | 说明 |
|---|---|---|---|
| 约束保留率 | 0.0 | 1.0 | 逐字约束在契约中回写，不经过摘要 |
| 决策召回率 | 0.0 | 1.0 | 按稳定 ID 取回决策理由 |
| 重复失败率 | 1.0 | 0.0 | 缺口门在推翻决定前召回已否决方案 |
| 恢复成本（tokens/轮） | 98.0 | 73.0 | 仅取所需片段，避免重载旧窗口 |
| 恢复步骤（总） | 6 | **15** | **代价如实记录**：可恢复性以更多检索步骤换取 |
| 缓存命中率 | 0.0 | 0.9 | 前缀稳定 + 末尾追加 |

> **必须声明**：这是**确定性纯函数回放**，检验的是「约束逐字保留 / 指针召回 / 预算守恒 / 缺口触发 / 环境优先」这些工程机制是否可执行且守恒，**不是大模型实测**，不宣称真实 agent 行为收益，不伪造真实事件输入，不进 verdict、不自动采纳。臂 B 恢复步骤增加是实质代价，不隐藏。

---

## 四、与既有治理/自动化的关系与未覆盖项

- **已接入的权威源**：`tools/status.py --quick` 现场抽取（真实环境优先）与 `tools/agent_handover_board.py` 7 项 `NO_LIVE_INPUT` 被用作 M4 的触发事实与消融材料，**未改判据、未制造 PASS**。
- **冻结面与边界**：五件套 `b030e858 / fe56291b / 5f7a2584 / 0f3ccb13 / b7a34ffd`、判定三值 `GAP_INCONCLUSIVE / false / false` 与六字段零漂移；本轮不新增 allowlist 域名，不触碰凭据，不改变推送纪律。
- **本轮未做（诚实边界）**：① 未实现真实 LLM 压缩引擎或后台 forked agent（本仓能力层不自动调用外部模型进入判定链）；② 未引入向量检索——遵循原文「先字面搜索，待积累足够未命中后再评估」；③ 未对 `SESSION_HANDOFF.md` 前 2400 行冻结内容做回填或改写（append-only 纪律）；④ 未以回放指标推动任何治理裁定，终裁权仍在用户。
