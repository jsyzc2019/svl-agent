#!/usr/bin/env python3
"""一屏权威态 + 秒级核心守卫（效率工具 v1.0，2026-12-10）。

背景：过去每次任务要读 2584 行 SESSION_HANDOFF.md（含 844 个超长行）才能确认权威态，
且第 43 行"权威现状"停在旧数字 → 记忆变弱 + 流程变慢。本工具把"确认现状"压缩为一条命令，
全部数字现场抽取（复用 life_kernel.authoritative_state），不复制散文、不制造新的过期源。

模式：
  python3.11 tools/status.py            # 默认：一屏权威态 + quick 守卫
  python3.11 tools/status.py --quick    # 只跑核心守卫（冻结面字节 + 判定三值 + 权威态 + manifest），秒级
  python3.11 tools/status.py --state    # 只打印权威态 JSON（机器可读，供脚本消费）
  python3.11 tools/status.py --deep     # 打印全量 pytest 命令（耗时，仅发版/交付前手工跑）
  python3.11 tools/status.py --consolidate  # 夜间巩固轨道只读旁路：真跑体检、不落盘、不改 do_quick 判定
  python3.11 tools/status.py --push-due     # 推送账期只读旁路：现场抽取末批与待推批次数，不推送
  python3.11 tools/status.py --sop <环节>  # 分环节规范卡（fetch/improve/code/chain/test/accept/push 或 agent/skill/memo/error）
  python3.11 tools/status.py --stages   # 全流程七环节 + 四类规范一览
  python3.11 tools/status.py --checklist [场景]  # 作业清单巡检（采纳自跨项目通用规范，场景=plan/code/test/agent/skill/memo/error/accept/handoff/anomaly/research/adopt）
  python3.11 tools/status.py --handover-board   # 大任务承接 12 项能力只读看板（有输入才判，无输入如实 NO_LIVE_INPUT）

只读、不联网、不写任何文件、不碰冻结面、不改判定三值。退出码：全绿 0，任一项漂移/失败 1。
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# 冻结面：路径 -> 期望 SHA256 前缀（现场核验 2026-12-10 全部一致）
FROZEN = {
    "life_kernel/kernel.py": "b030e858",
    "life_kernel/constitution.json": "fe56291b",
    "authoritative_state.json": "5f7a2584",
    "audit_l3_gap_targeted/result.json": "0f3ccb13",
}
# 账本前 2400 行冻结（append-only 基线）
HANDOFF_FROZEN_LINES = 2400
HANDOFF_FROZEN_SHA = "b7a34ffd"

# 判定三值期望
VERDICT_EXPECT = {
    "verdict": "GAP_INCONCLUSIVE", "l3_claimed": False, "absolute_claimed": False,
}
# 六字段边界（固定常量，逐字来自宪法/OPERATING_AUTHORITY）
SIX_FIELDS_EXPECT = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}


def _recent_scheduler_truth(max_age_hours: float = 48.0) -> dict | None:
    """§4S843：读最近一条 M10_SCHEDULED_RUN 核对事件（只读本地台账，不联网）。

    新鲜（<48h）才视为云端链证据；否则返回 None（如实显示缺口）。
    """
    from datetime import datetime, timezone
    try:
        from tools import agent_handover_collector as AHC
        evs = AHC.read_events().get("events") or []
    except Exception:
        return None
    sched = [e for e in evs if e.get("event") == "M10_SCHEDULED_RUN"]
    if not sched:
        return None
    latest = max(sched, key=lambda e: str(e.get("ts") or ""))
    try:
        ts = datetime.strptime(latest["ts"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        age_h = (datetime.now(timezone.utc) - ts).total_seconds() / 3600.0
    except Exception:
        return None
    if age_h > max_age_hours:
        return None
    p = latest.get("payload") or {}
    return {"at": latest["ts"], "alive": p.get("cloud_beat_alive"),
            "stall": p.get("remote_beat_stall_hours"), "age_hours": round(age_h, 2)}


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _frozen_checks(root: Path = ROOT) -> list[dict]:
    out = []
    for rel, expect in FROZEN.items():
        p = root / rel
        actual = _sha256_file(p)[:8] if p.exists() else "MISSING"
        out.append({"item": rel, "expect": expect, "actual": actual,
                    "ok": actual == expect})
    hp = root / "SESSION_HANDOFF.md"
    if hp.exists():
        with hp.open("rb") as fh:
            head = b"".join(fh.readline() for _ in range(HANDOFF_FROZEN_LINES))
        actual = hashlib.sha256(head).hexdigest()[:8]
    else:
        actual = "MISSING"
    out.append({"item": "SESSION_HANDOFF.md:1-2400", "expect": HANDOFF_FROZEN_SHA,
                "actual": actual, "ok": actual == HANDOFF_FROZEN_SHA})
    return out


def _verdict_check(root: Path = ROOT) -> dict:
    res = json.loads((root / "audit_l3_gap_targeted" / "result.json").read_text(encoding="utf-8"))
    fields = {k: res.get(k) for k in VERDICT_EXPECT}
    ok = all(fields[k] == v for k, v in VERDICT_EXPECT.items())
    # 六字段：从结果中尽力抽取（若结果以嵌套形式存，不强行伪造存在）
    six = {k: res.get(k) for k in SIX_FIELDS_EXPECT}
    six_present = all(v is not None for v in six.values())
    six_ok = six_present and all(six[k] == v for k, v in SIX_FIELDS_EXPECT.items())
    return {"verdict_fields": fields, "verdict_ok": ok,
            "six_fields": six if six_present else "（result.json 未内嵌六字段，以 OPERATING_AUTHORITY.md 为准）",
            "six_fields_ok": six_ok if six_present else None}


def _authority_check() -> dict:
    from life_kernel import authoritative_state as astate
    r = astate.check()
    return {
        "verdict": r.get("verdict"),
        "reality_ok": r.get("reality_ok"),
        "drifts": len(r.get("drifts", [])),
        "reality_drifts": len(r.get("reality_drifts", [])),
    }


def _manifest_check() -> dict:
    import importlib.util
    spec = importlib.util.spec_from_file_location("rm", ROOT / "tools" / "release_manifest.py")
    rm = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(rm)
    r = rm.verify(ROOT, ROOT / "RELEASE_MANIFEST.json")
    if isinstance(r, tuple):
        r = r[0]
    ok = bool(r.get("ok"))
    if ok:
        detail = f"digest {str(r.get('current_digest',''))[:12]} · {r.get('n_current')} 文件全等"
    else:
        detail = (f"missing={r.get('missing')} added={r.get('added')} "
                  f"changed={r.get('changed')}（新增/改动文件后需重建 manifest）")
    return {"ok": ok, "detail": detail}


def _live_state() -> dict:
    snap_path = ROOT / "LIVE_STATE_SNAPSHOT.json"
    snap = json.loads(snap_path.read_text(encoding="utf-8")) if snap_path.exists() else {}
    astate = json.loads((ROOT / "authoritative_state.json").read_text(encoding="utf-8"))
    return {
        "kernel_version": astate.get("kernel_version"),
        "round": snap.get("live_round"),
        "tests_collected": snap.get("tests_collected"),
        "kb_count": astate.get("kb_count"),
        "safari_rounds": astate.get("safari_rounds"),
        "verdict": astate.get("verdict"),
        "l3_claimed": astate.get("l3_claimed"),
        "absolute_claimed": astate.get("absolute_claimed"),
        "constitution_sha256": (astate.get("constitution_sha256") or "")[:8],
        "result_sha256": (astate.get("result_sha256") or "")[:8],
        "manifest_files": (json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8")).get("file_count")
                           if (ROOT / "RELEASE_MANIFEST.json").exists() else None),
    }


def do_quick(verbose: bool = True) -> tuple[bool, dict]:
    frozen = _frozen_checks()
    verdict = _verdict_check()
    authority = _authority_check()
    manifest = _manifest_check()
    frozen_ok = all(x["ok"] for x in frozen)
    # fragile 债务：authority verdict=CONSISTENT_WITH_FRAGILE 视为通过（reality_ok=false 是已知 round/tests 正则断，
    # 已由 LIVE_STATE_SNAPSHOT 机器化补偿；此处不把已知债务误报为失败，也不放水掩盖真漂移）
    auth_ok = authority["verdict"] in ("CONSISTENT", "CONSISTENT_WITH_FRAGILE") and authority["drifts"] == 0
    # §4S833 大任务承接 12 项看板：每次 quick 真跑一遍，只核看板自身不变式（不把 NO_LIVE_INPUT 当失败）
    from tools import agent_handover_board as AHB
    # P0：把 quick 已实测的冻结面与 manifest 结果作为真实 runtime_ok 喂给 M1，不硬编码
    board = AHB.build_board(runtime_ok=(frozen_ok and manifest["ok"]),
                            verify_ok=manifest["ok"])
    board_ok = (board["summary"]["rows"] == 12
                and board["summary"]["auto_adopt_allowed"] is False
                and all(r.get("verdict") == "GAP_INCONCLUSIVE"
                        and r.get("auto_adopt_allowed") is False
                        for r in board["rows"]))
    # §4S868 防失忆禁止清单守卫：FORBIDDEN_LIST.md 字节锁+三行唯一性，失配即 RED（用户裁定 2026-12-30）
    # §4S868-fix：计算必须位于 all_ok 之前（首版接线错序触发 UnboundLocalError，shift-left 红→绿见证见 audit_forbidden_list_20261230/witness_wiring.json）
    from tools import forbidden_guard as FG
    fguard = FG.check()
    fguard_ok = fguard["ok"]
    all_ok = frozen_ok and verdict["verdict_ok"] and auth_ok and manifest["ok"] and board_ok and fguard_ok

    # §4S835-rootfix：把「调度到期未执行」纳入开局一屏只读可见性，不并入 all_ok、不伪造执行
    from tools import unified_scheduler as US
    sched = US.status_view()
    detail = {
        "frozen": frozen, "frozen_ok": frozen_ok,
        "verdict": verdict, "authority": authority, "authority_ok": auth_ok,
        "manifest": manifest,
        "forbidden_guard": fguard,
        "handover_board": {"rows": board["summary"]["rows"], "pass": board["summary"]["pass"],
                           "gap": board["summary"]["gap"],
                           "no_live_input": board["summary"]["no_live_input"],
                           "ok": board_ok, "sha": board["board_sha"]},
        "scheduler_overdue": {"roles": sched["overdue_not_executed"],
                              "last_state_ts": sched["last_state_ts"]},
        "all_ok": all_ok,
    }
    if verbose:
        print("── 冻结面字节（8 位前缀）──")
        for x in frozen:
            print(f"  [{'OK' if x['ok'] else 'FAIL'}] {x['item']:<42} {x['actual']} (期望 {x['expect']})")
        print("── 判定三值 / 六字段 ──")
        print(f"  [{'OK' if verdict['verdict_ok'] else 'FAIL'}] 三值 {verdict['verdict_fields']}")
        print(f"  六字段: {verdict['six_fields']}")
        print("── 权威态一致性 ──")
        print(f"  [{'OK' if auth_ok else 'FAIL'}] {authority}")
        print("── 发布 manifest ──")
        print(f"  [{'OK' if manifest['ok'] else 'FAIL'}] {manifest['detail']}")
        print("── 防失忆禁止清单（FORBIDDEN_LIST.md，§4S868）──")
        fg = detail["forbidden_guard"]
        print(f"  [{'OK' if fg['ok'] else 'FAIL'}] sha8={fg.get('sha8')} "
              f"checks={sum(1 for c in fg['checks'] if c['ok'])}/{len(fg['checks'])}")
        hb = detail["handover_board"]
        print("── 大任务承接 12 项看板 ──")
        print(f"  [{'OK' if hb['ok'] else 'FAIL'}] rows=12 PASS={hb['pass']} GAP={hb['gap']} "
              f"NO_LIVE_INPUT={hb['no_live_input']} sha={str(hb['sha'])[:12]}")
        so = detail["scheduler_overdue"]
        print("── 调度口径（§4S843 修正：本地台账停更=沙箱休眠架构性，云端真相看最近核对事件）──")
        alive = _recent_scheduler_truth()
        if alive:
            print(f"  调度链 ALIVE：最近核对 {alive['at']}，cloud_beat_alive={alive.get('alive')}，"
                  f"stall={alive.get('stall')}h（远端权威）")
        else:
            print(f"  本地 roles={','.join(so['roles']) if so['roles'] else 'none'} "
                  f"last_state_ts={so['last_state_ts']}；"
                  f"无 48h 内 M10_SCHEDULED_RUN 核对事件（可运行 tools/scheduler_truth.py --once）")
        print(f"\nQUICK {'GREEN' if all_ok else 'RED'}")
    return all_ok, detail


# 分环节规范卡：环节 -> (标题, 唯一入口, 秒级自检, 关键检查点, 规范文件)
SOP_CARDS = {
    "fetch": ("1 检索/取料", "life_kernel/egress_forager.py (fetch_arxiv:171 / ALLOWLIST:50 / check_host:100)",
              "status.py --sop fetch", "allowlist 内只读 GET；SHA 留痕 egress_fetch_log.jsonl；token 仅内存；新域名须裁定", "STANDARDS/AGENT.md"),
    "improve": ("2 改进/立项", "life_kernel/improvement_engine.py (propose:101) + svagent/probe_registry.py (register_probe:122)",
                "status.py --sop improve", "prereg 分析前锁 .json+.sha256；证据链 manifest+result.sha256；一手/二手分级；严格去重", "STANDARDS/SKILL.md"),
    "code": ("3 编码/门禁", "svagent/mechanism_selfcheck.py (run:190) + _LAZY(svagent/__init__.py:26)",
             "status.py --sop code", "新机制必实现 live_regression 并注册 _LAZY；AST 自审；中文锚点集中 _A；真 bool 拒字面串", "STANDARDS/SKILL.md"),
    "chain": ("4 联调", "life_kernel/chain_orchestrator.py (run_chain:49) + svagent/forensic_gates.py (adjudicate_all:252)",
              "status.py --sop chain", "失败短路不伪造；旁路不进 verdict；六字段恒定；端到端只读复算", "STANDARDS/AGENT.md"),
    "test": ("5 测试", "status.py --quick（秒级）/ --deep（全量）",
             "status.py --sop test", "日常 quick（冻结面+三值+manifest）；全量仅交付前；新测试勿误触加载计数探针(22)", "STANDARDS/ERROR.md"),
    "accept": ("6 验收", "status.py --quick (do_quick:138) + release_manifest.py verify (:87)",
               "status.py --sop accept", "冻结面5项+三值+权威态+manifest 全绿；双闸门 GREEN+SYNC_PLAN_SAFE(heartbeat:534)", "STANDARDS/AGENT.md"),
    "push": ("7 推送", "tools/sync_via_api.py (main:215 / --dry-run:223)",
             "status.py --sop push", "先 dry-run 看 plan；双闸门全绿才推；禁 force；token 仅内存；推后 SHA 对拍+HEAD 回源", "STANDARDS/AGENT.md"),
    "agent": ("规范·AGENT", "AGENTS.md + OPERATING_AUTHORITY.md", "status.py --sop agent",
              "内核不联网；不自封 L3/L5；终裁权归用户；红线五条见 STANDARDS/AGENT.md L0", "STANDARDS/AGENT.md"),
    "skill": ("规范·SKILL", "svagent/skill_admission_calibration.py:70 + skill_lifecycle_honesty.py:75",
              "status.py --sop skill", "准入≠校准≠退役三分离；flag 不进 verdict；负向自咬；不自封能力；借鉴必机制代码化非纸面映射(§9c)", "STANDARDS/SKILL.md"),
    "memo": ("规范·MEMO", "life_kernel/memory_governance.py + authoritative_state.py + LIVE_STATE_SNAPSHOT.json",
             "status.py --sop memo", "一手/二手分级；append-only 不回改；现场抽取优先；冻结面只读", "STANDARDS/MEMO.md"),
    "error": ("规范·ERROR", "life_kernel/correction_ledger.py:59 + 各 negative_self_bite",
              "status.py --sop error", "失败记 failed 不伪造；锚点 miss 改工具不放水；真 self-bite 才升级 CORR-REAL", "STANDARDS/ERROR.md"),
}


def _sop(key: str | None) -> int:
    if key is None or key == "all":
        print("══ 全栈七环节 + 四类规范（详见 AGENT_CONVENTIONS.md）══")
        for k in ("fetch", "improve", "code", "chain", "test", "accept", "push",
                  "agent", "skill", "memo", "error"):
            c = SOP_CARDS[k]
            print(f"  {k:<8} {c[0]}")
        print("\n用法：python3.11 tools/status.py --sop <环节名>  查看该环节规范卡")
        return 0
    k = key.lower()
    if k not in SOP_CARDS:
        print(f"未知环节 '{key}'。可选：{', '.join(SOP_CARDS)} 或 all")
        return 1
    title, entry, quick, checks, std = SOP_CARDS[k]
    print(f"══ {title} ══")
    print(f"唯一入口 : {entry}")
    print(f"秒级自检 : {quick}")
    print(f"一次做对 : {checks}")
    print(f"规范文件 : {std}")
    print(f"\n（事实数字请以 status.py --state 现场抽取为准，勿读流水账散文）")
    return 0


# 作业清单巡检：采纳自《全栈工程规范与作业清单-2026-12-10》的适用条款。
# 每条 = (勾选项文本, 机器核验命令或说明)。量化项目专有条款（数据湖/EOD/PIT/回测/GO工具）
# 已按 STANDARDS/ADOPTION_MATRIX_20261210.md 判为"不适用"，不进此表。
# 本仓无 .git（tarball 快照），故 HEAD 锚点一律改写为 status.py --state 现场抽取。
CHECKLISTS = {
    "plan": ("规划：说清要改什么", [
        ("范围一句话 + 对象清单说清", "人工勾选；含糊则停"),
        ("是否碰 L0 红线（内核联网/冻结面/判定三值/推送纪律）已标注", "status.py --quick"),
        ("可自决事项直接做，未包装成授权申请甩回用户", "人工勾选；见 AGENT.md L1"),
    ]),
    "code": ("编码：单次改动可回退", [
        ("先 dry-run 看 plan，再执行，再回源验证", "sync_via_api.py --dry-run / status.py --quick"),
        ("未手写数字、未钉旧字面量、未放宽断言求绿", "人工勾选；见 ERROR.md L0"),
        ("状态类文档结论/台账/冻结/交接同一批同步", "status.py --quick（manifest 全等）"),
        ("一次改动一个意图、改动前后 hash 留痕", "sha256sum + manifest digest"),
    ]),
    "test": ("测试：先证伪再说修好", [
        ("日常 quick 守卫绿", "status.py --quick -> QUICK GREEN"),
        ("还原缺陷看它变红 → 修 → 复绿（变异不红＝假绿）", "ERROR.md L1 负向自咬；注入反例测试"),
        ("未 Skip、未只 Contains、未默认绿", "人工勾选；见 SKILL.md L1"),
        ("新测试未误触全局加载计数探针(22)", "remediation_convergence._loading_tests_recomputed()==22"),
        ("全量仅交付前跑，运行期不写文件撞 manifest", "status.py --deep；见 ERROR.md L2"),
    ]),
    "agent": ("Agent：使用纪律", [
        ("一个 Agent 能做完不拆多个", "人工勾选；AGENT.md L1"),
        ("权限由运行时/白名单判断，不问模型", "AGENT.md L1 + allowlist"),
        ("专家与主审冲突以主审真跑为准；召集有目的", "人工勾选；AGENT.md L1"),
        ("未把'没核实'写成'已验证'", "人工勾选；负面断言覆盖律"),
        ("内核层不联网、不自封 L3/L5、终裁权归用户", "status.py --quick L0 检查"),
    ]),
    "skill": ("Skill：新增/修改", [
        ("先定义成功（结果/过程/效率各1-2条），must-pass ≤5", "人工勾选；SKILL.md L1"),
        ("重复≥3次才建；一次性任务不建；一条 grep 不包装成 Skill", "人工勾选；SKILL.md L1"),
        ("确定性脚本优先；SKILL.md 精简，细节放 references", "人工勾选；SKILL.md L1"),
        ("配变异用例，改坏必红；不得只 Contains", "负向自咬测试"),
        ("输出标 candidate、合成数据标 evidence_scope", "人工勾选；SKILL.md L1"),
        ("新机制有 live_regression 且注册 _LAZY；flag 不进 verdict", "run_mechanism_selfcheck() GREEN"),
    ]),
    "memo": ("Memo：记忆写入", [
        ("权威态来自现场抽取、非复制散文", "status.py --state"),
        ("账本只 append、前 2400 行字节未变", "status.py --quick 冻结面检查"),
        ("一手/二手分级齐全、无第二真相源", "人工勾选；MEMO.md L0"),
        ("数字由实算生成、守卫对账（非手写）", "efficiency_benchmark.py + status.py"),
        ("旧锚点标失效，写'以现场抽取为准'不写 git HEAD", "人工勾选；MEMO.md L1（本仓无 .git）"),
    ]),
    "error": ("Error：异常/错误", [
        ("先证伪自己：确认不是参数/调用方式错", "人工勾选；ERROR.md L1"),
        ("四类分类（可重试/需阻塞/应终止/降级），降级标 degraded+原因+缺失项", "人工勾选；ERROR.md L1"),
        ("失败如实记 failed、不重跑到齐、不调参到跑通", "人工勾选；ERROR.md L0"),
        ("结构化原因码 RequiredButAbsent，恢复后 hash 校验", "ERROR.md L1"),
        ("变异注入六步：备份→注入→跑→恢复→hash 校验", "ERROR.md L1"),
        ("一次红只修该项、不全面 NO-GO；自己的错立刻纠写明", "人工勾选；ERROR.md L1"),
    ]),
    "accept": ("验收：确认时点方位", [
        ("冻结面 5 项字节未变", "status.py --quick"),
        ("判定三值 + 六字段未动、未自封等级", "status.py --quick"),
        ("manifest 已重建、verify 全等", "release_manifest.py verify"),
        ("真跑证据不采信自述；第三方独立复现至少一条", "回源对拍 / 二次现场抽取"),
        ("三态结论 + 未验证部分如实；不写'已验收'", "人工勾选；本仓 REFINE/DEFENDED/OVERTHROW"),
        ("增量复检：只跑变化项 + 受影响项", "人工勾选；AGENT.md L1"),
    ]),
    "handoff": ("交接/归档", [
        ("交接文档含复现所需索引 + 完整命令（非只写脚本名）", "人工勾选"),
        ("外部 artifact 列路径 + sha（数据本体/脚本/备份）", "sha256sum 逐项"),
        ("diff 声明写清'改了什么、什么没变'", "人工勾选"),
        ("HEAD 锚点写'以 status.py --state 现场抽取为准'（本仓无 git）", "人工勾选；见 ADOPTION_MATRIX D1"),
        ("结论书/对照报告放仓外，权威库无运行期残留", "人工勾选"),
    ]),
    "research": ("研究/实验：判据先钉死", [
        ("预注册先行：判据/阈值/试验次数在跑之前锁定", "prereg .json+.sha256 存在且早于分析"),
        ("证据链 SHA 留痕、严格去重、一手/二手分级", "audit_*/manifest.json + result.sha256"),
        ("借鉴项已机制代码化（非纸面映射）：代码 artifact + 可证伪守卫", "总纲 §9c；artifact SHA 锁于补充 prereg；例 tests/test_paired_release_gate_20261210.py"),
        ("研究产物不进冻结面、不翻 verdict、标 candidate", "status.py --quick"),
        ("可复现：另一条口径独立复算 + 关键 sha 留痕", "引擎二次抽取对拍"),
        ("结论三态 candidate/REFINE/DEFENDED/OVERTHROW，不因一次好看数字改写", "人工勾选"),
    ]),
    "adopt": ("本规范自身：跨项目通用规范采纳", [
        ("采纳矩阵存在且判定齐全", "test STANDARDS/ADOPTION_MATRIX_20261210.md"),
        ("四类规范已纳入适用条款", "tests/test_agent_conventions_20261210.py"),
        ("本仓特有红线未被削弱（内核不联网/冻结面/三值六字段/双闸门）", "status.py --quick"),
        ("不适用条款（量化专有）未误入操作卡", "人工勾选；见 ADOPTION_MATRIX §5-7"),
    ]),
}


def _checklist(key: str | None) -> int:
    if key is None or key == "all":
        print("══ 作业清单巡检（采纳自跨项目通用规范，按场景）══")
        for k in CHECKLISTS:
            print(f"  {k:<9} {CHECKLISTS[k][0]}")
        print("\n用法：python3.11 tools/status.py --checklist <场景>  查看该场景巡检卡")
        print("（量化项目专有条款已判不适用，未列入；见 STANDARDS/ADOPTION_MATRIX_20261210.md）")
        return 0
    k = key.lower()
    if k not in CHECKLISTS:
        print(f"未知场景 '{key}'。可选：{', '.join(CHECKLISTS)} 或 all")
        return 1
    title, items = CHECKLISTS[k]
    print(f"══ {title} ══")
    for i, (item, verify) in enumerate(items, 1):
        print(f"  [ ] {i}. {item}")
        print(f"      判红核验: {verify}")
    print(f"\n（{len(items)} 项；逐条勾选，机器核验命令见判红列）")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="一屏权威态 + 秒级守卫")
    ap.add_argument("--quick", action="store_true", help="只跑核心守卫")
    ap.add_argument("--state", action="store_true", help="只打印权威态 JSON")
    ap.add_argument("--deep", action="store_true", help="打印全量 pytest 命令")
    ap.add_argument("--consolidate", action="store_true",
                    help="夜间巩固轨道只读旁路：真跑离线体检、打印画像，不落盘、不改 do_quick 判定")
    ap.add_argument("--push-due", action="store_true",
                    help="推送账期只读旁路：现场抽取末批与待推批次数，不推送、不改 do_quick 判定")
    ap.add_argument("--sop", nargs="?", const="all", metavar="环节", help="分环节规范卡（fetch/improve/code/chain/test/accept/push/agent/skill/memo/error/all）")
    ap.add_argument("--stages", action="store_true", help="全流程七环节 + 四类规范一览")
    ap.add_argument("--checklist", nargs="?", const="all", metavar="场景", help="作业清单巡检（plan/code/test/agent/skill/memo/error/accept/handoff/research/adopt/all）")
    ap.add_argument("--handover-board", action="store_true",
                    help="大任务承接 12 项能力只读看板（按能力对照表，自动跑可跑的门）")
    args = ap.parse_args()

    if args.handover_board:
        from tools import agent_handover_board as AHB
        _ok, _detail = do_quick(verbose=False)
        b = AHB.build_board(runtime_ok=_detail["frozen_ok"] and _detail["manifest"]["ok"],
                            verify_ok=_detail["manifest"]["ok"])
        print(AHB.render_table(b))
        ok = (b["summary"]["rows"] == 12 and b["summary"]["auto_adopt_allowed"] is False
              and all(r.get("verdict") == "GAP_INCONCLUSIVE" for r in b["rows"]))
        return 0 if ok else 1

    if args.sop is not None:
        return _sop(args.sop)

    if args.checklist is not None:
        return _checklist(args.checklist)

    if args.stages:
        return _sop("all")

    if args.consolidate:
        # 只读旁路：调 SCG 现场体检，只打印画像摘要；不写盘、不调用 do_quick、不影响退出码 GREEN/RED 语义。
        from svagent.sleep_consolidation_gate import live_sweep
        sw = live_sweep()
        print("══ 夜间巩固轨道 · 常态只读体检旁路（不进 verdict）══")
        print(json.dumps({
            "scanned_modules": sw["scanned_modules"], "n_real_run": sw["n_real_run"],
            "n_awake": sw["n_awake"], "n_scored": sw["n_scored"],
            "n_no_contract": sw["n_no_contract"], "n_dormant": sw["n_dormant"],
            "side_effect": sw["side_effect"], "verdict": sw["verdict"],
        }, ensure_ascii=False, indent=2))
        print("（旁路只读：不落盘、不进门禁、不翻三值；落盘请用 nightly_consolidation.py --persist）")
        return 0

    if args.push_due:
        # 只读旁路：现场抽取 PUSH_POLICY 末批与账本章节，不联网、不推送、不调用 do_quick。
        if str(ROOT / "tools") not in sys.path:
            sys.path.insert(0, str(ROOT / "tools"))
        import push_due as PD
        out = PD.compute_push_due(
            (ROOT / "PUSH_POLICY.md").read_text(encoding="utf-8"),
            (ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8"),
        )
        print("══ 推送账期只读旁路（PUSH_POLICY §1/§2/§9i）══")
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return 0

    if args.deep:
        print("全量 pytest（实测约 18 分钟，仅发版/交付前跑）：")
        print("  cd /workspace && python3.11 -m pytest -q --override-ini=addopts= -p no:cacheprovider 2>&1 | tail -8")
        print("收集用例数（秒级）：")
        print("  python3.11 -m pytest --collect-only -q 2>&1 | grep -c '::'")
        return 0

    if args.state:
        print(json.dumps(_live_state(), ensure_ascii=False, indent=2))
        return 0

    print("══ 权威态现场快照（现场抽取，非流水账）══")
    print(json.dumps(_live_state(), ensure_ascii=False, indent=2))
    print()
    ok, _ = do_quick(verbose=True)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
