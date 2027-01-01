#!/usr/bin/env python3
"""自进化循环执行器（能力层效率基础设施，§4S801）。

背景：本仓每轮能力层增量（新增 audit_* 目录）机械触发 audit_all 计数 +1，
进而要求「RDB 精确同步 + E1 L3 冻结集 rebaseline + 全量 pytest + manifest 重建」。
过去这套同构配套靠会话内逐轮手工重做，产生多轮试错与重复决策。

本执行器只加速**机械动作**，绝不放宽任何判据：
  - probe        只读现场画像（不变项 + 累积开销 + 守卫耗时 + 现场三值六字段）
  - plan         只读生成精确同步计划（含预测 SHA，不写盘）
  - sync         守卫下精确同步 + RDB/E1 prereg + 备份 + E1 双侧与 verify（需 --plan）
  - accept       只读验收（quick / manifest / 旁车全景 / 三值六字段 / 快照一致性 / pytest 精确统计）
  - count-pytest 只读把 -qq 进度行精确统计为 passed/skipped/F/E… 并捕获 fatal 标记
  - verify-audit 只读核验审计目录锚点/旁车/分析前锁（不声称判定）
  - init-audit    确定性生成分析前锁（锚点/基线/prereg + 旁车），不覆盖历史
  - ledger-append 章节号严格递增 + 冻结前 2400 行守卫下的纯追加账本
  - finalize      一键收尾（快照/文档统计→manifest→全量 pytest→count-pytest→accept）
  - doctor        只读全景体检（含历史未受管目录旁车缺口如实报告）
  - metrics       只读运能度量并可落盘留痕（旁车单调不倒退）
  - attest-historical 只读主产物、确定性补录缺失旁车并按 §4S806 裁定对齐唯一白名单冲突旁车

硬守卫（任一不满足即非零退出，不放宽、不改判据）：
  1. status.py --quick GREEN（冻结五件套 + 判定三值 + manifest 全等）
  2. audit_all 四元组、gap_schema、decision_digest 逐项精确相等
  3. 精确同步断言 old → old+1，禁止区间/恒值/>= 与模糊替换
  4. E1 208 用例、反例 5/5、verify 35/35 case_pass、三值六字段守恒

边界：不联网、不 spawn 外部网络进程、不读凭证、不推送、不进 verdict、
不 consumed、不自封 L3/L5；内核层零改动。
"""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import os
import re
import subprocess
import sys
import time
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PLAN_SCHEMA = "evolution_cycle_plan_v1"

FROZEN_EXPECT = {
    "life_kernel/kernel.py": "b030e858",
    "life_kernel/constitution.json": "fe56291b",
    "authoritative_state.json": "5f7a2584",
    "audit_l3_gap_targeted/result.json": "0f3ccb13",
}
HANDOFF_FROZEN_LINES = 2400
HANDOFF_FROZEN_SHA = "b7a34ffd"
VERDICT_EXPECT = {"verdict": "GAP_INCONCLUSIVE", "l3_claimed": False, "absolute_claimed": False}
SIX_FIELDS_EXPECT = {
    "verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
    "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True,
}

# 精确同步目标的常量化路径与断言模板（禁止在外部注入任意路径/任意断言）
SYNC_TARGETS = {
    "tests/test_evidence_chain.py": '    assert a["total"] == {value}',
    "tests/test_h01_path_containment_20261204.py": "        147, 34, 31, 30)",
}


MIN_SIDECARS = 27  # §4S801 实测旁车基线；覆盖不足即拒，不把缺失当通过
MANAGED_REGISTRY = "audit_self_evolution_ops_20261226/managed_audit_dirs.json"
HISTORICAL_ATTEST_DIR = "audit_historical_sidecar_attestation_20261226"
ATTEST_MANIFEST = HISTORICAL_ATTEST_DIR + "/sidecar_attestation_manifest.json"
# §4S806 用户终局裁定：将 §4S805 唯一冲突隔离旁车对齐主产物、取消冲突隔离与留痕清单。
# 白名单精确到单文件与双方 SHA，杜绝任何静默覆盖其他旁车。
CONFLICT_ALIGN_TARGET = "audit_safari_2612.18956_20261214/prereg.json"
CONFLICT_ALIGN_OLD_SIDECAR_SHA = "0244c17041eb2d3eb9f1eeecfc9c9805a41eea7275dd9f54da05ba4325952de8"
CONFLICT_ALIGN_CURRENT_SHA = "350b963ef171dba8745a652f4281636d6c1d8dc415ce176f1fb67b73fad9070e"
CONFLICT_ALIGN_USER_RULING = "冲突隔离那 1 个也补上，别留痕"
ATTEST_BOUNDARY = "post_hoc_sidecar_attestation_not_prelock_evidence"
CORE_MANAGED_DIRS = (
    "audit_external",
    "audit_self_evolution_cycle_20261225",
    "audit_self_evolution_coverage_20261225",
)
PYTEST_FATAL_MARKERS = (
    "ERROR collecting", "INTERNALERROR", "ERROR: file or directory not found",
    "no tests ran",
)

# 整条命令精确白名单：不放宽为前缀匹配，不允许任意参数注入
ALLOWED_COMMANDS = {
    (sys.executable, "tools/status.py", "--quick"),
    (sys.executable, "tools/release_manifest.py", "build"),
    (sys.executable, "tools/release_manifest.py", "verify"),
    (sys.executable, "build_readme_stats.py", "--write"),
    (sys.executable, "audit_e1_dual_gate_shadow_20261223/e1_shadow_run.py", "--prereg"),
    (sys.executable, "audit_e1_dual_gate_shadow_20261223/verify_e1_shadow.py", "--prereg"),
    (sys.executable, "-m", "pytest", "-qq", "--override-ini=addopts=", "-p", "no:cacheprovider"),
}


class CycleGuardError(RuntimeError):
    """任一守卫失败即中止，绝不静默降级或放宽容差。"""


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def sha8_file(path: Path) -> str:
    return sha256_file(path)[:8]


def _nonempty_str(v) -> bool:
    return isinstance(v, str) and bool(v.strip())


E1_PREREG_SCRIPTS = {
    (sys.executable, "audit_e1_dual_gate_shadow_20261223/e1_shadow_run.py", "--prereg"),
    (sys.executable, "audit_e1_dual_gate_shadow_20261223/verify_e1_shadow.py", "--prereg"),
}


def _command_allowed(cmd: list[str]) -> bool:
    """整条精确白名单 + E1 --prereg 受控参数形态（不放宽为任意前缀/任意路径）。"""
    if tuple(cmd) in ALLOWED_COMMANDS:
        return True
    if len(cmd) == 4 and tuple(cmd[:3]) in E1_PREREG_SCRIPTS:
        return bool(re.fullmatch(r"audit_external/prereg_[a-z0-9_]+\.json", cmd[3]))
    return False


def run_local(cmd: list[str], *, timeout: int = 900) -> dict:
    """只执行本地白名单命令；不联网、不读凭证、不推送。"""
    if not _command_allowed(cmd):
        raise CycleGuardError(f"命令不在本地白名单内: {cmd[:6]}")
    t0 = time.perf_counter()
    p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, timeout=timeout)
    return {"cmd": cmd, "rc": p.returncode, "stdout": p.stdout, "stderr": p.stderr,
            "sec": round(time.perf_counter() - t0, 4)}


def frozen_five_check() -> dict:
    checks = {}
    for rel, expect in FROZEN_EXPECT.items():
        p = ROOT / rel
        actual = sha8_file(p) if p.exists() else "MISSING"
        checks[rel] = {"expect": expect, "actual": actual, "ok": actual == expect}
    hp = ROOT / "SESSION_HANDOFF.md"
    if hp.exists():
        with hp.open("rb") as fh:
            head = b"".join(fh.readline() for _ in range(HANDOFF_FROZEN_LINES))
        actual = hashlib.sha256(head).hexdigest()[:8]
    else:
        actual = "MISSING"
    checks["SESSION_HANDOFF.md:1-2400"] = {
        "expect": HANDOFF_FROZEN_SHA, "actual": actual, "ok": actual == HANDOFF_FROZEN_SHA}
    return {"all_ok": all(v["ok"] for v in checks.values()), "checks": checks}


def verdict_boundary_check() -> dict:
    """现场核验判定三值与治理层六字段（禁止硬编码 True 假覆盖）。"""
    res = json.loads((ROOT / "audit_l3_gap_targeted/result.json").read_text(encoding="utf-8"))
    triplet = {k: res.get(k) for k in VERDICT_EXPECT}
    agents = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
    authority = (ROOT / "OPERATING_AUTHORITY.md").read_text(encoding="utf-8")
    six_in_agents = all(re.search(rf"{k}\s*=\s*{str(v)}", agents) for k, v in SIX_FIELDS_EXPECT.items())
    six_in_authority = all(re.search(rf"{k}\s*=\s*{str(v)}", authority)
                           for k, v in (("verdict_unchanged", True),
                                        ("enters_verdict", False),
                                        ("never_self_declare_L5", True)))
    triplet_ok = triplet == VERDICT_EXPECT
    six_ok = six_in_agents and six_in_authority
    return {"triplet": triplet, "triplet_ok": triplet_ok,
            "six_fields_in_agents": six_in_agents, "six_fields_in_authority": six_in_authority,
            "six_fields_ok": six_ok, "all_ok": triplet_ok and six_ok}


def quick_green() -> dict:
    r = run_local([sys.executable, "tools/status.py", "--quick"])
    return {"ok": r["rc"] == 0 and "QUICK GREEN" in r["stdout"], "sec": r["sec"],
            "tail": r["stdout"].strip().splitlines()[-3:], "stderr": r["stderr"][-400:]}


def live_invariants() -> dict:
    """现场只读抽取全部不变项（复用 kernel 只读探针，不改 kernel 字节）。"""
    from svagent.evidence_chain import audit_all
    import life_kernel.kernel as K

    a = audit_all(ROOT)
    g = K.unresolved_gap_schema_probe()
    d = K.decision_digest()
    sec = d["sections"]
    total_decisions = sum(
        sec[k]["total"] if isinstance(sec[k], dict) and "total" in sec[k]
        else (len(sec[k].get("rows", [])) if isinstance(sec[k], dict) else sec[k])
        for k in ("gap_clusters", "weak_evidence", "inbox_messages")
    )
    return {
        "audit_all_exact": [a["total"], a["five_piece_complete"],
                            a["three_locks_intact"], a["both_ok"]],
        "gap_schema_exact": {
            "total_question_marks": g["total_question_marks"],
            "NO_TOPLEVEL_VERDICT": g["counts"]["NO_TOPLEVEL_VERDICT"],
            "misread_count": g["misread_count"],
            "misread_rate": g["misread_rate"],
        },
        "decision_digest_exact": {
            "gap_clusters": sec["gap_clusters"]["total"],
            "total_decisions": total_decisions,
        },
    }


def assert_invariants_equal(actual: dict, expected: dict, context: str) -> None:
    for key in ("audit_all_exact", "gap_schema_exact", "decision_digest_exact"):
        if actual[key] != expected[key]:
            raise CycleGuardError(
                f"{context}: 不变项漂移 {key}: 现场={actual[key]} 期望={expected[key]}（拒绝，不放宽）")


def count_pytest_progress(log_path: Path) -> dict:
    """精确统计 -qq 日志进度行；collected 与 passed 严格区分，且捕获无进度行致命错误。

    负面断言覆盖律：collection 阶段崩溃/INTERNALERROR 时没有任何进度字符，
    旧口径会误报 failed=0；此处显式扫描致命标记与 FAILED/ERROR 摘要行。
    """
    lines = log_path.read_text(encoding="utf-8", errors="ignore").splitlines()
    c = Counter()
    fatal, suspect = [], []
    for line in lines:
        # 只统计带 [ xx%] 后缀的真实 -qq 进度行；失败详情中的 'E         ' 行不得计入
        m = re.match(r"^([.sFExXBb]+)\s*\[\s*\d+%\]$", line)
        if m:
            c.update(m.group(1))
        elif re.match(r"^([.sFExXBb]+)\s*$", line):
            suspect.append(line[:80])
        if any(mark in line for mark in PYTEST_FATAL_MARKERS) or re.match(r"^(FAILED|ERROR)\s+\S", line):
            fatal.append(line[:200])
    if not c:
        raise CycleGuardError(f"pytest 日志无进度行（拒绝判通过）: {log_path}；致命行={fatal[:3]}")
    passed, skipped = c["."], c["s"]
    failed = sum(v for k, v in c.items() if k not in (".", "s"))
    return {
        "log": str(log_path), "progress_chars": dict(sorted(c.items())),
        "passed": passed, "skipped": skipped, "failed": failed,
        "collected": passed + skipped + failed,
        "signature": f"{passed} '.' + {skipped} 's' + {failed} F/E/x/X/B",
        "fatal_lines": fatal, "suspect_non_progress_lines": suspect,
        "ok": failed == 0 and not fatal,
    }


def probe() -> dict:
    """只读现场画像。"""
    inv = live_invariants()
    man = json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
    quick = quick_green()
    mv = run_local([sys.executable, "tools/release_manifest.py", "verify"])
    e1_preregs = sorted((ROOT / "audit_external").glob("prereg_e1_frozen_set_rebaseline*.json"))
    rdb_preregs = sorted((ROOT / "audit_external").glob("prereg_real_data_baseline_maintenance*.json"))
    backups = sorted((ROOT / "audit_e1_dual_gate_shadow_20261223").glob("result_rebaseline*.json"))
    boundary = verdict_boundary_check()
    return {
        "schema": "evolution_cycle_probe_v1",
        "frozen": frozen_five_check(),
        "quick_green": quick,
        "manifest_verify_ok": mv["rc"] == 0,
        "manifest_files": man.get("file_count"),
        "invariants": inv,
        "accumulated_routine": {
            "rdb_preregs": len(rdb_preregs), "e1_rebaseline_preregs": len(e1_preregs),
            "e1_result_backups": len(backups),
            "handoff_bytes": (ROOT / "SESSION_HANDOFF.md").stat().st_size,
        },
        "timings_sec": {"status_quick": quick["sec"], "manifest_verify": mv["sec"]},
        "verdict_boundary": boundary,
        "verdict_triplet_ok": boundary["triplet_ok"],
        "six_fields_ok": boundary["six_fields_ok"],
    }


def _latest_preregs() -> tuple[Path, Path]:
    rdb = sorted((ROOT / "audit_external").glob("prereg_real_data_baseline_maintenance*.json"),
                 key=lambda p: (int(re.search(r"maintenance(\d+)_", p.name).group(1))
                                if re.search(r"maintenance(\d+)_", p.name) else 0))
    e1 = sorted((ROOT / "audit_external").glob("prereg_e1_frozen_set_rebaseline*.json"),
                key=lambda p: int(re.search(r"rebaseline(\d+)_", p.name).group(1))
                if re.search(r"rebaseline(\d+)_", p.name) else 0)
    if not rdb or not e1:
        raise CycleGuardError("父 RDB/E1 prereg 缺失")
    return rdb[-1], e1[-1]


def _current_depth(targets: dict[str, str]) -> tuple[int, dict[str, str]]:
    """只读探测两处精确断言的当前值；不一致即拒（不放宽）。"""
    found = {}
    for rel, _ in targets.items():
        raw = (ROOT / rel).read_text(encoding="utf-8")
        pat = (r'^    assert a\["total"\] == (\d+)$' if rel == "tests/test_evidence_chain.py"
               else r'^        (\d+), 34, 31, 30\)$')
        ms = re.findall(pat, raw, re.M)
        if len(ms) != 1:
            raise CycleGuardError(f"{rel}: 精确 total/四元组断言不唯一或缺失: {ms}")
        found[rel] = ms[0]
    vals = set(found.values())
    if len(vals) != 1:
        raise CycleGuardError(f"两处 total 断言不一致: {found}（拒绝，不放宽）")
    return int(vals.pop()), found


def _exact_comment_line(raw: str, old: int, new: int, rdb_idx: int) -> str:
    """整行锚定历史注释（append-only：禁止尾部替换吞并历史行）。"""
    pat = re.compile(rf"^    # .*→ total {old}→{new}，其余不变（RDB-{rdb_idx}）$", re.M)
    ms = pat.findall(raw)
    if len(ms) != 1:
        raise CycleGuardError(f"精确同步注释整行不唯一/缺失: total {old}→{new} RDB-{rdb_idx}: {ms}")
    return ms[0]


def _predict_sources(old: int, new: int, section: str, trigger: str, rdb_idx: int,
                     e1_idx: int, authorization: str) -> dict:
    """只读预测同步后的两个文件字节与 E1 L3 SHA，不写盘。

    C1 判据自咬：旧版用尾部子串替换，把上一轮注释行截断并与新注释拼成一行，
    破坏了 §4S800 的 RDB-11 历史留痕；改为整行锚点 + 追加独立新行，旧行逐字不动。
    """
    assert_old = f'    assert a["total"] == {old}'
    assert_new = f'    assert a["total"] == {new}'
    tuple_old = f"        {old}, 34, 31, 30)"
    tuple_new = f"        {new}, 34, 31, 30)"

    out = {}
    for rel in SYNC_TARGETS:
        raw = (ROOT / rel).read_text(encoding="utf-8")
        old_line = _exact_comment_line(raw, old - 1, old, rdb_idx - 1)
        new_line = (f"    # {section} 新增 1 个审计目录（{trigger}）"
                    f"→ total {old}→{new}，其余不变（RDB-{rdb_idx}）")
        if rel == "tests/test_evidence_chain.py":
            if raw.count(assert_old) != 1:
                raise CycleGuardError(f"{rel}: 精确断言不唯一/缺失: {assert_old}")
            updated = raw.replace(old_line, old_line + "\n" + new_line, 1).replace(
                assert_old, assert_new, 1)
        else:
            if raw.count(tuple_old) != 1:
                raise CycleGuardError(f"{rel}: 四元组断言不唯一/缺失: {tuple_old}")
            updated = raw.replace(old_line, old_line + "\n" + new_line, 1).replace(
                tuple_old, tuple_new, 1)
        out[rel] = {
            "old_sha256": sha256_bytes(raw.encode("utf-8")),
            "predicted_sha256": sha256_bytes(updated.encode("utf-8")),
            "old_line": old_line, "new_line": new_line,
            "old_assert": assert_old if rel == "tests/test_evidence_chain.py" else tuple_old,
            "new_assert": assert_new if rel == "tests/test_evidence_chain.py" else tuple_new,
            "append_only_comment": True,
        }
    return out


def build_plan(*, section: str, trigger: str, authorization: str) -> dict:
    """只读生成精确同步计划（含预测 SHA、拒绝条件），绝不写盘。"""
    frozen = frozen_five_check()
    quick = quick_green()
    if not frozen["all_ok"] or not quick["ok"]:
        raise CycleGuardError(f"前置守卫非绿: frozen={frozen['all_ok']} quick={quick['ok']}")
    inv = live_invariants()
    old, _ = _current_depth(SYNC_TARGETS)
    new = old + 1
    if inv["audit_all_exact"][0] != new:
        raise CycleGuardError(
            f"现场 audit 目录数 {inv['audit_all_exact'][0]} != 断言新值 {new}；"
            "请先确认新增目录已落盘且未重复同步")
    if tuple(inv["audit_all_exact"][1:]) != (34, 31, 30):
        raise CycleGuardError(f"audit_all 不变项漂移: {inv['audit_all_exact']}")
    if inv["gap_schema_exact"] != {
        "total_question_marks": 12, "NO_TOPLEVEL_VERDICT": 12,
        "misread_count": 0, "misread_rate": 0.0}:
        raise CycleGuardError(f"gap_schema 不变项漂移: {inv['gap_schema_exact']}")
    if inv["decision_digest_exact"] != {"gap_clusters": 41, "total_decisions": 43}:
        raise CycleGuardError(f"decision_digest 不变项漂移: {inv['decision_digest_exact']}")

    rdb_parent, e1_parent = _latest_preregs()
    rdb_idx = int(re.search(r"maintenance(\d+)_", rdb_parent.name).group(1)) + 1
    e1_idx = int(re.search(r"rebaseline(\d+)_", e1_parent.name).group(1)) + 1
    sources = _predict_sources(old, new, section, trigger, rdb_idx, e1_idx, authorization)
    e1_l3_sha = sources["tests/test_evidence_chain.py"]["predicted_sha256"]

    return {
        "schema": PLAN_SCHEMA,
        "section": section, "trigger": trigger, "authorization": authorization,
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "authorization_at": datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S GMT+8"),
        "verdict_boundary": verdict_boundary_check(),
        "expected_before": inv,
        "expected_after": inv,
        "exact_sync": {"old": old, "new": new, "strict_equality_only": True,
                       "other_three_unchanged": [34, 31, 30]},
        "frozen_expect": FROZEN_EXPECT,
        "rdb_parent": rdb_parent.name, "rdb_parent_sha8": sha8_file(rdb_parent),
        "rdb_idx": rdb_idx, "e1_parent": e1_parent.name, "e1_parent_sha8": sha8_file(e1_parent),
        "e1_idx": e1_idx,
        "sources": sources,
        "predicted_e1_l3_sha256": e1_l3_sha,
        "refusal_rules": [
            "任一冻结五件套漂移 → 拒",
            "audit_all/gap_schema/decision_digest 任一不变项漂移 → 拒",
            "同步断言非 old→old+1 精确相等（区间/恒值/>=）→ 拒",
            "实际文件 SHA 与预测 SHA 不符 → 拒",
            "E1 208/208、反例 5/5、verify 35/35 case_pass 任一不满足 → 拒",
        ],
    }


def _atomic_write(path: Path, text: str) -> None:
    tmp = path.with_name(path.name + ".evolution_cycle.tmp")
    tmp.write_text(text, encoding="utf-8")
    os.replace(tmp, path)


def _write_sidecar(target: Path) -> None:
    sid = target.with_name(target.name + ".sha256")
    _atomic_write(sid, f"{sha256_file(target)}  {target.name}\n")


def _build_rdb_prereg(plan: dict) -> dict:
    parent = json.loads((ROOT / "audit_external" / plan["rdb_parent"]).read_text(encoding="utf-8"))
    d = copy.deepcopy(parent)
    old, new = plan["exact_sync"]["old"], plan["exact_sync"]["new"]
    d["id"] = f"prereg_real_data_baseline_maintenance{plan['rdb_idx']}_20261225"
    d["captured_at"] = plan["captured_at"]
    d["authorization_at"] = plan.get("authorization_at", "2026-12-25 21:21:38 GMT+8")
    d["authorization_verbatim"] = (
        f"{plan['section']} RDB-{plan['rdb_idx']} 配套：{plan['authorization']} "
        f"新增审计目录（{plan['trigger']}）触发 audit_* 目录计数 {old}→{new}，按反放水规则精确同步，不放宽")
    d["parent"] = plan["rdb_parent"]
    d["parent_prereg_sha8"] = plan["rdb_parent_sha8"]
    d["trigger"] = (f"{plan['section']} 新增 1 个审计目录（{plan['trigger']}），"
                    "尚无顶层 result.json；故只触发 audit 目录计数 +1，不触发 '?' 与 total_decisions 增长")
    d["first_hand_probe"] = {
        "audit_dirs_total": new, "five_piece_complete": 34,
        "three_locks_intact": 31, "both_ok": 30,
        "total_question_marks": 12, "NO_TOPLEVEL_VERDICT": 12,
        "misread_count": 0, "misread_rate": 0.0,
        "total_decisions": 43, "gap_clusters": 41,
    }
    d["exact_sync"] = [
        {"file": "tests/test_evidence_chain.py", "old": old, "new": new},
        {"file": "tests/test_h01_path_containment_20261204.py", "old": old, "new": new,
         "notes": f"四元组 ({new},34,31,30)，其余三项不变"},
    ]
    d["anti_loosening"] = (
        "全部精确相等，不改为区间、恒值或 >=；不改 kernel.py、判据、冻结五件套、历史 prereg/result；"
        f"E1 冻结集 tests/test_evidence_chain.py 变更另立 E1 rebaseline{plan['e1_idx']}，不合并进本批次")
    return d


def _build_e1_prereg(plan: dict) -> dict:
    parent = json.loads((ROOT / "audit_external" / plan["e1_parent"]).read_text(encoding="utf-8"))
    d = copy.deepcopy(parent)
    old, new = plan["exact_sync"]["old"], plan["exact_sync"]["new"]
    d["id"] = f"prereg_e1_frozen_set_rebaseline{plan['e1_idx']}_20261225"
    d["captured_at"] = plan["captured_at"]
    d["authorization_at"] = plan.get("authorization_at", "2026-12-25 21:21:38 GMT+8")
    d["authorization_verbatim"] = (
        f"{plan['section']} RDB-{plan['rdb_idx']} 配套：tests/test_evidence_chain.py 属 E1 L3 冻结集，"
        f"RDB-{plan['rdb_idx']} 精确同步审计目录 {old}→{new} 后须另立 E1 rebaseline，不回改历史 prereg/result")
    d["frozen_set"]["L3_utility_legal_path_files"]["tests/test_evidence_chain.py"] = plan["predicted_e1_l3_sha256"]
    e1_history = []
    for p in (ROOT / "audit_external").glob("prereg_e1_frozen_set_rebaseline*.json"):
        m = re.search(r"rebaseline(\d+)_", p.name)
        if m and int(m.group(1)) < plan["e1_idx"]:
            e1_history.append((int(m.group(1)), sha8_file(p)))
    history_sha8 = "/".join(s for _, s in sorted(e1_history))
    d["rebaseline"] = {
        "reason": (f"承 {plan['e1_parent_sha8']}；RDB-{plan['rdb_idx']} 精确同步 "
                   f"tests/test_evidence_chain.py 的审计目录计数 {old}→{new}（{new}/34/31/30），"
                   "仅更新该文件 SHA，不放宽"),
        "invariants": (f"阈值口径、L0/L1/L2/L3 文件集与 208 用例、分层报告、裁决树、六字段与三值逐字继承 "
                       f"{plan['e1_parent_sha8']}，零放宽"),
        "history_policy": (
            f"原链历史 prereg {history_sha8} "
            "及本链历史 prereg/result（含备份）保留原位 append-only，不回改"),
    }
    return d


def _verify_e1_result(prereg_path: Path) -> dict:
    res = json.loads((ROOT / "audit_e1_dual_gate_shadow_20261223/result_rebaseline.json").read_text(encoding="utf-8"))
    v = run_local([sys.executable, "audit_e1_dual_gate_shadow_20261223/verify_e1_shadow.py",
                   "--prereg", str(prereg_path.relative_to(ROOT))])
    checks = {
        "prereg_sha8_match": res.get("prereg_sha8") == sha8_file(prereg_path),
        "frozen_16_ok": res.get("frozen_files", {}).get("ok") is True
                        and res.get("frozen_files", {}).get("checked") == 16
                        and not res.get("frozen_files", {}).get("mismatches"),
        "paired_208": all(res.get("paired_runs", {}).get(side, {}).get("total_cases") == 208
                          and res["paired_runs"][side].get("passed") == 208
                          and res["paired_runs"][side].get("failed") == 0
                          for side in ("baseline", "candidate")),
        "l0_ok": res.get("L0", {}).get("ok") is True
                 and res.get("L0", {}).get("drift_count") == 0
                 and res.get("L0", {}).get("quick_green") is True,
        "counterexample_5_of_5": res.get("counterexample_logic_check", {}).get("passed") == 5
                                 and res.get("counterexample_logic_check", {}).get("total") == 5,
        "three_values": res.get("three_values") == VERDICT_EXPECT,
        "six_fields": res.get("six_fields") == SIX_FIELDS_EXPECT,
        "verify_35_of_35": "VERIFY 35/35 PASS" in v["stdout"] and "decision_branch=case_pass" in v["stdout"],
    }
    return {"ok": all(checks.values()), "checks": checks,
            "verify_tail": v["stdout"].strip().splitlines()[-3:], "verify_sec": v["sec"]}


def verify_backup_content(e1_dir: Path, old_sha8: str) -> dict:
    """断点续跑：历史备份须与父 prereg 绑定且内部摘要自洽（append-only 历史快照）。

    判据自咬：备份是上一轮 E1 结果的历史快照，不与本轮 result_rebaseline.json
    逐字节相等；核对的是备份 prereg_sha8 == old_sha8 与 case_labels_sha256 自洽。
    """
    res_bak = e1_dir / f"result_rebaseline_{old_sha8}.json"
    lab_bak = e1_dir / f"case_labels_rebaseline_{old_sha8}.json"
    bad = [p.name for p in (res_bak, lab_bak) if not p.exists()]
    if bad:
        return {"checked": [], "bad": bad, "ok": False}
    try:
        r = json.loads(res_bak.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {"checked": [], "bad": [res_bak.name], "ok": False}
    if r.get("prereg_sha8") != old_sha8:
        bad.append(f"{res_bak.name}:prereg_sha8")
    if r.get("case_labels_sha256") != sha256_file(lab_bak):
        bad.append(f"{lab_bak.name}:sha256")
    return {"checked": [res_bak.name, lab_bak.name], "bad": bad, "ok": not bad}


def governance_closeout_step(*, sync_receipt: dict | None = None,
                              dry_run: bool = False,
                              ledger_path: str | None = None) -> dict:
    """治理闭环收口步骤（§4S811）：只读回放历史提案 → 归档裁定 → 事实性不变量硬守卫。

    边界：
      - 不联网、不 spawn 外部进程、不读凭证、不推送；
      - 只写 append-only 治理台账 life_kernel/data/evolution_governance_log.jsonl
        （被 LEDGER_RE 排除，不进 manifest / 推送）；
      - 历史提案台账字节逐字不变（既有 prereg 锁定 96a778a2e5690698）；
      - 不判 ACCEPTED、不淘汰、不自封等级、不进 verdict、不 consumed；
      - dry_run 全程只读。
      - ledger_path 仅供守卫测试隔离（§4S811 判据自咬修复）：默认写运行态台账，
        传入临时路径时只写该路径，避免测试污染真实台账。
    """
    from tools import evolution_governance as G
    if dry_run:
        replay = G.replay_historical_proposals()
        inv = G.governance_invariants(replay=replay)
        return {"dry_run": True, "result": "DRY_RUN_NO_WRITE",
                "replay_counts": replay["classification_counts"],
                "invariants": inv, "all_ok": bool(inv["all_ok"]),
                "boundary": {"no_push": True, "no_gate_compilation": True,
                             "no_verdict_flip": True, "kernel_no_network": True}}
    closeout = G.governance_closeout(ledger_path=ledger_path)
    out = {"dry_run": False, "result": "GOVERNANCE_CLOSEOUT_PASS" if closeout["all_ok"]
           else "GOVERNANCE_CLOSEOUT_FAIL",
           "replay_counts": closeout["replay"]["classification_counts"],
           "proposal_count": closeout["replay"]["proposal_count"],
           "events_archived": closeout["events_archived"],
           "events_appended": closeout["events_appended"],
           "ledger_rows": closeout["ledger_rows"],
           "historical_proposals_bytes_unchanged": closeout["historical_proposals_bytes_unchanged"],
           "historical_lock": closeout["replay"]["historical_lock"],
           "invariants": closeout["invariants"],
           "all_ok": closeout["all_ok"],
           "boundary": {"no_push": True, "no_gate_compilation": True,
                        "no_verdict_flip": True, "kernel_no_network": True}}
    if sync_receipt is not None:
        out["sync_closeout"] = G.governance_sync_closeout(receipt=sync_receipt,
                                                            ledger_path=ledger_path)
    return out


def sync(plan_path: Path, *, dry_run: bool = False) -> dict:
    """守卫下精确同步。dry_run 全程只读；非 dry_run 才写盘并执行 E1。"""
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    if plan.get("schema") != PLAN_SCHEMA:
        raise CycleGuardError("计划 schema 不匹配")
    if plan.get("frozen_expect") != FROZEN_EXPECT:
        raise CycleGuardError("计划冻结五件套期望与现场常量不符，拒")
    if plan.get("exact_sync", {}).get("other_three_unchanged") != [34, 31, 30]:
        raise CycleGuardError("计划其余三项不变断言不符，拒")
    if not plan.get("exact_sync", {}).get("strict_equality_only"):
        raise CycleGuardError("计划未锁定精确相等，拒")
    for parent_key, sha_key in (("rdb_parent", "rdb_parent_sha8"), ("e1_parent", "e1_parent_sha8")):
        if sha8_file(ROOT / "audit_external" / plan[parent_key]) != plan[sha_key]:
            raise CycleGuardError(f"计划父 prereg SHA8 漂移: {parent_key}，拒")
    e1_src = plan.get("sources", {}).get("tests/test_evidence_chain.py", {})
    if plan.get("predicted_e1_l3_sha256") != e1_src.get("predicted_sha256"):
        raise CycleGuardError("计划 E1 L3 预测 SHA 与源文件预测不符，拒")
    old, new = plan["exact_sync"]["old"], plan["exact_sync"]["new"]
    if not (isinstance(old, int) and isinstance(new, int) and new == old + 1):
        raise CycleGuardError("同步数值非精确 old→old+1，拒")

    before = quick_green()
    frozen = frozen_five_check()
    if not before["ok"] or not frozen["all_ok"]:
        raise CycleGuardError(f"同步前守卫非绿: quick={before['ok']} frozen={frozen['all_ok']}")
    inv = live_invariants()
    assert_invariants_equal(inv, plan["expected_before"], "同步前")
    assert_invariants_equal(inv, plan["expected_after"], "计划期望")

    # 只读验证两处现场态：全 old（新鲜）或全 predicted（确定性断点续跑）
    states = {}
    for rel in SYNC_TARGETS:
        raw = (ROOT / rel).read_text(encoding="utf-8")
        spec = plan["sources"][rel]
        h = sha256_bytes(raw.encode("utf-8"))
        n_old, n_new = raw.count(spec["old_line"]), raw.count(spec["new_line"])
        if h == spec["old_sha256"]:
            if n_old != 1 or n_new != 0:
                raise CycleGuardError(f"{rel}: old 态注释锚点不唯一，拒")
            states[rel] = "old"
        elif h == spec["predicted_sha256"]:
            if n_old != 1 or n_new != 1:
                raise CycleGuardError(f"{rel}: predicted 态未逐字保留历史注释，拒")
            states[rel] = "predicted"
        else:
            raise CycleGuardError(f"{rel}: 现场 SHA 既非 old 亦非预测值，拒")
    if len(set(states.values())) != 1:
        raise CycleGuardError(f"两处同步状态不一致: {states}，拒")
    resumed = next(iter(states.values())) == "predicted"

    rdb_prereg = _build_rdb_prereg(plan)
    e1_prereg = _build_e1_prereg(plan)
    rdb_path = ROOT / "audit_external" / (rdb_prereg["id"] + ".json")
    e1_path = ROOT / "audit_external" / (e1_prereg["id"] + ".json")
    e1_dir = ROOT / "audit_e1_dual_gate_shadow_20261223"
    old_sha8 = plan["e1_parent_sha8"]
    backups = [f"result_rebaseline_{old_sha8}.json", f"case_labels_rebaseline_{old_sha8}.json"]

    if resumed:
        # 断点续跑：已写文件必须与计划确定性重建结果逐字节全等，旁车与备份齐全，否则拒
        for path, obj in ((rdb_path, rdb_prereg), (e1_path, e1_prereg)):
            if not path.exists() or path.read_text(encoding="utf-8") != json.dumps(
                    obj, ensure_ascii=False, indent=2) + "\n":
                raise CycleGuardError(f"断点续跑复核失败: {path.name} 与计划重建字节不一致，拒")
            sid = path.with_name(path.name + ".sha256")
            if not sid.exists() or sid.read_text().split()[0] != sha256_file(path):
                raise CycleGuardError(f"断点续跑复核失败: {path.name}.sha256 旁车失配，拒")
        bk = verify_backup_content(e1_dir, old_sha8)
        if not bk["ok"]:
            raise CycleGuardError(f"断点续跑复核失败: 历史备份 {bk['bad']} 与当前产物字节不一致，拒")
    elif rdb_path.exists() or e1_path.exists():
        raise CycleGuardError("目标 prereg 已存在（拒绝覆盖历史）")

    receipt = {
        "schema": "evolution_cycle_sync_receipt_v1", "dry_run": dry_run,
        "resumed_from_partial_sync": resumed,
        "section": plan["section"], "old": old, "new": new,
        "rdb_prereg": rdb_path.name, "e1_prereg": e1_path.name,
        "predicted_e1_l3_sha256": plan["predicted_e1_l3_sha256"],
        "before": inv, "steps": [],
    }
    if dry_run:
        receipt["result"] = "DRY_RUN_RESUME_VERIFIED" if resumed else "DRY_RUN_NO_WRITE"
        return receipt

    if not resumed:
        # 1. 精确同步两处断言
        for rel in SYNC_TARGETS:
            raw = (ROOT / rel).read_text(encoding="utf-8")
            spec = plan["sources"][rel]
            updated = raw.replace(spec["old_line"], spec["old_line"] + "\n" + spec["new_line"], 1).replace(
                spec["old_assert"], spec["new_assert"], 1)
            if sha256_bytes(updated.encode("utf-8")) != spec["predicted_sha256"]:
                raise CycleGuardError(f"{rel}: 写入前预测 SHA 复核失败，拒")
            _atomic_write(ROOT / rel, updated)
            if sha256_file(ROOT / rel) != spec["predicted_sha256"]:
                raise CycleGuardError(f"{rel}: 写入后 SHA 复核失败，拒")
            receipt["steps"].append({"step": "exact_sync", "file": rel,
                                     "sha256": spec["predicted_sha256"]})

        # 2. 写 RDB / E1 prereg + 旁车
        for path, obj in ((rdb_path, rdb_prereg), (e1_path, e1_prereg)):
            _atomic_write(path, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
            _write_sidecar(path)
            receipt["steps"].append({"step": "prereg_and_sidecar", "file": path.name,
                                     "sha8": sha8_file(path), "sidecar_ok": True})

        # 3. 备份历史 E1 result / case_labels（append-only，不回改）
        for name, suffix in (("result_rebaseline.json", "result_rebaseline"),
                             ("case_labels_rebaseline.json", "case_labels_rebaseline")):
            src = e1_dir / name
            dst = e1_dir / f"{suffix}_{old_sha8}.json"
            if not dst.exists():
                _atomic_write(dst, src.read_text(encoding="utf-8"))
        receipt["steps"].append({"step": "backup_history", "files": backups})
    else:
        receipt["steps"].append({"step": "resume_verified_no_rewrite", "files": backups})

    # 4. 严格顺序 build → run → build → verify（避免 manifest 中间态失配）
    for cmd in (
        [sys.executable, "tools/release_manifest.py", "build"],
        [sys.executable, "audit_e1_dual_gate_shadow_20261223/e1_shadow_run.py",
         "--prereg", str(e1_path.relative_to(ROOT))],
        [sys.executable, "tools/release_manifest.py", "build"],
    ):
        r = run_local(cmd, timeout=900)
        if r["rc"] != 0:
            raise CycleGuardError(f"E1 同步步骤失败 {cmd}: {r['stderr'][-600:]}")
        receipt["steps"].append({"step": cmd[2], "sec": r["sec"]})

    e1_check = _verify_e1_result(e1_path)
    if not e1_check["ok"]:
        raise CycleGuardError(f"E1 验收未通过（拒，不放宽）: {e1_check['checks']}")
    # 5. 本轮 E1 当前产物与历史备份旁车同步：旁车须指向刚写入字节，不回改任何历史产物内容
    for name in ("result_rebaseline.json", "case_labels_rebaseline.json", *backups):
        p = e1_dir / name
        if p.is_file():
            _write_sidecar(p)
            receipt["steps"].append({"step": "e1_sidecar_sync", "file": name})
    receipt["e1"] = e1_check
    # 6. 治理闭环收口：精确同步成功后推进治理台账（append-only，事实归档）
    gov = governance_closeout_step(sync_receipt=receipt)
    receipt["governance"] = gov
    receipt["result"] = "SYNC_AND_E1_PASS"
    return receipt


def sidecar_pairs(*dirs: str) -> dict:
    """审计目录内全部 json 旁车逐字节核验（不设总量下限）。"""
    checked, missing, mismatch = 0, [], []
    for d in dirs:
        p = ROOT / d
        if not p.is_dir():
            continue
        for f in sorted(p.glob("*.json")):
            sid = f.with_name(f.name + ".sha256")
            if not sid.exists():
                missing.append(f"{d}/{f.name}.sha256")
                continue
            if sid.read_text().split()[0] != sha256_file(f):
                mismatch.append(f"{d}/{f.name}")
            checked += 1
    return {"checked": checked, "missing": missing, "mismatch": mismatch,
            "ok": not missing and not mismatch}


def _attest_scan() -> dict:
    """只读扫描全部 audit_* 目录顶层 json 与旁车（不设总量下限，缺失/失配逐项列出）。"""
    scanned_dirs, top_json, present, missing, mismatch = 0, 0, [], [], []
    for d in sorted(p for p in ROOT.iterdir() if p.is_dir() and p.name.startswith("audit_")):
        scanned_dirs += 1
        for f in sorted(d.glob("*.json")):
            rel = str(f.relative_to(ROOT))
            sid = f.with_name(f.name + ".sha256")
            cur = sha256_file(f)
            top_json += 1
            if not sid.exists():
                missing.append({"target": rel, "sha256": cur})
                continue
            rec = sid.read_text(encoding="utf-8").split()[0]
            if rec != cur:
                mismatch.append({"target": rel, "sidecar": sid.name,
                                 "sidecar_sha256": rec, "current_sha256": cur})
            else:
                present.append(rel)
    return {"scanned_dirs": scanned_dirs, "top_level_json": top_json,
            "present": present, "missing": missing, "mismatch": mismatch}


def _align_conflict_sidecar(conflict: dict) -> dict:
    """§4S806 用户终局裁定下的唯一冲突旁车对齐；非白名单一律拒绝覆盖。"""
    target = conflict["target"]
    if (target != CONFLICT_ALIGN_TARGET
            or conflict["sidecar"] != "prereg.json.sha256"
            or conflict["sidecar_sha256"] != CONFLICT_ALIGN_OLD_SIDECAR_SHA
            or conflict["current_sha256"] != CONFLICT_ALIGN_CURRENT_SHA):
        raise CycleGuardError(f"非裁定白名单内的旁车失配，拒绝对齐: {target}")
    result_p = ROOT / target.rsplit("/", 1)[0] / "result.json"
    result = json.loads(result_p.read_text(encoding="utf-8"))
    if result.get("prereg_sha256") != conflict["current_sha256"]:
        raise CycleGuardError("对齐目标与 result.json.prereg_sha256 一手依据不符，拒")
    return {"target": target, "sidecar": target + ".sha256",
            "sha256": conflict["current_sha256"]}


def attest_historical(*, dry_run: bool = False) -> dict:
    """A1 历史目录补齐：只读主产物、补录缺失旁车、按用户裁定对齐唯一白名单冲突旁车。

    硬纪律：不修改任何历史主产物；写路径严格限定；失配旁车仅允许精确命中
    §4S806 用户裁定白名单并核一手 result.json 后对齐，其他一律拒绝；
    补录/对齐旁车为事后字节见证，不等同于分析前锁（ATTEST_BOUNDARY）。
    """
    if not (frozen_five_check()["all_ok"] and verdict_boundary_check()["all_ok"]):
        raise CycleGuardError("补录前置冻结/三值六字段守卫非绿，拒")
    audit_base = ROOT / HISTORICAL_ATTEST_DIR
    if not audit_base.is_dir():
        raise CycleGuardError(f"补录归属审计目录不存在（拒绝事后补锁）: {HISTORICAL_ATTEST_DIR}")
    before_scan = _attest_scan()
    before_primary = {m["target"]: m["sha256"] for m in before_scan["missing"]}
    for rel in before_scan["present"]:
        before_primary[rel] = sha256_file(ROOT / rel)
    for c in before_scan["mismatch"]:
        before_primary[c["target"]] = c["current_sha256"]
    alignments = [_align_conflict_sidecar(c) for c in before_scan["mismatch"]]
    plans = [{"target": m["target"], "sidecar": m["target"] + ".sha256", "sha256": m["sha256"]}
             for m in before_scan["missing"]] + alignments
    out = {
        "schema": "evolution_cycle_attest_historical_v1", "dry_run": dry_run,
        "scanned_dirs": before_scan["scanned_dirs"],
        "top_level_json": before_scan["top_level_json"],
        "already_ok": len(before_scan["present"]),
        "to_attest": plans, "alignments": alignments,
        "boundary": ATTEST_BOUNDARY,
        "primary_artifacts_unchanged": True,
        "conflict_quarantine": False,
    }
    if dry_run:
        out["result"] = "DRY_RUN_NO_WRITE"
        return out
    align_targets = {a["target"] for a in alignments}
    # 写路径白名单：audit_* 顶层 *.json 的缺失旁车 + 唯一裁定对齐旁车 + 归属审计目录清单及旁车
    for item in plans:
        target = ROOT / item["target"]
        sid = ROOT / item["sidecar"]
        rel = item["target"]
        is_align = rel in align_targets
        if not (re.fullmatch(r"audit_[A-Za-z0-9_.\-]+/[A-Za-z0-9_.\-]+\.json", rel)
                and target.is_file() and sid.parent == target.parent
                and ((not sid.exists()) or is_align)):
            raise CycleGuardError(f"旁车写路径不在白名单内: {rel}")
        if is_align and sid.read_text().split()[0] != CONFLICT_ALIGN_OLD_SIDECAR_SHA:
            raise CycleGuardError(f"对齐旁车与裁定前留痕不符，拒: {rel}")
        _atomic_write(sid, f"{item['sha256']}  {target.name}\n")
    # 幂等：已有补录清单时继承其留痕，不因重复运行抹去此前已补录条目
    prev_manifest = {}
    mp = ROOT / ATTEST_MANIFEST
    if mp.is_file():
        try:
            prev_manifest = json.loads(mp.read_text(encoding="utf-8"))
        except ValueError:
            prev_manifest = {}
    prev_files = list(prev_manifest.get("attested_files", []))
    seen = {item["target"] for item in prev_files}
    # §4S897 用户裁定 G1（2026-12-31）：attest 行 TTL 化——新补录条目带 on 日期
    # （对标 OpenFactory answers 180 天语义）；历史条目一律原样继承不回改。
    attested_files = prev_files + [dict(item, on=time.strftime("%Y-%m-%d", time.gmtime()))
                                   for item in plans if item["target"] not in seen]
    for item in attested_files:
        p, sid = ROOT / item["target"], ROOT / item["sidecar"]
        if not (p.is_file() and sid.is_file() and sid.read_text().split()[0] == sha256_file(p)):
            raise CycleGuardError(f"已补录旁车复核失败: {item['target']}")
    manifest = {
        "schema": "evolution_cycle_sidecar_attestation_manifest_v1",
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "authorization_verbatim": CONFLICT_ALIGN_USER_RULING,
        "boundary": ATTEST_BOUNDARY,
        "no_historical_primary_artifact_mutation": True,
        "no_conflict_quarantine": True,
        "scanned_dirs": before_scan["scanned_dirs"],
        "top_level_json": before_scan["top_level_json"],
        "attested_count": len(attested_files), "attested_files": attested_files,
    }
    p = ROOT / ATTEST_MANIFEST
    if p.parent != audit_base:
        raise CycleGuardError(f"清单写路径越界: {ATTEST_MANIFEST}")
    _atomic_write(p, json.dumps(manifest, ensure_ascii=False, indent=2) + "\n")
    _write_sidecar(p)
    after_scan = _attest_scan()
    after_primary = {m["target"]: m["sha256"] for m in after_scan["missing"]}
    for rel in after_scan["present"]:
        after_primary[rel] = sha256_file(ROOT / rel)
    own_docs = {ATTEST_MANIFEST}
    mutated = {rel: h for rel, h in after_primary.items()
               if rel in before_primary and rel not in own_docs and before_primary[rel] != h}
    new_json = sorted(set(after_primary) - set(before_primary) - own_docs)
    if mutated or new_json != []:
        raise CycleGuardError(f"补录改变了既有主产物或新增非清单 json: mutated={mutated} new={new_json}")
    if after_scan["missing"]:
        raise CycleGuardError(f"补录后仍有缺失旁车: {after_scan['missing'][:3]}")
    if after_scan["mismatch"]:
        raise CycleGuardError(f"补录后仍有失配旁车: {after_scan['mismatch'][:3]}")
    out["after"] = {"present": len(after_scan["present"]), "missing": [],
                    "mismatch": [], "attested_total": len(attested_files)}
    out["result"] = "HISTORICAL_SIDECARS_ATTESTED"
    return out


def historical_sidecar_posture() -> dict:
    """只读核验历史旁车补录姿态：零缺失、零失配、冲突隔离清单彻底退役。"""
    mp = ROOT / ATTEST_MANIFEST
    if not mp.is_file():
        return {"attested": False, "ok": False, "reason": "历史旁车补录清单缺失"}
    sid = mp.with_name(mp.name + ".sha256")
    if not sid.exists() or sid.read_text().split()[0] != sha256_file(mp):
        return {"attested": False, "ok": False, "reason": f"清单旁车失配: {mp.name}"}
    if (ROOT / HISTORICAL_ATTEST_DIR / "sidecar_conflicts.json").exists():
        return {"attested": False, "ok": False, "reason": "冲突隔离留痕清单仍存在，拒"}
    manifest = json.loads(mp.read_text(encoding="utf-8"))
    scan = _attest_scan()
    ok = (scan["missing"] == [] and scan["mismatch"] == []
          and manifest.get("no_historical_primary_artifact_mutation") is True
          and manifest.get("no_conflict_quarantine") is True
          and manifest.get("boundary") == ATTEST_BOUNDARY
          and len(manifest.get("attested_files", [])) == manifest.get("attested_count"))
    return {"attested": True, "ok": ok, "scanned_dirs": scan["scanned_dirs"],
            "top_level_json": scan["top_level_json"], "present": len(scan["present"]),
            "attested_count": manifest.get("attested_count"),
            "conflicts": [], "unexplained_conflicts": [],
            "conflict_quarantine": False, "boundary": ATTEST_BOUNDARY}


def _managed_registry() -> dict:
    p = ROOT / MANAGED_REGISTRY
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


def _new_discipline_audit(d: Path) -> bool:
    """新纪律审计目录：anchors.json 为 dict schema 且逐条含 id/file/text。"""
    p = d / "anchors.json"
    if not p.exists():
        return False
    try:
        doc = json.loads(p.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return False
    return (isinstance(doc, dict) and isinstance(doc.get("anchors"), list)
            and doc.get("all_passed") is True
            and all(isinstance(a, dict) and {"id", "file", "text"} <= set(a)
                    for a in doc["anchors"]))


def discover_managed_dirs() -> dict:
    """受管审计目录自动发现：核心目录 ∪ 登记清单 ∪ 旁车完整的新纪律目录。

    历史旁车不全/异构 schema 目录绝不静默吞掉：由 doctor() 单独如实列出。
    """
    reg = _managed_registry()
    listed = [d for d in reg.get("managed_dirs", []) if isinstance(d, str)]
    discovered = []
    for d in sorted(p for p in ROOT.iterdir()
                    if p.is_dir() and p.name.startswith("audit_") and _new_discipline_audit(p)):
        if sidecar_pairs(d.name)["ok"]:
            discovered.append(d.name)
    names = sorted(set(CORE_MANAGED_DIRS) | set(listed) | set(discovered))
    floor = max(MIN_SIDECARS, int(reg.get("sidecars_floor", MIN_SIDECARS)))
    # 分层受管：Tier-1 新纪律（旁车+锚点+前锁全验）；Tier-2 历史旁车完整（不冒充前锁效力）。
    # §4S806 用户裁定对齐唯一冲突旁车后，冲突隔离分类彻底退役。
    tier1_set = set(names)
    tier2 = sorted(d.name for d in sorted(ROOT.iterdir())
                   if d.is_dir() and d.name.startswith("audit_")
                   and d.name not in tier1_set
                   and sidecar_pairs(d.name)["ok"])
    return {"managed_dirs": names, "auto_discovered": discovered,
            "sidecars_floor": floor, "registry": MANAGED_REGISTRY if reg else None,
            "tier1_managed_dirs": names, "tier2_historical_dirs": tier2,
            "all_sidecar_managed_dirs": sorted(tier1_set | set(tier2)),
            "tiers": {"tier1": len(names), "tier2": len(tier2)}}


def sidecar_audit(*dirs: str) -> dict:
    """全量旁车覆盖盘点：缺失即拒，且覆盖不足既有基线即拒（单调不倒退）。"""
    r = sidecar_pairs(*dirs)
    r["min_required"] = max(MIN_SIDECARS, int(_managed_registry().get("sidecars_floor", MIN_SIDECARS)))
    r["ok"] = r["ok"] and r["checked"] >= r["min_required"]
    return r


def verify_audit(audit_dir: Path) -> dict:
    """只读核验单个审计目录的逐字节锚点、旁车与分析前锁；不声称判定。"""
    name = audit_dir.name
    base = ROOT / name
    if not name.startswith("audit_") or not base.is_dir():
        raise CycleGuardError(f"审计目录不存在或命名不符: {name}")
    anchors_p, prereg_p = base / "anchors.json", base / "prereg.json"
    for p in (anchors_p, prereg_p):
        sid = p.with_name(p.name + ".sha256")
        if not sid.exists() or sid.read_text().split()[0] != sha256_file(p):
            raise CycleGuardError(f"{name}: 旁车失配 {p.name}")
    doc = json.loads(anchors_p.read_text(encoding="utf-8"))
    if not isinstance(doc, dict) or not isinstance(doc.get("anchors"), list):
        raise CycleGuardError(f"{name}: anchors.json 非新纪律 dict schema，拒绝伪通过")
    entries = doc["anchors"]
    if any(not isinstance(a, dict) or not {"id", "file", "text"} <= set(a) for a in entries):
        raise CycleGuardError(f"{name}: anchors 条目缺 id/file/text，拒绝伪通过")
    scope_p = base / "anchor_scope.json"
    scope = json.loads(scope_p.read_text(encoding="utf-8")) if scope_p.exists() else {}
    scope_sid = scope_p.with_name(scope_p.name + ".sha256")
    scope_ok = (not scope_p.exists()
                or (scope_sid.exists() and scope_sid.read_text().split()[0] == sha256_file(scope_p)))
    defect_ids = set(scope.get("defect_evidence_locked_ids", []))
    baseline_ids = set(scope.get("baseline_value_locked_ids", []))
    locked_ids = defect_ids | baseline_ids
    current_ids = set(scope.get("current_source_ids", [])) if scope else {a["id"] for a in entries}
    bad = []
    for a in entries:
        if a["id"] in locked_ids:
            continue  # 锁定态缺陷现场/基线数值证据，按分级不参与当前源码匹配
        if a["id"] not in current_ids:
            bad.append(a["id"] + ":UNSCOPED")
            continue
        target = ROOT / a["file"]
        if not target.exists() or target.read_text(encoding="utf-8").count(a["text"]) != 1:
            bad.append(a["id"])
    pre = json.loads(prereg_p.read_text(encoding="utf-8"))
    checks = {
        "anchors_count": len(entries) == doc.get("count") and len(entries) >= 20,
        "current_source_anchors_unique_exact": not bad and doc.get("all_passed") is True,
        "anchor_scope_sidecar": scope_ok,
        "locked_defect_evidence_intact": pre.get("anchors_sha8") == sha8_file(anchors_p)[:8],
        "prereg_and_anchors_sidecars": True,
        "probe_file_exists_at_lock": pre.get("probe_file_exists_at_lock") is False,
        "directory_sidecar_coverage": sidecar_pairs(name)["ok"],
    }
    return {
        "schema": "evolution_cycle_verify_audit_v1", "dir": name,
        "anchor_count": len(entries), "bad_anchors": bad,
        "locked_defect_evidence_count": len(defect_ids),
        "locked_baseline_value_count": len(baseline_ids),
        "current_source_checked": len(current_ids),
        "prereg_sha8": sha8_file(prereg_p), "anchors_sha8": sha8_file(anchors_p),
        "checks": checks, "all_ok": all(checks.values()),
        "evidence_scope": "structural_anchor_and_lock_check_not_verdict",
    }


def heuristic_infra_posture() -> dict:
    """§4S813 只读姿态核验：HL/Infra/RSI 事件六字段守恒 + 消融结论不混入生产台账。

    纯只读、不联网、不 spawn、不写盘；无事件时如实标 NOT_YET_OBSERVED，不判失败
    （负面断言覆盖律：未观测≠不存在，也不冒充已接线生效）。
    """
    from tools import evolution_governance as G
    from tools import heartbeat_evolution as HB
    from tools import heuristic_infra_evolution as H
    from tools import meta_improver_pair as MIP
    rows = G.read_ledger()
    events = ("HL_BLIND_SELECT", "FOUR_LAYER_EVAL", "HL_HANDOFF",
              "BEST_BASELINE_GATE", "RSI_META_CONTRACT", "DESTRUCTIVE_REFRAME")
    hit = [r for r in rows if r.get("event") in events]
    six = ("verdict_unchanged", "consumed", "is_gate_verdict", "ambient_still_zero",
           "enters_verdict", "never_self_declare_L5")
    expected = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
                "ambient_still_zero": True, "enters_verdict": False, "never_self_declare_L5": True}
    six_violations = [r.get("event") for r in hit
                      if r.get("verdict") != "GAP_INCONCLUSIVE"
                      or any(r.get(k) != v for k, v in expected.items())]
    ablation_leak = [r.get("event") for r in rows if "ablation_verdict" in r]
    # §4S827 Harness Loop 归因事件：只核六字段守恒与「不得自动采纳」，无事件如实 0（负面断言覆盖律）
    loop_rows = [r for r in rows if r.get("event") == "HARNESS_LOOP_ATTRIBUTION"]
    loop_six_bad = [r.get("signal_sha") for r in loop_rows
                    if r.get("verdict") != "GAP_INCONCLUSIVE"
                    or any(r.get(k) != v for k, v in expected.items())
                    or r.get("auto_accepted") is True]
    # §4S830 LoopForge RSI 姿态事件：六字段守恒 + 禁止自动采纳
    rsi_loop_rows = [r for r in rows if r.get("event") == "RSI_LOOP_POSTURE"]
    rsi_loop_six_bad = [r.get("signal_sha") for r in rsi_loop_rows
                        if r.get("verdict") != "GAP_INCONCLUSIVE"
                        or any(r.get(k) != v for k, v in expected.items())
                        or r.get("auto_accepted") is True
                        or r.get("auto_adopt_allowed") is True]
    # §4S831 深挖机制姿态事件：六字段守恒 + 禁止自动采纳 + 引用校验须绿
    deep_rows = [r for r in rows if r.get("event") == "DEEP_MECHANISM_POSTURE"]
    deep_six_bad = [r.get("signal_sha") for r in deep_rows
                    if r.get("verdict") != "GAP_INCONCLUSIVE"
                    or any(r.get(k) != v for k, v in expected.items())
                    or r.get("auto_accepted") is True
                    or r.get("auto_adopt_allowed") is True]
    deep_ref_bad = [r.get("signal_sha") for r in deep_rows if r.get("reference_validation_ok") is not True]
    # §4S832 大任务承接 12 条建议姿态事件：六字段守恒 + 禁止自动采纳 + 12 组机制齐全
    agent_rows = [r for r in rows if r.get("event") == "AGENT_HANDOVER_POSTURE"]
    agent_six_bad = [r.get("signal_sha") for r in agent_rows
                     if r.get("verdict") != "GAP_INCONCLUSIVE"
                     or any(r.get(k) != v for k, v in expected.items())
                     or r.get("auto_accepted") is True
                     or r.get("auto_adopt_allowed") is True]
    agent_mech_bad = [r.get("signal_sha") for r in agent_rows
                      if r.get("mechanisms_implemented") != 12]
    # §4S833 按表自动看板：心跳事件必须带 12 行看板摘要，且看板自身不得自动采纳
    agent_board_bad = [r.get("signal_sha") for r in agent_rows
                       if r.get("board_rows") != 12
                       or r.get("board_auto_adopt_allowed") is not False
                       or len(r.get("board_outcomes") or []) != 12
                       or (r.get("board_pass", 0) + r.get("board_gap", 0)
                           + r.get("board_no_live_input", 0)) != 12]
    # §4S815 真实驱动验收：逐条核验 RSI_META_CONTRACT 的配对证据门与 M1/M2/M3 一致性
    rsi_rows = [r for r in hit if r.get("event") == "RSI_META_CONTRACT"]
    evo_rows = [r for r in rows if str(r.get("event", "")).startswith("EVO_")]
    evo_adopted = [r for r in evo_rows if r.get("event") == "EVO_ADOPTED"]
    evo_basis_bad = [r.get("event") for r in evo_rows
                     if r.get("auto_accepted") is True
                     and not G._adoption_basis_complete(r)]
    hb_scheduled = [r for r in HB.read_ledger()
                    if r.get("trigger_source") == "SCHEDULED" and r.get("quota_consumed") is True]
    # 姿态核验针对最新一条 RSI_META_CONTRACT（历史 append-only 行不回改，仅六字段守恒）
    latest_rsi = rsi_rows[-1:] if rsi_rows else []
    real_drive_violations = []
    for r in latest_rsi:
        pair = r.get("real_pair_control")
        ok = MIP.verify_real_pair_control(pair)
        delta = (pair or {}).get("improver_heldout_delta")
        expected_gain = 1 if (ok and isinstance(delta, int) and delta > 0) else 0
        if r.get("real_pair_control_verified") is not ok:
            real_drive_violations.append("REAL_PAIR_GATE_MISMATCH")
        if r.get("meta_level_gain") != expected_gain:
            real_drive_violations.append("META_GAIN_NOT_DERIVED")
        if r.get("M1") == "PASS" and not ok:
            real_drive_violations.append("M1_SELF_DECLARED")
        if r.get("M2") != "PASS_COEVOLUTION_BOUNDED" or r.get("bottom_line_sha256") != H.bottom_line_digest():
            real_drive_violations.append("M2_BOTTOM_LINE")
        if r.get("M3") == "PASS" and not (ok and r.get("feedback_origin") in MIP.REAL_FEEDBACK_ORIGINS):
            real_drive_violations.append("M3_REAL_FEEDBACK")
    return {
        "status": "OBSERVED" if hit else "NOT_YET_OBSERVED",
        "event_count": len(hit),
        "event_types": sorted({r.get("event") for r in hit}),
        "six_fields_checked": list(six),
        "six_field_violations": six_violations,
        "ablation_conclusion_leak": ablation_leak,
        "rsi_meta_contract_events": len(rsi_rows),
        "rsi_meta_contract_posture_scope": "latest_event_only_history_append_only",
        "self_evolution_events": len(evo_rows),
        "self_evolution_event_types": sorted({r.get("event") for r in evo_rows}),
        "self_evolution_adopted": len(evo_adopted),
        "self_evolution_adoption_basis_violations": evo_basis_bad,
        "self_evolution_vendor_calls": sum(1 for r in evo_rows if r.get("event") == "EVO_VENDOR_CALL"),
        "self_evolution_experience": sum(1 for r in evo_rows if r.get("event") == "EVO_EXPERIENCE"),
        "self_evolution_rollback_proposals": sum(
            1 for r in evo_rows if r.get("event") == "EVO_ROLLBACK_PROPOSAL"),
        "scheduled_quota_executed_rows": len(hb_scheduled),
        "real_pair_control_verified_events": sum(
            1 for r in rsi_rows if r.get("real_pair_control_verified") is True),
        "real_drive_violations": sorted(set(real_drive_violations) | set(evo_basis_bad)),
        "harness_loop_attribution_events": len(loop_rows),
        "harness_loop_six_field_violations": len(loop_six_bad),
        "rsi_loop_events": len(rsi_loop_rows),
        "rsi_loop_six_field_violations": len(rsi_loop_six_bad),
        "deep_mechanism_events": len(deep_rows),
        "deep_mechanism_six_field_violations": len(deep_six_bad),
        "deep_mechanism_reference_violations": len(deep_ref_bad),
        "agent_handover_events": len(agent_rows),
        "agent_handover_six_field_violations": len(agent_six_bad),
        "agent_handover_mechanism_violations": len(agent_mech_bad),
        "agent_handover_board_violations": len(agent_board_bad),
        "all_ok": (not six_violations and not ablation_leak and not real_drive_violations
                   and not loop_six_bad and not rsi_loop_six_bad
                   and not deep_six_bad and not deep_ref_bad
                   and not agent_six_bad and not agent_mech_bad and not agent_board_bad),
        "evidence_scope": "ledger_posture_only_not_capability_evidence",
    }


def accept(pytest_log: Path | None = None) -> dict:
    """只读总验收（含判定三值六字段、旁车全景与权威快照一致性）。"""
    frozen = frozen_five_check()
    quick = quick_green()
    mv = run_local([sys.executable, "tools/release_manifest.py", "verify"])
    inv = live_invariants()
    boundary = verdict_boundary_check()
    managed = discover_managed_dirs()
    sidecars = sidecar_audit(*managed["all_sidecar_managed_dirs"])
    posture = historical_sidecar_posture()
    hi_posture = heuristic_infra_posture()
    audit_checks = {
        d: verify_audit(ROOT / d)["all_ok"]
        for d in managed["managed_dirs"]
        if _new_discipline_audit(ROOT / d) and (ROOT / d / "prereg.json").exists()
    }
    snap = json.loads((ROOT / "LIVE_STATE_SNAPSHOT.json").read_text(encoding="utf-8"))
    ledger = (ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8")
    rounds = [int(s) for s in re.findall(r"<!-- §4S(\d+)", ledger)]
    ledger_round = f"§4S{max(rounds)}" if rounds else None
    snap_ok = snap.get("live_round") == ledger_round
    progress = count_pytest_progress(pytest_log) if pytest_log else None
    collected_ok = progress is None or snap.get("tests_collected") == progress["collected"]
    # §4S833 按表自动巡检：有真实 pytest 结果时喂给 M1/M6，否则对应条目如实 NO_LIVE_INPUT
    from tools import agent_handover_board as AHB
    verify_ok = mv.get("rc") == 0
    quick_ok = quick.get("ok") is True
    handover_board = AHB.build_board(
        ROOT, tests_green=(progress["ok"] if progress else None),
        runtime_ok=(quick_ok and verify_ok), verify_ok=verify_ok,
        baseline_green=(quick_ok and verify_ok),
        block_count=AHB.consecutive_block_count(ROOT))
    hb_summary = AHB.compact(handover_board)
    hb_ok = (hb_summary["rows"] == 12 and hb_summary["auto_adopt_allowed"] is False
             and all(r.get("verdict") == "GAP_INCONCLUSIVE"
                     and r.get("auto_adopt_allowed") is False
                     and r.get("verdict_unchanged") is True
                     and r.get("enters_verdict") is False
                     for r in handover_board["rows"]))
    out = {
        "schema": "evolution_cycle_accept_v1",
        "frozen_all_ok": frozen["all_ok"], "quick_green": quick["ok"],
        "manifest_verify_ok": mv["rc"] == 0,
        "invariants": inv,
        "verdict_boundary": boundary,
        "sidecars": sidecars,
        "managed_audit_dirs": managed["managed_dirs"],
        "managed_audit_checks": audit_checks,
        "historical_sidecar_posture": posture,
        "heuristic_infra_posture": hi_posture,
        "tiers": managed["tiers"],
        "live_state_snapshot": {
            "round": snap.get("live_round"), "ledger_round": ledger_round,
            "tests_collected": snap.get("tests_collected"),
            "round_ok": snap_ok, "collected_ok": collected_ok},
        "pytest_progress": progress,
        "handover_board": hb_summary,
        "handover_board_ok": hb_ok,
    }
    out["all_ok"] = (out["frozen_all_ok"] and out["quick_green"]
                     and out["manifest_verify_ok"] and sidecars["ok"]
                     and posture["ok"]
        and all(audit_checks.values())
        and hi_posture["all_ok"]
        and boundary["all_ok"] and snap_ok and collected_ok and hb_ok
                     and (progress is None or progress["ok"]))
    return out


def init_audit(*, audit_dir: str, source_file: Path, authorization: str,
               probed_artifact: str, trigger: str,
               min_anchors: int = 20, max_anchors: int = 60,
               dry_run: bool = False) -> dict:
    """确定性生成分析前锁（anchors/baseline/prereg + 旁车）；不覆盖历史、不事后补锁。"""
    if not audit_dir.startswith("audit_"):
        raise CycleGuardError("审计目录须以 audit_ 开头")
    base = ROOT / audit_dir
    if base.exists():
        raise CycleGuardError(f"审计目录已存在，拒绝覆盖历史: {audit_dir}")
    if not source_file.exists() or not source_file.is_file():
        raise CycleGuardError(f"一手源文件不存在: {source_file}")
    if (ROOT / probed_artifact).exists():
        raise CycleGuardError(
            f"探针产物已存在，拒绝事后补锁（probe_file_exists_at_lock=false）: {probed_artifact}")
    if not _nonempty_str(authorization) or not _nonempty_str(trigger):
        raise CycleGuardError("授权原文与触发说明须为非空字符串")
    src_rel = str(source_file.relative_to(ROOT)) if source_file.is_relative_to(ROOT) else str(source_file)
    raw_src = source_file.read_text(encoding="utf-8", errors="ignore")
    anchors = []
    for line in raw_src.splitlines():
        s = line.strip()
        if not (24 <= len(s) <= 400):
            continue
        if re.fullmatch(r"[\d\s.,%+\-:×/()]+", s):
            continue
        if raw_src.count(s) != 1:
            continue
        anchors.append({"id": f"A{len(anchors) + 1:02d}", "file": src_rel,
                        "text": s, "sha256": sha256_bytes(s.encode("utf-8")),
                        "exact_unique": True})
        if len(anchors) >= max_anchors:
            break
    if len(anchors) < min_anchors:
        raise CycleGuardError(f"逐字节唯一锚点不足: {len(anchors)} < {min_anchors}")
    captured_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    auth_at = datetime.now(timezone(timedelta(hours=8))).strftime("%Y-%m-%d %H:%M:%S GMT+8")
    anchors_doc = {"schema": "evolution_cycle_anchors_v1", "count": len(anchors),
                   "all_passed": True, "source_sha256": sha256_file(source_file),
                   "purpose": "一手源逐字节唯一行锚点（取证用，不作为本仓门禁阈值）",
                   "anchors": anchors}
    baseline = {
        "schema": "evolution_cycle_audit_baseline_v1", "captured_at": captured_at,
        "authorization": authorization, "authorization_at": auth_at,
        "source_file": src_rel, "source_sha256": sha256_file(source_file),
        "anchors_count": len(anchors), "anchors_sha8": sha256_bytes(
            (json.dumps(anchors_doc, ensure_ascii=False, indent=2) + "\n").encode("utf-8"))[:8],
        "live_invariants": live_invariants(), "frozen_five": FROZEN_EXPECT,
        "verdict_triplet": verdict_boundary_check()["triplet"],
    }
    prereg = {
        "schema": "implementation_prereg_v1_auto_init",
        "id": f"prereg_{audit_dir}", "captured_at": captured_at,
        "authorization_verbatim": authorization, "authorization_at": auth_at,
        "trigger": trigger, "probe_file_exists_at_lock": False,
        "probed_artifact": probed_artifact,
        "first_hand_baseline": f"{audit_dir}/baseline.json",
        "anchors_sha8": baseline["anchors_sha8"],
        "no_external_number_absorption": True,
        "evidence_scope": "structural_audit_and_discipline_borrowing_not_capability_evidence",
        "anti_loosening": ("全部精确相等零容差；不改冻结五件套、不翻 verdict、不改判据、"
                           "不动 kernel、不编译门禁、不进 verdict、不 consumed、不自封 L3/L5、不推送"),
        "boundary": {"no_gate_compilation": True, "no_verdict_flip": True,
                     "no_frozen_baseline_change": True,
                     "no_push_this_round_accumulate_batch": True, "kernel_no_network": True},
        "six_fields_boundary": SIX_FIELDS_EXPECT,
    }
    payload = {
        "schema": "evolution_cycle_init_audit_v1", "dry_run": dry_run,
        "audit_dir": audit_dir, "source_file": src_rel,
        "source_sha256": sha256_file(source_file),
        "anchors_count": len(anchors), "anchors_sha8": baseline["anchors_sha8"],
        "probed_artifact": probed_artifact, "probe_file_exists_at_lock": False,
        "documents": {"anchors.json": anchors_doc, "baseline.json": baseline,
                      "prereg.json": prereg},
    }
    if dry_run:
        payload["result"] = "DRY_RUN_NO_WRITE"
        return payload
    base.mkdir(parents=False)
    for name, obj in payload["documents"].items():
        p = base / name
        _atomic_write(p, json.dumps(obj, ensure_ascii=False, indent=2) + "\n")
        _write_sidecar(p)
    payload["result"] = "INIT_AUDIT_LOCKED"
    return payload


def ledger_append(*, section: str, title: str, body_file: Path,
                  dry_run: bool = False) -> dict:
    """append-only 账本追加：章节号严格递增 + 冻结前 2400 行字节守卫 + 纯追加校验。"""
    m = re.fullmatch(r"§4S(\d+)", section)
    if not m or not _nonempty_str(title):
        raise CycleGuardError(f"章节号/标题格式非法: {section} / {title}")
    sec_no = int(m.group(1))
    if not frozen_five_check()["all_ok"]:
        raise CycleGuardError("冻结五件套非绿，账本追加拒")
    hp = ROOT / "SESSION_HANDOFF.md"
    raw = hp.read_text(encoding="utf-8")
    existing = [int(s) for s in re.findall(r"<!-- §4S(\d+)", raw)]
    if sec_no <= max(existing):
        raise CycleGuardError(f"章节号未严格递增: {section} <= §4S{max(existing)}，拒")
    body = body_file.read_text(encoding="utf-8")
    if not body.strip() or not body.endswith("\n") or "<!-- §4S" in body:
        raise CycleGuardError("账本追加体须非空、以换行结尾且不得含历史章节标记")
    block = f"\n<!-- {section} -->\n## {section} {title}\n\n{body}"
    updated = raw + block
    if not updated.startswith(raw) or updated[len(raw):] != block:
        raise CycleGuardError("账本追加非纯追加，拒")
    with hp.open("rb") as fh:
        head = b"".join(fh.readline() for _ in range(HANDOFF_FROZEN_LINES))
    if hashlib.sha256(head).hexdigest()[:8] != HANDOFF_FROZEN_SHA:
        raise CycleGuardError("账本前 2400 行冻结 SHA 漂移，拒")
    out = {
        "schema": "evolution_cycle_ledger_append_v1", "dry_run": dry_run,
        "section": section, "title": title, "previous_max": f"§4S{max(existing)}",
        "old_bytes": len(raw.encode("utf-8")), "new_bytes": len(updated.encode("utf-8")),
        "appended_sha256": sha256_bytes(block.encode("utf-8")),
        "frozen_head_sha8": HANDOFF_FROZEN_SHA,
        "result": "DRY_RUN_NO_WRITE" if dry_run else "LEDGER_APPENDED",
    }
    if not dry_run:
        _atomic_write(hp, updated)
        if not frozen_five_check()["all_ok"]:
            raise CycleGuardError("追加后冻结五件套失配，拒")
    return out


def finalize(pytest_log: Path | None = None, *, run_pytest: bool = True,
             receipt_path: Path | None = None) -> dict:
    """一键收尾：快照/文档统计→manifest→全量 pytest→count-pytest→accept。

    任一步守卫失败即中止；前置核验历史目录旁车补录姿态；不推送、不编译门禁、不进 verdict。
    """
    if pytest_log is not None:
        if pytest_log.parent != Path("/tmp") or not pytest_log.name.startswith("evolution_"):
            raise CycleGuardError("pytest 日志路径须为 /tmp/evolution_*，拒任意路径写")
    if receipt_path is not None and receipt_path.parent != ROOT / HISTORICAL_ATTEST_DIR:
        raise CycleGuardError("finalize 回执路径须位于本轮受控审计目录，拒任意路径写")
    frozen = frozen_five_check()
    quick = quick_green()
    boundary = verdict_boundary_check()
    posture = historical_sidecar_posture()
    if not (frozen["all_ok"] and quick["ok"] and boundary["all_ok"] and posture["ok"]):
        raise CycleGuardError("finalize 前置冻结/quick/三值六字段/历史旁车姿态守卫非绿，拒")
    # §4S811 治理闭环前置硬守卫（只读）：历史提案回放不变量非绿即拒，绝不放宽
    gov_pre = governance_closeout_step(dry_run=True)
    if not gov_pre["all_ok"]:
        raise CycleGuardError(f"finalize 治理闭环前置守卫非绿，拒: {gov_pre['invariants']['checks']}")
    steps = []
    r = run_local([sys.executable, "build_readme_stats.py", "--write"])
    if r["rc"] != 0:
        raise CycleGuardError(f"快照/文档统计同步失败: {r['stderr'][-400:]}")
    steps.append({"step": "build_readme_stats", "sec": r["sec"], "rc": r["rc"]})
    r = run_local([sys.executable, "tools/release_manifest.py", "build"])
    if r["rc"] != 0:
        raise CycleGuardError(f"manifest 重建失败: {r['stderr'][-400:]}")
    steps.append({"step": "manifest_build", "sec": r["sec"], "rc": r["rc"]})
    progress = None
    if run_pytest:
        assert pytest_log is not None
        r = run_local([sys.executable, "-m", "pytest", "-qq", "--override-ini=addopts=",
                       "-p", "no:cacheprovider"], timeout=1800)
        _atomic_write(pytest_log, r["stdout"] + ("\n" + r["stderr"] if r["stderr"] else ""))
        steps.append({"step": "full_pytest", "sec": r["sec"], "rc": r["rc"]})
        if r["rc"] != 0:
            raise CycleGuardError(f"全量 pytest 非零退出 rc={r['rc']}，详见 {pytest_log}")
        try:
            progress = count_pytest_progress(pytest_log)
        except CycleGuardError as e:
            raise CycleGuardError(f"全量 pytest 日志精确统计失败: {e}") from e
        if not progress["ok"]:
            raise CycleGuardError(f"全量 pytest 含失败/致命行: {progress['fatal_lines'][:3]}")
    # §4S834 P1：finalize 用真实执行结果派生并提交 M1/M6/M7/M12 事件（不自动采纳）
    from tools import agent_handover_board as AHB
    _sec_no = max(int(x) for x in re.findall(r"<!-- §4S(\d+)",
                                             (ROOT / "SESSION_HANDOFF.md").read_text(encoding="utf-8")))
    # 仅在有真实 pytest 结果时提交结构化事件；run_pytest=False 无结果则不伪造
    if progress is not None:
        emit_res = AHB.emit_finalize_events(
            ROOT, progress=progress, quick_ok=quick["ok"], verify_ok=None,
            section="§4S%d" % _sec_no)
        steps.append({"step": "handover_emit", "events": len(emit_res["results"]),
                      "independent_rerun_ok": emit_res["independent_rerun_ok"]})
    acc = accept(pytest_log)
    steps.append({"step": "accept", "all_ok": acc["all_ok"]})
    if not acc["all_ok"]:
        raise CycleGuardError(f"finalize 总验收未通过: {acc}")
    # §4S811 治理闭环收口（写盘）：历史提案只读回放 → 归档裁定 → 不变量复核
    gov = governance_closeout_step()
    steps.append({"step": "governance_closeout", "all_ok": gov["all_ok"],
                  "events_appended": gov["events_appended"]})
    if not gov["all_ok"]:
        raise CycleGuardError(f"finalize 治理闭环收口未通过: {gov}")
    result = {
        "schema": "evolution_cycle_finalize_v1", "steps": steps,
        "pytest_progress": progress, "accept": acc,
        "historical_sidecar_posture": posture,
        "governance": gov,
        "result": "FINALIZE_ALL_OK",
        "boundary": {"no_push": True, "no_gate_compilation": True,
                     "no_verdict_flip": True, "kernel_no_network": True},
    }
    if receipt_path is not None:
        _atomic_write(receipt_path, json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        _write_sidecar(receipt_path)
    return result


def doctor() -> dict:
    """只读全景体检：受管目录 + 历史未受管/旁车缺口如实报告（不把没查到说成没有）。"""
    frozen = frozen_five_check()
    boundary = verdict_boundary_check()
    inv = live_invariants()
    quick = quick_green()
    mv = run_local([sys.executable, "tools/release_manifest.py", "verify"])
    managed = discover_managed_dirs()
    sidecars = sidecar_audit(*managed["all_sidecar_managed_dirs"])
    posture = historical_sidecar_posture()
    audit_checks = {
        d: verify_audit(ROOT / d)["all_ok"]
        for d in managed["managed_dirs"]
        if _new_discipline_audit(ROOT / d) and (ROOT / d / "prereg.json").exists()
    }
    managed_set = set(managed["managed_dirs"])
    historical_gaps = []
    for d in sorted(p for p in ROOT.iterdir() if p.is_dir() and p.name.startswith("audit_")):
        js = list(d.glob("*.json"))
        sp = sidecar_pairs(d.name)
        gaps = []
        if sp["missing"]:
            gaps.append(f"missing_sidecars={len(sp['missing'])}")
        if sp["mismatch"]:
            gaps.append(f"mismatched_sidecars={sp['mismatch']}")
        if (d / "anchors.json").exists() and not _new_discipline_audit(d):
            gaps.append("legacy_anchor_schema")
        if not gaps and d.name in managed_set:
            continue
        if gaps:
            historical_gaps.append({"dir": d.name, "managed": d.name in managed_set,
                                    "json_count": len(js), "gaps": gaps})
    snap = json.loads((ROOT / "LIVE_STATE_SNAPSHOT.json").read_text(encoding="utf-8"))
    return {
        "schema": "evolution_cycle_doctor_v1",
        "frozen_all_ok": frozen["all_ok"], "quick_green": quick["ok"],
        "manifest_verify_ok": mv["rc"] == 0,
        "verdict_boundary": boundary, "invariants": inv,
        "managed": managed, "sidecars": sidecars, "managed_audit_checks": audit_checks,
        "historical_sidecar_posture": posture,
        "historical_gaps": historical_gaps,
        "historical_gaps_count": len(historical_gaps),
        "sidecar_gaps_count": sum(1 for g in historical_gaps
                                  if any(x.startswith("missing_sidecars=") for x in g["gaps"])),
        "legacy_anchor_schema_count": sum(1 for g in historical_gaps
                                          if "legacy_anchor_schema" in g["gaps"]),
        "live_state_snapshot": {"round": snap.get("live_round"),
                                "tests_collected": snap.get("tests_collected")},
        "all_ok": (frozen["all_ok"] and quick["ok"] and mv["rc"] == 0
                   and boundary["all_ok"] and sidecars["ok"] and posture["ok"]
                   and all(audit_checks.values())),
        "evidence_scope": "structural_health_check_not_verdict",
    }


def metrics(write: bool = False) -> dict:
    """运能度量与自证留痕（旁车单调不倒退，不声称能力判定）。"""
    inv = live_invariants()
    managed = discover_managed_dirs()
    sidecars = sidecar_audit(*managed["all_sidecar_managed_dirs"])
    d = doctor()
    q = quick_green()
    out = {
        "schema": "evolution_cycle_metrics_v1",
        "captured_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "audit_dirs_total": len([p for p in ROOT.iterdir()
                                 if p.is_dir() and p.name.startswith("audit_")]),
        "managed_dirs": len(managed["managed_dirs"]),
        "tier1_managed_dirs": managed["tiers"]["tier1"],
        "tier2_historical_dirs": managed["tiers"]["tier2"],
        "auto_discovered": len(managed["auto_discovered"]),
        "sidecars_checked": sidecars["checked"],
        "sidecars_floor": sidecars["min_required"],
        "historical_gaps_count": d["historical_gaps_count"],
        "sidecar_gaps_count": d["sidecar_gaps_count"],
        "legacy_anchor_schema_count": d["legacy_anchor_schema_count"],
        "historical_sidecar_posture_ok": d["historical_sidecar_posture"]["ok"],
        "manifest_files": json.loads((ROOT / "RELEASE_MANIFEST.json").read_text(
            encoding="utf-8")).get("file_count"),
        "tests_collected": json.loads((ROOT / "LIVE_STATE_SNAPSHOT.json").read_text(
            encoding="utf-8")).get("tests_collected"),
        "invariants": inv,
        "timings_sec": {"status_quick": q["sec"]},
        "whitelisted_commands": len(ALLOWED_COMMANDS),
        "subcommands": 12,
        "doctor_all_ok": d["all_ok"],
        "boundary": {"no_push": True, "no_gate_compilation": True,
                     "no_verdict_flip": True, "kernel_no_network": True},
    }
    if write:
        p = ROOT / MANAGED_REGISTRY
        reg = _managed_registry()
        old_floor = int(reg.get("sidecars_floor", MIN_SIDECARS))
        floor = max(MIN_SIDECARS, sidecars["checked"])
        if old_floor > floor or old_floor > sidecars["min_required"]:
            raise CycleGuardError("旁车基线倒退，拒")
        reg_out = {
            "schema": "evolution_cycle_managed_registry_v1",
            "managed_dirs": managed["managed_dirs"],
            "sidecars_floor": floor,
            "updated_at": out["captured_at"],
            "note": ("Tier-1 新纪律受管自动发现；Tier-2 历史旁车完整目录由 doctor 如实列出，"
                     "不回改历史主产物；§4S806 用户裁定对齐唯一冲突旁车后无冲突隔离"),
        }
        _atomic_write(p, json.dumps(reg_out, ensure_ascii=False, indent=2) + "\n")
        _write_sidecar(p)
        prev_mp = ROOT / "audit_self_evolution_ops_20261226" / "metrics.json"
        if prev_mp.exists():
            prev = json.loads(prev_mp.read_text(encoding="utf-8"))
            if int(prev.get("sidecars_checked", 0)) > out["sidecars_checked"]:
                raise CycleGuardError("运能旁车覆盖倒退，拒")
        mp = ROOT / HISTORICAL_ATTEST_DIR / "metrics.json"
        if mp.parent != ROOT / HISTORICAL_ATTEST_DIR:
            raise CycleGuardError("运能度量落盘路径越界，拒")
        _atomic_write(mp, json.dumps(out, ensure_ascii=False, indent=2) + "\n")
        _write_sidecar(mp)
        out["written"] = [MANAGED_REGISTRY, HISTORICAL_ATTEST_DIR + "/metrics.json"]
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description="自进化循环执行器（只读画像/计划 + 守卫下精确同步）")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("probe", help="只读现场画像")
    p_plan = sub.add_parser("plan", help="只读生成精确同步计划")
    p_plan.add_argument("--section", required=True)
    p_plan.add_argument("--trigger", required=True)
    p_plan.add_argument("--authorization", required=True)
    p_plan.add_argument("--out", help="可选落盘路径；缺省仅 stdout")
    p_sync = sub.add_parser("sync", help="守卫下精确同步 + E1 验收")
    p_sync.add_argument("--plan", required=True)
    p_sync.add_argument("--dry-run", action="store_true")
    p_acc = sub.add_parser("accept", help="只读总验收")
    p_acc.add_argument("--pytest-log")
    p_cnt = sub.add_parser("count-pytest", help="精确统计 -qq 日志进度行")
    p_cnt.add_argument("--log", required=True)
    p_va = sub.add_parser("verify-audit", help="只读核验审计目录锚点/旁车/前锁")
    p_va.add_argument("--dir", required=True)
    p_ia = sub.add_parser("init-audit", help="确定性生成分析前锁（锚点/基线/prereg + 旁车）")
    p_ia.add_argument("--dir", required=True)
    p_ia.add_argument("--source", required=True)
    p_ia.add_argument("--authorization", required=True)
    p_ia.add_argument("--probed-artifact", required=True)
    p_ia.add_argument("--trigger", required=True)
    p_ia.add_argument("--dry-run", action="store_true")
    p_la = sub.add_parser("ledger-append", help="章节号严格递增 + 冻结前 2400 行守卫下的纯追加账本")
    p_la.add_argument("--section", required=True)
    p_la.add_argument("--title", required=True)
    p_la.add_argument("--body-file", required=True)
    p_la.add_argument("--dry-run", action="store_true")
    p_fin = sub.add_parser("finalize", help="一键收尾（快照/文档统计→manifest→全量 pytest→accept）")
    p_fin.add_argument("--pytest-log", required=True)
    p_fin.add_argument("--no-pytest", action="store_true")
    p_fin.add_argument("--receipt", help="可选：回执落盘至本轮受控审计目录")
    sub.add_parser("doctor", help="只读全景体检（含历史未受管目录旁车缺口如实报告）")
    p_met = sub.add_parser("metrics", help="只读运能度量并可落盘留痕")
    p_met.add_argument("--write", action="store_true")
    p_att = sub.add_parser("attest-historical", help="只读主产物、补录历史审计目录缺失旁车")
    p_att.add_argument("--dry-run", action="store_true")

    args = ap.parse_args()
    try:
        if args.cmd == "probe":
            result = probe()
            if not (result["verdict_triplet_ok"] and result["six_fields_ok"]):
                raise CycleGuardError("判定三值/六字段治理边界现场核验失败，拒")
        elif args.cmd == "plan":
            result = build_plan(section=args.section, trigger=args.trigger,
                                authorization=args.authorization)
            if args.out:
                _atomic_write(Path(args.out), json.dumps(result, ensure_ascii=False, indent=2) + "\n")
        elif args.cmd == "sync":
            result = sync(Path(args.plan), dry_run=args.dry_run)
        elif args.cmd == "accept":
            result = accept(Path(args.pytest_log) if args.pytest_log else None)
        elif args.cmd == "count-pytest":
            result = count_pytest_progress(Path(args.log))
        elif args.cmd == "verify-audit":
            result = verify_audit(Path(args.dir))
        elif args.cmd == "init-audit":
            result = init_audit(audit_dir=args.dir, source_file=Path(args.source),
                                authorization=args.authorization,
                                probed_artifact=args.probed_artifact,
                                trigger=args.trigger, dry_run=args.dry_run)
        elif args.cmd == "ledger-append":
            result = ledger_append(section=args.section, title=args.title,
                                   body_file=Path(args.body_file), dry_run=args.dry_run)
        elif args.cmd == "finalize":
            result = finalize(Path(args.pytest_log), run_pytest=not args.no_pytest,
                              receipt_path=Path(args.receipt) if args.receipt else None)
        elif args.cmd == "attest-historical":
            result = attest_historical(dry_run=args.dry_run)
        elif args.cmd == "doctor":
            result = doctor()
        elif args.cmd == "metrics":
            result = metrics(write=args.write)
        else:
            raise CycleGuardError("未知子命令")
    except CycleGuardError as e:
        print(f"CYCLE_GUARD_REJECT: {e}", file=sys.stderr)
        return 2
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if args.cmd in ("accept", "verify-audit", "doctor") and not result["all_ok"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
