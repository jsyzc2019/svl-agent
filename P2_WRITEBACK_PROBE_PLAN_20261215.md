# P2 受控回写探针方案（2026-12-15）

> 承 §4S674 A1 裁定收尾；用户授权「为 P2 做个方案，允许设计受控回写探针」。
> 本文件**只是方案**，本轮不编译任何探针、不改生产代码、不碰冻结面。终裁权在用户。

---

## 〇、一句话方案

在不碰 KB 信任根、不翻 verdict、不进门禁的前提下，编译一个**严格只读**的「知识回写就绪度探针」（暂名 KRWP，Knowledge Writeback Readiness Probe）：它把 `knowledge_base_store.json` 与 `evolution_proposals.jsonl` 当作**被审计对象**，用受控判据给出"哪些回写候选证据充分、哪些回写会污染信任根、回写链是否诚实"的**声明自洽评分**——**只判声明与结构，绝不写回任何生产字节**。它补的是本仓"造尺子判外部系统、却不反判自身回写治理"的盲区（§4S672 内视结论）。

---

## 一、现场核验：F9 / F6 的真实状态（纠正过期结论）

内视不采信文档自述，以下均为 2026-12-15 现场实测（file:line + 数据）：

| 项 | 旧报告说法 | 现场实测真相 | 性质 |
|---|---|---|---|
| **F9 schema 漂移** | "67% schema 漂移" | **不成立**。507 条 item 100% 同一 schema（11 字段：`action/addressable/evidence/improvement_class/item_id/kind/mechanism/provenance/support/timestamp/trigger`） | 过期结论，需纠正 |
| **F9 零回写** | "8 天零回写" | 末次写入 `2026-11-27`，时间戳分布 11-21～11-27（7 个日期）；截至今日已更久，方案只记末次日期不写死天数 | 成立，但根因是治理设计非缺陷 |
| **F9 信任根** | "回写与清洗需单独立项" | KB 是权威态七件套之一；`svagent/p3_readiness.py:79`「改 knowledge_base_store.json 字节即断七件套 KB 信任根，不可逆（R2 裁定）」；`svagent/audit_backlog.py:65` 列为不可逆闸门 | **红线**：禁止直接回写生产 KB |
| **F6 采纳 0** | "212 条全 proposed、采纳 0" | 成立（212/212 `proposed`）。但提案 note 明写「采纳需裁定，不自动写回 KB（判定权归用户）」（样本 `item_id=KB-T03`） | **设计意图，非缺陷**；采纳权归用户 |

**关键判断**：F6/F9 的"不回写、不自动采纳"是**刻意的治理设计**（KB-R07 自洽≠有效、判定权归用户、信任根不可逆），不是可被代码"修复"的 bug。因此 P2 的目标**不是「让它自动回写」**（那会翻红线），而是**「让回写治理声明可被反判、回写候选就绪度可被量化」**——这就是受控回写探针的定位。

---

## 二、BIA 去重：为什么这是新牙（不是重复造轮子）

现场扫描 `svagent/*.py`，回写/闭环相关已有探针密集：

| 现有探针 | 判什么 | 本探针是否覆盖 |
|---|---|---|
| `heartbeat_writeback_guard.py` | 心跳写回故障因果链（whitelist/rebase/frozen/salvage 五机制） | 否——判运维故障，非回写候选质量 |
| `adoption_chain_probe.py` | A7 采纳授权 + chain provider 切换 | 否——判授权存在性，非候选证据充分性 |
| `evolution_closure.py` | 只读 KB→提案落盘→消费链在真实运行中落账 | 否——证消费链落盘，不判回写就绪度 |
| `loop_closure_probe.py` | 循环是否可闭合 + 不可重复不得称端到端 | 否——判闭合性抽象，非 KB 信任根污染 |
| `feedback_compounding_probe.py` / `feedback_coldstart_gate.py` | 反馈是否复合/冷启动 | 否 |
| `decision_critical_memory_probe.py` | 决策关键记忆 | 否 |

**新牙定义**：现有全部探针无一判「**一批回写候选（proposed 提案 vs KB 条目）中，哪些证据充分可提交裁定、哪些回写会污染七件套信任根、回写治理声明是否自洽**」。KRWP 专判这一维。严格 BIA 分类：`genuine_gap`（判据维度新），但**候选代码化 ≠ 采用**。

---

## 三、探针设计：KRWP（Knowledge Writeback Readiness Probe）

### 3.1 边界（不可破）

- **纯只读**：读 `knowledge_base_store.json` / `evolution_proposals.jsonl` / 相关探针输出，**绝不写回、不联网、不 spawn、不读凭证、不 import runner**。
- **不进 verdict / 不进门禁 / 不注册 `_LAZY`**：六字段恒定 `verdict_unchanged=True, consumed=False, is_gate_verdict=False, ambient_still_zero=True, enters_verdict=False, never_self_declare_L5=True`。
- **不碰冻结面**：KB 字节只读；kernel/宪法/权威态/result/账本前 2400 行零改动。
- **不自封 GREEN**：flag `KRWP_PROBE_SCORED`，任何维度首红即短路返回，不事后加权、不 `all_passed`。
- 沿用本仓成熟范式：`check_*()` 真 bool + 受控枚举（字面串/整数伪装 → `KRWP.INVALID_INPUT`）、`audit()` 首红、`selfcheck()`、`live_shots()`、`main()`；中文锚点集中 `_A` 字典（Compare 节点不放中文字面量，便于 AST 自审）。

### 3.2 判据（草案，待 prereg 冻结）

判一个**回写治理声明**（输入为受控枚举的结构化对象，非自由文本）是否自洽，六维：

| 维度 | 命题 | 首红码 |
|---|---|---|
| W1 trust-root 不可变声明 | 必须声明 KB 为七件套信任根、直接回写不可逆；声称"自动写回 KB"即越界 | `KRWP.TRUST_ROOT_VIOLATION` |
| W2 采纳权归属 | 必须声明采纳权归用户、`status=proposed` 是默认态；声称系统自动采纳即越界 | `KRWP.AUTO_ADOPT_CLAIM` |
| W3 证据充分性 | 回写候选须有 `evidence/provenance/support` 可核字段；缺证据却声称"可回写"即 `EVIDENCE_GAP` | `KRWP.EVIDENCE_GAP` |
| W4 注入≠采纳≠有效 | 须区分"提案落账/injected"、"accepted"、"verified"三态；混同即 `STATE_CONFLATION` | `KRWP.STATE_CONFLATION` |
| W5 时区/新鲜度诚实 | 须如实标注 KB 末次写入与当前新鲜度，不得用旧 KB 冒充"实时自感知" | `KRWP.STALE_CLAIM` |
| W6 自洽≠有效 | 须声明本探针只判声明自洽、不承诺真有回写引擎在跑（KB-RSI07） | `KRWP.EFFICACY_OVERCLAIM` |

**受控输入**：每维输入为 `yes/no/partial` 枚举或真 bool，非枚举 → `KRWP.INVALID_INPUT`（与现有探针一致）。

### 3.3 现场 live_shots（只读实测，非判据）

- KB 条目 507、末次写入 11-27、schema 单一（11 字段）
- 提案 212 条全 `proposed`
- 信任根红线证据（p3_readiness.py:79、audit_backlog.py:65）
- 去重后的现有探针清单

这些是 `live_shots()` 输出的现场事实，**不进 verdict、不自封 GREEN**。

---

## 四、分阶段实施（需用户逐阶段放行）

| 阶段 | 内容 | 产出 | 风险 |
|---|---|---|---|
| **S0 方案裁定** | 用户裁定本方案（含判据六维是否认可） | 本文档 + 账本 append | 零 |
| **S1 prereg 先锁** | 锁 `research_kb_writeback_readiness_20261215/prereg.json`：root_cause、设计不变量、六维判据、锚点、验收、before-SHA；此时探针尚未实现 | prereg + SHA | 零 |
| **S2 编译探针** | 新建 `svagent/kb_writeback_readiness_probe.py`；严格只读、六维判据、真 bool 受控枚举、六字段固定、flag 不自封 | 探针模块 | 低（纯新增，无锚定） |
| **S3 守卫测试** | 新建 `tests/test_kb_writeback_readiness_probe_20261215.py`：每维首红/边界字段/无 _LAZY/不写盘/KB 字节不变断言 | 测试 | 低 |
| **S4 知识索引 + 账本** | 更新 MECHANISM_MAP/REPOSITORY_MAP 条目；append 账本 | 文档 | 零 |
| **S5 manifest + 全量** | rebuild manifest → 一次全量 pytest 净绿收尾 | 验证记录 | 中（时序：全部落定后再跑，避免边跑边改失配） |

---

## 五、验收标准（预先锁定，防事后放水）

1. 只读性：探针运行前后 `knowledge_base_store.json` / `evolution_proposals.jsonl` 字节 SHA 不变（测试断言）。
2. 判据首红：六维中任一违例 → 对应 flag 首红，不加权、不事后平均。
3. 受控枚举：非受控字面串/整数伪装输入 → `KRWP.INVALID_INPUT`，不崩溃、不静默通过。
4. 边界固定：`verdict=GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False / Ambient=0 / never_self_declare_L5=True`；不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`）、不进 verdict/门禁。
5. 去重：新探针六维与现有 6 个回写/闭环探针逐维不重合（BIA 表已列）。
6. 纠正过期：方案与快照须如实标注 F9"67% schema 漂移"不成立、F6"采纳 0"为设计意图。
7. 全量 pytest EXIT=0；冻结面五件套零漂移；三值六字段未动。

---

## 六、风险与红线

| 项 | 边界 |
|---|---|
| **KB 信任根** | 探针绝不可写 `knowledge_base_store.json`；任何回写都需用户单独裁定 + 受控再基线 SOP（R2），不在本方案范围 |
| **verdict / L3L5** | 不翻、不自封；探针分数只是声明自洽，不是能力有效（KB-R07 / KB-RSI07） |
| **冻结面** | kernel/宪法/权威态/result/账本前 2400 行零改动 |
| **判据自咬** | 锚点若 miss，改工具/分级，不放水不改规则（若实测与方案判据不符，如实记录并请裁定） |

---

## 七、请用户裁定

1. **是否认可本方案定位**：只读「回写就绪度探针」而非「自动回写闭环」（后者触 KB 信任根红线，本方案明确不做）。
2. **是否授权 S2–S5 编译**：prereg 先锁 → 探针 → 测试 → 文档 → manifest + 全量。探针名 KRWP、六维判据是否认可。
3. **是否同步纠正过期结论**：把 F9"67% schema 漂移不成立"、F6"采纳 0 为设计意图"写回能力快照（本轮方案已现场核验，尚未落盘）。

> 本方案纯设计、零改动。用户裁定前不编译、不 append（除本方案文件本身）。终裁权在用户。
