# ATTUNER 深读与借鉴笔记（2026-12-16）

> 文献：ATTUNER: Recomputation-Free Agentic Context KV Reuse
> arXiv:2609.36722v2 [cs.CL]，v1 2026-09-29 / v2 2026-10-17
> 作者：Xinghao Chen*、Junnan Dong*（EIT-NLP Lab / HKPolyU / Tencent Youtu Lab）等 11 位
> 代码：https://github.com/EIT-NLP/Agentic-Context-KV-Reuse
> 一手源：arXiv HTML v2 全文（296KB，SHA `e599445c…`）+ PDF v2（37页，SHA `55702d4a…`），关键数字两源交叉核验一致；代码仓仅落 README（21KB）。
> 纪律：只借判据诚实语义，不背书任何系统分数；所有数字按 KB-RSI07 折价；终裁权在用户。

## 一、这篇论文解决什么

LLM agent 反复把 skills / documents / memory 加载进上下文。**Position-Independent Caching（PIC）** 把每个 artifact 在固定前缀下独立编码、缓存 KV，在任意位置复用，省去重复 prefill——但相对 full-context prefill 有质量损失。已有方法靠"恢复全局位置 ID"或"重算部分 token"修补。

ATTUNER 的核心反问：**损失到底来自哪里？** 是位置失配、存储值失真，还是 attention 读取方式？

## 二、关键诊断（本文最有借鉴价值）

### 1. 先拆分能力维度（§3.1）
借鉴 RAG 的区分，把 artifact 使用拆成：
- **artifact discovery**：从候选中找出相关 artifact；
- **evidence utilization**：读取并整合其中信息。

实验发现：随干扰项增加，PIC 比 Full 恶化更快；去掉无关候选后，单 artifact 任务损失很小、多 artifact 任务仍有大 gap。⇒ **不是"选错 artifact"能解释的，是"读取"出了问题。**

### 2. 排除性干预：位置对齐无效（§3.1）
PIC-Pos 让 artifact 在目标位置独立编码、保留独立缓存构造。结果只是 marginal 改变。
> "Position alignment restores positional coordinates but does not recover the conditioning on preceding artifacts that occurs during full prefill."
⇒ **排除"位置失配"假说**——补位置坐标没用，缺的是前置 artifact 的 condition。

### 3. 恢复性干预：attention routing oracle（§3.2）
保留 PIC 缓存值不变，只把 attention 权重换成 Full 参考：
`Π^Full = softmax(q^Full K^Fullᵀ/√d_k + M)`，`o^oracle = Π^Full V^hybrid`
- 缓存值余弦相似度已接近 Full（0.898 起始），但 attention 权重分配差异大（尤其后层）；
- 只换 routing、KV 不变：末 token 输出相似度 **0.898 → 0.984**；
- MuSiQue EM **34.84（PIC）→ 47.91（oracle）≈ Full 47.79**；BigCodeBench pass@1 **38.98 → 44.53 ≈ Full 43.63**。

> 摘要定论："the failure lies in the attention score computation" —— **根因在 attention 读侧，不在 KV 存储值**。

**这是一套"排除性干预 + 恢复性干预"双闭环**：先用一个干预证伪替代假说，再用另一个干预确认真根因所在侧。

## 三、ATTUNER 方法（§4）

既然根因在读侧，就**只改读侧、不重写被复用对象**：
- 在每个 Transformer 层的 query projection 加低秩更新：`q̃ = W^Q h + (α/r) B A h`；
- 只训 A、B，base model 全冻结；zero-init；只对 uncached token 启用 adapter；
- 蒸馏 Full 教师分布到 PIC student：`L(φ)=E[D_KL(sg[p_Full]‖p_PIC^{φ})]`，教师 stop-gradient；
- 训完把更新合并进 query projection，推理**不需要缓存重算、也不需要教师**；训练参数 **<0.05%**。

口号：**"Learn to read a frozen cache, without rewriting it."**

## 四、关键数字（折价引用）

| 项 | 数值 |
|---|---|
| Qwen3-4B / 8B in-domain 平均分提升 | +5.13 / +7.77（vs PIC） |
| 与 Full 差距缩小到 | 1.61 / 0.51 点 |
| OOD（TheoremQA/CHAMP）提升 | +3.02 / +3.51 |
| 训练数据量 | 12,000（MuSiQue 4k + PersonaMem 4k + 合成 skill 4k） |
| 加速 | 最高 3.73×；in-domain geo-mean 2.45×（8B） |
| 匹配对照（§5.3 Table 3b） | 同一 adapter：PIC +5.13 点 / Full 仅 +0.17 点 |
| 层窗口对比 | L16–33 F1 65.14 vs L18–35 63.34，作者判 **inconclusive**（paired bootstrap） |
| 训练数据规模（MuSiQue） | 1024 例 F1 48.70→56.40；8192 例→61.15≈Full 61.01 |

> 诚实亮点：作者公开 oracle 只作诊断上界、真实方法另报；公开 adapter 在 Full 上收益微小甚至部分任务下降；公开层窗口差异 inconclusive；公开 TTFT 排除模型加载/tokenization/离线缓存构建。

## 五、BIA 去重与编译决策（见 research_attuner_20261216/bia.json）

按负面断言覆盖律：Grep 全仓 `svagent/*.py` + 只读 Explore（约 60 探针，逐维 A–G）+ 7 个最贴近探针逐行一手核验。**这一次多数维度已覆盖，如实降级**：

| 维 | 结论 | 处理 |
|---|---|---|
| D1 排除-确认双干预定位根因 | genuine_gap（`failure_causal_identifiability` 只判两类失败二选一、`diagnose_intervene_probe` 只判失败成分→干预匹配+安慰剂） | **编译** |
| D2 干预侧须对应根因侧 | genuine_gap（NIA.parent_preservation 判非作用区保留、kv_compression_discipline 判 cache 只读，均不判侧位对应） | **编译** |
| D3 教师冻结 stop-grad | partial（SSF.check_teacher_frozen 已覆盖主轴） | 并入 D2 frozen，不单列 |
| D4 oracle 上界当真 | fully_covered（上一轮 NIA 的 `oracle_as_live` 直接覆盖） | 不重造 |
| D5 匹配对照特异性 | fully_covered（mechanism_increment_isolation / diagnose_intervene placebo） | 不重造 |
| D6 inconclusive 诚实 | fully_covered（judgment_robustness / evaluation_rigor / gain_attribution） | 不重造 |
| D7 效率口径 | partial（efficiency_penalty_ordering / infra_eval_rigor） | 不纳入本次 |

**编译**：`svagent/root_locus_intervention_gate.py`（RLI），四维
`exclusion_intervention × confirmation_intervention × locus_correspondence × frozen_reuse`；
R0 类型伪装→`RLI.INVALID_INPUT`、R1–R4 逐条短路、六字段固定、`RLI_ROOT_LOCUS_SCORED` 不自封 GREEN、live_checks 不注册 _LAZY、无网络/spawn/文件 IO。

## 六、验证

- 探针自检 14/14 全绿；守卫测试 **18/18 全绿**。
- prereg `17ffbaf1` / gate `f167b170`、锚点 16/16（13 raw + 3 normalized）、AST 自审、类型伪装、短路顺序、dataclass frozen 均通过。
- 三自咬：prereg 锁于编译前；锚点 miss 改确切弯引号文本不放水（A1/A5）；已覆盖维度（D4/D5/D6）如实降级不硬编译。

## 七、纪律声明

RLI 只判"根因定位/干预侧对应声明"的结构诚实，不证明任何方法真定位因果或真最小干预；不判本仓、不进 verdict/门禁、不碰冻结五件套、不翻三值六字段、不自封 L3/L5；终裁权在用户。
