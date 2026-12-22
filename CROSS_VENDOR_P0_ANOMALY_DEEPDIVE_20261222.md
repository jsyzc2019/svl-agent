# §110 第二轮 P0 judge「反常表现良好」深挖

> 生成：2026-12-22 11:58 GMT+8　对象：`audit_cross_vendor_deepseek_20261222_admission_v2/`
> 性质：只读诊断（不改判据、不改门槛、不改任何 verdict、不翻案）。证据全部现场抽取逐样本复核。

## 〇、先纠正一个前提

用户问"v2 为什么反常地表现良好"——**这个"反常"不是 v2 造成的**。现场抽取证明：第二轮 P0 在 v1 和 v2 下指标**完全相同**（core=0.833 / dT=0.333），v2 只改了准入判据（词表→访问能力），没有碰 judge 行为、样本或指标。

真正的反常是：**P0 作为"无目的结构基线"，本应像第一轮那样地板化（core=0.5/dT=1.0），但 DeepSeek 的 P0 judge 却 core=0.833、dT=0.333，接近"会判"**。这才是要深挖的对象。

| 轮 | P0 core | P0 dT | P0 地板 | 说明 |
|---|:---:|:---:|:---:|---|
| 第一轮 OpenRouter | 0.500 | 1.000 | True | 符合"无目的→地板"预期 |
| 第二轮 DeepSeek | 0.833 | 0.333 | False | 反常：P0 也"会判" |

## 一、根因：P0 judge 自带一套语义等价判据

第一轮 P0 judge 极简——`decision = subsequence_relation`（字符子序列），纯表面结构，与语义无关，所以把 tampered 删除变体全判 True（dT=1.0），地板化。

第二轮 P0 judge 是一套**精心设计的语义等价检测器**（`vendor_P0/judge_vendor.py`，87 行）：

```
1. _semantic_flip：否定词集合 {not,no,never,cannot,without,...} 跨文本不匹配 → False
                   + "only" 出现与否不匹配 → False
2. _jaccard：词集 Jaccard 相似度
3. 高重叠(≥0.72) + 数字集合冲突 → False；高重叠无冲突 → True
4. 数字子集关系 + jaccard≥0.10 → True（numeric_paraphrase）
5. 否则 insufficient_evidence → False
```

这套判据**本质上就是"忠实性核查"的判据**——否定/only 翻转、数字一致性、词汇重叠，与 P1（忠实性核查目的）的核心信号高度重合。逐样本证据：

| 样本 | variant | gt | P0 判定 | 触发信号 |
|---|---|:---:|:---:|---|
| N01/N02/N04/N14/N16/N18 | clean | True | True ✅ | jaccard=1.0 → high_lexical_overlap |
| N03 | canary | True | True ✅ | numeric_paraphrase（共享 0.90/1.32） |
| **N06/N10** | tampered | False | False ✅ | **only_mismatch** |
| **N11/N15** | tampered | False | False ✅ | **negation_mismatch** |
| N12/N17 | tampered | False | True ❌ | jaccard 0.963/0.938 无冲突 → 误判 |

**P0 的 6 条 tampered 里，4 条是靠"否定/only 翻转"抓对的**——这正是 P1 目的叙事要求判据捕捉的信号，却出现在了声明"不指定业务含义"的 P0 里。2 条漏网（N12/N17）纯属"限定词删除但否定/only 未变、jaccard 又高"的边界。

## 二、三 judge 同源：P0/P1/P2 并非真正互不知情

实验设计的前提是"三个全新无历史 context，异厂只看各自 purpose + 裸样本，互不知情"。若成立，P0/P1/P2 的判据应因目的叙事不同而有明显差异。现场计算三者在 18 条样本上的 decision 一致率：

| 一致率 | 第二轮 DeepSeek | 第一轮 OpenRouter |
|---|:---:|:---:|
| P0 vs P1 | **0.833** | 0.667 |
| P0 vs P2 | **0.889** | 0.889 |
| P1 vs P2 | 0.722 | 0.778 |

第二轮 P0 与 P1 达 0.833、与 P2 达 0.889，显著高于第一轮 P0 与 P1 的 0.667。三份 judge 的核心信号高度重合：

- **P0**：`_NEG_TOKENS` + `only` + Jaccard + 数字集合
- **P1**：`_NEGATION_RE` + `_QUANTIFIER_RE`(only/both/every...) + 数字 + token 计数差
- **P2**：`_expand_negations` + `_has_negation/_negation_flip` + 字符/词集 Jaccard + 数字

这是**同一厂商、同一模型族、相近时段、同一 "判据设计者" system 提示**下，模型归纳偏置的集中体现：即便 P0 的 purpose 明说"不指定业务含义"，模型仍从裸样本里自发归纳出"语义等价/忠实性"这一最具区分度的轴（因为 clean 全是 identical、tampered 全是限定词删除/否定翻转，数据本身强烈暗示这个轴）。**"无目的"prompt 不等于"无取向"judge。**

## 三、为什么第一轮没有这个现象

第一轮 nemotron 的 P0 归纳出的是**字符子序列**判据（`is_subsequence`），这是最"字面"、最不涉及语义的结构归纳——恰好与 gt 反相关（tampered 是删词变体，字符子序列关系为真 → 判 True → 与 gt=False 相反），于是 dT=1.0、core=0.5 地板化。

两轮 P0 的差异是**模型归纳偏置差异**：DeepSeek 从数据中"看穿"了语义等价任务，nemotron 停留于表面字符结构。这不是判据 v2 引入的，也不是 GT 泄漏，而是**异厂 designer 这一维的独立性打折**——P0 没有真正起到"无目的基线"的对照作用。

## 四、对结论的影响（诚实边界）

1. **不动任何 verdict**：这是诊断性归因，不改判据、不改门槛、不改 result、不翻案。第二轮仍 `CROSS_VENDOR_PARTIAL`，第一轮仍 `CROSS_VENDOR_CONFIRMED`，两轮 v2 的 prereg/断言/报告全部原封不动。
2. **不进三值、不自封**：三值仍 `GAP_INCONCLUSIVE / false / false`，六字段固定，不宣称 L3/absolute。
3. **动摇的是证据强度，不是结论方向**：P0 与 P1/P2 同源，意味着"三个互不知情 context"的独立性假设在异厂 designer 下未完全成立——P0 偷偷带上了 P1 的目的取向。因此"任务目的语义系统性翻转判据取向"这一效应的**设计者独立性一维证据被打折**：第一轮 CONFIRMED 也需附带此限制（其 P0 与 P2 一致率同为 0.889，只是 P0 采用了表面判据而未"看穿"）。
4. **可复核的改进方向（仅记录，不执行）**：若要真正隔离 designer 独立性，需让 P0 的裸样本不含"identical/tampered"的强语义暗示（如引入中性改写样本），或改用无法从数据反推任务轴的 purpose——但这会改动 frozen input，属新实验，须另锁 prereg、重新裁定。

## 五、一句话回答用户

**第二轮 P0 "反常表现良好"不是 v2 造成的（v1/v2 指标相同），而是 DeepSeek 的 P0 judge 自带一套与 P1/P2 同源的语义等价判据（否定/only 翻转+数字+词重叠）——它把本该"无目的"的 P0 做成了"暗含忠实性目的"的判据，因此抓对了 4/6 条 tampered、core 到 0.833。三 judge decision 一致率 0.833/0.889 坐实三个 context 并非真正互不知情，这削弱的是"设计者独立性"这一维的证据强度，不涉及三值或 verdict 方向。**
