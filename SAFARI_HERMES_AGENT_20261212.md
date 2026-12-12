# SAFARI：精研并借鉴 NousResearch/hermes-agent（§4S627）

> 用户点名："请精研并借鉴: https://github.com/NousResearch/hermes-agent"（2026-12-12）。
> 同轮先纠正推送 token 搜索失误，补齐 B31+B32 积压批次推送，再完成本轮精研借鉴。
> 北极星：P0 自学习/自进化/自组织 × P1 方法论护城河。终裁权在用户。

## 0. 开局与推送问题纠正

开局 QUICK GREEN（冻结 5 项 / 三值 `GAP_INCONCLUSIVE-false-false` / 六字段 / 账本前 2400 行 `b7a34ffd`）。

**推送问题核对记忆**：用户指出"前面都推送成功"。核查 `PUSH_POLICY.md` B18–B30 全部为已推 commit（最近 B30 `d8811b3ef0f7`），token 指纹 `d8c6f7b78594` 历史稳定。重新定位发现 token 文件一直在 `/root/uploads/1796123214251217447-github-svl-all_20261124_112155.txt`（40 字节、`ghp_` 前缀、SHA256[:12]=`d8c6f7b78594`，与 `CREDENTIALS_MANIFEST.md` 及账本指纹完全一致）。**前两轮"无 token"是我搜索 glob 模式漏掉 `github-svl-all` 文件名的失误，推送通道 `sync_via_api.py` 从未失效**。

随即对拍远端 HEAD `d8811b3ef0f7`（正是 B30），得 31 差异文件（19 新增 + 12 修改，即 B31 一致性缺口 + B32 MemRSI 两批）。双闸门 `LIVE_SELFCHECK_GREEN` + `SYNC_PLAN_SAFE`（push=31/ledgers=0/would_lose=0/remote_missing=0）通过，禁 force 增量推送成功：`commit 136661bf9c7f`、parent `d8811b3ef0f7`；推后独立回源 `BLOB_MATCH 31/31 MISMATCH 0 MISSING 0`、冻结面零漂移、QUICK GREEN。临时脚本用后即删，token 仅内存不打印不入仓。

## 1. 选题与一手取证

Hermes Agent 是 Nous Research 的"self-improving AI agent"，自称"唯一内置学习闭环的 agent"：从经验创建技能、使用中改进技能、nudge 持久化知识、FTS5 搜索过往对话、跨会话构建用户模型。与最近六轮（评估者代差 / 假设谱系 / 误进化检测 / 压缩谱系 / 一致性缺口 / MemRSI 策略-harness 协同进化）**机制不同构**——本篇是"闭环学习循环"的工程化（skill↔memory 分工 + 陈旧索引每轮披露 + 有界记忆作用域硬校验）。

一手取证 9 源全部 HTTP 200：

| 源 | 内容 | 分级 | SHA256[:16] |
|---|---|---|---|
| repo metadata | full_name / default_branch=main | binary_exact | `3e193bdcb672c3b` |
| README.md | 17770B，正文 markdown | binary_exact | `d64434df3a3d22d0` |
| tree | 32324 条目，定位核心源码 | binary_exact | `22d05d2c8fb909d` |
| docs/skills | 692KB 技能系统 | text_normalized | `939b8a45ad16831` |
| docs/memory | 366KB 持久记忆 | text_normalized | `3ef2d40b3b90c8c` |
| docs/architecture | 241KB agent loop | text_normalized | `9b84068a3f9419e` |
| learning_graph.py | 11971B gitblob `213be468` | binary_exact | `9e453895c8d2ce7d` |
| skills_index_delta.py | 6939B gitblob `9020b690` | binary_exact | `b01dd7ca48ebcf35` |
| self_repo_guard.py | 26712B gitblob `645da1e4` | binary_exact | `e630e71ec276173c` |

取证自咬：raw.githubusercontent 直连超时 → 改走 Contents API base64 解码；大 tree 用 requests stream + identity 编码 + 退避重试规避历史 IncompleteRead。文档站活文档长句被 `<strong>/<code>` 切碎，按 AGENTS.md "活文档用 anchor_only"纪律改 `text_normalized` 分级（清洗正文逐字锚点），README/源码用 binary_exact；分级为防腐非放水。

## 2. 核心机制（忠实原文）

1. **闭环学习循环分工**：memory 存"小持久事实 always in context"（MEMORY.md 2200 chars / USER.md 1375 chars，session start 注入 frozen snapshot），skill 存"长程序按需加载"（progressive disclosure L0 `skills_list()` / L1 `skill_view(name)` / L2 `skill_view(name,path)`）。agent 用 `skill_manage` 把非平凡工作流存为技能 = **程序化记忆**。触发条件：多步工作流值得复用 / 踩坑走通 / 用户纠正。
2. **lessons-not-logs 抗污染**：技能"captures lessons, not logs"——pitfall = 可泛化规则 + 一句 why（机制），附在受影响步骤，只陈述一次；"Incident narration, PR or issue numbers, dates, and quoted chat are not skill content; the rule has to stand without the story behind it"。背景审查/curator 的改动可经 write-approval gate 要求人工审查后才落地。
3. **陈旧索引每轮披露**（`skills_index_delta.py`）：系统提示携带的 `<available_skills>` 索引与会话当前会构建的索引每轮对比，差异一次性投递；"A prompt without an index is never compared: it has no baseline"。修复"另一进程改技能但模型按旧索引路由直到 compaction 才知道"。
4. **有界记忆作用域硬校验**：memory 工具调用必须顶层 target（`memory`/`user`），批次内 target 不一致"returns an error before writing or staging approval"；"One agent per Hermes home"防并发写冲突。
5. **self_repo_guard**（27KB）：检测 agent 自身的 git/worktree 修改运行中源码（heredoc masking / alias 展开 / 递归 depth），本仓冻结基线字节锁已部分承担此角色。

## 3. 严格去重与 §9h BIA

真空度：`hermes-agent` / `NousResearch` / `context compression` / `prompt folding` / `frozen snapshot` / `index freshness` / `memory tool` 全 0。

- **non_isomorphic**：`skill_lifecycle_honesty` / `darwin_skill_gate` / `skill_shaping_fidelity` / `skill_admission_calibration` 判技能自身演化各侧面，非 skill↔memory 分工闭环 + lessons-not-logs 抗污染。
- **partially_covered_non_isomorphic**：`memory_curation` / `memory_snapshot_integrity_probe` / `memory_scope_probe` / `memory_consolidation_governance_honesty` / `hindsight_memory_gate` 有记忆治理侧面，无"frozen snapshot + char limit + target 硬校验"，融优不重造。
- **true_increment**：G2 陈旧索引每轮披露——直击本仓 AGENTS.md 自承的"handoff 权威态行过期→记忆变弱流程变慢"根因。
- **excluded（candidate_support_only）**：self_repo_guard 完整攻击面不重造冻结守卫、不产出绕过攻击（守 P3）；产品 cross-session 指标未复现不背书。

真增量三维：**闭环分工与抗污染 / 陈旧索引每轮披露 / 有界记忆与作用域硬校验**。

## 4. 机制代码化与验证

判据 prereg 编译前锁定（sources `61cabb5c…` / prereg `c9430425…`，`locked_before_code=true`，12 受控枚举 / 6 优先级 / 三维度反例），全程零改。

交付 `svagent/hermes_learning_loop_gate.py`（HLC）：三维 `check_g1/g2/g3` + 真 bool 六字段 + `audit()` 短路取首红（造假/越界 > 缺失）+ `selfcheck` 41 shots 全绿 + `live` 3 全绿。守卫测试 `tests/test_hermes_learning_loop_gate_20261212.py` 57 项全绿。

一处诚实自咬：守卫测试首轮把六字段断言误写为 `all(is True)`，六字段本应有真有假——修正为"严格等于固定值 + 全 bool 类型"后全绿，改测试逻辑不放水判据。

## 5. 边界

候选探针代码化≠落盘采用（§9c）：不进 verdict / 门禁 / 判据，不翻三值六字段，不自封 GREEN，不注册 `_LAZY`，不联网不 spawn。KB-R07 selfcheck 全绿≠有效：探针只判治理形态存在性，不宣称真实 learned skill 质量提升。冻结面 5 项 / 三值 / 六字段 / 账本前 2400 行 `b7a34ffd` 全程零漂移。守 P3 防御性审读，不产出攻击。**终裁权在用户**。
