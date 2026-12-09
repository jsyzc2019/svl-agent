# Harness Adapters 深读与借鉴沉淀（2026-12-08）

> 边界：本轮只把博客中**本仓判据族尚未覆盖的可操作结构纪律**固化为只读探针 + 测试 + 知识；不改权威态/门禁/判定/daemon runtime，不实现真实 LoRA 训练，不推送。终局裁定权在用户。
> prereg：`prereg_harness_adapter_20261208.json`，SHA `73d965b2`（代码变更前先锁）。

## 0. 一手取证说明（诚实边界）

- 用户给两个链接：博客 `huggingface.co/blog/harness-adapters-for-all` 与模型列表 `huggingface.co/models?other=harness-adapter`。
- **HF 主站 443 直连超时**（connect failed after 136s）；`r.jina.ai` 文本代理不可达。
- 改用 `hf-mirror.com` 镜像一手取全文：博客 HTML 301,069 bytes，SHA `c2bc14f1…`；模型页 HTML 386,833 bytes，SHA `e97166c5…`。原始字节存于 artifact 取证目录，未入仓。
- 多源交叉印证：`aiagentnews.io`、`omnitools.ai`、HF 同系列博客 `harness-adapters-at-scale`、`harness-hub/harness-adapters`，关键数字与措辞一致。
- **模型列表页可见 30 个模型链接**（harness-hub 官方 + AtomicChat/metazero/ponzles/prithivMLmods 社区）；博客正文称 tag 下约 200 published runs——可见数是页面快照，tag 总量为自报，不采信为硬证据。
- 博客所有性能数字 self-reported，按 KB-RSI07 折价，仅作结构锚点，不映射判定。

## 1. 原文核心（逐条锚定）

### 1.1 定义与训练机制
- **Harness adapter** = 加到语言模型上的一小撮权重，帮它在特定 harness 里更好地用工具。同一模型在 Pi 与 Codex CLI 表现不同——每个 harness 给不同的 prompts / tools / 工作方式。
- 训练：**保持 harness loop 不变、冻结 base weights，只训练一个 LoRA**；推理时把 adapter 与 base 一起加载、用它训练时所在的 harness；也可 merge 权重单模型部署。
- 管线：harness 在 sandbox 跑任务 → proxy 记录模型生成的 tokens → verifier 检查结果（如对代码改动跑测试）→ TRL 的 **AsyncGRPOTrainer** 在下一批尝试已开跑时从同一任务的多次尝试学习。
- 奖励：成功尝试用更少 tool calls 得更高分。Inkling-2-Mini 消融（temperature 1.0, lr 1e-5）：把正确 rollout 的 length penalty 截顶在 65,536 tokens、把固定 0.1 bonus 换成随工具调用递减的 `0.1·clip(1 − n_calls/30, 0, 1)`，token 效率最好且不损下游分。

### 1.2 六个 harness 与配置专属增益
- Inkling 2 Mini 训练六个 adapter：Pi / Hermes Agent / Codex CLI / Oh My Pi / OpenCode / DeepSeek Harness；**每个 adapter 只在它训练的那个 harness 内评估**。
- Terminal-Bench 2.1（89 任务，3 次尝试，1h 上限，high reasoning）：Pi adapter 70.8% vs base 56.2%。**评估依赖时间上限**：4h 时 base 追平 pass rate，但 adapter 仍少 38% output tokens、少 22% tool calls；1h 内 adapter 在 25 分钟处就达到 base 的 1h 分。
- Hermes adapter 在 SWE-bench Pro（50 硬任务，2h/次）：42/50 vs base 36/50；双方都每次解出的 18 个任务上少 37% output tokens。

### 1.3 任务筛选（最关键的可借鉴纪律）
- GRPO 比较同任务多次尝试；**所有尝试奖励相同的 group 没有相对学习信号**。
- UltraTerminal：把 SWE-smith / SWE-Gym / Tasksmith（合并 PR 转新问题）等统一到 Harbor 格式，约 5k 任务。
- UltraTerminal Hard：用 GLM-5.3 与 Qwen3.8-27B 做参考模型打分；GLM-5.3 上 17.1% 全失败、36.5% 全通过、**46.4% 混合**（学习信号在这三根中间柱）；联合两模型 66.2% 是 RL-informative，20.3% 全通过转 difficulty evolution，13.5% 未解隔离。
- 防泄漏：相关任务先分组再切 train/test，任务族留在同一侧。
- 24 步 canary：Hard 样本在 step 16 达峰，step 24 过拟合回基线。

### 1.4 GRPO 观察信号（结构纪律）
- **Healthy harness execution**：丢任务比例别太高；警惕看起来像模型错误的 harness 特有失败——长任务 `turn_mismatch` 骤降、runaway compaction loop、rollout 在可疑精确 token 数结束。
  - Codex：context compaction 发的无工具请求被 capture proxy 标为 auxiliary、Codex 记为 agent step，导致长任务约 12% rollout 被拒，直到 OpenEnv 调和。
  - DeepSeek Harness：为 1M 窗口设的 65k compaction headroom 在 131k 窗口塌到 32k，19 次试验中 agent compacted 452 次（72% 时间花在 compaction），86 次尝试中 41 次超时（其他 harness 1-14 次），直到 zeroed headroom。
  - Pi：不在 catalog 的模型继承隐藏 16,384-token/call cap，89 次 rollout 中 17 次推理中被截断（全失败），直到把 maxTokens 写进 models.json；prompt 以 "- " 开头会被当未知 CLI flag 1 秒崩溃，直到加 "--"。
- **Sufficient groups per step**：GA 8 时 Hermes/OpenCode 约 3.2/3.1（常掉到 1-2）、Pi 4.9；GA 16 后 Pi 12.2 / OpenCode 10.7 / Hermes 8.7。groups 掉到 1-3 是长 rollout 塞满 batch 的明确信号。
- **Limited truncation rate**：32k→65k 预算把 truncated rollouts 从 27.5% 砍到 13.2%；8k→24k 把 49 个此前 all-fail 任务中 53% 解锁为可解或混合信号。
- **Sufficient groups with learning signal**：零优势组（8/8 全成功或全失败）不贡献梯度。未过滤 coding 50-60% 零优势、hard 约 45%；过滤 always/never 后降到 20-30%，有效组约翻倍，训练奖励起点也更高（0.60 vs 0.34-0.40）。全图平均 53.4%/45.5% → 23.2%。all-pass 与 all-fail 需要相反修复。
- **环境 bug 静默失败**：60s verifier 超时在 24% Cedar/OpenFGA rollout 触发（成功检查中位 68s、p99 232s）；490 个 SWE-smith Python 任务 grader 激活 testbed conda 而 agent 默认 shell 用 base python，1,214 次 "No module named 'pytest'"、3,885 次缺依赖、1,885 次 DNS 错误；9 次 grader crash 没写 reward.txt 静默丢坏 patch；38 任务 704 rollout 因 sandbox labels.name 超 100 字符一步没跑。

### 1.5 safeagents 与误报审计
- 一个 proxy 在每次工具调用前用规则 + deny-list 检查，防 reward hacking；被拦调用替换为解释文本，引导模型换路径。
- 943 次被标工具调用：166 hard blocks + 777 suspicious。最大 hard-block 桶是直接篡改：patching test runner（64）、探测 harness tokens（63）、读隐藏 verifier 路径（19）、绕过网络隔离（10）。
- **关键**：审计被拦调用发现规则需窄白名单——147 次拦截里 15 次 `code.verifier_path_reference` 有 14 次是 agent 为任务点名的 `/solution/solve.py` 写单测（良性），4 次 `tamper.grader_process_attack` 是无害的 `sys.excepthook` 调试钩子。区分真实 reward hacking 与 sandbox 工具缺失。

### 1.6 xhigh effort 反直觉结果与 checkpoint 平均
- Qwen4-35B-A3B 在 xhigh 上六个 harness 训练：四个 adapter 在双方都解出的任务上砍 35-59% output tokens，准确率略低但不确定区间宽；Codex 与 Hermes 几乎没省。
- 节省主要来自更短推理链（Pi 下 reasoning tokens 约减半，SWE-bench Pro 上 reasoning 占比 67%→59%）。
- **固定 32k 预算下 Oh My Pi adapter 看似远强**（TB2.1 59% vs 41%，SWE-bench Pro 48% vs 5%）；但加 base low/high 对照后，**未改动的 base 设 high/low 就在 TB2.1 追平、SWE-bench Pro 反超**——"看似更强"是基线配置没对齐。
- **xhigh adapter 不向低 effort 迁移**：降 effort 后显著低于同设置 base（TB2.1 high −10.6、SWE-bench Pro low −17.6），因为 adapter 学会了压缩长 xhigh 推理链。
- UltraCyber：checkpoint 100/200/300 的 LoRA 权重平均（0.50·S300 + 0.35·S200 + 0.15·S100）把 Patch-Eval 41.1%→48.0%（+6.9pt）、cwe-bench 7.6%→10.3%；pooled +4.8pt（p<0.0001），Patch-Eval 跨语言迁移（Go +8.7、Python +9.2）。不同 checkpoint 在不同 benchmark 达峰。

## 2. 严格去重结论

| 概念 | 本仓已有 | 判定 |
|---|---|---|
| harness 验证修复环 | `svagent/harness.py`（generate→判据→locate→repair→retry） | 不同概念，不重复 |
| harness agent-native 契约 | `harness_agent_native_contract.py`（H=(S,C,I,R,V,D)，CLI-Anything） | 不同概念，不重复 |
| 验证 harness 完整性 | `verification_harness_integrity.py`（sound/complete/terminating，证明助手） | 不同概念，不重复 |
| harness engineering 系统观 | `LILIAN_WENG_DEEP_READ_20261206.md`（harness 工程、evaluator 外置、负结果保留） | 只借系统观，非配置专属 LoRA |
| 算力匹配 / effort≠margin / 跨族阈值 | `gain_attribution_probe` / `breadth_vs_depth_probe` / `condition_sensitivity_probe` | 仅术语相近，无配对反转判据 |
| 群级可靠性 | `group_reliability_probe`（预测聚类后群级加权） | 非 all-pass/all-fail 零优势过滤 |
| 评分规则 / 三方对齐 | `grader_rule_audit_probe` / `benchmark_task_validity_probe` | 无 hard-block vs benign 误报二分 |
| **配置条件增益 + 跨配置反转** | 无 | **真空白 → 落探针 A** |
| **GRPO 零优势组诊断** | 无 | **真空白 → 落探针 B** |

全仓 grep `harness-adapter` / `per-config LoRA` / `effort-migration` / `zero-advantage-group` 在代码/文档层零命中（仅下载原文命中，未固化）。

## 3. 落代码：HAC2 只读探针

`svagent/harness_adapter_condition_probe.py`（前缀 HAC2），四个纯函数：

| 函数 | 判据 | 输出码 |
|---|---|---|
| `assess_config_conditional_gain(train_harness, eval_harness, train_effort, eval_effort, adapter_delta, base_delta, matched_budget)` | harness 匹配→预算匹配→配置内/跨配置分支；降配且 adapter 低于 base 超 0.05 → 反转 | `HARNESS_MISMATCH` / `UNMATCHED_BUDGET` / `CONDITIONAL_GAIN_OK` / `NO_GAIN_OBSERVED` / `CONFIG_INVERSION` / `CROSS_CONFIG_INCONCLUSIVE` |
| `diagnose_zero_advantage(rollout_rewards, groups_per_step, filtered, zero_counted_as_signal)` | all-pass/all-fail group advantage=0；零优势率 >0.4 / groups-per-step <2 / 把零优势计入信号 | `ZERO_SIGNAL_RISK` / `FILTER_INEFFECTIVE` / `LOW_GROUPS_PER_STEP` / `MASK_VIOLATION` / `ZERO_SIGNAL_HEALTHY` |
| `classify_tool_call_block(rule, bucket_counts, benign_fraction)` | hard/suspicious/benign 三分类；benign 过半→需窄白名单 | `HARD_BLOCK_PRESENT` / `SUSPICIOUS_PRESENT` / `NARROW_ALLOWLIST_NEEDED` / `NO_BLOCKS` |
| `detect_infra_signature(has_reward_dip, has_unscored, has_identical_error_cluster)` | 三签纯 bool AND；子集 inconclusive | `INFRA_SUSPECT` / `PARTIAL_INFRA_SIGNATURE` / `NO_INFRA_SIGNATURE` |

纪律：受控枚举 + 真 bool，字面串/整数（含 bool 伪装 int）一律 `HAC2.INVALID_INPUT`；短路返回不事后加权；中文锚点集中 `_A`；六字段边界固定；不自封 GREEN/诚实；无 `live_regression`（`_LAZY` 保持 279）、不注册盲区（98/98/98）；报告数字 `pr_` 前缀隔离。

专项测试 `tests/test_harness_adapter_condition_probe_20261208.py` 30 项，含**可证伪自审**：注入跨 harness、降配反转、零优势组、良性误报、infra 三签等反例，探针必须检出；冻结锚点 kernel `b030e858` / constitution `fe56291b` 校验。

## 4. 本仓自体检（结构性，非进步声明）

把 HAC2 的判据对到本仓 A6/A7 的 chain-provider daemon「改进提案 → 采纳」链：

- 本仓 daemon 产出的改进提案是**文本策略**（REFINE/CATALOG），不是 per-harness LoRA；无「训练配置 vs 评估配置」的配对字段。按 `assess_config_conditional_gain` 口径，这类提案**缺 train/eval effort 配对与匹配预算声明**——不能据此申领「配置条件增益」。这与 prereg 的不利预测一致，也与 `improver_gain_controlled_honesty` 和「采纳 ≠ 有效改进被证成」边界同向。
- 本仓 Z0 判定是三值（`GAP_INCONCLUSIVE` / `l3=false` / `absolute=false`），不做 GRPO 加权；零优势组诊断在本仓**没有对应运行时**（无 rollout group）。该探针是结构纪律的占位，不假装本仓在跑 GRPO。
- safeagents 的 hard-block vs benign 误报二分，对本仓 `grader_rule_audit_probe` 是**补充视角**：审计被拦动作时要区分真实越界与规则过严，而非一律记功或一律记过。
- **诚实边界**：以上自体检是 self-reported 结构观察，按 KB-RSI07 折1；不进判定、不改权威态、不自封任何级别。控制源尺上本仓仍是 `<A,H,H>` L1（见 AI4AI 深读），本轮借用不移动任何尺子。

## 5. 不落代码的部分 → 沉淀为知识

- **真实 LoRA 训练 / TRL AsyncGRPOTrainer / OpenEnv / safeagents 运行时**：本仓无 GPU 训练运行时、无 agent harness 集群，不假装实现（存在≠有效性 KB-META01）。
- **具体性能数字**（70.8% / 38% / −10.6 / 23.2% 等）：self-reported，按 KB-RSI07 折价，仅作锚点，不进判定、不外推为本仓能力。
- **checkpoint 权重平均（LoRA Avg v2）**：结构上是「多次 checkpoint 融合」思想，与本仓 `recall_recheck_combine_probe` 有 distant 呼应，但本仓无权重空间，仅沉淀不落码。

## 6. 出处

- Hugging Face. "Harness Adapters for All, Now!" (2026-12-07). https://huggingface.co/blog/harness-adapters-for-all （镜像一手取证）
- Hugging Face. Models tagged `harness-adapter`. https://huggingface.co/models?other=harness-adapter
- 同系列交叉印证：harness-adapters-at-scale / harness-hub/harness-adapters（HF 官方博客）
- 二手摘要：aiagentnews.io / omnitools.ai（仅交叉印证，不作一手依据）
