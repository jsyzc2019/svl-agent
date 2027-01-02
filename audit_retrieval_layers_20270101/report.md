# §4S921 Retrieval Layers（arXiv:2612.44477 + rohunagrawal/retrieval-layers）精研消融报告

- 日期：2027-01-01；分析前锁 prereg sha8 `43903e25`；取证 manifest sha8 `1b221214`（192 文件 1,094,112 字节 + 论文 PDF 550KB sha8 `4a2352b0`）
- 对象：Columbia/IBM/NYU 团队论文《Retrieval Layers: Fast End-to-End Retrieval with Sparse Attention》+ 全量开源仓（24,886 行 Python；训练 JAX / 推理 PyTorch+vLLM 插件双实现）

## 一、论文主张与一手核验

核心主张：把 RAG 的「检索-拼进上下文-prefill」替换为**插入 LLM 内部的单层稀疏交叉注意力**，直接 attend 到离线预计算的 KV bank（token 级 key/value，CAGRA 图索引做近似 top-64），文档编码器与 LLM **端到端联合训练**。全部数字均从 PDF 表格与正文一手核验：

| 声称 | 一手核验结果 |
|---|---|
| 多跳 QA 平均 70.49% vs SFT+RL RAG@20 63.41%，TTFT 低 3.29x | 表 4 平均节一致（70.49±0.89 vs 63.41±1.16；17.51ms vs 57.61ms） |
| RULER NIAH 到 32M tokens | §4.3：exact 95.83% / CAGRA 92.71%，两块 H100 |
| ReLay Harness vs Claude Code compaction | 图 7：per-turn NLL 0.664 vs 0.711；记忆更新 5.6 vs 13.1 min（<一半） |
| 消融全程三训练种子 | 附录 F 全部表格带 ±样本标准差（10 组消融） |
| BEAM 1M 超 MSA 11.43pp 且延迟低 34% | §4.3 一致；256K→1M 时 Qwen3.5-4B 掉 39.05pp vs ReLay 仅掉 5.71pp |

## 二、五大机制发现

1. **梯度可达性是检索质量的根因变量**。RAG 的 top-k 是离散选择，生成损失无法穿过被拼进上下文的 passage 文本反传给检索器——RA-DIT 只能两阶段间接适配，Search-R1 只能学 query。ReLay 把检索做成注意力：top-k 仍离散，但梯度经注意力权重与被选中的 KV 条目直抵编码器。RL 消融：端到端比冻结编码器高 13.11pp 平滑奖励，正类注意力质量高 6.59%。**判据：检索系统与其消费者是否共享同一优化信号。**
2. **document-access loss：代理指标的权重治理**。用 InfoNCE 式损失监督「正类文档注意力质量」；全程必需（去掉后 positive mass<0.001、掉 7.2pp），但 λ=1.0 时正类质量升至 0.315 而**准确率反降至 16.9%**——代理指标推到极致伤害最终目标，须控制在权重而非任其成为目标。与稀疏读取的证据稀释机制互证：dense 读取比 top-64 低 3.4pp（小权重干扰累积成可观质量）。
3. **KV-bank 检索式记忆 vs 摘要压缩式记忆的首个受控对比（对本仓最相关）**。ReLay Harness 把完成的上下文窗口原样编码进 KV bank（不压缩、不摘要），与「Claude Code compaction prompt 摘要压缩」在 BEAM 1M 真实对话上对比：teacher-forced per-turn NLL 0.664 vs 0.711，且更新记忆耗时减半（5.6 vs 13.1 min）。摘要是有损压缩——信息一旦被摘要就不可回溯；检索式保留原 token、按需读取。**这正是本仓 SESSION_HANDOFF 流水账「越滚越弱」问题的同型外部证据：压缩式 handoff 有损，权威态须现场核验（status.py）而非读摘要——本仓已用「路标 vs 真相源」架构独立得出同型结论，ReLay 提供了量化对照（0.664 vs 0.711）。**
4. **消融纪律的教科书样本**。10 组消融（位置 11 层/冻结组合/损失权重 5 档/阶段消融/单多层/token vs chunk）全部三训练种子±样本标准差；且诚实呈现噪声边缘结论（layer 34 21.1±1.6 vs layer 35 18.7±1.8 尚稳，但 33 层 18.9±1.0 与 30 层 18.5±1.3 之间差异在噪声内仍排序表述）。多条消融推翻直觉：多层检索不增反降（34/35 双层 19.0 vs 单层 21.1）、chunk 级读 1024 值不如 token 级读 64 值。
5. **诚实边界**：①SFT 后 ReLay 平均 44.70 仍显著落后 RAG@20 的 57.55，靠 RL 翻盘——论文如实画出训练曲线（图 5 左）；②「Pareto-dominates」是**平均口径**：HotpotQA 单项 RAG@20 82.55 > ReLay 78.26，优势主要来自 2Wiki（82.16 vs 65.10）与 MuSiQue（51.04 vs 42.19）；③TODO.md release checklist 第 3/4 条计划**删除 tests/ 与 baselines/ 目录**——发布整洁与可复现性的显式张力，且与「checkpoints and datasets 全公开」的复现主张并存；④judge 用 Claude Sonnet 5.5 + SimpleQA 评分 prompt，固定格式重试，但无 judge 校准报告（判据三件套之 grader 自审缺位）。

## 三、BIA 三分

- **fully_covered 4**：负面结果如实呈现（SFT 落后段公开）≈本仓诚实边界纪律；无 checkpoint 的 CPU 守卫测试（tests/README「run without a checkpoint or API keys」）≈§8 检查左移阶梯；消融前置固定口径≈prereg 纪律；附录超参完备≈可复现性。
- **partial 3**：P1 梯度可达性判据（本仓对「优化信号与消费端脱节」有认知——KB-AUDIT08 train-serving 口径——但无「让梯度穿过离散选择」的机制类比）；P2 代理指标权重治理（本仓 ASC-02 有「启发式标注代理指标」但无权重消融证据）；P3 无重型依赖守卫（本仓部分检查依赖 pytest 全量 16 分钟）。
- **structural_gap 3**：G1 检索式记忆 vs 压缩式记忆的量化对比（本仓 handoff 架构已独立同型但无量化对照）；G2 三种子±std 消融方差纪律（本仓差分多为单跑）；G3 发布 checklist 移除可复现工件的显式张力记录（本仓工件永久保留、无此张力，作对照学习）。

## 四、KB 写回（5 卡，KB-EXT-RL01..05）

| 卡 | 主题 | 档位 |
|---|---|---|
| RL01 | 梯度可达性判据：检索器须与消费者共享优化信号（表 1 六维对照 + RL 13.11pp） | partial→机制卡 |
| RL02 | 代理指标权重治理：access-loss λ=1.0 反例（mass↑答案↓）+证据稀释 | partial→机制卡 |
| RL03 | 检索式记忆 vs 压缩式记忆量化对比（NLL 0.664/0.711 + 5.6/13.1min） | structural_gap |
| RL04 | 消融方差纪律：三种子±std 为消融结论可采信的下限 | structural_gap |
| RL05 | 优势声明须附聚合口径与单项反例 + 发布 checklist 移除可复现工件张力 | structural_gap |

查重：评测（KB-EXT-EVAL01..04 为第三方判据审计，不同型）、压缩（KB-OIJ-02 记忆闭环不变量，非 KV 检索型）、检索（KB-AUDIT09 注入污染，不同面）、种子（无同型）。五卡均无既有同型机制。

## 五、判定边界

三值 GAP_INCONCLUSIVE / l3=false / absolute=false 未触碰；六字段恒定；冻结面零接触。本报告与 KB 卡均为 advisor-only。
