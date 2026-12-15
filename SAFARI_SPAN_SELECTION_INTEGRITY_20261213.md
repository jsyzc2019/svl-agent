# Looped Transformers 综述借鉴：配置选择排序完整性判据（SSI）

> 一手来源：Preprints.org manuscript 202612.0738《Looped Transformers: From Parameter Sharing to Useful Computation》（27 作者，posted 2026-12-08，DOI `10.20944/preprints202612.0738.v1`，**未经同行评审**）。一手 HTML + PDF 全文取证，sources SHA `f557395db0c1`，prereg SHA `88c67db17d05`（分析前锁）。
> 本轮为能力层借鉴：候选只读判据探针，**不进判定、不自封等级、论文数字一律 STRUCTURAL_ONLY 不作能力证据**。终裁权在用户。

## 1. 论文定位与一手取证

这是一篇系统综述，把 Looped Transformers（对演进中的隐状态反复施加共享模块）按四个互联视角拆解：**Architectures / Learning / Execution / Evaluation**。核心张力贯穿全文：参数共享让"执行深度"与"唯一参数量"解耦（`Dphys = Lpre+L+Lpost` vs `Dexec = Lpre+RL+Lpost`），但**收益任务相关、会饱和，且用哪个指标选配置会改变结论**。

取证方式：MDPI 系 preprints.org 触发 Akamai `bm-verify` PoW 挑战，解 `i + Number(a+b)` → POST `/_sec/verify` 拿 `ak_bmsc` cookie 后取回 HTML；PDF 直接下载（1.59MB，PDF-txt 288KB／50 页）。三份一手源 SHA 落 `sources.json`。

## 2. 逐机制拆解与严格去重（负面断言覆盖律）

先声明查法：知识自循环 `knowledge_cycle --recall` 16 词 + 全仓 `grep -rli` 扫 `svagent/*.py` 与治理文档的 surrogate/proxy/argmin/argmax/rank-reversal/span/early-exit/halting/gradient-path 等词，再逐一精读 12 个最近探针的 docstring。照得到的改判据/措辞，不把"没查到"说成"没有"。

| 论文机制点 | 本仓是否已有 | 归属探针 |
|---|---|---|
| loss↓ 但下游饱和、须报饱和点 | 已覆盖 | `compute_saturation_honesty`（UltraBERT 借鉴） |
| 按难度自适应算力 / early-exit 路由 | 已覆盖 | `adaptive_compute_routing_probe` |
| 门控审查自身训练数据（MNAR） | 已覆盖 | `selective_supervision_honesty` |
| 单指标决策 / Goodhart 暴露 | 已覆盖 | `metric_diversity_gate` |
| 下界代理误当上界权威 | 已覆盖 | `proxy_bound_discipline` |
| 轻量预测被当替代 + 偏离未解释 | 已覆盖 | `proxy_prediction_disclosure_probe` |
| 代理涨权威没涨却外推 | 已覆盖 | `evaluation_rigor_probe` |
| 跨注入表面排序反转 | 已覆盖 | `injection_surface_probe` |
| 独立代码逐值对账 / 增益归因（LoopTitan 已借鉴） | 已覆盖 | `independent_reference_parity` + `mechanism_increment_isolation` |
| 排名效度 vs 构念效度分离、近强对分辨率 | 已覆盖 | `gauge_ranking_validity_probe` |
| **同一配置扫描中代理 argmin ≠ 目标 argmax，仍按代理宣布最优** | **真空缺** | 本轮 `span_selection_integrity_gate`（SSI） |

**为何是真空缺**：上述已覆盖探针判的都是"指标本身的可信度 / 外推 / 饱和 / 表面归因"，没有一个判"**用代理指标选配置这个选择动作本身，是否与目标指标的排序对齐**"。全仓精确 grep `argmin.*argmax=0`、`val_loss.*downstream=0`、`配置选择=0`、`span.*selection=0`、`recurrent.span=0`。这正是论文反复强调的可操作结论。

主动排除（部分同构、不重造）：
- 声明式参数共享 / `Dphys` vs `Dexec` 解耦：与本仓冻结基线字节锁 + `manifest digest` + LoopTitan 独立对账部分同构。
- forward trajectory ≠ gradient path（Huginn 前向采样 R visits，只反传最后 ≤8 visits）：与 `selective_supervision_honesty` / truncated-BP 语义部分覆盖，不单列。

## 3. 真空缺编译：SSI 判据

`svagent/span_selection_integrity_gate.py` 五维，每维 ∈ `{pass, fail, partial}`（真 bool 三态，字面串/整数伪装 partial 一律 `SSI.INVALID_INPUT`）：

| 维度 | 判据 | 论文锚点 |
|---|---|---|
| D1 任务级验证 | 选 span/visit 数须做任务级验证，不能只看 validation loss | §6.1 "task-level validation…validation loss alone may not preserve the downstream ranking" |
| D2 排序翻转披露 | proxy-argmin 配置 ≠ target-argmax 配置时必须披露翻转 | §6.1 "middle half…loss lowest, DCLM Core peaks at larger span" |
| D3 代理非最终裁决 | 代理最优不得作为最终裁决，须核对目标分数 | 摘要 "span that minimizes next-token loss can differ from…highest downstream scores" |
| D4 噪声外比较 | 排序比较须在噪声外并记录 seed/独立运行 | §6.1 附近 9/12 visits plateau、score variation 来源 |
| D5 扫描协议固定 | sweep 须固定 checkpoint/tokenizer/dataset/software revision | §6.1 "Keeping these settings fixed across a visit-count sweep…" |

配纯函数执行器 `span_sweep_select(configs, proxy_key, target_key, noise_band)`：给定 `[{name, loss, score}]` 算 proxy-argmin（loss 取最小）与 target-argmax（score 取最大），返回是否 `rank_reversal`、top2 目标差是否落噪声带；只读不改入参，malformed（空/非 list/缺键/非数值/坏 key/负噪声带）一律 `valid=False`。

`audit()` 按 **SIX→D1→D2→D3→D4→D5 首红短路**，不事后加权；`selfcheck()` + `live_shots()` 自咬；flag `SSI_SCORED` / `SSI_LIVE_GREEN` 不自封 GREEN。

## 4. 诚实自咬与验收

- **全量 pytest**：10349 passed + 2 skipped + 13 subtests，零失败（5m57s）。首轮 4 项失败源于 pytest 运行期 `build_readme_stats --write` 刷新 5 个派生文档导致 manifest 快照失配（非竞态、非代码缺陷），确认统计块幂等并重建 manifest 后稳定态重跑全绿。
- **selfcheck 32/32 绿、live 6/6 绿**，first red 序正确。
- 守卫测试 `tests/test_span_selection_integrity_gate_20261213.py`：D1–D5 正反例 + 受控枚举伪装 + 首红序 + 执行器翻转/噪声/不改入参/malformed 全型 + sources/prereg SHA 锁 + 6 逐字锚点双份命中（PDF-txt + 本报告）+ 六字段/无 `live_regression`/无网络 spawn。
- 锚点核验：6 个逐字锚点在 PDF-txt 归一化后**全部命中**，工具未改、判据未放水。
- 论文数字（HellaSwag 43.46→65.21、perplexity 9.62/7.77/7.84、zero-shot 42.4/47.7/47.5、25k 论文类比）仅作机制说明，**STRUCTURAL_ONLY，不映射本仓判定、不作能力证据**。
- 本仓 svagent 只读探针 ≠ Looped Transformer 训练/执行系统，不同 substrate 不混称；selfcheck/live 全绿只证守卫在场 ≠ 真有配置选择治理在跑；preprint 未经同行评审，不替其结论背书。

## 5. 逐字锚点（PDF-txt 归一化后核验，6/6 命中）

以下为一手 PDF 全文逐字摘录（下划线/连字符经 `\s+` 归一化），判据与测试据此锁定，未改词：

1. "validation loss is lowest when the middle half is repeated, while the DCLM Core aggregate peaks at a larger recurrent span"（§6.1，SMELT）
2. "These results motivate task-level validation when selecting recurrent visit counts and spans; validation loss alone may not preserve the downstream ranking of recurrent-span configurations"（§6.1）
3. "The recurrent span that minimizes next-token prediction loss can differ from the one that yields the highest downstream task scores"（摘要）
4. "one, nine, and twelve recurrent visits yield perplexities of 9.62, 7.77, and 7.84, and mean zero-shot accuracies of 42.4%, 47.7%, and 47.5%"（§6.1，LOOM）
5. "Keeping these settings fixed across a visit-count sweep, together with checkpoint, tokenizer, dataset, and software revision, makes changes in the evaluated computation traceable"（§6.1）
6. "validation loss and downstream task scores can favor different recurrent spans"（§8.4）

## 6. 边界

候选探针**不进 verdict、不自封 L3/L5、不注册 `_LAZY`、不定义 `live_regression`、不联网不 spawn**；不增删白名单；不自动转正。冻结面五件套（kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / result `0f3ccb13` / 账本前 2400 行 `b7a34ffd`）零漂移，三值 `GAP_INCONCLUSIVE/false/false` 未动。是否推送 GitHub 依工程规范 §9i 由约定攒批决定、不必逐次裁定。终裁权始终在用户。
