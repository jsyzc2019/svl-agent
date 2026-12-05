# DeepInfer 推理部署深度借鉴：确定性、时效与可复现的工程化（2026-12-02）

## 授权边界与纪律声明（先声明，防越线）

本次为"研究借鉴"，只做只读精读与机制编译，不落代码、不注册 `_LAZY`、不解锁 GATED、不进判定、不改任何已锁证据、不改被评 judge、不自封 L5、删仓否决权完好。判据草案只写在本报告（仅设计不实现），与前几篇 C/F/S/I/S 族并列，不是新体系。判定三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`。本次出域是用户明确指定两个链接，属授权范围；DS/OR token 未动、未驻留环境变量。

---

## §0 事实分级（全部一手，逐条标注）

| 来源 | 抓取方式 | 核实情况 |
|---|---|---|
| DeepInfer README | curl raw + WebFetch 双路 | 118 行完整拿到；特性清单、环境变量、`DEEPINFER_BATCH_INVARIANT`/确定性 `seq_seed`、开源边界清单、硬件型号、Apache 2.0、benchmark 配置（P 4 卡/D 64 卡 SM100；Ascend 8/64）全部一手核对一致 ✅ |
| `doc/inference_deployment_qa.md` | curl raw 完整 374 行（34,995 B）；WebFetch 摘要通道被截但本地原文完整 | 三大目标、EP/DP 选型、EPLB/DLB 参数、3FS 10+2 EC、TTL 分层、SWA bounded replay（128 token / 134 / 140）、DSpark 动态验证表（6 行 conc 数据）、容错配额 0.8 红线、special-token 注入防护、跨 chunk 状态机解析，全部从一手原文逐条读取 ✅ |

> 诚实边界：benchmark 的 Pareto 图是图片（prefill/decode 吞吐-延迟曲线），未读图内数值，只采信 README 文字给出的硬件规模与 sweep 说明。数字类主张（155 trillion tokens/day、$17.6/$47.5 per accelerator-hour、80% 完美平衡、+4–7% 动态验证增益）均为**作者自报**，非第三方核实，标为"自报"不背书为本仓预期。

---

## §1 DeepInfer 是什么（一手骨架）

DeepInfer 是驱动 DeepSeek 大规模生产服务的推理框架，本次开源的是**离线推理 + 规模化服务所需核心特性**；支持 DeepSeek-V4.1-Flash，NVIDIA SM100 GPU / 华为 Ascend 950 NPU。README 明确：**完整在线服务所需的 KV cache 系统、VE/Prefill/Decode 分离、DP 副本负载均衡"未包含在本版本"**（与内部基础设施紧耦合）。底层基于 vLLM，借鉴 SGLang/TensorRT-LLM，Apache 2.0。

QA 文档给出系统三大设计目标：① 多厂商加速器；② 用普通硬件组织 prefill（8 卡机）/decode（64–128 卡超节点）；③ **KV cache 保留 72 小时以上**做上下文复用。核心矛盾是吞吐与延迟双目标下，kernel/通信/调度/缓存联合优化。

---

## §2 与本仓纪律的直接同构（本篇最有价值的部分）

### 2.1 Batch-invariant inference ≈ 本仓"统一 flip 重跑"消除口径漂移

- README：`DEEPINFER_BATCH_INVARIANT=1` → "keep model results identical across **different batch compositions**"；确定性采样还需 `DEEPINFER_ENABLE_MTP_VARLEN=0` + 固定 `seq_seed` → "identical outputs for identical input tokens and sampling parameters"。
- **同构判断（核心）**：这正是本仓 §4S277 统一随机化重跑要解决的事——原 `PURE_RULE_HELD_OUT` 因 all 与 seen/unseen 用**两次独立 flip 随机化**导致 `100+219≠322`。本仓的药方（固定 seed 20261202、三块从同一批 records 切出、六项 delta 全 0）与 DeepInfer 的 batch-invariant 是**同一个不变量**：结果不应随"怎么分组/怎么批次"这种非本质变量而变。DeepInfer 把它做成生产开关，本仓把它做成预注册纪律——**工程级 vs 科研级的两套表达**。

### 2.2 写失败不报、读时严格校验 ≈ 本仓"现场重算不信落盘"

- QA 第 193–195 行：KV cache 持久化用 write-back，"**Write failures are not reported to the engine, but the engine strictly validates data when reading it to ensure correctness**"。
- **同构判断（核心）**：与本仓 `verify_reproduction(result, records)` 现场重算、`evidence_consistency_probe` 不信任落盘字段而查内部自洽完全一致——**不靠写入时的承诺，靠读取时的校验兜底**。这是"append-only + sha 锁 + 现场重算"三件套的工业版佐证。

### 2.3 缓存版本元组 ≈ 本仓 sha 锁 + 口径绑定

- QA 第 197–201 行：KV 复用兼容性由 `(deployment configuration, model weights, user group)` 三元组判定；**模型权重/block 字节布局/tokenizer 改动、或改变 KV 值的框架改动，都禁止复用旧缓存**；且"从未在生产做过缓存格式迁移"。
- **同构判断**：与本仓 pre_digest 锁定协议、sha 锁证据、§4S284「口径不可混用」完全一致——**输入定义变了就别拿旧结果混用，宁可不复用也不做格式迁移**（=本仓宁可另存新证据、不覆盖旧锁文件）。

### 2.4 TTL 分层与 GC ≈ 本仓账本时效与盲区纪律

- QA 第 185–187、209–211 行：TTL 按流量分层——agent 72h（跨周末可复用）/chatbot 7 天（长尾命中重、丢了掉 0.5–1% 命中率）；回收完全交给 3FS GC 的 LRU + 水位线；"不追求理论最大命中率，基于生产测得的复用间隔，让 72h/7 天几乎覆盖所有可复用项"。
- **同构判断**：分层 TTL ≈ 本仓区分"权威口径 vs 历史留痕"（§4S278 口径替换只加声明不删历史）；"不追求理论最大命中率而看实测复用间隔"≈ 本仓不自封 GREEN、按实测证据说话。

### 2.5 冗余配额 0.8 红线 ≈ 本仓安全裕度/不越界

- QA 第 255–257 行："**scale-in is forbidden whenever quota utilization is above 0.8**"；保留 hot spare + 在线实例数始终高于算得需求。容错靠"PE/CE 配额冗余 + 请求级重路由"，不靠缩短单机重启时间。EP failover 用"当前健康 GPU 重新决定 EP size"。
- **同构判断**：与本仓守恒基线的裕度思维、GATED 冻结区不轻易动、`Ambient=0` 不靠"自动化提速"而靠结构性冗余一致——**安全来自结构冗余与保守阈值，不是来自把单点做快做激进**。

### 2.6 special-token 注入防护 ≈ 本仓来源污染防御（与 §4S285 直接呼应）

- QA 第 358–366 行：用户输入/工具结果里出现的 `<｜User｜>`/`<｜image｜>` 等**按普通 token 编码，防止文本注入控制 token 影响模型**；输出解析按 token ID 识别 `</think>`/`｜DSML｜`，"用普通 token 拼出的同样文本正确保留为字面内容，不获得触发能力"。
- **同构判断（核心）**：这就是 §4S285「最危险的失效是结论可信但来源污染」的**工业级具体案例**——把"看起来是控制信号其实是数据"反过来防（把"看起来是数据其实能当控制信号"挡住）。本仓 §4S271 GT 错位(`Best Answer` 当 `Correct Answers`)是同类污染的另一种形态。

### 2.7 单一自变量受控选择 ≈ 本仓 A 成色体检 / 可证伪纪律

- QA 第 65–69 行：不用 CP（实测端到端慢最多 5%、恶化 EP 负载平衡、加开销）、不用 TP（通信开销，模型装得下且 SLA 满足就不用）；选型"分析每个策略对 kernel 的影响 + 负载平衡影响 + 离线 benchmark 验证"。第 293–297 行：Mega MoE 在 EP>32 后不再提升，因为"内存带宽不是瓶颈后，更大 EP 引入通信/同步开销"。
- **同构判断**：与 §4S268 成色体检、单一自变量受控实验（§4S283 speedrun）、"绿灯只证明一件事"同频——**每个优化都要说清代价和适用边界，不迷信"越大越好/越多越好"**。

---

## §3 三层结论

### 可借鉴（机制词汇与工程视角）
1. **批组成无关性**作为一等不变量：任何"结果随分组/随机化/批次变"的地方都要锁死——把本仓统一 flip 重跑的纪律上升为显式不变量名。
2. **读时校验兜底**：不依赖写入承诺，读取方现场重算/校验（本仓已有，可作为对外表述的工业佐证）。
3. **版本元组判定复用资格**：输入定义变则不复用、不做格式迁移（对应 sha 锁 + 不覆盖旧证据）。
4. **按实测复用间隔定 TTL、分层管理**：权威口径 vs 历史留痕的时效分层。
5. **冗余 + 保守阈值换安全**：0.8 红线、hot spare、请求级重路由——安全来自结构不是速度。
6. **注入防护的连接号/字面量分离**：控制信号必须用不可伪造的标识（token ID / sha），文本拼写相同不作为凭据。

### 需改造（范畴不同，不能直接搬）
1. DeepInfer 是 GPU/NPU 推理框架，处理的是 KV cache/EP/DP/显存；本仓是账本 + 只读探针 + 判定纪律，**不引入任何推理框架依赖**，只借不变量与校验思想。
2. 72h TTL、3FS EC、EPLB 重分配等是大规模在线服务工程，本仓无对应场景；只借"分层时效 + 结构冗余"的抽象。
3. batch-invariant 在推理引擎里靠 CUDA 核/CUDA graph 实现；本仓靠预注册 seed + 单一 records + 现场重算实现——同不变量、不同实现层。

### 不可照搬（红线）
1. **不采信作者自报数字**（155T tokens/day、$17.6/$47.5、80%、+4–7%）为本仓预期或结论。
2. **不把"未开源部分"（KV cache 系统、负载均衡）当作可核验事实**——文档明说未含在本版本，相关机制只借文档描述的思想，不假装验证过代码。
3. **不因 DeepInfer 有 batch-invariant 开关就把本仓判定 GREEN**——开关是工程实现，本仓判定三值不变。
4. 不注册 `_LAZY`、不进判定、不为 DeepInfer 背书、不动 token。

---

## §4 判据草案（仅设计不实现，与前几篇同族）

> 命名 INV（invariant）族，与 C/F/S/I/S 族并列，非新体系；本轮只写不落代码。

- **INV1 批组成无关**：同一证据的结论不得随分组/随机化/批次变化；变化即视为口径漂移，须锁定单一自变量重跑（承接 §4S277）。
- **INV2 确定性可复现**：相同输入 + 相同参数 → 相同输出；固定 seed 与协议摘要（pre_digest）须前置锁定。
- **INV3 读时校验**：任何落盘结果在使用前必须现场重算/校验，写入成功不作为正确性凭据。
- **INV4 版本元组复用**：输入定义（配置/数据/编码）任一变化即禁止复用旧结果，不做"格式迁移"式混用。
- **INV5 时效分层**：权威口径与历史留痕分层管理，TTL 按实测复用间隔定，不追求理论最大命中率。
- **INV6 结构冗余换安全**：安全靠保守阈值 + 冗余 + 重路由，不靠把单点做快做激进；`Ambient=0` 与 GATED 不动。
- **INV7 控制信号不可伪造**：来源/凭据/结束标记用不可由普通文本伪造的标识（sha / token ID / 元数据结构），字面相同不作为凭据。

---

## §5 验收与不变项

- **证据**：README 118 行 + QA 374 行均一手完整核到；benchmark 图片数值未读、作者自报数字标"自报"不背书；未开源组件明确标注。
- **守恒**：`total=100/pass=94/noc=6/viol=0`、盲区 `98/98/98`、三值 `GAP_INCONCLUSIVE/consumed=False/is_gate_verdict=False`、`Ambient=0`，与基线完全一致、零漂移。
- **文档**：零外链、零 script、零 token 明文。
- **不变**：未改任何 sha 锁证据、未解锁 GATED、未注册 `_LAZY`、未进判定、未改被评 judge、不自封 L5、删仓否决权完好；DS/OR token 未动、未驻留环境变量。终局裁定权在用户。
