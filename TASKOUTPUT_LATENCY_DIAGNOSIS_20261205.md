# Get Task Output 环节变慢 — 归因诊断报告

- 诊断时间：2026-12-05 06:44–06:50 CST
- 触发：用户手机端观察到 "Get Task Output" 环节耗时比过去慢一个数量级
- 方法：一手取证，三域分离测量（沙箱 / 云端工具链 / 模型端），不靠推断

---

## 一、结论（先给答案）

**既不是模型端，也不是云端故障，更不是沙箱算力问题。**

`TaskOutput` 工具在系统里的真实语义是 **"block=true 挂起等待后台任务结束（或到 timeout）"**。你在手机端看到的"慢"，本质是 **助手在等它自己启动的后台长任务跑完**——等待时间被计入了 `TaskOutput` 这个 span 的 duration。task 真正干活的时间花在后台 Bash 任务（如全量 pytest、大文件下载、git 推送），而 `TaskOutput` 只是"等它回来"的那一端。

三域逐一判定：

| 域 | 判定 | 一手证据 |
|---|---|---|
| **沙箱端** | ✅ 健康，排除 | 进程创建中位 **0.486ms**、100 万次循环 **77ms**、iowait **0.02%**、CPU 空闲 **95.96%**、无僵尸进程、无残留 pytest/python 计算任务 |
| **云端工具链** | ✅ 健康，排除 | 同一 trace 里 `mcp_tools` 中位 **1ms**、`Bash` 中位 **106–129ms**、`Read/Edit/Write` 均 < 120ms —— 与历史各日持平，无数量级劣化 |
| **模型端** | ✅ 健康，排除 | `generation(hy4flash)` 中位 **3.8–7.6s**、`turn` 中位约 **6s**，各日稳定；无模型推理变慢迹象 |
| **TaskOutput 本身** | ⚠️ 语义性"慢"，非故障 | 283 次调用累计等待 **13.1 小时**；中位 **114s**、p90 **458s**、max **600s**；"整点"值（180024ms/600053ms）为 `block=true`+`timeout` 上限 |

---

## 二、决定性证据

### 1. 工具语义（来自真实 payload 中的工具描述）

> "This read returned before task completion. A wait timeout does not stop the task; empty output does not mean completion. Use block..."

实际调用参数样例（真实 trace payload）：
- `TaskOutput Arguments: {"task_id":"pes4f6","block":true}`
- `TaskOutput Arguments: {"task_id":"cQXFgI","block":true,"timeout":180000}`

即：`block=true` 会把这次工具调用挂起，直到后台任务完成；传了 `timeout=180000` 就会挂满 180 秒量级。trace 中 duration 恰为 `180024ms`、`600053ms` 这类"整点"值，正是等待到 timeout 上限的特征。

### 2. 沙箱实测（本次一手跑）

```
spawn_true_ms 中位 0.486ms   loop1e6_ms 76.99ms
iowait_pct 0.02%   idle_pct 95.96%   user_pct 1.34%
```
沙箱在诊断时完全空闲，没有任何算力瓶颈。

### 3. 各日趋势（TaskOutput 等待时长）

| 日期 | 中位 | p90 | max |
|---|---|---|---|
| 11-27 | 17s | 180s | 180s |
| 11-28 | 120s | 494s | 494s |
| 11-29 | 75s | 184s | 240s |
| 11-30 | 87s | 171s | 193s |
| 12-01 | 165s | 300s | 334s |
| 12-02 | 223s | 541s | 600s |
| 12-03 | 90s | 180s | 240s |
| 12-04 | 192s | 600s | 600s |

等待时长长期在 1–10 分钟量级波动，取决于当次后台任务的轻重（全量 pytest 6605 项、manifest 3069 文件校验、大文件下载等），**不是某一天突然劣化**。

### 4. 旁证：同 trace 内其他工具都快

12-04 当天：`mcp_tools` med 1ms / `Bash` med 129ms / `generation` med 3.8–7.6s —— 若真有全链路变慢，这些会同步劣化，但它们没有。变慢只集中在 `TaskOutput` 这一个"等待型"工具。

---

## 三、为什么"感觉"比过去慢一个数量级

1. **任务变重**：近期后台任务多为全量测试、大包下载、git API 推送，单次运行时间本就从秒级涨到分钟级。
2. **等待被显式计入**：`block=true` 让助手"干等"，手机端 UI 把这段等待显示成 "Get Task Output" 在转圈，体感就是"卡在这一步"。
3. **timeout 拉长**：传 `timeout=180000`/更大值时，最坏情况挂满上限（trace 中 max 600s），放大了慢感。

---

## 四、可操作建议（降低体感延迟）

1. **短等待用 `block=false` + 小 `timeout`（如 5–15s）轮询**：每次调用很快返回，UI 不会长时间停在一步；代价是多几次往返。
2. **后台任务拆小**：把长 pytest/manifest 校验分批，减少单次等待时长。
3. **避免 `timeout` 传满 180s/600s**：除非确知任务需要那么久，否则设置贴合实际的值。
4. **并行等待**：多个独立后台任务用 `run_in_background`，最后统一取，而非逐个 `block` 等。
5. 若希望我长期按"低体感延迟"模式工作（默认短轮询而非长 block），可明确告知，我会调整工具调用习惯。

---

## 五、边界声明

- 本报告为诊断性观测，未修改任何代码、未触碰账本/门禁/判定口径。
- 沙箱时钟 `ps ELAPSED` 的荒谬值来自容器 btime namespace 差异（正常现象），trace 的 `startedAt` 与系统时钟一致，不影响结论。
