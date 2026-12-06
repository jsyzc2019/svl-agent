# vLLM prefix cache 精研借鉴——链式身份、恢复边界与混合协调（2026-12-06）

## 0. 证据分级与边界（先声明）

| 来源 | 抓取方式 | 级别 | 说明 |
|---|---|---|---|
| `zhuanlan.zhihu.com/p/2101623881182212520` | WebFetch 全文成功 | **一手** | 标题/作者/日期/九节正文逐字锚点已留痕；无自报性能数字 |

**性质与折扣**：
- 文章是推理引擎实现技术笔记，作者 junjun（rainjoeno1），编辑于 2026-11-05。
- 作者自述「手写之后 gpt6 检查润色」系 **self-reported 写作流程，非技术机制**，按 KB-RSI07 折扣，不采信不建设探针。
- 全文**无任何性能数字**（无命中率、延迟、吞吐自报），无需数字折扣。
- 本仓**不安装、不执行 vLLM/PagedAttention**，探针只判「声明自洽性」，不承诺真有推理引擎、KV cache 或显存在跑（存在≠有效性 KB-META01/KB-RSI07）。

## 1. 一句话骨架

> prefix cache 的本质是前缀相同时复用已算好的 KV cache；vLLM 用 PagedAttention 把 KV 按 block 管理，命中以 block 为粒度判断。文章用三个问题串起全流程：**怎么判 block 命中、命中后怎么用、怎么防请求未算完 cache 就被回收**，再逐层展开 full attention / SWA / linear attention / 混合 attention 的不同命中边界。

## 2. 九个机制的逐字锚点与判据

### 2.1 链式 hash 保证前缀身份（锚点1）
> 「为了保证 hash 相同的 block，其前缀也相同，每个 block 都会使用链式 hash」
> `H_i = Hash(H_{i-1}, tuple(tokens_i), extra_i)`

- `H_{i-1}` 父 hash 是关键：第二块一旦分叉，第三块即使 token 相同，也因父 hash 不同而得到不同 hash。
- 首块用初始化父 hash `H_start`——**不要误解成普通输入 token，不要假定跨进程必然相同**。
- `extra_i` 是影响缓存身份的额外信息，如 **LoRA、多模态内容标识**。
- 判据：命中同一个块的身份才意味着命中同一条前缀链（不考虑碰撞、其他计算条件一致前提下）。

### 2.2 三层职责分离（锚点2）
> 「BlockPool 管公共物理资源；请求侧的 manager 管『这个请求用了哪些块』；block table 把请求的逻辑位置映射到物理 block」

- KVCacheBlock 是**元数据**（block_id/block_hash/ref_cnt/空闲链表指针），不是一大段 KV tensor。
- 「空闲」= 当前无引用，**不等于没有有效内容**。
- 多种 attention 共存时按缓存布局划分 KV cache group，查找除内容 hash 外也要区分 group，不能混用布局不同的缓存。

### 2.3 命中查询与正式占用分离（锚点3）
> 「停止查找，不是因为 hash 链证明了『后面的 hash 一定不存在』……只是 full attention 的这条常见恢复路径需要从开头连续可用的前缀，中间缺了一块，就不能把后面的块直接算成连续命中」

- full attention 从第 0 块顺序查，连续命中前 3 块、第 4 块未命中 → 可复用前缀就是前 3 块。
- 命中查询结果（命中块 + 覆盖 token 数）**还不是**最终给 GPU 的 block table。
- `touch`：正式采用命中块时，`ref_cnt==0` 先从空闲队列移走，再 `+1`。**不能让刚命中的、原本空闲的块被自己后续分配选作牺牲块**。

### 2.4 free ≠ evict（锚点4）
> 「ref_cnt = 0 也不等于缓存马上失效……free 是请求不再占用这块空间；evict 是旧缓存内容不再作为可命中条目保留。二者不是同一个时刻」

- 零引用块若没被新分配覆盖，旧内容与 hash 索引仍保留，下个请求仍可能命中；真正重新分配时旧索引才移除。
- Prefix cache 利用零引用块的剩余生命周期，但不会为保住所有历史缓存无限占显存。

### 2.5 命中后零拷贝 / block table 共享（锚点5）
> 「PagedAttention 已经把逻辑 token 位置和物理缓存位置分开了……通过 block table 去读」

- 不需要把 KV 拷出来拼成连续大 tensor；请求拿物理块编号，attention 经 block table 读。
- 两个请求的 block table 可引用**同一物理前缀块**（如 A=[7,2,11]、B=[7,2,5]），分叉尾部各算各的。

### 2.6 SWA 命中边界（锚点6）
> 「SWA 则可以只查询到某个恢复点之前、足以覆盖窗口的连续后缀……从较后的候选位置向前扫描寻找足够长的连续命中段……只找到两个不连续的块，不能恢复一个完整的窗口」

- full attention 从头查整个前缀；SWA 只恢复最后窗口 KV，从后向前找恢复点更高效。
- 「连续」是硬要求：两个不连续块不能恢复完整窗口。
- EAGLE 类投机解码还需恢复 hidden states：「如果命中的刚好是末尾，某些实现会为此额外回退或重算一个 block」。

### 2.7 linear attention 状态快照（锚点7，仅文档沉淀）
> 历史压缩成递推状态 `S_t = Update(S_{t-1}, x_t)`，状态大小不随上下文线性增长；「命中 S128 后可以从 129 继续」——状态快照相当于一张可恢复存档。

- 本仓 `no_replay_recovery` / `memory_snapshot_integrity` / `evolvable_keyframe` 已覆盖「快照续跑」声明层，**仅文档沉淀不单建探针**。

### 2.8 混合 attention 共同恢复点（锚点8）
> 「假设 full attention 可以恢复到 384，SWA 最远到 512，某个状态型模块只保存了到 256 的快照。第一眼看，取三者最小值 256 就可以了。但问题是，SWA 在 512 可恢复，不代表在 256 所需的那段历史窗口也仍然存在。」

- coordinator 须把各组约束放到一起定**共同恢复点**，缩短候选前缀后**重新检查**各组是否满足，最终可能回退到 128。

### 2.9 能力边界诚实（锚点9，已覆盖不重建）
- 作者多次主动划界：「很容易说过头的地方」「不要把它误解成」「不宜假定」「具体算法随版本和管理器类型变化，但目标是同一个」。
- 本仓 `claim_rigor_probe`（SCOPE_EXTRAPOLATED）/ `claim_wording_ladder` / `capability_release_gate` / `compat_scope_honesty` 已完整覆盖，**不重建探针**。

## 3. 严格去重划界

Explore agent very thorough 全仓调研，10 锚点判定：

| 锚点 | 判定 | 处置 |
|---|---|---|
| 1 链式 hash | 部分重叠核心真空缺（RET 三段指纹相等无父hash分叉、MSI 对象不同、CPS 方向相反） | **PCI 新建** |
| 2 三层分离 | 真空缺（hardware_compat_layering 是 core/BSP 虚表无三分离） | PRB 并入 |
| 3 查找≠占用 | 真空缺（speculative_execution_gate 是 overlay 预执行确认门） | PRB 并入 |
| 4 free≠evict | 真空缺（governance_compaction G4 语义相反对象） | PRB 并入 |
| 5 零拷贝 block table | 真空缺但范畴边界（unified_mem_fallback 明确零拷贝不在范围） | PRB 并入（声明自洽） |
| 6 SWA 窗口 | 真空缺（全仓滑动窗口/从后向前恢复点零命中） | PRB 并入 |
| 7 linear 快照 | 部分重叠截断面不同（NRR/MSI/EKF 已覆盖续跑声明层） | 文档沉淀不单建 |
| 8 混合协调 | 真空缺（responsibility_diffusion 是多 agent 安全规格非注意力恢复） | **MARC 新建** |
| 9 能力边界诚实 | 已完整覆盖 | 不重建 |
| 10 gpt6 润色 | 非机制 self-reported | 不采信 |

**关键去重说明**：全仓 `automaster`/`ewokos`/`minimax` 等近期探针与此无同名同构；`SESSION_HANDOFF` 唯一 vLLM 命中是 §4S382 贪心评估噪声论文，属另一对象。本文从未精研过，是真新对象。

## 4. 三个只读探针落点

| 探针 | 判据 | selfcheck | live |
|---|---|---|---|
| `prefix_chain_identity.py`（PCI，sha8 `6895118b`） | H_i 父hash+token+extra 多因子 / 分叉必异 / H_start 非普通token不假定跨进程 / extra 含 LoRA 多模态 | 22/22 | GREEN |
| `prefix_recovery_boundary.py`（PRB，sha8 `694c7ae2`） | 三层分离 / 停止查找因连续前缀非后续hash不存在 / 查找≠占用(touch) / free≠evict / 零拷贝block table / SWA窗口 / 投机hidden states回退 | 32/32 | GREEN |
| `mixed_attention_recovery_coordinator.py`（MARC，sha8 `c6bf9f59`） | 不取各组上限min即当共同点 / 综合 full·SWA·linear 约束 / 缩短候选后复查 / 不虚报恢复点 | 25/25 | GREEN |

三探针均受控枚举 + 真 bool、字面串/整数伪装 `INVALID_INPUT`、中文锚点集中、`blocked_at` 短路、六字段固定、flag 不自封 GREEN、不注册 `_LAZY`、用 `live_shots()`。中途 selfcheck 若干期望写反（把参与该 check 的审计模式 `touch`/`min_upper`/`no_recheck`/`virtual_report` 误当豁免模式），改用共同豁免模式 `flat`/`single` 后全绿——非探针设计问题，已如实留痕。

## 5. 可迁移借鉴（五条）

1. **链式身份判据**：任何「内容寻址」缓存的命中身份必须含父链 hash + 内容 token + 额外身份因子；分叉后即使内容相同身份也不同——可迁移到本仓「证据链/账本条目身份」的完整性判据设计词汇。
2. **查找≠占用、free≠evict**：把「查询命中」「正式占用」「可回收」「彻底失效」拆成四个时刻，禁止合并——对应本仓「判定三值」「不反复重评」「最终落盘为准」的时序纪律。
3. **连续前缀恢复纪律**：停止查找须说明是「恢复路径需要连续前缀」而非「后续必不存在」——对应本仓「证据不足 vs 证据否定」的区分，避免把「没找到」说成「不存在」。
4. **混合约束取交集而非取最小**：多子系统恢复点须综合各组约束、缩短后复查、可回退到共同点——对应本仓多门禁协调时「不能只看最宽松的那一档」。
5. **能力边界诚实**：作者主动划界不过度外推，正是本仓 claim rigor / scope honesty 纪律的工业级印证——继续坚持。

## 6. 诚实边界

- 只借结构纪律与判据词汇，**不承诺真有 vLLM/PagedAttention/推理引擎在跑**（存在≠有效性 KB-META01/KB-RSI07）。
- 不安装、不执行外部代码；全文无性能数字，作者写作流程 self-reported 不采信。
- 工程系统类比不证成 AI 设计（KB-STRUCT05）：prefix cache 的正确性判据是「设计审查词汇」，不是对本仓被评对象的判定。
- 未改权威口径/门禁/判定；四冻结锚点全等（`2cd9fdbe`/`46a99d2c`/`fadd8e7b`/`38de9b64`）；盲区 98/98/98、自检 100/6/0、`_LAZY` 279 均未变；不自封 L3/L5；token 敏感 0；生产级复审未重跑，不宣布生产放行。
- 推送留用户裁定。

## 7. 不变项与验收
- prereg 先锁后改：`prereg_vllm_prefix_cache_20261206.json`，SHA `2eefea68` 回读 OK。
- 测试 `tests/test_vllm_prefix_cache_20261206.py`（sha8 `8d140489`）45 项逐类反向注入全过；collected 7091→7136。
- 全量 pytest 100% 通过；冻结哈希前 2400 行 `b7a34ffd95bb` 不变；账本追加 §4S512。终局裁定权在用户。
