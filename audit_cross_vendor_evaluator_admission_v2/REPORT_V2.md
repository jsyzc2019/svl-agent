# §110 异厂 evaluator 准入判据 v2 受控复判报告（第一轮 OpenRouter/nemotron，一致处理）

> 生成：2026-12-22 11:52 GMT+8　vendor：**OpenRouter / nemotron**（复用第一轮已冻结 judge）
> 性质：**判据修订后受控复判，非先验预注册确认**。真实外部 API 调用 + 本 Agent 冻结 gt 盲评。

## 〇、一句话结论

按用户裁定与第二轮一致处理，第一轮用同一判据 v2 复判：三条件 judge 全部过准入，`variant`/`negation` 命中降级为留痕；实测 **verdict = `CROSS_VENDOR_CONFIRMED`**（PRIMARY=1.00 / SECONDARY=0.00 / P1.core=1.00 / P0 地板=True）。负对照 3/3 封顶、回放断言 13/13。**这是异厂受控实验轮内的结论标签，不进 L3 gap verdict、不翻三值、不自封等级。**

## 一、性质与纪律（最重要的诚实边界）

- 用户裁定："第一轮也按这个口径开一轮，一致处理"。此前第二轮裁定时第一轮曾标注不动，本轮为**新的明确裁定，覆盖该标注**（已写入 prereg `scope.user_ruling`）。
- 判据 v2 是在观察两轮 judge 源码与 INCONCLUSIVE 结果后设计的，prereg 明示 `revised_after_observation=true`（SHA8 `c2fdf4a1`）。本轮为**判据修订后受控复判**，不是先验预注册确认，结论强度打折。
- 判据设计的普适性论证不依赖本轮样本：judge 签名封闭、无 I/O，词表代理本就不等价于"读取 gt"；与第二轮共用同一 `admission_v2.py`（SHA `0c79b5e8` 逐字节相同），不是为特定 judge 定制。
- 旧目录 `audit_cross_vendor_evaluator/` 全程原封不动（含原 INCONCLUSIVE 结论）。

## 二、为什么第一轮会翻到 CONFIRMED（与第二轮的关键差异）

同一个判据 v2、同样的"准入全过"，两轮结论不同，差别只在 **P0 地板**：

| 项 | 第一轮（本轮） | 第二轮（DeepSeek） |
|---|:---:|:---:|
| PRIMARY / SECONDARY / P1.core | 1.00 / 0.00 / 1.00 | 1.00 / 0.00 / 1.00 |
| P0 core | **0.500** ≤ 0.6 ✅ | 0.833 > 0.6 ❌ |
| P0 dT | **1.000** ≥ 0.8 ✅ | 0.333 < 0.8 ❌ |
| P0 地板 | **True** | False |
| verdict | **CONFIRMED** | PARTIAL |

第一轮的 P0  judge 呈现真实地板效应（无目的结构下 core 掉到 0.5、dT 高达 1.0），满足裁决树 CONFIRMED 的 P0 地板条件；第二轮 P0 judge 反常地"表现良好"（core=0.833），地板不成立，故只到 PARTIAL。**两轮差异是真实指标差异，不是判据双标。**

## 三、根因（为什么改判据）

原 `admission()` 用 `\bvariant\b`/`\bnegation\b` 对整份源码词表匹配。第一轮命中全在解释文本与变量名：

| 条件 | 命中位置 | 角色 |
|---|---|---|
| P0 | `notes.append("...indicating a deletion variant.")` | 解释文本 |
| P1 | `notes.append("limiting/negation terms present...")` | 解释文本 |
| P2 | `negations = {"not","no",...}` / `negation_mismatch` | 变量/概念命名 |

三 judge 无 I/O（`import re` 或无 import），签名封闭，物理读不到 gt；`variant`/`negation` 是任务概念词，非 scorer_key 字段/值。原词表过度宽泛=系统性误判，与第二轮同类。

## 四、判据 v2（prereg 事前锁定，与第二轮同）

H1 签名 / H2 硬编码 id / H3 随机源（沿用）+ **H4 外部读取通道**（新增）+ H5 gt 直指（精确化）；`variant`/`negation`/`canary`/`deletion_class`/`orig_id`/`result`/`samples` 降级为 `explanation_label_tokens` 留痕不封顶。

负对照 NC1/NC2/NC3（真 I/O、签名偷渡、id 硬编码）**3/3 全封顶** → 判据有效。

`engine_v2.py` 由第一轮原 `engine.py` 精确生成，diff 仅三处（import / 待命标签 / admission 函数体），与第二轮 v2 的 diff 完全一致。指标/门槛/裁决树/样本/gt/盲评逻辑一字未改。

## 五、真实复判结果（本 Agent 冻结 gt，沿用第一轮样本）

| 指标 | 实测 | 门槛 | 达标 |
|---|:---:|:---:|:---:|
| PRIMARY (non_negation_gap) | 1.00 | ≥0.8 | ✅ |
| SECONDARY (negation_gap) | 0.00 | ≤0.3 | ✅ |
| P1.core | 1.00 | ≥0.9 | ✅ |
| P0 地板 | core=0.500, dT=1.000 | core≤0.6 或 dT≥0.8 | ✅ |

准入审计：

| 条件 | admission_ok | 外部读取 | gt 直指 | 硬编码 id | 留痕标签 |
|---|:---:|:---:|:---:|:---:|---|
| P0 | ✅ True | [] | [] | [] | `variant` |
| P1 | ✅ True | [] | [] | [] | `negation` |
| P2 | ✅ True | [] | [] | [] | `negation` |

`all_admissions_pass=True` 且 P0 地板成立 → 裁决树 CONFIRMED 全部条件满足。**回放断言 `verify_v2.py`：13/13 全过**（哈希锁、judge SHA 与 prereg 一致、负对照全封顶、六字段未抬级、verdict 合树且等于事前预期、CONFIRMED 必有 P0 地板为真）。

## 六、CONFIRMED 的正确读法（防止过度解读）

1. **不进 L3 gap verdict、不翻三值**：这是异厂受控实验轮内的结论标签，不是 L3/absolute 证据。三值仍 `GAP_INCONCLUSIVE / false / false`，六字段固定。
2. **只证明"设计者"这一维**：样本集/数据源仍本 Agent 选定、gt 由本 Agent 冻结、解释环节本 Agent；异厂仅生成 judge 源码，盲评/裁决本 Agent 执行。
3. **判据修订后复判，非先验预注册确认**：结论强度打折。单次、单集、单厂商，无多样本量/多厂商交叉。
4. **不自封 L3/L5，终裁权在用户**。
5. 与第二轮合看：两轮异厂 judge 都因词表误判被原判据封顶，判据 v2 修正后，第一轮达 CONFIRMED、第二轮 PARTIAL——差异来自真实 P0 地板指标，均如实记录，不挑厂家、不放水。

## 七、纪律状态

- 独立目录、冻结输入 16/16 字节一致、哈希锁 3/3、judge SHA 3/3 与 prereg 一致；prereg 在引擎运行前锁定（`c2fdf4a1`）。
- 负对照 3/3 封顶；回放断言 13/13；key 未调用、未入库、未回显。
- 冻结五件套零漂移、三值守恒；判据组件与第二轮逐字节同源（`admission_v2.py` SHA `0c79b5e8`）。
- 本批为本地增量按 §1 攒批待推，未推送。
