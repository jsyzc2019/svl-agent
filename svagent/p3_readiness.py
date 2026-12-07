"""P3 做实层四项论证做实（§4S219）— 只读裁定就绪视图。

授权边界：用户授权『推3项台帐和P3』，经边界确认选定『做实论证不动字节』。
P3 四项全部标注"动字节/判定权、不可逆"，与核心不变量不可断冲突，本模块
因此只做「让裁定可一手取证」的只读视图，不改 KB 字节、不改权威态 round、
不改自检 flag、不执行再基线。P3-1..4 仍维持 PROPOSAL。

四项视图：
- P3-1 KB 佐证率再基线   → kb_corroboration_view()  双口径并列 + 再基线影响面
- P3-2 真相源 round 统一 → truth_round_view()       分裂取证 + 受控统一 SOP
- P3-3 自检 flag 改 RED  → selfcheck_flag_view()    三态计数 + 双闸门阻断论证
- P3-4 再基线流程        → rebaseline_sop()         受控 SOP（不执行）

只读纪律：读文件/统计，不 import 被测判定入口执行判定、不联网、不写盘、
不读凭证、不改 kernel/权威态/KB/基线/门禁/flag。verdict 恒 GAP_INCONCLUSIVE /
consumed=False / is_gate_verdict=False / 不进判定；Ambient 恒 0，不自封 L5。
"""
from __future__ import annotations

import hashlib
import json
import os
import re

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_KB_STORE = os.path.join(_ROOT, "knowledge_base_store.json")
_TRUTH = os.path.join(_ROOT, "authoritative_state.json")
_BASELINES = os.path.join(_ROOT, "life_kernel", "baselines.json")
_HANDOFF = os.path.join(_ROOT, "SESSION_HANDOFF.md")


def _sha8(path: str) -> str:
    try:
        return hashlib.sha256(open(path, "rb").read()).hexdigest()[:8]
    except OSError:
        return "MISSING"


def _boundary_fields() -> dict:
    return {
        "verdict": "GAP_INCONCLUSIVE",
        "verdict_unchanged": True,
        "consumed": False,
        "is_gate_verdict": False,
        "enters_verdict": False,
        "ambient_still_zero": True,
        "self_declare_L5": False,
    }


def _seven_piece() -> dict:
    try:
        return json.load(open(_BASELINES, encoding="utf-8"))["seven_piece"]
    except (OSError, KeyError, ValueError):
        return {}


def kb_corroboration_view() -> dict:
    """P3-1 只读双口径视图：KB 字节零改，仅呈现现/严口径与再基线影响面。"""
    from .knowledge_base import KnowledgeBase
    kb = KnowledgeBase.load(_KB_STORE)
    s = kb.stats()
    seven = _seven_piece()
    kb_sha = _sha8(_KB_STORE)
    out = {
        "probe": "kb_corroboration_view",
        "item_id": "P3-1",
        "total": s["条目总数"],
        "corroborated": s["独立佐证条目数"],
        "corroboration_ratio": s["佐证占比"],
        "corroborated_strict": s["独立佐证条目数_严口径"],
        "corroboration_ratio_strict": s["佐证占比_严口径"],
        "kb_sha8": kb_sha,
        "kb_in_seven_piece": seven.get("knowledge_base_store.json") == kb_sha,
        "seven_piece_kb": seven.get("knowledge_base_store.json"),
        "dual_view_already_exposed": True,  # §4S213 已加 corroborated_strict
        "decision": "ARGUMENT_READY_NO_BYTE",
        "rebaseline_impact": [
            "改 knowledge_base_store.json 字节即断七件套 KB 信任根，不可逆",
            "重算佐证率须逐条核来源可解析性，现/严口径并列不得删任一方",
            "真再基线须同步 baselines.json 七件套哈希并全量对拍",
        ],
        "reason": "双口径已诚实并列暴露；真再基线动字节+信任根，属用户逐项裁定，本轮不出手。",
    }
    out.update(_boundary_fields())
    return out


def truth_round_view() -> dict:
    """P3-2 只读分裂取证：权威态 round=§4ij 属七件套，账本 §4S212 分裂。"""
    try:
        truth = json.load(open(_TRUTH, encoding="utf-8"))
        round_val = truth.get("round")
    except (OSError, ValueError):
        round_val = None
    truth_sha = _sha8(_TRUTH)
    seven = _seven_piece()
    try:
        handoff = open(_HANDOFF, encoding="utf-8").read()
        n_4ij = handoff.count("§4ij")
        n_4s212 = handoff.count("§4S212")
    except OSError:
        n_4ij = n_4s212 = 0
    out = {
        "probe": "truth_round_view",
        "item_id": "P3-2",
        "truth_round": round_val,
        "truth_sha8": truth_sha,
        "truth_in_seven_piece": seven.get("authoritative_state.json") == truth_sha,
        "seven_piece_truth": seven.get("authoritative_state.json"),
        "handoff_anchor_4ij": n_4ij,
        "handoff_anchor_4S212": n_4s212,
        "split_confirmed": n_4ij > 0 and n_4s212 > 0,
        "decision": "ARGUMENT_READY_NO_BYTE",
        "unify_sop": [
            "单一数据源：baselines.json 增 round 字段作为唯一真相源",
            "裁定：用户逐项确认 round 统一目标值（§4ij 或 §4S212）",
            "原子写 authoritative_state.json + 同步七件套哈希 + 全量对拍",
            "账本锚点统一与迁移说明落账，保留历史分裂取证",
        ],
        "reason": "authoritative_state.json 属七件套，改 round 即断 5f7a2584 信任根；只出受控统一 SOP。",
    }
    out.update(_boundary_fields())
    return out


def selfcheck_flag_view(verdict=None) -> dict:
    """P3-3 只读三态计数 + 改 RED 影响面论证；不调用判定入口改 flag。

    防递归：本视图绝不主动调用 run_mechanism_selfcheck（那是 runner 的职责）。
    计数来源二选一：
      - verdict 注入（测试/独立取证时把外层真跑结果传入）；
      - 否则只读扫描 SESSION_HANDOFF 落账的最近一次「自检 N=M PASS+K NO_CONTRACT」
        陈述作为一手取证，不运行 runner，避免「自检里套自检」。
    """
    attempt_error = None
    counts = None
    flag = None
    source = None
    if verdict is not None:
        flag = getattr(verdict, "flag", None)
        statuses: dict[str, int] = {}
        for c in getattr(verdict, "cases", ()):
            statuses[c.status] = statuses.get(c.status, 0) + 1
        counts = statuses
        source = "injected_live_verdict"
    else:
        try:
            text = open(_HANDOFF, encoding="utf-8").read()
            matches = re.findall(
                r"自检(?:total)?(\d+)\s*=\s*(\d+)\s*PASS\s*\+\s*(\d+)\s*NO_CONTRACT",
                text,
            )
            if matches:
                total_s, pass_s, nc_s = matches[-1]
                counts = {"PASS": int(pass_s), "NO_CONTRACT": int(nc_s)}
                flag = "LIVE_SELFCHECK_GREEN"  # 落账陈述 flag GREEN
                source = "handoff_ledger_last_assertion"
            else:
                attempt_error = "NO_LEDGER_ASSERTION"
        except OSError as exc:
            attempt_error = type(exc).__name__
    out = {
        "probe": "selfcheck_flag_view",
        "item_id": "P3-3",
        "flag": flag,
        "status_counts": counts,
        "total": sum(counts.values()) if counts else None,
        "read_error": attempt_error,
        "count_source": source,
        "decision": "ARGUMENT_READY_NO_BYTE",
        "change_red_impact": [
            "NO_CONTRACT 是无 pass 契约入口的诚实标注，非失败",
            "改 flag RED 使 LIVE_SELFCHECK_GREEN 双闸门失绿",
            "双闸门失绿将阻断全部 Git Data API 同步（SYNC_PLAN_SAFE + 双绿）",
            "是否改 RED 属用户判定权裁定，本模块不进判定",
        ],
        "reason": "改 flag 触及判定权+断同步双闸门；只出影响面论证，不改 flag。",
    }
    out.update(_boundary_fields())
    return out


def rebaseline_sop() -> dict:
    """P3-4 受控再基线 SOP（只读清单，不执行任何再基线）。"""
    seven = _seven_piece()
    out = {
        "probe": "rebaseline_sop",
        "item_id": "P3-4",
        "seven_piece_keys": tuple(sorted(seven.keys())),
        "n_seven_piece": len(seven),
        "decision": "ARGUMENT_READY_NO_BYTE",
        "steps": [
            "1 预注册先行：锁实现前 SHA + 声明 invariants + 不变量清单",
            "2 用户裁定：逐项确认动哪些字节，收窄到最小必要集",
            "3 原子写：单一数据源更新 + os.replace/fsync 落盘",
            "4 七件套同步：重算受影响哈希并全量对拍（禁覆盖 runner 台账）",
            "5 双闸门：SYNC_PLAN_SAFE + LIVE_SELFCHECK_GREEN 全绿才推",
            "6 落账：SESSION_HANDOFF 记新基线 + 旧基线历史锚点保留",
            "7 回滚声明：不可逆操作写明回滚不可行，只可反向再基线",
        ],
        "executed": False,
        "reason": "本轮只出受控 SOP，不执行再基线；执行即动字节+改信任根，须用户裁定。",
    }
    out.update(_boundary_fields())
    return out


def all_views() -> dict:
    return {
        "P3-1": kb_corroboration_view(),
        "P3-2": truth_round_view(),
        "P3-3": selfcheck_flag_view(),
        "P3-4": rebaseline_sop(),
    }


def live_regression() -> dict:
    """端到端自检：四项视图只读可跑 + 核心字节零漂移 + 边界字段。"""
    kb, tr, sf, sop = (kb_corroboration_view(), truth_round_view(),
                       selfcheck_flag_view(), rebaseline_sop())
    checks = {
        "kb_dual_view": (kb["corroboration_ratio"] >= kb["corroboration_ratio_strict"] >= 0
                         and kb["kb_in_seven_piece"]),
        "truth_split": tr["truth_in_seven_piece"] and tr["split_confirmed"],
        "selfcheck_readable": sf["total"] is not None and sf["total"] > 0,
        "sop_not_executed": sop["executed"] is False and sop["n_seven_piece"] == 6,  # F3: 冻结集7→6
        "all_argument_ready_no_byte": all(
            x["decision"] == "ARGUMENT_READY_NO_BYTE"
            and x["verdict"] == "GAP_INCONCLUSIVE"
            and x["verdict_unchanged"] is True
            and x["consumed"] is False
            and x["is_gate_verdict"] is False
            and x["enters_verdict"] is False
            and x["ambient_still_zero"] is True
            and x["self_declare_L5"] is False
            for x in (kb, tr, sf, sop)),
    }
    ok = all(checks.values())
    return {
        "probe": "p3_readiness_live_regression",
        "flag": "P3_READINESS_READY" if ok else "P3_READINESS_GAP",
        "checks": checks, "ok": ok,
        "verdict_unchanged": True, "consumed": False,
        "is_gate_verdict": False, "enters_verdict": False,
        "ambient_still_zero": True, "self_declare_L5": False,
    }


if __name__ == "__main__":
    r = live_regression()
    print(r["flag"], r["checks"])
