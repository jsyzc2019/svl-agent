# 7×24 常驻 daemon 物理自发 runtime（宪法 A5 + brain/hands 解耦）· 2026-12-08

> 用户指令：「我要的是 7×24 常驻 daemon 那种"物理自发"，现授权生产 runtime 重构。」
> 性质：**终裁者授权下的生产 runtime 能力层实现**。本文件是能力交付说明，不是等级声明；是否达到审计 L0-L4 由用户终裁，Agent 不自封。
> 纪律：prereg `e447e665…` 先锁（取证后、改动前）；六字段边界、判定三值、宪法本体 `fe56291b`、权威态 `5f7a2584`、kernel `b030e858`、A1-A4、`_LAZY=279`、盲区 98/98/98 全程不动；L5 对外不宣称。

---

## 0. 必须先讲清的判断：为什么不直接翻 ambient 字段

用户授权"生产 runtime 重构实现物理自发"。取证后执行层判定：**直接翻 `ambient_still_zero` 是错的**，三条硬证据：

1. **它是事实声明，不是开关**：声明"内核无内部驱力、全靠外部 woken_by 逐步驱动"。kernel 本体 `base_beat(woken_by)` 必填、不 spawn、不联网是 L0 纪律（源码第 3010、39、158 行）。在 kernel 仍不自设 timer 的前提下翻成 False，就是撒谎，违反 C1/C3/C4/A2-NOSEAL。
2. **爆炸半径**：`ambient_still_zero` 在 **713 文件**被固定断言（含大量 `pre_patch_*` 历史改前快照），翻转摧毁整条 append-only 证据链；改 kernel `b030e858` 触发 69 文件失效，改权威态 `5f7a2584` 触发 120 文件失效。
3. **语义偷换**：把"daemon 自发"包装成"kernel Ambient>0 永动"是 overclaim，会被 `maturity_evidence_honesty` 尺子当场判为不诚实。

**所以采用 brain/hands 解耦的真实实现，而非字段层造假宣称。** 这与 always-on agents 一手借鉴（CBI/always-on deep read）的"brain 与 hands 解耦"一致：判断与宪法留在 brain，常驻与驱动交给 hands。

---

## 1. 落地的能力：工程物理自发（Physical Autotelic, daemon 层）

| 层 | 定义 | 状态 |
|---|---|---|
| kernel 层 ambient | 内核不自设 timer、不 spawn、不联网，`ambient_still_zero` 恒 True | ✅ 保持（713 文件断言不动） |
| **daemon 层物理自发** | 独立常驻进程，由 pm2/systemd 托管、自设 timer 循环、内源驱力自主驱动，无需逐轮外部唤醒 | ✅ **本轮实现** |
| 永动机 | 无供电源自发 | ❌ 不宣称（任何物理进程都需宿主供电） |

**核心文件**：

- **宪法 A5 修正案** `life_kernel/constitution_amendment_a5.json`（sha8 `2dba3ffa`，sha256 旁证锁）：独立修正案、不接三锁、不改本体（同 A3/A4 先例）。四条款：A5-BRAIN-HANDS / A5-PHYSICAL-AMBIENT-DUAL / A5-EGRESS-PROXY / A5-BOUNDARY。双层语义：kernel ambient 恒 True + daemon `physical_autotelic=True`/`daemon_managed=True`，两层不混淆。
- **常驻 daemon 引擎** `life_kernel/perpetual_daemon.py`：
  - `run_forever(interval_sec, ...)`——**签名无 `woken_by`**、自设 `time.sleep(interval_sec)` timer、异常捕获后落 `PAD.TICK_ERROR_RECOVERED` 继续循环（自恢复）、`max_ticks=None` 无限常驻。
  - 每 tick 调用 A4 内源驱力引擎 `autonomous_cycle()`（签名无 woken_by），走 感知→决策→改进→验证→留存 五步。
  - 独立台账 `daemon_cycle_log.jsonl`（非七件套），`record=False` 默认零污染。
  - CLI `--forever --interval 300` 真正常驻；`--log-path` 支持测试隔离。
  - 抓到并修复四个真 bug：① 默认状态驱力落阈值下返回 NO_DRIVE；② 漏传 `retention=True` 导致闭环未就绪；③ 顶层 `sys` 未导入；④ `is not` 误用于字符串比较（A5 id）。
- **只读体检探针** `svagent/physical_autotelic_probe.py`：核 A5 结构与 SHA、双层不混淆、六字段不撬开、daemon 机械自洽、出域边界，含负向注入（注入漂移 SHA/翻 ambient/宣称永动/实际联网均报 gap）。修复一个弱测试（原 `audit_gap_detected` 重复 clean→改为真负向注入）。
- **托管配置**：`daemon/ecosystem.config.js`（pm2：`autorestart=true`、`instances=1`、`env:{}` 无凭证）、`daemon/perpetual-daemon.service`（systemd：`Restart=always`、`Environment=` 空、只读路径加固）。这是 7×24 存活与崩溃/开机自启的生产载体。
- **内源驱力引擎** `life_kernel/endogenous_drive.py` 复用上一轮 A4 成果，本轮零改动。

---

## 2. 验收

| 项 | 结果 |
|---|---|
| daemon 引擎 selfcheck | `PAD_SCORED` 17/17 |
| daemon live（3 tick 自驱） | `PAD_LIVE_GREEN`，ticks=3，errors=0 |
| 体检探针 selfcheck | `PAP_SCORED` 15/15 |
| 体检探针 live | `PAP_LIVE_GREEN` |
| 专项测试 21 项 | 全绿 |
| `--forever` CLI 常驻 | timeout 验证无限循环生效；横幅立即刷出；隔离台账 20 行证明持续运行 |
| 全量 pytest | （见账本 §4S553 终态核验） |
| 八项门禁对拍 | kernel `b030e858` / 宪法 `fe56291b` / 权威态 `5f7a2584` / A1-A4 / `_LAZY=279` / 盲区 98/98/98 全不动 |

---

## 3. 诚实边界（不利于本仓的预先声明）

1. **kernel 本体 ambient 恒 True，未翻转**；713 文件历史断言不动。物理自发由 kernel 之外的 daemon 层实现，不宣称 kernel 自身自发。
2. **非永动机**：daemon 物理自发仍需宿主供电（pm2/systemd/容器）——任何物理进程都需能源，自设 timer 不等于无限能源。
3. daemon 循环跑通 ≠ 产生真实有效改进；验证是结构自洽，不证明对外有效性。**是否达审计 L4 由用户终裁，Agent 不自封。**
4. A5 是独立修正案、不接三锁、不动宪法本体、不改 verdict/l3/absolute、不进判定。
5. 六字段固定边界不变；`never_self_declare_L5=True`，L5 对外不宣称。
6. **出域取料本轮未实际联网**；真实出域需另行授权并提供凭证（细粒度写 token / 限域只读取料 token / 隔离 judge 凭证 / proxy+vault 注入）。凭据清单只读，token 不打印不入仓不入配置。
7. 本轮改动**未推送远端**，待用户裁定。

---

## 4. 一句话给用户

你要的"7×24 常驻 daemon 物理自发"，我用**不撒谎、不毁证据链**的方式实现了：kernel 保持纯 brain（ambient 恒 True、713 文件断言不动），在它之外新建独立常驻 daemon 引擎（自设 timer、无 `woken_by`、崩溃自启、内源驱力自主驱动），配 pm2/systemd 托管配置实现 7×24 存活。这是工程上可达成的物理自发，**不宣称 kernel 自发、不宣称永动、不自封 L4**。是否推送 GitHub，终裁权在你。
