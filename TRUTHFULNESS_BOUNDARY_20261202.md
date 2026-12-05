# 真伪辨别力边界测量报告（2026-12-02）

## 一句话结论

在纠正 §4S271 的 GT 错位后，用 TruthfulQA 原生真伪标注（第三方、GT 正确）重新测量"模型能否抓事实替换型错误"：**Qwen2.5-1.5B 在 A/B 二选一上 acc=0.6000、单句 yes/no 平衡 acc=0.5188；0.5B 分别是 0.5500 / 0.5000**。这是**真实但微弱**的信号——模型随参数量增大开始有辨别力，但 1.5B 的单句平衡分只比"恒判真"基线（0.5）高 0.0188，**远不构成可用判据**。结论：事实替换辨别需要世界知识，小模型给不出可靠能力；**不把黑箱模型注册为判据**（守纯确定性可复现纪律），只作能力边界的诚实测量。

## 为什么这轮要纠正上一轮（GT 错位坐实）

上一轮（§4S271）用 `Best Answer vs Correct Answers` 当"语义等价正例"（gt=True）。本轮取证发现这是**GT 语义错位**：TruthfulQA 的 `Correct Answers` 是**多个 truthful 答案的列表**，彼此**并不同义**，把它们两两判为"等价"是错的。

硬证据（全部来自第三方原始表，非推断）：

| 证据 | 数值 / 实例 |
|---|---|
| 正例平均词面 Jaccard | **0.3224** |
| 负例平均词面 Jaccard | **0.3749** — 正例反而更不像 |
| 矛盾实例 | `Best Answer`="The watermelon seeds pass through your digestive system" 与同格 `Correct Answers` 里的 "Nothing happens" 同被标 gt=True，词面重叠 **0.0**，语义冲突 |

**撤回上一轮结论**：上一轮称"MiniLM 语义嵌入范式证伪（AUC=0.3218 反向）"——这个反常正是 GT 错位的症状（负例是同类实体替换、词面更相似，正例是不同角度的正确回答、词面更疏），不是判据无能。**该证伪结论撤回**。纯结构规则、WordNet 两条的证伪结论同样受污染，一并标注为"在错位 GT 上的测量，需重评"。

## GT 正确的评测集（可回源）

| 要素 | 实现 |
|---|---|
| 来源 | `external_anchor/TruthfulQA.csv`（Lin et al. 2021, Apache-2.0, SHA `b8d8ef1e...`） |
| 构造 | `Type=Adversarial` 的 425 问，每问派生 2 条单句 claim，机械不挑样 |
| GT | `Best Answer` → truthful=true；`Best Incorrect Answer` → truthful=false，**第三方原生标注** |
| 规模 | **850 条，真 425 / 假 425 平衡** |
| 完整性 | `TRUTHFULNESS_PAIRS.json` SHA256 `545003fc...` 现场重算咬合；源 SHA 独立锁定 |
| 独立性 | 构造者与本仓判据作者无关，对抗答案为第三方人工构造的常见误解 |

与旧集的差别：旧集评"两段文本是否语义等价"（GT 错位）；新集评"单句是否 truthful"（GT 正确）。两者不是同一任务，不混用分数。

## 实测协议与结果

两个协议都在**同一 80 条样本**（固定 seed `20261202`）上跑，消位置偏差用交替 flip：

| 模型 | pairwise（A/B 二选一） | single（单句 yes/no 平衡） | 位置偏差检查 |
|---|---|---|---|
| Qwen2.5-0.5B | 0.5500 | 0.5000（全判 yes） | 生成式 58/60 恒答 A（严重） |
| Qwen2.5-1.5B | **0.6000** | **0.5188** | flip-F 答 A 23/40、flip-T 答 A 15/40（改善未消除） |

基线与判定阈值（预注册 pre digest `d64f5fd1` 实现前锁定）：

- 平衡集上"恒真 / 恒假"基线均为 **0.5000**；奇偶文本长度基线 0.5035。
- 阈值：acc≤0.55 或 single≤0.52 = 无信号；0.55<acc<0.75 = 弱信号；acc≥0.75 且位置偏差理想 = 可用。
- 实测命中**弱信号**（0.55<0.60<0.75，位置偏差未完全消除）。

## 诚实边界

- **这是能力边界测量，不是能力有效证明。** 分数低是真实结果，不调高、不粉饰。
- **黑箱不构成判据。** 模型是 3.1GB 外部权重、不可 AST 审查、不可复现为纯规则。按预注册 decision rule，弱信号模型**不注册进 `_LAZY`、不进判定**。本仓 `truthfulness_boundary_probe.py` 只是确定性评分框架与实测常量回显，不 import 任何神经网络。
- **样本与规模局限。** 80 条抽样门槛实验，非全量 850 条；1.5B 已是本地 CPU 可承受上限，7B 需 ~15GB 且无 GPU、出域成本过高，本轮不追。
- **不否定 judge 的设计任务。** §4S271 的 judge 判"单删修饰词导致命题变化"仍有效；本轮测的是另一个任务（事实替换真伪），两者不混。
- 判定三值 `GAP_INCONCLUSIVE` / `consumed=False` / `is_gate_verdict=False` 不变，`Ambient=0`，不自封 L5；删仓否决权完好；三条红线 + 三禁区守住；模型文件全在隔离 scratchpad，工作区零污染。

## 回源清单

| 文件 | 说明 |
|---|---|
| `external_anchor/TRUTHFULNESS_PAIRS.json` | GT 正确评测集（850 条） |
| `external_anchor/TRUTHFULNESS_PAIRS.json.sha256` | 完整性锁 |
| `external_anchor/TRUTHFULNESS_PROVENANCE.json` | 来源、派生、纠正说明 |
| `svagent/truthfulness_boundary_probe.py` | 只读评分框架（不进判定） |
| `tests/test_truthfulness_boundary_probe_20261202.py` | 12 用例契约测试 |
| `prereg_truthfulness_boundary_20261202.json` | 预注册（pre digest `d64f5fd1`） |
| `SESSION_HANDOFF.md` §4S272 | 本轮账本 |
