# 深挖第二轮：sandswap 代码级核验与隔离文档全文精读 | 2027-01-02 18:15（承接 deepdive_20270102_sandswap_tinyvm_ablation.md，用户指令「请再深挖一轮」）

- **取证升级**：①全仓浅克隆（1,426 文件，/tmp/sandswap）做**主张-代码一致性核验**；②隔离文档 isolation-and-swap.html 全文 76KB 精读（远超论文 12KB 信息量）；③基准报告页 baremetal.html 全文；④知乎回答正文仍不可达（r.jina.ai 代理亦失败，两轮四攻如实记缺口）、负载基准 raw md 超时（GitHub raw 偶发）。

## 一、主张-代码一致性核验（抽查级，通过）

| 论文/文档主张 | 代码证据 |
|---|---|
| 「swap-out 无法证明完成即销毁不复用」 | sandlot/core/commands.go 大量 dirty-destroy 语义（41/109/403/1154/1294 行注释+实现）；**测试钉住**：commands_stale_test.go:50「a current-generation not-exported mount must dirty-destroy the VM (fail-closed)」 |
| Warden SIGKILL 清扫链 | warden/src/exec.rs:1057/1271 进程组 SIGKILL；mount/anchor.rs、boot.rs 回收组件在场 |
| 内核闸：拒 x32 ABI / 拒 vsock loopback | kernel/build.sh:300 kernel_lacks_x32()（nm 查 x32_sys_call_table 符号）；283 行 vsock loopback transport 注释 |
| vsockguard eBPF | network/vsockguard/vsockguard.bpf.c 在场 |
| e2e 套件钉住隔离主张 | e2e/ 72 个 shell 套件：cross-tenant-residue.sh(547 行)/share-root-gate.sh(370)/warden-hostile.sh(963)/mount-identity-race.sh 等全部在场 |

**结论**：抽查的六类主张全部能在代码中对应（含对应测试）——「论文数字是自报」的风险由「主张有代码+测试承载」显著缓解；但性能数字（延迟/复用率）仍是作者环境自测，本仓未复跑（无 /dev/kvm），维持 E1/E2 边缘分级不变。

## 二、隔离文档深挖（论文未载的增量）

1. **§4.6 泄漏向量表**：逐条列「泄漏向量→由哪层关闭→跳过该层剩什么」——每层独立必要性显式化（无单层包含另一层）；收尾规则行即 fail-closed 总纲「a VM whose teardown cannot be proven is destroyed, never reused」（D-state 进程不可杀→唯一安全替代=销毁，成本=冷启动离请求路径）。
2. **两类设计内接受的残留（诚实披露未闭合保证）**：①netns 累计计数器（仅聚合无 per-flow 状态）；②**租户可链接性**——boot_id/uptime 连续性/外部源 IP-MAC 跨租户存活，观察者可关联同一 VM 服务过两个租户（egress 绑定可归因流量但不隐藏机器复用）。**承认边界而非假装闭合**——与「覆盖不到显式 Inconclusive」同构的顶级示范。
3. **把 LLM 当 exfil 通道的威胁建模（业界少见）**：原文「agents leak ambient strings to third-party LLMs wholesale, so the sandbox must not contain either artifact」——**.sandfs-id 身份戳**（id/seed 世代/HMAC）用只读 /dev/null 盖住；volume 名 HMAC 派生且**根本不进 guest**（filter 以世代别名呈现，/proc/self/mountinfo 根字段带不出名字）；非 UTF-8 根名永不匹配 allow-list 即拒绝。e2e/share-root-gate.sh 以 mountinfo_name_free、stamp_masked 两断言活体钉住。
4. **编译期闸（shift-left 的编译器级实现）**：virtio-fs opcode 分发「a new opcode fails to compile until it is both routed and classified」——新协议操作码未经安全分类无法编译；share-root 类闸 exhaustive over opcode enum；路径名仅以已验证类型存在（无原始字节路径，「a new opcode cannot reintroduce the hole without failing to compile」）；kernel/build.sh 编译期拒 x32-capable 配置与 vsock loopback。
5. **fail-closed 默认态无处不在**：virtio-fs 设备以**显式空 allowed_dirs 创建**（首挂载前无任何目录可见）；「config defaults to empty, the device normalizes absence to empty, **no unfiltered mode exists**」——配置层不存在「关掉过滤」的值。
6. **hostile-peer 协议**：warden 假设对端敌意——malformed frames/超大 body/敌意 mount_point/连接与 body DoS 上限均不得杀死 PID 1（warden-hostile.sh 963 行钉住）；per-VM session-key 在任何认证帧之前投递且不上内核命令行；对端 CID 非 host 即断连（协议层不信任内核层事实）。
7. **/proc/net 不 mask 的技术理由**：magic symlink 会绑到 warden 自己的 /proc/<pid>/net——故不做掩盖，改在 guest 内核层 hash net_cookie 替代 netns 指针关闭 netlink 表地址泄露——**给出「为什么不这样防」的替代闭合位置**，与「检查粒度是安全参数」同构。
8. **热路径权衡显式化**：sync exec 故意不加入 agent cgroup（挪任务进 cgroup 在 tinyVM 内耗毫秒、占了热路径）→ setsid 逃逸进程组由 rule-A sweep 补（SIGKILL PID 1 外全部用户进程）；「Without the sweep, one `setsid sleep infinity &` would pin the mount, every switch would end in EBUSY, and the VM would be destroyed」——性能权衡的 安全后果与补位机制同时写明。
9. **同 uid 0 的特殊处理**：agent 与 warden 同 uid——Linux 同主检查允许同 uid 调节者无能力重调他人任务→exec filter 拒绝对 PID 1 的 prlimit64/setpriority/sched_*；unmount 时从启动快照重写 warden 自身 nice/affinity（worker 线程 tid 经典 BPF 不能命名）。

## 三、check-docs-truth.py：双向机械「代码↔文档」漂移闸（本轮最重要发现）

e2e/check-docs-truth.py + docs-truth.sh——「standing code<->docs drift gate. Mechanical, READ-ONLY checks derived from the code (**the authority**), not from a hand-kept copy」：**七类双向检查**（每类双向运行，新增与删除都被抓）：
- flags：三个组件注册的 CLI flag ↔ 配置文档页全部反引号 token；
- keys：YAML struct tag 递归展开 ↔ 配置页点路径；
- routes：HTTP 路由注册 ↔ API 文档 + CLAUDE.md 反引号 route token；
- errors：error_code 字符串常量 ↔ 文档（文档命名的 SCREAMING_SNAKE 必须真被代码发出）；
- env：os.Getenv/env::var 实际读取 ↔ 文档（含显式 allowlist 例外）；
- mcp：工具名注册表 ↔ MCP Tools 表（双向）；
- metrics：sandswap_* 指标 ↔ Prometheus 文档（双向）。

配套 build-gate-selftest.sh（内核编译闸自测）与 72 个 e2e 套件。**§6 原文：「pinned by dedicated end-to-end suites, not by inspection」**——全部隔离主张由可执行套件承载而非检查式文档。

## 四、基准报告增量

- 硬件：**TencentOS Server 4 云裸金属**（腾讯云）；每 cell P95（n=100 warm/n=100 cold），「no re-computation or rounding」，原始日志 baremetal-raw/ 同仓公开；
- 同页披露嵌套虚拟化对照（GCP VM 内 ~3-4× 更高数字+测得解释）——跨环境敏感性与劣化原因主动公开；
- 真实 Claude Code 测量：MCP 每调用付一次全新连接（TCP+TLS+initialize），keep-alive 后 ~0.5ms——Table 5 的 ① 列大头是客户端连接而非沙箱（论文已注明）。

## 五、第二轮判定与对本仓对齐（advisor-only）

1. **主张可信度上调**：第一轮判「自报 E1/E2 边缘」，第二轮代码核验后——机制类主张（fail-closed/隔离/回收链）有代码+单测+e2e 三层承载，可信度升至「机制主张可信、性能数字仍为单环境自测」；残留可链接性与 netns 计数器两项**设计内未闭合**已如实披露——这是开源基建项目罕见的诚实度水平。
2. **check-docs-truth 双向闸 = 本仓 §8「散文不是真相源」的完整工程实现**：本仓 AGENTS.md/文档与代码的漂移目前靠评审与 manifest 字节锁，未机械双向核对；可作 WORK_ITEMS 候选——以代码为权威对 flags/路由/退出码/环境变量做双向脚本闸（红→绿见证：故意在文档加一个不存在的 flag 应被闸拦截）。
3. **「LLM 是泄密通道」威胁建模**：本仓 KB 卡 provenance/support 含内部路径与项目名，若本仓工件被外发 LLM 处理（本任务场景即如此），身份工件随散文 wholesale 泄漏——应对=工件内敏感标识显式最小化（与本仓「key 仅内存」同方向），及对外发内容做身份戳扫描。advisor-only 参考。
4. **编译期闸模式**：「未分类的操作码无法编译」=本仓 unit_guard/type_check 层的极端形态——新增分支未经安全分类即构建失败；本仓 tools 新增子命令/退出码可用同思路钉住（enum exhaustive + 编译/测试期拦截）。
5. **两类设计内残留的披露格式**：「关闭什么→跳过剩什么」双列表格可迁移到本仓任何守卫体系文档：每条守卫写明「若此守卫缺失，残余风险是什么」——负面断言覆盖律的表格化。
6. **不新增基建相关度结论**：第一轮判定不变（本仓无自建沙箱需求）；本轮全部增量在**模式层**（文档真值闸/编译闸/披露格式/威胁建模）。

## 六、纪律声明

- 全程只读（clone 到 /tmp 未入仓依赖）；知乎回答正文两轮四攻不可达如实声明；性能数字未复跑如实声明；代码核验为抽查级非全量审计（1,426 文件仅抽 6 类主张+3 套件规模），未做安全渗透或 fuzz。
- advisor-only，不进判定链；候选卡 2 张草案（未写回待裁定）；终局裁定权归用户。
