# LoopTitan 一手精研与借鉴报告

- 日期：2026-12-05
- 论文：arXiv:2611.34821《LoopTitan: What Does Parameter Revisit Buy a Mixture-of-Experts?》
- 作者：Zichen Tian, Yudong Lu, Xuansheng Wu, Na Zou, Xia Hu, Guanchu Wang, Qianru Sun
- 机构：上海人工智能实验室、新加坡管理大学（SMU）
- 版本：v1，2026-11-25 18:04:31 UTC，2935 KB，45 页，Phase 1 technical report
- 分类：cs.LG；DOI 10.48550/arXiv.2611.34821

## 一、一手取证（S1）

| 来源 | 类型 | 取证方式 | SHA/规模 |
|---|---|---|---|
| arXiv:2611.34821 PDF | S1 一手全文 | curl 下载 + pdftotext 2811 行逐段精读 | sha256 `b9f1bf20fd78caf9…`（1,386,370 B） |
| arXiv abs 页 | S1 一手摘要 | WebFetch 逐字摘要（含作者/日期/评论/提交历史） | — |
| datamllab.github.io/LoopTitan | S1 一手项目主页 | WebFetch 全文 | — |
| github.com/datamllab/LoopTitan main | S1 一手仓库 | codeload 整包下载，482 文件 | sha256 `664a647359ebe85c…`（6,031,643 B） |

**二手处理**：huggingface.co/papers/2611.34821 抓取失败（fetch failed），未采信。所有机制与数字一律以 arXiv 一手 PDF 与一手仓库为准。网文/转述仅作定位，不作证据源。

## 二、论文核心命题（一手逐字锚点）

论文问的是一个被长期混淆的问题：**"what does parameter revisit itself buy?"**

1. **参数重访本身几乎无贡献**（摘要 §3）：
   > "parameter revisit itself buys almost nothing."
   > "At matched budgets, we decompose the state-of-the-art looped recipe, with revisit last. A non-revisit control retains all the gain. Most comes from network shape, and the rest from residual scale."

2. **residual scale 不是 loop 专属、而是优化器设置**（§4 Proposition 1）：
   > "Residual scaling is an optimizer setting... For a > 0, training with either tuple below gives the same network function after every update: (a; W₀, ηₜ, λ) ⟺ (1; aW₀, aηₜ, λ/a)."
   > "This helps under AdamW's uneven layer step sizes, but disappears under Muon, which keeps them nearly equal."

3. **加算力时 revisit 的价值与边界**（摘要 §5）：
   > "One extra visit gains more than doubling the experts. Yet without revisit, a deeper standard MoE at equal parameters and compute obtains 90.2% of that gain under Muon."

4. **结论**：收益来自 network shape / optimizer / added compute，标准 MoE 都能采纳；提出 LoopTitan-Base（Muon 下无需 revisit 或 residual scale 即匹配最强 looped recipe），开源 17 个预训练模型。

## 三、方法学纪律（本仓可借鉴的真空缺）

本仓不做 MoE 训练，故不映射任何模型数字到判定。借的是三条**可代码化的研究纪律**：

| 纪律 | 一手依据 | 本仓落点 |
|---|---|---|
| **独立代码对账** | "30 of 30 values within tolerance: checked against independent code"；"matches the official Transformers Qwen3-MoE in forward pass, gradients, optimizer steps and cache"；"Largest logit difference at every depth… Same argmax token" | `independent_reference_parity`（IRP） |
| **三维预算带 fail-closed** | "stored parameters, compute and inference cache each within 5%"；"Match first, then compare"；"A loop added without matching leaves the band"；one-change chain "each step matched on all three budgets" | `equal_budget_band`（EBB） |
| **机制增量隔离** | "apply the recipe… in five steps, with revisit last"；"non-revisit control matches… but uses independent parameters"；"revisit itself contributes almost nothing"；"reported gains still confound parameter revisit with other design choices" | `mechanism_increment_isolation`（MII） |

另有两条记录纪律（predictions pre-registered before runs、failed predictions/runs 保留；checker 用 run 自身 record 而非 agent 报告；四 gate 归 researchers）——已由本仓 `prereg_integrity` 与 `agent_report_diff_guard` 覆盖，不重建。

## 四、严格去重（全仓 grep，命中不重建）

| 候选方向 | 去重结论 | 相邻探针与边界 |
|---|---|---|
| 增益三分拆解 | 已覆盖 | `gain_attribution_probe`（过拟合/测试算力/残差三分 + G 上界非证据 + 显著性门）为本仓已有的拆解口径；MII 判的是单机制 net-effect 的 matched-control 隔离，互补不同层 |
| 受控比较声明 | 部分覆盖 | `improver_gain_controlled_honesty` + `test_shared_start_controlled` 判 RSI 四受控声明诚实性；EBB 取其中本仓确无的"三维物理预算带 fail-closed 数值纪律"，不重复通用受控声明 |
| 声明超范围外推 | 已覆盖 | `claim_rigor_probe.check_scope_extrapolation` 已判；论文"residual scale 的 gain 在 Muon 下消失不能跨 optimizer 外推"同型，不重建 |
| 预注册完整性 | 已覆盖 | `prereg_integrity` 判锁与源文件一致，不重建 |
| 本地取证三锁 | 已覆盖 | `evidence_chain` 判 SHA 三锁完整/require_intact，非"逐值对账容差"，IRP 不同层 |
| 二手转述保真 | 已覆盖 | `secondary_source_probe` 判夸大/漏限定，非"实现-参考等价性" |
| 跨 judge 复现 | 已覆盖 | `cross_provider_replication_probe` 判换 judge 排名复现，非代码级逐值对齐 |
| 零贡献消融 | 零命中 | 全仓仅 `selfmod_poison_probe` 一处命中且语境无关；MII 为真空缺 |

## 五、代码化产物（三个只读探针）

严格沿用本仓模式：受控枚举 + 真 bool，字面串/整数伪装→`INVALID_INPUT`；中文锚点集中 `_A`；短路返回；六字段边界固定；flag 带 `SCORED` 不自封 GREEN；不注册 `_LAZY`、用 `live_shots()` 不定义 `live_regression`。

| 探针 | 判据（论文锚点） | selfcheck | live |
|---|---|---|---|
| `independent_reference_parity.py`（IRP） | 独立代码对账 + 逐值容差内 + forward/grad/optimizer/cache 全维 + checkpoint 转换 argmax 一致 | 18/18 | GREEN |
| `equal_budget_band.py`（EBB） | unique_params/FLOPs/KV cache 三维各自在容差带内 + 加机制后重匹配 + 离带仍比较 fail-closed | 17/17 | GREEN |
| `mechanism_increment_isolation.py`（MII） | matched control 只差目标机制 + 目标放最后/捆绑因子分离 + 控制组保留增益⇒零贡献不得误归因 | 16/16 | GREEN |

六字段固定声明（三探针一致）：
```python
{"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
 "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
```

## 六、验证

- 新增测试 `tests/test_looptitan_20261205.py` 39 项（含 parametrize 展开），覆盖三类反向注入、字面串/整数守卫、边界锁定、不注册 `_LAZY`、无 `live_regression`、盲区/自检/冻结锚点/prereg 回读。
- 全量 pytest：新增后 collected 由 6660 → 6699（+39），最终稳定态 EXIT=0、0 failed。
- manifest verify OK；prereg 完整性 89/89/0；盲区 98/98/98；自检 100/6、边界违例 0；`_LAZY`=279 且三新模块未注册；账本前 2400 行冻结哈希 `b7a34ffd…` 未变。

## 七、边界与纪律声明

- 只借方法学纪律，不映射论文任何模型数字（30/30、90.2%、1.3B、±5% 等）到本仓判定；数字仅作证据引述，不作能力真值承诺（KB-META01）。
- 论文自述为 Phase 1 technical report，后续 phase 未发布；本文结论限于 MoE 架构/优化器域，跨到本仓 Agent 方法论只取结构性纪律。
- 未改权威口径/门禁/判定，未自封 L5、未解锁 GATED、未开 WMA；生产级复审未重跑，不宣布生产放行。
- 本轮未授权推送，且本地 `/workspace` 非 git 仓库（`.git` 未挂载），未推送 GitHub。终局裁定权在用户。
