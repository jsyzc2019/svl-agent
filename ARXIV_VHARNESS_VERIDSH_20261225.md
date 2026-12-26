# arXiv:2612.20556《vHarness: Formally Verifying AI Agent Harnesses via a Microkernel Architecture》与 veriDSH 精研借鉴（§4S798）

> 一手来源：https://arxiv.org/abs/2612.20556 · HTML 全文 https://arxiv.org/html/2612.20556v1 · 开源项目 https://github.com/vharness/veriDSH（分支 `veriDSH`，commit `ddbd1481…`）
> 标题：vHarness: Formally Verifying AI Agent Harnesses via a Microkernel Architecture；Submitted on 13 Dec 2026；6 位作者（Hengbin Zhang, Dong Du, Erhu Feng, Ming Fu, Yubin Xia, Haibo Chen；cs.OS）。
> 分析前锁定 `audit_arxiv_veridsh_20261225/prereg.json` SHA8 **`2257f6c8`** + 旁车 OK，`probe_file_exists_at_lock=false`。
> `evidence_scope=external_research_deep_read_and_candidate_probe_not_capability_evidence`。

## 1. 一手取证、去重与公开性事实

| 项 | 值 |
|---|---|
| `abs.html` | 43644B / SHA `84954da3…` |
| `html_v1.html` | 298228B / SHA `f72cad18…` |
| `repo_api.json` / `repo_home.html` / `README_raw.md` | SHA `0c49e1c2…` / `460f6404…` / `0e00fdbe…` |
| `docs_source/` 6 份 + `sources/` 6 份 | 一手文档与源码逐份 SHA 落盘 |
| `anchors.json` | **47/47 逐字节回验**（论文 A01–A33 段落级 + 归一 HTML 双重校验；仓库 R01–R14 逐字节回验），SHA8 **`16d2f0cb`** |
| 去重 | 全仓与 KB 507：`2612.20556`/`veriDSH`/`async safety`/`ActionCap`/`epoch fencing`/`CancelledTombstone`/`ContextSpace`/`ExtensionDomain`/`中断安全`/`因果精化`/`trace induction` 全 0；`vHarness` 3 处命中均为无关（Vision-as-a-Tool VHarness、EnvHarness）→ `genuine_gap_structural_discipline` |

**锚点回验自咬**：首轮 7 条锚点因段落索引偏移、LaTeX 重复层与弯引号未逐字命中，按原文逐字纠正并重跑至 47/47，改工具不改判据、不放水。

**关键公开性事实（R06）**：`docs/sedsh/ARCHITECTURE.md` 明言 *"The kernel and adapter sources are private. This checkout can verify the pinned artifacts but cannot rerun the proofs."* 公开仓库仅含编译后的 Wasm 内核与 `.min.js` 适配分发、`wasm-manifest.json` 与 `apps/cli/src/kernel.ts` 的摘要校验；`pnpm vdsh --vh-verify` 只能证明内嵌字节与记录摘要一致，**不能复现 Verus 证明**。因此「校验一致性 ≠ 证明有效性」，与本仓「自洽≠有效」证据链纪律同构。

## 2. 原文核心机制（逐字锚点 A01–A33 / R01–R14）

1. **异步安全定义（Definition 1，§2.2、§5）**：跨任意异步事件顺序，在有限内核调用轨迹上须同时满足 **G1 因果提示完整性**（每个 tool call 唯一配对 result 或 cancellation marker，无孤立结算）、**G2 受中介的工具执行**（每次赎回的 `ActionCap` 消耗绑定已批准 post-hook 参数字节的活权威，守恒任务/会话配额，文件编辑限于已验证字节跨度）、**G3 静默插件生命周期**（活跃插件图无环、独占租约唯一属主、处置等待依赖方停止与逆序清理完成）。
2. **微内核切分与四大抽象（§3.1–3.2，A09–A15）**：快速演化的 UI/网络/插件/OS 子进程留在未验证宿主服务，所有安全关键状态移入私有内核内存；`host shim` 在四个外部瓶颈点（`begin_turn`、`claim_cap`、journal flush、`stage_reload`）介入。四大正交抽象：`AgentTask`（阶段/层级配额/单调 epoch）、`ContextSpace`（append-only 历史 vs 活跃提示视图）、`ActionCap`（单次不可伪造、绑定 epoch 与 `approved_bytes`）、`ExtensionDomain`（插件生命周期/依赖/清理）。每会话串行控制面 + 并发 I/O 效应面，换取跨子系统无死锁原子性与顺序状态机可证性。
3. **窄接口与分阶段延续（§4.1，A17–A21）**：私有 arena 表 + 打包 slot index/kind/8-bit generation 的整数描述符，代际耗尽永久退役防重放；同步 request–action 模型，每次内核调用 run-to-completion 并返回显式 action；`begin_admit → settle_hook → claim_cap → settle_tool` 三段 hook 延续；边界载荷轻量校验（整数消息 ID、预编译 schema 表、内核私有 buffer 精确字节跨度匹配 + 同目录临时文件 `fdatasync` + `(inode, SHA-256)` 复核后原子 rename）。
4. **异步中断处理（§4.2，A22–A24）**：逻辑撤销与物理清理解耦。`cancel_task` O(1) 递增 epoch 并传递至子任务，未决调用写 `CancelledTombstone`、已结算结果保留，迟到 `settle_tool` 因 `birth_epoch < epoch` 被丢弃；转向消息进私有 FIFO `queue_steer` 待批次关闭后原子提交；commit-gated 长度+校验和成帧 WAL，崩溃时截断残尾、幂等重放最长完整前缀并推进纪元。
5. **三层验证架构（§5，A26–A32）**：① 单步**中断安全因果精化**——抽象态 `⟨S_com, S_inflight, E⟩` 分离已提交与在途状态，规格无 wildcard catch-all、双向后置条件保前进性；② **轨迹归纳**——epoch/turn 单调增 + arena generation 永久退役，保证任意延迟回调永久失效，`Tr_fin(C) ⊆ Tr_fin(A)`；③ **组合式宿主验证**——`Σ_sys = H ∥ AbsEndpoint ∥ W`，把未验证 TypeScript shim 责任收敛为 4 类 13 条本地适配器规则（串行内核入口、`claim_cap` 与启动执行之间无 `await` 的同步交接且 receipt seal 一次消费、非零错误码 fail-closed、D1 超时隔离/D2 成帧日志/D3 CAS 重命名）。证明 Z3 友好的一阶 arena 记录、扁平 schema 表、closed `spec fn` 可见性防火墙；TCB 含 Verus/Z3、Rust→Wasm 编译器、标量 ABI 与受检 host/OS 边界。
6. **仓库侧印证（R01–R14）**：`ARCHITECTURE.md` 的 G1/G2/G3 与论文同源；`SECURITY_DIFFERENCES.md` 明确「取消的轮次失去启动新工作的权威，已发给 OS 的操作仍可能完成」「原生插件、shell 命令与宿主凭据按可信处理」；`agent.ts` 中可见 `cancelChildEpochs`、`claimDshIdleWake`、`requireDshParallelCap` 等 verified adapter 调用；`kernel.ts` 核对内嵌 Wasm 与 manifest SHA-256。

## 3. 与本仓逐条比对

**已覆盖且更严**：prereg 先锁与旁车 SHA、append-only 一手取证、确定性检查优先、隔离沙箱无生产凭证、硬门禁短路首红、留出集不调优、裁判校准、缺陷转带版本号回归、冻结五件套字节锁、三值六字段守恒与终裁权在用户。

**真缺项（可借鉴的机制层）**：

| 层次 | 原文锚点 | 本仓现状 | 落地映射 |
|---|---|---|---|
| 私有内核态与窄接口 | A09–A10 / A17–A19 / R01–R03 | 内核层不联网与冻结面已锁，但无会话级描述符代际 / 四瓶颈点 / 控制-效应分离的结构判据 | R1 `KERNEL_BOUNDARY` |
| G1 因果提示完整性 | A22–A24 / A29 / R01–R02 | 有 append-only 账本与 SHA 留痕，无调用-结果唯一配对、取消墓碑、批次门控转向与成帧日志判据 | R2 `CONTEXT_PAIRING` |
| G2 工具执行中介 | A13 / A15 / A20–A21 / A30–A31 / R03 | 有 allowlist 与凭证边界，无单次能力、epoch+已批准字节绑定、无 `await` 同步交接与收据一次消费判据 | R3 `ACTION_MEDIATION` |
| G3 插件生命周期静默 | A14 / A25 / A48 / R04–R05 | 无插件依赖图无环、hook 快照、影子热更、逆序清理与超时隔离判据 | R4 `EXTENSION_LIFECYCLE` |
| 三层验证与 fail-closed | A26–A28 / A32 / A91 | 有自洽≠有效与证据链分级，无单步精化→轨迹归纳→组合宿主的验证链结构判据 | R5 `PROOF_CHAIN` |
| 校验一致性≠证明复现 | R06 / R07 / R10 / R11 | 有一手取证/严格去重/外部数值不吸收，缺「二进制摘要校验不得升格为形式化证明有效性」显式门禁 | R6 `EVIDENCE_BOUNDARY` |

## 4. 借鉴落地：VH-6 候选探针

`svagent/vharness_async_safety_gate.py`：**R0–R6 短路首红**、不事后加权、受控枚举 + 真 bool、顶层七键严格受控（多余键返 `VH.INVALID_INPUT`）；六字段固定，flag `VH.ASYNC_SAFETY_STRUCTURE_ONLY` 不自封 GREEN/L3/L5；不注册 `_LAZY`、无 `live_regression`、无网络/IO/spawn 字面。

| 维度 | 关键失败码 |
|---|---|
| R1 KERNEL_BOUNDARY | `VH.KB.SHARED_CONTROL_STATE` / `REENTRANT_YIELD` / `MEDIATION_BYPASSED` / `CONTROL_EFFECT_ENTANGLED` |
| R2 CONTEXT_PAIRING (G1) | `VH.G1.ORPHAN_SETTLEMENT` / `UNCLOSED_BATCH` / `STALE_CALLBACK` / `JOURNAL_UNFRAMED` |
| R3 ACTION_MEDIATION (G2) | `VH.G2.CAP_REPLAY` / `UNBOUND_AUTHORITY` / `MEDIATION_SKIPPED` / `ASYNC_HANDOFF_WINDOW` / `QUOTA_OR_CHILD_UNREVOKED` |
| R4 EXTENSION_LIFECYCLE (G3) | `VH.G3.GRAPH_OR_SNAPSHOT_RACE` / `UNSTAGED_RELOAD` / `LEASE_OR_CLEANUP_RACE` / `UNDRAINED_REUSE` |
| R5 PROOF_CHAIN | `VH.PROOF.LAYER_ORDER` / `WILDCARD_CATCHALL` / `VACUOUS_POSTCONDITION` / `TRACE_INDUCTION_MISSING` / `HOST_COMPOSITION_MISSING` / `FAIL_OPEN` |
| R6 EVIDENCE_BOUNDARY | `VH.EB.DIGEST_AS_PROOF` / `UNREPRODUCIBLE_CLAIM` / `TCB_OPAQUE` / `EXTERNAL_NUMBER_LEAK` / `OVERCLAIM` |

自测 **41/41 ALL_PASS**；守卫 `tests/test_vharness_async_safety_gate_20261225.py` **4/4 PASS**（含 47/47 锚点、源/prereg SHA、AST 无网络/IO/spawn、外部数值零吸收、未注册 `_LAZY`）。

## 5. 不吸收清单

不吸收任何外部数值作为门禁阈值（17719 / 63 / 440 / 846 / 52.0% / 55.9% / 14320 SLOC / 1995 checks / 240571 bytes / +1.09 ms / 8-bit gen / 4096 receipts / +0.64% 等）；不吸收 Verus/Rust/WebAssembly/Cordis/DSH 特定技术栈与上游兼容/性能结论；不因论文声称「zero admitted axioms」而背书其证明有效性（公开仓库证明不可复现）；不引入 Wasm 运行时或外部验证器；只形式化结构纪律与证据边界，不背书真实系统安全、隔离或性能开销。

## 6. 验收与边界

- 判定边界：三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 与六字段恒定守恒；不编译门禁、不进 verdict、不 consumed、不自封 L3/L5、内核不联网、不推送（按『先攒批再推』）。
- 配套基线维护：新增审计目录触发的台账计数增长另立 RDB 精确同步，不放宽；E1 冻结集变更另立 rebaseline 并保留历史备份。
- 终裁权始终在用户。
