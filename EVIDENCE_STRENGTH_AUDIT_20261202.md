# 证据强度分级元审计 — 审计报告"科学成色不足"的机制化补强

> 2026-12-02，账本 §4S267。针对 INDEPENDENT_AUDIT_20261130（六专家独立审计）"工程成色中等，科学成色接近零"的批评，做只读机制层补强。架构层改进只提案不擅动。判据三值不动，Ambient=0，终局裁定权在用户。

---

## 一、诊断：把"科学成色不足"坐实成四个可复现病灶

批评不是泛泛的"不够科学"，而是四个带代码证据的 P0 病灶：

| # | 审计原话（P0） | 代码证据 | 共同结构 |
|---|---|---|---|
| ① | 诚实字段是常量 | `brain_e2e.py`/`mechanism_selfcheck.py` 直接写 `True`，测试对常量 `assertTrue`；"字符串扫描不是统计条件独立（石头也能通过）" | GREEN 无计算来源 |
| ② | 14/14 GREEN 是冒烟测试 | `ok=未抛异常`；第 7 步输入编造 `{"applied":True}`；`chosen=SEEK` 恒定兜底 | 结论不随输入变化 |
| ③ | 审计读自产 result 再断言 | 大量审计读自产 `result.json`；预注册 SHA 与被锁文件同目录共存 | 证据自指循环 |
| ④ | 对抗样本全由判据作者构造 | "所有 tampered 样本均由判据作者构造"；建议引入外部基准与第三方对抗样本 | 缺独立锚 |

审计的三类系统性模式总结：**判据=不抛异常+边界字段恒定 / 审计读自产 result.json 再断言 / 预注册 SHA 与被锁文件同目录**。

## 二、现状取证：本仓已有覆盖与真空白

严格审计 136 个模块，避免重复造轮子：

| 已有模块 | 覆盖到哪 | 为何不覆盖本需求 |
|---|---|---|
| `evidence_quality_audit` | 单函数 LIVE_FIELD/LIVE_FUNCTION/SELF_EVIDENCE 结构分类 | 只分"有无读现场"，不分证据强度四级，不检出冒烟/循环/记分牌 |
| `adversarial_criteria_audit` | 判据绕过复现 + 严格重审 | 审判据是否可绕过，不分级证据强度 |
| `external_benchmark_probe` | "未接入外部基准"的诚实声明骨架 | 是占位契约，不产出分级 |
| `computation_saturation_honesty` / `criterion_origin_honesty` / `evaluator_independence_honesty` | 各自的单点诚实边界 | 单点披露，非统一元判据 |

> **真空白**：没有一个模块把四类病灶统一成"证据强度分级 + 冒烟检出 + 循环检出 + 两套记分牌分离"的元判据。

## 三、关键设计：让补强自身不落入审计批评

新模块最容易犯的错，是又造一个"接收外部传入 yes/no、内部硬编码返回 GREEN"的判据——这恰是批评①。因此本模块的核心纪律：

> **每个 check 的入参是源码字符串，函数内部真 `ast.parse` 做结构分析，结论随源码结构变化。**

- 不接收外部传入的 yes/no/partial 直接转发（避开 `reads_evidence=0` 陷阱）。
- 不写死返回常量 GREEN；`falsifiable_value_check` 用"同构不同源 → 四级结论互异"证明分级非恒定。
- 字段全部 `esa_` 前缀隔离，无 `all_passed`，边界三值固定。

## 四、编译的四机制（源码级，可证伪）

| 机制 | 函数 | 判据内容 |
|---|---|---|
| M1 四级证据强度 | `check_evidence_grade` | 由 AST 结构短路推导：`L0_CONSTANT_SELF_PROOF`（纯字面返回无 call）→ `L1_STRING_SCAN`（字符串比较冒充语义）→ `L2_SELF_CONSTRUCTED`（有 call 无 I/O）→ `L3_EXTERNAL_ANCHORED`（有真实 I/O 读 + call） |
| M2 冒烟 GREEN | `check_smoke_green` | 三图案检出：裸 `except: pass` / 编造输入 `{'applied':True}` / 恒定兜底 `chosen='SEEK'` |
| M3 自指循环 | `check_self_reference_loop` | 三图案检出：读 `result.json` 再断言 / `prereg` 与 `sha256` 同目录共现 / 同源术语共谋 |
| M4 两套记分牌 | `check_scoreboard_separation` | "机制可运行"与"能力有效"分离；无外部锚却把二者桥接 → `SCORECARD_CONFLATED`；含"未经/不声称/未验证"否定语境为正当分离 |

## 五、可证伪闭环（实测）

| 四件套 | 结果 |
|---|---|
| `falsifiable_value_check` | `ESA_VALUE_CONFIRMED` — 四份同构源码分别落 L0/L1/L2/L3，四值互异，证分级非恒定 |
| `negative_injection` | `ESA_NEGATIVE_DETECTED` 10/10 — 常量冒充、三类冒烟、两类循环、记分牌混用、三处非法输入全检出 |
| `positive_control` | `ESA_POSITIVE_OK` 6/6 — 真外部锚/真 I+O/独立来源/两套分离不误报 |
| `live_regression` | `ESA_GREEN` 8/8 — 可证伪+负向+正向+四函数健康+判定三值 |

专项测试 `test_evidence_strength_audit_20261202.py` 30 passed。实现期修正 3 处 self-bite（Dict key 检测、否定语境识别、测试断言口径），均已留痕 post，负向探针仍全检出、非放宽。

## 六、守恒与验收

| 项 | 结果 |
|---|---|
| 守恒（机械同步非放宽） | total 99→100 / noc 5→6 / 盲区 97→98 三等 / init SHA `1c51f9b4`→`c56ab526` |
| 全量 pytest | 3124→3154 collected，100% 全绿（exit 0） |
| 预注册 | pre digest `5369ba3d` 前后全等；prereg integrity 72/72 drift 0 |
| 冻结八件 / token | 11 passed 零漂移 / 0 命中 |

NOC 5→6 如实标注：新模块 `esa_flag` 首轮未登记 `secondary_contract`，与 hwg/sve/fgm/clg 首轮同口径，非失败。连锁同步 AEI/FGSE/corpus 三份预注册 post 锁，pre digest 均未动。

## 七、只提案不擅动（架构层 · 须裁定）

审计还提了三项架构级改进，均触碰冻结字节/权威态或需出域，本轮**只提案不实施**：

1. **台账迁出 git**：append-only 对象存储 + 每日快照 + 可验证 content hash 链，git 只存代码。
2. **结构分离**：`src/`（代码）、`evidence/`（不可变证据）、`reports/`（可再生）三类分离。
3. **外部独立 monitor**：公开仓 + 匿名 API 每小时比对三锁与 workflow 哈希，漂移外部通知，不依赖仓内自检。
4. **`@register_probe` 注册表**替代硬编码字符串。

## 八、诚实边界

- 本模块是**对审计批评的机制化回应**，不是对四个 P0 原始代码（`brain_e2e.py`/`kernel.py` 等冻结区）的独立复核——它们未被修改，本模块只引用审计已报告的证据。
- 只证四元判据语义自洽与可证伪，**不证本模块真提升全仓科学成色**。证据强度分级是 AST 结构分级，不是语义真值判定——AST 只证"代码结构上有/无读现场/调用/字面量返回"。
- 本模块输入为内存构造源码，**不自动扫描全库**；审计批评④"外部对抗样本"的彻底解决仍需真外部基准（架构层，须裁定）。
- 判定三值 `GAP_INCONCLUSIVE`/`consumed=False`/`is_gate_verdict=False` 不动，Ambient=0，不自封 L5；删仓否决权完好；三条红线＋三禁区守住；本轮零出域。终局裁定权在用户。
