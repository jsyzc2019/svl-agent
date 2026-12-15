# SAFARI 二次精研：Organizational Intelligence of LLM 综述（2026-12-15 重访）

> DOI:10.20944/preprints202612.0462.v1《From Organizational Context to Reliable Work: A Survey on Organizational Intelligence of LLM》（Zhang et al., Preprints.org, CC BY 4.0, 未同行评审）。
> 主 prereg `d9e69350`（初始 `96cd8eca`，追加 H7 后重锁，H1-H6 未改）；SID prereg `9f0c1c57`；30/30 锚点连续命中。

## 1. 最重要的结论：这是同一文献的二次精研，机制层零真空缺

本轮取证过程中发现——**这篇综述在 2026-12-13（§4S641）已被精研借鉴过**，且当时用 Akamai PoW 挑战直取了完整 HTML（1,292,520B，SHA `490c0142`），产出了候选探针 **`cross_functional_reliability_gate.py`（CFR）** 与报告 `SAFARI_ORG_INTELLIGENCE_CFR_20261213.md`，78 项守卫测试全过、全量 pytest 10031 passed。

而本轮我最初并未查到这份存量：preprints.org 直连被 Akamai 拦截（403 页 `landing.html` 落盘作受阻证据，challenge/cookie 临时页用后即删），退而用网页抓取工具只拿到 **PARTIAL 正文（截断于 §5.3）**。这是本轮最有价值的真实教训（见 §3）。

## 2. 综述机制 vs 本仓覆盖（BIA 逐维）

综述的 CMWE 框架：Context grounding（C）→ Modeling（M）→ Work patterns（W）→ Evolution（E），加系统级质量三维 normativity / robustness / scalability，主张 holistic evaluation（功能 × 质量二维）。

| 维度（prereg 假设） | 论文机制 | 本仓覆盖 | 判定 |
|---|---|---|---|
| H1 CMWE 四维 + 双向反馈闭环 | C↔E/M↔E/W↔E，经验反馈驱动机制改进 | CFR D1-D5 + self_evolving + knowledge_cycle | fully_covered，不重造 |
| H2 系统质量三维 | normativity/robustness/scalability 正交于功能维 | **CFR D4**（三维须分别 present） | fully_covered，不重造 |
| H3 work-state transition 三态 | "distinguish successful action execution, actual changes, valid work-state progression"；WoW 32%→4% | **CFR D3**（action_done/state_changed/valid_transition） | fully_covered，不重造 |
| H4 反馈驱动演化 | Context/Modeling/Working/System Evolution，联合优化且保可靠 | CFR D5 + self_evolving | fully_covered，不重造 |
| H5 权限约束 + 跨系统改动生效核验 | state-conditioned execution 满足 authority constraints；verify changes actually took effect | CFR D1/D3 + implementation_authority_probe(IAP) | fully_covered，不重造 |
| H6 benchmark 覆盖缺口分析 | 30 benchmarks × (C/M/W/E) × (规范/鲁棒/可扩展)；验证机制分层 | CFR + evaluation_rigor + claim_wording_ladder | partially_covered，不新增 |
| **H7 取源去重纪律** | （本轮涌现，非论文本身）同一文献换标识被当新文献重复取源 | knowledge_cycle --dedup 仅认 arXiv ID，实测对 DOI 0 命中 | **genuine_gap → SID** |

**机制层结论：零真空缺。** 综述所有可借鉴机制已被 CFR + 相邻探针覆盖。按 BIA 去重融优律与 §4S656 先例，不重复造同构探针。

## 3. 真正的新牙：SID（源身份归一化与复用纪律）

本轮真实踩坑链：
1. 用户二次请求同一文献 → 我直接取源，被 Akamai 拦截；
2. 退用网页抓取工具，仅得 PARTIAL 正文（截断 §5.3）——**比仓内已有的 PoW 直取 FULL 全文更差**；
3. `knowledge_cycle.py --dedup 10.20944` 与 `--dedup preprints202612.0462` 均 **0 命中**，尽管该文献早已沉淀；
4. 险些基于 PARTIAL 源重复造一个与 CFR 同构的探针。

这是"知识自循环"北极星下的真实工程缺口。代码化候选探针 **`svagent/source_identity_dedup_gate.py`（SID，SHA8 `9c778e45`）**，四判据：
- **S1 源身份归一化**：DOI / arXiv ID / 规范 URL / 标题指纹归一到同一身份，多标识冲突即 unresolved；
- **S2 存量检索复用**：命中已沉淀源须复用，不得重复取源；
- **S3 禁一手源降级**：不得用 PARTIAL/二手源替代已有 FULL 一手源；
- **S4 禁同构探针重造**：同一文献已有探针须复用/融优，不得新建同构探针。

selfcheck 27/27、live 4/4、守卫测试 42 项全绿。

**工程债记录（未修，供裁定）**：`knowledge_cycle.py --dedup` 仅按 `ARXIV_RE` 匹配，不认 DOI/URL/标题指纹。修复需改 `tools/` 基础设施（扩展标识归一化），属用户裁定范围，本轮只记录并以 SID 候选探针沉淀判据。

## 4. 交付物

- `research_org_intel_20261215/`：`sources.json`（5 源 SHA，含 403/challenge 页作受阻证据）、`survey_text.txt`（PARTIAL 逐字正文 17329B）、`anchors.json`（30）、`prereg.json`+sidecar、`sid_prereg.json`+sidecar、`result.json`。
- `svagent/source_identity_dedup_gate.py`（SID）、`tests/test_source_identity_dedup_gate_20261215.py`（42 项）。
- 本报告 `SAFARI_ORG_INTELLIGENCE_REVISIT_20261215.md`。

## 5. 边界

候选探针代码化≠采用（§9c）。SID 是取源纪律判据，不是"本仓已具去重引擎"的自证；selfcheck 全绿≠有效（KB-R07）。PARTIAL 正文与所有 benchmark 数字不作能力证据。不进 verdict/门禁、不翻三值六字段、不自封 GREEN、不联网不 spawn、不涉凭据、不修 tools 基础设施。终裁权在用户。
