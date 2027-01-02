# 端侧模型 Cactus 配置论证（用户指令「看看这个端侧模型，论证本仓Agent是否需要配置」）| 2027-01-02 16:42

- **对象**：github.com/cactus-compute/cactus（v4.4.4，Apache 2.0，36 页 README 一手）+ 沙箱实测。
- **一手 URL**：GitHub README、HF Cactus-Compute/cactus（engine 4.2.2）、包内 fetch.py 源码（PLATFORMS/WHEEL_TAGS/SHA pin 一手）。

## 一、对象是什么（一手）

Cactus = 面向消费设备的 sub-50MB 端侧智能栈：Needle 3（50MB 级 agentic 工具调用/结构化抽取/嵌入）、Whistle（7 语言语音转写）、Mirage（视觉描述+微调）、MLX 后端（仅 Apple Silicon + macOS 26 + Python 3.12，Nemotron-3.5-120B-CQ）。pip 一包分发，首次使用下载引擎+权重，内置 SHA256 pin 校验（fetch.py：MANIFEST_SHA256 bf121e6c…、模型 SHA 逐字节锁）。官方 PLATFORMS 16 平台：macos/windows/linux（x86_64+arm64）/android/ios/tvos/watchos/wasm——**linux-x86_64 在列**。

## 二、沙箱实测（本仓一手，2027-01-02 16:36-16:42）

| 项 | 结果 |
|---|---|
| 安装（python3.11 -m pip） | ✅ cactus-compute 4.4.4，import OK |
| 平台兼容 | ✅ linux-x86_64 wheel 存在且加载成功（源码 fetch.py:26-30 + 实测） |
| 玩具工具调用（get_weather） | ✅ 完全正确：call→execute→respond，city=Lagos/temp_c=27/sky=clear，confidence 0.99 |
| 性能 | prefill 1696.6 tok/s、decode 401.3 tok/s、**峰值 RAM 154MB**、单轮 0.5s 级 |
| 复合多跳任务（读文件→计数→判定→拟策略） | ❌ **立即幻觉**：编造不存在路径（/docs/policy.pdf）发起调用、function_calls=[] 与 results 内 3 调用不一致、未读取真实 /workspace/AGENTS.md |
| 网络 | ❌ 直连 huggingface.co 受阻（curl 15s 无响应），须 HF_ENDPOINT=https://hf-mirror.com 镜像旁路方可下载（镜像 200 实测） |
| 遥测 | 默认开启匿名使用计数，须 CACTUS_TELEMETRY=0 显式关闭（README+源码 _telemetry.py 一手） |

## 三、本仓需求侧现状（一手）

1. **运行宿主**：云沙箱 Ubuntu x86_64（32 核/129GB）——非消费设备；本仓全部器官（kernel/svagent/tools/8196 pytest 用例）跑于云端，无设备端执行体。
2. **外部模型边界已存在**：OPERATING_AUTHORITY §3/§65——外部大模型仅作能力层提议器、key 仅内存、不进判定链、采纳须确定性验证+held-out 差分；OR 通道实测不可用（402+区域限制）如实记录。
3. **真实短板（§4S850 研判）**：收敛最后一公里依赖用户（adopted_strategy 全仓 1 条）、SAFARI→提案转化≈0、会话性记忆蒸馏稀疏、外部模型验证样本小（45 eval）——三个短板无一属于「推理成本/离线/设备端」类，端侧 sub-50MB 模型对三者**零贡献**。
4. **判定链红线**：内核不联网+确定性优先——任何 LLM（含端侧）本就只能进能力层；能力层现通道是云端强模型，换 50MB 模型=能力降级 4 个数量级（复合任务实测幻觉 vs 云端强模型 Round4 深读 11 篇一手全文）。
5. **WORK_ITEMS.md P0/P1/P2 无任何端侧/离线推理工作项**——需求侧无工作项支撑。

## 四、结论：**本仓 Agent 不需要配置 Cactus**

- **平台可配但需求不存在**：技术上 linux-x86_64 可装可跑（实测），但本仓没有端侧场景；「省成本/离线/隐私」三收益在本仓均不成立（沙箱即隔离边界、外部调用已有预算与边界治理、无离线需求工作项）。
- **能力错配**：实测复合任务立即幻觉；本仓任务面（论文深读/代码审计/KB 蒸馏/长程批处理）须强模型——配置它只会新增一条低能力通道。
- **新增边界负担**：HF 镜像旁路（本仓网络面新增依赖）、默认遥测外呼（须显式关闭）、引擎+权重供应链（虽有 SHA pin 但新增审计面）——收益为零的前提下只增攻击面与维护面。
- **不排除的未来场景（如实记录，非本轮依据）**：若用户将来裁定 WorkBuddy 移动端需要离线 agentic 技能（Android/iOS 一等支持、sub-50MB、Apache 2.0），Cactus 是候选栈——但属 WorkBuddy 产品层决策，且即便引入也应走能力层边界（提议器不进判定链、遥测关闭、SHA pin 核验）。

## 五、纪律声明

- 本轮全程只读+临时实验（/tmp 实测、审计报告落 /workspace 根），未改任何仓内机制/冻结面/判定；实验性安装（cactus-compute 4.4.4）留在沙箱 Python 环境未入仓依赖，遥测已以 CACTUS_TELEMETRY=0 关闭且未调用联网推理以外的任何外呼。
- 负面断言覆盖律：说「复合任务幻觉」「直连 HF 受阻」均附实测命令与输出；PLATFORMS 含 linux-x86_64 为源码一手，非猜测。
- advisor-only，不进判定链；配置与否终局裁定权归用户。
