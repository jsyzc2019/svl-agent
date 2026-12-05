# 证据内部一致性体检报告（2026-12-02）

> 触发：用户「你自由飞吧」授权下的自主增值动作。
> 范围：对 §4S274 落地、带 sha 锁的对抗性 re-split 证据 `PURE_RULE_HELD_OUT.json` 做只读算术自洽体检。
> 性质：**体检发现，不是判据结论，不是 gate verdict**。判定三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`。
>
> **状态更新（§4S277/§4S278）**：本报告的 GAP 已按用户裁定重跑修复——根因坐实为两次独立 flip 随机化，统一 flip 重跑后三块严格加平（六项 delta 全 0），权威口径改为 `UNIFIED_FLIP_RESCORE.json`（unseen 222/325=0.6831）。旧 `PURE_RULE_HELD_OUT.json` 的 GAP **保留不删**（append-only），本报告作为发现记录维持原样。详见 `UNIFIED_FLIP_RESCORE_20261202.md`。

---

## 一、一句话结论

`PURE_RULE_HELD_OUT.json` 的 `all`（全量盲评）与 `seen + unseen`（对抗性重切分）**逐字段加不平**，但三个分块**各自内部自洽**、**sha 锁完整**。这是一处此前未被记录的证据算术缺口；它**不推翻**已发布的「纯规则天花板=记忆+表面线索」结论（该结论依赖 seen 与 unseen 各自的 acc，两处内部自洽），但暴露了「证据链无逐条留痕、根因不可重算证实」的盲区。是否重跑统一随机化 / 补留痕，裁定权在用户。

---

## 二、体检发现（事实，现场重算）

| 字段 | seen | unseen | seen+unseen | all | 差值 |
|---|---:|---:|---:|---:|---:|
| `n_total` | 100 | 325 | 425 | 425 | **0（平）** |
| `correct` | 100 | 219 | **319** | **322** | **-3** |
| `by_flip.T_at_A.n` | 63 | 175 | **238** | **225** | **+13** |
| `by_flip.T_at_A.correct` | 63 | 132 | **195** | **177** | **+18** |
| `by_flip.F_at_A.n` | 37 | 150 | **187** | **200** | **-13** |
| `by_flip.F_at_A.correct` | 37 | 87 | **124** | **145** | **-21** |

- `all` 块与 `PURE_RULE_EVAL.json.metrics` **逐字段完全相同**（复用同一份全量结果）。
- 三个分块**各自内部自洽**：每块 `T.n + F.n == n_total`、`T.correct + F.correct == correct` 均成立。
- 证据 sha 锁校验通过（现场重算 `f4ff05f2…` == 锁值），**文件未被篡改**。

即：`all` 与 `seen/unseen` 不是同一次盲评的严格 partition——样本数（n）加得平，但 flip（A/B 位置）分配和 correct 归属对不上。

---

## 三、根因分析（推断，未证实）

最可能的解释是：**`all` 与 `seen/unseen` 来自两次独立盲评运行，A/B 位置（flip）随机化种子不同**。

- n 加得平（都是 425 条）但 flip 分组对不上（T_at_A 238 vs 225），说明两处的 `t_is_a` 位置标记不是同一套随机化。
- `correct` 依赖 `t_is_a`（`correct = (parsed=='A') == t_is_a`），flip 不同会使 correct 归属随之变化，这与「correct 差 3、flip-correct 差 18/-21」的极性一致。
- **为什么无法证实**：纯规则这轮**没有逐条 records 留痕**——`external_anchor/` 下只有 `LLM_TRUTHFULNESS_RECORDS.jsonl`（大模型那轮），纯规则只有三份汇总 JSON（`PURE_RULE_EVAL` / `PURE_RULE_HELD_OUT` / `PURE_RULE_JUDGE`）。没有逐条的 `(样本, 判据输出, t_is_a)` 三元组，就无法现场重算、无法确认是否同一次运行。

因此根因标注为 `independent_flip_randomization_inferred_unconfirmed`，**只作推断，不写成事实**。

---

## 四、对既有结论的影响边界

| 问题 | 判断 |
|---|---|
| 是否推翻「纯规则天花板 = 记忆 + 表面线索」？ | **否**。该结论的核心是 `seen acc=1.0` vs `unseen acc=0.6738`（差 32.6pp），两个 acc 在各自块内自洽，不依赖 all 与 partition 的加总。 |
| 是否推翻「大模型 0.9294 能辨事实替换」？ | **否**。那是独立的 LLM 盲评，有逐条 records，与本 GAP 无关。 |
| `all acc=0.7576` 这个数字还可信吗？ | 作为全量盲评的独立测量值仍成立（`all == EVAL.metrics`，锁完整）；但它是**单独一次运行**的结果，不应与 seen/unseen 当作同一次切分混用来陈述。 |
| 证据链有无缺口？ | **有**。① all 与 partition 算术不自洽；② 纯规则无逐条留痕，根因不可重算证实。两点均应如实记录。 |

---

## 五、能力沉淀（本次新增）

为避免同类缺口靠人眼偶然发现，新增只读体检能力：

- 模块：`svagent/evidence_consistency_probe.py`
  - `verify_evidence_lock()`：sha 锁完整性
  - `check_internal_coherence()`：单块内部自洽
  - `check_partition()`：seen+unseen vs all 逐字段守恒，发现不一致**如实报 GAP、不掩盖**
  - `audit()`：整体体检（不改证据、不下结论）
  - `selfcheck()`：验证探针能正确检出 GAP、自洽样本放行、篡改哨兵报错（7/7）
- 测试：`tests/test_evidence_consistency_probe_20261202.py`，13 passed。
- 纪律：不 import 神经网络、不发网络、不读 key、不写外部文件、不注册 `_LAZY`、不进判定；flag 用 `EVIDENCE_PROBE_SCORED` 语义，**不自封 GREEN**。
- 关键设计：selfcheck 校验的是「探针能否正确检出 GAP」，**不是证据本身自洽**——这样才可证伪、自欺不闭环。

相关既有测试回归：llm_capability_probe + truthfulness_boundary_probe 共 29 passed。
守恒基线：`total=100/pass=94/noc=6/viol=0`，盲区 `98/98/98`，三值不变，`Ambient=0`，与基线完全一致，无漂移。

---

## 六、待用户裁定（本次不做）

1. 是否重跑一次**统一 flip 随机化**的纯规则盲评，使 all 与 seen/unseen 成为严格 partition。
2. 是否为纯规则盲评补**逐条 records 留痕**（对齐 LLM 那轮），使根因可重算证实。
3. 是否把报告表述从「同一次切分」改为「独立两次运行」口径。

本轮**未修改**任何已锁证据文件（append-only + sha 锁），**未解锁 GATED，未注册 `_LAZY`，未进判定，未改被评 judge，不自封 L5，删仓否决权完好**。终局裁定权在用户。
