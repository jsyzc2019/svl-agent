# Safari 轮51 · AxiomOne 架构透镜 × ToolLLM 万级真实 API 工具掌握（原则05/07/08）

> 时间：2026-12-06（夜间 Safari 2h 轮51）。透镜：原则 05（混合计算）+ 07（可验证执行）+ 08（复杂问题求解）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。

## 0. 一手来源

| # | 来源 | 日期 | 要点 |
|---|---|---|---|
| TL | Qin/Liang/Ye et al.《ToolLLM: Facilitating Large Language Models to Master 16000+ Real-world APIs》(arXiv:2307.16789 v2) | 2023-07-31 / 2023-10-03 | 工具使用框架：数据构造+训练+评估；ToolBench 16464 API；DFSDT 决策树搜索 |

> 一手经 arXiv abs 核实。数字 self-reported 仅作背景。

## 1. ToolLLM 核心命题（逐条）

- **问题**：开源 LLM（LLaMA）工具使用能力远弱于闭源（ChatGPT），因指令微调聚焦基础语言任务忽略工具域。
- **框架三件套**：数据构造（ToolBench）+ 模型训练（ToolLLaMA）+ 评估（ToolEval）。
- **ToolBench 三阶段**：(i) API 收集——RapidAPI Hub 的 **16,464 个真实 RESTful API，49 类别**；(ii) 指令生成——ChatGPT 生成多样指令（单工具+多工具）；(iii) 解路径标注——ChatGPT 搜索有效 API 调用链。
- **DFSDT**：*"a novel depth-first search-based decision tree algorithm ... enables LLMs to evaluate multiple reasoning traces and expand the search space"*——深度优先搜索决策树，评估多条推理轨迹、扩展搜索空间（多路径探索）。
- **神经 API 检索器**：为每条指令推荐合适 API。
- **效果**：ToolLLaMA 执行复杂指令、泛化到未见 API，性能与 ChatGPT 相当；在 OOD 数据集 APIBench 上强零样本泛化。
- **边界**：v2；基于 ChatGPT 构造数据（自举依赖）；特定 API 集。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 05 混合计算 | 16,464 外部 API 外包给专用工具，LLM 做编排——单位算力产出最大化 | 强命中 |
| 07 可验证执行 | ToolEval 自动评估 + 搜索有效解路径（可执行的 API 链） | 命中 |
| 08 复杂问题求解 | 多工具组合解单工具不能解之题 | 命中 |

## 3. 本仓对照与 RD 判定

- **"DFSDT 多路径评估 vs 贪心"≡ 本轮 ToT/LATS + R48/R50**：DFS 决策树评估多条推理轨迹 ≡ 本仓"给对立面最佳论证、多候选、不早收敛"——**多源再次收敛到探索广度**。
- **"神经 API 检索器推荐合适工具"≡ 本轮 Dex MCPFS 工具发现 + information scent**：API 检索器决定"用哪个工具" ≡ §4S501 `information_scent_gate`（高信息气味指针、防过早放弃搜索）+ 本轮 Dex"工具即可执行脚本、具名参数/JSON"——**工具选择的检索质量决定执行质量**。
- **"ChatGPT 构造数据（自举）"≡ 本仓自举双刃警示**：ToolBench 用 ChatGPT 生成指令与解路径 ≡ R49 phi-1 合成数据、R46 Self-Refine 自反馈——**自举放大能力也放大偏差，须独立验证兜底**。
- **"ToolEval 自动评估"≡ 本仓验证独立**：自动评估器独立于生成模型 ≡ 本仓 evaluator_independence——**评估与生成分离是可信改进的前提**。
- **诚实边界（不可外推）**：16464 API/相当 ChatGPT 是 2023 特定 benchmark self-reported；本仓不调 LLM、不改权威态（token 真值 0）→ **范畴外，不代码化**。
- **新记录缺口**：「万级工具编排 + 决策树搜索 + 自动评估」由 R47 Toolformer + 本轮 Dex MCPFS + `permission_ladder_integrity`/R50 LATS 覆盖，ToolLLM 属规模化实证，**非真缺项、不新增探针**。
- 范畴外（不代码化）：16464/49 数字、RapidAPI、DFSDT 算法细节、ToolEval 实现。

## 4. 边界声明（固定六字段）

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。

全程：未装/执行外部代码、未改权威态、账本既有证据仅追加、未解锁 GATED、未注册 _LAZY、未改被评 judge、未自封 L3/L5、未开 WMA、未删仓；token 真值全 0 未外泄；遵用户"Safari 期间不推 GitHub"。终局裁定权在用户。
