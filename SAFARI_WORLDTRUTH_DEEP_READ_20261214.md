# WorldTruth 深度研读与借鉴报告

> 自主 Safari R6 · 2026-12-14 · prereg SHA `a56b5b5a`（锁于任何探针代码前）
> 目标：<https://worldtruth-benchmark.github.io/>（WorldMind Team / Tongji University）

## 0. 边界声明（先读）

- 本项目所有 benchmark 数字（506 模板、14 失败模式、FEP 分数、相关系数、排名）均为**作者 self-reported**，按 KB-RSI07 折价，**只作结构锚点，不作能力证据**。
- Failure Explorer 动态案例区显示 "The case data could not be loaded."，未加载成功，**不取证、不推断**。
- 本轮只借"评测协议的结构纪律"，**不实现机器人仿真 / 世界模型 / 视频生成**；候选探针代码化≠采用（§9c），不进 verdict / 门禁、不翻三值六字段、不自封 GREEN、不联网不 spawn、不涉凭据。终裁权在用户。

## 1. 取证方法（三源交叉）

站点为静态 SSR（99KB HTML，正文可读），非 SPA 壳。取三份一手源交叉验证，结论一致：

| 源 | 内容 | SHA256(8) |
|---|---|---|
| `downloads/home.html` | 主页原始 HTML | `cc2f93a5` |
| `downloads/home_text.txt` | 主页正文（631 行） | `72451f80` |
| `downloads/arxiv_abs.html` | arXiv:2612.11851 摘要 | `7516bcf9` |
| `downloads/github_repo.html` | GitHub 仓库页 | `bbcaa904` |
| `downloads/github_readme.txt` | README 正文 | `1434af63` |

- 逐字锚点 **15/15** 在落盘正文连续命中（`anchors.json`），先于代码锁定 `sources.json` / `anchors.json` / `prereg.json`。
- 三源在核心定义（success hallucination / failure fidelity / 506 模板 / 五维评估）措辞一致，互为佐证。

## 2. 项目结构判断

WorldTruth 是一个**机器人世界模型的失败保真度基准**，不是平级文献。其结构化组件：

- **问题定义**：机器人世界模型把"失败的机器人动作"模拟成"成功结果"，即 **success hallucination（成功幻觉）**，掩盖风险、导致对策略的过度乐观评估。
- **失败模式分类法**：14 种失败模式 / 4 类（Approach & Localization / Contact & Grasping / Motion & Bimanual / Placement），覆盖 50 个任务。
- **构建流水线**：Agent-driven harness = Construction agent → Simulation & recording → Review agent → Manual verification → Outputs（506 模板 + 视频 + 轨迹 + 描述），并含 Feedback & revision 反馈闭环。
- **评测框架**：五维（Visual / Temporal / Action / Physical / **Failure-event consistency**），两套赛道（Track A 动作条件 / Track T 文本条件），10 个指标。
- **核心指标 FEP**（Failure-event Preservation）：复现参考失败的视频比例，唯一同时适用 A/T 两赛道、直接度量核心目标的指标。

## 3. 可借鉴的结构纪律（四个候选维度）

### 3.1 失败场景对照（success hallucination 的可检面）
> 原文："We evaluate ... on our benchmark alongside successful scenarios for comparison."

只在成功场景评测会系统性地把失败幻觉隐藏起来。异常率对比表显示同一模型在 RoboTwin-Clean50（成功/干净集）VAM 异常率近 0%（WoVR 0.00%），在 WorldTruth（失败集）升至 4.40%——**成功集高分不代表失败被正确处理**。这是"评测套件必须含失败场景并与成功场景对照"的可操作纪律。

### 3.2 指标-目标解耦（代理质量分 ≠ 目标保真）
> 相关性表：PSNR-FEP 0.19、SSIM-FEP 0.15、JEPA-FEP 0.28、MS-FEP 0.00。

传统视觉保真 / 时序稳定指标与失败事件保真度几乎不相关。即"画面好看 ≠ 失败被复现"。这与本仓 KB-R07"自洽≠有效"、proxy 下界纪律同向，但落点不同（见 BIA）。

### 3.3 失败保真度独立计分（FEP 单列）
FEP 作为独立指标单列，不被 PSNR/SSIM 等聚合质量分吞并。这是"对核心目标直接计量，而非用代理分替代"的纪律。

### 3.4 失败模式分维披露
> 原文："Failure-event preservation across fourteen failure modes."

按 14 失败模式分维报告 FEP：C3（Incomplete articulation）多数模型 100%，A2（Undershoot）普遍仅 22–40%。聚合 FEP 掩盖尾部模式差异——**分维披露是发现局部缺陷的前提**。

## 4. BIA 去重判定（H1–H5）

| 假设 | 判定 | 依据 |
|---|---|---|
| H1 success hallucination（失败模拟成成功） | **真缺项（交集处）** | `negative_result_preservation` 判失败假设留存供剪枝、`silent_failure_honesty` 判自验证 verdict 系统的静默失败定义/自审/校准，均不判"评测套件是否含失败场景并与成功场景对照" |
| H2 代理指标≠目标（PSNR/SSIM 与 FEP 弱相关） | fully_covered_existing | `proxy_bound_discipline`（下界代理误当上界权威 / 远离用途指标做门禁）+ KB-R07 已覆盖，不重造 |
| H3 不适用指标标注仅供参考、不进判定（Track T 的 VAM） | fully_covered_existing | 本仓六字段 `enters_verdict=False / is_gate_verdict=False / consumed=False` 已是该纪律的结构化落地 |
| H4 构建-独立审查-人工验证闭环 | partially_covered_non_isomorphic | `evaluator_independence_honesty`（judge 降为 advisor / 能力不相交角色）、`review_flag_governance_gate`（flag 非裁决）已覆盖审查独立性；人工终检本仓有终裁权在用户的治理哲学，不单列探针 |
| H5 14 失败模式分维 + 按模式分解 | **真缺项（交集处）** | `equal_budget_band` 判三维预算匹配、`failure_causal_identifiability` 判内在缺陷 vs 上游级联，均非"失败保真度按模式分维披露、防聚合掩盖尾部" |

**收敛**：真缺项集中在 H1×H5 交集——评测协议层是否把"失败保真度"当作一等公民（失败场景对照 + 独立计分 + 分维披露）。落一枚候选只读探针 FFE。

## 5. 交付物

| 文件 | 说明 |
|---|---|
| `svagent/failure_fidelity_evaluation_gate.py` | FFE 候选探针，三判据：失败场景对照 / 失败保真独立计分 / 失败模式分维披露 |
| `tests/test_failure_fidelity_evaluation_gate_20261214.py` | 38 项守卫测试 |
| `research_worldtruth_20261214/` | 五份一手源 + sources/anchors/prereg + SHA |

FFE 三判据（受控枚举 + 真 bool，字面串/整数伪装一律 `FFE.INVALID_INPUT`）：

1. `check_failure_contrast`：须同时含失败场景 + 成功场景并作对照；缺失败场景→`OPTIMISTIC_BLIND`，缺成功基线→`NO_SUCCESS_BASELINE`，无对照→`NO_COMPARISON`。
2. `check_fidelity_axis`：失败保真度须独立计分；仅聚合质量分→`FIDELITY_ABSORBED`。
3. `check_per_mode_breakdown`：须按失败模式分维披露；仅聚合分→`AGGREGATE_MASKS_TAIL`。

- `audit()` 首红短路、不事后加权；`selfcheck()` 20/20；`live_shots()` 5/5。
- 六字段固定：`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`。
- flag `FFE_PROBE_SCORED` 不自封 GREEN；不注册 `_LAZY`、不定义 `live_regression`（用 `live_shots`），盲区计数不变。

## 6. 验收

- FFE 守卫测试 **38 passed**；selfcheck 20/20、live 5/5。
- 冻结面 `b030e858` / 账本前 2400 行 `b7a34ffd` 零漂移；三值 `GAP_INCONCLUSIVE / l3=false / absolute=false` 与六字段未动；QUICK GREEN、manifest 4160 文件全等。
- **全量回归**：10902 收集 / 10862 passed / 2 skipped / 13 subtests passed；**38 个 `*_selfcheck_conservation` 守恒测试失败**。根因与本轮 FFE 正交（FFE 不进 100 项 selfcheck）：P0 安全扫描 `boundary_attestation._scan_sensitive` 全仓冷扫描随历史取证文件累积达 10.35s，稳定超过 `run_mechanism_selfcheck` 的 10s 硬超时；缓存热态 total=100/pass=94 GREEN，功能无回归。
- 用户裁定"授权性能优化"后评估：零语义漂移方案（字节级前缀预筛，全仓对拍 diff=0，10.35s→2.42s）会触发 P0 地基 SHA 强一致连锁（触及不可改的 prereg pre-lock），扩散不可控，依程序正义**回退全部优化**、工作区恢复干净态（详见账本 §4S661b）。该超时债为既有工程债，留待专门裁定 P0 地基可控演进路径，不在本轮借鉴范围。终裁权在用户。

## 7. 借鉴价值一句话

> 一个评测体系若不把"失败是否被忠实复现"当作一等公民——含失败场景对照、独立计分、分维披露——那么它的高分衡量的只是"看起来对"，而非"错的时候也忠实"，这正是 success hallucination 的温床。这条纪律可迁移到本仓任何"以聚合分判定系统是否可靠"的场景。
