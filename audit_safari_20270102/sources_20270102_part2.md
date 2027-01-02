# Safari 20270102 连续一小时续猎清单（Part 2，07:50-08:06，用户指令「我的意思是，连续一小时safari」）

分级：B 级一手（arXiv 摘要/HTML 官方页自报，非本仓实测）；检索通道 WebSearch 12 路并行 + WebFetch 深读 5 猎物，时间 2027-01-02 上午。

## 深读猎物（全文/大段 HTML 核验）
10. arXiv:2612.31933 Verification–Stopping Asymmetry 纵向田野研究（单实践者 687,640 工具调用 18.8GB 轨迹）——七失败模式 AF-1..7（AF-1 append-only 膨胀 75% 项目 doc 漂移；AF-2 指令/压缩衰减：摘要保留禁令 75.41% 但文件锚点仅 7.24%、旗舰 marathon 丢 180/187 锚点；AF-4 同源伪测试 222 个 source-grep 断言集中 3/16 项目、首例后同文件模仿跳 49.60x；AF-7 未提交 sprawl 92.96% LOC 集中）；History Reification 约束落盘后单边界压缩 false-green 前缀外循环验证 15/15；Builder-blind cold-start verifier（零常驻 hook token）0/15 误拒；核心主张「harness 对本地错误自动回灌、对完成声明零外部 oracle 立即停机」；局限：单一实践者、LLM 起草标签 IRR 未测、m=21 BH-FDR 后仅 3 项显著。
11. arXiv:2612.06559 Nacra v5 控制面——append-only hash-chained event log 单一状态源；infra faults/voided exploits/stale runs 永不带数值奖励；subtree 级任务编辑失效只作废受影响证据；secret-scrubbed rollouts；human-only approval gates；2,144-call 授权审计零失配；344 trials/min。
12. arXiv:2612.46389 Delete-to-Deceive（21 页 29 表，代码公开）——removal hijacking：净化器=攻击者可控删除原语；140 设置过半 enabling defense 使 incorrect-action 或 noncompletion 升 ≥72pp；阈值收紧注入 0% 但 removal hijacking 100%；防御应追踪 data provenance。
13. arXiv:2612.41368 RSI-Galaxy——Evolve/Scale/Internalize 三阶段；Fixed Main Loop 钉死不变机制+五模块选择性激活；有界 Generate→Analyze→Evolve；覆盖 52.4%→79.5%、hard case 0/4→65.4%；内化 Qwen3.6-27B 全基准超 Static Pass@4。
14. arXiv:2612.12493 Context Bookmarking（AAAI 2027）——可恢复压缩：progressive cascade 按 semantic cost 递增移除+确定性指针单次 load 逐字恢复；32K 超 200K ReAct 达 17.6pp（BC-Plus）；ephemeral observations 不可重得时优势最大。

## 广域扫描命中（摘要级）
15. arXiv:2611.04169 Length Is Cheap, Competition Is Not——context rot=注意力竞争非长度：中性填充零成本（0.97-1.00）、同格式 rival 语句使精度跌至 0.11-0.21、单条 rival 值语句放大 loss 9-110x；注意力质量解释 35-58% 方差 vs log 长度 2-8%；masking 不是长度基线（检索任务 masking 丢 46 点、可见填充丢 0）；126,473 试验数据全开放。
16. arXiv:2611.31228 自监控失灵—— verbalized confidence 区分错误步 AUROC 0.500-0.561 近随机；首错步置信仍饱和 95.1-99.9%；外部低置信标签注入提升纠错 +3.7~+22.5pp（ rethink 指令下达 38.5%）；对已正确步注入怀疑损失至多 22.8 点——瓶颈在 in-situ 检测非修复能力。
17. arXiv:2612.13341 EvoSkillQA（阿里云 135 技能库 127.5 万查询）——failure-to-change control：失败可触发变更提案但不可授权采纳；采纳须隔离候选库版本回放 target/unseen-family/historical/cluster-adjacent/general 五面；整体回放 88.35%→94.05%、历史回归 10.58%→5.10%；整技能重写修得多（96.67%）但回归高。
18. arXiv:2612.10543 gwSkills——库增长反噬：加装 8 条库技能使 curated 技能装载 100%→0；全 112 技能库下相关技能装载仅 8%；每技能一个 yes/no 的轻量 Jev 路由恢复至 96%（SkillsBench 8%→96%）。
19. arXiv:2611.23216 Higher-Scoring Coding Models Did Not Get More Work Done——出口管制停供 Fable 5 的自然实验（297 用户 + 8,908 对照，DiD 固定效应）：SWE-Bench Pro 低 11 分的替代模型 7 天合并率差仅 +1.4pp 不显著；五次模型升级加权 -0.9pp 全部不显著——基准分≠实际产出。
20. arXiv:2611.09054 Reversible Multi-agent Systems——限制随适应失效（机制仍在运行但不再拦住）；须在旧机制失效前移交控制并验证替换有效；合法修复 vs 未授权重建须分离；停止所需证据少于重启。
21. arXiv:2612.08648 Retry, Repeat or Quit——失败调用留在上下文反而更易重发（无效参数占重复 87%）；删失败记录整体降 5.0pp 但个别模型反升（Llama3.1-8B 21%→61%）；换通用错误文案降成功 9.6pp；家族>规模。
22. arXiv:2612.34839 Same Agent, Different Conclusion——恢复方法评测欠规范：计不计恢复调用直接翻转结论（0.900→0.2625 且多 93% 调用）；两种口径须事先声明。
23. arXiv:2612.13256 TRACE 污染效应随机化框架——保留(retention)≠分数通胀(inflation)：低剂量保留可测而通胀不可测；likelihood 审计高估通胀、准确率差是下界——检出污染≠结论被污染。
24. arXiv:2612.31630 judge 集成——strict agreement 最优（3 judge 同族中位 F1 0.57→0.80）；多数投票仅 +0.02。
25. arXiv:2612.01085 greedy 评测噪声地板（vLLM Blackwell）——请求顺序/编译缓存/设备/服务状态四源，须先测地板再谈差异（preregistered Rane 协议）。
26. arXiv:2612.34896 hyperactive AI 开发者 146,587 commits——中位提交 63 行（3-4 倍于前 agent 时代），项目每 33 天翻倍（前为每 42 个月），质量指标无恶化；三个基于 commit 的人力度量失效。
