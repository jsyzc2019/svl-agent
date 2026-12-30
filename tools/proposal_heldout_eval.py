#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""L4 提案真实差分评估脚手架（advisor-only，分析前锁 prereg 见同目录）。

病灶（一手）：evolution_proposals.jsonl 212 条全 proposed，0 条经真实差分验证——
「提案→验证→采纳」通路的验证环节不存在执行器。与既有先例
audit_skill_ablation26_20261228（真实 LLM 两臂消融）对齐，本脚手架把验证环节
建成确定性可重复的协议与折清单，缺的只是外部 LLM 凭据与算力。

机制（全部确定性纯函数，字节级可重复）：
  1. fold_assignment：按 item_id 稳定哈希把 212 条提案映射到 k 折（默认 4）；
  2. build_protocol：每折生成两臂协议（baseline=无提案上下文 / treatment=附
     mechanism 文本），held-out 验证任务池取自真实缺陷台账（shift_left_log
     的 defect 文本池，与折分配隔离）；
  3. protocol_digest：协议规范化 JSON 的 sha256，写进 prereg 对拍口径；
  4. execute：需要外部 LLM 凭据（仅内存）。无凭据如实报 needs_credentials，
     绝不伪造差分结果；结果零自动采纳，采纳须用户终局裁定（AGENTS.md §7.5）。

用法：
  python3.11 tools/proposal_heldout_eval.py plan [--folds 4] [--out <json>]
  python3.11 tools/proposal_heldout_eval.py execute --plan <json>   # 无凭据即如实报
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROPOSALS_REL = "life_kernel/data/evolution_proposals.jsonl"
SHIFT_LEFT_REL = "life_kernel/data/shift_left_log.jsonl"
SIX_FIELDS = {"verdict_unchanged": True, "consumed": False, "is_gate_verdict": False,
              "ambient_still_zero": True, "enters_verdict": False,
              "never_self_declare_L5": True}


def _stable_hash(text: str) -> int:
    return int.from_bytes(hashlib.sha256(text.encode("utf-8")).digest()[:8], "big")


def load_proposals(root: Path = ROOT) -> list[dict]:
    p = root / PROPOSALS_REL
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()]


def heldout_task_pool(root: Path = ROOT) -> list[dict]:
    """held-out 验证任务池：真实缺陷台账（shift_left defect 文本），与折分配隔离。"""
    p = root / SHIFT_LEFT_REL
    if not p.exists():
        return []
    pool = []
    for l in p.read_text(encoding="utf-8").splitlines():
        if not l.strip():
            continue
        row = json.loads(l)
        rec = row.get("record", row)
        defect = rec.get("defect") or row.get("check") or ""
        if defect:
            pool.append({"task_id": "SL-" + hashlib.sha256(defect.encode()).hexdigest()[:8],
                         "task_text": defect})
    return pool


def fold_assignment(proposals: list[dict], folds: int = 4) -> dict[str, list[str]]:
    """按 item_id 稳定哈希分折：同输入永远同折（字节级确定）。"""
    out: dict[str, list[str]] = {f"fold{i}": [] for i in range(folds)}
    for pr in proposals:
        idx = _stable_hash(pr["item_id"]) % folds
        out[f"fold{idx}"].append(pr["item_id"])
    return out


def build_protocol(proposals: list[dict], folds: int = 4, root: Path = ROOT) -> dict:
    fa = fold_assignment(proposals, folds)
    pool = heldout_task_pool(root)
    folds_out = []
    for fname in sorted(fa):
        ids = fa[fname]
        mech = {pr["item_id"]: pr["mechanism"] for pr in proposals if pr["item_id"] in ids}
        folds_out.append({
            "fold": fname,
            "proposal_ids": ids,
            "arms": {"baseline": "无提案上下文直接作答", "treatment": "附提案 mechanism 文本作答"},
            "mechanisms": mech,
        })
    protocol = {
        "schema": "proposal-heldout-protocol/v1",
        "proposals_total": len(proposals),
        "folds": folds,
        "fold_assignment": fa,
        "fold_details": folds_out,
        "heldout_task_pool": pool,
        "heldout_isolation_note": "任务池取自缺陷台账，与折分配独立；两臂仅差提案上下文",
        "adopter": "none (advisor-only; 采纳须用户终局裁定)",
        **SIX_FIELDS,
    }
    protocol["protocol_digest"] = hashlib.sha256(
        json.dumps(protocol, ensure_ascii=False, sort_keys=True).encode("utf-8")
    ).hexdigest()
    return protocol


def execute(plan_path: Path, credentials_env_key: str = "SVL_LLM_KEY") -> dict:
    """真差分执行器：需要凭据（仅内存）。无凭据如实报，不伪造结果。"""
    plan = json.loads(plan_path.read_text(encoding="utf-8"))
    import os
    key = os.environ.get(credentials_env_key)
    if not key:
        return {"schema": "proposal-heldout-execute/v1", "status": "needs_credentials",
                "credentials_env_key": credentials_env_key,
                "credential_boundary": "仅内存、不打印、不入仓（AGENTS.md §7.5）",
                "protocol_digest": plan.get("protocol_digest"),
                "note": "未执行任何差分；本结果不伪造、不自动采纳", **SIX_FIELDS}
    # 凭据就绪路径：两臂调用外部 LLM 由用户裁定授权后另行实施（本版不内置网络调用，
    # 避免未裁定先联网）；到达此分支同样如实报 awaiting_user_ruling。
    return {"schema": "proposal-heldout-execute/v1", "status": "awaiting_user_ruling",
            "note": "凭据在内存；真实两臂调用须用户裁定授权后实施", **SIX_FIELDS}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "execute"])
    ap.add_argument("--folds", type=int, default=4)
    ap.add_argument("--out", default=None)
    ap.add_argument("--plan", default=None)
    a = ap.parse_args()
    if a.cmd == "plan":
        r = build_protocol(load_proposals(), a.folds)
        text = json.dumps(r, ensure_ascii=False, indent=1)
        if a.out:
            Path(a.out).write_text(text + "\n", encoding="utf-8")
        else:
            print(text)
        return 0
    if not a.plan:
        print("execute 需要 --plan", file=sys.stderr)
        return 2
    print(json.dumps(execute(Path(a.plan)), ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
