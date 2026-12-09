# 出域取料→真实改进→留存验证链 实现交付（2026-12-08）

> 用户指令：「非常诚信。现在决定，打通"daemon 自主出域取料 → 产生新料 → 真实改进结构/策略 → 留存并验证"这条链——那需要实际联网凭证 + 放开取料通道 + 让改进脱离常量。」
> 承 A5-EGRESS-PROXY「真实出域取料需用户另行授权」——本轮即该授权。
> 承审计自评实证：daemon 台账每 tick `action=SEEK, drive=0.333333` 常量、无取料无改进，审计 L4 卡在"改进"环。
> 立场：不采信自述，只认可真跑取证；一手取证 → prereg 先锁 → 能力层实现 → 负向可证伪 → 全量验证 → 门禁对拍 → 推送前裁定。

## 0. 结论先行

**打通了"真实取料→新料→候选改进→留存"四环，daemon tick 的 action 由料决定、脱离 SEEK 常量。** 真跑证据：

| 环节 | 之前（审计自评） | 本轮真跑后 |
|---|---|---|
| 出域取料 | 无（daemon 不联网） | ✅ 真实从 arXiv 取回 2 条 entry（`2012.11510v1`/`2012.11638v1`），SHA256 可复核 |
| 新料 | 无（SEEK 常量） | ✅ 结构化 entry（id/title/摘要截断/内容SHA256） |
| 改进 | 无（SEEK 常量） | ✅ 不同料→不同 action（REFINE / CONSOLIDATE），候选落提案态 |
| daemon tick | `action=SEEK, drive=0.333333` 常量 | ✅ `action=REORIENT, drive=0.130833`（由真实料驱动） |
| 留存 | 仅常量台账 | ✅ 取料台账 + 提案台账 append-only，含 SHA256、无 token/正文全文 |
| 验证 | 仅结构自洽 | ✅ 负向可证伪（offline/越权域名/token入沙箱/注入升级/常量料均报 gap） |

## 1. 决定性诚实边界（先说清）

1. **真实取料 ≠ 真实有效改进**：改进是**候选提案态**，需用户裁定采纳，不自动写回 KB store；是否达审计 L4 由用户终裁，我不自封。
2. **kernel 零改动**：brain（kernel）仍不联网、不 spawn、ambient 恒 True；取料在 hands（daemon 侧）新增。
3. **出域受实测限制**：arXiv 公开 API 可达（真取回）；GitHub 未认证余额 0（需 PAT 内存注入）；HuggingFace 网络不可达——如实标注，不隐瞒、不伪造。
4. **token 边界**：PAT 仅按 sha12 `d8c6f7b78594` 从上传区定位、仅内存 header、不打印不入仓不入配置；取料台账只记 url/域名/SHA256/条目数，不记 token 与正文全文。
5. **六字段固定**：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`；判定三值、宪法三锁、七件套、盲区均未动。

## 2. 落地文件

| 文件 | 作用 |
|---|---|
| `life_kernel/constitution_amendment_a6.json`（sha8 `c849546e`） | 宪法 A6 修正案：授权限域出域、新料驱动改进、留存验证；独立不接三锁（同 A3/A4/A5 先例） |
| `life_kernel/egress_forager.py` | 受限只读取料引擎：allowlist 硬约束、凭证边界、留痕 SHA256、负向可证伪 |
| `life_kernel/improvement_engine.py` | 新料驱动改进引擎：action 由料内容决定、提案态、不写回 KB |
| `life_kernel/chain_orchestrator.py` | 全链装配 + daemon state_provider：让 daemon tick 由真实料驱动、脱离 SEEK 常量 |
| `svagent/egress_improvement_chain_probe.py` | 只读体检探针：核 A6/取料边界/改进非恒定/留存/daemon脱离常量，含负向注入 |
| `tests/test_egress_improvement_chain_20261208.py` | 专项测试 18 项 |
| `prereg_egress_improvement_chain_20261208.json` | 改动前锁定全部锚点（SHA `36287d2c…`） |

## 3. 架构：brain/hands 解耦下的四环

```
[外部 arXiv/GitHub]  ← 只读取料 allowlist + proxy 凭证边界
        │
        ▼
egress_forager  ──真实取回──▶  entries（id/title/摘要截断/内容SHA256）
        │                              │ 留痕：egress_fetch_log.jsonl（非七件套）
        ▼
improvement_engine ──料驱动──▶  候选提案（action 由关键词命中决定：REFINE/CONSOLIDATE/NEW/CATALOG）
        │                              │ 留存：improvement_proposals.jsonl（提案态，需裁定）
        ▼
chain_orchestrator ──state_provider──▶ daemon single_tick（action 由料驱动，非 SEEK 常量）
        │
        ▼
perpetual_daemon（复用 A4 内源驱力引擎，跑五步闭环）
```

**关键机械证据**：`chain_orchestrator.state_provider_from_chain()` 返回的 `unresolved_gaps` = 本轮提案数（真实料数），`direction_convergence` = 料驱动的 action 种类数——不再是纯常量；`perpetual_daemon.single_tick()` 用该状态跑出 `action=REORIENT, drive=0.130833`。

## 4. 验收（真跑）

- 取料引擎 selfcheck 12/12、live 全绿；**真实联网取回 2 条 arXiv entry**。
- 改进引擎 selfcheck 11/11、live 全绿；两条不同料产出 REFINE/CONSOLIDATE 不同 action。
- 编排器 selfcheck 8/8、live 全绿；daemon tick `action=REORIENT`（非 SEEK）。
- 探针 selfcheck 10/10、live 全绿；A6 SHA 漂移/越权域名/常量料/离线 均被负向检出。
- 专项测试 18/18 全绿；全量 pytest 与门禁对拍见文末记录。

## 5. 待裁定

- **候选改进提案是否采纳**：本轮只落提案态，不写回 KB、不进判定；采纳与否由你裁定。
- **生产 daemon 是否切换到 chain provider**：本轮机制已接通并真跑验证；是否把常驻进程从 default_state 切到真实取料 provider（会持续联网取料），由你裁定——这关系到"7×24 真实改进"的最终形态。
- **是否推送 GitHub**：所有改动在本地，推送前重读凭据清单、token 仅内存。终局裁定权在你。
