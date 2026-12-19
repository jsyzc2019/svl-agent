# Ouroboros 资产生命周期纪律深读（arXiv:2612.08291v2）

> 2026-12-18 用户"去Safari一轮"自主检索。一手源 arxiv.org HTML 渲染逐字落盘，
> 只借结构纪律，不背书 AppWorld 86.1→90.7 / ScienceWorld 83.9→95.3 等实验数字（KB-RSI07 存在≠有效）。

## 1. 一手取证
- 论文：Yang Zhou, Chao Feng, Can Jin, Zihan Dong, Shiyu Zhao, Yuhan Xia, Joy Guo, Jing Zhu, Dimitris N. Metaxas, Shaoyang Li《When to Write, Revise, and Retire: Asset Lifecycle Management for LLM Agents》arXiv:2612.08291v2，2026-12-04 提交 / 12-14 修订，cs.AI。
- 落盘：`abs.html`(dc01177e) / `full.html`(326427ba) / `ABS_2612.08291.txt`(ea324894) / `METHOD_2612.08291.txt`(0d5e9347) / `FULL_TEXT.txt`(244cc8a3) / `sources.json`。
- prereg.json SHA `2163f660…` 锁于 21:02:36 CST，早于任何探针代码（20/20 锚点逐字命中）。

## 2. 核心机制（六维，逐字锚定）
| 维 | 论文锚点 | 纪律含义 |
|---|---|---|
| sole_writer | "the Manager is the only writer of the pool" / "Worker and Judge never modify the pool" | 单一写入者，执行/评估/写入三角色分离 |
| evidence_recorded | "Every change to the pool is recorded" / "together with its supporting evidence" / "so the course of evolution can be inspected" | 每次变更附证据，可审计 |
| revision_forms | "amended when its use exposes a problem, consolidated with similar assets, or narrowed to a smaller scope" / "harm-dominant assets are retired" | 修订四形式：改/合/缩/退，非只增 |
| contribution_label | "Judge records evidence on task outcomes and on the contribution of each delivered asset" | Judge 逐资产贡献标签，非只看总结果 |
| initial_assets_immutable | "writes, revises, and retires assets without modifying the ones the agent started with" | 不覆盖起始资产 |
| diminishing_gain | "estimates the remaining gain from further" / "the gain from further evolution diminishes" | 收益递减，估计剩余增益，不假设无限增益 |

## 3. 方法学纪律映射（本仓口径）
- **单一写入者 ↔ 冻结面/授权边界**：本仓 append-only 账本、manifest 单一构建器、token 仅内存——与"Manager 唯一改池"同构；本探针判外部资产池是否守此纪律，不改本仓任何写入路径。
- **证据链 ↔ 一手源/SHA 留痕/append-only**："每次变更带 supporting evidence、可 inspect"与本仓"一手取证 SHA 落盘→prereg 锁→只读探针→append-only 账本"同构。
- **retire/consolidate ↔ 只增不减缺陷**：LIFE_KERNEL.md F11 已点名本仓 KB/脚印只增不减是缺陷；Ouroboros 给出"维护池比只增长更小、更少冗余、完成更多任务"的对照。但本探针只判一个外部资产对象是否有 retire/narrow 维度，**不改本仓账本**（append-only 是红线）。
- **收益递减 ↔ 不自封 GREEN/L3**：论文"further evolution gain diminishes"与本仓"不自封等级、终裁权在用户"方向一致——都不假设无限进步。

## 4. 严格 BIA 去重
五组主题词（ouroboros / asset_lifecycle / scope_narrow / asset_retire / contribution_label）全仓零命中（排除历史流水账）。强近亲逐行核验：
- `ambient_authority_confinement_gate`（12-15 借鉴 2612.07857）：判 scope key 绑定/交集继承/filter-before-rank，非统一资产池生命周期。
- `memory_lifecycle_probe`：判记忆增改时效，非 write/revise/retire + 单一写入者 + 贡献标签。
- `append_only_integrity` / `gain_attribution_probe` / `generational_evidence_audit`：分别判账本完整、增益归因、代际证据，均非同构。
结论：genuine_gap，编译 ALD 候选探针。

## 5. 代码化落点
- `svagent/asset_lifecycle_discipline_gate.py`（sha8 `de889016`）：六维受控枚举（每维 ok + 3 失败模式）、真 bool、字面串/整数/None/bool 伪装→`ALD.INVALID_INPUT`、R0-R5 短路、六字段固定、flag `ALD.ASSET_LIFECYCLE_DISCIPLINE_SCORED` 不自封 GREEN、不注册 `_LAZY`、不定义 `live_regression`（用 `live_checks` 纯内存）、不读 key/不发网络/不写外部。selfcheck 37/37、live_checks 全绿。
- `tests/test_asset_lifecycle_discipline_gate_20261218.py`：29 项（prereg SHA 回读 + 20 锚点命中 + BIA + 六维违规 + 伪装输入 + 六字段 + 不注册 + 冻结基线 + 三值 + 负向自咬）全绿。

## 6. 诚实边界
- 只借方法学纪律与判据词汇，不映射论文任何模型/基准数字到判定；不判任何 agent 架构优劣。
- 候选探针不进 verdict/门禁、不碰冻结面、不翻三值六字段、不自封 L3/L5；终裁权在用户。
- AppWorld 池缩减到 1/5 等为作者自报，按 KB-RSI07 折扣，不采信为事实。
