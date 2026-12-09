# IMPOSSIBLE · 本仓 Agent 失败档案

> **用途**：诚实记录本仓 Agent（含其外层编排 LLM）**尝试过但失败、被拒、回退或证伪**的任务。不是一次性通过的光荣榜，而是"绿灯曾被验证过是否真实"的负面证据库。
> **适用范围**：判据体检、出域推送、能力自检、网络/权限、自评审计中真实发生过的失败。每一条都给现场可复核的出处（文件 + 章节 / commit），不臆测、不美化。
> **固定六字段边界**：`verdict_unchanged=True` / `consumed=False` / `is_gate_verdict=False` / `ambient_still_zero=True` / `enters_verdict=False` / `never_self_declare_L5=True`。
> **本文件不进判定、不放宽任何门禁、不翻任何案、不宣布生产可用、不自封 L3/L5。终局裁定权在用户。**

---

## 0. 怎么读这条档案

每条记录统一五段：**①任务描述**（想做什么）→ **②当时的 Prompt / 触发**（谁、用什么原话发起）→ **③上下文**（当时环境与约束）→ **④没通过的检查项**（具体失败判据与数值）→ **⑤处置与本轮状态**（回退 / 停手 / 留债 / 已解）。

- **Prompt 保真**：能引到用户原话的用原话并标出处；只有任务摘要留存的，如实写"逐字 Prompt 未留存，仅记任务摘要"，不补写、不虚构。
- **失败 ≠ 缺陷**：有些失败是**纪律主动拦下的**（如地基锚回退、三路径停手、不第三次重跑），这类失败是**正确行为**，同样记录。
- **可复核**：出处列给出章节或报告名，读者可独立重跑确认"失败是否真的还在"。

**失败类型图例**：`RED` 检查转红 ｜ `BLOCKED` 外部权限/网络阻断 ｜ `REVERT` 主动回退 ｜ `REFUTED` 被证伪 ｜ `DEBT` 已知未修 ｜ `LOSS` 数据/指令丢失事故。

---

## 1. 判据 / 地基锚 / 自检（记录本身即"绿灯被验证过"的证据）

### F-01 · F1/F4/F5 整改撞地基锚，selfcheck 由绿转红 [REVERT]

- **任务描述**：依据第三方审计 `SELF_EVOLUTION_AUDIT_20261207.md` 自主整改 F1（`record=False` 零污染）、F4（`verified` 披露）、F5（SEEK 常量披露）。
- **Prompt / 触发**：用户「刚才第三方进行了审计，新文件在 /workspace：SELF_EVOLUTION_AUDIT_20261207.md。请查阅，并据此进行改进。」
- **上下文**：prereg `prereg_audit_remediation_20261207.json`（SHA `d50d68dd…`）先锁后改；不利预测条款写明"若任何改动触碰判定三值/宪法/权威态 → 立即停手"。
- **没通过的检查项**：三处补丁落地后 20 项回归全绿、裸调零污染实证通过，**但 selfcheck 从 `LIVE_SELFCHECK_GREEN(94)` 掉到 `RED(87)`**；7 个源码自审入口（`adversarial_criteria_audit` / `boundary_attestation` / `evidence_quality_audit` / `foundation_anchor_consistency` / `idempotency_unlock` / `probe_registry` / `remediation_convergence`）全部 `foundation_zero_drift` 失败。根因：`kernel.py` 的 sha8 `2cd9fdbe` 被 7 源码模块 + 40+ 测试硬编码为地基锚，改动使其变 `11c100bc`。
- **处置与本轮状态**：按不利预测条款把 kernel.py **精确回退**至 `2cd9fdbe`，selfcheck 恢复 GREEN(94)。**没有**把锚批量改成新值去"让工具通过"（那是纪律明令禁止的"改基准迎合改动"）。补丁存 artifact 备用；后经用户明确授权再基线才启用，详见 `AUDIT_REMEDIATION_20261207.md` §2、`KERNEL_REBASELINE_20261207.md`。

### F-02 · 权威态 P0 伪一致：两个最关键数字给错误安全感 [REFUTED]

- **任务描述**：验证权威态检查 `check()` 是否真能反映现场事实。
- **Prompt / 触发**：逐字 Prompt 未留存；任务摘要为"权威态 round/tests 一致性自检"。
- **上下文**：自证式校验，被检对象与检验器同属本仓。
- **没通过的检查项**：`check()` 在 **round 与 tests 两个最关键数字**上给"一致"的错误安全感——冻结历史锚点 `1773` / `§4ij` 与现场实测 `7735` / `§4S535` **差 5399 / 5 轮**。
- **处置与本轮状态**：已修复为显式降级 `CONSISTENT_WITH_FRAGILE`，但差值本身仍存在（自评 W5）。留痕 `PRODUCTION_AUDIT_REMEDIATION_20261206.md`。

### F-03 · 自指盲区：`check_heldout_plus_attribution(False,False)` 恒放行 [DEBT]

- **任务描述**：检验"判别人≠自己"的持出集 + 归因判据能否真正区分缺陷。
- **Prompt / 触发**：本仓 R5 自主发现；R9 现场复核。
- **上下文**：判据自身也是本仓写的，存在自指盲区。
- **没通过的检查项**：无论输入如何，`check_heldout_plus_attribution(False,False)` **恒返回 `GDA.HELDOUT_PLUS_ATTRIBUTION`（放行）**——一个永远为绿的判据。
- **处置与本轮状态**：**至今一字未改**（自评 W1），作为首要软肋主动交给第三方评审攻 R3。出处 `SELF_ASSESSMENT_20261207.md` §2.3 W1。

### F-04 · 勘误行事故：账本文案被正则误判，selfcheck RED + 15 项失败 [REVERT]

- **任务描述**：向 append-only 账本写入勘误行。
- **Prompt / 触发**：逐字 Prompt 未留存；任务摘要为"§4S535 账本勘误落档"。
- **上下文**：账本节点正则按行首 `<!-- §4S\d+ -->` 识别节点。
- **没通过的检查项**：文案 `§4S535-FORMAT` 被节点正则**误识别为重复 ID**，连带 `selfcheck RED` + **15 项测试失败**。
- **处置与本轮状态**：改为不带章节标记的写法后恢复。属**本仓自身操作失误**，非逻辑回归（自评 §4.4）。

### F-05 · 统计漂移：工具与测试正则口径不一致 [DEBT]

- **任务描述**：全量 pytest 通过数的自动统计。
- **Prompt / 触发**：逐字 Prompt 未留存；任务摘要为"README STATS 刷新"。
- **上下文**：无空格写法 `7691passed` / `7734passed` 出现在文案中。
- **没通过的检查项**：工具正则用 `\s+`（要空白）、测试正则用 `\s*`（可无空白），**口径不一致**，导致统计数对不上。
- **处置与本轮状态**：按"改数据不放宽工具"处理（自评 §4.5）。

### F-06 · novelty 守卫双向失真（证伪实验）[REFUTED]

- **任务描述**：验证方向 novelty 守卫能否区分"真新方向"与"字面重复"。
- **Prompt / 触发**：审计 §2.4 自主设计的证伪实验，纯函数不写盘。
- **上下文**：守卫 = 方向文本命中标签本 → 标签集合 Jaccard 相似度 → 均值 ≥ 0.6 判收敛；方向文本由 LLM 自写。
- **没通过的检查项**：
  - **同义改写绕过**：原文 `sim=1.0 CONVERGED`（对），换一句说法"去外面找更多新鲜的一手材料来读" → **`sim=0.0 DIVERSE`（错）**，同一件事换个措辞即通过。
  - **假收敛**："重构 pytest 夹具"+"写康波估值备忘"之后提出第三件无关事，三者标签全落兜底 `general` → **`sim=1.0 CONVERGED`（错）**，三件毫不相干的事被判"同一口井"。
- **处置与本轮状态**：确认守卫只抓字面重复、抓不住语义重复；F4 已补披露字段 `verified_scope`，守卫语义层留债。出处 `SELF_EVOLUTION_AUDIT_20261207.md` §2.4。

### F-07 · 评估器 5 次自纠：字符串匹配把 docstring 误判越界 [REFUTED]

- **任务描述**：用评估器检查声明与实现是否一致。
- **Prompt / 触发**：逐字 Prompt 未留存；任务摘要为"能力评估自检"。
- **上下文**：早期评估器靠字符串匹配判越界。
- **没通过的检查项**：**5 次**把 docstring 里的声明文字误判为越界（检查手段自身出错）。
- **处置与本轮状态**：已自纠，固化为纪律"检查手段必须先证明自己没骗人"。出处 `CAPABILITY_EVALUATION_REPORT` §5、自评 §4.3。

---

## 2. 自学习 / 自进化 / 自组织（能力边界的失败）

### F-08 · 无人值守 126 次心跳：一步即停、约 55 次进化写入全丢弃 [DEBT]

- **任务描述**：让内核在 GHA 每小时触发下自主心跳与进化。
- **Prompt / 触发**：无单轮用户 Prompt，属常态化 CI（`.github/workflows/circadian_beat.yml`，每小时 UTC 37 分）。
- **上下文**：CI 调 `auto_seek=False`；内核按 L0 纪律不联网，必须等会话内 LLM 取料，CI 里永远等不到。
- **没通过的检查项**：11-25→12-07 共 **126 次心跳，`steps` 全部 = 1**；67 次判睡、59 次醒后 `paused_for_external=true`；内核版本 **7.5.0 × 125 从未自主变化**；SEEK 分支写死同一句方向常量；自检台账 **119 次中 56 次报 `SEVEN_DRIFT`、对应 56 个互异哈希**（约 55 次 `evolve()` 真实写入），随后被 workflow stash 丢弃——**净留存 0**。
- **处置与本轮状态**：审计确认为"无人值守下零留存"。用户已授权 F3（heartbeat 移出七件套）+ F2（CI 解耦）整改，见 `KERNEL_REBASELINE_20261207.md`。出处 `SELF_EVOLUTION_AUDIT_20261207.md` §2.2。

### F-09 · 212 条"进化提案"同毫秒批量、0 采纳 [REFUTED]

- **任务描述**：验证"进化提案"台账是否代表真实采纳的新方向。
- **Prompt / 触发**：审计 §2.5 自主核查。
- **上下文**：提案台账 212 条。
- **没通过的检查项**：全部 `status=proposed`、**全部同一毫秒（11-30 04:01:15.400159）批量生成**——实为遍历知识库给每条贴"提案"标签；**采纳 0**。`pdca_cycle` 自记"未降低漏网，已回滚""连续 1 轮无采纳，判定收敛；交人 0 项"。
- **处置与本轮状态**：确认为"派生自 KB 换标签"而非新生成；F6 部分满足（台账已有 `source_kind=knowledge_base`，不重复造轮子）。

### F-10 · 知识库冻结 + 67% schema 漂移 + 本地自感知陈旧 [DEBT]

- **任务描述**：检验内核长期记忆是否自主增长与复用。
- **Prompt / 触发**：审计 §2.6 自主核查。
- **上下文**：知识库 `knowledge_base_store.json`。
- **没通过的检查项**：507 条知识**最后写入 11-27 04:36Z，此后 10 天零回写**；本仓自审 `schema_drift 341/507`（67%）、`schema_clean 166`；经验复用 9 次、末次 11-27；本地 `base_status()` 认为基地只跳 15 次、末次 11-30，远端实际 **126 次、陈旧 111 次**。
- **处置与本轮状态**：列为 F9，依用户裁定**单独立项、本轮不动**。

### F-11 · 盲预测系统性偏负面：8 次落空 [REFUTED]

- **任务描述**：对判据/目标质量做盲预测，再由证据验证。
- **Prompt / 触发**：R2/R3 批量盲预测。
- **上下文**：盲猜目标是否有缺陷。
- **没通过的检查项**：**8 次落空，全部是"盲猜目标有缺陷、证据显示良好"**（系统性偏负面，非随机）。
- **处置与本轮状态**：固化为 `NPB`（negative-prediction-bias）探针，作为已知认知偏差。出处自评 §4.2。

---

## 3. 出域 / 权限 / 网络（推不上去、连不通）

### F-12 · GitHub 推送三路径实测受阻 [BLOCKED]

- **任务描述**：把 `START_HERE.html` 推送到 GitHub 公开仓。
- **Prompt / 触发**：用户纠正「你有 Github 的 token」，并追加「请先推送 github」（§4S244）。
- **上下文**：本仓有 `github-connector` skill 经 `get_token.sh` 注入 `GITHUB_TOKEN`（`ghu_` 开头 GitHub App user token），只读正常；仓级 permissions 显示 admin/maintain/push/pull/triage 全 true。token 全程只在变量引用、不打印不落盘。
- **没通过的检查项**：三条写路径全部真实失败——
  1. Contents API PUT 单文件 → **403 Resource not accessible by integration**；
  2. `git clone https(oauth2:token)` 浅克隆 → **GnuTLS -110 TLS 中断**；改 HTTP/1.1 + lowspeed 宽容 → **Operation too slow（<1000B/s 60s）**，32MB/579 文件大仓持续超时；
  3. Git Data 底层 `git/blobs` POST → **403 Resource not accessible by integration**。
  结论：写权限 403 与端点无关（integration 写入整体被封）；git 路径网络不稳。用户仓权限位 true ≠ App installation 对 contents 的写授权。
- **处置与本轮状态**：按 error_handling 纪律**三路径受阻即如实停手**，不再试第四条、不编造推送成功、不搜刮凭据。给用户可操作下一步（重新授权 / 改 PAT / 用户自推）。后由用户补 PAT（`ghp_` 格式）解决。出处 `SESSION_HANDOFF.md` §4S245。

### F-13 · 平台调度器在空沙箱唤醒失败 [BLOCKED]

- **任务描述**：用平台 automation 每小时心跳 + 日出唤醒内核。
- **Prompt / 触发**：逐字 Prompt 未留存；任务摘要为"平台调度器通道收敛"。
- **上下文**：17:00 平台调度器唤醒时落在空沙箱（无 `life_kernel`、`uploads` 空）。
- **没通过的检查项**：唤醒失败——坐实该调度器**不挂本 workspace**；改 cron 后首个整点 09:00Z 在延迟窗口内无 run。
- **处置与本轮状态**：用户裁决"只留 GHA 一条真通道"→ 删除平台 automation 16543377 + 16292043，平台侧归零；GHA `circadian_beat.yml` 保留。**未伪造节律状态**。出处 `SESSION_HANDOFF.md` §4S15/§4S16。

### F-14 · 两次 spawn 部分失败：拒绝第三次重跑 [BLOCKED]

- **任务描述**：异厂商 evaluator 评判（§111 第二集交叉确认）。
- **Prompt / 触发**：用户「给你 token，继续」一类授权；spawn 两次调用。
- **上下文**：Liquid AI 1.7B 第二集 reasoning 模型，max_tokens 太小易截断。
- **没通过的检查项**：attempt1(16000) → **P0 截断 / P1 无 judge / P2 ok**；attempt2(20000) → **P0/P2 截断 / P1 ok**。三条件无法同时产出完整 judge。
- **处置与本轮状态**：**绝不第三次重跑**（反复加 token = 调参到跑通 = Goodhart），保留两次失败留痕 + EXECUTION_LOG，缺 judge 不伪造、metrics=None。出处 `SESSION_HANDOFF.md` §4S112 区。

### F-15 · 跨厂商解释者交叉确认：一家 429 失败，封顶不宣布成功 [BLOCKED]

- **任务描述**：把单厂商证据升级为多厂商交叉确认。
- **Prompt / 触发**：用户「继续」（§115）。
- **上下文**：逐字节复用 §114 冻结输入与调用器，唯一变量=厂商。
- **没通过的检查项**：2/3 家成功且都 4/4，但**一家 429 失败**——按 prereg 失败分支封顶，裁决 `INTERPRETER_CROSS_INCONCLUSIVE`，不宣布"三家交叉确认"。初版 engine 还曾把 429 失败的 linter 计入导致误落 `CROSS_PASS`（确定性 bug，已修）。
- **处置与本轮状态**：分层记录"2 家一致 + 1 家失败"，不翻案。出处 `SESSION_HANDOFF.md` §4S115 区。

---

## 4. 指令 / 数据完整性事故

### F-16 · 大模型丢失三项指令 + 误判 token 不在本仓 [LOSS]

- **任务描述**：多轮指令的忠实执行与凭据存在性判断。
- **Prompt / 触发**：用户硬反馈原话：「**大模型丢失了我发送的三项指令，而且 github 的 token 本仓一直有。建议好好查查原因。**」
- **上下文**：会话切换导致上下文丢失；凭据实际一直在用户上传区（`/root/uploads/`），清单 `CREDENTIALS_MANIFEST.md`。
- **没通过的检查项**：①三项用户指令未能保持；②误判 token 不存在。两项均为**编排层失败，非判据失败**。
- **处置与本轮状态**：形成硬规则——**推送前必读 `/root/uploads/CREDENTIALS_MANIFEST.md`**；GitHub token 只经 shell 变量/文件在内存读取，不打印、不入仓。本轮推送已按此执行（§4S541push）。

### F-17 · 0 字节交接文件占位事故 [LOSS]

- **任务描述**：把第三方评审交接文件纳入推送。
- **Prompt / 触发**：用户「推送 github」。
- **上下文**：推送候选扫描发现本地 `THIRD_PARTY_REVIEW_HANDOFF_20261207.md` 是 **0 字节**。
- **没通过的检查项**：本地文件字节数 = 0，若直接推送会把**空文件**推上远端（远端 404 本不存在）。账本 §4S537 证实它应是自包含交接文件。
- **处置与本轮状态**：从上传区完整原件恢复（13067 字节，SHA8 `f983d84b25e6`，与 §4S538 审计被审字节一致）后再推，raw 直链回读 MATCH。出处本轮推送回执 §4S541push。

### F-18 · 远端字节对拍受网络截断（验证通道受阻，非内容不符）[BLOCKED]

- **任务描述**：推送后对关键文件做远端字节级回读验证。
- **Prompt / 触发**：内部验证步骤（无单轮用户 Prompt）。
- **上下文**：GitHub Contents API 大响应 + raw 直链，网络抖动。
- **没通过的检查项**：Contents API 回读 `IncompleteRead(read 621548, expected 658185)`；raw 直链前 3 个文件 MATCH 后遇 `TimeoutError`。
- **处置与本轮状态**：前 3 个关键文件（`kernel.py` 477081B / `baselines.json` 994B / 交接文件 13067B）**字节级 MATCH**；其余因网络中断，非内容不符——推送工具内部已对每个 blob 做 SHA 对拍 + `HEAD_MATCH`，字节无损可确认。如实记录通道受限，不谎称全部逐字节回读。

---

## 5. 汇总表

| ID | 失败类型 | 一句话 | 状态 |
|---|---|---|---|
| F-01 | REVERT | F1/F4/F5 整改撞地基锚，selfcheck 94→87 | 已回退；后经授权再基线启用 |
| F-02 | REFUTED | 权威态 P0 伪一致，两关键数字差 5399/5 轮 | 已降级 CONSISTENT_WITH_FRAGILE |
| F-03 | DEBT | 自指盲区判据恒放行 | 未改，交第三方攻 R3 |
| F-04 | REVERT | 勘误行被正则误判，RED + 15 fails | 已修文案 |
| F-05 | DEBT | 统计正则 `\s+` vs `\s*` 口径不一 | 改数据不放宽工具 |
| F-06 | REFUTED | novelty 守卫同义改写绕过 + 假收敛 | 补披露字段，语义层留债 |
| F-07 | REFUTED | 评估器 5 次自纠 | 已固化为纪律 |
| F-08 | DEBT | 126 次心跳全一步、55 次进化写入净留存 0 | 已授权 F2/F3 整改 |
| F-09 | REFUTED | 212 条提案同毫秒、0 采纳 | 确认 KB 换标签 |
| F-10 | DEBT | KB 10 天零回写 + schema 67% 漂移 + 自感知陈旧 111 | F9 单独立项 |
| F-11 | REFUTED | 盲预测 8 次全偏负面 | 固化为 NPB 探针 |
| F-12 | BLOCKED | 推送三路径 403/超时全阻 | 停手，用户补 PAT 后解 |
| F-13 | BLOCKED | 平台调度器空沙箱唤醒失败 | 删 automation，只留 GHA |
| F-14 | BLOCKED | 两次 spawn 部分失败 | 拒绝第三次重跑 |
| F-15 | BLOCKED | 一家 429 → 交叉确认不成立 | 封顶 INCONCLUSIVE |
| F-16 | LOSS | 丢失三项指令 + 误判 token 不存在 | 立硬规则（推送前读清单） |
| F-17 | LOSS | 交接文件 0 字节占位 | 上传区原件恢复后再推 |
| F-18 | BLOCKED | 远端回读网络截断 | 3/3 MATCH + 工具 SHA 对拍兜底 |

---

## 6. 维护纪律

1. **append-only**：新失败只追加条目，不回写既有条目；更正另起勘误节。
2. **一手取证**：每条必须有出处（章节/commit/报告名），无出处的不写；Prompt 无逐字留存的明确标注。
3. **不进判定**：本档案是证据库，不改变 verdict、不作为门禁输入、不消耗、不构成 L5 自证。
4. **失败不是羞耻**：主动拦下的失败（F-01/F-12/F-14/F-15）是纪律生效的正面证据，与真实缺陷（F-03/F-08）同等记录。
5. **终裁权在用户**：本仓不自封结论、不宣布整改完成、不宣布生产可用。

> 一句话：这份档案存在的意义，是让"绿灯"始终配得上一份同样详实的"红灯清单"——**能被证伪的绿，才是可信的绿。**
