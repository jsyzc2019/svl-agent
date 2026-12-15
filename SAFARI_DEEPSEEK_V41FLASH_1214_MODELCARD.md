# Safari 精研借鉴：DeepSeek-V4.1-Flash-1214 模型卡（ModelScope, 2026-12-14）

> 用户「阅读并借鉴」。北极星 P0 自组织 × P1 知识治理。
> prereg `research_deepseek_v41flash_1214/prereg.json` SHA `76b365d1`，先于探针代码锁定；
> 一手 README SHA `fed75f7c`、平台元数据 SHA `da196530`；12/12 逐字锚点连续命中。
> 边界：候选探针代码化≠采用（§9c）；不进 verdict/门禁、不翻三值六字段、不实现模型/训练/推理、不推送。终局裁定权在用户。

## 一、一手取证与诚实边界

- 用户给的 ModelScope 页面是 JS 渲染；直接抓取只返回导航壳，**不是正文**。改走平台公开 API 取回 README.md 与模型元数据原始字节，落 `research_deepseek_v41flash_1214/downloads/`。
- 证据分级：模型卡属 **FIRSTHAND_MODEL_CARD**，但内容全部是 **self-reported**；所有 benchmark 数字按 KB-RSI07 折价，仅作结构锚点，不映射本仓能力。
- 元数据旁证：`Architectures=["DeepseekV41ForCausalLM"]`、`License=mit`、48 个权重分片 + 1 个 index 文件（共 49 个 safetensors 文件）合计 510,304,183,238 字节（约 475 GiB，是**权重文件体积**不是参数量声明）、`Downloads=1999`、`CreatedTime=1797089936`。`BaseModelRelation="quantized"` 是平台字段，README 未提量化，不作为能力证据。

## 二、模型卡可借鉴点（逐条锚定）

| # | 原文锚点（逐字） | 结构含义 |
|---|---|---|
| 1 | `in case of any discrepancy, the encoding implementation is authoritative` | 同一协议两份表示（可执行 `encoding.py` / 声明性 `chat_template.jinja`）并存时，**显式声明冲突以可执行实现为准**；模板 `for reference only` |
| 2 | `keeps total output length comparable while using parallel tool calling to substantially reduce tool-call round trips and wait time` | 效率提升的口径：**产出等价**（总输出长度 comparable）+ **手段透明**（并行调用）+ **机制可区分**（轮次与等待时间下降，而非输出缩短） |
| 3 | `Model inference, tool execution, and HTTP transport are left to the caller` | 协议工具包只做格式转换与编解码；**推理/工具执行/传输边界外置** |
| 4 | `with test cases for multi-turn conversations, tool calling, thinking mode, numeric reasoning effort, mid-conversation system messages, and interleaved image content` | 作为权威的实现自带**边界用例测试集**，不是裸规范 |
| 5 | `THU-ResearchMath is a private benchmark ... comprising 65 research-level mathematics problems`；`are evaluated using the Claude Code harness` | 私有 benchmark 与评测 harness **主动披露**，不把私有题集当公开可复现证据 |
| 6 | 引用标题 `DeepSeek-V4.1-Flash: Pushing the Limits of KV Cache Compression` | 本轮 1214 是 KV 压缩论文的升级发布，KV 主题本仓已深读，见下 |

Benchmark 表（self-reported，仅记录不背书）：Terminal-Bench 4.1 `61.1`、Terminal-Bench Science 0.1 `46.5`、SWE-sweep `13.1`、OSWorld V2.1 `83.3`、THU-ResearchMath `65.7`；采样建议 temperature `1.0` / top_p `1.0` / context `1M` / max_tokens `≥256K`。

## 三、§9h BIA 严格去重

| 维度 | 本仓已有 | 判定 | 理由 |
|---|---|---|---|
| KV cache 压缩（引用标题） | `kv_compression_discipline_probe.py`（12-08 深读已落，arXiv:2609.19969） | **fully_covered_existing** | 跨层 Full/Reindex/Reuse、FP4 main KV、bounded replay 近似声明已代码化；本轮模型卡无新 KV 结构，剔除不重造 |
| 效率声明须相对口径、不得靠缩短输出冒充提速 | `efficiency_penalty_ordering.py`（check_budget_disclosed / check_efficiency_not_override_reward）、`equal_budget_band.py` | **fully_covered_existing** | "约 80% 输出长度"相对口径、"更少更完整交互"已覆盖；本轮"保持输出长度 comparable"同向，剔除 |
| wall-clock 作为成本维度 | `evolution_cost_accounting_probe.py`（wall_clock_time/latency_per_step） | **partially_covered_non_isomorphic** | 既有是成本记账字段完整性，非"墙钟 Pareto 声明"；融优不重造 |
| 并行调用/独立输入并发 | `parallel_refinement_gate.py` | **non_isomorphic** | 既有判 ConvRSI 空间并行精炼结构，非工具调用 round-trip 削减；不重造 |
| 推理/工具执行/HTTP 留给调用方 | `OPERATING_AUTHORITY.md` 红线 1 + §2 能力层放开 | **structurally_isomorphic_governance** | 与"内核不联网、SEEK 是需求声明非内核自摄食"同构，属治理哲学，不新增探针 |
| 私有 benchmark / harness 披露 | `evidence_honesty` / `claim_rigor` / BIA 一手二手分级 | **fully_covered_existing** | 已有同向纪律，剔除 |
| **多表示并存时的权威声明与冲突倒向** | `session_continuity`（是否存在单一真相源）、`proxy_bound_discipline`（代理是否被当权威）、`hook_dispatch_governance_probe`（单真值源声明/哈希一致） | **genuine_gap** | 三者都不判"可执行实现 vs 声明性模板并存→声明权威→冲突倒向实现→实现自带边界测试→职责外置"这组四判据；本仓 AGENTS.md 有同类纪律但无机器可检占位 |

真增量仅第 7 项，且可机制代码化 → 落候选探针 IAP。

## 四、落代码：IAP 只读候选探针

`svagent/implementation_authority_probe.py`（前缀 IAP），四个纯函数：

| 函数 | 判据 | 反例码 |
|---|---|---|
| `check_authority_declared` | 双表示并存须声明权威，且权威须落在可执行实现 | `AUTHORITY_UNDECLARED` / `AUTHORITY_MISPLACED` |
| `check_conflict_rule` | 冲突规则须声明，且冲突时倒向可执行实现 | `CONFLICT_RULE_MISSING` / `CONFLICT_TIE_WRONG` |
| `check_executable_has_tests` | 作为权威的实现须自带测试且覆盖边界用例 | `TESTS_MISSING` / `EDGE_COVERAGE_PARTIAL` |
| `check_scope_boundary` | 协议工具包不得吞掉推理/工具执行/HTTP 传输 | `SCOPE_OVERREACH` |

纪律：受控枚举 + 真 bool（字面串/整数伪装一律 `IAP.INVALID_INPUT`）、短路返回不事后加权、中文锚点集中 `_A`、六字段边界固定、flag `IAP_PROBE_SCORED` 不自封 GREEN、无 `live_regression`（用 `live_shots`）、不注册 `_LAZY`、盲区计数不变、不联网不 spawn。守卫 `tests/test_implementation_authority_probe_20261214.py` **41 项**，selfcheck **24/24**、live **5/5**。

## 五、本仓自体检（结构性，非进步声明）

- IAP 与 `AGENTS.md`「现场机器抽取为真相源、散文流水账不作真相源」同向：前者给这条治理纪律一个可枚举的机器可检占位，后者是人工约定；两者非替代。
- `check_scope_boundary` 与内核红线 1 同向：协议层只做编解码，不替调用方执行工具/发网络——正是"内核不联网、SEEK 是需求声明"的边界形态。
- `check_executable_has_tests` 与本仓"论点须可证伪、selfcheck 全绿≠有效（KB-R07）"同向：权威实现若不带边界用例，声明不可复核。
- **诚实边界**：以上为 self-reported 结构观察，按 KB-RSI07 折价；不进判定、不改权威态、不自封任何级别。本仓无真实协议运行时，探针只是结构纪律的只读占位；三套尺子（审计 L0-L4 / RSI L1-L5 / maturity L0-L3）与本文无关，不混尺。

## 六、不落代码的部分

- 真实 prompt encoding / chat template / deepseek-recipe Rust 工具包：本仓无模型运行时，不假装实现（存在≠有效性 KB-META01）。
- 全部 benchmark 数字与 1M context / ≥256K max_tokens 采样参数：self-reported 部署陈述，不背书、不外推为本仓能力。
- 并行工具调用加速本身：本仓已在实操中并行独立调用；`efficiency_penalty_ordering` 已覆盖其声明诚实维度，不重复落码。

## 七、出处

- DeepSeek-AI. *DeepSeek-V4.1-Flash: Pushing the Limits of KV Cache Compression*（2026）. 模型卡引用标题。
- 模型页：https://modelscope.cn/models/deepseek-ai/DeepSeek-V4.1-Flash-1214
- 一手 API：`/api/v1/models/deepseek-ai/DeepSeek-V4.1-Flash-1214` 与 `/repo?Revision=master&FilePath=README.md`
- 证据目录：`research_deepseek_v41flash_1214/`（README、元数据、anchors、sources、prereg + SHA）
