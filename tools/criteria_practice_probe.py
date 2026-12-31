#!/usr/bin/env python3.11
"""criteria_practice_probe.py — 判据-实践分布确定性探针（advisor-only，不进判定链）。

来源：audit_coding2anything_20261231 r2 探针镜像（KB-C2A-08）——「判据定义≠判据执行」：
  catalog 政策枚举层被执行但最深证据级 0 使用；本仓镜像须定期对实践侧跑分布计数。
  配套 KB-C2A-10（能力须被训练/使用才会产生价值，调用率趋零=机制空转）。

用户裁定 2026-12-31 11:17 GMT+8：「只落地不消费，只能是宣称」——落地证据分级（v2）：
  consumption = 消费/采纳/执行/见证类日志（真落地）；
  claim = 提案/治理流水/取料等记录性日志（只是宣称）；
  self_carry = tools/*.py 中被引用承载（自引用，最弱）。
  只有 consumption 级证据才计入 landed_strong / practice_rate。

用户裁定 2026-12-31 11:31 GMT+8：「知识收集面不窄，但很多浮于面上，深度不够，
消费不足。要下决心从自主运维机制上予以根治。」——v3 新增根治指标（诊断一手数据
audit_kb_depth_20261231/diagnosis.json：212 消费事件全集中于 2026-11 且每条恰 1 次、
12 月以来 0 消费、full_text 级证据 2/561、SHA 留痕率 13%）：
  dormant = addressable 且最近消费距 now 超过 30 天或从未被消费；
  consumption_freshness = 全库最近一次消费事件距 now 的天数；
  depth = support SHA 留痕率 + full_text 级证据条数。

确定性：无时钟、无随机，同输入恒同输出。
输出：JSON 报告（stdout）。退出码恒 0（advisor-only 探针，不是闸门）。
判据承载状态三值：PROBE_BACKED / ADVISOR_PENDING / LANDED。
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
KB_REL = "knowledge_base_store.json"
LEDGER_DATA_DIR = "life_kernel/data"
SHIFT_LEFT_LOG = os.path.join(LEDGER_DATA_DIR, "shift_left_log.jsonl")

PROBE_SCHEMA = "criteria-practice-probe/v3"

# 消费/采纳/执行/见证类日志白名单（用户裁定 2026-12-31：只落地不消费，只能是宣称）。
# 语义依据：文件名即动作——consumption/use/adopted/decisions/ops/见证均为对 KB 条目的
# 实际消费或采纳动作；不在白名单的 jsonl 一律保守视为 claim 级（未知记录性日志不当作消费）。
CONSUMPTION_LOGS = {
    "evolution_consumption.jsonl",   # 演化消费：条目被实际使用
    "experience_use.jsonl",          # 经验使用
    "adopted_strategy.jsonl",        # 策略采纳
    "proposal_decisions.jsonl",      # 提案裁定（采纳/拒绝均为确定性决策动作）
    "autonomous_ops_log.jsonl",      # 自主运维执行（adjudicate/push/status 实际动作）
    "shift_left_log.jsonl",          # 红→绿见证落地
}


def load_kb():
    with open(os.path.join(ROOT, KB_REL), encoding="utf-8") as f:
        return json.load(f)


def landed_evidence(item_id):
    """落地证据判定（分级版）：返回 [{path, kind}]，kind ∈ consumption/claim/self_carry。

    排除 distillation_log.jsonl——它是 KB 写回日志本身，写回即命中会把
    「已写回」误判成「已落地」（首版探针的真实假阳性，r3 修正并留痕）。
    v2 分级（用户裁定 2026-12-31「只落地不消费，只能是宣称」）：
      consumption = 白名单内的消费/采纳/执行/见证类日志；
      claim       = 白名单外的记录性 jsonl（提案/治理流水/取料等）；
      self_carry  = tools/*.py 中的引用承载（自引用，最弱）。
    只有含 ≥1 条 consumption 证据的条目才计入 landed_strong。
    """
    hits = []
    exclude = {"distillation_log.jsonl"}
    data_dir = os.path.join(ROOT, LEDGER_DATA_DIR)
    if os.path.isdir(data_dir):
        for fn in sorted(os.listdir(data_dir)):
            if not fn.endswith(".jsonl") or fn in exclude:
                continue
            p = os.path.join(data_dir, fn)
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    if item_id in f.read():
                        kind = "consumption" if fn in CONSUMPTION_LOGS else "claim"
                        hits.append({"path": p.replace(ROOT + os.sep, ""), "kind": kind})
            except OSError:
                pass
    tools_dir = os.path.join(ROOT, "tools")
    if os.path.isdir(tools_dir):
        for fn in sorted(os.listdir(tools_dir)):
            if not fn.endswith(".py"):
                continue
            p = os.path.join(tools_dir, fn)
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    if item_id in f.read():
                        hits.append({"path": p.replace(ROOT + os.sep, ""), "kind": "self_carry"})
            except OSError:
                pass
    return hits


def classify_landing(hits):
    """按证据分级判定落地状态：consumption 有即 strong；否则 claim_only（含 self_carry）。"""
    kinds = {h["kind"] for h in hits}
    if "consumption" in kinds:
        return "strong"
    return "claim_only"


DORMANT_DAYS = 30


def consumption_stats():
    """消费事件统计（v3 根治指标）：读消费/使用类日志，per 条目计数与最近消费时间。

    返回 {item_id: {"count": n, "last": iso}}。只统计消费级日志（与 CONSUMPTION_LOGS
    中事件型日志一致；shift_left_log/autonomous_ops_log 属执行见证，同样计入消费）。
    """
    stats = {}
    for fn in ("evolution_consumption.jsonl", "experience_use.jsonl",
               "shift_left_log.jsonl", "autonomous_ops_log.jsonl"):
        p = os.path.join(ROOT, LEDGER_DATA_DIR, fn)
        if not os.path.isfile(p):
            continue
        try:
            with open(p, encoding="utf-8", errors="replace") as f:
                for line in f:
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        e = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    iid = e.get("source_id") or e.get("item_id")
                    at = e.get("at") or e.get("run_at") or e.get("timestamp") or ""
                    if not iid or not at:
                        continue
                    s = stats.setdefault(iid, {"count": 0, "last": ""})
                    s["count"] += 1
                    if at > s["last"]:
                        s["last"] = at
        except OSError:
            pass
    return stats


def depth_metrics(items):
    """深度指标（v3）：support SHA 留痕率 + full_text 级证据条数 + mechanism 长度分布。"""
    import re as _re
    sha_count = 0
    full_text_count = 0
    mech_lens = []
    for it in items:
        mech_lens.append(len(str(it.get("mechanism", ""))))
        sup = it.get("support") or []
        if not isinstance(sup, list):
            sup = [sup] if sup else []
        blob = json.dumps(sup, ensure_ascii=False)
        if _re.search(r"sha8|sha256|[0-9a-f]{8}", blob):
            sha_count += 1
        ev_blob = str(it.get("evidence", "") or "") + str(it.get("provenance", "") or "")
        if "full_text" in ev_blob or "全文" in ev_blob:
            full_text_count += 1
    mech_lens.sort()
    n = len(mech_lens)
    return {
        "support_sha_rate": round(sha_count / n, 4) if n else None,
        "full_text_level_evidence_count": full_text_count,
        "mechanism_len_mean": round(sum(mech_lens) / n, 1) if n else None,
        "mechanism_len_p50": mech_lens[n // 2] if n else None,
        "note": "full_text_level=证据含全文级核验；SHA 留痕率低=收集浮于 abstract/二手层",
    }


def parse_iso(s):
    """宽松解析 ISO 时间为 UTC datetime；失败返回 None。"""
    import datetime as _dt
    s = (s or "").strip()
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        d = _dt.datetime.fromisoformat(s)
        if d.tzinfo is None:
            d = d.replace(tzinfo=_dt.timezone.utc)
        return d
    except ValueError:
        return None


def prereg_statement_review_inventory():
    """prereg 声明级复核位清单（KB-C2A-05：判定链输入的形式化审计位）。

    判据：prereg.json 含 statement_review 或 formalization_audit 字段 = 有审计位。
    注意：本字段为本探针期引入的新约定，当前 0 覆盖是**预期基线**而非缺陷，
    报告即为待落地 GAP 的可见化。
    """
    items = []
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in (".git", "__pycache__", "node_modules")]
        for fn in filenames:
            if fn != "prereg.json":
                continue
            p = os.path.join(dirpath, fn)
            try:
                with open(p, encoding="utf-8", errors="replace") as f:
                    has = ("statement_review" in f.read()) or ("formalization_audit" in f.read())
                items.append({"path": p.replace(ROOT + os.sep, ""), "statement_review": bool(has)})
            except OSError:
                pass
    return items


def main(argv):
    now_arg = None
    if "--now" in argv:
        i = argv.index("--now")
        now_arg = argv[i + 1] if i + 1 < len(argv) else None
    now_dt = parse_iso(now_arg) if now_arg else None
    if now_dt is None:
        import datetime as _dt
        now_dt = _dt.datetime.now(_dt.timezone.utc)
    now_iso = now_dt.isoformat(timespec="seconds")

    kb = load_kb()
    items = kb.get("items", [])
    addressable = [i for i in items if i.get("addressable") is True]
    strong, claim_only = [], []
    for it in addressable:
        hits = landed_evidence(it["item_id"])
        if not hits:
            continue
        entry = {
            "item_id": it["item_id"],
            "improvement_class": it.get("improvement_class", ""),
            "landing": classify_landing(hits),
            "evidence": hits,
        }
        (strong if entry["landing"] == "strong" else claim_only).append(entry)
    pending = [
        {"item_id": it["item_id"], "improvement_class": it.get("improvement_class", "")}
        for it in addressable
        if not landed_evidence(it["item_id"])
    ]
    prereg_inv = prereg_statement_review_inventory()

    # ---- v3 根治指标（用户裁定 2026-12-31 11:31）----
    cstats = consumption_stats()
    dormant_cap_ts = now_dt.timestamp() - DORMANT_DAYS * 86400
    dormant, consumed_recent = [], []
    all_items_consumed = 0
    for it in items:
        s = cstats.get(it["item_id"])
        if s:
            all_items_consumed += 1
            last = parse_iso(s["last"])
            if last and last.timestamp() >= dormant_cap_ts:
                consumed_recent.append(it["item_id"])
        if it.get("addressable") is True:
            last = parse_iso((s or {}).get("last", ""))
            if not s or last is None or last.timestamp() < dormant_cap_ts:
                dormant.append({
                    "item_id": it["item_id"],
                    "improvement_class": it.get("improvement_class", ""),
                    "last_consumed": (s or {}).get("last") or "never",
                })
    last_event = max((s["last"] for s in cstats.values()), default="")
    last_dt = parse_iso(last_event)
    freshness_days = round((now_dt.timestamp() - last_dt.timestamp()) / 86400, 1) if last_dt else None

    report = {
        "schema": PROBE_SCHEMA,
        "now": now_iso,
        "evidence_policy": "只落地不消费，只能是宣称（用户裁定 2026-12-31）；"
                           "landed_strong 仅计 consumption 级证据，claim_only 为宣称级落地",
        "kb_total": len(items),
        "addressable_total": len(addressable),
        "landed_strong": len(strong),
        "claim_only_landed": len(claim_only),
        "pending_total": len(pending),
        "practice_rate": round(len(strong) / len(addressable), 4) if addressable else None,
        "practice_rate_strong_only_note": "v2 起 practice_rate 只认 consumption 级证据；"
                                          "claim/self_carry 不再计入",
        "landed_detail": strong,
        "claim_only_detail": claim_only,
        "pending_detail": pending,
        "consumption": {
            "distinct_items_ever_consumed": all_items_consumed,
            "consumption_coverage_rate": round(all_items_consumed / len(items), 4) if items else None,
            "addressable_consumed_within_days": len(consumed_recent),
            "dormant_days_threshold": DORMANT_DAYS,
            "dormant_addressable_count": len(dormant),
            "dormant_addressable_detail": dormant,
            "consumption_freshness_days_since_last_event": freshness_days,
            "last_event_at": last_event or "never",
            "note": "dormant=addressable 且最近消费超 30 天或从未被消费（用户裁定 2026-12-31"
                    "「消费不足」根治指标）；freshness=全库最近一次消费距今",
        },
        "depth": depth_metrics(items),
        "prereg_inventory": {
            "total_prereg_files": len(prereg_inv),
            "with_statement_review": sum(1 for x in prereg_inv if x["statement_review"]),
            "note": "statement_review/formalization_audit 为新约定，0 覆盖=预期基线 GAP 可见化",
        },
        "governance": {
            "role": "advisor-only 实践侧分布探针（KB-C2A-08 落地承载 + 2026-12-31 消费根治指标）",
            "not_in_verdict_chain": True,
            "cadence": "每次外部精研消融后或月度自主运维时运行一次，落账对比",
            "reproducibility": "--now <ISO> 传参可复现；缺省用系统当前 UTC",
        },
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
