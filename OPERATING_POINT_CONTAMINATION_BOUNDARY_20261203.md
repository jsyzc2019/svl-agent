# 操作点污染偏差一手深读（零缺项沉淀轮）

- 日期：2026-12-03（Safari 狩猎第三十轮，承 §4S331）
- 一手来源：arXiv:2611.29629《Contamination at the Operating Point: Train-Test Identity Overlap Inflates Low-FMR Face Recognition Accuracy by an Order of Magnitude》（Fu Dai / Kamal Taha / Naoufel Werghi / Maregu Assefa，2026-11-22，cs.CV/cs.CR；arXiv 官方 abs 一手摘要全文 + WebSearch 交叉验证；HTML 全文 458KB 已取）
- 裁决：**RD-3 零缺项沉淀（检测语义已覆盖 + 域特定）**，不落新探针。

## 1. 一手机制（只借语义，不映射数字）

问题：人脸识别系统在目标 FMR（false match rate）下选阈值，报对应 FNMR。部署常在 FMR≤10⁻⁶，但 benchmark 与训练语料共享身份。既有工作（Wu 2024）把偏差量成 10-fold accuracy 的小加法变化（≤1.01pp）。本文证明偏差**既不小也非常数**：是随 FMR 下降而放大的**乘法误差**。

四个一手发现：
1. **null 校准检测器**：用 null 分布校准（而非手调阈值）审计 train-test 身份重叠——相对 WebFace42M，flag 88.6% MS1MV3 身份、14.3% IJB-C 主体，尽管 WebFace260M 公开去重叠明确点名 IJB-C；人工复核 100 个 flag 的 IJB-C 主体确认 69.2%，隐含残差重叠约 9.9%。
2. **操作点放大**：模型固定，仅移除测试集被污染身份，FNMR 在 FMR=10⁻⁴ 升 3.6×、10⁻⁵ 升 6.3×、10⁻⁶ 升 13.9×；同规模随机移除不产生此效应。根源是更短的 impostor tail 压低阈值。
3. **有效独立比较数**：IJB-C 在 FMR=10⁻⁶ 仅 2.7M 有效独立 impostor 比较，低于所有公认报告规则。
4. **零重叠协议**：用已知训练语料建 audited zero overlap 的 real-face 协议，可 resolve 到 FMR=10⁻⁸。

## 2. RD-1 对照本仓（为何不落新探针）

| 论文机制 | 本仓已有覆盖 | 判定 |
|---|---|---|
| null 校准检测器 + 人工核验残差（手调阈值 flag 虚高） | `detection_gap_probe`（检测缺口/评估自检发现/可检可修）、`control_coverage_probe`（denial 核实/ground truth 对账） | 已覆盖同构检测精神 |
| 同规模随机移除对照 | `diagnose_intervene_probe.check_placebo_control`、`gain_attribution_probe.check_compute_matching` | 已覆盖 |
| 单一操作点偏差不可外推为全范围常数 | `claim_rigor_probe.check_scope_extrapolation`（in_distribution→near_shift→far_ood 有序外推判定） | 已覆盖 |
| 有效独立比较数低于报告规则 | `evaluation_rigor_probe.check_delta_vs_noise`（样本量/噪声）、`gain_attribution_probe.check_significance_gate` | 已覆盖 |
| Anti-Hack 式校正报告 | `benchleaking_honesty`（本仓 §4S 早轮已落，源 arXiv:2611.21315） | 已覆盖 |

范畴判定：论文是 CV 人脸识别特定域（FMR/FNMR/impostor tail/face embeddings），本仓是 LLM 评估体系。四个机制的泛化版（null 校准、随机对照、操作点外推、有效样本口径）全部已在通用检测探针覆盖。硬造 `operating_point_contamination_probe` 只会把 scope/placebo/null-校准/有效样本重排，落入"又一个探针=又进步"的零缺项反模式，违反 §4S290 RD-3/零缺项反向纪律。

## 3. RD-3 沉淀的诚实性洞察

1. **乘法偏差不可当常数报**：把单一操作点（如 10-fold accuracy 的 +1pp）当作全范围偏差，会低估部署点（10⁻⁶）的真实放大（13.9×）。本仓报误差/增益须标注测量操作点，勿外推为常数。
2. **检测器本身须证伪**：flag 88.6% 但人工仅 69.2% 确认——检测器输出不等于真值。本仓任何"检测器报 gap/X"的结论须有独立核验（人工/第二判据/null 分布），呼应 `detection_gap`、`control_coverage.denial 核实`。
3. **对照须同规模随机**：证明"偏差来自污染身份"而非"任何移除"，须同规模随机移除对照。本仓判断"移除 X 导致改善"须排除"随便移除都改善"。
4. **有效样本量口径**：相关比较（共享身份）使有效独立样本远低于名义数，导致统计功效虚高。本仓报"N 个样本/比较"须核对有效独立数，呼应 `evaluation_rigor.check_delta_vs_noise`。

## 4. 边界声明

本轮零代码化、零新探针、零测试改动；未改权威态/判定/账本既有证据/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/不自封 L3L5/未开 WMA/未删仓；三值不变 Ambient=0，权威口径 0.6831 未变，token 真值 0 未驻留。终局裁定权在用户。
