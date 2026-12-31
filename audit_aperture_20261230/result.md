# Hankaws/aperture 精研消融（2026-12-30）

## 0. 对象与取证

**Aperture**：AI Agent PR 的确定性检查器（TypeScript，13 星，2026-10 创建，当日仍推送）。自我定位一句话：「Open-source, deterministic checks for AI agents' pull requests. It says what the agent got wrong, including a change that weakens the tests, and what it could not check.」

一手取证 12 文件原始字节 SHA 落盘（README 30,427B `14eeebff` + agent-check README + main/verify/detect/hook/compiler/report/baseline/command 源码）；prereg 分析前锁 sha8 `d509df1f`；**31/31 锚点全过**（原始字节精确子串且 count==1）。下载链路 21 分钟（raw.githubusercontent 慢）+ 一条 curl 静默失败补拉，如实记录。

## 1. 机制精研（全部 Tier-1 锚点）

### 1.1 六项确定性检查（全部从 staged change 本身计算）
Parses / Imports resolve / Types（真 tsc 在 worker 里跑，查被改文件+**依赖它们的文件直至 40 个**，改坏别的文件里的调用方也能抓到）/ Preview renders / Tests / Safety（红=密钥入码、`@ts-nocheck`、strict 放松、lint 清空或 `|| true`、检查被关；琥珀=新依赖、CI 被编辑、lockfile 无故移动、新 `@ts-ignore`）。

### 1.2 诚实语义（最核心，H1 确认）
> "A check that could not run says why. It never shows as a pass."

无法运行的检查明说原因，**永不显示为通过**。缺安装/半安装「never a skip that reads as clear」——宁可琥珀不冒绿。出口码三级：0=绿、1=红、**2=检查自身无法运行**（不能把「没查成」混进「查过了」）。超时语义："A run that did not finish says nothing about the change, unless the base finishes in the same time"——超时不给信息，除非 base 同预算能跑完。

### 1.3 基线归因（H2 确认，机械化「谁的锅」）
失败时在 base 上重跑同一脚本对比（可缓存按 base commit+script）：
- "Already failing before this change"（琥珀，不怪本次改动）
- "Passed on the base, failed on this change"（红，实锤）
- "Timed out, not blamed on this change"（base 也没跑完）
- "New verification script failed, and the base has no '...'"（新增脚本自身失败=红）

与本仓 E1 效用差分（X=非劣、Y=回退）同一结构：**任何红必须回答「base 上怎么样」**。

### 1.4 防篡改三面（H3 确认）
1. **检查配置读 base 版本**："so a pull request cannot swap the command for one that always passes"（测试命令从 base 的 `.aperture/checks.json` 读）；"The base file is the one in force, so a pull request cannot turn the mode off to get past it"（maintainer 模式同理）。
2. **Hooks 读已应用文件**："so a staged change cannot switch off the hook that judges it"。
3. **新检查须先抓到自己的例子**："a new check must catch its own example before it is kept"——与 §8 红→绿见证逐字同构。

### 1.5 送回一次（H4 确认）
> "A second red on the same turn is left alone: the agent already had one chance, which is how the editor sends a change back."

红→送回 agent 修一次；第二次红就停下等人。与「红→绿见证后交用户终裁」同一边界：**agent 不得无限自改绕过门禁**。

### 1.6 其余机制
- Best of 3：三次后台运行按检查结果排名（"fewer red, clear on the first try, fewer amber, more checks passed, then the smaller change"）——多臂+自动判分。
- 测试沙箱：浏览器 Worker 跑测试、**阻断全部网络**；Vercel Sandbox 只放行包注册表、无 secrets、其余 host 须显式批准。
- 测试命令检测顺序（detect.ts）：有实证依据——"Eng Perf's run on 137 agent pull requests found 7 of 18 missed build/test/lint failures had no root test script"（7/18 漏报源于无根 test 脚本）；顺序=根脚本→turbo/nx/workspaces→uv/tox/pytest→cargo→go；"`--affected` modes are never used, since they need the full history"（不用增量选测=与 Blood 消融 KB-BLD-03 边界一致：宁可全量不可 sound skip）。
- /benchmark 页：48 个 staged 编辑（33 错 15 对）全列出、含漏报与误报，`npm run bench` 可复现；**公开公布自身限制**（601 文件项目编辑器拒绝、Agent Check 接受）。
- 编译器版本跟项目走（5.9/6.0 二选一，理由写死在注释：交叉版本会产生假红）。

## 2. 消融终判：STRONG_CONVERGENT（对 2612.43157/AlphaEvolve 脉络）/ INDEPENDENT_INCREMENT（对本仓）

- **强同构**：机器可评分数（六检查全确定性）+ 验证门槛自治（红不上墙）+ 「说不出就说不能查」的诚实语义（↔本仓负面断言覆盖律/needs_credentials 如实上报）+ 基线归因（↔E1 差分）+ 红→绿见证逐字同构 + 送回一次（↔不自封/终裁归用户）。
- **独立增量**：本仓验证严格但**缺「归因」维度**——E1 判据只有 Δ 数值，没有「base 上重跑失败=预先存在、不怪本次改动」的琥珀级语义；这是可引入的真实增量（KB-AP-02）。
- 与 Blood 消融互证：Aperture 明确不用 `--affected` 增量选测（"they need the full history"），与 KB-BLD-03「best-effort 选测不得作门禁」同一边界，两个独立仓库收敛。

## 3. KB 写回候选（自裁写回，溯源 §10）

- KB-AP-01 诚实检查语义：无法运行≠通过，三出口码分离「查过且绿/查过且红/没查成」
- KB-AP-02 基线归因琥珀级：失败先在 base 重跑，预先存在不怪本次
- KB-AP-03 防篡改三面：判自己的配置从 base 读；新检查先抓自己的例子（红→绿见证外部佐证）
- KB-AP-04 送回一次边界：agent 修一轮仍红即停，不无限自改

## 4. 边界

13 星小仓、未运行本体、数字官方自报（含 137 PR 实证、48 编辑基准）；advisor-only；冻结面/判定三值零接触。
