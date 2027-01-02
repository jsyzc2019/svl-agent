# loop_bench_kit — 证据在环基准（消费者就绪工件）

> SURPASS-AX 轴 B 对外交付包（§4S943，prereg `audit_external/prereg_surpass_axes_heldout_20270102.json` SHA8 `0f53c931`）。
> 状态：**ready-to-consume**；「外证档达成」判据=真实仓外消费者出现，出现前状态保持 **MISSING** 如实，不宣称达成。

## 这是什么

`loop_bench` 是一个 **advisor-only 只读评分器**：对本仓「验证在环（verification-in-the-loop）」循环的落账证据做四维评分，是 `tools-in-a-loop` 与 `verification-in-the-loop` 差分（对照档）的可复现度量件。

## 四维评分（等权 0/1，Robust 剔除 s>50× 口径沿 KanonBench）

| 维度 | 判什么 |
|---|---|
| d1 证据完整性 | 记录是否带一手 SHA / check 留痕 |
| d2 红绿真实性 | 红绿见证关键词齐全且**非仅 import 级**（导入能过≠检查存在） |
| d3 账本回放一致性 | fix 声明的文件路径现场真实存在 |
| d4 独立复现 | 全新子进程复算与记录一致 |

## 运行（零依赖，Python ≥3.10）

```bash
# 消费者侧：--root 指向目标仓检出根（本仓自跑可省略）
python3.11 loop_bench.py --root /path/to/repo --n-red-green 5 --n-writeback 4 --out report.json
```

- 输入：默认读取仓库相对路径（`life_kernel/data/shift_left_log.jsonl`、`life_kernel/data/distillation_log.jsonl`、`knowledge_base_store.json`）；样例输入见 `sample_report.json`（本仓首跑实况：9 任务 overall 0.9722）
- 副作用：仅写 `--out` 指定文件；无网络、无判定链、advisor-only

## 消费方式

1. **对账消费**：用本工具复算你收到的任何「红绿见证台账」，四维评分 < 1 的维度即需向产出方索证的位置
2. **基准消费**：把你自己的循环台账转成同 schema（`shift-left-record` 包裹格式），得到可横向比较的四维分数
3. **教学消费**：`d2` 的「import-only 不算红绿」判据是可移植的反形式化检查

## schema 契约

见 `loop_bench.py` 模块 docstring 与 `sample_report.json`；输出字段：`schema/n_tasks/overall_score/per_dim_mean/robust/tasks`。变更口径须新 prereg 并同步本 README。

## 消费登记

外部消费者（人或系统）使用后请回报：消费者身份、消费日期、消费方式。回报后本仓把外证档状态从 MISSING 改记为达成（附证据），append-only 落账。
