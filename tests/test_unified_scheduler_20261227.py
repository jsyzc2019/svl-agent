#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""§4S820 守卫：三者（看门狗 / 夜间自进化 / 夜间巩固）统一为一条定时任务的纪律。"""
import datetime
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NIGHT_TZ = datetime.timezone(datetime.timedelta(hours=8))


def _bj(text):
    return datetime.datetime.fromisoformat(text).astimezone(NIGHT_TZ)


def test_01_single_registry_three_roles():
    from tools import unified_scheduler as US
    # §4S823 新增 self_heal（看门狗自愈职责内化）→ 角色数 3→4
    # §4S855 补记五（prereg fbc1c196 工具链充分性根治，判据同步非放宽）：
    # 新增 memory_cycle（记忆蒸馏/样本库欠账可视，永久项目 §9 零调度驱动根治）
    # 与 push_watch（推送账期告警），角色数 4→6；原有四角色判据逐字保留。
    # §4S859（用户裁定 2026-12-30「仅保留删仓否决权，其余自主执行」）：
    # 新增 proposal_adjudicate（提案自主裁定）与 push_execute（账期到期自主推送），
    # 角色数 6→8；原有六角色判据逐字保留。
    # §4S893（§17/§18 改进计划机制化后续）：新增 credential_probe（凭据可用性
    # 探针）、order_dispatch（工单白名单派发）、change_eval（变更级评测），
    # 角色数 8→11；原有八角色判据逐字保留。
    assert set(US.ROLES) == {"watchdog", "self_heal", "self_evolution",
                             "consolidation", "memory_cycle", "push_watch",
                             "proposal_adjudicate", "push_execute",
                             "credential_probe", "order_dispatch", "change_eval"}
    assert US.ROLE_ORDER == ("watchdog", "self_heal", "self_evolution",
                             "consolidation", "memory_cycle", "credential_probe",
                             "push_watch", "proposal_adjudicate", "push_execute",
                             "order_dispatch", "change_eval")
    assert US.ROLES["watchdog"]["command"][1:] == ["tools/status.py", "--quick"]
    assert US.ROLES["self_evolution"]["command"][1:] == ["tools/heartbeat_evolution.py", "--run"]
    assert US.ROLES["consolidation"]["command"][1:] == ["tools/nightly_consolidation.py", "--persist"]
    assert US.ROLES["memory_cycle"]["side_effect"] == "readonly_report"
    assert US.ROLES["push_watch"]["side_effect"] == "readonly"
    assert US.ROLES["watchdog"]["side_effect"] == "readonly"
    assert US.ROLES["proposal_adjudicate"]["command"][1:] == ["tools/autonomous_ops.py", "adjudicate"]
    assert US.ROLES["proposal_adjudicate"]["side_effect"] == "append_decisions_ledger"
    assert US.ROLES["push_execute"]["command"][1:] == ["tools/autonomous_ops.py", "push"]
    assert US.ROLES["push_execute"]["side_effect"] == "conditional_push_via_double_gate"


def test_02_period_keys_and_due_rules():
    from tools import unified_scheduler as US
    # 看门狗：3 小时桶（08:xx → 桶 T2；09:xx → 桶 T3）
    assert US.period_key("watchdog", _bj("2026-12-27T08:10:00")) == "2026-12-27T2"
    assert US.period_key("watchdog", _bj("2026-12-27T09:10:00")) == "2026-12-27T3"
    # 自进化：夜归属日（22:00-05:59 同属一夜；06:00 起归当日）
    assert US.period_key("self_evolution", _bj("2026-12-27T23:00:00")) == "2026-12-28"
    assert US.period_key("self_evolution", _bj("2026-12-28T02:00:00")) == "2026-12-28"
    assert US.period_key("self_evolution", _bj("2026-12-28T09:00:00")) == "2026-12-28"
    # 巩固：每日一个键
    assert US.period_key("consolidation", _bj("2026-12-27T03:00:00")) == "2026-12-27"
    # 到期规则：窗口外不跑自进化；03:00 前不跑巩固
    assert US.due("self_evolution", _bj("2026-12-27T12:00:00"))[0] is False
    assert US.due("self_evolution", _bj("2026-12-27T23:00:00"))[0] is True
    assert US.due("consolidation", _bj("2026-12-27T02:59:00"))[0] is False
    assert US.due("consolidation", _bj("2026-12-27T03:01:00"))[0] is True


def test_03_idempotency_same_period_not_rerun():
    from tools import unified_scheduler as US
    import tempfile
    with tempfile.TemporaryDirectory() as td:
        ledger = Path(td) / "u.jsonl"
        rows = [{"role": "watchdog", "period_key": "2026-12-27T3", "status": "OK"}]
        ledger.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
        done = US.executed_keys(rows)
        assert ("watchdog", "2026-12-27T3") in done
        assert ("watchdog", "2026-12-27T2") not in done


def test_04_state_ledger_is_excluded_from_manifest():
    from tools import sync_via_api as S
    assert S.LEDGER_RE.match("life_kernel/data/unified_scheduler_log.jsonl")
    assert S.LEDGER_RE.match("life_kernel/data/consolidation_log.jsonl")
    assert not S.LEDGER_RE.match("tools/unified_scheduler.py")


def test_05_state_rows_carry_six_fields():
    from tools import unified_scheduler as US
    p = ROOT / US.STATE_REL
    if not p.is_file():
        return
    for line in p.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        r = json.loads(line)
        for k, v in US.EXPECTED_SIX.items():
            assert r.get(k) == v, "统一调度台账六字段失配: " + k


def test_06_compat_shim_delegates_to_unified():
    src = (ROOT / "tools/self_evolution_scheduler.py").read_text(encoding="utf-8")
    assert "unified_scheduler" in src
    assert "已并入统一调度器" in src
    # 兼容层不得自行实现调度决策（不得出现窗口/配额判定常量）
    for forbidden in ("DAILY_QUOTA", "NIGHT_START_HOUR", "ACTION_KIND", "22", ):
        if forbidden in ("22",):
            continue
        assert forbidden not in src, "兼容层不得自行调度: " + forbidden


def test_07_unified_scheduler_does_not_touch_governance_constants():
    src = (ROOT / "tools/unified_scheduler.py").read_text(encoding="utf-8")
    for forbidden in ("DAILY_QUOTA =", "NIGHT_START_HOUR =", "ACTION_KIND =", "ALLOWLIST ="):
        assert forbidden not in src, "统一调度器不得改写窗口/配额/动作枚举: " + forbidden
    # 只允许编排既有入口
    for allowed in ("tools/status.py", "tools/heartbeat_evolution.py",
                    "tools/nightly_consolidation.py"):
        assert allowed in src


def test_08_installer_points_to_single_unified_entry():
    src = (ROOT / "tools/install_heartbeat_timer.sh").read_text(encoding="utf-8")
    assert "tools/unified_scheduler.py --once" in src
    assert src.count('entry="*/$INTERVAL_MIN') == 1, "只允许一条定时条目"
    assert "tools/heartbeat_evolution.py --run >>" not in src, "不得再单独安装自进化条目"


def test_09_cloud_workflow_uses_unified_entry():
    wf = (ROOT / ".github/workflows/circadian_beat.yml").read_text(encoding="utf-8")
    assert "tools/unified_scheduler.py --role self_evolution" in wf
    assert "tools/heartbeat_evolution.py --run" not in wf, "云端夜间步骤须走统一入口"


def test_10_dry_run_executes_nothing():
    r = subprocess.run(["python3.11", "tools/unified_scheduler.py", "--once", "--dry-run"],
                       cwd=str(ROOT), capture_output=True, text=True, timeout=180)
    assert r.returncode == 0
    d = json.loads(r.stdout)
    for role, v in d["roles"].items():
        assert v["status"] in ("DRY_RUN", "SKIPPED", "ALREADY_DONE"), role + " 干跑不应真执行"
