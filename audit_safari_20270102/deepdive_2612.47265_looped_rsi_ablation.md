# 单篇精研消融：Looped-RSI（arXiv:2612.47265v1）| 2027-01-02 15:35 | 一手 HTML 全文 WebFetch

- **取证**：摘要页 + arxiv.org/html/2612.47265v1 全文（36 页，KAUST & Schmidhuber 组，2026-12-29 v1）；提取存根 tool-results/call_22e138babaa945beae68d27d（97.6KB）。
- **定位**：Looped-RSI = 分支式 RSI（HyperAgent 同款搜索）+ 周期性种群级两阶段巩固（task consolidation 跨节点合并碎片进展 + improver consolidation 节点内按后代质量单独巩固 improver）。与 §4S923 提及的「Looped-RSI 9.9×」同源，本轮增量=消融与机制细节一手精研。

## 一、主消融（§4.2 Table 1，BabyAI，共享同一 15 节点全零首代种群）

| 变体 | 45 expansions 内 best score |
|---|---|
| Restart from best existing node, no consolidation（回到最优节点继续分支） | **0%** |
| Consolidate, append synthesized state to existing tree（只合成、不继承为起点） | **80%** |
| Full Looped-RSI（合成 + 合成态作为后续搜索继承起点） | **100%** |

- 消融结论：增益来自两个可分离组件——①把碎片化进展**联合可实现化**（synthesis，0%→80%）；②让后续自改进**直接在巩固态上构建**（inheritance，80%→100%）。回到最优节点（不巩固）则什么也拿不回，因为最优节点=0 分。
- 注：首代种群 15 节点全部 0 奖励（BabyAI 极端碎片化案例）；在线运行中首个 task consolidation 仅 4%，接受的是 improver consolidation，其紧随的 generation 16 产出 80% agent。

## 二、巩固稳健性消融（Appendix A.1，冻结同一 15 节点全零种群重复 10 次 task consolidation）

- 10 次独立巩固得分：0.00, 0.04, 0.04, 0.76, 0.76, 0.80, 0.80, 0.80, 0.80, 0.80 —— **7/10 ≥76%、5/10 =80%**。
- 失败 3 次的机制（A.4）：失败巩固把「最强节点」Node 4（有合法动作词表但对环境状态盲，178/200 步是 go forward）整体当作真相源，连同其缺陷一起继承，丢弃了 Node 12（能读 observation 但动作词表非法）的观测处理逻辑。**成功/失败的分离变量=是否纳入 observation-processing 块**：纳入者全部 76-80%，未纳入者 ≤4%。
- 关键洞见（A.2/A.3）：标量奖励给两种质变互补的 agent 同一个 0——个体节点奖励回答「这组机制组合起来跑得怎样」，不回答「种群中哪些机制组合起来有用」。成功的巩固不是选择而是**补全**（Node 4 词表 + Node 12 观测管线 + 从种群失败证据合成的同义词翻译层 → 76-80% agent，80% agent 五任务族 4/5 满分、putnext 0 分）。

## 三、improver consolidation 消融证据（从同一 task agent 起点的五探针对照，Appendix B / C.5）

- 验收协议 C.5：候选与现任 improver 各从**同一 task agent** 跑 5 次探针（offspring validity V̂₅ 与 offspring quality Q̂₅ 双非降才接受）；事后可撤销（下一轮 patch 率 <60% 或连续两轮无子代改 improver 即回滚）。
- BabyAI Round 1（全零轮，子代分数不可分辨，按「做了什么/产几个孩子」裁决）：**Imperator 2（读 evaluation 结果回灌自己指令）采纳——五探针孩子均分 0.68 vs 种子 improver 0.04**；Imrover 6（域特定格式dictate）与 8（限制只改 task_agent.py，"narrows"）被拒。唯一的差异就是 improver 能否看到它要改的 agent 的真实表现。
- BabyAI Round 2（有分数可比较）：**域泛化巩固——保留「读评估报告喂失败给子代」机制、剥掉全部 benchmark 专名（路径/字段/指令三替换），五探针 5/5 有效、孩子均分 0.88 vs 现任 2/5 有效、0.28**。去域化没有代价反而更可靠——该 improver 即后来跨环境迁移的主角，内含零个 BabyAI 专名。
- Qwen-Crafter Round 2/3：**六次 task consolidation 全部拒绝**（候选与现任在重放评估上行为相同即拒，C.4 行为指纹检查），巩固只通过 improver 起作用——直接归因证据：同一 task agent 下，巩固后 improver 孩子 **6.4 vs 2.7（Round 2）、5.5 vs 0.9（Round 3）**。Round 2 从两个弱版本各取一段（读报告程序 + 历史错误警告清单）再自加一条——不是复制孩子代码，是把孩子的结果变成指令。
- 机器改进度量（主文 Fig 3）：首个巩固后 Looped-RSI ~60% expansion 产出有分子代，HyperAgent 至 60 expansion <20%、尾段才到 ~30%。

## 四、预算消融/成本核算（C.2 Table 10）

- BabyAI：Looped-RSI 45 expansions + 3 巩固 ≈ 25.8K LLM 调用 / 51.4 评估归一算力 vs HyperAgent 55 expansions ≈ 25.5K / 51.0 —— **同预算下对比**。
- 巩固开销结构：synthesis 本身仅 211 调用（~0.8%）；**验收评估 1477 + improver 探针 845 + 探针孩子评估 3462**——开销主导项是「实证检验巩固是否真的更好」，不是「提出巩固」的 LLM 调用。
- Crafter 评估归一算力：86.8 vs 88.0；Gemini API 现金：Crafter $536 vs $611、MiniHack $580.5 vs $793（更省且更高分）。

## 五、主结果与泛化（上下文）

- Gemini（Crafter/MiniHack 首代种群也全零）：巩固立即产出 45.0%/29.2%，持续自改进至 49.1%/41.7% vs HyperAgent 9.8%/4.2% —— **5.0× / 9.9×**；MiniHack 100 expansion 中 HyperAgent 仅 1 次 non-zero。
- 独立终评（Table 2）：BabyAI fresh 98% vs 82%、held-out OOD split 96% vs 80%、Crafter fresh 9.32% vs 6.59%——优势非评估内自持。
- 跨环境迁移 improver（Table 3，BabyAI 训练的 improver → BabaIsAI/Crafter，迁移期无种群巩固）：**47.5%/19.09% vs 2.5%/0.0%**；首代即分离（迁移 improver 第一代就产出正分 agent，HyperAgent 零）——优势在生成机制本身而非源域 task agent。HyperAgent 0% 是行为性失败（子代跑得通但找不到合法动作接口），非评估故障。
- 域外：Paper Review 0.90 vs 0.84（共享前 15 代全零，gen 29 达成）。
- 诚实边界：巩固器本身是固定 domain-general 组件、未递归学习（递归学习的是 improver）；Crafter 训练的 improver 出现 within-domain 特化（Noop×3），作者主动披露并与跨域迁移实验切割；每轮 5 探针不足以揭示慢退化（故配可撤销机制）；10 次重复巩固是冻结种群上的事后分析、非在线轨迹的一部分。

## 六、对本仓对齐（advisor-only）

1. **主消融的「合成→继承」分解 = 本仓 KB 消费根治（§13）的机制镜像**：dormant 条目=碎片化进展存在但未被联合表达；只写回（存入 KB）不等于继承（进入后续搜索起点）。「Consolidate, append to tree」=KB 存在；「inherit as starting point」=KB 被消费。80%→100% 的增量正是 §4S923 SAF12「库增长须配路由」的量化版。
2. **A.1 三次失败巩固的教训 = 负面断言覆盖律与最强节点陷阱**：失败巩固把唯一「有合法动作」的节点当全局真相源、连缺陷一起继承。本仓裁决引用「表现最好的一条先例」时须拆机制而非整包继承——个体节点分数回答不了「哪些机制组合有用」。
3. **行为指纹检查（C.4：固定 LM 响应重放≥10 条交换，行为相同即拒）**=本仓 shift-left 红绿见证的同构：「修了但行为不变」的提案不应消耗完整评估预算。
4. **improver 用「后代质量」而非「自身任务分」评估 = §4S909 三连 Δ≤0 与 HGM metaproductivity 的同域**：本仓工具/流程的验收也应看「它产出的工单/检查/修复的下游表现」，不是它自己跑得多好；探针+可撤销（patch 率衰减回滚）是「不自动采纳+可撤回」的外部成熟实现。
5. **0.8% synthesis vs 92% 验收开销**：巩固的价值不在「提出合并」而在「实证检验合并」——本仓任何聚合类机制（KB 蒸馏/工单合并）的预算应预留给验证侧。
6. RSD/MinRSI/RSIBench 等 Round4 猎物已证 RSI 信号非单调、held-out 反噬；Looped-RSI 的 held-out OOD 96% vs 80% 与跨域迁移 19.09% vs 0% 是少数**在 held-out 与跨域两个方向同时通过**的 RSI 证据——其代价结构（同预算对照+五探针验收+可撤销）值得工单化借鉴。

