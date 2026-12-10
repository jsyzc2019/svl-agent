# 自主 Safari 验证报告 · 术语命名空间与分歧术语治理（§4S589）

> 轮次：2026-12-10 第六轮自主 Safari。用户指令「下面，请你自行安排，时长1小时」——自主选题一轮完整高质量 Safari，遵循 §9c 借鉴项机制代码化。
> 裁决：**纸面同构 DEFENDED + 代码化 CODE_INTEGRATED**。终局裁定权在用户。

## 1. 选题与错位

前五轮覆盖：效率整改、OOD paired、paired 门控代码化、借鉴纪律纳入规范、自验证失败分类。本轮自主选一个**未触及且在办项 R3-3 强相关**的方向：**同一标签在不同叙事/坐标系下语义漂移导致不可比**。

一手源：**arXiv:2605.14164v1**《Unsteady Metrics and Benchmarking Cultures of AI Model Builders》（Stefan Baack, Christo Buschek, Maty Bohacek；cs.AI；2026-05-13）。

与本仓 R3-3「统一 L3 术语歧义」同构：README 的 L0/L1/L2（机制层递归）与 RSI 的 L1-L5（自主度层）是两套坐标，共用 L1/L2/L3 标签易被误读为同一量尺——正如外部实证中同一 benchmark 被不同 builder 赋予不同能力含义。

## 2. 取证纪律

| 步骤 | 实证 |
|---|---|
| 去重 | `2605.14164` 命中 0；Benchmarking-Cultures 无同构探针；`construct_validity_probe` 管数据集混淆变量、`disambiguation_gate` 管同一术语多义拦截、`claim_wording_ladder` 管措辞强度，均非"同名标签跨命名空间" |
| 一手逐字 | WebFetch abs 逐字落盘 `primary_anchors.json`（SHA `4f58458c…`），6 条关键短语逐字核对全通过 |
| 取料留痕 | `egress_forager` 只读 GET，`content_sha256=f60de065…`，能力层 allowlist 内 |
| prereg 先锁 | `prereg.json` 分析前锁 SHA `773de6ac…` |
| artifact 先锁 | 追加式 `prereg_code_supplement.json` 锁 SHA `fb97f0f6…`，不回改已锁 prereg |

## 3. 三条同构命题（DEFENDED）

| 命题 | 外部一手逐字锚点 | 本仓对应 |
|---|---|---|
| P1 分歧术语/叙事依赖 | "different competencies by different builders, depending on their narrative" / "limited cross-model comparability" | R3-3 两套坐标共用标签易误读 |
| P2 统一 taxonomy 映射 | "unified taxonomy mapping diverging terminology to a shared framework of measured signals" | 须显式标注坐标命名空间才可比 |
| P3 构念效度贬低/自封 | "vaguely defined, category" / "deemphasize construct validity, instead framing results as AGI progress" / broad claim 却 mostly evaluate STEM | 不自封 L3/L5、never_self_declare_L5、自洽≠有效 |

引擎 `engine.py`：三命题锚点各 ≥2、SHA 自洽、三注入自咬全抓，首跑 **DEFENDED**（写引擎前逐字核对，未返工、未降阈值）。

## 4. 机制代码化（CODE_INTEGRATED）

| artifact | SHA | 内容 |
|---|---|---|
| `svagent/terminology_namespace_gate.py`（TNG） | `70b87aba…` | 6 类门控：T1 叙事漂移/命名空间 / T2 可比性幻觉 / T3 模糊标签 / T4 构念效度贬低自封 / T5 claim-scope 错位 / T6 数字折价 |
| `tests/test_terminology_namespace_gate_20261210.py` | `bbaf5ca3…` | 25 项守卫测试 |

每条对接本仓：T1/T2→R3-3 显式命名空间、T4→不自封 L3/L5、T5→自洽≠有效、T6→一手/二手分级。

`engine_code.py` 9 项全过 → **CODE_INTEGRATED**：artifact SHA 一致、selfcheck 16/16、live GREEN、守卫 25 项、`_LAZY=279`、loading=22、冻结面 5 项零漂移。

## 5. 诚实边界与守恒

- **同构非逐字照搬**：跨域 meta-research 评测文化 ≠ Agent 治理，只印证"术语须显式命名空间才可比"的方法论方向；publisher 数字（231/139/63.2%/38.5%）仅背景不采信（T6 已编译折价）。
- **R3-3 仍为排期占位**：本轮不实施 README/REPOSITORY_MAP 文档改动、不编译门禁、不启用。
- **代码化 ≠ 落盘采用**（§9c）：TNG 是候选机制明示，不进门禁/verdict/判据、不翻三值；实施须单独立项 + prereg + 授权。
- **守恒**：冻结面 5 项、判定三值、六字段、内核不联网、`_LAZY=279`、loading=22 均未动。
- 证据攒批待推（上批 B18 刚推，本批按攒 2∽3 批规则留待后续）；终裁权在用户。
