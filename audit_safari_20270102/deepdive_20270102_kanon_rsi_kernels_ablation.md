# Deepdive 消融精研报告：Kanon 基础设施级递归自改进（RSI）内核优化系统
- **日期**：2027-01-02（三遍精研后消融，用户指令「请深度精研3遍后消融」）
- **执行**：Auto Agent（本仓精研流程：一手取证 → 三遍递进精读 → 交叉核验 → 消融结构识别 → 本仓对齐）
- **判定边界**：三值 GAP_INCONCLUSIVE / l3=false / absolute=false 未触碰；六字段恒定；冻结面零接触；全部结论 advisor-only 不进判定链；终局裁定权归用户。

## 0. 四源一手取证清单（含 provenance）

| 源 | 取证方式 | provenance | 覆盖声明 |
|---|---|---|---|
| arXiv 2612.41831v2 全文 | curl HTML（618,572 B）→ 纯文本 6,428 行 | html sha8 `d78a59b4` / txt sha8 `2bdd8496` | 全文 1-6 章逐节读完；PDF 未取（HTML 为 v2 权威渲染） |
| KanonBench GitHub 仓库 | git clone 直连超时（132s 失败）→ 改 API+codeload zip（1,626,939 B，800 文件） | main HEAD `6f87c29b4db8…` | 全部顶层结构 + 关键文件（README/docs×3/manifests×5/leaderboard×2/VERIFIED_MANIFEST/tests 6 文件）；未逐行读 136 内核 C++ 源码（抽查 5 算子 leaderboard 原始数组） |
| AtomGit cann/ops-math experimental | git 稀疏克隆（--depth 1 --filter=blob:none --sparse + deepen=30） | HEAD `3469e91`（2026-12-31）；关键提交 `b48b0d6`/`aad1791`/`1f48d7a` | experimental 全目录 3,816 文件 |
| AtomGit cann/ops-nn experimental | 同上 | HEAD `b9c6a334`（2027-01-02） | experimental 全目录 3,839 文件 |

**取证工具覆盖律**：GitHub 直连 443 失败属网络层（重试同路径无意义），改 api.github.com + codeload 双通道成功——负面断言「无法克隆」已被工具替换推翻；AtomGit 网页 JS 渲染不可读，用 git 协议替代，覆盖完整。

## 1. 论文主体（第一遍：通读结构）

**Kanon = 基础设施级递归自改进（RSI）内核优化器**，面向昇腾 NPU，闭环四段：生产轨迹发现 → 合成调优 → 硬件验证 → 知识蒸馏回灌。

- **问题锚定**：8 个开源 LLM/VLM × 2 代昇腾（910B2C=A2 代 Da Vinci 910，950PR=A5 代 dav-3510），**51%~61% 设备算力时间落在线性投影与标准注意力之外**——由不规则 MoE gather（index.Tensor 在 910B2C 上 99.9% 时间在 decode）、批量小矩阵三角求解（GDN chunkwise prefill，linalg_solve_triangular 中位 392.4ms）、短因果卷积（Mamba/GDN conv1d）主导。张量编译器/Tile DSL 擅长规则稠密代数，对动态索引、顺序求解器、新后端失效。
- **KanonBench**：48 算子 / 694 case，来自 **17.5B 次生产 kernel launch**（106 设备小时：1,864 runs×84.05h×11.76B@A2 + 991 runs×21.97h×5.76B@A5），保留生产 stride 与经验运行时权重；形状按 2 的幂分桶（φ 公式，≤16 与架构常量精确保留）；24.6%/24.9% case 为非连续 strided view。
- **Kanon 设计四件套**：
  1. 参数化生成 + 有界设备端调优（schedule s 与参数 θ 分离；Θ(s) 2~8 配置；挑战者须 ≥1.02× 才替换默认；<30μs 单发射零 workspace 免调优）；
  2. 交错双路剖析（MSPTI KERNEL 时间戳 + DMA 审计 + Cube/Vector/Scalar/MTE2/MTE3 流水线计数器；384MiB L2 冲刷 + 15ms DVFS 预热；ABBA/BAAB 平衡；身份测试偏差 5.05%→0.20%，评估 264s→32s 即 8.3×）；
  3. Controller 门控树搜索（残差成本目标 c_i=w_i/s_i 即 Amdahl 弹性 ∂logS/∂logs_i；假设账本四态；K_max=2 强制硬件运行 + 10% 随机审计跳过）;
  4. 跨算子知识库 W_t=(R,E)：规则四元组 **u=(sig, diag, sched, guard)**——签名/诊断/调度/硬件守卫分离，按访问模式+流水线停顿去重，跨代迁移时放松家族匹配、重查 UB 容量与 DMA 对齐、目标端重调参。
- **主结果**：136/136 全胜 stock CANN，WHM 2.349×/2.388×/1.555×（910B2C/910C/950PR）；83.1% ≥1.2×；端到端 PyTorch 14 配置几何均值 2.215×（1.305×~4.262×），GDN prefill TTFT 最高 22.1×，MoE decode TPOT 最高 4.13×（消除数千次 host 阻塞流同步）。生成器 GPT-6.3 Astra + 冻结 Qwen3.8-27B LoRA Controller（离线轨迹训练）。
- **对比 CANNBot-CAKE**（同 GLM-5.3、2 轮、910C）：胜率 69.6%，通过率 71.7%→97.8%，WHM 1.149×→1.358×，时间 -36%、token -55%；2 轮即恢复 5 轮增益的绝大部分（1.358× vs 1.396×）。

## 2. 仓库交叉核验（第二遍：论文主张 ↔ KanonBench 实物）

逐项核验论文可仓库化主张（全部一手）：

| 主张 | 仓库实物 | 判定 |
|---|---|---|
| 136 verified kernels | kernels/ascend910b=46 + ascend910c=46 + ascend950=44 = 136 目录 | **一致** |
| WHM 2.349/2.388/1.555 | leaderboard/verified_ascendc_v1.json+md 逐字同值 | **一致** |
| 代表性加速比（index 21.6×/solve_tri 391×/conv1d 49.7×/cumsum 10.3×/SDPA 1.79×） | leaderboard JSON 原始三试数组逐位吻合（如 solve_tri 390.69/390.42/391.15，spread_pct 0.19%）| **一致** |
| median-of-3 独立新进程确认 | VERIFIED_MANIFEST.verification_contract=`median_of_3_independent_fresh_processes` + ELF64 证明 + static_anti_cheat_guard=true | **一致** |
| 容差公式（BF16 (1e-2,1.6e-2)、FP16 (2e-3,2e-3)、FP32/FP64、精确等值算子） | docs/PROTOCOL.md §4 逐字同表 | **一致** |
| 交错计时协议（384MiB L2 冲刷/DVFS/ABBA/MSPTI 零丢审计） | PROTOCOL.md §2 与论文 §3.2 同源 | **一致** |
| 694 case（353+341）/48 算子 | manifests/ascend_a2.json + ascend_a5.json（SHA256SUMS 四文件锁）+ chips.json（910B2C/910C/950PR→suite 映射、manifest_sha256 内嵌） | **一致** |
| 防污染 | docs/ANTI_CONTAMINATION.md：canary GUID `KANONBENCH_CANARY_26b5c67b-…`、工作区隔离条款、warm_start 强制标注、generalization 检查 | **一致且超出论文叙述** |

**诚实性发现（论文未充分展开、仓库自曝）**：
1. **VALIDATION.md 抽样声明**：发布验证硬件抽样仅**每芯片 7 算子（21/136 组合）**，明文「不对其余 115 组合建立性能主张」——负面断言覆盖律的正面示范；fresh `linear` 三试中位**低于 1.2×**、950PR 接近 1×，与排行榜 1.20× 逐字同源但如实标注波动。
2. **950PR 补充检查**：`to.dtype`/`type_as.default` 部分卡片 <1×，README 单独披露不计入发布分（verification_contract 里 `supplemental_checks: reported_separately`）。
3. **四维评分防单点**（PROTOCOL §5）：WHM + Capped@10× GeoMean + Robust WHM（剔除 s_i>50× 病态基线）+ fast ladder，明文承认 `linalg_solve_triangular` 133×~1378× 会扭曲单一指标——与 SAF49（专长=对数前沿面积非单点）完全同域。
4. **上游回灌声明**：README 明文「multiple hotspot kernel optimizations … actively being contributed upstream to cann/ops-nn and cann/ops-math」，并警告新版 CANN 基线将不再是 v0.1.0 可比——基准与基线共同演化的诚实标注。

## 3. AtomGit 上游交叉（第三遍：RSI 闭环的上游端实锤）

- **AI 生成代码已规模化进入 CANN 官方仓**：ops-math experimental **44 个算子目录**、ops-nn experimental **300 文件/54 算子目录**（合计 592 文件）含逐字声明：
  > `NOTE: Portions of this code were AI-generated and have been technically reviewed for functional accuracy and security`
- **`_with_agent` 命名约定**：ops-math 存在 `asin_with_agent`/`asinh_with_agent` 完整算子工程（op_api/op_host/op_kernel/tests/examples 五件套），README 中文撰写，支持 `DAV_2201`(910B) 与 `DAV_2302/arch35`(Ascend 950) 双架构宏——与 Kanon 两代平台（A2/A5）精确对应；fp64 走 host 侧降精度、INT 走 cast→fp32 的 dtype 矩阵完备。
- **上游 perf 提交直指 Kanon 热点**（ops-math experimental 近三条提交）：
  - `aad1791 perf(experimental/triangular_solve): 新增 Ascend 950PR AI Core FP32 分块三角求解实现`（= 论文 solve_tri 950PR 1378× 的上游化）；
  - `b48b0d6 perf(experimental/neg): 合并 Ascend 950PR 符号位翻转与多布局直算快路径（兼容 910B）`；
  - `1f48d7a perf(experimental/reduce_any): 新增 Ascend 950PR 1D-8D Bool/BF16/FP32 规约快路径`。
- **闭环成立**：生产轨迹（17.5B launch）→ Kanon 搜索验证 → KanonBench 发布 → **上游 CANN experimental 回灌**（AI 声明 + 人工技术评审）→ 新版基线。这是「infrastructure-level RSI」从论文宣称到供应链实物的完整证据链——每次运行加速已部署模型并改进后续搜索的定义被上下游两端共同满足。

**未核验项（第二手/不可达，如实声明）**：①CANNBot-CAKE 对比数字（第三方系统，无独立源）；②端到端 Table 6 的 14 配置数据（仓库无 e2e 产物）；③17.5B launch 轨迹原始数据（未发布）；④生成器型号（GPT-6.3 Astra/GLM-5.3）无外部旁证；⑤209 篇引用中 2026 年文献无法逐条存在性核验。以上均不推翻可核验部分的一致性。

## 4. 消融结构识别（五处）

### 消融①：KB 累积与跨芯片迁移（Table 7，准消融对照，全数字一手）
| 设置 | R1 pass/WHM | R5 pass/WHM | vs 冷启动 |
|---|---|---|---|
| 910B2C 冷启动 | 37/46 · 1.124× | 45/46 · 1.942× | Ref |
| 910B2C +910B KB | 45/46 · 1.698× | 46/46 · 2.145× | **+51.1% / +10.5%** |
| 950PR 冷启动 | 34/44 · 1.042× | 42/44 · 1.246× | Ref |
| 950PR +910B KB（重调） | 41/44 · 1.218× | 44/44 · 1.448× | +16.9% / **+16.2%** |
| 950PR +{910B,910C} KB | 42/44 · 1.264× | 44/44 · 1.498× | +21.3% / **+20.2%** |

**消融结论**：KB 是**冷启动加速器**（R1 +51%）而非终局上限拉高器（R5 收敛至 +10.5%）；跨架构迁移 +16~20% 但**必须经 guard 重校验 + 目标端重调**（「Retuned」是前提条件）；KB 组合（双库>单库 +20.2% > +16.2%）单调但边际递减。

### 消融②：组件机制消融（Table 8，8 算子 × 8 轮，8/8 全过故差异纯在调度质量）
| 变体 | WHM | ΔWHM | ΔNPU 评估 | Δ墙钟 |
|---|---|---|---|---|
| Full（1.842×） | Ref | – | 14.3 | 71.4m |
| w/o 流水线计数器 | 1.490× | **-19.1%**（最大） | 14.1 | 69.6m |
| w/o 假设账本→非结构化草稿 | 1.603× | -13.0% | 15.9 | 80.5m(+12.7%) |
| w/o Triton→原生 Ascend C | 1.577× | -14.4% | 15.8 | 81.3m |
| w/o Tile 调优 | 1.665× | -9.6% | 8.0 | 58.6m |
| w/o 模板自由绑定 | 1.706× | -7.4% | 14.0 | 68.1m |
| w/o 搜索树→就地覆写 | 1.746× | -5.2% | 13.6 | 66.3m |
| w/o Controller 门 | 1.829× | **-0.7%** | **18.8(+31.5%)** | +14.6% |
| 三者全删（计数器+树+账本） | 1.580× | **-14.2%** | 16.4 | 85.4m |

**四个非平凡消融结论**：
1. **诊断粒度是最大杠杆**：标量延迟无法区分 MTE2 内存停顿 vs Vector 饱和——两种瓶颈需要相反的编辑方向，所以删计数器损失最大（-19.1%）。**反馈的分辨力 > 反馈的存在**。
2. **联合消融（-14.2%）< 单删计数器（-19.1%）的非加和现象**：作者归因「无停顿归因的树会反复从次优父节点分支」——树与计数器存在**抑制性交互**（计数器差时树的其他机制反而兜底）。单变量消融外推组合收益在本仓多机制评估中不可用。
3. **Controller 是成本闸门不是质量闸门**：WHM 仅 -0.7%，但 NPU 评估 +31.5%、墙钟 +14.6%。其价值全在省最稀缺资源（独占硬件时长），质量上限几乎不依赖它——与本仓 quick/preflight 检查的定位同构（价值=省昂贵验证资源，非提升能力上限）。
4. **就地覆写损 5.2%**：覆写当前源会丢失其他 shape 桶上的可用快路径——保留已验证节点+回退环。与 SAF47（dockazor 有界回退环）独立同构互证。

### 消融③：测量协议消融（§3.2 + Figure 4）
顺序计时 vs 交错双路：身份自测偏差中位 5.05%→0.20%（冷时钟对 <10μs 身份测试偏置 +19.4%）；多形状评估 264s→32s（8.3×，top-k 最高 20.9×）；3 个新进程确认中位化对抗 OS 页放置 ±5~8% HBM 波动。**测量协议本身是被消融对象**：不校准测量，优化方向整体失真（与 SAF44「比值主张分子分母同校准」、§8 红绿见证「fail because unimplemented—not test bugs」同域）。

### 消融④：评分指标消融（PROTOCOL §5）
单一 WHM 被 32~42% 权重的 linear 与 133~1378× 病态离群双重扭曲；四维并列（ladder/等权 GeoMean+Cap@10×/WHM+Clamped@1.0×+Robust>50×剔除/Core-42 跨芯片）才可读。Clamped@1.0×（未验证回退 stock 1.0×）是**保守聚合**——失败不记负增益。与 SAF49（对数前沿面积双窗并列防单点）互证。

### 消融⑤：防作弊安全消融（PROTOCOL §3）
备忘录陷阱（paired 主/备输入+随机切换点，输出缓存立即失败）、只读输入执行前后 SHA-256、动态合成输入（加密种子、永非静态）、landlock+seccomp 隔离 + LD_PRELOAD 设备枚举钉扎、ELF64 内核符号证明 + 禁委托 ATen/ACLNN。每条防伪措施各自对应一类作弊面——**安全清单按对手能力逐层写**（与 sandswap 四层隔离逐层按内层可能失效写同构）。

## 5. 对本仓对齐（advisor-only）

1. **W_t=(R,E) 与本仓 KB 同构且更完整**：规则四元组 (sig, diag, sched, guard) ≈ 本仓卡 (addressable/trigger, mechanism, action, guard=provenance+支持)；「跨代迁移=放松家族匹配+重查 guard+目标端重调」≈「知识不跨上下文自动迁移、现场核验优先」（AGENTS-RED-001）。Kanon 把「可验证+可迁移+可执行」做成了供应链实物，是 §13 KB 消费根治的工程化范本：**KB 的存在方式=被下一次搜索消费并在目标端重新验证**。
2. **假设账本四态是红绿见证的域内版本**：supported/refuted/untested/filtered，**只有有效硬件对比才能 refute**——编译失败（untested）与 Controller 跳过（filtered）不得记 refuted ≈ 本仓「断言失败才是红，导入错误不算」（§8 shift-left 红绿见证因果专一性，SAF48 同域）。untested/filtered 的想法保持可重访，不烧死先验。
3. **Controller 成本闸门定位**：本仓 quick/preflight/静态守卫的收益记账应写「省 NPU 评估 31.5%」式成本口径，不应写质量口径——与本仓 QUICK 秒级守卫 vs 全量 pytest 16 分钟的分工完全同构。
4. **联合消融非加和**：本仓多机制（守卫+账本+快检查）评估若只做单变量删减会高估或低估组合收益（此处为高估损失），须至少一次组合消融标定交互项。
5. **KB 冷启动/收敛两档记账**：KB 增益须分「冷启动档」与「收敛档」报告（+51.1% vs +10.5%），跨域复用必须带 guard 重校验前提——直接可移植为本仓 §13 月度根治的测量模板（KB 消费收益分档归因，呼应 SAF50 练习增益 vs harness 技能分离）。
6. **上游回灌闭环**：本仓 KB→蒸馏→消费闭环缺的正是「回灌生产」一端（Kanon：优化结果回灌 CANN 官方基线并诚实声明基线将移动）。本仓 Δ>0 机制转正后同样应声明「新基线≠旧基线可比」。

## 6. SHA 留痕
- 本报告落盘后由 `sha256sum` 生成 `.sha256` 侧文件；候选卡草案 `kb_writeback_candidates_kanon.json`（SAF51/52）同目录。
- 一手取证哈希：论文 html `d78a59b4`、txt `2bdd8496`；KanonBench main `6f87c29b4db8baa003b72014f91b8c16b89fd8c4`；ops-math HEAD `3469e91`（关键提交 b48b0d6/aad1791/1f48d7a）；ops-nn HEAD `b9c6a334`。
