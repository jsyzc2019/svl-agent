# im4codes/imcodes 第二轮两遍深挖报告（自举底座宣称核验）

**审计目录**：`audit_imcodes_20270101/`（第二轮）· **prereg_round2（分析前锁）**：sha8 `0074922d`
**增量取证**：9 文件 259,770 B（第三遍 + 第四遍），累计 55 文件 1,075,983 B，清单见 `sources/sha256sums.txt`
**写回**：KB 648→650（KB-EXT-IMC-03/04，白名单授权）

## 1. 五环节宣称核验结论（第四遍代码级）

| 环节 | 宣称 | 核验结果 | 一手证据 |
|---|---|---|---|
| 需求拆解 | Main Window(Brain) 分解目标→Brief+编号 checklist | ✅ 结构确认：`global_tasks.brain_text/brain_state`、checklist 进度三态 total/implemented/audited、awaiting_brain_decision 状态机 | shared/global-task-mode.ts |
| 编码 | Sub-Window 执行 + worktree 隔离 | ✅（第一轮已核 workspace.ts/pool.ts；本轮契约层补充执行者证据义务） | task-pairs/* |
| 异厂商互审 | Executor×Auditor 跨供应商 + PASS/REWORK 收敛 | ✅ **全景确认且远超宣称**：audit-convergence v1 八组条款 + peer-audit 版本化信封严格解析器 | shared/audit-convergence.ts、shared/peer-audit.ts |
| 跨系统真机测试 | 受控节点远程执行 | ✅ 且语义诚实度极高：结局显式三态 union **永不坍缩**（歧义→INDETERMINATE，因命令可能已跑，绝不映射 not_dispatched） | src/daemon/machine-exec-client.ts |
| 多端打包发布 | OTA/自动升级 | ✅ 分阶段安装：先验证后切换、exit 0 无工件=失败、磁盘不足整体不改、回滚重启 | src/util/posix-upgrade-script.ts |
| 7 天配额均衡 | 跨账号均衡 | ⚠️ 部分确认：token-usage 事实表（payload_hash 去重、metadata_completeness complete/partial）代码级确认；**7 天滚动均衡调度核心仍未单独取证，维持文档面标注** | server/src/db/token-usage-queries.ts |

**总体判定**：「100% self-bootstrapped」宣称与其代码库治理证据高度一致——自举的每一环节都有确定性契约/守卫背书，而非宣传语。

## 2. 第二轮核心洞见

1. **审计收敛契约 v1 全景（KB-EXT-IMC-03）**：整套契约由真实失败字段证据凝练（一个受监督特性 14 轮审计、4 次部署失败）→ 八组条款：P0 不可丢弃归一化（畸形配置回退 ['P0']）、verdict 对称定义、**反挑剔边界**（授权的故意产品行为不作 P0 政策异议，但真实安全缺陷永远 P0）、**证据完备性=P0**（只跑 1-2 个精选测试文件=block PASS）、类级修复禁点修、切片合并审计、契约体系统提示注册一次+消息只带引用（散文永不漂移）、非发现政策。
2. **远端执行不确定语义 + 分阶段升级（KB-EXT-IMC-04）**：结局三态 union 永不坍缩——歧义归 INDETERMINATE 因「命令可能已跑」；本仓负面断言覆盖律的远端执行域精确实例化。分阶段安装「先验证后切换」+「exit 0 无工件=失败」——成功判定须产物在场而非退出码。
3. **诚实治理的量化证据**：契约明文「一个监督特性跑了 14 轮审计 4 次部署失败」作为条款出处——把失败史写成规则源，与本仓 shift_left_log 红绿见证同构（佐证+增量：失败案例直接编译进契约正文）。

## 3. BIA 去重三分（第二轮）

| 分档 | 计数 | 明细 |
|---|---|---|
| fully_covered | 2 | 红绿见证/失败教训落检查（本仓 §8）；payload 去重（本仓 SHA 留痕） |
| partial | 2 | 契约条款化失败史 → 并入 IMC-03；exit-0 不信任 → 并入 IMC-04 |
| structural_gap | 2 | 审计收敛契约全景（IMC-03）、远端执行三态+分阶段升级（IMC-04） |

## 4. 过程如实记录

- 候选 JSON 两处内嵌英文引号未转义致 ingest JSONDecodeError——修复全角括号内引号后通过（工具如实报错，未绕过）。
- IMC-04 首跑 SKIP_AUTONOMY_WHITELIST（卡型不符），修正 kind 后通过——白名单守卫第二次拦截，如实记录。

## 5. 判定边界

三值 GAP_INCONCLUSIVE / l3=false / absolute=false 零接触；六字段恒定；冻结面零接触；advisor-only 不进判定链；终局裁定权归用户。
