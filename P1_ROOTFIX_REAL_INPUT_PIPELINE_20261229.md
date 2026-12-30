# §4S843 P1 根治：自建判据的真实输入管线（2026-12-29）

> 用户裁定：「按P1候选根治」（承接 §4S842 核查发现的 B/C 级缺口）。
> spec-driven 门自检：本文件即实现前合同。

## 目标

把 §4S842 判为 B/C 级的判据从「建而未驱」接到**真实输入**上：看板 12 项中
M2/M3/M4/M5/M8/M10 的 NO_LIVE_INPUT 改为吃真实台账/远端真相派生的事件；
判定逻辑（agent_handover_gates）一字不改；缺真实输入的门（M9）保持 NO_LIVE_INPUT。

## 范围

| 项 | 内容 | 真实派生源 |
|---|---|---|
| W1 | `tools/scheduler_truth.py` 远端权威核对，落 `M10_SCHEDULED_RUN` 事件 | 远端 main `base_beat_log`（411 行，末条 2026-12-28T16:23:57Z，stall 2.12h）+ 远端 `unified_scheduler_log`；token 白名单仅内存（复用 heartbeat_self_heal 模式） |
| W1b | `status.py`「调度到期未执行」口径修正：本地台账停更=沙箱休眠架构性现象，云端真相以最近 M10_SCHEDULED_RUN 事件为准；status 本身保持不联网 | 本地事件台账 |
| W2 | `tools/real_input_pipeline.py` 派生器 + collector `derive` 子命令 | ① `life_kernel/data/shift_left_log.jsonl`（2 条 ACCEPTED）→ M2_CLASS_FIX；② prereg+result 配对（最新一份）→ M3_OUTCOME_CONTRACT + M3_GOAL_MEASUREMENT；③ prereg `amendments`（§4S840 真实修订）→ M4_DEVIATION；④ 红臂见证（witnesses/ + without_fix=failed 实录）→ M5_REFUTATION；⑤ `OPERATING_AUTHORITY.md`+`PUSH_POLICY.md` 现场结构化 → M8_POLICY_HYGIENE |

## 不做什么（边界）

- 不伪造事件：每条派生事件必须带 `source_files`（路径+SHA256 全量），派生器拒绝无源字段；
- 不改 `agent_handover_gates.py` 任何判定函数；不碰冻结五件套；不翻三值六字段；
- M9 保持 NO_LIVE_INPUT（本仓无 .git，如实）；M4_CLARIFICATION 无真实台账不造；
- auto_adopt_allowed=False 恒定；collector 仍是唯一事件写入口；
- GAP 是合法结果：接通后若真实数据不达标，如实 GAP，不放水。

## 验收判据（可机械判定）

1. **红→绿见证**：派生前看板 M2/M3/M4/M5/M8/M10=NO_LIVE_INPUT；注入真实派生事件后变为 PASS 或 GAP（非 NO_LIVE_INPUT）；测试在无事件环境真实失败（断言失败非导入错误）。
2. **伪造拒绝**：无 `source_files` 或源文件 SHA 不符的候选事件，derive 拒绝写盘（单元测试）。
3. **端到端**：`derive` + `scheduler_truth --once` 实跑后 `status.py --handover-board` 中 NO_LIVE_INPUT ≤ 2（仅 M4_CLARIFICATION/M9 可保留）。
4. **守卫不变**：QUICK GREEN、冻结五件套 SHA 零漂移、三值六字段零漂移、manifest verify 全等。
5. **幂等**：重复 derive/scheduler_truth 不产生重复事件（dedup_key 幂等）。
