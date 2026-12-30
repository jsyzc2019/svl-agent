"""Shift-left 红→绿见证目标 2：push_due 欠账硬编码快照 vs 动态口径（自包含）。"""
import re

DUE_BATCHES = 2
MAX_BATCHES = 3


def compute_push_due(policy: str, handoff: str) -> dict:
    batch_starts = list(re.finditer(r"\*\*B(\d+)\s+推送结果补记", policy))
    pushed, last_batch = None, None
    for m in reversed(batch_starts):
        seg = policy[m.start():]
        nxt = re.search(r"\n(?=>\s*\*\*B\d+\s+推送结果补记|\|\s*B\d+\s*\||## )", seg)
        if nxt:
            seg = seg[:nxt.start()]
        if not re.search(r"commit `[0-9a-f]{12}`", seg):
            continue
        ranges = re.findall(r"§4S(\d+)\s*[–\-—]\s*§4S(\d+)", seg)
        pushed = max(int(hi) for _, hi in ranges) if ranges else None
        last_batch = "B" + m.group(1)
        break
    sections = sorted({int(x) for x in re.findall(r"<!--\s*§4S(\d+)", handoff)})
    pending = [s for s in sections if s > pushed]
    n = len(pending)
    status = ("PUSH_OVERDUE" if n > MAX_BATCHES
              else "PUSH_DUE" if n >= DUE_BATCHES else "PUSH_NOT_DUE")
    return {"last_batch": last_batch, "last_section_pushed": pushed,
            "current_section": max(sections), "pending_batch_count": n,
            "pending_sections": pending, "status": status, "should_push": n >= DUE_BATCHES}


def check_dynamic(policy: str, handoff: str) -> bool:
    # DYNAMIC_PUSH_DUE_BEGIN
    out = compute_push_due(policy, handoff)
    sections = sorted({int(x) for x in re.findall(r"<!--\s*§4S(\d+)", handoff)})
    independent_pending = [s for s in sections if s > out["last_section_pushed"]]
    ok = (out["pending_batch_count"] == len(out["pending_sections"]) == len(independent_pending)
          and out["pending_sections"] == independent_pending
          and out["current_section"] == max(sections))
    # DYNAMIC_PUSH_DUE_END
    return ok, out
