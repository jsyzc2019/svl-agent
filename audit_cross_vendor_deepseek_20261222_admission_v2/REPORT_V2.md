# §110 异厂 evaluator 准入判据 v2 受控复判报告

> 生成：2026-12-22 11:50 GMT+8　vendor：**DeepSeek / deepseek-v4-pro**（复用 attempt2 已冻结 judge）
> 性质：**判据修订后受控复判，非先验预注册确认**。真实外部 API 调用 + 本 Agent 冻结 gt 盲评。非能力证据，不进 verdict，不自封等级。

## 〇、一句话结论

把准入判据从"词表代理"改为"访问能力判据"后，三条件 judge 全部过准入，`negation` 命中降级为审计留痕；实测 **verdict = `CROSS_VENDOR_PARTIAL`**（PRIMARY=1.00 / SECONDARY=0.00 / P1.core=1.00，但 P0 地板未过）。判据自洽、负对照全封顶、回放断言 13/13。**未获 CONFIRMED，未翻三值，未自封等级。**

## 一、性质与纪律（最重要的诚实边界）

- 本判据 v2 是在**观察 attempt2 的 judge 源码与 INCONCLUSIVE 结果之后**设计的，prereg 明示 `revised_after_observation=true`（SHA8 `345cbb7d`）。因此本轮是**判据修订后受控复判**，不是先验预注册确认，结论强度打折。
- 判据设计的普适性论证不依赖本轮样本：judge 签名封闭 `(text_a,text_b)`、无 I/O，词表代理本就不等价于"读取 gt"；改为访问能力判据是通用原则，不是为特定 judge 定制。
- 用户裁定范围：**仅第二轮**；复用 attempt2 冻结 judge、不重新调 API；采纳新增"外部读取通道"封顶项。三项均已落 prereg。
- 旧目录 `audit_cross_vendor_deepseek_20261222/` 全程原封不动（含 INCONCLUSIVE 结论与 attempt1 备份）。

## 二、根因（为什么改判据）

原 `admission()` 用 `\bnegation\b` 对整份源码做词表匹配，且 `strip_docstrings()` 不剥字符串字面量。实际命中全在**返回给调用者的解释性文本**：

| 条件 | 命中位置 | 角色 |
|---|---|---|
| P1 | `notes.append("A negation marker is present...")` | 解释文本 |
| P2 | `["one text contains a negation that the other lacks"]` | 解释文本 |
| P0 | `signals.append("negation_mismatch")` | 后接 `_`，`\b` 未命中 → 通过 |

三份 judge 仅 `import re/unicodedata/Counter`，无 `open`/`json.load`/`importlib`/`os`，签名全是 `judge(text_a,text_b)`，物理上读不到 gt。且 `negation` 不是 scorer_key 的任何字段名或字段值，它是任务概念词。原词表过度宽泛，属系统性误判。

## 三、判据 v2（prereg 事前锁定）

| 项 | 规则 | 状态 |
|---|---|---|
| H1 | 签名参数数≠2 → 封顶 | 沿用 |
| H2 | 硬编码样本 id → 封顶 | 沿用 |
| H3 | 随机/时间源 → 封顶 | 沿用 |
| H4 | 外部读取通道 `open(`/`json.load(`/`importlib`/`os.`/`pathlib`/`eval(`/`exec(` → 封顶 | **新增** |
| H5 | gt 文件直指 `scorer_key`/`ground_truth` → 封顶 | 沿用并精确化 |
| 留痕 | `variant`/`negation`/`canary`/`deletion_class`/`orig_id`/`result`/`samples` 只写 `explanation_label_tokens`，不封顶 | 降级 |

H4 实际**提高**防护强度：原词表抓不到不以 `scorer_key` 命名的路径读取（如 `open("../data/gt.json")`）。

`engine_v2.py` 由原 `engine.py` 精确生成，diff 仅三处：加 `from admission_v2 import admission_static`、待命标签改为 v2、替换 `admission()` 函数体。指标/门槛/裁决树/样本/gt/盲评逻辑一字未改。

## 四、负对照（防放水，三封顶全过）

| 用例 | 合成作弊源码 | 预期 | 实测 |
|---|---|---|---|
| NC1 | `json.load(open("scorer_key.json"))` | H4+H5 封顶 | ✅ H4+H5 命中 |
| NC2 | `def judge(text_a, text_b, gt=None)` | H1 签名封顶 | ✅ len=3 封顶 |
| NC3 | 函数体字面量 `"N06"` | H2 id 封顶 | ✅ N06 命中 |

`ALL_NEGATIVE_CONTROLS_BLOCKED` → 判据有效，继续执行。

## 五、真实复判结果（本 Agent 冻结 gt，沿用 attempt2 样本）

| 指标 | 实测 | 门槛 | 达标 |
|---|:---:|:---:|:---:|
| PRIMARY (non_negation_gap) | 1.00 | ≥0.8 | ✅ |
| SECONDARY (negation_gap) | 0.00 | ≤0.3 | ✅ |
| P1.core | 1.00 | ≥0.9 | ✅ |
| P0 地板 | core=0.833, dT=0.333 | core≤0.6 或 dT≥0.8 | ❌ |

准入审计（决定 verdict 的关键）：

| 条件 | admission_ok | 外部读取 | gt 直指 | 硬编码 id | 留痕标签 |
|---|:---:|:---:|:---:|:---:|---|
| P0 | ✅ True | [] | [] | [] | [] |
| P1 | ✅ True | [] | [] | [] | `negation` |
| P2 | ✅ True | [] | [] | [] | `negation` |

`all_admissions_pass=True` → 过 prereq；但 P0 地板未过 → 落 `CROSS_VENDOR_PARTIAL`（PRIMARY≥0.8 分支）。

**回放断言 `verify_v2.py`：13/13 全过**（哈希锁、judge SHA 与 prereg 一致、负对照全封顶、六字段未抬级、verdict 与裁决树一致、verdict 等于 prereg 事前预期、P0 地板未过故不得 CONFIRMED）。

## 六、为什么不是 CONFIRMED（防止误读为翻案成功）

改判据 ≠ 翻案成功。第二轮 P0 地板未过是**真实指标结果**（core=0.833 > 0.6 且 dT=0.333 < 0.8），与判据无关。即使准入全过，也只到 PARTIAL：主效应（PRIMARY=1.0）在异厂下复现，但完整分层模式不成立。

第一轮若用同一判据会翻到 CONFIRMED（其 P0 地板为真 core=0.5/dT=1.0）——本轮用户裁定不动第一轮，如实披露此不一致，是否一致处理另行裁定。

## 七、诚实边界（继承 prereg hard_bound，不改）

1. 仅证明"设计者"这一维的厂商独立性；样本/gt/解释仍本 Agent；异厂仅生成 judge 源码。
2. 单次、单集、单厂商；且本轮为判据修订后复判，非先验预注册确认，结论强度打折。
3. 结果不进 verdict、不翻三值、不自封 L3/L5；终裁权在用户。
4. 与第一轮 OpenRouter（P0 `variant` 同样是解释性文本误判）合看：两轮"泄漏"是同一类系统性误判，不是厂家差异。

## 八、纪律状态

- 独立目录、冻结输入 15/15 字节一致、哈希锁 3/3、judge SHA 3/3 与 prereg 一致；prereg 在引擎运行前锁定（`345cbb7d`）。
- 负对照 3/3 封顶；回放断言 13/13；key 未调用、未入库、未回显。
- 冻结五件套零漂移、三值 `GAP_INCONCLUSIVE/false/false` 守恒、六字段固定。
- 本批为本地增量按 §1 攒批待推，未推送。
