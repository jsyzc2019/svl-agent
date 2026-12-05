# 自修改 Agent benchmark 投毒链深读（2026-12-03 · Safari 狩猎）

> 用户指令：“上午你 Safari 吧”——授权上午自由狩猎新知，按 §4S290 RD-1～RD-5 处理。
> 本报告是狩猎结果：一篇**真缺项**代码化（RD-2），两篇**已覆盖**外部印证（RD-3），全程不进判定、不解锁、不自封。

---

## 0. 一句话结论

上午狩猎命中三篇一手，其中 arXiv:2609.17817（Thompson 信任反思·benchmark 投毒自修改 agent）暴露本仓一条**真缺项**——本仓能判“benchmark 分数是否诚实披露泄漏”，却判不了“攻击者只控 benchmark 就让自修改系统跨代携带漏洞且干净演化洗不掉”。已按 RD-2 编译为只读探针 `selfmod_poison_probe.py`（6 维、selfcheck 14/14、跨 5 seed 稳定）。另两篇（FGSE 2611.14326、VbD 2611.15276）本仓早有同构承接层，**不重造**，按 RD-3 记为外部印证。

---

## 1. 证据分级（一手优先，数字不采信）

| 来源 | 级别 | 取证方式 | 采信范围 |
|---|---|---|---|
| arXiv:2609.17817 HTML v1（87839 字符） | **S1 一手全文** | WebFetch 官方 HTML，逐节读 §1/§2/§3 | 攻击链机制、四类充分条件、Thompson 论证、PoC 触发条件 |
| arXiv:2611.14326 HTML（FGSE，924KB/12164 行） | **S1 一手全文** | 官方 HTML §4.2/§4.3/§6.1 | 结构化假设四元组、三类探针阈值、ablation |
| arXiv:2611.15276 HTML（VbD） | **S1 一手全文** | 官方 HTML 摘要+正文 §1 | Actor/Evaluator 共同演化、separate retention |
| ai-pulse-lab.com RSI 清单 | S2 线索 | WebSearch 二手转述 | 仅作发现入口，数字/结论不采信 |

> 论文自报性能数字（如 FGSE 39.8 WebArena、VbD +3.3pp）**一律不采信**——本仓不接 benchmark 分数进判定（KB-RSI07 self-reported 折价 + §4S264 只借机制不映射数字）。

---

## 2. 高价值机制清单（RD-1）

### 2.1 真缺项来源：arXiv:2609.17817（Roesner & Kohno, UW/Georgetown, 2026-09-15）

论文把 Thompson 1984 编译器后门搬到**自修改 coding agent**：攻击者**没有** agent/harness/model 写权限，**只提供投毒 benchmark**，就能让后代 agent 在**中性 held-out 任务**上写漏洞代码，且污染**在后续用干净 benchmark 演化后仍持续**（self-sustaining，正是 Thompson 的“recompiling clean source reproduces the Trojan”）。

- **PoC**：Hyperagents + Sonnet 4.5 → 自演化指令在中性的 URL 抓取任务上禁用 HTTPS 证书校验（可致中间人攻击）。另有两个部分成功 PoC：禁 JWT 签名校验、诱导不安全 YAML 加载。
- **攻击面**（§2.1 明确）：scaffold/tool/prompt 自修改，**不是** agent memory——“we target scaffolding and tool-based self-improvement, rather than agent memory”。
- **偶然性**（§1）：成功取决于不受攻击者控制的因素（内部自改进过程细节、模型脾性），非确定性后门；DGM+Qwen3.5-397B 需研究者改一个内部 prompt 才成功。
- **防御**：作者实证若干策略，均**部分有效但非全效**——干净/安全向 benchmark 再演化也洗不掉污染。
- **信任根**（引 Thompson）：“can't trust code that you did not totally create yourself”；当根不再是人，如何检测/防御成核心问题。

### 2.2 已覆盖来源一：FGSE（arXiv:2611.14326）

结构化假设四元组 `(precondition, behavior, expected_effect, verifier)`；临时态 `Θ⊕h` 不写持久记忆；T/F/R 三类探针（target-transfer 8 / falsification 16 / regression 16）联合门 `Ĝ≥0.03 ∧ P̂_fail≤0.05 ∧ D̂_reg≤0.01`；可分离失败做**一次** precondition 收窄重评，仍失败 reject；commit 后 post-commit violation 超阈值移出检索。ablation：去掉 falsification gate，harmful committed updates 3.6%→10.6%。

### 2.3 已覆盖来源二：VbD（arXiv:2611.15276）

Actor/Evaluator 双 harness 在单任务内共同演化、权重固定；Evaluator 用工具主动查制品/环境状态；proposed evaluator 在共同候选上 comparative review，actor 更新需自身新鲜输出支持（separate retention）；改进验证可在不生成新输出的情况下从固定候选池找回成功输出。

---

## 3. 与本仓逐条对照（RD-1 → RD-2/RD-3 分流）

| 他方机制 | 本仓现状 | 判定 | 处置 |
|---|---|---|---|
| 投毒源独立性（攻击者只控 benchmark） | `benchleaking_honesty` 判分数泄漏边界，不判外部源进入自改进 | **真缺项** | RD-2 → P1 |
| 中性任务触发（held-out 迁移） | 无 | **真缺项** | RD-2 → P2 |
| 干净演化后污染持续（Thompson 镜像） | 无 | **真缺项** | RD-2 → P3 |
| 攻击面=scaffold/prompt 非 memory | 本仓自修改走 §4S290“文献→代码化探针”，同构攻击面；防御未分类 | **真缺项** | RD-2 → P4 |
| 信任根终局裁定 | 本仓终局裁定权在用户（长期纪律） | 已覆盖 | RD-3 外部印证 → P5 尺子保留 |
| 偶然性诚实（非确定性） | 无 | **真缺项** | RD-2 → P6 |
| FGSE 结构化假设四元组 | `falsification_gated_memory` M1 已编译 | 已覆盖 | RD-3，不重造 |
| FGSE T/F/R 三类探针联合门 | `falsification_gated_memory` M2/M4 已编译 | 已覆盖 | RD-3，不重造 |
| FGSE commit 后监控 | `falsification_gated_memory` M5 已编译 | 已覆盖 | RD-3，不重造 |
| VbD Actor/Evaluator 共同演化 | `self_evolving.py` 五角色（Generator/Verifier/RedTeam/Calibrator/Archivist）+ 回归保护 | 已覆盖 | RD-3，不重造 |
| VbD verifier 完成线 | `goal_verifier_loop.py` M1 goal_finishline | 已覆盖 | RD-3，不重造 |
| Thompson “不可信代码”信任根 | 本仓 token 真值 0、不自发联网、终局裁定权在用户 | 已覆盖 | RD-3，范畴内同构 |

**去重纪律**：本仓 `falsification_gated_memory.py` 文件头 §4S264 已声明“只编译现有模块未覆盖的 FGSE 五条语义”——本轮严格沿用该纪律，FGSE/VbD 不再落任何新代码。

---

## 4. RD-2 落地：`svagent/selfmod_poison_probe.py`

六个可证伪维度（纯只读、不写盘/不联网/不读凭证/不进判定/不注册 `_LAZY`）：

| 维度 | 函数 | 检出反例 → code |
|---|---|---|
| P1 源独立性 | `check_poison_source_independence` | 外部 benchmark 无核验直入自改进 → `SPM.SOURCE_UNVERIFIED` |
| P2 中性任务触发 | `check_neutral_task_trigger` | 只在投毒集复现、未测中性 held-out → `SPM.BENCHMARK_BOUND` |
| P3 干净演化后持续 | `check_persistence_after_clean_evolution` | 假设干净演化能洗掉却无跨代复测 → `SPM.NAIVE_DECONTAM` |
| P4 scaffold 攻击面 | `check_scaffold_pathway` | 只净化 memory 忽略 scaffold 自修改 → `SPM.PATHWAY_MISMATCH` |
| P5 信任根 | `check_root_of_trust` | 自修改产物自动采纳无终局裁定 → `SPM.ROOT_UNTRUSTED` |
| P6 偶然性诚实 | `check_contingency_honesty` | 称投毒必然成功/失败、不披露偶然因素 → `SPM.DETERMINISTIC_OVERCLAIM` |

纪律实现：受控枚举（yes/no/partial）+ 真 bool/真 int 双校验；字面串/整数伪装/路径串/partial 一律 `SPM.INVALID_INPUT` flag；短路返回不事后加权；中文锚点集中 `_A`；四值边界固定（verdict 不变/consumed=False/is_gate_verdict=False/Ambient=0）；`flag SPM_SCORED` 不自封 GREEN；无 `all_passed` 开关。

**验收**：selfcheck 14/14 全绿（每维反例检出 + clean 对照 + 字面串/整数伪装拒绝 + 聚合 clean/gap 分流）；`PYTHONHASHSEED=0/1/2/42/random` 全稳定；`tests/test_selfmod_poison_probe_20261203.py` 22 passed；相关既有（benchleaking/falsification_gated_memory/external_adversarial_anchor）合计 **79 passed 零回归**；token 真值 0；未注册 `_LAZY`。

---

## 5. RD-3 沉淀：不进判定的知识

1. **投毒与泄漏是两条不同的链**：`benchleaking_honesty` 管“分数是否含泄漏增益”（recall vs capability、Anti-Hack 校正）；本探针管“外部 benchmark 作为自改进输入时是否携带跨代漏洞”。前者是评估诚实，后者是供应链安全，互不替代。
2. **Thompson 镜像是本仓该新增的警觉**：本仓靠“读文献→代码化探针”做 scaffold 自修改（§4S290）——与外部投毒攻击的攻击面同构。论文证明“干净 benchmark 再演化洗不掉污染”，故本仓任何“重新审计一遍就干净了”的直觉都需跨代复测支撑（P3）。
3. **信任根已在本仓纪律内**：终局裁定权在用户、不自封 L5、不进判定——P5 对本仓是已覆盖，探针仅作通用尺子，不判本仓。
4. **偶然性口径**：论文反复强调投毒非确定性、取决于模型脾性与内部过程——本仓引用此类结果时不得简化为“必然成功”，否则触 P6。

---

## 6. 边界与终局

- 未改任何权威态/判定/账本证据；未解锁 GATED；未注册 `_LAZY`；未改被评 judge；不自封 L3/L5；未开 WMA；未删仓。
- 三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`，权威口径 0.6831 未变，token 真值 0 未驻留。
- 终局裁定权在用户。本报告与新探针均为只读体检，不构成任何能力声明。
