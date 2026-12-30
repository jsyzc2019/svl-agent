# -*- coding: utf-8 -*-
"""§4S809 心跳实质动作 + 推送账期守卫测试（离线可证伪，不依赖网络）。"""
from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT / "tools") not in sys.path:
    sys.path.insert(0, str(ROOT / "tools"))

import heartbeat_evolution as HE
import push_due as PD

SIX = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
       "enters_verdict", "never_self_declare_L5")


def _six_ok(d: dict) -> bool:
    return all(d.get(k) is v for k, v in {
        "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
        "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
    }.items())


def _rec(night: str, kind: str, status: str = "SUCCESS", source: str = "SCHEDULED",
         quota: bool = True) -> dict:
    return {"night_key": night, "action_kind": kind, "status": status,
            "trigger_source": source, "quota_consumed": quota}


# ---------- 夜间窗口与幂等配额 ----------

def test_01_night_window_and_night_key():
    # 北京 22:00 = UTC 14:00，归属次日（夜间不跨 00:00 割裂）
    s = HE.night_slot("2026-12-26T14:00:00Z")
    assert s["in_night"] is True and s["beijing_hour"] == 22
    assert s["night_key"] == "2026-12-27"
    # 北京 05:59 = UTC 21:59 前一日，仍归属当日
    s2 = HE.night_slot("2026-12-25T21:59:00Z")
    assert s2["in_night"] is True and s2["night_key"] == "2026-12-26"
    # 北京 06:00 = UTC 22:00 前一日，白天不执行
    s3 = HE.night_slot("2026-12-25T22:00:00Z")
    assert s3["in_night"] is False and s3["beijing_hour"] == 6
    assert s3["daily_quota"] == 2 and s["window"] == "22:00-06:00 Asia/Shanghai"


def test_02_quota_one_safari_one_criterion_then_full():
    sel0 = HE.select_action([], "2026-12-27")
    assert sel0["action_kind"] == HE.SAFARI and sel0["remaining"] == 2
    sel1 = HE.select_action([_rec("2026-12-27", HE.SAFARI)], "2026-12-27")
    assert sel1["action_kind"] == HE.CRITERION_IMPROVE and sel1["remaining"] == 1
    sel2 = HE.select_action([_rec("2026-12-27", HE.SAFARI),
                             _rec("2026-12-27", HE.CRITERION_IMPROVE)], "2026-12-27")
    assert sel2["action_kind"] is None and sel2["remaining"] == 0
    # 不同夜互不干扰
    assert HE.select_action([_rec("2026-12-27", HE.SAFARI)], "2026-12-28")["action_kind"] == HE.SAFARI


def test_03_failed_or_manual_does_not_consume_quota():
    rows = [_rec("2026-12-27", HE.SAFARI, status="FAILED"),
            _rec("2026-12-27", HE.CRITERION_IMPROVE, source="MANUAL", quota=False),
            _rec("2026-12-27", HE.SAFARI, status="SUCCESS", quota=False)]
    sel = HE.select_action(rows, "2026-12-27")
    assert sel["consumed"] == 0 and sel["remaining"] == 2
    assert sel["action_kind"] == HE.SAFARI


def test_04_daytime_skips_and_force_marks_manual(tmp_path):
    ledger = str(tmp_path / "hb.jsonl")
    out = HE.run_beat_evolution("2026-12-26T02:00:00Z", ledger_path=ledger)
    assert out["status"] == "SKIP_NOT_NIGHT" and out["quota_consumed"] is False
    assert _six_ok(out) and not (tmp_path / "hb.jsonl").exists()
    out2 = HE.run_beat_evolution("2026-12-26T02:00:00Z", ledger_path=ledger,
                                 force=True, action_override=HE.CRITERION_IMPROVE)
    assert out2["status"] == "SUCCESS" and out2["trigger_source"] == "MANUAL"
    assert out2["quota_consumed"] is False and _six_ok(out2)
    assert len(HE.read_ledger(ledger)) == 1


# ---------- allowlist 硬约束与 Safari 离线回放 ----------

def test_05_allowlist_hard_boundary():
    assert HE.check_safari_url(HE.SAFARI_URL)["ef_code"] == "EGRESS.FETCH_OK"
    for bad in ("https://evil.example/x", "https://export.arxiv.org.evil.example/x",
                "http://user@export.arxiv.org/x"):
        assert HE.check_safari_url(bad)["ef_code"] == "EGRESS.HOST_DENIED"
    assert HE.check_safari_url("file:///etc/passwd")["ef_code"] == "EGRESS.INVALID_INPUT"


ATOM = (b'<?xml version="1.0" encoding="UTF-8"?>'
        b'<feed xmlns="http://www.w3.org/2005/Atom"><entry>'
        b'<id>http://arxiv.org/abs/2612.99999v1</id>'
        b'<title>Offline Verbatim Anchor Fixture</title>'
        b'<published>2026-12-26T00:00:00Z</published>'
        b'<summary>A deterministic offline fixture, not external evidence.</summary>'
        b'</entry></feed>')


class _Resp:
    status = 200

    def read(self):
        return ATOM

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def test_06_safari_offline_replay_sha_anchor_and_prereg(monkeypatch):
    monkeypatch.setattr(HE.urllib.request, "urlopen", lambda *a, **kw: _Resp())
    ev = HE.safari_once("2026-12-26T15:30:00Z", "2026-12-27")
    assert ev["status"] == "SUCCESS"
    assert ev["source_sha256"] == hashlib.sha256(ATOM).hexdigest()
    assert len(ev["prereg_sha256"]) == 64 and ev["verbatim_anchors_ok"] is True
    assert ev["picked_entry"]["id"] == "http://arxiv.org/abs/2612.99999v1"
    assert ev["borrowed_candidate"]["kind"] == "ONE_HAND_ARXIV_SIGNAL"
    assert _six_ok(ev) and ev["verdict"] == "GAP_INCONCLUSIVE"


def test_07_safari_anchor_miss_and_fetch_failure(monkeypatch):
    class _BadAnchor(_Resp):
        def read(self):
            return b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>other</id></entry></feed>'
    monkeypatch.setattr(HE.urllib.request, "urlopen", lambda *a, **kw: _BadAnchor())
    assert HE.safari_once("2026-12-26T15:30:00Z", "2026-12-27")["error"] == "NO_VERBATIM_ANCHOR"

    def _boom(*a, **kw):
        raise TimeoutError("offline")
    monkeypatch.setattr(HE.urllib.request, "urlopen", _boom)
    assert HE.safari_once("2026-12-26T15:30:00Z", "2026-12-27")["error"] == "FETCH_FAILED:TimeoutError"


# ---------- 判据体检与加严自咬 ----------

def test_08_criterion_improve_live_scan_and_g2_replay():
    ev = HE.criterion_improve_once("2026-12-26T16:30:00Z", "2026-12-27")
    assert ev["status"] == "SUCCESS" and _six_ok(ev)
    assert ev["contract_scan"]["scanned_candidates"] >= 300
    assert ev["g2_replay"]["all_passed"] is True and ev["g2_replay"]["n"] == 5
    assert all(ev["self_bite"].values())
    assert ev["auto_modified_production_criteria"] is False
    assert isinstance(ev["improvement_proposals"], list) and ev["improvement_proposals"]


def test_09_counterexample_replay_generic_not_hardcoded():
    from svagent.sleep_consolidation_gate import check_g2, SCG
    assert check_g2({"replay_outcome": "NO_CLEAN_FIELD", "real_run": True,
                     "has_flag_field": True, "has_elapsed_field": True,
                     "side_effect": "ZERO", "hard_timeout_guarded": True,
                     "scored_contract_present": True})["code"] == SCG.G2_CONFLATE


# ---------- workflow 接入与内核边界 ----------

def test_10_workflow_wires_substantive_step_and_six_ledgers():
    wf = (ROOT / ".github/workflows/circadian_beat.yml").read_text(encoding="utf-8")
    assert "Nightly substantive evolution (1-2 actions/night)" in wf
    # §4S820 统一调度：云端夜间实质步骤改走统一入口（幂等键=(角色,周期键)，窗口/配额仍由
    # heartbeat_evolution.py 自身判定，本仓不改任何一项）
    assert "python3.11 tools/unified_scheduler.py --role self_evolution" in wf
    assert wf.count("heartbeat_evolution_log.jsonl") >= 3  # step注释 + commit + salvage
    assert "from life_kernel.kernel" not in (ROOT / "tools/heartbeat_evolution.py").read_text(encoding="utf-8")
    assert "import kernel" not in (ROOT / "tools/heartbeat_evolution.py").read_text(encoding="utf-8")
    # 工具只 import 内核 allowlist 常量/纯检查函数，不调判定/决策/日历/摄食
    src = (ROOT / "tools/heartbeat_evolution.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    calls = [n.func.attr for n in ast.walk(tree) if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)]
    assert not any(c in ("base_beat", "circadian_live", "execute_takeover", "recovery_selfcheck") for c in calls)


# ---------- 推送账期守卫 ----------

def test_11_push_due_live_arrears_and_pushed_closure():
    # 改前一手取证锁定 B45 后 38 批超期事实（不随后续推送漂移）
    ev = json.loads((ROOT / "audit_heartbeat_evolution_push_20261226"
                     / "first_hand_evidence.json").read_text(encoding="utf-8"))
    ar = ev["push_policy_arrears"]
    assert ar["last_push_batch"] == "B45" and ar["last_ledger_section_in_B45"] == 770
    assert ar["pending_batch_count"] == 38 and ar["overdue"] is True
    # 现场一致性：账期三态严格由末批覆盖章号与当前章号决定（推送后自动转 NOT_DUE）
    policy = (ROOT / "PUSH_POLICY.md").read_text(encoding="utf-8")
    handoff = (ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8")
    out = PD.compute_push_due(policy, handoff)
    n = out["pending_batch_count"]
    # §4S855 补记十三（与 PCC 动态口径同族结构债根治）：旧版硬编码 23 批欠账随 B62 推送腐坏；
    # 改为独立口径动态对拍——不复用 PD.compute_push_due 解析路径，不放水：
    # 独立解析末批补记覆盖章号 + 账本去重章节集合，断言 n = 去重后未推送节号数。
    batch_starts = list(re.finditer(r"\*\*B(\d+)\s+推送结果补记", policy))
    assert batch_starts
    independent_pushed = None
    for m in reversed(batch_starts):
        seg = policy[m.start():]
        nxt = re.search(r"\n(?=>\s*\*\*B\d+\s+推送结果补记|\|\s*B\d+\s*\||## )", seg)
        if nxt:
            seg = seg[:nxt.start()]
        if not re.search(r"commit `[0-9a-f]{12}`", seg):
            continue
        ranges = re.findall(r"§4S(\d+)\s*[–\-—]\s*§4S(\d+)", seg)
        independent_pushed = max(int(hi) for _, hi in ranges) if ranges else None
        break
    sections = sorted({int(x) for x in re.findall(r"<!--\s*§4S(\d+)", handoff)})
    independent_pending = [s for s in sections if s > independent_pushed]
    assert out["last_section_pushed"] == independent_pushed
    assert out["current_section"] == max(sections)
    assert n == len(out["pending_sections"]) == len(independent_pending)
    assert out["pending_sections"] == independent_pending
    assert out["status"] == ("PUSH_OVERDUE" if n > out["max_batches"]
                             else "PUSH_DUE" if n >= out["due_batches"] else "PUSH_NOT_DUE")
    assert out["should_push"] is (n >= out["due_batches"]) and _six_ok(out)


def test_12_push_due_state_machine_synthetic():
    def policy(batch, pushed, commit):
        return (f"> **B{batch} 推送结果补记**：commit `{commit}`"
                f"（账本 §4S700–§4S{pushed}）\n")

    def handoff(*secs):
        return "".join(f"<!-- §4S{s} -->\n" for s in secs)

    p = policy(45, 770, "322ddd5f4556")
    assert PD.compute_push_due(p, handoff(769, 770))["status"] == "PUSH_NOT_DUE"
    assert PD.compute_push_due(p, handoff(769, 770, 771))["status"] == "PUSH_NOT_DUE"
    assert PD.compute_push_due(p, handoff(769, 770, 771, 772))["status"] == "PUSH_DUE"
    assert PD.compute_push_due(p, handoff(769, 770, 771, 772, 773, 774))["status"] == "PUSH_OVERDUE"
    # 治理元数据章节不应污染末批覆盖章号
    assert PD.compute_push_due(p + "\n## 9. 治理规则元数据（§4S790 NK-2）\n",
                               handoff(769, 770, 771, 772))["last_section_pushed"] == 770
    # 新增"待推"批次（无 commit）不得冒充已推末批，账期仍按上一笔已推 B45 计算
    pending_row = "\n| B46 | 待推批次（§4S771–§4S809） | 待推 |\n"
    d = PD.compute_push_due(p + pending_row, handoff(769, 770, 771, 772))
    assert d["last_batch"] == "B45" and d["last_section_pushed"] == 770
    assert d["pending_batch_count"] == 2 and d["status"] == "PUSH_DUE"


def test_13_status_push_due_is_readonly_bypass():
    src = (ROOT / "tools/status.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    fn = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
    branches = [n for n in ast.walk(fn) if isinstance(n, ast.If)]
    hit = [b for b in branches if "push_due" in ast.dump(b.test)]
    assert len(hit) == 1
    calls = [n.func.id for n in ast.walk(hit[0]) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
    assert "do_quick" not in calls
