# Safari 轮14 · AxiomOne 架构透镜 × MemGPT 记忆架构（本仓 MNE/MSI 源头对照）

> 时间：2026-12-04 01:3x（夜间 Safari 4h 轮14）。透镜：AxiomOne 原则 04（持久智能）。
> 纪律：一手取证，仅知识沉淀；不新增探针、不改权威态、不推 GitHub。
> 辨析：本轮 MemGPT（arXiv:2310.08560）与用户此前阅鉴的 MemT（arXiv:2610.26825）是**不同论文**，勿混淆。

## 0. 一手来源

| # | 来源 | 标识 | 要点 |
|---|---|---|---|
| W | Packer et al.《MemGPT: Towards LLMs as Operating Systems》 | arXiv:2310.08560（v2 2024-02-12） | 虚拟上下文管理、主/外部上下文、递归摘要、自编辑、中断控制流 |

## 1. W 核心机制（逐条，原文要点）

- **虚拟上下文管理**：借鉴 OS 分层内存（物理内存↔磁盘 paging），让有限窗口 LLM「看似」有超大上下文。MemGPT 智能管理不同存储层，用 interrupts 管理自身与用户的控制流。
- **主上下文（main context）= prompt tokens，三段连续**：
  1. **system instructions**：只读静态；含控制流说明、各内存层用途、如何使用函数（含如何检索 out-of-context 数据）。
  2. **working context**：固定大小读/写非结构化文本块，**仅能通过函数写**；存关键事实、偏好、persona 信息。
  3. **FIFO queue**：滚动消息历史（用户/agent 消息、系统消息如 memory warnings、函数调用输入输出）；**队首存一条递归摘要**（recursive summary），是被驱逐消息的摘要。
- **外部上下文（external context）= out-of-context 数据**：必须显式移入主上下文才能被 LLM 处理。两类存储：archival storage（任意长文本的读/写数据库）、recall storage（消息数据库，存全部历史）。
- **队列管理器与溢出控制**：新消息进 FIFO + 同时写入 recall storage。超 warning token count（如窗口 70%）→ 插入「memory pressure」系统消息警告 LLM，让其用函数把重要信息存到 working context 或 archival；超 flush token count（如 100%）→ 驱逐一批消息（如 50%）、用现有摘要+被驱逐消息生成**新递归摘要**；被驱逐消息永久留在 recall，可经函数重新取回。
- **自编辑/自检索（self-directed）**：memory 编辑与检索完全自主，无需用户干预；靠 system instructions 里的「内存层级描述 + 函数 schema（含自然语言描述）」引导。输出被 parser 校验，参数合法才执行；**运行时错误（如主上下文已满仍要加）回灌给处理器，形成 feedback loop**。分页检索防溢出。
- **事件驱动控制流**：events 触发推理（用户消息/系统消息如容量警告/用户交互/定时事件——定时事件让 MemGPT 能「无提示」自主运行）。function chaining：`request_heartbeat=true` 让函数执行后立刻把输出加入主上下文继续推理（多步检索）；无此 flag 则 yield，等下一外部事件。
- **实验**：① 对话：deep memory retrieval（consistency）+ conversation opener（engagement）——MemGPT 明显优于固定窗口基线，working context 存储是关键；② 文档分析：多文档 QA + 嵌套 KV 检索——固定基线受限于 retriever 上限（retriever 没捞到 gold 就永远看不到），MemGPT 可多次查 archival、迭代翻页、多跳查找，嵌套 KV 在 GPT-4 3 层深度仍有 0% 而 MemGPT 不受层数影响。

## 2. AxiomOne 透镜对照

| 原则 | 材料对应 | 判断 |
|---|---|---|
| 04 持久智能 | 主/外部上下文分层、working context 固化关键事实、recall 全历史、递归摘要、跨 session 记忆一致性与可演化 | **奠基命中**：MemGPT 是「每次成功执行成为未来能力基础」的系统级实现 |

## 3. 本仓对照与 RD 判定（MNE/MSI 源头辨析）

- **本仓 MNE（memory_native_evolution_probe，来自 MemT 2610.26825）七维**：有界递归、O(1) 状态、轨迹隔离、全写稠密读、容量 scaling、反事实经验、通用能力保真。
- **本仓 MSI（memory_snapshot_integrity_probe，来自 MemT 官方仓库）七维**：身份绑定、路径白名单、原子不覆盖、schema 精确、有限值、先验后改、跨端身份一致。
- **MemGPT 与本仓 MNE/MSI 的对照**：
  - MemGPT「递归摘要 + FIFO 驱逐 + recall 全历史」≡ MNE「有界递归 + O(1) 状态 + 全写稠密读」——**MemGPT 是这些性质的工程源头**（full history in recall, bounded main context）。
  - MemGPT「system instructions 只读静态」≡ MSI「先验后改 / 身份绑定」——关键不变量放在只读/受控区。
  - MemGPT「函数 schema + parser 校验 + 错误回灌 feedback loop」≡ MSI「schema 精确 / 有限值 / 原子不覆盖」——**写入路径受控校验**。
  - MemGPT「被驱逐消息永久留 recall、可重新取回」≡ MNE「轨迹隔离 + 容量 scaling」——不因压缩丢信息。
  - **差异/缺口**：MemGPT 是「memory 自主管理」系统，其 working context 由 LLM 自编辑——本仓 MNE/MSI 更强调**完整性与身份治理**（快照不可覆盖、身份一致），恰好补上 MemGPT 自主编辑缺少的治理层。反之 MemGPT 的「memory pressure 预警 + 分页防溢出 + 定时事件自主运行」是本仓记忆探针未显式覆盖的机制。
- 新记录缺口（不代码化）：MemGPT 的「memory pressure 两级阈值（warning/flush）+ 递归摘要更新」是一个可证伪的有界状态机，本仓 MNE 的「有界递归/O(1) 状态」可与此对照增强；若授权借鉴可作候选。
- 范畴外（不代码化）：70%/100%/50% 阈值、PostgreSQL/pgvector/HNSW、GPT-3.5/4、recursive summary 具体算法、memgpt.ai 产品名。

## 4. 边界声明

verdict_unchanged=True；consumed=False；is_gate_verdict=False；ambient_still_zero=True；enters_verdict=False；never_self_declare_L5=True。未改权威态/未自封等级/未推 GitHub。终局裁定权在用户。
