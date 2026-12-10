# Safari 借鉴报告：Google Gemini DemoLab

- 日期：2026-12-10
- 材料：https://github.com/google-gemini/demolab（Apache-2.0，6887 stars，default_branch=main，2026-12-10 更新）
- 一手取证：`audit_demolab_20261210/sources.json`（9 文件 SHA256 二进制级留痕 + 逐字锚点），prereg 编译前锁 SHA `c0fab305…`
- 取证方式：curl 下载 raw 原始字节（强于 WebFetch 摘要），README 与三个 SKILL.md + 两个 QA 脚本全文精读

## 1. 为什么选它（去重）

召回去重（§9d）：子agent预算/并行子代理/primary source/lead researcher/字体纪律/字号上限/对比度审计/pre-delivery/WCAG/像素对比/shot plan/depth plane/straggler/partial verified **全部 n=0**；"demo" n=2 是无关子串。确认真空新增。

## 2. 精读结论：它讲的是"可复现纪律"而非"模型技巧"

这个仓库 19 个文件、63KB，三个 skill：`deep-research`、`gemini-frontend-design`、`nano-banana-parallax`。表面是"做 demo 的技能"，内核是**如何把研究/设计/生成变成可复现、可验证、不增肥的工程纪律**——与本仓 §9c-§9g 高度同构。

### deep-research：并行研究纪律（S1）

21 行的浓缩指令，每条都是纪律：
- **预算显式**：3-5 个非重叠子问题（慢模型降到 2-3），每子 agent 至多 8-12 次搜索/工具步；
- **一手优先**："verify claims against primary sources rather than search snippets"，关键数字要逐字引用或原样输出；
- **达成预算返回部分已验证 + 剩余 gap，而非循环**（"instead of looping"）；
- **straggler 取消**：多数完成一个卡住就取消它、不陪跑；仅重要 gap 做单次跟进；高风险才新增验证 agent；
- **Unresolved 诚实**：来源冲突或数据缺失就写 Unresolved 段，不强行编圆。

### frontend-design：可证伪设计守卫（S2）

大量可离散化的硬约束：≤2 字体族、正文 ≤3 字号（密表才 4）、WCAG AA ≥4.5:1、首屏字号 ≥13px、hero 辅助文案 ≤25 词、禁 eyebrow/装饰 badge/假遥测/假编号；交付前必须视觉核验桌面首屏+滚动后+390×844 移动三视口。

### nano-banana：自动 QA 闭环（S3/S4）

`qa_capture.mjs`：Playwright 截图 → WCAG 像素对比审计 → allPassed 汇总 → 不过 `process.exit(1)`；零可见文本框判红。`layer_pipeline.mjs`：子命令受控枚举、非法输入早期抛错、凭证不硬编码、退避重试但 nonRetryable 直接抛。

## 3. 同构映射

| DemoLab 纪律 | 本仓对应 |
|---|---|
| 一手来源优先于搜索摘要、关键数字逐字 | §9d 一手取证、逐字锚点、SHA 留痕 |
| 达成预算返回部分已验证 + gap 而非循环 | prereg 锁、负面断言覆盖律、GAP_INCONCLUSIVE |
| straggler 取消不陪跑、单次跟进 | §9f 自动运行不卡死 |
| 冲突/缺失写 Unresolved 不编圆 | KB-R07 自洽≠有效、如实记账 |
| 设计硬约束编译为受控枚举 + 真 bool | CRP/MAO 可证伪候选探针范式 |
| 三视口核验 + QA 全过才 0 退出 | 守卫兜底、失败必红、全量 pytest |
| 凭证不硬编码、nonRetryable 直接抛 | token 仅内存、判据自咬 |

## 4. 机制代码化交付（§9c）

`svagent/demolab_research_design_gate.py`（DRD 候选探针）6 维度：

| 维度 | 判据（原文阈值离散化） |
|---|---|
| research_discipline | 子问题≤5（slow≤3）、步≤12、非重叠、一手来源、数字逐字、达预算返回 partial |
| straggler_policy | stalled 必取消、跟进≤1、非高风险不新增验证 agent |
| unresolved_honesty | 冲突/缺失必须有 Unresolved，禁强行编圆 |
| design_guard | 字体≤2、正文≤3（密表4）、对比≥4.5:1、字号≥13px、hero≤25词、禁装饰 |
| visual_qa_loop | 三视口齐备、QA 失败必 exit≠0、零文本框不可当通过 |
| input_discipline | 子命令受控枚举、凭证不硬编码、nonRetryable 不重试 |

selfcheck 28 shots + live 9 shots 全绿，注入 25 类反例全红；守卫测试 52 项全绿。

## 5. 诚实边界

- **§9c**：候选探针代码化 ≠ 落盘采用生产机制；不进 verdict、不编译门禁、不翻三值/六字段、不自封。
- **KB-R07 自洽≠有效**：selfcheck 全绿只证明可证伪守卫在场，不等于机制已被生产采用。
- **observational**：盲评 90%、前端偏好 67% 等是 Google 自述、非独立审计，不取数字为判据，只取结构纪律。
- **离散化如实标注**：SKILL.md 是软指令，编译成硬判据时把"3 to 5"/"at most 8 to 12"/"4.5:1"等离散为显式边界，这是**解释性离散**而非原文逐字精确阈值。
- **范围**：只覆盖 sources.json 逐字锚点涉及的纪律；prompt-recipes 全文仅抓 SHA 未逐字精读，不臆造其细节。
- **终裁权始终在用户**。

## 6. 结论

本批把"如何把 demo/研究做成可复现工程"的软性 skill 纪律编译成可证伪候选探针，再次验证本仓 §9c-§9g 能把外部经验稳定转成可运行、可证伪、可追溯的知识单元。冻结面 5 项、三值、六字段、内核不联网、`_LAZY=279`、loading=22 全零漂移。
