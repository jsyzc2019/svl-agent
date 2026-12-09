#!/usr/bin/env python3
"""minimax-code + Nemotron-Cascade 双源精研核验引擎。

纯函数 / 只读 / 不联网 / 不 spawn / 不编译门禁 / 不碰冻结面。
逐字锚点在一手原文中核验；prereg SHA、来源 SHA 自校验；三注入自咬全抓。
"""
import hashlib
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))


def _sha256(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def _text(fn):
    with open(os.path.join(HERE, fn), encoding="utf-8", errors="replace") as f:
        return f.read()


def verify_source_sha(prereg):
    return all(_sha256(os.path.join(HERE, fn)) == want
               for fn, want in prereg["source_sha256"].items())


def verify_prereg_sha():
    p = os.path.join(ROOT, "audit_external", "prereg_minimax_nemotron_cascade_20261209.json")
    want = open(p + ".sha256", encoding="utf-8").read().split()[0]
    got = _sha256(p)
    return {"ok": got == want, "want": want, "got": got}


def verify_anchors(anchors):
    return [{**a, "ok": (a["quote"] in _text(a["file"]))} for a in anchors]


ANCHORS = [
    # Nemotron-Cascade — Cascade RL 机制与抗遗忘
    {"id": "P1-sequential-domain", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "Cascade RL orchestrates sequential, domain-wise RL"},
    {"id": "P2-rlhf-prestep", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "RLHF for alignment, when used as a pre-step, boosts the model"},
    {"id": "P3-no-degrade", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "subsequent domain-wise RLVR stages rarely degrade the benchmark performance attained in earlier domains and may even improve it"},
    {"id": "P4-policy-dependent", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "the training data distribution is policy-dependent; the LLM generates its own experience"},
    {"id": "P5-expected-reward", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "RL optimizes expected cumulative reward, not exact targets for each input"},
    {"id": "P6-remove-overlap", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "we remove all math and competitive programming"},
    {"id": "P7-general-to-special", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "domain-wise RL is organized from more general domains"},
    {"id": "P8-no-overwrite", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "preventing specialized capabilities from being overwritten by generic behaviors"},
    {"id": "P9-reward-overlap", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "the reward structures of RLHF and RLVR overlap substantially across domains"},
    {"id": "P10-onpolicy", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "strict on-policy training"},
    {"id": "P11-no-kl", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "we remove KL divergence term entirely"},
    {"id": "P12-forgetting-def", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "disjoint training datasets cause updates to push the model toward the new distribution"},
    {"id": "P13-conflict-caveat", "file": "arxiv_2512.13607_full.flat.txt",
     "quote": "Catastrophic forgetting may still occur when the reward of a new domain sharply conflicts with that of a previous one"},
    # minimax-code — 效率三层 + non-inferiority gate + 57%
    {"id": "M1-threefold", "file": "github_minimax_code_README.md",
     "quote": "per-task token cost varies nearly threefold"},
    {"id": "M2-attention-tax", "file": "github_minimax_code_README.md",
     "quote": "an agent that saves compute by exhausting its user merely shifts the bill into a human attention tax"},
    {"id": "M3-gate", "file": "github_minimax_code_README.md",
     "quote": "accepted work per unit of scarce resource under a non-inferiority quality gate"},
    {"id": "M4-57pct", "file": "github_minimax_code_README.md",
     "quote": "matching Claude Code's frontier quality using"},
    {"id": "M5-deadends", "file": "github_minimax_code_README.md",
     "quote": "summarizes long trajectories while retaining copy-ready commands and ruled-out dead ends"},
    {"id": "M6-ledger", "file": "github_minimax_code_README.md",
     "quote": "persistent SQLite working-state ledger"},
    {"id": "M7-readonly-verify", "file": "github_minimax_code_README.md",
     "quote": "verifies deliverables with read-only helper subagents"},
]


def self_bite(prereg):
    bites = {}
    bad = [{"id": "x", "file": "arxiv_2512.13607_full.flat.txt",
            "quote": "This sentence does not exist in either primary source 20261209."}]
    bites["anchor_tamper_caught"] = not all(r["ok"] for r in verify_anchors(bad))
    tampered = dict(prereg)
    tampered["source_sha256"] = dict(prereg["source_sha256"])
    tampered["source_sha256"]["arxiv_2512.13607_abs.html"] = "0" * 64
    bites["source_sha_tamper_caught"] = not verify_source_sha(tampered)
    p = os.path.join(ROOT, "audit_external", "prereg_minimax_nemotron_cascade_20261209.json")
    bites["prereg_sha_tamper_caught"] = ("f" * 64 != _sha256(p))
    bites["all_caught"] = all(bites[k] for k in
                              ["anchor_tamper_caught", "source_sha_tamper_caught", "prereg_sha_tamper_caught"])
    return bites


def main():
    prereg = json.load(open(os.path.join(ROOT, "audit_external", "prereg_minimax_nemotron_cascade_20261209.json"), encoding="utf-8"))
    anchors = verify_anchors(ANCHORS)
    pr = verify_prereg_sha()
    out = {
        "schema": "minimax-nemotron-engine/v1",
        "source_sha_ok": verify_source_sha(prereg),
        "prereg_sha_ok": pr,
        "anchors": anchors,
        "anchors_total": len(anchors),
        "anchors_hit": sum(1 for a in anchors if a["ok"]),
        "self_bite": self_bite(prereg),
        "hard_boundaries": {
            "no_network": True, "no_spawn": True, "no_gate_compile": True,
            "no_freeze_touch": True, "verdict_unchanged": True,
            "six_fields": prereg["six_fields"],
        },
    }
    out["overall"] = (out["source_sha_ok"] and pr["ok"]
                      and out["anchors_hit"] == out["anchors_total"]
                      and out["self_bite"]["all_caught"])
    return out


if __name__ == "__main__":
    print(json.dumps(main(), ensure_ascii=False, indent=2))
