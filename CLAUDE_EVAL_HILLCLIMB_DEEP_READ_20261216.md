# Anthropic《Automating eval design and hillclimbing with Claude》深读笔记（2026-12-16）

> **一手取证**：官方博客《Automating eval design and hillclimbing with Claude》，Lance Martin（Anthropic），claude.dev Playbooks，2026-09-28；配套 claude-api skill 仓库 `anthropics/skills/tree/main/skills/claude-api`。
> 四个一手源全部落盘 SHA：`blog_full.txt` `622d117a…`（全文 209 行）、`SKILL.md` `51f061ff…`、`eval_audit.md` `7b06dade…`、`eval_hillclimb.md` `8acade47…`，均在 `research_claude_eval_hillclimb_20261216/sources/`。prereg `00cdb3d6…`、gate `992ddc68…`，锁于研读后、编译前。逐字锚点 16/16。所有 benchmark 数字按 KB-RSI07 折价，只作机制语义借鉴。

## 一、核心命题

> "A broken eval produces confident-looking numbers that point in the wrong direction, and a hillclimb over a broken eval just multiplies the misdirection: you will 'improve' an artifact and ship nothing."

文章讲两件事：**如何设计不自欺的 eval**，以及**如何对着 eval 改进而不自欺**。skill 提供两个命令：`/claude-api build-eval`（访谈式构建 eval、关键节点暂停审批）、`/claude-api hillclimb`（一次一个改动、held-out 集捕捉过拟合）。

## 二、Eval 设计四要素

1. **任务镜像生产**：样本须来自真正关心的"生产"分布，不能只因易生成/易打分而选。
2. **强模型+更多思考应提升分数**：若不提升，多半是任务歧义或 grader 失准。
3. **frontier 有可通过的 headroom**：最强模型最高 effort 应远低于 100%，否则无法判别改动影响；且 gap 不能由不可能/歧义任务造成（一条任务每次都失败=可疑）。好任务的标准："two domain experts would reach the same verdict and everything the grader checks is stated in the task"。
4. **低 run-to-run 方差**：高方差源于歧义任务或 grader 对相同输出给不同判定；方差也藏在配置（effort 不一致）与环境（"leftover state from an earlier trial (a file, a git history) can hand the agent the answer"）。

**对抗采样（Adversarial sampling）**——最反直觉的一条：模型能力是锯齿状的（jagged）。如果因为"当前模型在这些 case 上失败"而选样本，你采样的是"one model's capability surface 的 valleys"，eval 最终测的是"that model's failure fingerprint rather than what is intrinsically hard or valuable"。正确做法：**因为人类判断难而选**（纳入前能说清为何难），纳入来自生产流量/bug 报告/ticket 的真实失败；但也别盲信用户流量（用户常试他们以为能work的方式，分布可能偏易）。

## 三、Grader 验证

- 输出空间受限 → 程序化校验（exact match / 固定标签 / schema JSON / 测试通过）。
- 开放输出 → LLM-as-judge，rubric 写成 **可核查断言而非 1-5 分**；有 baseline 时 judge 随机顺序读两输入、不告知哪个是 baseline；judge 模型不得是被测模型。
- 诊断检查：grader 对同一输出跑两次看是否翻判（"run the grader twice on the same output, and reports whether the verdict changed"）；检查 timeout/API error/cut-off 防基础设施噪声冒充模型方差；baseline ≥95% 警告转向 cost/latency。
- 必须"read a sample of scored transcripts"才信 evaluator——打分失败是 eval 配错的最常见方式。

## 四、Hillclimbing 纪律与反过拟合

三条件选点：改动廉价可回退（多聚焦 prompt/skill 文本）、改动可归因（如 skill triggering rate 直接耦合 skill description）、目标范围清晰（近饱和 eval 应转 cost 而非 quality）。

**过拟合**：设计再好也难精确匹配生产分布，"overfitting to an evaluation is a common problem and results in a system that performs better on an evaluation than on production traffic"。eval 会通过多种方式泄漏进 harness（如为某个受益 OCR 的 eval case 加 OCR 工具，benchmark 涨但生产无益）。三招缓解：
- **Split the cases**：train 集可读、test 集永不看；"If the train set scores improve while the test set scores stay flat, then that is a common overfitting warning sign"。
- **Never paste failures into the prompt**：hillclimber 读失败 transcript 后"it should never paste the failure content into the prompt"。
- **Keep answers structurally out of the model's reach**：防 reward hack 直接找到答案。

**hillclimb 门控**（eval-hillclimb.md 的规则化）：开跑前检查 eval noise 须小于最小可行动改进（"the smallest improvement they'd act on. If the noise floor is bigger than either, the loop cannot show a real in-scope win"），否则建议加 repetitions/cases；每轮读上一轮 train transcript、提一个 patch、修根因而非 rewording；train 涨 test 平→怀疑过拟合回退，有 regression→回退，train+test 都涨才留；停滞 2-3 轮按根因分类剩余失败（"reads each remaining train failure and sorts it by cause"），无单一修复能超噪声就停；"Only legitimate failures are included in more hillclimbing rounds"；结束留 test 最佳版本，"If the gain is within noise, it says so and recommends against merging"。

## 五、示例数字（折价）
- cost 优化：44 tickets（30 search / 14 held-out），Opus 4.8 默认 74.4% / 4.6 分；去仪式化 prompt + Opus 5.5 low→87.8% / 1.9 分；Sonnet 5 low 88.9% / 1 分；加路由+退款上限→98.9%；held-out 90.5% vs 原 78.6%，约 1/5 成本。
- 性能提升：claude-api skill eval 66%→补 8 个特性覆盖→74%→修 C#/Java 类型表→77%→停滞两轮按根因分类、加"旧 API 形状→当前形状"引导表→80%→修正 grader/任务歧义→~88%。

## 六、可借鉴点 → 编译决策（BIA）

按负面断言覆盖律，全仓 442 探针关键词 Grep + 只读独立调查 + 最贴近探针逐行核验：

| 维度 | 判定 | 依据 |
|---|---|---|
| A 噪声启动闸门 | genuine_gap | `evaluation_rigor.check_delta_vs_noise` 是事后判观测增益落噪声带(noise_floor 入参)，非事前"噪声<最小改进才开跑" |
| B train/test 反过拟合 | fully_covered | `transfer_holdout.check_transfer` + `evaluation_rigor.check_eval_set_reuse` 结构同构，不重造 |
| C 对抗采样失败指纹 | genuine_gap | 全仓无"失败指纹/能力谷"判据；最近邻 epistemic_variance_acquisition/adversarial_admission_gate 非此维度 |
| D 失败隔离 | genuine_gap | criterion_origin_honesty/verbatim_overlap_guard 非"失败贴进 prompt"，关键词零命中 |
| E judge 独立性 | partial | judge_invariance/stability_agreement/evaluator_independence 已覆盖换序/自评/评估者分离侧面 |
| F headroom | partial | verifier_lag/compute_saturation 已覆盖 headroom 未披露/饱和点 |
| G 噪声内不合并 | fully_covered | delta_vs_noise + mechanism_increment_isolation + gain_attribution 判定层已覆盖 |
| H 停滞根因分类 | genuine_gap | failure_causal_identifiability/drift_attribution 无停滞轮次计数与三分类处置规则 |

**编译**：A+C+D+H 四条事前/过程纪律真空合流为 `svagent/eval_hillclimb_discipline_gate.py`（EHGP），四维受控枚举 `sample_selection × noise_preflight × failure_isolation × stall_handling`，R0 类型伪装→flag，R1–R4 逐条短路、不事后加权，六字段固定，`EHGP_DISCIPLINE_SCORED` 不自封 GREEN，无网络/spawn/文件 IO。守卫 `tests/test_eval_hillclimb_discipline_gate_20261216.py` 16/16 全绿。

## 七、边界与纪律
只判 eval/hillclimb 过程纪律声明的结构诚实，不证明任何 eval 真可靠或 hillclimb 真收敛，不背书任何 benchmark 数字（66%→88%、74.4%→90.5% 均折价）。不判本仓、不进 verdict/门禁、不碰冻结五件套、不翻三值六字段、不自封 L3/L5；终裁权在用户。
