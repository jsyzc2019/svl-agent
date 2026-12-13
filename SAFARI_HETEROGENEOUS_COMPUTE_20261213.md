# Safari 报告：异构计算判据 HC 落地（§4S636）

> 2026-12-13 · 用户裁定「请按本仓工程规范推进设计稿落地」——把 `DESIGN_HETEROGENEOUS_COMPUTE_GATE_20261213.md` 设计稿走完整 Safari 流程，编译为可执行、可证伪的只读候选探针。
> 性质：机制代码化（判据层），非训练异构 Transformer；本仓是判据库、内核不联网不 spawn，无训练 substrate。

---

## 0. 一句话结论

设计稿 §9 三项待裁定，用户以「按本仓工程规范推进设计稿落地」整体授权，按设计稿默认推进：**探针命名 `HC` / 文件 `heterogeneous_compute_gate.py`、d1-d3 baseline 档判 RED（非 INVALID）**。已走完整一轮 Safari：一手取证 → 先锁 prereg → 五维判据代码化 → 77 项守卫测试 → 证据链 → 账本 §4S636 → 全量 pytest → 双闸门推送 + 回源。

---

## 1. 一手取证与锁定

| 源 | 内容 | 字节 |
|---|---|---|
| `S_user_prompt` | 用户逐字「请按本仓工程规范推进设计稿落地」 | 45 |
| `S_deepblue_survey` | 深蓝学院《2026 年 Transformer 已经被魔改成什么样了？》全文 WebFetch（DeepSeek/DeltaNet/Engram/TIDE/线性注意力四主线） | 19088 |
| `S_aitech_ewc_pascanu` | AI科技评论《解决AI的灾难性遗忘…NeurIPS 2026》(吴思梦)全文 WebFetch（EWC/Pascanu 信用分配猜想） | 16961 |
| `S_design_doc` | 本仓设计稿（演绎→归纳→再演绎架构蓝图） | 10883 |
| `S_thinking_report` | 上一轮方向思考报告（思想底稿） | 11754 |

- `sources SHA = 1c49ea1f…`、`prereg SHA = acafbb9c…`，**均先于代码锁定、全程零改**。
- 诚实标注：综述论文由中国二手编译转述，**未逐篇回源 arXiv**，仅作维度方向指引，不作实证断言。

---

## 2. 把「分分合合」编码成判据（演绎→归纳→演绎）

用户上一轮点出「分分合合符合演绎→归纳→演绎」，设计稿已把它从比喻落成代码架构，本轮原样编译：

| 研究环节 | 代码落点 | 本设计 |
|---|---|---|
| **演绎**（一般→特殊） | `check_d1_route` … `check_d4_credit` | Pascanu 一般假说 → 四个可检验维度 |
| **归纳**（特殊→一般） | `check_d5_consistency` | 四维交叉校验是否自洽（「合」） |
| **再演绎**（一般→特殊） | `audit()` 短路首红 + `live()` 逐机制画像 | 首红即最根本缺陷；套回本仓机制 |

**d5 是灵魂**：单维度全绿、组合起来可自相矛盾（声称外置记忆却仍靠梯度写权重=摆设）。没有 d5，四个维度就是四个僵尸判据。

---

## 3. 五维判据（机制代码化）

| 维度 | 受控分类 | 关键守卫 |
|---|---|---|
| D1 路由 | FULL_SOFTMAX / SPARSE_RETRIEVAL / LINEAR_STATE / GATED_RW | baseline 判 RED 非 INVALID；稀疏须 indexer、线性态须容量上界、门控须解耦双门 |
| D2 记忆 | WEIGHT_ONLY / EXTERNAL_INDEXED / TIERED / IDENTITY_ANCHORED | 外置须可寻址、分层须≥2 档、身份须逐层注入 |
| D3 深度 | FIXED / CONVERGENCE_STOP / DIFFICULTY_GATED / RECURRENT_STEP | 收敛须 delta_stop、难度须信号、递归须复用本层 |
| D4 信用 | GRADIENT_TUG / REG_ANCHOR / ADDRESS_WRITE / GATED_UPDATE | **核心**：梯度拔河=Pascanu 笨拙；寻址写须非梯度通道 |
| D5 一致性 | （交叉校验） | tiered+梯度写→摆设；门控路由无门控信用→无解耦；收敛无停止信号→脱节 |

**反伪装**：三态证据判定 `_tri`（真 bool 的 True/False，其余整数 `1` 冒充、字面串、缺失一律 `HC.INVALID_INPUT`）；六字段真 bool 逐字段校验；越界枚举一律 INVALID；`audit()` 短路取首红 d4→d5→d3→d2→d1、不加权、flag `HC_PROBE_SCORED` 不自封 GREEN。

---

## 4. BIA 对照（比对-融优-聚优-消融）

| 设计稿维度 | 本仓已有承接 | 处置 |
|---|---|---|
| d4 显式信用 | `gain_attribution_probe` / `error_first_attribution` / `component_attribution` | **借用不重造**：本仓已判「归因诚实度」，HC 只判「是否体现显式非梯度信用」的原则边界，不同 substrate |
| d4 门控更新 | `online_repair_honesty` | 借语义，不重造 |
| d2 分层记忆 | `sleep_consolidation_gate` / `consolidation_promotion_gate` | 借巩固本体，d2 只判「是否声明可寻址分层」 |
| d3 自适应深度 | `goal_verifier_loop` | 借按验证迭代，d3 只判深度分类 |
| **五维判据本身** | 全仓无受控分类判据 | **真增量，代码化**（这是本轮新牙） |

---

## 5. 验证结果

| 项 | 结果 |
|---|---|
| 探针 selfcheck | **51/51** `HC_SELFCHECK_GREEN` |
| 探针 live | **15/15** `HC_LIVE_GREEN`（first_red=NONE，awake_parts=4 反僵尸通过） |
| 守卫测试 | **77/77** passed（含 5 seed 稳定、整数/字面串伪装、d5 矛盾、优先级短路、反僵尸、冻结面、三值） |
| 相关既有零回归 | **164** passed（gain_attribution/online_repair/sleep_consolidation/goal_verifier/evidence_chain/h01 计数维护） |
| 冻结面 | 5 项零漂移（kernel `b030e858` / constitution `fe56291b` / authoritative `5f7a2584` / result `0f3ccb13` / 账本前 2400 行 `b7a34ffd`） |
| 三值六字段 | 未动（verdict GAP_INCONCLUSIVE / l3=false / absolute=false；六字段恒定） |

**判据自咬留痕**：首轮 selfcheck 14 RED，根因 `_bool(x)` 只验类型致 `False`（有 bool 类型但值假）被误当成有证据；改用三态 `_tri` 严格区分「证据为假=RED」与「整数 1/字面串冒充=INVALID」——**改判据实现精度，不放水、不改阈值**。

---

## 6. 「成果用在本仓」三层落地（诚实边界）

| 层 | 能否 | 做法 |
|---|---|---|
| 判据层 | ✅ | 五维判据化，夜间巩固轨道自动 AST 扫描 + 真跑，进 AWAKE/NO_CONTRACT 分级 |
| 自画像层 | ✅ | `live()` 把本仓 4 个既有机制映射到 d1-d4，产出诚实画像（awake_parts=4） |
| 对照层 | ✅ | 与 `gain_attribution_probe` 等形成「原则↔实例」对表 |
| 训练层 | ❌ | 范畴外：本仓判据库、内核不联网不 spawn，无训练 substrate |

**关键诚实声明**：本仓做的是「判据层的信用分配诚实度」，与神经网络梯度信用是**不同 substrate**。HC 判的是「机制是否体现显式信用/记忆分层/自适应深度的原则」，不是「能否替代梯度下降」，**不可混称、不可外推为「本仓实现异构 Transformer」**。

---

## 7. 边界与裁定

- 候选≠采用；不进判定门禁、不注册 `_LAZY`、不自封 L3/L5；内核不联网不 spawn 不读 key。
- 综述论文未逐篇回源 arXiv，仅作方向指引。
- 终裁权在用户：探针是否转为常态判据、是否纳入夜间分级白名单，均待后续裁定。
