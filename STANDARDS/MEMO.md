# STANDARDS/MEMO.md — 记忆规范（分层）

> 管辖：记忆写入、权威态、账本、跨会话连续性。一手源 `life_kernel/memory_governance.py`、`authoritative_state.py`、`LIVE_STATE_SNAPSHOT.json`、`SESSION_HANDOFF.md`。

## L0 · 红线（不可破）

1. **一手/二手分级**：一手证据（现场抽取/原文/SHA）才可进结论；二手转述只作线索、不背书。
2. **append-only 不回改**：账本 `SESSION_HANDOFF.md` 只 append 末尾，前 2400 行字节冻结；发现历史笔误用 append 勘误行，不改原行。
3. **现场抽取优先**：权威数字一律现场取，不复制散文值、不制造会过期的第二真相源。
4. **冻结面不可写**：权威态 `authoritative_state.json`（SHA 5f7a2584）只读；要新状态源就新建独立文件 + 对拍，不改原文件。

## L1 · 制度

- **权威态单一源**：`tools/status.py --state` 是唯一现场入口；`authoritative_state.check()` 做三方一致性（结构化 vs 现场 vs 快照）+ 负向自咬。
- **脆弱字段债务**：round/tests 从散文正则抽（`fragile_fields`），已由 `LIVE_STATE_SNAPSHOT.json` 机器化补偿；`CONSISTENT_WITH_FRAGILE` 视为通过但账要挂着。
- **单调增长语义**：append-only 台账行数只增不减属自然增长（live≥declared 放行），回退（live<declared）判 DRIFT。
- **记忆写入"少而精"**：洞见入 KB 要 addressable、可纠错、带 provenance；不塞流水账超长行；新借鉴独立目录。
- **删除提案化**：删除记忆/条目只生成提案交用户裁定，不擅自删（supersede 保留链、可回溯 as-of）。

## L2 · 操作（记忆写入标准动作）

1. 抽取：从机器可读一手源现场抽，SHA 留痕。
2. 核验：`authoritative_state.check()` 确认无漂移；六字段边界不变。
3. 写入：洞见写独立文件/KB，带证据锚点与 provenance；账本只 append 一行摘要。
4. 收尾：更新 `LIVE_STATE_SNAPSHOT.json`（round/tests 机器抽取）+ 重建 manifest。
5. 检索：按 `AGENT_CONVENTIONS.md` §3 分类定位，不全文扫描。

## 自检清单

- [ ] 权威态来自现场抽取、非复制散文
- [ ] 账本只 append、前 2400 行字节未变
- [ ] 一手/二手分级齐全
- [ ] 无第二真相源、无覆盖旧证据
- [ ] `LIVE_STATE_SNAPSHOT` + manifest 已更新
