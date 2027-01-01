"""守卫 lift 探针（GL，guard-lift/v0）——守卫质量指标化，只读，不进判定链。

来源（2026-12-31 arXiv:2612.45291 精研 G1，audit_memorch_2612_45291_20261231/report.md §6）：

- 论文 failure lift：被批评家标记的响应，下游失败率是未标记的 1.9–2.5×（均值 2.1×）；
  且轴匹配 critic AUROC 0.67 而跨轴 0.41 低于随机——标记能力必须后验核验，不能自证。
- 借给本仓：lift = P(失败 | 守卫 flag) / P(失败 | 未 flag)。
    · lift≈1 → 该守卫的标记与下游失败无关 → 空转候选（与 dormant 判据同型，
      走 AGENTS-EVO-001 一手取证→机制修正链，本探针只报告不自动处置）；
    · 样本不足（任一为空组 / 无失败 / 无成功）→ INSUFFICIENT_EVIDENCE 如实，
      不伪造 lift。
- 数据面：守卫 flag 与下游 outcome 的配对样本（周期评测产生）。本仓当前无此配对
  数据面 → 真实台账演练如实 NO_LIVE_INPUT；本探针先落判据与工具，待评测接入。
- 空转阈值 [0.8, 1.25] 为 prereg 声明的保守区间，不是放水闸：越界即报区间外值。

纪律：纯函数；INSUFFICIENT_EVIDENCE 不伪造；不进判定链、不碰冻结面、六字段恒定、
终局裁定权在用户。
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, List

SCHEMA = "guard-lift/v0"

IDLE_LO, IDLE_HI = 0.8, 1.25  # prereg 声明：lift≈1 空转候选保守区间

SIX_FIELDS: Dict[str, Any] = {
    "verdict_unchanged": True,
    "consumed": False,
    "is_gate_verdict": False,
    "ambient_still_zero": True,
    "enters_verdict": False,
    "never_self_declare_L5": True,
}


def failure_lift(samples: Iterable[Dict[str, Any]], idle_lo: float = IDLE_LO,
                 idle_hi: float = IDLE_HI) -> Dict[str, Any]:
    """计算守卫 lift。samples: [{"flagged": bool, "failed": bool}, ...]；坏行如实计。"""
    flagged_fail = flagged_ok = unflagged_fail = unflagged_ok = bad = 0
    for s in samples:
        if not isinstance(s, dict) or not isinstance(s.get("flagged"), bool) \
                or not isinstance(s.get("failed"), bool):
            bad += 1
            continue
        if s["flagged"]:
            flagged_fail += s["failed"]
            flagged_ok += not s["failed"]
        else:
            unflagged_fail += s["failed"]
            unflagged_ok += not s["failed"]
    total = flagged_fail + flagged_ok + unflagged_fail + unflagged_ok
    if not total or flagged_fail + flagged_ok == 0 or unflagged_fail + unflagged_ok == 0 \
            or unflagged_fail == 0 or flagged_fail == 0:
        return {
            "schema": SCHEMA, "status": "INSUFFICIENT_EVIDENCE",
            "samples_total": total, "bad_rows": bad,
            "reason": ("no_flagged" if not flagged_fail + flagged_ok else
                       "no_unflagged" if not unflagged_fail + unflagged_ok else
                       "no_failures_in_a_group"),
            "six_fields": dict(SIX_FIELDS),
        }
    lift = (flagged_fail / (flagged_fail + flagged_ok)) / \
           (unflagged_fail / (unflagged_fail + unflagged_ok))
    status = "IDLE_CANDIDATE" if idle_lo <= lift <= idle_hi else "LIFT_REPORTED"
    return {
        "schema": SCHEMA, "status": status,
        "lift": round(lift, 4),
        "idle_band": [idle_lo, idle_hi],
        "samples_total": total, "bad_rows": bad,
        "flagged": {"fail": flagged_fail, "ok": flagged_ok},
        "unflagged": {"fail": unflagged_fail, "ok": unflagged_ok},
        "six_fields": dict(SIX_FIELDS),
    }


def selfcheck() -> Dict[str, Any]:
    """可证伪自检：lift 算对、空组如实、坏行如实计、空转候选判定、六字段。"""
    r1 = failure_lift([{"flagged": True, "failed": True}, {"flagged": True, "failed": True},
                       {"flagged": True, "failed": False}, {"flagged": True, "failed": False},
                       {"flagged": False, "failed": True},
                       {"flagged": False, "failed": False}, {"flagged": False, "failed": False},
                       {"flagged": False, "failed": False}])
    # lift = (2/4)/(1/4) = 2.0
    r2 = failure_lift([{"flagged": True, "failed": True}, {"flagged": True, "failed": False},
                       {"flagged": False, "failed": True}, {"flagged": False, "failed": False}])
    r3 = failure_lift([{"flagged": True, "failed": True}])
    r4 = failure_lift([{"flagged": "yes", "failed": True}, "garbage"])
    det = {
        "lift_value": r1["status"] == "LIFT_REPORTED" and r1["lift"] == 2.0,
        "idle_detected": r2["status"] == "IDLE_CANDIDATE" and r2["lift"] == 1.0,
        "insufficient_honest": r3["status"] == "INSUFFICIENT_EVIDENCE"
                               and r3["reason"] == "no_unflagged",
        "bad_rows_counted": r4["status"] == "INSUFFICIENT_EVIDENCE" and r4["bad_rows"] == 2,
        "six": all(r1["six_fields"][k] is v for k, v in SIX_FIELDS.items()),
    }
    return {"flag": "GL_SELFCHECK_GREEN" if all(det.values()) else "GL_SELFCHECK_RED",
            "clean": all(det.values()), "detail": det, **SIX_FIELDS}


if __name__ == "__main__":
    import json
    import sys
    print(json.dumps(selfcheck(), ensure_ascii=False))
