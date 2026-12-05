# DUaH（AAAI 2027）源码深读借鉴

> 阅读规则：§4S290 RD-1～RD-5。阅读日期 2026-12-02。零外链／零 script／零 token。
> 判定三值、`Ambient=0`、不自封 L5、删仓否决权、权威口径 `0.6831` 均未动。

## 〇、一手定位与证据分级（RD-4）

| 来源 | 性质 | 采信级别 |
|---|---|---|
| **GitHub `QinLab-WFU/DUaH` 官方源码**（README + train.py + loss.py + network.py + _network.py + _data.py + _utils.py + config.py + utils.py） | 论文配套实现，**逐文件 raw 一手抓取并精读** | S1 一手主体（机制判断依据） |
| 论文标题 *Deep Uncertainty-aware Hashing via Adaptive Supervision for Image Retrieval with Noisy Labels*（AAAI 2027） | 仓库 README 自述；AAAI 2027 录用通知 2026-11-30、会期 2027-02-16 | S1 元数据；**无独立 arXiv 全文核到** |
| 同组相关工作 DUaPH（ACM TOMM 2026, arXiv 版本见 Mendeley） | 同 QinLab 不确定性哈希谱系，非本文 | S2 背景，仅用于理解谱系，不采信其数字 |

**下载通道留痕**：git clone 与 codeload 整包两次均 TLS 超时失败（exit 28）；改用 GitHub raw 逐文件抓取成功，全部核心源码核到，深读不依赖整包。

**数字限定**：论文/仓库未公开可复现结果表（无 leads board 数值），README 只有运行命令；不对任何性能数字作事实采信，只借鉴**机制与代码纪律**。

## 一、核心机制（一手源码逐条）

1. **双头输出（network.py）**：`ResNet50Mod` 在共享 backbone 后接两个线性头——`x_semantic = embedding(x)`（语义嵌入）、`x_uncertainty = uncertainty(x)`（逐 bit 不确定度/方差信号）。不确定度不是展示量，而是进入损失。
2. **不确定性自适应监督（loss.py）**：`cos = 1 - (1 - cos_ori) * exp(-(D_var + 4) / (5 * D_mu))`。样本方差 `D_var` 越大，指数项越小，距离被压缩得越厉害 → **高不确定样本的监督贡献被降权**。这是"噪声标签鲁棒"的核心：让不确定样本少拖累决策边界。
3. **训练信号 vs 监控信号分离问题（train.py）**：训练批标签取 `batch_labels = noisy_labels[indices]`（训练可见的噪声标签）；但训练内 mAP 监控用 `calc_map_eval(m_ori.sign(), clean_labels)`（**训练不可见的干净 GT**）。噪声标签 PKL 在训练前一次性固定加载，训练中不生成噪声（`load_noisy_labels` 校验 0/1 二值、shape 对齐、changed_sample_rate 只作记录）。
4. **可复现纪律（train.py + _utils.py + _data.py）**：每个网格点 `seed_everything(seed)`（random/numpy/torch/cuda + cudnn.deterministic + benchmark=False）；`config.json` 落盘全部参数；query/dbase loader 用独立 `torch.Generator()` 保持 RNG 状态不被评估污染；`*.pth` 已存在则跳过（断点续跑）。
5. **评估者与被评对象隔离（_utils.py validate_smart）**：验证用 `deepcopy(model)` 移到独立 GPU、独立线程执行，与训练模型物理解耦；早停 `EarlyStopping` 只基于验证 mAP，patience=10。

## 二、本仓对照与代码化（RD-1 / RD-2）

| 机制 | 本仓现状 | 判定 |
|---|---|---|
| 训练内监控用不可见 GT（clean labels） | `backtest_integrity` 管回测污染、`benchleaking_honesty` 管 benchmark 分数污染、`invariant_probe.check_feedback_source_separation` 管反馈源——**均不覆盖"训练循环内部监控信号用了训练不可见 GT"** | **真缺项 → 代码化** |
| 不确定性降权监督 | `claim_rigor_probe` 管"过自信无校准"（声明层），`insight.CalibratedConfidence` 是置信度校准——**无"样本级不确定度应进入监督权重"体检** | **真缺项 → 代码化** |
| config 落盘 + 每网格点重置 seed + 评估者 deepcopy 隔离 | `invariant_probe.version_tuple`（配置/模型/用户组变即禁复用）、`evidence_chain` 锁完整性已覆盖同类纪律 | 已覆盖，RD-3 沉淀（外部印证） |
| 双线性头 / 汉明距离 mAP / ProxyAnchor-NCA 损失 | 纯深度学习哈希检索，与本仓判定/证据纪律**范畴错误** | RD-3 沉淀（不代码化） |

**新增只读探针** `svagent/noisy_supervision_probe.py`（不进判定、不注册 `_LAZY`、不读 key、不发网络、不写外部），三维体检，入参真 bool/受控枚举，字面串 `"yes"` 与整数 `1` 一律 `nsp_.INVALID_INPUT`：

| 函数 | 检出 GAP | 对应 DUaH 代码 |
|---|---|---|
| `check_in_loop_monitor_signal_leak` | `IN_LOOP_GT_LEAK`：训练信号用可见噪声标签、监控信号却用不可见干净 GT 且未声明 | train.py `clean_labels` mAP 监控 |
| `check_uncertainty_adaptive_supervision` | `UNCERTAINTY_NOT_WEIGHTED`：声称不确定性感知却让不确定度不进监督权重 | loss.py 方差加权距离 |
| `check_reproducibility_isolation` | `REPRO_ISOLATION_INCOMPLETE`：config 未落盘／seed 未每轮重置／评估者未解耦 | train.py seed_everything + validate_smart deepcopy |

- `audit()` 汇总多维 GAP；`selfcheck()` 12/12 可证伪（验证能检出反例，非"声明干净"）。
- **边界四值固定**：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True`；不自封 GREEN、不自封 L5。
- **与既有探针边界**：`backtest_integrity`（回测污染）、`benchleaking_honesty`（benchmark 分数声称）、`invariant_probe.check_feedback_source_separation`（反馈源分离）各管不同层面；本模块只管"训练循环内部监控信号来源"与"样本级不确定性加权"。

## 三、RD-3 举证沉淀（为何不可代码化）

- **双线性头 / 方差加权距离公式 / ProxyAnchor-NCA / 汉明 mAP**：范畴错误——本仓不是深度检索训练框架，无张量级监督对象，无法构造可证伪体检。
- **config 落盘 / seed 重置 / 评估者 deepcopy**：本仓 `invariant_probe.version_tuple` 与 `evidence_chain` 已有同构纪律，按"不重复造轮子"沉淀。

## 四、验收

- 新测试 `tests/test_noisy_supervision_probe_20261202.py`：**17 passed**。
- 探针 selfcheck：**12/12**，`flag=NOISY_SUPERVISION_PROBE_SCORED`（SCORED 非 GREEN 自封）。
- 全量相关回归（noisy_supervision + backtest + benchleak + invariant + feedback_compounding）：全绿零回归。
- 两个下载通道（git clone / codeload）超时失败已如实留痕；raw 逐文件一手核到，不影响结论。
- token 真值 0 命中；报告零外链／零 script／零 token。
- 判定三值 `GAP_INCONCLUSIVE`/`consumed=False`/`is_gate_verdict=False`、`Ambient=0`、不自封 L5、删仓否决权、权威口径 `0.6831` 均未动。
