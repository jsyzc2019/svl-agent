# 单篇精研消融：知乎「AI Agent 跑在专属 microVM 里 99% 时间空转」问答 × github.com/ChaoyiHuang/sandswap | 2027-01-02 18:02

- **取证**：arXiv:2612.29884v2 全文（12KB 技术报告，Huang & Luo，2026-12-18 v1/12-21 v2，一手）+ GitHub API（33 stars/3 forks/创建 2026-11-05/推送 2027-01-02/v0.1.3-beta/license=BSL 1.1 即 NOASSERTION/1,426 文件全树）+ README 全文 + 知乎问题页（标题+摘要句）+ 3 篇行业对照文章（百度智能云等）。
- **取证缺口（诚实声明）**：知乎回答正文被反爬拦截（两次 WebFetch 仅返回标题+AI 摘要句「别急着算99%：等模型时CPU可复用，内存仍有成本。快照回收能缓解，沙箱不会自动省钱」）；作者博客（"Is the Per-Agent microVM the Biggest Waste?"，2026-11）不在仓库 1,426 文件内、sandswap.dev 与博客 URL 均不可达——**回答全文未取到，按负面断言覆盖律如实声明覆盖范围=论文+仓库+问题句**，回答作者身份与完整论证不可核验。

## 一、对象与断言结构

**问题句**（知乎 2026-11-24）：「AI Agent 跑在专属 microVM 里，99% 时间在空转等 LLM，这是不是 AI 基础设施最大的浪费？」
**回答摘要句**（反爬仅得此句，立场=质疑 99% 框架）：CPU 在等模型时可复用、内存仍有成本、快照回收能缓解——「沙箱不会自动省钱」。
**sandswap 论文**（2026-12-18，=问题来源 sandswap 作者本人的正式回应）：**注意两个 99% 不是同一个 99%**——问题句的 99% =「沙箱生命周期在空转等 LLM」（闲置成本）；论文的 99% =「over 99% of compute time can be spent swapping state rather than doing agent work」（恢复开销 vs 实际工作的比值：570ms 恢复 ÷ 1.3ms 工作 ≈ 438×）。**前者指控闲置浪费，后者指控恢复路径过长——两个论题在传播中被合流**，这是本次精研最重要的断言结构发现。

## 二、论文核心与消融结构（一手）

1. **n=1 迹证据**：核心动机数字来自一次 bare-metal Claude Code 跑（headless，GLM-5.4，2.1.335）：7 turns 共 54.61s，LLM 54.31s（99.5%）vs 独占工具执行 0.30s（0.5%），六次沙箱调用 Sandswap 层开销 8.2ms（均值 1.37ms/次，<0.1% loop）——**单一任务单次运行的迹推广到「AI 基础设施最大浪费」的全称断言，样本量缺口如实标注**（作者自己也在 §5 承认：即使 Sandswap 开销归零，agent loop 只缩短 <0.1%，瓶颈是 LLM 推理——这句话实际上削弱了自家营销数字的显著性）。
2. **机制消融（状态放哪）**：设计原则 "Persist Everything; Snapshot Nothing"——持久状态全部外置到 SandFS（agent rootfs 目录），tinyVM 仅是无状态硬件隔离执行槽（硬化内核+PID 1 Warden，静止态无任务/无盘/无状态）。对照臂=有状态 microVM（快照恢复+resume）：E2B ~570ms、Agent Substrate <500ms（**均为公开参考数字，作者声明不重测**——跨系统对照非受控：硬件/负载不同）。warm P95 0.88-0.96ms / cold P95 1.99-2.19ms / async swap-out ~3.1ms；183 reuses/s（理想节拍）vs 50-100/s（现实流量）——**两 regime 如实分报**（与 MinRSI 猎物同款诚实结构）。
3. **sticky window 的隐藏含义**：默认 3ms（可至 1ms）——LLM 等待以秒计，同一 agent 相邻工具调用间隔几乎必然 >> 3ms，即**agent 实际几乎总走 cold 路径（~2.1ms）**；warm 0.9ms 主要服务高频背靠背调用。结论仍成立（2ms 对比 570ms），但「warm <1ms」的营销显著性在 agent 场景打折——消融精研指出被宣传语言隐藏的使用条件。
4. **四层隔离**（由内向外，每层「按内层可能失效来写」）：Warden+硬化内核（bounds what a guest can *name*）→ sandvmm（bounds what *exists*：allow-dir 唯一、off-list 一律 ENOENT、openat2 RESOLVE_IN_ROOT+O_NOFOLLOW）→ sandlot（严格顺序 swap+四级不变量）→ host（nosuid/nodev/vsockguard eBPF/nftables）。**fail-closed 条款**："If swap-out cannot be proven complete, the tinyVM is destroyed rather than reused"；zero-residue 回收链（kill 进程树/unmount/drop caches/扫内核对象），声称「scrubbed tinyVM 与新启动在下一个租户视角 memory-indistinguishable」。
5. **作者诚实边界（§7）**：virtio-fs 约束 SandFS 为目录树（块设备语义出模型）；warm 依赖 sticky window；one-shot tinyVM 销毁列为未来工作（每次用完即毁，池异步补充）。
6. **生态位**：作者 Chaoyi Huang=独立开发者（Huawei Cloud IEF 首席架构师→KubeEdge 代码基），CNCF AI TCG 报告（2026-11）；license **BSL 1.1**（B 以下全免费含生产；之上须一次性捐赠换生产授权；2028-11-30 自动转 Apache-2.0）——「BSL 是融资机制非限制」；仓库 33 stars/v0.1.3-beta——极早期，单人主导。行业对照：百度智能云等已将「空转难题」作为产品问题正面处理（快照/分层池/填谷调度），说明问题真实存在，且存在**不换原语**的竞争方案（快照回收路线 vs sandswap 的弃快照路线）。

## 三、消融精研判定

1. **问题真实**：恢复路径数百倍于工作时长（570ms vs 1.3ms）有公开参考数字支撑；LLM 等待期沙箱闲置是结构性错配——这一点行业多侧（sandswap 论文、百度云文章、Agent Substrate）收敛，无争议。
2. **「最大浪费」修辞过度**：n=1 迹 + 两类 99% 合流 + 参考数字不重测 + 单人自报 benchmark——按本仓证据分级为 E1（独立读评）/E2 边缘（作者提供了复现脚本与 SHA256SUMS，但本仓沙箱无 /dev/kvm 未实跑，如实声明）；「最大」是营销量级词不是受控结论。
3. **方案有效但条件明确**：对「不需要跨 LLM 轮保活进程、只需毫秒级强隔离文件系统持久化」的负载（多数 coding agent 工具调用）成立；对需要块设备/常驻进程/GPU 的负载明确出模型——边界诚实。
4. **与本仓相关度判定：低**。本仓沙箱由 WorkBuddy 宿主提供，无自建 KVM 沙箱需求；但**模式层有四条高价值同构**（见下）。

## 四、对本仓对齐（advisor-only）

1. **fail-closed 不可证明即销毁** = 本仓 forbidden_guard「失配即 QUICK RED」+SAF24（监控器 fail-closed）的基建版同构：状态释放无法证明完成 → 资源销毁不复用，绝不带疑复用。可消费为 SAF 卡。
2. **不变量多执行点强制**（one SandFS per tinyVM：集群放置/节点租约/Warden mount gate/客内 chroot 四点）= 本仓 KB 计数三处同步（baselines/pin_manifest/计数）同构——关键不变量不依赖单点守卫。
3. **零残留回收的可审计性缺口**：声称 memory-indistinguishable 但无第三方残留取证（forensic residue）验证——本仓若引用该模式，须配「残留探针」类检查（负面断言覆盖律：说「无残留」须声明用什么查）。
4. **两类 99% 合流 = 指标口径声明的又一案例**（与 SAF37 指标组合矩阵互补）：传播中「闲置浪费」与「恢复开销比」被压成同一句「99% 浪费」——本仓任何比率断言落 KB/账本时须写明分子分母。
5. **n=1 迹推广 = 证据分级的基建版**：54.61s 单跑推广到全行业断言——本仓 Safari 深读一级（A 级）也须防单篇一手正文的过强主张，落卡时 mechanism 栏写明样本结构。
6. **两条竞争路线并存**（弃快照重池化 vs 保快照重回收）且各有取舍——「先度量再选型」：本仓无此场景，但该决策结构适用于本仓任何「换原语 vs 修补原语」类提案（如 writeback_tx 缺陷修复 vs 重写）。

## 五、纪律声明

- 全程只读；知乎回答正文不可达已如实声明（两次尝试）；无 /dev/kvm 未实跑 sandswap（覆盖范围=论文+仓库+文档）；论文数字均为作者自报（含复现脚本），本报告按 E1 级引用。
- advisor-only，不进判定链；候选卡 2 张草案（未写回待裁定）；终局裁定权归用户。
