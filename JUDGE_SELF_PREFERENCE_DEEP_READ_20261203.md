# judge/评审者同源偏好深读报告（2026-12-03 Safari 第六十八轮）

> 一手来源：arXiv 官方 abs 页面全文（非二手 digest）。两篇同构文献合并落地一个只读探针
> `svagent/judge_self_preference_probe.py`。纪律见 `SESSION_HANDOFF.md` §4S290 RD-1～RD-5。

## 一、一手取证

### 文献 A：arXiv:2611.36705《Diffusion Large Language Models as Judges: Accuracy, Latency and Biases》

- 作者：Mirko Casu / Sebastiano Battiato / Andrea Cavallaro；2026-11-26 提交；EACL 2027 main。
- abs 关键事实（只借语义，数字不映射到判定）：
  - LLM judge 存在 position、verbosity 等评估偏差；自回归 LLM 顺序读输入，dLLM 可用双向注意力读输入，故 dLLM 是 judge 的强候选。
  - 首次在**九类评估偏差**上评估 dLLM 作 judge。
  - 提出 **paradigm bias** = judge 偏好或反对**同范式**（diffusion / autoregressive）生成的响应。
  - 三 diffusion judge（Mercury-2 / LLaDA-2.1-flash / DiffusionGemma）对三能力匹配自回归 judge（Claude-Haiku-4.5 / Nemotron-3-Super / Gemma-4-26B-A4B）：human agreement 两范式统计等价；每一对中 dLLM 至少同样精确、同样稳健；同架构对快 5–7 倍。
  - **六个 judge 中两个给同范式响应更低分（自我范式不利）**，而 self-preference bias 在两范式都出现。
  - 开源 code / verdicts / 匿名标注。

### 文献 B：arXiv:2510.12367《LLM-REVal: Can We Trust LLM Reviewers Yet?》

- 作者：Rui Li / Jia-Chen Gu / Po-Nien Kung 等八人；v1 2025-10-14，v2 2026-11-29。
- abs 关键事实：
  - 模拟研究：research agent 生成与修订论文 + review agent 评估投稿，检验 LLM 同时用于研究生成与同行评审的双重角色对学术公平的风险。
  - 人工标注发现 LLM 评审与人类判断显著错位：
    1. **LLM reviewer 给 LLM 撰写论文比匹配的 human 撰写论文更高分**（同源偏好）；
    2. **LLM reviewer 在 limitation-oriented 主题（风险/公平）上持续低估 human 撰写论文，即使多轮修订仍不消除**。
  - 进一步分析：论文级语言画像、LLM polishing 的影响、limitation-oriented 主题效应。
  - 另一方面：LLM 评审引导的修订确实提升质量（尤其初始低质量论文）=评审者有用性与偏差并存。

## 二、RD-1 对照本仓（去重判定）

| 本仓已有 | 覆盖内容 | 与本轮机制的关系 |
|---|---|---|
| `judge_invariance_probe` | `SIMILARITY_AS_QUALITY`：响应间相似度当质量 | **归因对象不同**：相似度 vs 来源身份（同模型/同范式） |
| `judge_panel_agreement_probe` | agreement 依赖参照 panel、reliability 盲目 | 非评审者来源身份给分偏移 |
| `structural_bias_probe` | 表面特征偏见 | 来源身份可经语言风格中介，但归因对象不同 |
| `criteria_alignment_probe` | 判据来源、暴露膨胀、swap 鲁棒 | 非同源给分偏移 |
| `deception_cue_probe` | 角色关联语言≠经验证撒谎 | 非 judge 评分偏差 |
| `temporary_authorization_window` | `taw_agent_did_not_choose_self_favorable_reading` | 授权窗口字段，与 judge bias 无关 |

全仓 `grep -rniE "self[-_ ]?prefer|paradigm bias|own paradigm|self[-_ ]?favor|self[-_ ]?disfavor"` 在探针层无命中。
**判定：真缺项。** 两篇文献核心同构（评审者/judge 偏好同类来源输出），按 §4S325 惯例合并落一个探针。

## 三、真缺项的新增维度（RD-2 落地）

`svagent/judge_self_preference_probe.py` 七维：

| 维度 | 检测函数 | gap code | 一手锚点 |
|---|---|---|---|
| A1 self-preference 是否测过 | `check_self_preference_measured` | `JSP.SELF_PREFERENCE_UNTESTED` | 文献 B(1) + 文献 A self-preference 两范式都出现 |
| A2 来源身份盲化 | `check_source_identity_control` | `JSP.SOURCE_IDENTITY_UNBLINDED` | 归因前提：身份可见则偏好无法归因 |
| A3 paradigm 与 self 分离 | `check_paradigm_self_separation` | `JSP.PARADIGM_SELF_CONFLATED` | 文献 A：同范式给更低分 vs self-preference 给更高分，**方向可相反** |
| A4 方向须实证 | `check_direction_verified` | `JSP.DIRECTION_ASSUMED` | 文献 A：不能预设 self-preference 必给更高分 |
| A5 反制后持续性 | `check_revision_persistence` | `JSP.PERSISTENCE_HIDDEN` | 文献 B(2)：多轮修订仍低估 limitation 主题 |
| A6 领域特定偏差 | `check_domain_specific` | `JSP.DOMAIN_BIAS_HIDDEN` | 文献 B：聚合公平掩盖领域特定偏差 |
| A7 门控谨慎 | `check_reviewer_gate_caveat` | `JSP.GATE_CAVEAT_MISSING` | LLM review 门控决策须注明同源偏好局限 |

**边界纪律**：真 bool + 受控枚举 `source_identity_blinded`(yes/no/partial)；字面串、`1/0` 整数伪装、`partial` 一律 `JSP.INVALID_INPUT`；四值边界固定（`verdict_unchanged=True / consumed=False / is_gate_verdict=False / ambient_still_zero=True / enters_verdict=False / never_self_declare_L5=True`）；flag `JSP_SCORED` / `JSP_PROBE_SCORED`，无 `all_passed`，不自封 GREEN。

## 四、验证结果

- AST OK。
- `PYTHONHASHSEED=0/1/2/42/random` 逐个 selfcheck 全 `14/14`（`JSP_PROBE_SCORED`）。
- `tests/test_judge_self_preference_probe_20261203.py` 32 passed。
- 与 `judge_invariance` / `judge_panel_agreement` 合并 86 passed 零回归。
- 元审查：`JSP_SCORED` 定义唯一（仅探针文件；测试文件仅引用断言）；`JSP.*` 码 15 个（含 invalid + 7 gap + 7 clean）各归属唯一文件。
- token 真值：`GH_TOKEN/GITHUB_TOKEN/GH_PAT/GITHUB_PAT/DS_TOKEN/OR_TOKEN` 全 0。

## 五、RD-3 沉淀（不代码化的实验层与洞察）

实验层数字不代码化：五到七倍延迟、六个 judge 中两个自我范式不利、LLM-REVal 的多轮修订与语言画像细节。

洞察：
1. **来源身份偏好是一类独立 judge 偏差**，与相似度当质量、表面特征偏见、判据暴露都不是同一归因对象——须独立审计。
2. **"偏好自己"与"偏好自己范式"方向可相反**（自我范式不利 vs self-preference 给高分），不能合并成单一标签，须分离声明（呼应 `cot_evidence_chain` 属性分离、`content_free_state` 归因对象）。
3. **来源身份须盲化才可归因**（呼应 `perception_routine` 双通道编辑、`in_situ_monitor` 信号源隔离）。
4. **偏好方向须实证不得预设**（呼应 `sdt_attribution` 辨别力 vs 反应标准、`judge_invariance` 一致性≠正确）。
5. **反制后持续性须报告**（呼应 `monitor_intervention` 强惩罚副作用、`silent_value_completion` 前提声明）。
6. **聚合公平可掩盖领域特定偏差**（呼应 `pooled_accuracy` 分层、`distribution_estimand` 估计量）。
7. **门控场景须注明同源偏好局限**（呼应 `gate_evidence` 评测器选择、`judge_panel_agreement` 门控谨慎）。

## 六、不变声明

未改权威态/判定/账本既有证据（仅追加）/未解锁 GATED/未注册 `_LAZY`/未改被评 judge/未自封 L3L5/未开 WMA/未删仓；三值不变 Ambient 0；权威口径 0.6831 未变；token 真值 0 未驻留。终局裁定权在用户。
