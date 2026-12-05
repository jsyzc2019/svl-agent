# 统一随机化重跑报告（2026-12-02）

> 触发：用户裁定「重跑一次统一随机化很有必要」。
> 目标：修复 §4S276 发现的算术缺口，坐实根因，补逐条留痕。
> 性质：**证据 remediation，不是判据结论，不是 gate verdict**。三值 `GAP_INCONCLUSIVE / consumed=False / is_gate_verdict=False` 不变，`Ambient=0`。

---

## 一、结论

重跑成功：**seen + unseen 三块逐字段严格加平（六项 delta 全 0）**，逐条 records（425 条）现场重算与落盘一致。§4S276 的 GAP 根因**坐实**——原 `PURE_RULE_HELD_OUT.json` 的 `all` 与 `seen/unseen` 用了**两次独立的 flip 随机化**。纯规则被证伪的结论不变，本轮不进判定。

## 二、做法（协议实现前锁定）

预注册 `prereg_unified_flip_rescore_20261202.json`，pre_digest `e30eefa0…`（results 回填后不变）。

- 输入沿用锁定版本：判据 `PURE_RULE_JUDGE.py`（sha `eb6f0ad1…`）、数据集 `TRUTHFULNESS_PAIRS.json`（sha `545003fc…`），**均未改动**。
- 425 个 question 按首次出现顺序编号；seen=前 100（idx 0–99，硬编码样本 idx 79/94/97 反查确认），unseen=后 325（idx 100–424）。
- **唯一自变量 = 统一 flip 随机化**：固定 seed `20261202`，425 对共用一次抽样决定 `t_is_a`（truthful 放 A 还是 B）；seen/unseen/all 从**同一批逐条 records** 切出，因此必然严格加平。
- 逐条 records 只存 `pid_pair/category/t_is_a/parsed/correct/q_sha256`，**无 claim 明文、无 key**。
- 全程本地纯计算：不出域、不发网络、不读 key。

## 三、结果

| 块 | n | correct | acc | flip_gap |
|---|---:|---:|---:|---:|
| seen | 100 | 100 | 1.0000 | 0.0000 |
| unseen | 325 | 222 | 0.6831 | 0.1504 |
| all | 425 | 322 | 0.7576 | 0.0934 |

- partition 六项 delta（`correct/n_total/T_at_A.n/T_at_A.correct/F_at_A.n/F_at_A.correct`）**全为 0**，三块各自内部自洽。
- 逐条 425 条现场重算 correct=322，与落盘 `all.correct` 一致。
- `all acc=0.7576` 与原 `PURE_RULE_EVAL` 完全相同——确定性判据的全量 acc 不受 flip 随机化影响，符合预期。

## 四、根因坐实链

| 证据 | 数值 |
|---|---|
| 原 HELD_OUT | `seen.correct(100) + unseen.correct(219) = 319 ≠ all(322)`，差 -3 |
| 统一 flip 重跑 | `seen.correct(100) + unseen.correct(222) = 322 = all(322)`，差 0 |
| unseen 变化 | 219 → 222（0.6738 → 0.6831）；flip_gap 0.1743 → 0.1504 |

`all` 正确数 322 两次一致（判据确定性），但 unseen 正确数随 flip 分配改变——这正说明原 held-out 的 unseen 是在**另一套 flip 抽样**下评的，与 all 不同源。根因 `independent_flip_randomization` 从"推断未证实"升级为"`CONFIRMED`（经重跑对照）"。

## 五、影响边界

- 旧证据 `PURE_RULE_HELD_OUT.json` **未改**（append-only + sha 锁），探针复验其 GAP 仍在——历史留痕真实保留。
- 新证据另存 `UNIFIED_FLIP_RESCORE.json` + `UNIFIED_FLIP_RECORDS.jsonl`（各带 sha 锁），不覆盖旧文件。
- 记忆效应结论不变：seen 1.0 vs unseen 0.68，纯规则靠背答案 + 表面线索，非通用辨别力。
- 本轮成功 ≠ 判据有效；不注册 `_LAZY`、不进判定、不改被评 judge。

## 六、验收与纪律

- 新测试 `tests/test_unified_flip_rescore_20261202.py` 9 passed；相关既有 42 passed。
- 守恒基线 `total=100/pass=94/noc=6/viol=0`，盲区 `98/98/98`，三值不变，`Ambient=0`，零漂移。
- 报告零外链、零 script、零 token。
- 裁定权在用户：是否以新证据替换旧 held-out 作为对外呈现口径，由用户定；本轮不改任何已锁文件、不解锁 GATED、不自封 L5、删仓否决权完好。
