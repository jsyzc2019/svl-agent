#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S837 每周制约普查：只读扫描持续自进化及自动化机制的全部已登记制约。

用途（用户 2026-12-28 裁定「每周做一次」）：
  - 固定目录 `audit_constraint_weekly_20261228/` 作为唯一顶层审计目录，
    每周只追加 `weekly_YYYY-Www.json`，不再每周新增顶层 audit_* 破坏精确计数断言；
  - 扫描治理层、自动化工具、真实台账、看板、凭据白名单与（可选）云端只读姿态，
    输出分类制约清单（A 技术性可根治 / B 红线护栏 / C 真实输入缺失 / D 平台或用户裁定）；
  - 不翻 verdict、不自动采纳、不伪造事件、不改冻结面、不放宽任何判据。

默认零网络、零凭据读取、零写盘；仅 `--cloud` 时经指纹白名单只读回源云端姿态；
仅 `--out` 时在允许的审计目录内写当周 JSON。
"""
from __future__ import annotations

import argparse
import datetime
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCHEMA = "constraint-weekly-audit/v1"
AUDIT_REL = "audit_constraint_weekly_20261228"
SIX = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}
CATEGORIES = {
    "A_TECHNICAL": "AGENTS.md §7 覆盖的技术性约束，须一手取证→根因→机制修正→可重复验证",
    "B_REDLINE": "§1 不可破红线与 OPERATING_AUTHORITY.md §3 护栏，不可解除",
    "C_REAL_INPUT_MISSING": "无真实结构化作业源，fail-closed 保持 NO_LIVE_INPUT，不得放宽判据",
    "D_PLATFORM_OR_USER": "需平台侧 API/面板或用户终局裁定，本仓不自行越权",
}


def _iso_week(now=None) -> str:
    d = now or datetime.datetime.now(datetime.timezone.utc)
    y, w, _ = d.isocalendar()
    return "%04d-W%02d" % (y, w)


def _read_json(rel: str) -> dict | None:
    p = ROOT / rel
    if not p.is_file():
        return None
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None


def _last_jsonl(rel: str) -> dict | None:
    p = ROOT / rel
    if not p.is_file():
        return None
    try:
        rows = [json.loads(line) for line in p.read_text(encoding="utf-8").splitlines() if line.strip()]
        return rows[-1] if rows else None
    except (OSError, json.JSONDecodeError):
        return None


def _constraint(cid, category, title, evidence, root_cause, fix_status, authority):
    assert category in CATEGORIES
    return {
        "id": cid, "category": category, "title": title,
        "evidence": evidence, "root_cause": root_cause,
        "fix_status": fix_status, "authority": authority,
    }


def _shift_left_summary() -> dict:
    """只读统计 shift-left 记录（缺失文件如实 0，不伪造）。"""
    rel = "life_kernel/data/shift_left_log.jsonl"
    p = ROOT / rel
    if not p.is_file():
        return {"ledger": rel, "present": False, "records": 0,
                "accepted": 0, "rejected": 0}
    rows = []
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            rows.append({"status": "UNPARSEABLE"})
    return {
        "ledger": rel,
        "present": True,
        "records": len(rows),
        "accepted": sum(1 for r in rows if r.get("status") == "ACCEPTED"),
        "rejected": sum(1 for r in rows if r.get("status") == "REJECTED"),
        "unparseable": sum(1 for r in rows if r.get("status") == "UNPARSEABLE"),
    }


def collect(*, week: str | None = None, cloud: bool = False) -> dict:
    """只读采集当周制约清单；不修改任何状态。"""
    from tools import status as ST
    from tools import unified_scheduler as US
    from tools import agent_handover_board as AHB
    from tools import local_credential_check as LCC
    from tools import heartbeat_self_heal as H

    wk = week or _iso_week()
    quick_ok, quick_detail = ST.do_quick(verbose=False)
    sched = US.status_view()
    board = AHB.build_board()
    cred = LCC.check()
    posture = _read_json("audit_rsi_roadmap_20261228/posture_receipt.json")
    consol = _last_jsonl("life_kernel/data/consolidation_log.jsonl")
    shift_left = _shift_left_summary()
    cloud_state = None
    if cloud:
        from tools import cloud_posture as CP
        cloud_state = CP.collect(allow_authorized_cloud=True)

    rows = board["rows"]
    no_live = [r["tip"] for r in rows if r["outcome"] == "NO_LIVE_INPUT"]
    gaps = [r["tip"] for r in rows if r["outcome"] == "GAP"]
    constraints = [
        _constraint(
            "C-01", "A_TECHNICAL", "workflow 权限凭据最小权限分用",
            ["新凭据 SHA12=7df3b449f117, scope=repo, workflow, write:packages, mode=600",
             "旧自愈 dispatch 绑定 write PAT（无 workflow scope）"],
            "dispatch 能力被绑定到写 PAT；缺少 workflow 专用凭据登记与职责分离",
            "FIXED", "用户 2026-12-28 授权凭据 5 用于云端；仅内存 header 与指纹白名单"),
        _constraint(
            "C-02", "A_TECHNICAL", "云端统一调度器幂等台账未提交到 main",
            ["circadian_beat.yml 提交白名单原为 6 本台账，不含 unified_scheduler_log.jsonl",
             "远端 main 读回 unified_scheduler_log.jsonl=FILE_ABSENT"],
            "workflow 提交白名单滞后于统一调度器角色注册表，云端执行状态被 stash 丢弃",
            "FIXED", "能力层白名单增补 1 行，不动判据/冻结面；待云端下一拍生效"),
        _constraint(
            "C-03", "A_TECHNICAL", "本地/云端状态割裂与心跳停滞假报",
            ["本地 base_beat_log 末条 2026-11-30T16:08:58Z",
             "远端 main 末条 2026-12-28T10:59:37Z（stall 0.77h）",
             "本地 unified_scheduler_log 末条 2026-12-27T04:53:32Z"],
            "平台自动化在独立沙箱运行、本地工作区不 pull；单一本地台账无法代表云端真相",
            "FIXED", "新增 tools/cloud_posture.py 只读回源（默认拒绝）；不并入 QUICK all_ok"),
        _constraint(
            "C-04", "A_TECHNICAL", "自愈 nonce 核验读本地未同步台账造成假阴性",
            ["H.self_heal_once 原用 read_stall() 本地末条对拍 dispatch nonce"],
            "云端 runner 写回远端 main 而本地未 pull，判据数据源选错（非判据失真）",
            "FIXED", "改以远端 main 末条为权威，本地读数另记 base_beat_nonce_matches_local"),
        _constraint(
            "C-05", "B_REDLINE", "冻结五件套字节锁与判定三值六字段",
            ["%s" % quick_detail.get("frozen", "见 status --quick"),
             "verdict=GAP_INCONCLUSIVE / l3=false / absolute=false"],
            "防自封、防失控与不可验证的质量安全护栏，不是阻碍能力提升的技术限制",
            "GUARDED", "AGENTS.md §1 / OPERATING_AUTHORITY.md §3 不可解除，终裁权在用户"),
        _constraint(
            "C-06", "B_REDLINE", "内核层不联网 / 推送双闸门 / 凭据仅内存不出域白名单",
            ["全权限 PAT d8c6f7b78594 仅本地内存校验不出域",
             "未登记候选 205e48fe414e 不猜不试"],
            "安全护栏；自愈与推送仅经已登记指纹白名单在能力层执行",
            "GUARDED", "不可自主解除；须等价替代机制并经用户终局裁定"),
        _constraint(
            "C-07", "C_REAL_INPUT_MISSING", "12 项大任务交接看板 7 项无真实输入",
            ["missing_input_tips=%s" % no_live, "gap_tips=%s" % gaps,
             "event_count=%s" % board.get("event_count")],
            "缺结构化作业源（批次缺陷/结果合同/澄清偏离/隔离证伪/策略/并行会话/维护合同结果），非判据 bug",
            "OPEN_REAL_INPUT", "fail-closed 保持 NO_LIVE_INPUT；放宽判据即伪造，禁止"),
        _constraint(
            "C-08", "C_REAL_INPUT_MISSING", "RSI Roadmap 四门无真实对照与独立锚",
            ["gates_status=%s" % (posture or {}).get("gates", {}).get("two_axis_change_classifier", {}).get("status"),
             "improver_layer_evidenced=0 / independent_anchor_pass=0 / experience_promotions=0"],
            "无共同起点+固定预算 k+冻结评估器的双臂台账与真实经验入库候选流",
            "OPEN_REAL_INPUT", "不编造对照；等待真实事件经 collector 落账"),
        _constraint(
            "C-09", "C_REAL_INPUT_MISSING", "巩固轨道探针大量休眠",
            ["n_dormant=%s / scanned_modules=%s / n_real_run=%s" % (
                consol.get("n_dormant"), consol.get("scanned_modules"), consol.get("n_real_run"))
             if consol else "no consolidation ledger"],
            "每夜真跑名额上限 12 且多数探针无 CLEAN_GREEN 契约，长期轮不到真跑",
            "OPEN_REAL_INPUT", "不增加名额、不改分级判据；按周报暴露休眠积压"),
        _constraint(
            "C-10", "A_TECHNICAL", "精确计数断言与新增审计目录耦合",
            ["audit_all total 170→171 需同步 RDB-35/E1-36",
             "每周新建顶层 audit_* 会反复触发 10 例精确断言失配"],
            "精确计数守卫生效，但审计目录布局未为周期性普查预留固定容器",
            "FIXED", "固定唯一顶层目录 audit_constraint_weekly_20261228/，每周仅追加周报"),
        _constraint(
            "C-11", "D_PLATFORM_OR_USER", "平台侧常驻触发与旧任务停用后的真实执行验证",
            ["平台自动化 21912795 ACTIVE（每小时整点）；旧两条 PAUSED",
             "本地状态滞后：%s" % sched.get("last_state_ts")],
            "本仓无平台任务执行日志 API；本沙箱无常驻进程",
            "OPEN_PLATFORM", "需平台侧观察或云端白名单生效后回源核验；不伪造执行"),
        _constraint(
            "C-12", "D_PLATFORM_OR_USER", "未裁定治理项（终裁权在用户）",
            ["WORK_ITEMS.md: 212 条历史提案采纳/淘汰、E1 阈值 X/Y、真实跨夜 meta-level gain 隔离消融"],
            "涉及判定边界与治理层变更，Agent 不得自行裁定",
            "OPEN_USER_RULING", "保留积累再判；终裁权始终在用户"),
        _constraint(
            "C-13", "A_TECHNICAL", "推送 .github/workflows/* 缺 workflow scope 致建树 404",
            ["实测 write PAT（repo, write:packages）POST /git/trees 对 .github/workflows/circadian_beat.yml 返回 404",
             "workflow PAT（repo, workflow, write:packages）单条目建树对照 201"],
            "GitHub API 修改 workflow 文件须 workflow scope；推送凭据选择未按路径分用",
            "FIXED", "tools/push_incremental.py 按路径最小权限切换 workflow PAT，指纹白名单不变"),
    ]
    if cloud_state and cloud_state.get("status") == "OK":
        diagnosis = cloud_state.get("diagnosis") or []
        if any("cloud_unified_scheduler_ledger_absent" in d for d in diagnosis):
            constraints.append(_constraint(
                "C-02-EVIDENCE", "A_TECHNICAL", "云端白名单生效前状态",
                diagnosis, "下周云端下一拍后才会在 main 出现 unified_scheduler_log.jsonl",
                "PENDING_CLOUD_BEAT", "只读观测，不自行 dispatch 无停滞的云端心跳"))

    return {
        "schema": SCHEMA,
        "week": wk,
        "generated_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "quick_green": bool(quick_ok),
        "manifest_note": "digest 以现场 status --quick 输出为准，避免周报自指漂移",
        "scheduler": {
            "overdue_not_executed": sched.get("overdue_not_executed"),
            "last_state_ts": sched.get("last_state_ts"),
        },
        "cloud_posture": cloud_state,
        "board": board["summary"],
        "credentials": {
            "all_registered_ok": cred["all_registered_ok"],
            "registered_roles": [c["role"] for c in cred["checked"]],
            "unregistered_candidate_count": len(cred["unregistered_candidates"]),
        },
        "consolidation": {
            "n_dormant": consol.get("n_dormant") if consol else None,
            "scanned_modules": consol.get("scanned_modules") if consol else None,
            "n_real_run": consol.get("n_real_run") if consol else None,
        },
        "shift_left": shift_left,
        "categories": CATEGORIES,
        "constraints": constraints,
        "coverage": {
            "scanned": [
                "tools/status.py::do_quick (冻结面/三值/manifest/看板不变式)",
                "tools/unified_scheduler.py::status_view",
                "tools/agent_handover_board.py::build_board",
                "tools/local_credential_check.py::check",
                "audit_rsi_roadmap_20261228/posture_receipt.json",
                "life_kernel/data/consolidation_log.jsonl 末行",
                "life_kernel/data/shift_left_log.jsonl（缺陷→最早检查→红绿见证记录）",
                "tools/cloud_posture.py (仅 --cloud 且授权时)",
            ],
            "not_covered": [
                "平台侧任务运行日志（无平台 API 授权）",
                "云端 workflow 内部步骤日志（仅回源 main 末条）",
                "未登记凭据内容（不猜不试）",
                "冻结审计目录全量历史（本工具只读权威末态与现场守卫）",
            ],
        },
        "auto_adopt_allowed": False,
        "auto_accepted": False,
        "verdict": "GAP_INCONCLUSIVE",
        **SIX,
    }


def _assert_out_path(out: Path) -> Path:
    rp = out.resolve()
    allowed = (ROOT / AUDIT_REL).resolve()
    try:
        rp.relative_to(allowed)
    except ValueError:
        raise ValueError("refuse to write weekly report outside %s" % AUDIT_REL)
    return rp


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="每周制约普查（默认零网络零写盘）")
    ap.add_argument("--week", default=None, help="ISO 周键 YYYY-Www（默认当前周）")
    ap.add_argument("--cloud", action="store_true",
                    help="经指纹白名单只读回源云端姿态（默认拒绝）")
    ap.add_argument("--out", default=None, help="写当周 JSON（仅允许审计目录内路径）")
    args = ap.parse_args(argv)
    report = collect(week=args.week, cloud=args.cloud)
    if args.out:
        p = _assert_out_path(Path(args.out))
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print("WROTE %s constraints=%d quick_green=%s" % (p.relative_to(ROOT),
                                                            len(report["constraints"]),
                                                            report["quick_green"]))
    else:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["quick_green"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
