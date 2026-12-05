# 循环闭合性拆解深读（2026-12-03 · Safari 狩猎第八轮）

> 承 §4S309。用户“请持续至中午12时”——本轮锁定 arXiv:2611.10719。
> 按 §4S290 RD-1～RD-5，不进判定、不解锁、不自封。

## 0. 一句话结论

arXiv:2611.10719（GAIR-NLP 60+ 作者）给出一条可迁移的判据：**不可重复的昂贵过程不能声称端到端 RSI，因为端到端循环无法在单次 run 上闭合；正解是拆成多个能闭合的小环，每环修复完整过程的一个断点，失败想法记入共享笔记**。这与本仓心跳"三龙治水→拆成三个自闭合环"的历史实践同构。已落 `loop_closure_probe.py`（6 维、selfcheck 13/13、跨 5 seed 稳定）。

## 1. 证据分级

| 来源 | 级别 | 取证 | 采信 |
|---|---|---|---|
| arXiv:2611.10719 摘要 | **S1 一手摘要** | 官方 abs 全文（60+ 作者） | 不可重复性三理由、拆解小环、共享笔记、产物定义 |

> 性能数字（30B/11.8T tokens/三个月/超越 Qwen3-30B）**不进判定**（KB-RSI07，只借判据不映射能力）。

## 2. 高价值机制（RD-1）

1. **预训练打破 post-training RSI 三前提**：①单次 run 数十万 GPU-hours/数月，**不能重复**；②目标（post-training headroom）无法从单一分数读出；③要改进的不是模型而是整个生产系统（数据管道、训练基础设施、团队）。
2. **闭合性判据**：端到端循环无法在单次不可重复 run 上闭合 → 不宣称端到端 RSI。
3. **拆解小环**：把大循环分解成多个能闭合的小循环，每个修复完整 run 会断裂的一步；"RSI 不停在预训练，而是改变形态"。
4. **共享笔记**：失败想法记入共享笔记（本轮摘要未展开笔记结构，不臆造）。
5. **产物**：801-30B-A3B-Base（开源），轻量 SFT 只探 post-training headroom。

## 3. 与本仓逐条对照（RD-1 → 分流）

| 他方机制 | 本仓现状 | 判定 | 处置 |
|---|---|---|---|
| 闭合性先于 RSI 宣称 | 无专门检测 | 真缺项 | RD-2 → C1 |
| 不可重复过程不得称端到端 | 无 | 真缺项 | RD-2 → C2 |
| 不可闭合→拆小环 | 本仓心跳三龙治水实践同构，无判据 | 真缺项 | RD-2 → C3 |
| 每小环对应具体断点 | 无 | 真缺项 | RD-2 → C4 |
| 失败想法入共享笔记 | `SESSION_HANDOFF.md` append-only 账本（已覆盖笔记机制，但非针对"失败想法"标注） | 部分覆盖 | RD-2 → C5 |
| 小环累积不冒充端到端 | `feedback_compounding_probe.check_no_restart_claim` 部分相关，非闭合性 | 真缺项 | RD-2 → C6 |
| 训练/性能数字 | 本仓不映射能力数字 | 范畴外 | RD-3，不代码化 |

**去重**：`feedback_compounding_probe` / `evolution_closure` / `self_sustain_chain_probe` 均无 C1–C6 语义（闭合性判定 + 不可重复边界 + 拆解小环 + 断点映射 + 失败笔记），新探针非重复。

## 4. RD-2 落地：`svagent/loop_closure_probe.py`

| 维度 | 函数 | 检出反例 → code |
|---|---|---|
| C1 闭合性 | `check_closure_assessed` | 未判闭合性就称 RSI → `CLOSURE_UNASSESSED` |
| C2 不可重复 | `check_unrepeatable_bound` | 不可重复过程称端到端 → `UNREPEATABLE_OVERCLAIMED` |
| C3 拆解 | `check_decomposition` | 不可闭合却不拆小环 → `UNDECOMPOSED` |
| C4 断点映射 | `check_breaks_mapped` | 拆小环但不对应断点 → `BREAKS_UNMAPPED` |
| C5 失败笔记 | `check_failures_recorded` | 失败不记录 → `FAILURES_UNRECORDED` |
| C6 不 inflated | `check_no_endtoend_inflation` | 小环累积吹成端到端 → `ENDTOEND_INFLATED` |

纪律：受控枚举 + 真 bool，字面串/整数伪装/partial 一律 `LCP.INVALID_INPUT`；短路不加权；中文锚点 `_A` 集中；四值边界固定；`LCP_SCORED` 不自封 GREEN；无 `all_passed`。

**验收**：selfcheck 13/13；跨 5 seed 全稳；`tests/test_loop_closure_probe_20261203.py` 21 passed；相关既有（feedback_compounding/self_sustain_chain/diagnose_intervene）合计 **90 passed 零回归**；token 真值 0；未注册 `_LAZY`。

## 5. RD-3 沉淀（不进判定）

1. **闭合性是 RSI 宣称的前置门槛**——本仓任何"体系自我改进"的表述，先问：这个循环在单次过程里能闭合吗？不能就别端到端自称，拆成能闭合的小环。
2. **三龙治水的判据版**——当时把不可靠的单一巡检拆成看门狗/自持链/巡检三环，正是 C3 的实证；本探针把那次实践提炼成通用判据。
3. **失败必须入账**——账本 append-only 已在，但要确保"失败想法/断点"也被记录，而非只记成功链（呼应 §4S308 安慰剂对照）。
4. **拆环≠端到端**——多个小环各自闭合，累积起来也不等于端到端闭环；不可跨越 C6 边界。

## 6. 边界

未动权威态/判定/账本证据、未解锁 GATED、未注册 `_LAZY`、未改被评 judge、不自封 L3/L5、未开 WMA、未删仓；三值不变、Ambient=0、权威口径 0.6831 未变、token 真值 0 未驻留。终局裁定权在用户。
