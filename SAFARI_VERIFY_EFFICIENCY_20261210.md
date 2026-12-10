# Safari 自主验证前两轮工作成效（2026-12-10）

> 用户指令："按约定推送github，并自行Safari，验证你前面的工作成效。"
> 纪律：出域属用户概括授权（allowlist 内只读 GET + SHA 留痕）；prereg 分析前锁 SHA；一手/二手分级；publisher 数字不采信；自洽≠有效；不编译门禁、不碰冻结面、不翻 verdict；终裁权在用户。

## 1. 内部成效实测（本地，先于出域）

| 验证项 | 结果 |
|---|---|
| 效率基准现场复跑 | 上下文文本量提升 **1057×**（账本增长后比首测 958× 更高），判定 ≥3× |
| 11 张规范卡全可读 | `fetch/improve/code/chain/test/accept/push/agent/skill/memo/error` 全 OK |
| 守卫测试 | 15 passed（test_agent_conventions 7 + test_status_fastcheck 8） |

## 2. 出域取证（prereg `fd9fa82f49df` 先于分析锁定）

三命题：
- **P1**：外部一手印证"单一真相源 + 索引可重建 + 删除提案化"。
- **P2**：外部一手印证"自检须验证能否检出反例（测试强制而非文档承诺）"。
- **P3**：外部一手印证"grounding: feedback≠source / 现场抽取优先 / 纠偏不放水"。

一手源（allowlist 内）：
- **tigerless-labs/agent-memory README**（S1 一手）：逐字锚点 SHA `f97c96b91f72e8da`。
  - "Markdown files in one store are the **single source of truth**, the SQLite index beside them is a cache you can delete at any time."
  - "**Files are the truth; every index is a rebuildable cache.** `rm -rf .index/ && mem rebuild` loses zero knowledge — **enforced by a test, not promised in a doc**."
  - "deletion only ever arrives as a **proposal you confirm**. Supersede **leaves the chain intact** and `recall --as-of` answers as of a date."
  - "Recall does not paste text into your context. It answers with an L0 list ... **each rung costs an order of magnitude more than the last, and each is a place to stop**."
- **arXiv:2610.12668 ReHarness abs**（S1 一手，上轮 §4S287 已全文精研，本轮复用严格去重）：锚点 SHA `5346c8c0f7da326c`。
  - "leverage the resulting trajectory as **feedback** to revise the reflections ... under a **strictly online streaming protocol**."
  - "produces **source-grounded** and meaningful revisions, **corrects overgeneralized or outdated experience** under distribution shifts."

## 3. 确定性引擎裁决

`audit_external/safari_verify_efficiency_20261210/engine.py`：8 条同构映射 + 三注入自咬。
- 首跑 **REFINE**（诚实记录）：P2 仅 1 锚点（需 2）；注入3 靶子选了本就 false 的锚点测不出检出；M1 内部锚点串选错、M5 外部原文摘录漏句。
- 按"锚点 miss 改工具/分级，不放水"纪律修工具（补 M2b 独立锚点、补 M5 逐字原文、修 M1 锚点串、注入3 改选 ok=True 靶），**未改判据阈值/规则**。
- 重跑 **DEFENDED**：P1=4 / P2=2 / P3=3 锚点全达标；prereg SHA 自洽；三注入（外部清空/内部清空/伪造映射）全抓；`all_pass=true`。

## 4. 同构映射（外部一手 → 本仓规范，非逐字引用）

| 外部一手 | 本仓规范 | 命题 |
|---|---|---|
| single source of truth + rebuildable cache | `AGENTS.md` "真相一律现场核验，不复制散文" + `LIVE_STATE_SNAPSHOT` 可重建 | P1 |
| enforced by a test, not promised in a doc | `STANDARDS/ERROR.md` 负向自咬（注入反例测试） | P2 |
| deletion only as proposal you confirm | `STANDARDS/MEMO.md` 删除提案化 | P1 |
| supersede leaves chain intact, recall --as-of | `STANDARDS/MEMO.md` append-only 不回改、前2400行冻结 | P1 |
| each rung costs 10×, each is a place to stop | `AGENTS.md` 分层 `--quick`/`--sop`/`--deep` | P1 |
| Write coverage is system's job | `STANDARDS/ERROR.md` 失败记 failed 不伪造 | P2 |
| source-grounded revisions | `STANDARDS/MEMO.md` 一手/二手分级 | P3 |
| corrects overgeneralized experience | `STANDARDS/ERROR.md` 改工具不放水 | P3 |
| strictly online streaming protocol | `STANDARDS/MEMO.md` 现场抽取优先 | P3 |

## 5. 诚实边界

- 一手锚点来自 WebFetch 原文，本仓规范为**同构映射非逐字引用**；外部印证的是"方法论收敛方向正确"，**不声称本仓能力与外部项目等同**。
- agent-memory 自报 LongMemEval 52.9% 等数字**仅背景不采信为结论**（有限 haystack、write-strategy 研究、非语料规模研究，作者自述不可横比）。
- 自洽≠有效：三命题被外部一手印证 + 引擎自洽，不等于"效率3倍"在真实任务上有因果证明；本仓 958×/1057× 是**上下文文本量口径**，非墙钟时间的因果实验。
- 未编译门禁、未碰冻结面、未翻 verdict、不声称本仓有缺陷。终局裁定权在用户。
