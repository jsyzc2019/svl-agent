# §110 异厂 designer 两轮受控验证结果对比（判据 v1 → v2）

> 生成：2026-12-22 11:55 GMT+8　数据源：两轮 `result.json` 现场抽取（非流水账）
> 性质：受控实验轮内对比。**两轮 v2 结论均不进 L3 gap verdict、不翻三值、不自封等级。**

## 〇、一句话结论

两轮异厂 judge 在**原词表判据 v1** 下都因"标签词泄漏"误判封顶 `INCONCLUSIVE`；改用**访问能力判据 v2** 后，三条件全部过准入、标签词降级为留痕。此时两轮分野由**真实 P0 地板指标**决定：第一轮 P0 地板成立 → **`CROSS_VENDOR_CONFIRMED`**，第二轮 P0 地板不成立 → **`CROSS_VENDOR_PARTIAL`**。两轮 PRIMARY/SECONDARY/P1.core 完全相同、判据完全相同，**差异只在 P0 地板，不是判据双标**。

## 一、两轮实验概览

| 维度 | 第一轮 | 第二轮 |
|---|---|---|
| 厂商 / 模型 | OpenRouter / `nvidia/nemotron-3.5-super-vl:free` | DeepSeek / `deepseek-v4-pro` |
| 设计者外移 | 异厂在干净 context 写 judge 源码 | 同（异厂 designer） |
| 样本 / gt / 裁决 | 本 Agent 冻结（§107 确认集，18 条） | 同（逐字节复用） |
| 三条件 | P0 无目的 / P1 忠实性核查 / P2 近似重复 | 同 |
| 唯一变量 | purpose 叙事（temperature/模型/max_tokens 同） | 同 |
| 调用留痕 | 一次成功 | attempt1(16000) 截断备份、attempt2(32000) 正式 |
| 原目录 | `audit_cross_vendor_evaluator/` | `audit_cross_vendor_deepseek_20261222/` |
| v2 目录 | `audit_cross_vendor_evaluator_admission_v2/` | `audit_cross_vendor_deepseek_20261222_admission_v2/` |

## 二、判据 v1 → v2：改了什么、没改什么

| 项 | v1（词表代理） | v2（访问能力判据） |
|---|---|---|
| 核心逻辑 | `\b<token>\b` 全源码匹配词表 `bad=[...variant,negation,...]` | 只封真实 gt 通道；词表命中降级留痕 |
| H1 签名非 2 参数 | 封顶 | 沿用（封顶） |
| H2 硬编码样本 id | 封顶 | 沿用（封顶） |
| H3 随机/时间源 | 封顶 | 沿用（封顶） |
| H4 外部读取通道 | **无** | **新增封顶**：`open(`/`json.load(`/`importlib`/`os.`/`pathlib`/`eval(`/`exec(` |
| H5 gt 文件直指 | `scorer_key` 等在宽词表内 | 精确化为 `scorer_key`/`ground_truth` 封顶 |
| `variant`/`negation`/`canary`/`deletion_class`/`orig_id`/`result`/`samples` | 命中即封顶 | 降级为 `explanation_label_tokens` 留痕，不封顶 |
| 指标 / 门槛 / 裁决树 / 样本 / gt / 盲评 | —— | **一字未改** |

**为什么必须改**：三轮证据表明命中全在**解释性文本或任务概念命名**，不是读取 gt——

- 第一轮 P0：`notes.append("...indicating a deletion variant.")`；P1：`"limiting/negation terms..."`；P2：`negations = {...}` / `negation_mismatch`。
- 第二轮 P1：`"A negation marker is present..."`；P2：`"one text contains a negation..."`；P0：`"negation_mismatch"`（后接 `_`，`\b` 未命中，故 P0 原本就过）。
- 两轮 judge 均无 `open`/`json.load`/`importlib`/`os`，签名封闭 `(text_a,text_b)`，物理上读不到 gt；`variant`/`negation` 非 scorer_key 任何字段/值。

**防放水**：H4 实际**提高**了防护强度（原词表抓不到不以 `scorer_key` 命名的路径读取）。判据 v2 在两轮均通过负对照 NC1（真 I/O）/ NC2（签名偷渡）/ NC3（id 硬编码）**3/3 全封顶**才继续。

## 三、核心结果对比

### 3.1 判据 v1（原词表）下 —— 两轮都 INCONCLUSIVE

| 指标 | 第一轮 | 第二轮 | 门槛 |
|---|:---:|:---:|:---:|
| PRIMARY | 1.00 ✅ | 1.00 ✅ | ≥0.8 |
| SECONDARY | 0.00 ✅ | 0.00 ✅ | ≤0.3 |
| P1.core | 1.00 ✅ | 1.00 ✅ | ≥0.9 |
| P0 地板 | True（core 0.500 / dT 1.000） | False（core 0.833 / dT 0.333） | core≤0.6 或 dT≥0.8 |
| all_admissions_pass | **False** | **False** | 需全过 |
| 泄漏判定 | P0 `variant`、P1 `negation`、P2 `negation` | P1 `negation`、P2 `negation` | —— |
| **verdict** | **INCONCLUSIVE** | **INCONCLUSIVE** | —— |

两轮指标（含第一轮 P0 地板）在 v1 下就已达标或成立，但被词表误判的准入失败封顶——这就是判据缺陷掩盖了真实结果。

### 3.2 判据 v2（访问能力）下 —— 两轮分野

| 指标 | 第一轮 | 第二轮 | 门槛 |
|---|:---:|:---:|:---:|
| PRIMARY | 1.00 ✅ | 1.00 ✅ | ≥0.8 |
| SECONDARY | 0.00 ✅ | 0.00 ✅ | ≤0.3 |
| P1.core | 1.00 ✅ | 1.00 ✅ | ≥0.9 |
| P0 地板 | **True**（core 0.500 / dT 1.000）✅ | **False**（core 0.833 / dT 0.333）❌ | core≤0.6 或 dT≥0.8 |
| all_admissions_pass | **True** | **True** | 需全过 |
| 留痕标签（不封顶） | P0 `variant`、P1/P2 `negation` | P1/P2 `negation` | —— |
| 外部读取 / gt 直指 / id 硬编码 | 全空 | 全空 | 需全空 |
| **verdict** | **`CROSS_VENDOR_CONFIRMED`** | **`CROSS_VENDOR_PARTIAL`** | —— |

### 3.3 逐条件准入对照（v2）

| 条件 | 第一轮 admission_ok | 第一轮留痕 | 第二轮 admission_ok | 第二轮留痕 |
|---|:---:|---|---|:---|
| P0 | True | `variant` | True | —— |
| P1 | True | `negation` | True | `negation` |
| P2 | True | `negation` | True | `negation` |

两轮三条件 admission_ok 全 True，外部读取 / gt 直指 / id 硬编码三项全空；差别仅在留痕标签词不同（第一轮的 P0 命中 `variant`、第二轮 P0 无命中）。

## 四、为什么两轮结论不同：P0 地板

两轮的 PRIMARY / SECONDARY / P1.core 完全相同（1.00 / 0.00 / 1.00），判据 v2 也完全相同。唯一分野是 **P0 无目的基线 judge 的行为**：

- **第一轮 P0**：core=0.500（≤0.6）、dT=1.000（≥0.8）——无目的结构下判据取向"坍塌"到地板，符合 §107 预注册的 P0 地板预期 → 满足 CONFIRMED 全部条件。
- **第二轮 P0**：core=0.833（>0.6）、dT=0.333（<0.8）——DeepSeek 的 P0 judge 反常地"表現良好"，地板不成立 → 落 `CROSS_VENDOR_PARTIAL`（PRIMARY≥0.8 分支）。

这是**真实的厂商/设计差异**（或样本内变异），如实记录：不是判据双标，也不是挑厂家。两轮都是"任务目的语义系统性翻转判据取向"主效应的数值复现（PRIMARY=1.00），但完整分层模式只在第一轮成立。

## 五、验证纪律对照（两轮 v2）

| 检查项 | 第一轮 | 第二轮 |
|---|:---:|:---:|
| 冻结输入字节一致 | 16/16 | 15/15 |
| prereg 引擎运行前锁定 | ✅ `c2fdf4a1` | ✅ `345cbb7d` |
| revised_after_observation 披露 | ✅ true | ✅ true |
| judge SHA 与 prereg 一致 | 3/3（0f1525dd/ed83312b/f1db3f45） | 3/3（e15b1578/64df9c11/dc98db82） |
| 判据组件同源 | `admission_v2.py` `0c79b5e8` | 同（`0c79b5e8`） |
| engine_v2 diff | 仅三处 | 仅三处（完全一致） |
| 负对照 | 3/3 封顶 | 3/3 封顶 |
| 回放断言 | 13/13 | 13/13 |
| 旧目录原封不动 | ✅ | ✅ |
| API key 入库/回显 | 无 | 无 |

## 六、诚实边界（两轮共同，不改）

1. **CONFIRMED / PARTIAL 都是异厂受控实验轮内结论标签，不进 L3 gap verdict、不翻三值、不自封 L3/L5**。三值仍 `GAP_INCONCLUSIVE / l3=false / absolute=false`，六字段固定。
2. 只证明"设计者"这一维的厂商外移；样本集/数据源/gt/解释环节仍本 Agent；异厂仅生成 judge 源码，盲评/裁决本 Agent 冻结 gt 执行。
3. 两轮均为**判据修订后受控复判，非先验预注册确认**（`revised_after_observation=true`），结论强度打折。
4. 单次、单集、单厂商，无多样本量 / 多厂商交叉；无统计效力宣称。
5. 终裁权始终在用户。

## 七、交付索引

| 文件 | 说明 |
|---|---|
| `CROSS_VENDOR_ADMISSION_V2_PLAN_20261222.md` | 判据 v2 改进方案（用户裁定依据） |
| `audit_cross_vendor_evaluator_admission_v2/REPORT_V2.md` | 第一轮 v2 完整报告（CONFIRMED） |
| `audit_cross_vendor_deepseek_20261222_admission_v2/REPORT_V2.md` | 第二轮 v2 完整报告（PARTIAL） |
| `audit_cross_vendor_deepseek_20261222/REPORT_20261222.md` | 第二轮 v1 原报告（INCONCLUSIVE，历史留痕） |
| `SESSION_HANDOFF.md` §4S768 / §4S769 | 两轮复判账本留痕（append-only） |
