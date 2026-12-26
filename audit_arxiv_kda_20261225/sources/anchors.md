# 逐字锚点（arXiv:2612.38337v1 一手 HTML 摘录，非全文）

> 来源：https://arxiv.org/abs/2612.38337  ·  HTML 全文 https://arxiv.org/html/2612.38337v1
> 标题：KDA: Kernel Design Agents；Submitted on 23 Dec 2026；23 位作者（Dongyun Zou 等）
> 一手 HTML `abs.html` SHA256 `babc327d…`、`html_v1.html` SHA256 `7058cc07…`；归一化语义文本 `html_v1_normalized.txt` 67328 字符；28/28 锚点逐字节回验通过。
> 取证工具演进（判据自咬）：行级 get_text 18/28（内联代码/链接插换行）→ 段落级 24/28（内联 em/code 前后空格）→ 内联无分隔拼接 + 标点前空格归一 28/28；A06 抄录首字母大写与原文小写不符，按逐字纠正，不放水。

- **A01 [递归改进愿景]**：Tokens write faster kernels, and faster kernels produce more tokens.
- **A02 [三教训之一]**：implementation is cheap, but definition and evaluation are precious
- **A03 [任务契约四要素]**：Each optimization target in KDA is a self-contained task contract with four parts: a reference implementation, representative workloads, shape and layout bounds, and per-output acceptance criteria.
- **A04 [同一隔离裁判与隐藏留出]**：All tasks, whether serving-derived or standalone, run through the same isolated judge, hidden holdout tests, and timing-perturbation checks.
- **A05 [逐输出类型验收]**：For multi-output kernels, each output tensor uses a check matched to its type: element-wise
- **A06 [CPU-only 容器与两命令]**：each coding agent runs inside an isolated CPU-only container.
- **A07 [调度外置省预算]**：Moving GPU scheduling out of the agent container saves agent context and token budget.
- **A08 [不可争用与不可触达]**：Agents no longer write custom GPU schedulers or harnesses, cannot contend with peers on shared devices, and cannot touch evaluation files or scores.
- **A09 [submit 仅送内核文件]**：submit packages only the candidate kernel files and sends them to a frozen, read-only judge for independent verification and timing.
- **A10 [五阶段首红短路]**：Every submission enters a five-stage pipeline (Figure
- **A11 [前三阶段详细诊断]**：Stages 0–2 run static AST and file-whitelist checks, a fast smoke test, and the public and synthetic stress suite.
- **A12 [第三阶段仅返通过失败]**：Stage 3 runs private holdout workloads and secret-seeded inputs unseen by the agent, returning pass or fail only so agents cannot probe hidden tests.
- **A13 [同设备活基线重跑]**：Passing submissions reach Stage 4, where the judge times the candidate via CUDA-graph replay on a clean GPU against a live baseline rerun on the same device and records the score in a read-only log.
- **A14 [防输入缓存与图外作弊]**：Stage 4 also guards against timing cheats: it runs the candidate on fresh inputs before timing to block input caching, then overwrites the captured input buffers with perturbed values and replays the same CUDA graph.
- **A15 [代码定义工作流边界]**：The Python script controls everything outside an agent turn: which model, reasoning effort, and permissions each agent gets, what deterministic checks and read-only review gates run between turns, and when hard time, cost, or token limits stop execution.
- **A16 [阶段边界新评审者]**：At every phase boundary, a fresh read-only reviewer using a different model checks the outputs and allows bounded fixes before the workflow moves on.
- **A17 [Ralph Loop 无对话历史]**：The Ralph Loop carries over no dialogue history at all.
- **A18 [磁盘证据保留]**：Verified kernels, profiling logs, and judge scores stay on disk while stale conversation history is dropped.
- **A19 [独立内核不等于安全服务]**：Faster standalone kernels do not guarantee safe or faster serving: a kernel can fail on real model weights, break CUDA-graph replay, trigger silent fallbacks, or slow down neighboring operators.
- **A20 [验证 intake 溯源与静态检查]**：In intake, the workflow verifies each candidate’s judge record and file hash, then statically checks launch safety, stream usage, and synchronization before running on GPUs.
- **A21 [默认关闭与配对对比]**：In a short pilot, it wires approved kernels behind off-by-default flags, tests live multi-rank dispatch on real weights, checks numerical accuracy against both the stock engine and a recipe-faithful reference, and tests CUDA-graph replay and fallback paths.
- **A22 [四态决策与回滚签字]**：then restores stock routing and writes a decision report (verified, accept, reject, or inconclusive) along with the reversible diff and rollback plan for human sign-off.
- **A23 [技能按 GPU 代际分离]**：Because these limits change across generations, we keep separate hardware skills for Hopper
- **A24 [精简技能优于全手册]**：Adding the full manuals hurts performance on all four tasks and drops the geometric mean by
- **A25 [手册查询与内联汇编代价]**：In the session and judge logs, agents queried the PTX manual 789 times compared to 28 times for the CUDA guide, and newly added inline
- **A26 [锚定实测硬件上限]**：Optimization targets come from measured microbenchmark peaks rather than datasheet specs or the current kernel’s instruction count.
- **A27 [冷启动停顿被误判]**：Agents dismissed inference-time JIT compilation and cuBLASLt lazy loading seven times as under 0.4% impact because warmed-up local runs hid first-pass pauses.
- **A28 [功率上限优先于额外重叠]**：Under H200’s 700 W board cap, extra side streams that helped on single-GPU tests gave zero or negative gain inside the full engine.
