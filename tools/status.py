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
  python3.11 tools/status.py --sop <环节>  # 分环节规范卡（fetch/improve/code/chain/test/accept/push 或 agent/skill/memo/error）
  python3.11 tools/status.py --stages   # 全流程七环节 + 四类规范一览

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
    all_ok = frozen_ok and verdict["verdict_ok"] and auth_ok and manifest["ok"]

    detail = {
        "frozen": frozen, "frozen_ok": frozen_ok,
        "verdict": verdict, "authority": authority, "authority_ok": auth_ok,
        "manifest": manifest, "all_ok": all_ok,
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
              "status.py --sop skill", "准入≠校准≠退役三分离；flag 不进 verdict；负向自咬；不自封能力", "STANDARDS/SKILL.md"),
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


def main() -> int:
    ap = argparse.ArgumentParser(description="一屏权威态 + 秒级守卫")
    ap.add_argument("--quick", action="store_true", help="只跑核心守卫")
    ap.add_argument("--state", action="store_true", help="只打印权威态 JSON")
    ap.add_argument("--deep", action="store_true", help="打印全量 pytest 命令")
    ap.add_argument("--sop", nargs="?", const="all", metavar="环节", help="分环节规范卡（fetch/improve/code/chain/test/accept/push/agent/skill/memo/error/all）")
    ap.add_argument("--stages", action="store_true", help="全流程七环节 + 四类规范一览")
    args = ap.parse_args()

    if args.sop is not None:
        return _sop(args.sop)

    if args.stages:
        return _sop("all")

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
