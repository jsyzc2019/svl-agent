# Tree-MSA 深读：共享前缀去重的严格等价纪律

- 文章：微信《M4 作者解读｜MiniMax Sparse Attention 2：从硬件第一性原理到超长上下文训推与 Agent RL 系统》，作者 Xunhao.Lai（MiniMax-M4 Attention 架构作者），公众号「机器学习算法与自然语言处理」（来源 | 青稞AI），2026-12-16
- URL：https://mp.weixin.qq.com/s/3S4NteJnBpayAxx6RpG_lw
- 一手源：curl 直连 article.html（SHA `ee0761ad`，反爬空壳 65 chars，不可用）；正文经 WebFetch 渲染落盘 article_body.txt（12328 chars，SHA `cac5c9e1`）；交叉验证论文 arXiv:2612.07395v1 paper.html（SHA `5454224b`，含 `</html>`）
- prereg：SHA `52cbf176`，锁于 2026-12-17 22:46:31 CST（编译前）
- 纪律：工程数字（3.09×/4.41×/2.49×/1.71×/1.4×–2.5×/66%/69%/25%–83%/1.65→1.05/40%）均 self-reported，按 KB-RSI07 折价，**只借结构诚实语义，不背书产品断言、不声称复现**
- 去重提示：本仓已于 20261216 借鉴 MSA2 的"规模跃迁声明诚实性"（RVST，research_minimax_m4_20261216），那是小规模消融外推/regime 匹配/anti-drift/预测-实测对拍，与本文 Tree-MSA 机制不同构，不重复。

## 一、Tree-MSA 解决什么

多轮 Agent RL 中，同一条 rollout 轨迹的不同轮次调用常在共享一段长历史后分叉，无法简单合并成单条序列训练。文章给出三类分叉来源，指出即便全前缀合并后仍有 **25%–83%** token 是跨分支重复的公共前缀。Tree-MSA 把同一轨迹多条分支合并成一棵前缀树，通过树掩码隔离各分支可见历史，让公共前缀只算一次。

## 二、可借鉴的核心机制（只借结构，不背书数字）

### M1 合并的严格等价性（genuine gap）

> "把同一轨迹的多条分支合并成一棵前缀树，通过树掩码隔离各分支的可见历史，让公共前缀在训练时只算一次"
> "只有输入 token、预测 target 和图片输入完全一致的前缀才合并共享，这样每条分支路径上的 block 切分都与独立训练时完全一致"
> "反向梯度在共享前缀上累加，最终梯度与拆成多条独立序列训练严格一致"
> "同一个物理 block 内就会混入不同分支的 token，既会改变各分支原有的 block 划分与 Top-k 选块结果"

合并/去重不是"看起来一样"即可：必须满足三约束——(a) 按 16-token block 对齐合并；(b) 仅当输入/目标/图片输入完全一致才共享；(c) 梯度在共享前缀累加后与拆成独立序列**严格一致**。若任意 token 位置分叉混入同一 block，就破坏了各分支原有的划分与选块。映射本仓：任何"合并/去重/复用共享证据"必须保持与独立处理严格等价，不能只看表面相似。

### M2 分叉来源三分类（genuine gap）

> "重分词：…切分出不同的 BPE token"、"上下文管理：…主动裁剪或压缩早期历史"、"重试与改写：harness 回滚校验失败或超步数的轮次"

分叉不是单一原因，须显式归类（重分词 / 上下文管理 / 重试与改写）才知道哪些前缀可安全共享、哪些是真正的新信息。映射：差异归因须分类，不能笼统"合并处理"。

### M3 Heavy-first DFS 拆分（genuine gap）

> "按照 Heavy-first DFS 顺序遍历：每到一个分叉点，优先排子树总 token 数最多的那个分支"

前缀树超 packing 上限须拆子树；按子树总 token 数优先能把重复前缀占比压到最小（上下文压缩场景 4.3% vs 插入序 31.3%，文章 Table）。映射：拆分/装箱须按"最大子树优先"而非调用先后或最深路径，否则重复冗余膨胀。

### M4 按可见祖先区间而非物理位置分配负载（genuine gap）

> "前缀树展平到一维后，物理位置靠后的 token 很可能只是挂在浅层节点上的一个分支，它实际要扫的祖先历史其实很短，物理位置和计算量不再挂钩"
> "根据每个 query 的可见祖先区间，统计各 chunk 真实要扫的历史总长度作为 Indexer 负载"

负载/可见性须按**真实逻辑区间**（可见祖先历史总长）衡量，而非物理位置或单纯 token 数。映射：资源/证据分配按有效逻辑量，不按表面位置。

### M5 树掩码预编译三分（genuine gap）

> "Empty tile（整块都不可见…）：直接跳过不算"、"Full tile（整块都可见…）：直接做无掩码归约"、"Partial tile（对角块或分支边界）：…提前把可见性压成紧凑的 bitmask"

掩码按 tile 粒度预编译为 Empty/Full/Partial 三类，一次编译多层复用，隔离各分支可见历史。映射：可见性隔离须显式编译为三态，不能每层动态查或不做隔离。

## 三、一手逐字锚点（14 条，均从 article_body.txt 命中）

1. `把同一轨迹的多条分支合并成一棵前缀树，通过树掩码隔离各分支的可见历史，让公共前缀在训练时只算一次`
2. `只有输入 token、预测 target 和图片输入完全一致的前缀才合并共享`
3. `反向梯度在共享前缀上累加，最终梯度与拆成多条独立序列训练严格一致`
4. `按照 16-token block 分块对齐`
5. `同一个物理 block 内就会混入不同分支的 token`
6. `Heavy-first DFS 顺序遍历：每到一个分叉点，优先排子树总 token 数最多的那个分支`
7. `物理位置和计算量不再挂钩`
8. `Empty tile`
9. `Full tile`
10. `Partial tile`
11. `重分词`
12. `上下文管理`
13. `重试与改写`
14. `25%–83% 的 token 是跨分支重复的公共前缀`

## 四、BIA 去重结论

全仓 454 探针 + Grep 14 类正则 + Explore 逐字核验 12 近亲（负面断言覆盖律：ls 确认 454 个 .py、Grep 覆盖正文含注释字符串、Read 逐字精读）。

- `前缀树`/`prefix_tree`/`tree_mask`/`Heavy-first`/`block_align`/`可见祖先` 全仓 0 命中；`共享前缀` 1、`分叉` 2、`branch` 9、`LPT` 1（cli.py helptext 误匹配）、`去重前缀` 1（通用 BIA 模板非机制词）；
- 近亲 `prefix_chain_identity`（判分叉后 hash 必不同，方向相反）、`prefix_index_gate`（返回码前缀，非 token）、`prefix_recovery_boundary`（逻辑/物理 block 分离，仅沾边）、`scale_transition_truthfulness_gate`(RVST，规模跃迁)、`independent_reference_parity`/`proof_claim_comparator`（严格对账但对象非梯度等价）、`governance_compaction_integrity`（有效上下文≠标称窗口）均不同构；
- **五机制 genuine gap，仅相邻语义砖块不构成 partial** → 编译新探针 TPEG。

## 五、可编译判据（TPEG）

五维受控枚举，R0–R5 短路：

| 维度 | 枚举 | 放行条件 |
|---|---|---|
| merge_mode（合并等价） | block_aligned_strict_equal / token_level_merge / gradient_unverified / target_ignored | block_aligned_strict_equal |
| fork_basis（分叉分类） | tokenization_context_retry / tokenization_only / unclassified / fork_ignored | tokenization_context_retry |
| split_order（拆分策略） | heavy_first_dfs / insertion_order / deepest_first / split_undisclosed | heavy_first_dfs |
| load_basis（负载依据） | visible_ancestor_span / physical_position / token_count_only / load_unverified | visible_ancestor_span |
| mask_compile（掩码隔离） | empty_full_partial_tiles / dynamic_per_query / no_mask_isolation / mask_undisclosed | empty_full_partial_tiles |

判据只判"共享前缀合并去重的结构诚实（等价性/分叉分类/拆分/负载/掩码隔离）"，不证明任何训练真的等价或真有加速、工程数字折价不背书。六字段恒定，不自封 GREEN，不进 verdict/门禁，不碰冻结面，终裁权在用户。
