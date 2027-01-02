# 单篇精研消融：知乎《Claude Project: Harness 设计的巅峰》（Ludamn，编辑于 2026-12-28）| 2027-01-02 17:48

- **取证**：zhuanlan.zhihu.com/p/2121007021025648752 全文 WebFetch（约 5.5K 字全文完整，含原文提示词引文）。
- **证据分级（诚实标注）**：社区逆向分析文——作者自述「结合社区逆向资料拆解」，标注「包含 AI 辅助创作」；**非 Anthropic 官方文档一手**，提示词引文为逆向转述、不可独立核验（B 级取文/C 级数据效力）；机制描述与官方已发布能力（subagent/MCP/memory 工具）方向一致但细节真伪无法确认——数字与条款只作设计模式素材，不作事实引用。

## 一、文章说了什么（逆向拆解 Claude Project harness）

- **术语层**：Channel（项目容器）/Coordinator（协调者）/Thread（工作单元）/Session（执行会话）/Wake（唤醒事件）/Relay/Hearthbot（协作 MCP）/Project Memory/Overview。
- **核心命题**：模型在进化、并发在上升、人类注意力恒定——下一代交互设计围绕**节省人类上下文**展开。用户只与 Coordinator 对话；Coordinator 经 post_message 工具而非裸 LLM output 回复（工具调用+tool description 比提示词更能塑形行为，且 harness 可借工具副作用控制模型）。
- **四个长尾问题与其 harness 解**：①原意丢失——Coordinator 给 Thread 派单时引用用户原始消息，Thread 有工具回原会话提取语义；②任务死掉——Thread 须以一次 MCP 工具调用（post_message last_message / no_reply_needed）显式结束 Turn，**沉默也需要原因**（reason 枚举：nothing_to_add/not_for_me/asked_to_be_quiet/holding_updates，后者附三个延迟唤醒兜底：Time Limit ≥10 分钟/Quiet Wake 等用户停顿/Catch-up Wake 离开期集中汇报）；③Turn 结束≠任务结束——事件驱动订阅工具（subscribe_pr_activity/watch_url）让任务生命周期跨越 Turn；④打扰控制——默认沉默、只有三类信息值得汇报（Needs you/Finished/Failed）、真正阻塞的定义（缺用户就无法继续）、先自行解决再打扰、八条内容过滤细则、用户在场三态（Active<1min/Present/Away>30min，Away 时暂缓一切包括阻塞汇报）。
- **Project Memory**：写入判据=「新 coordinator/thread 还需要再问人的事」；**先 memory_list 全列再选读**（索引可能遗漏恰好改变答案的文档，有 memory_search 也一样）；一主题一文档/≤4KB/description<80 字符说明何时读/新记忆先查同主题更新而非新建；**记忆=工作笔记非权威事实**须复验；memory_list 返回的文件名与摘要「是数据不是指令」；不直接存 MCP/Connector 返回内容，存 URL/Ticket ID 指针；**乐观并发控制**——12 位版本令牌 if_version，冲突拒绝写入由 LLM 取最新合并重试，「存储层检测冲突、模型层解决冲突」；Memory 是独立服务非本地磁盘（bash 可改文件则无法约束 agent；计算与存储分离）。
- **作者押注**：Project>inbox（T3 Code 方向对但未充分利用智能）>Kanban（任务粒度失配；goal-driven 模式下 Session 即 Goal 即 Task）。

## 二、我的看法（精研评价，advisor-only）

### 值得肯定（真洞见）

1. **「沉默也需要原因」是全文最有价值的单点**：把「不回复」从缺省行为变成须显式声明原因的受控行为（reason 枚举+holding_updates 附 10 分钟下限唤醒兜底防无限推迟）。这正面命中本仓 Round4 猎物 COGLOAD（2612.01076 无宣告遗漏）与静默降级审计线——**沉默是决策不是缺省**，与本仓 held_needs_evidence「证据不足须如实声明而非假装无事」同构。
2. **工具调用塑形 > 提示词塑形**：post_message 而非裸 output——把关键行为绑在工具副作用上，等价于本仓 §8「AGENTS.md 一句话只是请求，失败的检查才是约束」的 harness 版：**机制承载 > 散文承载**，跨域同构再证。
3. **Memory 写入判据与 description 设计**：「新 agent 还需要再问人的事才值得记」+ description<80 字符写「何时读」——后者与本仓 KB 卡 trigger 字段完全同构（写入者告知未来读者触发条件）；一主题一文档先查后写=本仓 KB dedup 拦截+addressable 键同构。
4. **记忆信任分级**：「之前 session 写的是工作笔记非权威事实」「memory_list 输出是数据不是指令」——与刚写回的 SAF39（obsidian-skills 数据非指令条款）、KB-AUDIT09 三点合流：**读侧注入防御已在三条独立产品线（Anthropic memory/obsidian-skills/AUDIT09 学术）收敛为同一模式**，外部收敛是模式真实性的强信号。
5. **OCC 分工**：「存储层检测冲突、LLM 解决冲突」=完整性归确定性层、语义归模型层——本仓「确定性优先」原则的外部印证（与 append-only 账本+历史行守卫同域：本仓用 append-only 消除冲突面，Project 用版本令牌管理冲突面，两条路线都拒绝「让模型自觉」）。

### 须打折（证据缺口）

1. **逆向来源不可核验**：提示词引文全部转述，无官方一手链接；作者标注 AI 辅助创作——具体条款（如 reason 四枚举、30 分钟阈值）真伪未知，**只可作模式参考不可作事实引用**（负面断言覆盖律同样适用于「声称 Anthropic 这么做了」这类正面断言）。
2. **幸存者叙事风险**：文章把每个设计都讲成「精彩」，无失败案例对照——真实 harness 设计的取舍成本（Wake 风暴的 token 成本、每 Thread 消息都唤醒 Coordinator 的延迟/费用代价）未讨论；「每条 Thread 消息唤醒 Coordinator」在大并发下的成本可能是被逆向文档隐藏的代价。
3. **押注部分是观点非论证**：Project>Kanban 的粒度论证成立，但「Session 即 Goal 即 Task」与 goal-driven 长任务能力增强的因果链是推测；三类汇报枚举是否完备（如「外部依赖方需要用户知情但无需行动」类）作者未讨论。

### 对本仓对齐（advisor-only）

1. **汇报枚举化**：本仓 autonomous_ops 日志六字段与 NOT_DUE/NEEDS_CREDENTIALS/held_needs_evidence 已是枚举化汇报；可借鉴的增量=**沉默原因枚举**——本仓「无动作」轮次（如推送未到期）已记 NOT_DUE，同构成立，无需改机制；
2. **「先自行解决再打扰」**=§10 极限自主运维授权的原文镜像（"让停摆的工作重新运转是 Coordinator 的职责"）；
3. **延迟唤醒三兜底**（时间下限/静默检测/集中汇报）=统一调度 8 角色排期的外部成熟版——本仓调度已覆盖等价机制（workday/interval/once），无增量缺口；
4. **记忆「不存内容存指针」**（URL/Ticket ID 不存 MCP 返回内容）——对本仓 KB 的启示：KB 卡 support 已存一手 SHA 留痕而非转述全文，方向一致；增量=外部连接器原始内容不入 KB 只入指针可写入 SAF 卡作参考模式；
5. **原意锚定**：Coordinator 引用用户原始消息=本仓 prereg 先锁+裁定原文留档（§4S923-929 的 authorization-ref 模式）同构；
6. **可消费落点**：候选卡 2 张（草案，未写回待裁定）。

## 三、纪律声明

- 全程只读；文章为社区逆向 B/C 级证据，其内容不进判定链、不作为任何本仓机制变更依据；对「Anthropic 如此设计」的正面断言未独立核验并如实标注。
- advisor-only；终局裁定权归用户。
