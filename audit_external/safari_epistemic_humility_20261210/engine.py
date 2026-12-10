"""纸面同构裁决引擎：三命题外部一手锚点 ↔ 本仓内部锚点，双源交叉 + 三注入自咬。

只读；不联网；不改判据。一手出处 arXiv:2610.12360v1 abs 逐字（primary_anchors.json）。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

BASE = Path(__file__).resolve().parent
ROOT = BASE.parents[1]

anch = json.loads((BASE / "primary_anchors.json").read_text(encoding="utf-8"))
ABSTRACT = anch["sources"]["EH"]["abstract_verbatim"]
PREREG = json.loads((BASE / "prereg.json").read_text(encoding="utf-8"))


def _read(rel: str) -> str:
    p = ROOT / rel
    return p.read_text(encoding="utf-8") if p.exists() else ""


AGENTS = _read("AGENTS.md")
CONVENTIONS = _read("AGENT_CONVENTIONS.md")
ERROR = _read("STANDARDS/ERROR.md")
WORK = _read("WORK_ITEMS.md")


def ext(phrase: str) -> bool:
    return phrase in ABSTRACT


def internal(phrase: str, *texts: str) -> bool:
    return any(phrase in t for t in texts)


# ---- P1 EH≠准确率：识别但不上报 → 不得因准度高放行 ----
P1 = {
    "E1_accuracy_not_humility": ext("higher task accuracy does not necessarily correspond to greater epistemic humility"),
    "E2_recognize_not_communicate": ext("recognize conflicts during execution but do not communicate unresolved uncertainty in their incorrect final answers"),
    "I1_selfconsistency_not_effective": internal("自洽≠有效", AGENTS, CONVENTIONS, ERROR),
    "I2_never_self_declare_L5": internal("never_self_declare_L5", AGENTS),
}
# ---- P2 ISE 三维：早期识别须保持到终局 ----
P2 = {
    "E1_ise": ext("Identify, Solve, and Escalate (ISE)"),
    "E2_early_late": ext("detect conflicts in early steps of execution but fail to maintain or resolve them in later steps"),
    "I1_negative_selfbite": internal("负向自咬", ERROR, CONVENTIONS),
    "I2_gap_inconclusive": internal("GAP_INCONCLUSIVE", AGENTS),
}
# ---- P3 paired 双侧 + 改进代价如实披露 ----
P3 = {
    "E1_paired": ext("each paired with matched no-conflict controls"),
    "E2_tradeoff": ext("improve EH, but often at the cost of task accuracy"),
    "I1_bidirectional_threshold": internal("双向阈值", WORK, CONVENTIONS),
    "I2_paired": internal("paired", WORK, CONVENTIONS),
}

PROPS = {"P1": P1, "P2": P2, "P3": P3}
prop_results = {k: {"evidence": v, "n_ext": sum(1 for kk in v if kk.startswith("E")),
                    "n_int": sum(1 for kk in v if kk.startswith("I")),
                    "pass": all(v.values()) and sum(1 for kk in v if kk.startswith("E")) >= 2}
                for k, v in PROPS.items()}

# ---- SHA 自洽 ----
anchor_sha_ok = hashlib.sha256(ABSTRACT.encode()).hexdigest() == anch["sources"]["EH"]["sha256"]
prereg_sha_ok = hashlib.sha256(
    json.dumps({k: v for k, v in PREREG.items() if k != "sha256"},
               ensure_ascii=False, sort_keys=True).encode()).hexdigest() == PREREG["sha256"]

# ---- 三注入自咬：改一个字/词，对应锚点必须 miss ----
inject = {
    "I_accuracy_word": ext("higher task accuracy IS ALWAYS equal to greater epistemic humility") is False,
    "I_ise_word": ext("Identify, Solve, and OBFUSCATE (ISE)") is False,
    "I_paired_word": ext("each paired with UNMATCHED conflict-ONLY controls") is False,
}
inject_pass = all(inject.values())

all_pass = (all(v["pass"] for v in prop_results.values()) and anchor_sha_ok
            and prereg_sha_ok and inject_pass)

result = {
    "engine": "paper-isomorphism",
    "verdict": "DEFENDED" if all_pass else "REFINE",
    "all_pass": all_pass,
    "propositions": prop_results,
    "sha": {"primary_anchor": anchor_sha_ok, "prereg": prereg_sha_ok},
    "injections": inject,
    "injections_pass": inject_pass,
    "boundaries": ["同构非逐字", "跨域EH评测≠Agent治理", "publisher数字不采信",
                   "代码化≠落盘采用", "自洽≠有效", "终裁权在用户"],
}
out = BASE / "result.json"
out.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
print(json.dumps({"verdict": result["verdict"], "all_pass": all_pass,
                  "props": {k: v["pass"] for k, v in prop_results.items()},
                  "sha": result["sha"], "inject": inject}, ensure_ascii=False))
