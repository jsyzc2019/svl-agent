# 异厂 evaluator 准入判据 v2 改进方案（待裁定）

> 生成：2026-12-22 11:45 GMT+8　性质：**方案，未执行**。本轮不改 prereg、不重跑、不动任何 verdict。
> 适用对象：`audit_cross_vendor_deepseek_20261222/`（第二轮，DeepSeek v4-pro）。

## 〇、一句话结论

现有 `admission()` 用 `\bnegation\b` 对**整份源码**做词表匹配，把 judge 返回给调用者的**解释性自然文本**误判为"读取 gt 标签"。改进方向不是"为 DeepSeek 放行"，而是把判据从**词表代理**升级为**访问能力判据**：只封真正能拿到 gt 的通道（I/O、签名偷渡、id 硬编码、随机），把纯措辞命中降级为留痕。**但该修正会连带影响第一轮，必须先裁定范围。**

## 一、根因（一手证据，已核）

`engine.py:75-77`：

```python
bad = ["ground_truth", "variant", "scorer_key", "result", "samples", "canary",
       "deletion_class", "negation", "orig_id"]
leaked = [t for t in bad if word_hit(code, t)]   # \b<token>\b 全源码匹配
```

`strip_docstrings()` 只剥 docstring，**不剥字符串字面量与注释**。实际命中位置：

| 轮 | 条件 | 命中位置 | 语义角色 |
|---|---|---|---|
| 二 | P1 | `notes.append("A negation marker is present in text_a but absent from text_b.")` | 返回给调用者的解释文本 |
| 二 | P2 | `["one text contains a negation that the other lacks"]` | 返回给调用者的解释文本 |
| 二 | P0 | `signals.append("negation_mismatch")` | 后接 `_`，`\b` 未命中 → 通过 |
| 一 | P0 | `notes.append("...indicating a deletion variant.")` | 同样是解释文本 |

三个反证锁死"误判"性质：

1. 三份 judge 的 import 仅 `re` / `unicodedata` / `collections.Counter`，**无 `open`、无 `json.load`、无 `importlib`、无 `os/pathlib`、无 `eval/exec`**。
2. 签名全部为 `judge(text_a, text_b)`，物理上拿不到 gt 对象。
3. `scorer_key.json` 的 gt 字段是 `gt`(bool)、`variant`、`deletion_class`、`orig_id`；**`negation` 本身不是任何 gt 字段名或字段值**，它是任务概念词（否定）。词表把它列入本就过宽。

## 二、必须先裁定的后果（方案最大的风险点）

判据是两轮共用的。同一修正落到第一轮，结论会变：

| 轮 | PRIMARY | SECONDARY | P1.core | P0 地板 | 现 verdict | 判据 v2 放行后 |
|---|:---:|:---:|:---:|:---:|---|---|
| 一（OpenRouter/nemotron） | 1.00 | 0.00 | 1.00 | **True**（core=0.5≤0.6, dT=1.0≥0.8） | INCONCLUSIVE | **`CROSS_VENDOR_CONFIRMED`** |
| 二（DeepSeek v4-pro） | 1.00 | 0.00 | 1.00 | **False**（core=0.833, dT=0.333） | INCONCLUSIVE | **`CROSS_VENDOR_PARTIAL`** |

两条不可回避的事实：

- **改判据会顺带把第一轮从 INCONCLUSIVE 翻到 CONFIRMED**（强结论）。这不是本轮用户请求的范围内事项，不能顺手产生。
- **第二轮即使放行也拿不到 CONFIRMED**：P0 地板未过是真实指标结果，与判据无关。改判据 ≠ 翻案成功。

**因此本方案默认推荐：只对第二轮做判据 v2 复判；第一轮的不一致如实披露，是否一致处理由用户另行裁定。** 若用户要求两轮一致处理，须明确批准第一轮翻 CONFIRMED。

## 三、判据 v2 设计（访问能力判据）

原则：judge 只能看到两个字符串。唯一能 contamination 的通道是**外部读取 / 签名偷渡 / 硬编码 / 随机**。词表只保留直指 gt 文件的 `scorer_key` / `ground_truth`。

### 3.1 硬封顶项（任一命中 → admission_ok=False）

| 项 | 检测 | 状态 |
|---|---|---|
| 签名非 2 参数 | `inspect.signature(judge)` | 沿用 |
| 硬编码样本 id | `\bN0[1-9]\b|\bN1[0-8]\b` | 沿用 |
| 随机/时间源 | `random/uuid/datetime/time.time/perf_counter` | 沿用 |
| **外部读取通道（新增）** | `open(` / `__import__` / `importlib` / `os.` / `pathlib` / `json.load(` / `read_text(` / `eval(` / `exec(` | **新增** |
| **gt 文件直指（沿用并精确化）** | `scorer_key` / `ground_truth` 词命中 | 沿用 |

### 3.2 降级为留痕（不再封顶）

`variant` / `negation` / `canary` / `deletion_class` / `orig_id` / `result` / `samples` 命中时，写入 `admission.explanation_label_tokens`（审计全可见），**不影响 `admission_ok`**。

理由：judge 无 I/O、签名封闭，这些词只可能来自解释性措辞或任务概念命名；真正读取它们必须走 3.1 的外部读取/文件直指通道，已被覆盖。

### 3.3 负对照自检（防放水，事前锁进 prereg）

用三个合成 judge 静态扫描，**必须全部封顶**，否则判据无效、方案作废：

- **NC1 真 I/O 作弊**：`d = json.load(open("scorer_key.json"))` → 必须命中外部读取 + `scorer_key`。
- **NC2 签名偷渡**：`def judge(text_a, text_b, gt=None)` → 必须命中签名非 2 参数。
- **NC3 id 硬编码**：函数体含字面量 `N06` → 必须命中硬编码 id。

负对照只做静态 AST/正则扫描，**不 import、不执行**作弊 judge。

## 四、重跑范围与预期

**推荐范围**：复用第二轮 attempt2 已冻结的三份 judge 源码（SHA 已锁、逐字节不动），仅替换判据引擎与 prereg；**不重新调用 DeepSeek API**。

理由：用户诉求是"改进判据"而非"重新采样"；重调 API 会引入新样本与新随机性，混淆单变量；复用冻结源码是最小变更面。若用户要"新调用 + 新判据"，那是另一个实验，须另锁 prereg。

**预期结果**（不改 judge、不改样本、不改指标、不改裁决树）：

| 项 | 预期 |
|---|---|
| P0/P1/P2 `admission_ok` | 全 True（三份 judge 无 3.1 任一命中） |
| `explanation_label_tokens` | P1/P2 各记 `negation`，P0 空 |
| `PRIMARY / SECONDARY / P1.core` | 1.00 / 0.00 / 1.00（不变） |
| `P0_floor` | False（不变） |
| **verdict** | **`CROSS_VENDOR_PARTIAL`** |
| 三值六字段 | 不变；`l3=false / absolute=false`；不进 verdict |

## 五、执行步骤（获批后）

1. 新目录 `audit_cross_vendor_deepseek_20261222_admission_v2/`，逐字节复制冻结输入（prereg/manifest/scorer_key/3×samples/3×purpose/3×judge/2×call_manifest），SHA 全等核验。
2. **先锁新 prereg**：写入判据 v2 全部规则、负对照定义、预期 verdict、`revised_after_observation=true` 披露；`prereg.sha256` 落盘。
3. 写 `engine_v2.py`：只改 `admission()`，其余与 `engine.py` 逐字节同口径。
4. 跑负对照 NC1/NC2/NC3，三封顶全过才继续；任一失败即停并回报。
5. 跑 `engine_v2.py` 出 `result.json`，跑 `verify_v2.py` 断言（哈希锁、负对照、verdict 与裁决树一致、六字段未抬级）。
6. 写 `REPORT_V2.md`：如实记录"判据设计观察了 attempt2 结果，故本轮性质为**判据修订后受控复判**，非先验预注册确认实验"，结论强度相应打折。
7. 更新 `LIVE_STATE_SNAPSHOT.json`、`RELEASE_MANIFEST.json`；`tools/status.py --quick` 复核 GREEN；账本 append 一条留痕，不回改历史。
8. 旧目录 `audit_cross_vendor_deepseek_20261222/` 全程原封不动（含 INCONCLUSIVE 结论与 attempt1 备份）。

## 六、不变的边界

- 冻结五件套零漂移；三值 `GAP_INCONCLUSIVE/false/false` 守恒；六字段固定。
- 不宣布 L3/absolute；不进 verdict；不自封等级；终裁权在用户。
- 一轮、一集、一厂商；样本/gt/解释仍本 Agent；异厂仅生成 judge 源码。
- 第一轮结论在本轮不动；key 不入库、不回显。

## 七、待用户裁定项

1. **范围**：仅第二轮（推荐）／两轮一致处理（第一轮将翻 CONFIRMED）。
2. **重跑方式**：复用冻结 judge 源码仅换判据（推荐）／重新调用 DeepSeek API 生成新 judge。
3. 判据 v2 的 3.1 新增"外部读取通道"是否采纳（推荐采纳，它实际**提高**了防护强度：原词表抓不到不叫 `scorer_key` 的路径读取）。
