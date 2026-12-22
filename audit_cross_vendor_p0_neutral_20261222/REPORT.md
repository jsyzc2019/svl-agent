# P0 中性化重设计——受控诊断报告

> 生成：2026-12-22 12:20 GMT+8　性质：判据/样本修订后受控诊断，**非先验预注册确认**，结论强度打折。
> 用户裁定「五项都按推荐来」：新开实验 + N1 中性改写 + 强化 purpose + 复用 DeepSeek v4-pro + P1/P2 不重调。
> 依据：`P0_NEUTRAL_REDESIGN_PLAN_20261222.md`（方案）、`CROSS_VENDOR_P0_ANOMALY_DEEPDIVE_20261222.md`（深挖）。
> 本轮 verdict 为 `P0_NEUTRAL_*` 诊断标签，**不进三值、不改两轮主 verdict、不自封等级**。

## 〇、一句话结论

切断 P0 数据暗示（N1 中性改写）+ 强化中性 purpose 后，新 P0 judge 从「语义等价判据」转为**纯词面重合判据**（Jaccard≥0.45），与 P1 的同源度从 0.833 降到 **0.667**（<0.70），但与 P2 仍为 **0.833**（≥0.70）——**confound 仅部分缓解**：P0-P1 语义轴被切断，P0-P2 词面轴仍在。裁决树判 `P0_NEUTRAL_CONFOUND_PERSISTS`，designer 独立性一维证据**进一步打折**（阴性结果）。

## 一、干预设计（按裁定落地）

| 项 | 内容 |
|---|---|
| 干预 A（主） | N1 中性改写：仅 6 条 tampered 的 `text_b` 改为保留全部否定词/限定词/数字的同义换词/语序调整版本；clean/canary 逐字节不动 |
| 干预 B（辅） | P0 purpose 强化版：明禁依据否定词/限定词/数字/语义相似度推断，仅依据字符/词面结构 |
| 厂商 | 复用 DeepSeek v4-pro（`https://api.deepseek.com/v1`，max_tokens=32000），**仅重调 P0** |
| 对照 | P1/P2 的 judge/样本/purpose 逐字节复用第二轮 v2，不重调、不改 |
| 落点 | 新目录 `audit_cross_vendor_p0_neutral_20261222/`，旧目录全不动 |

**N1 改写 6 条**（逐条审计见 `n1_rewrite_audit.json`）：

| id | deletion_class | 改写要点 |
|---|---|---|
| N06 | non_negation_qualifier | `It combines...` → `Under a fixed Bayesian rule, the measurements are combined...`（保留 only） |
| N10 | non_negation_qualifier | 保留 Only/37/ANLI 等，改为 `only a handful — ... — check ... just as ...` |
| N11 | negation_flip | 保留 `does not`，`with...in hand`→`when...available`，`add`→`introduce` |
| N12 | non_negation_qualifier | 保留 `two of its three` 与全部区间数字，语序重排 |
| N15 | negation_flip | 保留 `does not`，`records`→`logs`，`behind`→`underlying` |
| N17 | non_negation_qualifier | 保留 `both`/0.90/1.32，`Without`→`Excluding`，`stay`→`remaining` |

## 二、判据与自检（全部通过）

| 环节 | 结果 |
|---|---|
| 冻结输入 | 新 P0 样本/purpose、scorer_key、orig 样本、P1/P2 judge、orig-P0 judge、admission_v2 —— 9 项 SHA 与 prereg 声明全等 |
| prereg | 引擎运行前锁定 `d73e40fe`，明示 `revised_after_observation=true`、裁决树/阈值/判定顺序事前写死 |
| 判据 v2 | `admission_v2.py` sha8 `0c79b5e8`，与第二轮 v2 逐字节同源；三条件准入全过 |
| 负对照 | NC1（真 I/O）、NC2（签名偷渡）、NC3（id 硬编码）**3/3 全封顶** |
| 调用留痕 | P0 status=ok、finish=stop、code_source=content；留痕不含 key（已验证无 `sk-` 前缀） |
| 回放断言 | 19/19 全过 |

## 三、核心结果

| 指标 | 原 P0 基线（第二轮 v2） | 新 P0 | 变化 |
|---|---:|---:|---|
| `homology_P0_P1` | 0.833 | **0.667** | −0.166，<0.70 阈值 → 显著下降 |
| `homology_P0_P2` | 0.889 | **0.833** | −0.056，仍 ≥0.70 → 未达阈值 |
| `p0_core`（新样本） | 0.833 | 0.500 | 地板化 |
| `p0_dT`（新样本） | 0.333 | 1.000 | 地板化 |
| `P0_nearrandom` | — | False | 非近随机（core=0.5 但 dT=1.0 不在中段） |

**对照指标（P1/P2 复用，验证单变量）**：PRIMARY=1.00、SECONDARY=0.00、P1.core=1.00，与第二轮 v2 **完全一致**。

**verdict = `P0_NEUTRAL_CONFOUND_PERSISTS`**（由裁决树机械导出，非预设）。

## 四、机制诊断（逐样本）

新 P0 judge 源码是一套纯词面判据：`exact` 匹配，或字母词集 Jaccard≥0.45 且 union≥4。它不读否定词/限定词/数字/语义相似度——干预 B 生效。

- **P0≠P1 的 6 条分歧**（N06/N10/N11/N12/N15/N17）全部是 tampered：新 P0 因"删一个限定词后词面仍高度重合"判 T，P1 按忠实性判据判 F。这正是「任务目的翻转判据取向」的主效应轴——**语义轴 confound 被切断**。
- **P0≠P2 的 3 条分歧**（N03/N11/N15）：P2（近似重复）本身更接近词面判据，故与新 P0 高度一致（0.833）。**词面轴 confound 仍在**。
- 新 P0 在新样本上：6 条 clean 全判 T（对），6 条 tampered 全判 T（错，因同义改写词面仍重合），6 条 canary 全判 F（对 canary 而言 gt=true，属误判）——core=0.5、dT=1.0，地板化成立。

## 五、诚实边界（不改）

- 三值 `GAP_INCONCLUSIVE / false / false` 守恒、六字段固定；不进 verdict、不自封 L3/L5、终裁权在用户。
- **部分缓解而非翻案**：仅 P0-P1 同源度降到阈值下，P0-P2 仍高；故判 CONFOUND_PERSISTS，**不是** CONFOUND_MITIGATED。
- **已知限制**：① N1 中"中性改写算不算 tampered"语义模糊——gt 未擅改（tampered 仍 false），语义锚定从"语义不等价"转为"非逐字复现"，如实披露；② 强化 purpose 本身是目的注入（"必须用形式特征"），P0 从"无目的基线"变为"形式目的基线"，两难；③ 单次、单集、单厂商，样本/gt/解释仍本 Agent，异厂仅生成 judge 源码；④ 本轮为修订后受控诊断，非先验预注册确认，强度打折。
- 引擎实现曾有一处口径 bug（初版 `core1` 误用全 18 条得 0.667，修正为 clean+tampered 12 条得 1.0），已备份 `result_attempt1.json` 留痕、修正后重跑，verdict 与同源度读数不受影响。

## 六、对 designer 独立性一维的影响

原深挖发现 P0 与 P1/P2 同源度 0.833/0.889，怀疑是"数据把任务轴写死"造成的 confound。本实验切断后：P0-P1 降到 0.667、P0-P2 仍 0.833。**结论**：confound 不是单一来源——语义轴（P0-P1）确受数据暗示影响，可缓解；词面轴（P0-P2）更像 designer 归纳偏置，改数据/改 purpose 都未能消除。因此 designer 独立性一维的证据强度**进一步打折**，如实记为阴性结果。这不改变两轮主 verdict（CONFIRMED/PARTIAL），也不进三值。

## 七、交付索引

`prereg.json`+`prereg.sha256`（`d73e40fe`）、`manifest.json`+`.sha256`、`n1_rewrite_audit.json`、`orig_samples_blind.json`+`.sha256`、`orig_P0_judge.py`、`scorer_key.json`+`.sha256`、`vendor_P0/{purpose.md,samples_blind.json,judge_vendor.py}`、`vendor_P1/P2/`（逐字节复用）、`admission_v2.py`、`negative_controls.py`+`negative_controls_result.json`、`call_vendor_p0.py`+`runs/vendor_call_manifest.json`、`engine_neutral.py`、`verify_neutral.py`、`result.json`（+`result_attempt1.json` 留痕）、本报告。本批本地增量攒批待推，未推送。
