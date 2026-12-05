# Hyperagents 与 L5 红线边界深读（2026-12-03 · Safari 狩猎第十轮）

> 承 §4S311。用户“请持续至中午12时”——本轮锁定 arXiv:2603.19461。
> 本轮结论：零缺项、不落探针（同 Exo/RSI 轮），但收获一个**边界确认**——hyperagents 的核心机制恰是本仓 L5 红线所拒绝的。

## 0. 一句话结论

arXiv:2603.19461（Hyperagents，Oxford/Stanford 等，Meta/FAIR）把 task agent（执行任务）与 meta agent（修改自己和 task agent）合成单一可编辑程序，**meta-level modification procedure 本身也可编辑**（metacognitive self-modification）——即"不只是解决得更好，而是改进'如何产生改进'的机制"。这正是 §4S309 论文里 L5 "Improving the Search Procedure"的实例化，也是本仓"不自封 L5"红线明确拒绝的能力。本仓已有 `rsi_claim_audit_honesty.product_process_conflation` 拦截"把产品变好当改进过程变强"的层级混淆，`autopoiesis` 早已识别 L2 元层。故零缺项。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2603.19461 v2 摘要 | **S1 一手摘要** | 官方 abs 全文（8 作者含 Foerster/Clune/Devlin） | 机制定义、DGM 对齐假设、meta 改进跨域迁移 |

> 性能数字与 GitHub 仓库存在性（facebookresearch/Hyperagents）不进判定，只记机制。

## 2. 高价值机制（RD-1）

1. **固定元机制的限制**：既有自改进依赖 fixed, handcrafted meta-level mechanisms，"fundamentally limiting how fast such systems can improve"。
2. **DGM 的对齐假设局限**：DGM 中 evaluation 与 self-modification 都是 coding 任务，coding 增益能转成自改进增益；此对齐在非 coding 域**不成立**。
3. **hyperagent 定义**：task agent + meta agent 合成 single editable program，**meta-level modification procedure itself editable** → metacognitive self-modification。
4. **跨域迁移与累积**：meta 层改进（persistent memory、performance tracking）跨域迁移、跨 run 累积——"continually improve their search for how to improve"。

## 3. 与本仓逐条对照（RD-1 → 分流）

| 他方机制 | 本仓现状 | 判定 |
|---|---|---|
| meta-level 过程可编辑（L5） | 本仓红线：不改搜索/判定程序本身，只往判据库填内容；宪法条款变更上收用户 | **红线拒绝，非缺项** |
| 区分 task-level vs meta-level 改进 | `rsi_claim_audit_honesty.product_process_conflation` 拦截"产品变好当过程变强" | **已覆盖** |
| 识别"改进改进的方法"层 | `autopoiesis.py` L2 元层"哪些归纳策略被接受→调策略权重→改进改进的方法" | **已覆盖** |
| 固定元机制限制速度 | 本仓纪律冻结元层（不自封 L5），代价是速度换可控——已知取舍 | 范畴内，取舍记录 |
| domain alignment 假设（DGM coding） | 本仓判据可迁移多域，但非"自改进能力跨域迁移"宣称 | 范畴外，RD-3 |
| meta 改进跨 run 累积 | `feedback_compounding_probe` 管 verified 改进入下一轮 baseline | 部分同构，已覆盖 |

## 4. 为什么不落探针（RD-2 反向纪律）

hyperagents 的核心能力（metacognitive self-modification）恰是本仓红线拒绝的；而"区分层级"的审计需求已被 `rsi_claim_audit_honesty.product_process_conflation` 覆盖。若造 `meta_editable_probe` 只会：①与既有 product/process 分离探针重叠；②暗示本仓"应该"做 L5，与纪律冲突。故判定零缺项，只做边界确认。

## 5. RD-3 沉淀：边界确认

1. **本仓与 hyperagents 是方向性分歧，不是能力差距**——hyperagents 追求"改进如何改进"（开放式自加速），本仓主动冻结元层（不自封 L5）换取可控与可审计。前者快而不可控，后者慢而诚实。
2. **product/process 分离是这条分歧的守门员**——本仓任何"体系变强了"的表述，先过 `product_process_conflation`：是产品（判据库内容）变好，还是改进过程（元机制）变强？后者需上收用户裁定。
3. **DGM 对齐假设的警示**——"在某域表现好"不等于"自改进能力好"；本仓不宣称跨域自改进迁移，避免了这一陷阱。

## 6. 边界

本轮未新增代码/探针/测试，未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
