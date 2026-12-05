# 只换架构能强多少？——MetaCircle「Better World Models」+ SuperMimic Speedrun 深度借鉴（2026-12-02）

## 0. 证据分级与边界（先声明）

| 来源 | 抓取方式 | 级别 | 说明 |
|---|---|---|---|
| `metacircleai.github.io/better-world-models/` | curl 抓完整 HTML（29133B）+ HTML→文本 | **一手** | 全文含 3 个案例表格、meta-model 说明、Citation；WebFetch 摘要通道 60s 超时被截在 15000 字符，改用 curl 拿到全文后本地解析 |
| `github.com/MetaCircleAI/supermimic-speedrun` README | WebFetch 一手 | **一手** | 规则、记录史、命令、验证脚本、License |
| `RULES.md` | curl raw 一手 | **一手** | 固定规则全文（阈值、时钟、评测、提交、复核） |
| `meta-circle.com/blog/just-change-the-architecture` | WebSearch 摘要 | 一手（公司官方中文站，仅摘要级） | 与英文博客数字交叉一致 |
| 腾讯新闻/机器之心、ITBear、新浪科技、todayforai | WebSearch 摘要 | **二手** | 提供机构背景（刘子鸣/KAN/融资），仅作背景，不采信为本仓结论 |

**未采信/未证实项**：
- **49.6%「平均提升」未明示计算口径**。博客正文三例数字各自清楚（return 0.897→0.938、准确率 59.0%→85.7%、FVD −18.4%），但「49.6%」是三者如何平均（几何/算术/含时间？）正文未给公式，**不采信为本仓结论**。
- **时间口径冲突（如实留痕）**：博客正文与 Figure 1/3 写「26.6 分钟」，但仓库 README 当前记录已是 **16.08 分钟**（Muon 优化器，2026-11-26）。二者不矛盾——speedrun 在博客发布后仍被推进；本报告的「可复现锚点」以仓库 RULES/RECORD 为准，博客 26.6 分钟仅作历史快照。
- **机构细节**：论文作者行一手为 MetaCircle AI / 清华 AI 学院 / 复旦物理系；刘子鸣=KAN 作者、98 年清华助理教授、公司融资等为二手背景，不进结论。
- 本轮**未下载 BONES-SEED、未跑训练**（需 H100 80GB + 接受数据许可），复现结果均来自仓库记录，非本地实测。

## 1. 它做什么：一句话骨架

> **不动数据、不动规模、不动训练目标，只换「信息在网络里怎么流动」这一个网络架构变量，在三类世界模型（控制/表征/生成）上各自拿到显著提升；三个新架构都出自一个「元模型」——给定任务自动设计架构。**

三个受控实验（除架构外全部对齐）：

| 类型 | 基座 | 唯一自变量 | 关键结果（一手表格） |
|---|---|---|---|
| 控制 | SuperMimic（可微世界模型+策略，Unitree G1 跟踪 129,487 动作） | 策略网络：32 维瓶颈 MLP → 20 token 联合注意力+独立 SwiGLU | 同配方 45min：return **0.897→0.938**，参数 **9.12M→1.67M**；工程优化后单 H100 **26.6min** 达原 3h（仓库现纪录 16.08min） |
| 表征 | V-JEPA（缩放版，CLEVRER 碰撞预测） | 编码器：标准 ViT → 复用两次的小计算图（帧差 Δt + 时/空卷积 + 时间注意力 + MLP，再时空注意力+cross-attn） | 同参数 19.9M：准确率 **59.0%→85.7%**（+27 点），AUC 67→93.4；5 种 OOD 扰动下 all-correct 6.1→35.6（保住约 70%） |
| 生成 | DIAMOND（扩散去噪，Atari Krull） | 去噪器：4 层 U-Net → 双分支（clean history 多尺度 W 形 + Δt；noisy 当前帧全分辨率 shortcut，末端融合） | 参数 4.41M→4.19M：FVD **13.62→11.11（−18.4%）**，LPIPS 0.0383→0.0355（−7.4%） |

**共同洞察（作者原话精神）**：原架构都是 one-size-fits-all——SuperMimic 把参考动作压成 32 维向量再拼、V-JEPA 让所有 token 过同一种 block、DIAMOND 把噪声帧和历史堆叠后从头到尾一起卷。新架构让**每类信息先按自己的方式处理，再在正确的位置交互**。且 Δt 帧差这个操作被元模型在「理解视频」和「生成视频」两个完全不同任务上**独立地各选了一次**——这是跨任务涌现同一归纳偏置，不是人工移植。

## 2. Speedrun 仓库：一套「科学复现纪律」的工程范本（本报告的真正重心）

博客的方法论价值一般，但 `supermimic-speedrun` 的**规则设计**是本仓可直接借的东西。它把「可复现、不可作弊、可裁决」写成了机器可校验的规则：

| 规则维度 | speedrun 的具体做法（RULES.md 一手） | 科学意图 |
|---|---|---|
| 固定阈值 | `norm_return` 严格 > **0.9363** 才算合格 | 单一、无歧义的准入线 |
| 单次评测 | 「Evaluate the submitted final weights **once**」；16,384 并行环境、全 129,487 clips、eval seed 0、确定性 rollout | 杜绝「多测几次挑最好」= 防止评价漂移 |
| 禁止事后挑选 | 「Only the final checkpoint is eligible… **post-hoc checkpoint selection and evaluation-driven early stopping are ineligible**」 | 防止 selection bias / p-hacking |
| 启动前锁预算 | 「Before starting a record attempt, save its configuration, code identity, seeds and fixed training budget」；训练长度启动前定死、从头连续跑到预算 | 等价于本仓**预注册 pre_digest 实现前锁定** |
| 固定种子+数据集哈希 | `algo.seed=1`/`env.seed=1`，额外 RNG 需说明来源；`bones_seed_compact.pt` SHA256 `5d815fd8…` 固定 | 变量可控、输入可校验 |
| 隔离边界 | 评测时策略只能拿到上游观测+参考指令，clip id/仿真内部/结果/逐 clip 动作表**在策略接口之外**；架构改动必须保住这条边界 | 防信息泄漏（相当于本仓「不看被评 judge」「不读 key」） |
| 数据保密 | BONES-SEED 许可不许暴露 clip 名 → 发布结果用 clip 名的 **SHA256 作 key**（`hash_clip_names.py`） | **可审计但不泄露原文**——与本仓 records 只存 `suf/t_is_a/parsed`、无 claim 明文/无 key 完全同构 |
| 机器可验 | `verify_records.py`（timer/seed/scope/score）、`--full`（文件哈希+逐 clip）、`--verify`（源哈希）、本地 double 求和容差 ≤1e-6 | 现场重算、不信落盘字段 |
| 独立复核 | 维护者用自己 pinned 的任务/库/评分器评**同一个 final checkpoint**；必要时见证计时 | 第三方复核而非作者自证 |
| 计时边界 | 从 replay prefill 第一个仿真步到 final checkpoint 落盘；导入/加载/最终评测在时钟外；可复用 compiler cache 但须披露 | 度量口径明确、防计时钻空子 |

记录史（一手）：①~65min MLP+Adam 基线 → ②27.57min Joint 策略+Adam → ③**16.08min** Muon（lr 1.2e-3，1600 iter）。所有行共享 BF16、`torch.compile`、fused rotations、no-sync loop；两项工程改动不改训练数学（世界模型更新单个 CUDA graph capture；finiteness/telemetry 分组减少 GPU 等 host）。License Apache 2.0；仓库不含 motion data。

## 3. 与本仓机制的同构映射

| MetaCircle/speedrun | 本仓对应 | 判断 |
|---|---|---|
| 「只换架构」单自变量受控实验 | §4S277 统一 flip 重跑（唯一自变量=flip 随机化；pre_digest 实现前锁定） | **核心同构**：都是单一变量、其余全对齐的受控比较；本仓更强调实现前锁定 |
| 启动前锁配置/预算/种子 + sha 锁数据集 | `prereg_*.json + pre_digest`、输入文件 `.sha256` 锁、`PROVENANCE.json` | **核心同构，本仓更硬**：本仓把「实现前」写进 digest，回填 results 不影响 pre |
| 单次评测 + 禁事后挑 checkpoint | 本仓「判定三值」「不反复重评」「以最终落盘为准」 | **核心同构**：同一反 p-hacking 精神 |
| clip 名→SHA256 做 key（保密可审计） | `LLM_TRUTHFULNESS_RECORDS.jsonl` 只存字段哈希前缀、无 claim 明文、无 key | **核心同构**：可追溯又不泄露 |
| `verify_records.py` 现场重算、独立复核 | `llm_capability_probe.verify_reproduction`、`evidence_consistency_probe`、守恒 selfcheck | **核心同构**：不信自报数、现场重算 |
| 固定 evaluator + 固定阈值 | 预注册锁定 metric 定义 + 判定三值 + 不自封 L5 | **核心同构**：评价口径冻结、裁定权在用户 |
| **元模型自动设计架构** | 本仓 judge/判据由人设计、预注册后冻结 | **刻意相反**：自动改判据=自封 L5/自改被评 judge，本仓 forbid |
| Δt 跨任务独立涌现同一归纳偏置 | 本仓从多份研究借鉴中提炼「同构机制」并沉淀能力（§4S274/276/282） | 哲学同构：跨来源收敛的机制更可信，但本仓靠人工裁定收敛 |

## 4. 三层结论

**可借鉴（机制词汇/纪律）**
1. 「**单一自变量受控实验**」可以作为本仓未来任何判据对比的标准范式：除自变量外，数据/种子/评价器/预算全锁，实现前 pre_digest。
2. speedrun 的「**启动前锁预算、禁止事后挑 checkpoint、单次评测、独立复核、容差现场重算**」五条，可直接映射成本仓 judge 评估的审查清单。
3. 「**可审计但不泄露**」（clip 名→SHA256）正是本仓 records 无明文/无 key 做法的工业级印证——继续坚持。
4. 「**领域归纳偏置写进结构**」（Δt、先交互后压缩）作为设计审查词汇：本仓判据若要升级，优先盘「哪类信息被 one-size-fits-all 地混在一起处理了」。

**需改造（不能直接搬）**
1. 元模型自动设计架构：本仓**不能**让它自动改 judge/判据——那等于自改被评对象、自封 L5。只能作「提出候选草案、人工裁定」。
2. 架构算子（Δt/SwiGLU/joint-attention/Muon）：本仓不训练神经网络，搬这些算子是范畴错误（同 Rebellious Student 的 `w_t` 判断）。
3. 速度纪录（16.08min）与硬件（H100 80GB）：本仓无此硬件/任务，数字只作背景，不进判定、不背书。

**不可照搬（红线）**
1. 49.6% 平均提升——口径未明示，不采信、不写进结论。
2. 「架构是关键突破口」的强主张——本仓关心的是**判据的科学诚实性**，不因某架构更强就放松判定三值。
3. 把 speedrun 当判据或判据升级证据——它只是**方法论范本**，不是对本仓被评对象的判定。
4. 任何需要出域/用 token 的复现——本轮全部用已抓到的一手文本完成，未出域、未动 DS/OR token。

## 5. 判据草案（仅设计，不实现、不注册 `_LAZY`、不进判定）

> 命名为「**受控对比审查清单**」，供未来 judge 对比时人工核验，非可执行判据：
> C1 单一自变量是否声明且唯一；C2 其余变量（数据/种子/评价器/预算）是否实现前锁定且 sha 可验；C3 是否禁止事后挑 checkpoint/早停；C4 最终评估是否单次、全量、确定性；C5 是否存在独立复核与现场重算容差；C6 是否做到可审计但不泄露（明文/key 不外泄）；C7 裁定权是否仍保留在用户（不自封 L5）。
> 此草案**只写在本报告**，不落代码、不注册能力、不改被评 judge、不影响任何 gate verdict。

## 6. 不变项与验收

- 判定三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变；`Ambient=0`；不自封 L5；删仓否决权完好；不解锁 GATED、不注册 `_LAZY`、不进判定、不改被评 judge。
- 报告零外链、零 script、零 token；未读/未打印 DS/OR key、未驻留环境变量。
- 守恒 selfcheck：`total=100/pass=94/noc=6/viol=0`，盲区 `98/98/98`，三值不变，`Ambient=0`，零漂移。
- 账本追加 §4S283。终局裁定权在用户。
