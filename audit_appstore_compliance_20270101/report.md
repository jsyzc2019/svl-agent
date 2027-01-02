# 知乎《App Store Compliance：把「审核员会问什么」写成一份可执行的门禁》及其一手对象 mjmirza/app-store-compliance 精研消融报告

- 日期：2027-01-01
- prereg：sha8 `20b47fd6`（分析前锁）
- 一手源：api.github.com contents API raw，200/206 文件、5,145,344 字节（排除 6 个 png，树未截断），manifest `sources/sha256sums.txt`（sha8 ccd3def9）
- 二手源：知乎文章全文（secondary_zhihu_article.txt，sha8 dfb3232b），作为研究问题来源与断言清单
- 路线：source-driven（Δ+0.3333）；advisor-only

## 1. 对象与文章可信度核验

文章（2027-01-01 发布）解读 `mjmirza/app-store-compliance`：把 App Store/Play 驳回模式做成 10,929 行 Bash 门禁脚本（128 条驳回模式、117 条检测配方、7 项人工检查契约、122 条监管期限）。**文章 12 项数字断言全部与一手取证一致**（128=64/45/13/6、38/67/23、counterSignals 52、全 128 条带 added/last_changed、退出码 0/1/2、grep_q 注释在位、Rule pack 新鲜度行在位、Coverage 行在位、21 条 critical 豁免白名单）。文章是高质量二手源，含一处如实更正（文档表格 43 条 vs 实际 45 条的取数日期差）。

## 2. 深读发现（按机制，全部一手核验）

### 2.1 三态退出码：「没扫到」不是「扫了没问题」
退出码 0=CLEAR（扫了且无 critical）、1=NOT CHECKED（根本没扫成：无工程目录/写不了扫描文件）、2=BLOCKED。**没有第四种**。核心句：*No scan buffer means no scan. Say so rather than end CLEAR on an empty file list.*——空目录与干净工程在 CI 里长得一样是假通过，所以未知是独立结论且 CI 中当失败。配套：ANTIGRAVITY 的 deny 只认 exit 0（其 hook 忽略非零）、`APP_STORE_GUARD_OK=1` 人工复核后放行但逐条留痕。

### 2.2 规则层/检测层分离 + counterSignals
语义（为什么驳回：guideline/severity/detection 文字/fix/added/last_changed）与检测（怎么找：可执行 shell 表达式）分文件存储——改配方不动语义、改语义不漂移检测。52 条带 `counterSignals`（出现反而说明没问题的反证信号）降误报。启发式规则（IONIC-4.2-THIN-WRAPPER）诚实标注为代理指标非终局判决。

### 2.3 人证契约 .app-review-readiness.json
机器扫不到的一半（演示账号、隐私标签对真实流量、内购可达性）做成带时间戳的声明文件：fail 永拦；`enforce:true` 时 todo 也拦；**文件存在但读不出来永拦**（"读不出来就看不到里面的 fail，无法证明的东西不能当成没有"）；n/a 必须带理由；隐私标签永不 n/a；`checked_on` 超 30 天/未来日期/缺失都标记——"上个月的构建上的通过，对这次提交说明不了任何事"。

### 2.4 豁免的受控通道
waiver 只覆盖"一条规则在一个文件"（同规则其他文件、其他规则照拦）、最多 180 天过期、过期/不完整/拼错的行豁免无效且被点名；**hook 模式默认不读豁免文件**——因为文件在工程里，AI 工具自己就可能改写它；须显式 `APP_STORE_GUARD_WAIVERS=1` 且不能写进 AI 可编辑的 settings；Fleet Sweep 只认独立签名账本（应用名+finding ID+严重等级+文件+理由+证据+复核人+180 天），两个同处豁免互相抵消。

### 2.5 引用真实性核验：对照 URL 指纹（软 404 检测）
`verify-citations.py` 不只查 HTTP 200——developer.apple.com 对任意 ID 都返回 200 通用索引页，所以**先请求一个故意编造的对照 URL 拿响应指纹，真实链接指纹与之相同即判伪造**；401/403/405/429 归"bot 拦截"（真内容拒自动化）、5xx 归"主机故障"，不把读不到误判为造假——两个方向的误判都被堵。

### 2.6 规则新鲜度快照 + 管道早退陷阱
每次扫描输出首行打印规则包版本与核实日期范围（最早+最新+超窗计数），60 天窗口过线输出 `Rule pack STALE` 并给更新命令；日期读不出来时说"未检查新鲜度"而不是安静当没事。`grep_q` 包装修掉 `grep -q` 命中即退导致 pipefail 下 SIGPIPE 把命中翻转成未命中的静默失效（*Reads all its input*）。Fleet Sweep 每次退出前打印 `Coverage.` 覆盖行，部分扫描/超时/计数不符一律 NOT_CHECKED 永不 READY。

### 2.7 诚实边界（与本仓气质同构）
WHAT-THE-SCAN-PROVES.md 八章逐条说清能/不能；4.3 判不了因为"商店不在你的仓库里"；*Treat any tool that claims it can with suspicion*；扫描只读工程只写自删临时文件、不发网络请求、不从被扫工程加载解析器（除非显式信任开关）；"Read the scripts before you trust them, whatever the star count"。

## 3. 与本仓对照（BIA 三分）

### fully_covered（4）
| 对方机制 | 本仓已有 |
|---|---|
| 诚实边界文档（能/不能逐条）+启发式标注代理指标 | 负面断言覆盖律 §1.6 + advisor-only 自认 |
| 豁免须显式环境变量、不写 AI 可编辑文件 | advisor-only 不自动采纳、终局裁定权归用户 |
| Coverage 行把扫描覆盖印进每次输出 | status.py --quick 一屏权威态 + 六字段 |
| 安装后真喂一条提交命令验证拦截（Install verified.） | §8 红→绿见证 |

### partial（3）
| # | 机制 | 本仓现状 | 增量 |
|---|---|---|---|
| P1 | 三态退出码 | 负面断言覆盖律是措辞纪律；工具层未知态未统一机制化（个别工具有，无全仓约定） | "未知=独立结论+CI 当失败"的退出码约定可机制化进工具规范 |
| P2 | 规则层/检测层分离 + added/last_changed 日期 | KB 卡 mechanism/trigger/action 与守卫脚本实现分离，但无统一"detection recipe"字段与规则级日期查询 | 守卫断言与语义声明分离存储 + 规则级新旧可查 |
| P3 | 规则新鲜度窗口（verified_on+STALE 告警+超窗计数"一条新记录盖不掉旧记录"） | KB 条目有 timestamp、dormant 有月度根治（§13），但无"每次消费时打印新鲜度+过期告警" | KB 消费面可加新鲜度窗口 |

### structural_gap（3）
| # | 机制 | 说明 |
|---|---|---|
| G1 | counterSignals 反证信号进规则 schema | 本仓守卫/锚断言无"出现即放行"的反证信号概念；本轮 §4S918 船闸假阳性（第三方夹具）正是缺反证上下文 |
| G2 | 人证契约文件（checked_on 过期、unreadable 永拦、n/a 须理由、指定项永不 n/a） | 本仓裁定/确认无时效过期机制化；"读不出来=无法证明的不能当没有"是负面断言覆盖律的新落法 |
| G3 | 对照 URL 指纹核引用真实性 | 本仓 KB provenance 记 SHA 但不验证外部引用真实性；soft-404 指纹法 + bot-blocked/transient 三分类可直接移植到域外取料与 KB 引用核验 |

（管道早退陷阱 grep_q 不单列卡：本仓 tools 无 `grep -q` 用法，暴露面小，作为 ASC-01 action 中的预防性检查项如实标注。）

## 4. KB 写回

5 卡（ASC-01 三态结论约定、ASC-02 counterSignals、ASC-03 人证契约+受控豁免、ASC-04 引用指纹核验、ASC-05 规则新鲜度窗口），external_finding + external_discipline，恰 11 必填键；对 KB 660 条六词查重无同型。管道早退并入 ASC-01 action（暴露面小如实标注）。

## 5. 判定边界声明

三值 GAP_INCONCLUSIVE / l3=false / absolute=false 零接触；六字段恒定；冻结面零接触；本报告与 KB 写回均 advisor-only，不进判定链。
