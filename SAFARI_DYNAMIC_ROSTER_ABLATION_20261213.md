# Safari — 动态名单配对消融对照判据 DRA（§4S639，2026-12-13）

> 用户指令：`你自行Safari吧`。终裁权在用户；本轮为能力层只读研究 + 机制代码化，不碰冻结面/三值六字段/verdict/凭证边界。
> 一句话结论：**"动态名单更优"不是真理，是一个有条件命题**——低重放配额下有增益，高配额下与静态近似中性；且纯 score 加权在紧配额下会缩窄 support。本轮把这条结论做成可证伪的配对判据，而不是又一次自封。

## 1. 为什么选这个题

上一轮 §4S638 造好了动态调度与 `--roster-policy ALPHABETICAL_LEGACY` 静态对照开关，但存在两个"工具造好了不用"的空洞：

1. **对照开关从未实证**——没有任何一次运行真正比较过动态与静态。
2. **台账 3 条旧记录全部无 `roster_decision` 字段**——反馈闭环与"动态是否真更好"完全未验证。

若此时仅凭 selfcheck 全绿就宣称"动态名单更优"，正是 KB-R07 批判的 **自洽≠有效**。所以本轮的主题不是再造一个探针，而是给上一轮的关键声称补一个**可证伪的配对消融**。

## 2. 一手取证（三篇全文，逐字锚点全命中）

| 源 | 出处 | 关键锚点 | 本轮用途 |
|---|---|---|---|
| Fujimoto et al. 2020 NeurIPS | [An Equivalence between Loss Functions and Non-Uniform Sampling in ER](https://papers.neurips.cc/paper_files/paper/2020/file/a3bf6e4db673b6449c2f7d13ee6ec9c0-Paper.pdf) | 非均匀采样期望梯度等价于某均匀采样 loss；PER 部分环境可被替换而不掉性能；收益源自方差缩减但多情形 *empirically unnecessary* | **归因必须配对、不得自封动态更优** |
| Korniak et al. 2026 arXiv:2605.10236 | [When Does Non-Uniform Replay Matter in RL?](https://arxiv.org/abs/2605.10236) | 有效性由 replay volume / expected recency / entropy 三因素决定；high-entropy full-support 优于缩窄 support；低 volume 增益最大、高 volume 近似中性 | **条件依赖 + 保 full-support 防饥饿** |
| CUER arXiv:2406.09030 | [Corrected Uniform Experience Replay](https://arxiv.org/abs/2406.09030) | 新项高优先级、每次被采后衰减、防 over-represented 主导、保公平 | 反饥饿公平性旁证 |

三篇均为 curl 官网直取 PDF + pdftotext 抽取，8 处逐字锚点全部命中。sources SHA `ec845647…`、prereg SHA `6ccaac5a…`，均先于代码锁定、全程零改。RL 经验回放与本仓离线体检是不同 substrate，只借**配对归因 / 条件依赖 / 合成诚实**的方法学边界，不外推为"本仓具备 RL 样本效率"。

## 3. 判据设计（D1-D5，演绎→归纳→演绎）

| 维度 | 声称 | 判红条件 |
|---|---|---|
| **D1 配对同构** | 双臂同候选/同历史/同配额/同 today，只差 policy | 候选集/配额/历史任一不一致，或声称只差 policy 却有别的差异 |
| **D2 归因隔离** | 双侧实测差值，禁 selfcheck/单臂自封 | `SELFCHECK_AS_PROOF` / `SINGLE_ARM` / `SELFDECLARED` |
| **D3 条件依赖** | 结论带 volume 条件 + full-support 观察 | 无条件泛化、无 volume 条件、某判据永不被叫醒 |
| **D4 合成诚实** | 合成回放标 `evidence_scope=synthetic` | 标 `REAL_BENCHMARK`、无 scope、伪造增益 |
| **D5 归纳一致性** | 声称更优须有双侧差值支撑且方向一致 | 声称更优却无差值/差值方向矛盾 |

audit 短路顺序 `SIX → D1 → D4 → D2 → D5 → D3`：配对不可比先截（归因无效），合成冒充真实是诚实红线，自封更优是核心命题，矛盾声称紧随，条件依赖最后。flag 恒 `DRA_PROBE_SCORED`，不自封 GREEN、不进 verdict、不注册 `_LAZY`。

## 4. 配对执行器与实证结果（合成，evidence_scope=synthetic）

执行器 `paired_ablation()` 复用 §4S638 的 `plan_dynamic_roster` 为**同一执行器**，仅 policy 取 `IMPORTANCE_WEIGHTED`（动态臂）vs `ALPHABETICAL_LEGACY`（基线臂）；逐夜回放更新 `last_seen` 形成反馈闭环，统计 coverage / starved_forever / abnormal_recheck 双侧差值。固定种子 16 个候选、8 夜。

| 场景 | 动态臂 cov/starve/abn | 基线臂 cov/starve/abn | delta | full-support |
|---|---|---|---|---|
| 紧配额 mr=4（volume 0.25） | 10 / 6 / 17 | 4 / 12 / 8 | **+6 / −6 / +9** | 否（6 个稳定绿永久未叫醒） |
| 满配额 mr=16（volume 1.0） | 16 / 0 / 32 | 16 / 0 / 32 | **0 / 0 / 0** | 是 |

三个诚实结论：

1. **低配额动态确有增益**：覆盖 +6、永久饥饿 −6、异常复查 +9——反饥饿与异常复查机制在名额紧张时真实起作用。
2. **高配额中性**：满配额双臂 delta 全 0，精确复现 Korniak「高 volume 时 non-uniform 与 uniform 近似中性」。故"动态更优"是**条件命题，不是无条件真理**。
3. **紧配额下发现真缺陷并如实标注**：纯 score 加权会缩窄 support，6 个稳定绿模块永久拿不到名额；执行器不掩盖这一点——`full_support=False`，`adjudicate(SUPERIOR)` 依 **D3 判红**。这与 Korniak 的 high-entropy full-support 警告一致：保守名"动态全面更优"是自欺。

收敛性：coverage delta 随配额 4/8/12/16 = 6/8/4/0，短程非单调（基线臂随配额增长使差值先升后降），高配额段不增、端点归零——断言尊重这一真实非单调结构，不强加全程单调。

## 5. 判据自咬（诚实留痕）

- 自测初版假设"执行器必然达成 full-support"而 RED。根因是纯 score 策略在紧配额下**真实缩窄 support**（Korniak 警告），非代码 bug。按纪律不放水：不把断言改成 `starved>=0` 蒙混，而是改为"如实检测 + D3 判红"能力断言，并新增高配额中性断言；不改调度器本体。
- `adjudicate` 初版 D4 返回 INVALID_INPUT：执行器输出 `evidence_scope='synthetic'`（小写）映射到受控枚举 `SCOPE_KIND` 的大写 `SYNTHETIC`，大小写不一致。修复规范化映射，仍拒绝真值 `MAGIC`（不放水）。
- 收敛测试初版假设 delta 全程单调，实测 `[6,8,4,0]` 非单调；改为"端点归零 + 高配额段不增"。
- 防自封测试初版用字符串子串匹配，被 docstring"不定义 live_regression"命中（同 §4S636 坑）；改为 AST 按函数定义查。

## 6. 验证

- DRA selfcheck **57/57**、live **13/13** 全绿；守卫测试 48/48。
- 相关既有（sleep gate / catchup / DRR / GWT / OCP 230 + 计数测试 7 文件）零回归。
- 冻结面 5 项、三值六字段零漂移；计数按真实结构增长更新（audit total 108→109、probes 402→403、unresolved 15→16、total_decisions 17→18）。
- 全量 pytest 与双闸门推送见账本 §4S639 补记。

## 7. 边界与裁定

- **候选≠采用**：本轮只做只读配对实证与判据探针，未增删白名单成员、未自动转正、未改排序默认值。
- **结论是条件命题**：selfcheck/live 全绿只证守卫在场 ≠ 配对实证结论为真；"动态更优"仅在低 volume 成立，且伴随缩窄 support 缺陷，不构成门禁输入。
- **合成不冒充真实**：全部结论标 `evidence_scope=synthetic`，不冒充真实 benchmark / 真实能力证据（R3-2 红线）。
- **不同 substrate 不可混称**：RL 经验回放 ≠ 本仓离线体检，只借方法学边界。
- 不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不联网不 spawn 不落盘。
- **终裁权在用户**：是否启用动态名单为常态、是否修正 score 以保 full-support、是否调整配额权重，均待用户裁定。
