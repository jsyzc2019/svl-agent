# 读后评：知乎《Agent, Self-Improvement, RSI 之后，OpenPhysics-Bench 与 RSI-Compass 正在重划 Agent 评估标尺》（二手综合解读）

- 来源：知乎专栏 狐伯特，2026-12-31 15:21，https://zhuanlan.zhihu.com/p/2121734042047534847
- 读取方式：WebFetch 取正文；本地 curl 返回反爬 stub 650B（`sources/zhihu.html` sha256 `9f34b38958de57704e58d72190b127fce59f265c585e2620231ec0bdf9c71b1a`，**非正文**，如实标注）
- 定位：**二手综合**（对 arXiv:2612.18501 OpenPhysics-Bench 与 arXiv:2612.18769 RSI-Compass 的串联解读 + 作者自拟的工程建议）
- 一手核对基准（本仓已存）：
  - `audit_openphysics_2612_18501_20261231/sources/paper.html`（OPB v1 全文）
  - `audit_rsi_compass_20270101/sources/paper.html`（RSI-Compass v1 全文）

## 一、一手核对（转述准确性）

| 文中表述 | 一手原文 | 判定 |
|---|---|---|
| 50 任务 / 7 子域 / 41 开放问题 | 一致 | ✅ |
| 20 种模型-Harness 配置，累计 1,200+ 次，6h 预算 | 「20 model–harness configurations across 1,200 autonomous research runs, with a six-hour budget per task」——恰为 1,200 次（非 1,200+），预算统一 6h | ⚠️ 微误（+ 号） |
| 30/41 超越已知参考、35 项新结果经独立验证与文献核查 | 一致（30 of 41；35 new scientific results; independent verification and literature comparison） | ✅ |
| 7 个量子纠错码表最优距离 / 周期三体轨道严格证明 / 5 等正电荷平衡点超 Maxwell 猜想 | 一致 | ✅ |
| 「不靠 LLM 裁判打分，改用程序化验证器 + Lean 4」 | 打分确为程序化 verifier + Lean 4；但 advance target 由 **43 名领域专家 95 份评审**判定，且「AI assistance permitted」；另有 1,482 条对抗回归套件（1,066 条负控制） | ⚠️ 漏关键环节（专家评审/对抗回归），「不靠 LLM」仅对打分环节成立 |
| 「由 JHU、UCSD、Stanford 等机构及 OpenRSI Foundation 联合发起」 | 论文列 JHU/UCSD/Stanford 等机构；代码在 GitHub 组织 OpenRSI-Foundation | ⚠️ 「联合发起」+ 机构清单未逐字见于一手 |
| 「登顶过 Hugging Face Daily Papers」 | 一手全文 0 命中 | ❓ 无法从一手核验（外部断言） |
| 代码 hypervolve-ai/rsi-compass | 一致 | ✅ |
| 容器隔离 + 哈希溯源 + 跑后 LLM 审计（4-judge） | 一致（两阶段容器、verifier 绑 artifact SHA-256、read-only LLM policy audit） | ✅ |
| YAML 里 `inner_budget_seconds: 21600 # 6h` | RSI-Compass inner loop 为 **2–8h/任务**（6h 是 OPB 的统一预算）；该 YAML 是作者自拟示例，非论文契约 | ⚠️ 自拟示例与一手混淆风险 |
| 「三阶台阶」「反向清单 6 条」「三步排查」 | 论文原文无此表述，属作者工程化综合 | 📝 二手观点（不是论文结论） |
| 「首次达标轮次/固定预算中位分」判 Retry Loop | 论文只要求重复试验报样本量与离散度、失败不剔分母；无 first-passage 指标 | 📝 作者推论 |
| 结尾「外环更新细粒度回滚与归因（同分布 +5% / 近迁移 −3% 时定位哪处改动）」 | 论文未解决（作者称缺口，属实） | 📝 二手指出 |

## 二、看法

1. **串线框架是对的**：OPB 解决「怎么验」（无已知最优解时以冻结 reference + 程序化验证器 + 专家评审判增量），RSI-Compass 解决「怎么分」（内环 R→T / 外环 R→R'，Tier 0/1/2 分层 + 防泄漏 + 近迁移）。这正是本仓两条 KB 卡族（KB-EXT-OPB-01/02、KB-EXT-RSIC-01/02/03）的同一结构，无新增一手事实。
2. **增量在「给人用的检查单」**：三步排查（先锚点→再循环边界→再迁移曲线）与反向清单（Retry≠RSI / Prompt 变长≠泛化 / 自评上升≠推进 / 小任务涨分≠架构升级 / 改代码≠免审计）教学价值高；对本仓机制是「已覆盖判据的另一套通俗表述」，不是新判据。
3. **有分寸的提醒**：文中把 OPB 写成「不靠 LLM 裁判」压掉了人体专家评审与对抗回归这一层——恰恰是 OPB 最强的一手环节（KB-EXT-OPB-02）；引用该文时须以一手为准，不能拿二手摘要替代。
4. **结尾的「工程缺口」在本仓已有部分对应**：`svagent/gain_attribution_probe.py`（HDA：T/O/G 三分归因）与 `svagent/component_attribution.py`（Where 四类：Prompt/Memory/Skill/Harness）已覆盖「多改点归因」的判据层；缺的是「自动逐项 revert 消融」工具——但本仓无多改点同批上线的场景，造工具即空转（§4 纪律）。

## 三、结论（是否可借鉴）

- **借观点，不借条文**：该文的检查单可作为对外解释本仓评测纪律的通俗版本；其自拟 YAML/pseudocode 不得作为论文契约引用。
- **不写 KB 卡**：三条主判据已由 KB-EXT-RSIC-01/02/03 与 KB-EXT-OPB-01/02 覆盖；二手源不满足 §13.4 一手 SHA 门槛；本仓无需新探针（HDA/component_attribution 已在）。
- **写回处置**：仅留档 + 落账（§4S904），不进判定链、六字段恒定。
