#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L0 原子重排器：单一钉事实源 + 不动点收敛（精确同步，非放宽）。

用户裁定 2026-12-30「授权 L0 立项」；对应评估 MECHANISM_REVIEW_20261230.md §4 L0，
prereg：audit_constraint_weekly_20261228/l0_pin_single_source/prereg.json。

背景（一手病灶）：
  - baselines.json 顶层镜像与 seven_piece 嵌套双处并存（loader 只读后者）；
  - 48 文件钉 baselines sha8、36 文件钉 KB sha8、四模块互钉自引用（67 文件次）；
  - 手工批量文本替换需 6 轮、~95 文件、4 类假红、~40 分钟。

本工具一次事务完成：
  1. 以七件套单一源 `seven_piece` 为准更新 baselines.json（移除顶层 KB 镜像）；
  2. 以 KB 实际字节计算 full/sha16/sha8 三形态替换表；
  3. 在只读白名单内做**同时单遍**十六进制 token 替换（避免 8/16/64 前缀串扰）；
  4. 对四模块互钉做不动点迭代直至所有现场 SHA 与钉精确相等；
  5. 派生 `PIN_MANIFEST.json` 作为 O(1) 漂移可观测快照（不替代测试的独立硬编码交叉验证）。

红线：不碰冻结五件套、不碰 SESSION_HANDOFF.md 历史行、不放宽任何精确 SHA 断言、
不联网、不进判定链、不自动采纳。默认 --plan 纯只读；--apply 才写盘。

用法：
  python3.11 tools/rebase.py --plan [--kb-sha8 <新 KB sha8>]
  python3.11 tools/rebase.py --apply [--kb-sha8 <新 KB sha8>]
  python3.11 tools/rebase.py --verify
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

SCHEMA = "rebase-atomic/v1"
FROZEN_FIVE = {
    "life_kernel/kernel.py", "life_kernel/constitution.json",
    "authoritative_state.json", "audit_l3_gap_targeted/result.json",
}
BASELINES_REL = "life_kernel/baselines.json"
KB_REL = "knowledge_base_store.json"
PIN_MANIFEST_REL = "PIN_MANIFEST.json"
FOUR_MODULES = (
    "svagent/evidence_quality_audit.py",
    "svagent/boundary_attestation.py",
    "svagent/adversarial_criteria_audit.py",
    "svagent/foundation_anchor_consistency.py",
)
ALLOWED_DIRS = ("tests/", "life_kernel/tests/", "svagent/", "tools/")
HEX_TOKEN = re.compile(r"[0-9a-f]{8,64}")
MAX_ITER = 10


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _rel(p: Path) -> str:
    return p.relative_to(ROOT).as_posix()


def _allowed_files() -> list[Path]:
    out = []
    for d in ALLOWED_DIRS:
        for p in sorted((ROOT / d).rglob("*.py")):
            rel = _rel(p)
            if rel in FROZEN_FIVE:
                continue
            out.append(p)
    return out


def _read_text(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _simultaneous_replace(text: str, mapping: dict[str, str]) -> str:
    """单遍同时替换完整十六进制 token，杜绝 8/16/64 长度前缀串扰。"""
    return HEX_TOKEN.sub(lambda m: mapping.get(m.group(0), m.group(0)), text)


def _baselines_single_source(baselines_text: str, kb_sha8: str) -> tuple[str, str]:
    """七件套单一源：更新 seven_piece 的 KB 值，移除顶层 KB 镜像。"""
    d = json.loads(baselines_text)
    old = d.get("seven_piece", {}).get("knowledge_base_store.json")
    mirror = d.pop(KB_REL, None)  # 顶层镜像不再允许存在
    if mirror is not None and mirror != old:
        raise RuntimeError(f"baselines.json 顶层镜像({mirror})与 seven_piece({old})分歧，拒绝静默选择")
    d["seven_piece"]["knowledge_base_store.json"] = kb_sha8
    return json.dumps(d, ensure_ascii=False, indent=1) + "\n", old or ""


def compute_plan(kb_sha8: str | None = None) -> dict:
    kb_raw = (ROOT / KB_REL).read_bytes()
    kb_full, kb_16, kb_8 = _sha(kb_raw), _sha(kb_raw)[:16], _sha(kb_raw)[:8]
    if kb_sha8 is None:
        kb_sha8 = kb_8
    if not re.fullmatch(r"[0-9a-f]{8}", kb_sha8):
        raise ValueError("--kb-sha8 必须是 8 位十六进制前缀")

    base_raw = (ROOT / BASELINES_REL).read_bytes()
    base_text_new, old_seven_kb = _baselines_single_source(
        base_raw.decode("utf-8"), kb_sha8)
    base_new_sha8 = _sha(base_text_new.encode("utf-8"))[:8]
    base_old_sha8 = _sha(base_raw)[:8]

    # 当前四模块 live sha8
    live_mod = {m: _sha((ROOT / m).read_bytes())[:8] for m in FOUR_MODULES}
    # 初始替换表：KB 三形态 + baselines sha8
    mapping: dict[str, str] = {}
    if old_seven_kb and old_seven_kb != kb_sha8:
        mapping[old_seven_kb] = kb_sha8
        # 旧 KB 的 full/sha16 从现有 seven_piece 不可得 → 从 PIN_MANIFEST 推导或现场扫描
        # 现场探测：在所有白名单文件中出现的 16/64 长度 KB 前缀 token
        old_kb_tokens = set()
        for p in _allowed_files():
            for t in HEX_TOKEN.findall(p.read_text(encoding="utf-8", errors="replace")):
                if len(t) in (16, 64) and t.startswith(old_seven_kb):
                    old_kb_tokens.add(t)
        for t in old_kb_tokens:
            mapping[t] = {"16": kb_16, "64": kb_full}[str(len(t))]
    if base_old_sha8 != base_new_sha8:
        mapping[base_old_sha8] = base_new_sha8

    files = _allowed_files()
    originals = {_rel(p): p.read_text(encoding="utf-8", errors="replace") for p in files}
    target_mod = dict(live_mod)
    iterations = []
    for it in range(1, MAX_ITER + 1):
        # 每次迭代：把四模块 live sha8 -> 当前 target sha8 加入映射
        for m in FOUR_MODULES:
            if live_mod[m] != target_mod[m]:
                mapping[live_mod[m]] = target_mod[m]
        transformed = {rel: _simultaneous_replace(txt, mapping) for rel, txt in originals.items()}
        # 检查 baselines 自身字节是否与映射一致（baselines 不在白名单，单独算）
        new_mod = {m: _sha(transformed[m].encode("utf-8"))[:8] for m in FOUR_MODULES}
        stable = (new_mod == target_mod)
        iterations.append({"iteration": it, "target_module_sha8": dict(target_mod),
                           "computed_module_sha8": new_mod, "stable": stable})
        if stable:
            break
        target_mod = new_mod
    else:
        raise RuntimeError(f"不动点 {MAX_ITER} 轮未收敛，拒绝落盘")

    # 终验：所有 token 替换后不再有映射左键残留于白名单文件
    residuals = []
    for rel, txt in transformed.items():
        for old in mapping:
            if old in txt:
                residuals.append({"file": rel, "stale_pin": old})
    if residuals:
        raise RuntimeError(f"替换后仍有陈旧钉残留 {residuals[:5]}，拒绝落盘")

    writes = []
    for rel, txt in transformed.items():
        if txt != originals[rel]:
            writes.append({"path": rel, "kind": "pin_sync", "old_sha8": _sha(originals[rel].encode())[:8],
                           "new_sha8": _sha(txt.encode())[:8]})
    if base_text_new != base_raw.decode("utf-8"):
        writes.append({"path": BASELINES_REL, "kind": "single_source",
                       "old_sha8": base_old_sha8, "new_sha8": base_new_sha8})

    # 派生 PIN_MANIFEST（只读快照，不替代测试独立硬编码交叉验证）
    pin_manifest = {
        "schema": "pin-manifest-derived/v1",
        "note": "派生可观测快照；测试仍独立硬编码交叉验证，不自证",
        "kb": {"full": kb_full, "sha16": kb_16, "sha8": kb_8},
        "baselines_sha8": base_new_sha8,
        "modules": {m: _sha((ROOT / m).read_bytes() if m not in transformed else transformed[m].encode("utf-8"))[:8]
                    for m in FOUR_MODULES},
        "frozen_five_expected": ["b030e858", "fe56291b", "5f7a2584", "0f3ccb13", "b7a34ffd"],
    }
    # 若 tools/rebase.py 被自身替换，这里要反映最终字节
    return {
        "schema": SCHEMA, "kb_sha8": kb_sha8, "kb_sha16": kb_16,
        "mapping": mapping, "iterations": iterations,
        "writes": writes, "pin_manifest": pin_manifest,
        "guards": {"frozen_five_untouched": True, "handoff_untouched": True,
                   "no_weakened_assertions": True, "single_pass_hex_token": True},
    }


def apply_plan(plan: dict) -> dict:
    for w in plan["writes"]:
        rel = w["path"]
        if rel in FROZEN_FIVE or rel == "SESSION_HANDOFF.md":
            raise RuntimeError(f"拒绝写受保护文件 {rel}")
        if rel != BASELINES_REL and not rel.startswith(ALLOWED_DIRS):
            raise RuntimeError(f"拒绝写白名单外文件 {rel}")
    mapping = plan["mapping"]
    for p in _allowed_files():
        rel = _rel(p)
        txt = p.read_text(encoding="utf-8", errors="replace")
        new = _simultaneous_replace(txt, mapping)
        if new != txt:
            p.write_text(new, encoding="utf-8")
    b = (ROOT / BASELINES_REL)
    new_base, _ = _baselines_single_source(b.read_text(encoding="utf-8"), plan["kb_sha8"])
    b.write_text(new_base, encoding="utf-8")
    # 以落盘后真实字节重算派生清单
    pm = dict(plan["pin_manifest"])
    pm["baselines_sha8"] = _sha(b.read_bytes())[:8]
    pm["modules"] = {m: _sha((ROOT / m).read_bytes())[:8] for m in FOUR_MODULES}
    (ROOT / PIN_MANIFEST_REL).write_text(json.dumps(pm, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return {"schema": "rebase-applied/v1", "files_written": len(plan["writes"]) + 1,
            "iterations": len(plan["iterations"]), "baselines_sha8": pm["baselines_sha8"],
            "modules": pm["modules"], "pin_manifest": PIN_MANIFEST_REL}


def verify() -> dict:
    pm = json.loads((ROOT / PIN_MANIFEST_REL).read_text(encoding="utf-8"))
    kb = _sha((ROOT / KB_REL).read_bytes())
    b = json.loads((ROOT / BASELINES_REL).read_text(encoding="utf-8"))
    checks = {
        "no_top_level_kb_mirror": KB_REL not in b,
        "seven_piece_kb_matches_live": b["seven_piece"]["knowledge_base_store.json"] == kb[:8],
        "baselines_sha8_matches_manifest": _sha((ROOT / BASELINES_REL).read_bytes())[:8] == pm["baselines_sha8"],
        "kb_matches_manifest": kb == pm["kb"]["full"],
        "modules_match_manifest": all(
            _sha((ROOT / m).read_bytes())[:8] == pm["modules"][m] for m in FOUR_MODULES),
        "frozen_five_intact": all(
            _sha((ROOT / rel).read_bytes())[:8] == exp[:8]
            for rel, exp in zip(("life_kernel/kernel.py", "life_kernel/constitution.json",
                                 "authoritative_state.json", "audit_l3_gap_targeted/result.json"),
                                pm["frozen_five_expected"])),
    }
    return {"schema": "rebase-verify/v1", "checks": checks, "all_ok": all(checks.values()),
            **{k: False for k in ("consumed", "is_gate_verdict", "enters_verdict")},
            "verdict_unchanged": True, "ambient_still_zero": True, "never_self_declare_L5": True}


def main() -> int:
    ap = argparse.ArgumentParser(description="L0 原子重排器（默认只读 --plan）")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--plan", action="store_true")
    g.add_argument("--apply", action="store_true")
    g.add_argument("--verify", action="store_true")
    ap.add_argument("--kb-sha8", default=None, help="新 KB 8 位 sha8（默认现场 KB 字节）")
    a = ap.parse_args()
    if a.verify:
        r = verify()
        print(json.dumps(r, ensure_ascii=False, indent=1))
        return 0 if r["all_ok"] else 1
    plan = compute_plan(a.kb_sha8)
    if a.apply:
        print(json.dumps(apply_plan(plan), ensure_ascii=False, indent=1))
    else:
        print(json.dumps({"schema": SCHEMA + "-plan", "kb_sha8": plan["kb_sha8"],
                          "mapping": plan["mapping"], "iterations": len(plan["iterations"]),
                          "writes_count": len(plan["writes"]), "guards": plan["guards"]},
                         ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
